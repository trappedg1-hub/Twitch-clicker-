/**
 * The line corpus the wardrobe guard is frozen against.
 *
 * The guard is 500 lines of regex judges over the outfit — the one part of the game where a refactor can
 * quietly change what Miya is allowed to say, and where "the tests pass" is not the same as "the game says
 * the same thing". So before anything in `src/domain/costume/` was moved, the behaviour was snapshotted
 * over a corpus built from the game's own copy, and every later change is compared against that snapshot.
 *
 * Two halves, both deterministic:
 *
 *   1. **Real copy.** Every Cyrillic string literal in `src/` — dialogs, idles, dares, wishes, chat cascade,
 *      the safe-line fallbacks, the negation jokes the guard has special cases for. This half grows by
 *      itself as the game grows, which is the point: new copy is guarded by the same net.
 *   2. **The vocabulary matrix.** Garment word × sentence shape ("{t} на мне", "сняла {t}", "без {t}",
 *      "{t} во рту"…). Copy alone never says "гольфы сползли" on the day the golf socks are pulled up, so
 *      without this half a whole category of rules would be frozen untested.
 *
 * Ordering is sorted and deduplicated so the corpus hash is stable across machines and file walk order.
 */

import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = fileURLToPath(new URL('../../src', import.meta.url));

/** Cyrillic literal, any quote style, with the escapes that actually appear in the copy. */
const LITERAL = /(['"`])((?:\\.|(?!\1)[^\\])*)\1/g;
const CYRILLIC = /[а-яё]/i;

function unescapeLiteral(raw: string): string {
  return raw.replace(/\\n/g, ' ').replace(/\\t/g, ' ').replace(/\\(['"`\\])/g, '$1');
}

/**
 * Exactly one directory is skipped, and only at its top level.
 *
 * `src/domain/costume/` holds the ENGINE and the metadata about the outfit — slot labels, vocabulary lists, the
 * rejection messages — but none of the lines Miya says. Its Cyrillic is a description of a garment, not a sentence
 * about one, and feeding it to the corpus would freeze verdicts about dictionary words.
 *
 * `src/domain/costume/costumes/` is walked, because each file there carries the costume's fallback lines, which are
 * absolutely copy — the one thing she can always say. Excluding the whole tree was a real gap in the net: it was
 * found by the test that checks every fallback line against its own plate.
 */
const METADATA_DIR = join(SRC, 'domain', 'costume');

function walk(dir: string, out: string[] = []): string[] {
  for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      // Only the engine's top level is skipped; its subdirectories (`costumes/`) are copy.
      if (full === METADATA_DIR) {
        for (const sub of readdirSync(full, { withFileTypes: true })) {
          if (sub.isDirectory()) walk(join(full, sub.name), out);
          else if (sub.name.endsWith('.ts') && sub.name.startsWith('costume')) continue;
        }
        continue;
      }
      walk(full, out);
      continue;
    }
    // `scripts/wardrobe_parity.mjs` drops a copy of an older `wardrobe.ts` next to the current one to compare them;
    // that scratch file must never become part of the corpus it is being compared over.
    if (entry.name.startsWith('_parity_') || entry.name.startsWith('_old_')) continue;
    // `src/domain/day9Assets.ts` is the day 9 plate register: its strings describe what is IN a frame
    // ("таз за краем сиденья, юбка спущена"), not a sentence Miya says. Freezing verdicts over art
    // metadata would grow the net with words no character ever speaks — the same reason the costume
    // metadata directory is skipped. The day it grows real quest copy, that copy moves to a file the
    // corpus walks.
    if (entry.name === 'day9Assets.ts') continue;
    if (entry.name.endsWith('.ts') || entry.name.endsWith('.tsx')) out.push(full);
  }
  return out;
}

/** Every line of copy the codebase carries. Not "the interesting ones" — all of them. */
export function sourceCopy(): string[] {
  const lines = new Set<string>();
  for (const file of walk(SRC)) {
    const text = readFileSync(file, 'utf8');
    for (const match of text.matchAll(LITERAL)) {
      const value = unescapeLiteral(match[2] ?? '');
      if (value.length < 3 || value.length > 220) continue;
      if (!CYRILLIC.test(value)) continue;
      // Template placeholders and CSS/selector noise are not copy.
      if (/^(#|\.)?[a-z-]+$/.test(value) || value.includes('${')) continue;
      lines.add(value);
    }
  }
  return [...lines];
}

/** Garments, body parts and props the guard has an opinion about, in the forms the copy uses them. */
const TOKENS = [
  'худи',
  'оверсайз худи',
  'гольфы',
  'носки',
  'носочки',
  'легинсы',
  'бретельки',
  'бретели',
  'лямки',
  'лямка',
  'майка',
  'тишка',
  'кроп-топ',
  'бралетка',
  'бра-топ',
  'бюстгальтер',
  'живот',
  'простыня',
  'сетка',
  'чулки',
  'боди',
  'шорты',
  'бикини',
  'комбинезон',
  'шляпа',
  'шлёпки',
  'босые ноги',
  'голые ступни',
  'пятки',
  'пальцы ног',
  'подошвы',
  'огурчик',
  'кукуруза',
  'масло',
  'колготки',
  'подвязки',
  'платье',
  'юбка',
];

/** Sentence shapes: the grammatical frames the regexes are written against. */
const SHAPES = [
  (t: string) => `${t} на мне`,
  (t: string) => `${t} сползли`,
  (t: string) => `${t} натянуты`,
  (t: string) => `${t} собраны у щиколотки`,
  (t: string) => `она сняла ${t}`,
  (t: string) => `сними ${t}`,
  (t: string) => `без ${t}`,
  (t: string) => `нет ни одной ${t}`,
  (t: string) => `потом будет ${t}`,
  (t: string) => `в ${t}`,
  (t: string) => `под ${t}`,
  (t: string) => `${t} на месте`,
  (t: string) => `${t} во рту`,
  (t: string) => `${t} открыто`,
  (t: string) => `оба ${t} на мне`,
  (t: string) => `${t} улетели`,
  (t: string) => `${t} завязаны на талии`,
  (t: string) => `${t} за спиной`,
  (t: string) => `${t} как плащ`,
  (t: string) => `${t} порвался`,
];

/**
 * The canonical sentences.
 *
 * Every one of these is either a case in `tests/wardrobeGuard.test.ts` or an example in `docs/costume-slots.md`, and
 * they are listed explicitly because a spot check that depends on a sentence happening to appear in the game's copy
 * is a spot check that breaks when the writing changes — the frozen grid is what catches *behaviour*, these are what
 * make a failure readable.
 */
const PHRASES = [
  'босиком',
  'худи на мне',
  'лямки на месте',
  'бретельки на мне',
  'чулки на мне',
  'без сетки',
  'шорты сняла',
  'оба шлёпки на мне',
  'кукуруза в руках',
  'огурчик во рту',
  'простыня как плащ',
  'гольфы сползли',
  'живот открыт',
  'в гольфах тепло',
  'думаю о тебе',
];

/** Deterministic, de-duplicated, stable order: the corpus hash must not depend on the machine. */
export function buildCorpus(): string[] {
  const matrix = new Set<string>();
  for (const token of TOKENS) for (const shape of SHAPES) matrix.add(shape(token));
  const all = new Set<string>([...sourceCopy(), ...matrix, ...PHRASES]);
  return [...all].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
}
