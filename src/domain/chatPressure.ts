/**
 * Chat pressure — the loop the game was missing between "the chat asks" and "she answers".
 *
 * The dare system already gives the player a task and the chat a voice. What it does not give
 * either of them is an *accumulation*: a dare arrives on a timer, the player performs or does not,
 * and the next one arrives on the next timer. Nothing builds. In a real stream the chat does not
 * ask in a vacuum — it gets riled up over minutes, someone starts it, the rest pile on, and the
 * streamer answers a room that has already made up its mind.
 *
 * That is what this module is: a scalar the player stokes with taps, let to decay when they stop,
 * and which the chat eventually spends on a **request** — one it addresses to her, not a task it
 * hands to the player. Her answer is a function of how bold she has become and how much of her own
 * guard the chat has already worn down, which is why a refusal is not a lost turn: it is the step
 * before the next ask, and it buys the room speed.
 *
 * The rules, learned from the systems around it:
 *
 *  1. **Pressure is the player's, not the chat's.** Every tap adds, and it decays every frame it is
 *     not fed. Standing still is a choice: the meter falls, the ask never comes, and the night stays
 *     quiet. That is what makes it a mechanic and not a slot machine.
 *  2. **A refusal is content.** She says no, the chat mocks the room, and the next fill is faster —
 *     three states of one loop, not a pass/fail.
 *  3. **She cannot be pushed past what the plate can show.** Every wish maps to a beat the rig
 *     actually carries, and `tests/chatPressure.test.ts` checks that against `IDLE_BEATS`.
 *  4. **It has to be readable in numbers.** No DOM, no audio, no Pixi: the meter, her answer and
 *     the payout are pure functions, so the loop is tested at the speed of `node --test`.
 */

/** What a tap is worth, and how fast the room forgets. */
export const PRESSURE = {
  /** One tap at hype 0. ~25 taps fill the meter from empty. */
  perTap: 0.04,
  /** Hype multiplies the worth of a tap: a hot room is quicker to pile on. 1 at hype 100. */
  hypeScale: 0.6,
  /** Per second. A full meter empties in 50 s of stillness, so a pause is a real pause. */
  decayPerSec: 0.02,
  /** A refusal makes the next fill this much faster (additive on top of `carry`). */
  carryStep: 0.35,
  carryMax: 1,
  /** The step back she takes after she has performed: the next ask is fresh. */
  guardStep: 0.3,
  /** How much the chat wears her down with each refusal, and with each half-answer. */
  wornStep: 0.22,
  wornStepShy: 0.12,
} as const;

const clamp01 = (n: number): number => (Number.isFinite(n) ? Math.max(0, Math.min(1, n)) : 0);

export interface PressureState {
  /** 0..1. The meter the player feeds. At 1 the chat asks. */
  value: number;
  /** 0..1. Extra fill speed bought by refusals — the room is already angry. */
  carry: number;
  /** 0..1. How guarded she is right now. Falls every time the room pushes past her. */
  resistance: number;
}

/**
 * A bold girl starts less guarded, because she is the one who has less to lose in front of a chat.
 * Even the boldest starts above zero: nobody opens a stream with nothing left to protect.
 */
export function startResistance(boldness: number): number {
  const b = clamp01(boldness / 100);
  return clamp01(0.95 - b * 0.45);
}

export function initialPressure(boldness: number): PressureState {
  return { value: 0, carry: 0, resistance: startResistance(boldness) };
}

/** One tap into the meter. `hype` is 0..1. */
export function pressureTap(state: PressureState, hype: number): PressureState {
  const h = clamp01(hype);
  const gain = PRESSURE.perTap * (1 + PRESSURE.hypeScale * h) * (1 + clamp01(state.carry));
  return { ...state, value: clamp01(state.value + gain) };
}

/** The room cools while nobody feeds it. */
export function pressureDecay(state: PressureState, dtMs: number): PressureState {
  if (state.value <= 0) return state;
  const dt = Number.isFinite(dtMs) ? Math.max(0, dtMs) : 0;
  const value = clamp01(state.value - (PRESSURE.decayPerSec * dt) / 1000);
  return value === state.value ? state : { ...state, value };
}

export type PressureLevel = 'quiet' | 'warm' | 'hot';

/** Three bands, because a meter needs a colour and a line of copy, not a percentage. */
export function pressureLevel(state: PressureState): PressureLevel {
  if (state.value >= 0.6) return 'hot';
  if (state.value >= 0.2) return 'warm';
  return 'quiet';
}

export function pressureReady(state: PressureState): boolean {
  return state.value >= 1;
}

/**
 * The wishes the chat can spend its pressure on.
 *
 * Every one of them is something a streamer can do sitting down, drawn from the outfit the day
 * actually shipped: a strap, a turn, a stretch. `beat` is the rig beat that plays when she agrees —
 * the same vocabulary `IDLE_BEATS` uses, so a wish can never ask for something no plate can show.
 */
export type WishKind = 'tongue' | 'turn' | 'strap' | 'stretch' | 'wink' | 'closer';

export type WishBeat = 'giggle' | 'turn' | 'settle' | 'arch' | 'hair_flip' | 'lean_in';

export interface WishDef {
  kind: WishKind;
  /** The chat's line. It is a room talking over each other, not one polite request. */
  ask: string;
  /** What the chip says, in two or three words. */
  hint: string;
  /** The beat she plays when she goes through with it. */
  beat: WishBeat;
  /** Her line when she does it. */
  perform: string;
  /** Her line when she half-agrees: the answer that buys the next ask. */
  shy: string;
  /** Her line when she refuses. Content, not a failure state. */
  refuse: string;
  /** The day this wish first becomes possible (the outfit has to have the thing being asked). */
  fromDay: number;
}

export const WISHES: Record<WishKind, WishDef> = {
  tongue: {
    kind: 'tongue',
    ask: 'чат: покажи язык. давай, ты же не боишься :Pog:',
    hint: 'Чат просит: покажи язык',
    beat: 'giggle',
    perform: 'Вот. Довольны? ...Уберите это с записи.',
    shy: 'Я... не буду. ...Ладно, почти. Не смотрите так.',
    refuse: 'Нет. Чат, вы перегибаете, и вы это знаете.',
    fromDay: 1,
  },
  turn: {
    kind: 'turn',
    ask: 'повернись к камере. мы хотим видеть, что там сзади :Nosebleed:',
    hint: 'Чат просит: повернись к камере',
    beat: 'turn',
    perform: 'Ну... смотрите. Только не в голос, ладно?',
    shy: 'Я и так к вам лицом. ...Хорошо. Чуть-чуть.',
    refuse: 'Не буду. Смотрите то, что есть.',
    fromDay: 1,
  },
  wink: {
    kind: 'wink',
    ask: 'подмигни чату. один раз, мы не наглеем :AWOOGA:',
    hint: 'Чат просит: подмигни',
    beat: 'hair_flip',
    perform: 'Держите. ...Это было один раз и только для вас.',
    shy: 'Я... у меня что, глаз дёргается?',
    refuse: 'Ещё чего. Смотрите ровно, я вижу.',
    fromDay: 1,
  },
  strap: {
    kind: 'strap',
    ask: 'поправь бретельку. она же съехала, мы видим :peepoShy:',
    hint: 'Чат просит: поправь бретельку',
    beat: 'settle',
    perform: 'Она не съехала. ...Ладно, съехала. Вот, всё.',
    shy: 'Вы специально это замечаете... каждый раз.',
    refuse: 'Руки заняты. Займитесь уже чем-нибудь.',
    fromDay: 2,
  },
  stretch: {
    kind: 'stretch',
    ask: 'потянись. просто потянись, чат просит вежливо :Pog:',
    hint: 'Чат просит: потянись',
    beat: 'arch',
    perform: 'М-м... вот так. Довольны? Я не выспалась, если что.',
    shy: 'Я не выспалась. Это не поза, это усталость.',
    refuse: 'Нет. Я вам не пантомима.',
    fromDay: 1,
  },
  closer: {
    kind: 'closer',
    ask: 'подойди ближе к камере. на один шаг, не больше :Nosebleed:',
    hint: 'Чат просит: подойди ближе',
    beat: 'lean_in',
    perform: 'Ближе? ...Смотрите. Ближе уже некуда.',
    shy: 'Я и так близко. ...Почти близко.',
    refuse: 'Ещё шаг — и я отойду. Проверяйте.',
    fromDay: 3,
  },
};

/**
 * Which wish the room spends its pressure on.
 *
 * The gentle ones are always in the pool; the ones that need a garment wait for the day that ships
 * it (`fromDay`), because a chat asking her to fix a strap she is not wearing is the fastest way to
 * break the illusion that any of this is live. The previous wish is banned so two in a row cannot
 * read as a script.
 */
export function pickWish(
  previous: WishKind | null,
  boldness: number,
  day: number,
  random: () => number,
): WishKind {
  const d = Number.isFinite(day) ? Math.max(1, Math.floor(day)) : 1;
  const bold = Number.isFinite(boldness) ? boldness : 0;
  const pool: WishKind[] = ['tongue', 'turn', 'wink', 'stretch', 'strap', 'closer'];
  const open = pool.filter((k) => WISHES[k].fromDay <= d);
  // A shy girl's chat does not open with the one that needs the camera in her face.
  const gentle = bold < 45 ? open.filter((k) => k !== 'closer') : open;
  const options = (gentle.length > 0 ? gentle : open).filter((k) => k !== previous);
  const list = options.length > 0 ? options : open;
  const r = Number.isFinite(random()) ? Math.abs(random()) : 0;
  return list[Math.floor(r * list.length) % list.length]!;
}

export type WishOutcome = 'performs' | 'shy' | 'refuses';

/** How long she takes to answer. Short: suspense, not a loading screen. */
export const WISH_WINDOW_MS = 3400;

/**
 * She answers by boldness and by how worn down she already is.
 *
 * The day adds a little heat of its own — by the fifth night the outfit is the answer to the
 * question, and the chat knows it. `random` is a nudge, never a coin flip: two identical states
 * answer within a hair of each other, so the player's read of the moment is never a lie.
 */
export function resolveWish(input: {
  boldness: number;
  resistance: number;
  day: number;
  random: () => number;
}): WishOutcome {
  const b = clamp01((Number.isFinite(input.boldness) ? input.boldness : 0) / 100);
  const guard = clamp01(input.resistance);
  const d = Number.isFinite(input.day) ? Math.max(1, Math.floor(input.day)) : 1;
  const r = Number.isFinite(input.random()) ? clamp01(Math.abs(input.random())) : 0.5;
  const dayBonus = Math.min(0.12, (d - 1) * 0.03);
  const jitter = (r - 0.5) * 0.12;
  // Half of it is who she is, half is how little she has left to protect.
  const score = b * 0.6 + (1 - guard) * 0.4 + dayBonus + jitter;
  if (score >= 0.72) return 'performs';
  if (score >= 0.42) return 'shy';
  return 'refuses';
}

/** The guard after an answer: performing resets it, being worn down lowers it. */
export function nextResistance(resistance: number, outcome: WishOutcome): number {
  const guard = clamp01(resistance);
  if (outcome === 'performs') return clamp01(guard + PRESSURE.guardStep);
  if (outcome === 'shy') return clamp01(guard - PRESSURE.wornStepShy);
  return clamp01(guard - PRESSURE.wornStep);
}

/** The room after an answer: a refusal makes the next ask come sooner, agreement cools it. */
export function nextCarry(carry: number, outcome: WishOutcome): number {
  const c = clamp01(carry);
  if (outcome === 'refuses') return Math.min(PRESSURE.carryMax, c + PRESSURE.carryStep);
  if (outcome === 'shy') return Math.min(PRESSURE.carryMax, c + PRESSURE.carryStep * 0.4);
  return Math.max(0, c - PRESSURE.carryStep);
}

/** What the room pays for an answer. A refusal pays nothing and still heats the room. */
export function wishPayoff(outcome: WishOutcome, day: number): { balance: number; hype: number } {
  const d = Number.isFinite(day) ? Math.max(1, Math.floor(day)) : 1;
  if (outcome === 'performs') return { balance: Math.round(150 + 25 * (d - 1)), hype: 14 };
  if (outcome === 'shy') return { balance: Math.round(60 + 10 * (d - 1)), hype: 9 };
  return { balance: 0, hype: 4 };
}

/** How long the room waits before it starts piling on again. A no makes it impatient. */
export function nextAskGapMs(outcome: WishOutcome): number {
  if (outcome === 'performs') return 22000;
  if (outcome === 'shy') return 14000;
  return 9000;
}

/** The chat's verdict. Kept next to the rules so the copy moves with them. */
export const WISH_LINES = {
  performs: [
    'ОНА СДЕЛАЛА. чат, мы её продавили :Pog:',
    'видели? ВИДЕЛИ? клип, кто-нибудь, клип :ClipIt:',
    'она сказала «только не в голос» и сделала. это победа :AWOOGA:',
  ],
  shy: [
    'она почти. почти — это уже наполовину да :peepoShy:',
    'смотрите, как она замялась. ещё чуть-чуть давления :Nosebleed:',
    'не отказала. запомните этот момент :Pog:',
  ],
  refuses: [
    'отказ. чат, мы слишком рано :LUL:',
    'она не в настроении. значит, давим дальше :Nosebleed:',
    'нет — это тоже ответ. и он был довольно милым :peepoShy:',
  ],
} as const;

/** The one line the whole loop exists for: the moment the room gets its clip. */
export const WISH_CLIP_TITLES = [
  'клип: «я не буду» через две секунды после «ладно» :ClipIt:',
  'клип: чат попросил один раз, она согласилась на второй :Nosebleed:',
  'клип: она сделала это и сразу попросила вырезать :SubHype:',
] as const;
