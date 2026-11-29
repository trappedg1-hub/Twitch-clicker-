/**
 * The frozen behaviour of the wardrobe guard: build it, compare it, explain a difference.
 *
 * Shared by `tests/wardrobeGuard.test.ts` (which fails the build when a verdict changed) and
 * `scripts/wardrobe_snapshot.mjs` (which rewrites the fixture after an intentional change). Keeping the encoding in
 * one place is what makes the two agree: a fixture written by a slightly different algorithm than the one the test
 * compares against is a fixture that means nothing.
 *
 * Shape: for every line of the corpus (keyed by a short hash of its text) one string of two-character verdicts, one
 * per wardrobe — `00` for "allowed", otherwise `(reasonIndex + 1)` in base 36. Keyed by the line and not by its
 * position on purpose: an index-keyed fixture turns one new sentence of dialogue into a diff over every verdict that
 * follows it, which is how a real regression hides inside a re-freeze. A hash-keyed one moves exactly the verdicts
 * that moved. Two characters per verdict because the guard already has more than thirty-six distinct reasons, and a
 * silent truncation would be exactly the kind of "the test still passes" this fixture exists to prevent.
 */

import { createHash } from 'node:crypto';
import { WARDROBES, contradictsWardrobe } from '../../src/domain/wardrobe.ts';
import type { DayIndex } from '../../src/domain/wardrobe.ts';
import type { SubGoalStageIndex } from '../../src/domain/types.ts';
import { buildCorpus } from './wardrobeCorpus.ts';

export const DAYS: DayIndex[] = [1, 2, 3, 4, 5, 6];
export const STAGES: SubGoalStageIndex[] = [0, 1, 2, 3, 4];

export interface WardrobeSnapshot {
  version: number;
  /** How many lines the fixture knows about, for a human reading the diff of the fixture itself. */
  corpus: number;
  /** Canonical hash of the compiled outfit table, so a slot-state typo fails without touching the guard. */
  dataDigest: string;
  /** Every distinct rejection message, indexed by the codes in `guard`. */
  reasons: string[];
  /** line hash → one two-character verdict per wardrobe, in `wardrobeKeys()` order. */
  guard: Record<string, string>;
}

/** The wardrobe order a line's verdict column is written in. Changing it invalidates every column. */
export function wardrobeKeys(): string[] {
  const keys: string[] = [];
  for (const day of DAYS) for (const stage of STAGES) keys.push(`${day}-${stage}`);
  return keys;
}

/** A short, stable key for a sentence. Ten hex characters: collision talk is not worth more in a fixture file. */
export function lineKey(line: string): string {
  return createHash('sha1').update(line).digest('hex').slice(0, 10);
}

export const shortDigest = (value: string): string =>
  createHash('sha256').update(value).digest('hex').slice(0, 16);

/**
 * Key order is not part of an outfit.
 *
 * The table is compiled from slot states now, so its fields come out in slot order rather than in the order the old
 * hand-written literal happened to list them. Hashing the raw JSON would then report "the data changed" for a pure
 * reordering; hashing a canonical form compares what the guard actually reads.
 */
export function stableJson(value: unknown): string {
  return JSON.stringify(value, (_key, val) =>
    val && typeof val === 'object' && !Array.isArray(val)
      ? Object.fromEntries(
          Object.keys(val as Record<string, unknown>)
            .sort()
            .map((k) => [k, (val as Record<string, unknown>)[k]]),
        )
      : val,
  );
}

const encode = (reason: string | null, _reasons: string[], reasonIndex: Map<string, number>): string => {
  if (reason === null) return '00';
  const index = reasonIndex.get(reason);
  if (index === undefined) throw new Error(`reason "${reason}" is not in the table — the two passes disagree`);
  if (index >= 36 ** 2 - 1) throw new Error('reason table overflowed the two-character encoding');
  return (index + 1).toString(36).padStart(2, '0');
};

export function buildWardrobeSnapshot(): WardrobeSnapshot {
  const corpus = buildCorpus();
  // The reason table is SORTED, not in order of first appearance. With first-appearance order, one new message
  // shifts the index of every message after it, and a single changed rule reports as a diff over hundreds of
  // verdicts that did not move — which is how a real change gets lost in the noise of a re-freeze.
  const known = new Set<string>();
  for (const line of corpus) {
    for (const day of DAYS) {
      for (const stage of STAGES) {
        const reason = contradictsWardrobe(line, WARDROBES[day][stage]);
        if (reason !== null) known.add(reason);
      }
    }
  }
  const reasons = [...known].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  const reasonIndex = new Map(reasons.map((reason, index) => [reason, index]));
  const guard: Record<string, string> = {};
  for (const line of corpus) {
    let column = '';
    for (const day of DAYS) {
      for (const stage of STAGES) {
        column += encode(contradictsWardrobe(line, WARDROBES[day][stage]), reasons, reasonIndex);
      }
    }
    guard[lineKey(line)] = column;
  }
  return {
    version: 2,
    corpus: corpus.length,
    dataDigest: shortDigest(stableJson(WARDROBES)),
    reasons,
    guard,
  };
}

/** The verdict the fixture recorded for one line in one wardrobe, as a readable string. */
export function frozenVerdict(snapshot: WardrobeSnapshot, line: string, wardrobeKey: string): string {
  const index = wardrobeKeys().indexOf(wardrobeKey);
  if (index < 0) throw new Error(`no wardrobe "${wardrobeKey}"`);
  const code = snapshot.guard[lineKey(line)]?.slice(index * 2, index * 2 + 2) ?? '00';
  if (code === '00') return 'allowed';
  return snapshot.reasons[parseInt(code, 36) - 1] ?? `unknown code ${code}`;
}

export interface SnapshotDiff {
  /** Lines the fixture knows whose verdicts changed, as "what it said → what it says". */
  moved: string[];
  /** Lines in the code that the fixture has never judged. */
  added: string[];
  /** Lines in the fixture that the code no longer contains. */
  removed: string[];
}

/**
 * Every difference between the frozen behaviour and the code as it is now.
 *
 * Three lists and not one number, because they mean different things: `moved` is a guard regression until proven
 * otherwise, `added` is new copy that nobody has judged yet, and `removed` is copy that went away — allowed, but the
 * fixture is then carrying verdicts about a sentence that no longer exists.
 */
export function diffSnapshots(
  expected: WardrobeSnapshot,
  actual: WardrobeSnapshot,
  corpus: readonly string[],
  limit = 40,
): SnapshotDiff {
  const keys = wardrobeKeys();
  const moved: string[] = [];
  const added: string[] = [];
  const removed: string[] = [];
  const current = new Set<string>();
  for (const line of corpus) {
    const key = lineKey(line);
    current.add(key);
    const before = expected.guard[key];
    if (before === undefined) {
      added.push(line);
      continue;
    }
    const now = actual.guard[key] ?? '';
    if (before === now || moved.length >= limit) continue;
    for (let i = 0; i < keys.length; i += 1) {
      // Decoded, not raw: the two-character codes are relative to each fixture's own sorted reason table, so the same
      // code in two snapshots can mean two different things and two different codes can mean the same thing. The
      // verdict is the sentence, and that is what is compared.
      const was = frozenVerdict(expected, line, keys[i]!);
      const is = frozenVerdict(actual, line, keys[i]!);
      if (was === is) continue;
      moved.push(`day ${keys[i]} «${line}»: ${was} → ${is}`);
      if (moved.length >= limit) break;
    }
  }
  for (const key of Object.keys(expected.guard)) if (!current.has(key)) removed.push(key);
  return { moved, added, removed };
}
