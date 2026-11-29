/**
 * The frozen behaviour of the wardrobe guard: build it, compare it, explain a difference.
 *
 * Shared by `tests/wardrobeGuard.test.ts` (which fails the build when a verdict changed) and
 * `scripts/wardrobe_snapshot.mjs` (which rewrites the fixture after an intentional change). Keeping the
 * encoding in one place is what makes the two agree: a fixture written by a slightly different algorithm
 * than the one the test compares against is a fixture that means nothing.
 *
 * Shape: for every wardrobe (`day-stage`) one string of two-character verdicts, one per corpus line —
 * `00` for "allowed", otherwise `(reasonIndex + 1)` in base 36. See `scripts/wardrobe_snapshot.mjs` for
 * why two characters and not one.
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
  corpus: number;
  corpusDigest: string;
  dataDigest: string;
  reasons: string[];
  guard: Record<string, string>;
}

export const shortDigest = (value: string): string =>
  createHash('sha256').update(value).digest('hex').slice(0, 16);

/**
 * Key order is not part of an outfit.
 *
 * The table is compiled from slot states now, so its fields come out in slot order rather than in the order the
 * old hand-written literal happened to list them. Hashing the raw JSON would then report "the data changed" for a
 * pure reordering; hashing a canonical form compares what the guard actually reads.
 */
export function stableJson(value: unknown): string {
  return JSON.stringify(value, (_key, val) =>
    val && typeof val === 'object' && !Array.isArray(val)
      ? Object.fromEntries(Object.keys(val as Record<string, unknown>).sort().map((k) => [k, (val as Record<string, unknown>)[k]]))
      : val,
  );
}

export function buildWardrobeSnapshot(): WardrobeSnapshot {
  const corpus = buildCorpus();
  const reasons: string[] = [];
  const reasonIndex = new Map<string, number>();
  const guard: Record<string, string> = {};
  for (const day of DAYS) {
    for (const stage of STAGES) {
      const w = WARDROBES[day][stage];
      let column = '';
      for (const line of corpus) {
        const reason = contradictsWardrobe(line, w);
        if (reason === null) {
          column += '00';
          continue;
        }
        let index = reasonIndex.get(reason);
        if (index === undefined) {
          index = reasons.length;
          reasons.push(reason);
          reasonIndex.set(reason, index);
        }
        if (index >= 36 ** 2 - 1) throw new Error('reason table overflowed the two-character encoding');
        column += (index + 1).toString(36).padStart(2, '0');
      }
      guard[`${day}-${stage}`] = column;
    }
  }
  return {
    version: 1,
    corpus: corpus.length,
    corpusDigest: shortDigest(corpus.join('\u0000')),
    dataDigest: shortDigest(stableJson(WARDROBES)),
    reasons,
    guard,
  };
}

/** The verdict the fixture recorded for one corpus line in one wardrobe, as a readable string. */
export function frozenVerdict(snapshot: WardrobeSnapshot, key: string, position: number): string {
  const code = snapshot.guard[key]?.slice(position * 2, position * 2 + 2) ?? '00';
  if (code === '00') return 'allowed';
  return snapshot.reasons[parseInt(code, 36) - 1] ?? `unknown code ${code}`;
}

/** Every difference between two snapshots, in corpus order, capped so a barrel-fire stays readable. */
export function diffSnapshots(
  expected: WardrobeSnapshot,
  actual: WardrobeSnapshot,
  corpus: readonly string[],
  limit = 40,
): string[] {
  const out: string[] = [];
  for (const day of DAYS) {
    for (const stage of STAGES) {
      const key = `${day}-${stage}`;
      const before = expected.guard[key] ?? '';
      const now = actual.guard[key] ?? '';
      const verdicts = Math.min(before.length, now.length) / 2;
      for (let i = 0; i < verdicts; i += 1) {
        if (before.slice(i * 2, i * 2 + 2) === now.slice(i * 2, i * 2 + 2)) continue;
        out.push(
          `day ${day} stage ${stage} «${corpus[i] ?? '<missing>'}»: ` +
            `${frozenVerdict(expected, key, i)} → ${frozenVerdict(actual, key, i)}`,
        );
        if (out.length >= limit) return out;
      }
    }
  }
  return out;
}
