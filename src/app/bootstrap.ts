import type { Application } from 'pixi.js';
import { sfx } from '../audio/sfx.ts';
import {
  createAmbientChatMessage,
  createDay2ProvocationChatMessage,
  createDonationChatMessage,
  createFarewellChatMessage,
  createSubGoalCascadeMessages,
  createSubNotificationMessage,
  createUpgradeChatMessage,
  createViralClipChatMessage,
  createDareMessage,
  createWishMessage,
  createSelfQuirkMessage,
  type QuirkLineKind,
  createZoneBurstMessage,
} from '../chat/chatEngine.ts';
import {
  DAY1_FAREWELL_LINES,
  DAY2_FAREWELL_LINES,
  DAY2_OPENING_LINE,
  DAY2_SHAME_LINES,
  DAY3_FAREWELL_LINES,
  DAY3_OPENING_LINE,
  DAY4_DONE_LINES,
  DAY4_FAREWELL_LINES,
  DAY4_OPENING_LINE,
  DAY5_FAREWELL_LINES,
  DAY5_OPENING_LINE,
  DAY6_OPENING_LINE,
  DAY6_FAREWELL_LINES,
  GHOST_BOO_LINES,
  pickStageTapLine,
  pickSituationLine,
  pickFeverOverheatLine,
  pickIdleTeaseLine,
  pickReactionCalloutTag,
  UPGRADE_REACTION_LINES,
  WELCOME_BACK_LINES,
  DAY8_FAREWELL_LINES,
  DAY8_OPENING_LINE,
  DAY9_FAREWELL_LINES,
  DAY9_OPENING_LINE,
} from '../domain/dialogue.ts';
import {
  IDLE_RETURN,
  markHidden,
  welcomeBack,
  welcomeBackBand,
  welcomeBackChatLine,
  type ReturnState,
} from '../domain/returnBeat.ts';
import {
  applyTap,
  buyGiftSubs,
  buyUpgrade,
  computeStats,
  createInitialState,
  debugSetSubscribers,
  deserializeState,
  SAVE_STORAGE_KEY,
  selectDisplayedSubStage,
  serializeState,
  startDay2,
  startDay3,
  startDay4,
  startDay5,
  startDay6,
  startDay8,
  startDay9,
  tickEconomy,
  triggerStreamChallenge,
} from '../domain/engine.ts';
import {
  DARES,
  DARE_HEARD,
  DARE_SPEECH,
  dareStreakMultiplier,
  pickDareOrigin,
  HER_DARE_BONUS,
  HER_DARE_LINES,
  HER_DARE_AFTERGLOW,
  HER_HINTS,
  type DareOrigin,
  dareClock,
  dareEvent,
  dareProgressRatio,
  dareRemainingMs,
  pickDare,
  startDare,
  type DareState,
} from '../domain/dares.ts';
import {
  WISHES,
  WISH_WINDOW_MS,
  initialPressure,
  nextAskGapMs,
  nextCarry,
  nextResistance,
  pickWish,
  pressureDecay,
  pressureLevel,
  pressureReady,
  pressureTap,
  resolveWish,
  wishPayoff,
  type PressureState,
  type WishKind,
  type WishOutcome,
} from '../domain/chatPressure.ts';
import {
  dayFinaleSubs,
  getSubGoalStagesForDay,
  isDay3Unlocked,
  isDay4Unlocked,
  isDay5Unlocked,
  isDay6Unlocked,
  isDay8Unlocked,
  isDay9Unlocked,
  pickShySubGoalApproachLine,
  probeDay3Art,
  probeDay4Art,
  probeDay5Art,
  probeDay6Art,
  probeDay8Art,
  probeDay9Art,
} from '../domain/subGoals.ts';
import { debugGotoDayStage, debugMaxOutShop, debugSetBars, finaleSubsForDay } from '../domain/debug.ts';
import { getMicTier } from '../domain/upgrades.ts';
import { CAMERA_EMPHASIS } from '../heroine/camera.ts';
import { GAZE_AT_LENS, GAZE_AWAY } from '../heroine/gaze.ts';
import type {
  BottomTabId,
  ChallengeId,
  GameState,
  HeroineEmotion,
  SubGoalStageDef,
  SubGoalStageIndex,
  TapZoneId,
  UpgradeId,
} from '../domain/types.ts';
import type { HeroineRig } from '../heroine/HeroineRig.ts';
import { StreamStage } from '../heroine/StreamStage.ts';
import { AdminPanel, type AdminPanelApi, type AdminRigApi } from '../presentation/adminPanel.ts';
import {
  constraintLabel,
  diffTuning,
  displayValue,
  formatTuningReport,
  mergeTuning,
  parseStoredTuning,
  type RigTuning,
} from '../heroine/rigTuning.ts';
import { UiController } from '../presentation/uiController.ts';

declare global {
  interface Window {
    __pixiApp?: Application;
    __heroineRig?: HeroineRig;
    __qaFreezeTicker?: () => void;
    __qaScene?: {
      getState: () => GameState;
      getDeskMicDebug: () => unknown;
      getFaceAnchorDebug: () => { x: number; y: number; w: number; h: number };
      getActivePlateName: () => string;
      facePatchDebug: () => { plate: string; hidden: boolean };
      situationLine: (seed: number) => string;
      tapLine: (zone: TapZoneId, seed: number, stage: number, day: number) => string;
      farewellLineCount: () => number;
      isWearingDay2Outfit: () => boolean;
      getStats: () => ReturnType<typeof computeStats>;
      tapZone: (zone: TapZoneId) => void;
      zoneCenter: (zone: TapZoneId) => { x: number; y: number } | null;
      lastTapBeat: () => string | null;
      lastTapDebug: () => { zone: string; beat: string; streak: number; available: number } | null;
      hoverDebug: () => { zone: string | null; since: number };
      blushDebug: () => { level: number; heat: number; at: { x: number; y: number } | null };
      cameraDebug: () => {
        x: number;
        y: number;
        zoom: number;
        punch: number;
        emphasis: number;
        t: number;
        reduced: boolean;
      };
      dareDebug: () => { kind: string; status: string; progress: number; target: number } | null;
      lastDareDebug: () => { kind: string; won: boolean; reward: number; at: number } | null;
      setDareStreak: (n: number) => number;
      startDare: (kind: string, origin?: string) => boolean;
      dareOriginDebug: () => 'chat' | 'her';
      pressureDebug: () => {
        value: number;
        carry: number;
        resistance: number;
        level: string;
        wish: { kind: string; outcome: string; windowMs: number } | null;
        last: { kind: string; outcome: string; paid: number; at: number } | null;
        asked: number;
        performed: number;
        shy: number;
        refused: number;
        clips: number;
        nextAskInMs: number;
      };
      stokePressure: (value: number) => number;
      setBoldness: (value: number) => number;
      setResistance: (value: number) => number;
      askWishNow: () => boolean;
      herAfterglowDebug: () => number;
      attentionDebug: () => { hoverMs: number; picks: number; last: string | null; reason: string; error?: string };
      gazeAimDebug: () => { x: number; y: number } | null;
      gazeForceDebug: () => { x: number; y: number; leftMs: number } | null;
      gazeCountersDebug: () => { frames: number; forcedFrames: number; spacing: number[] };
      applyGazeNow: () => { x: number; y: number } | null;
      chatGlanceDebug: () => { glances: number; frames: number; totalFrames: number };
      pushChatLine: (text: string) => number;
      glareAtChat: () => { x: number; y: number } | null;
      /** Whether the last pushed line actually earned a glance (the QA of the flash). */
      lastChatReadDebug: () => boolean;
      returnBeatDebug: (awayMs?: number) => { greeted: boolean; awayMs: number };
      tickDebug: () => ({ frames: number; error: string | null });
      addFunds: (amount: number) => void;
      setSubscribers: (count: number) => number;
      giftSubs: (count: number) => boolean;
      setSubStage: (stage: SubGoalStageIndex) => boolean;
      buyUpgrade: (id: UpgradeId) => boolean;
      startDay2: () => boolean;
      startDay3: () => boolean;
      startDay4: () => boolean;
      startDay5: () => boolean;
      startDay6: () => boolean;
      startDay8: () => boolean;
      startDay9: () => boolean;
      isDay6Unlocked: () => boolean;
      isDay8Unlocked: () => boolean;
      isDay9Unlocked: () => boolean;
      say: (text: string) => void;
      talk: (ms: number) => void;
      muteChat: (on: boolean) => void;
      plate: () => string;
      liveDebug: () => {
        animation: string;
        animations: string[];
        art: string | null;
        fault: string | null;
        enabled: boolean;
        talkUntil: number;
        reactionUntil: number;
        lastUpdate: number;
        visible: boolean;
        now: number;
      };
      isDay5Unlocked: () => boolean;
      bikiniInfo: () => { unlocked: boolean; plates: boolean; flashLive: boolean; day: number };
      isDay3Unlocked: () => boolean;
      isDay4Unlocked: () => boolean;
      ghostBoo: (ms?: number) => boolean;
      ghostInfo: () => { unlocked: boolean; flashLive: boolean; day: number };
      yogaInfo: () => { unlocked: boolean; plates: boolean; flashLive: boolean; day: number };
      runChallenge: (id: ChallengeId) => boolean;
      switchTab: (tab: BottomTabId) => void;
      forceBlink: () => void;
      forceFluster: () => void;
      forceEmotion: (emo: Exclude<HeroineEmotion, 'neutral'>) => void;
      resetSave: () => void;
    };
  }
}

export async function bootstrapApp(): Promise<void> {
  const isQa = new URLSearchParams(window.location.search).has('qa');

  let state: GameState = isQa
    ? createInitialState()
    : deserializeState(localStorage.getItem(SAVE_STORAGE_KEY));

  let lastPlayerInteractionMs = performance.now();
  /**
   * The admin panel can hold the save back, so "let me look at the finale plate" never overwrites a
   * real run's progress. It is a session flag on purpose: reload and normal saving is back.
   */
  let adminSaveSuppressed = false;
  let adminPanel: AdminPanel | null = null;
  /** Day whose "the goal is closed" hint the chat already got — see the note in syncAll. */
  let finaleAnnouncedDay = 0;
  let idleTeaseCounter = 0;
  /** She keeps commenting on the stream: idle stares AND live numbers, never over a celebration. */
  let lastCelebrationMs = 0;
  let nextRemarkAtMs = performance.now() + 17000;

  const ui = new UiController();
  ui.init();

  const stageHost = document.getElementById('stream-stage-host')!;
  const stage = new StreamStage();
  await stage.mount(stageHost);
  stage.setSubStage(state.displayedSubStage, false);
  // She reads the chat. Every line the player can actually see land pulls her head to the column
  // for a beat (rate-limited inside the stage), which is the cheapest possible way to make a fixed
  // plate feel like a person sitting in front of a screen.
  // ...but never over a challenge: those seconds are hers and the player's, and a chat line landing
  // mid-eyeline would drag her gaze off the face the dare just asked the player to hold.
  ui.onChatPushed = () => {
    if (document.body.classList.contains('dare-live')) return false;
    return stage.glareAtChat();
  };

  // ---- The rig can only ever cost us the rig -------------------------------------------------
  // The skeleton draws inside the game's own Pixi stage, on the game's own clock. If anything about
  // it throws while a frame is being drawn — a texture that is not decoded yet, a mesh rebuild on a
  // slow phone — Pixi's ticker stops rescheduling itself and the player gets a black canvas with the
  // HUD still on top of it. Nobody can read a console on a phone, so this page heals itself: drop
  // the rig, restart the loop, repaint, and say why on screen.
  const RIG_OFF_KEY = 'mt_rig_off_v2';
  const readFlag = (key: string): string | null => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null; // private mode / blocked storage: a missing flag, not a crash
    }
  };
  const writeFlag = (key: string, value: string | null): void => {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } catch {
      /* storage is a convenience here, never a requirement */
    }
  };

  const rigFaults: string[] = [];
  const rigBanner = document.createElement('div');
  rigBanner.id = 'rig-fault';
  rigBanner.className = 'rig-fault hidden';
  rigBanner.innerHTML =
    '<b>живой риг отключён — игра на плоских артах</b><span data-reason></span>' +
    '<button type="button" aria-label="Скрыть">✕</button>';
  stageHost.append(rigBanner);
  let rigBannerTimer = 0;
  rigBanner.querySelector('button')?.addEventListener('click', () => rigBanner.classList.add('hidden'));

  const reportRigFault = (reason: string): void => {
    rigFaults.push(reason);
    // Remember it: a device that could not draw the skeleton should not re-learn that on every
    // reload. `?rig=1` is the deliberate exception.
    writeFlag(RIG_OFF_KEY, '1');
    const line = rigBanner.querySelector<HTMLElement>('[data-reason]');
    if (line) line.textContent = reason;
    rigBanner.classList.remove('hidden');
    window.clearTimeout(rigBannerTimer);
    rigBannerTimer = window.setTimeout(() => rigBanner.classList.add('hidden'), 15_000);
  };
  stage.onLiveFault = reportRigFault;

  /**
   * Is the render loop dead? Pixi's ticker re-requests the next frame AFTER running the callbacks,
   * so an exception leaves `started === true` with no frame pending — the exact state of a black
   * canvas that no `started` check would notice.
   */
  const tickerStalled = (): boolean => {
    const ticker = stage.app.ticker as unknown as { started: boolean; _requestId: number | null };
    return document.visibilityState === 'visible' && ticker.started && ticker._requestId === null;
  };
  const restartLoop = (): void => {
    // `start()` is a no-op while `started` is true, so the ticker has to be cycled.
    stage.app.ticker.stop();
    stage.app.ticker.start();
    stage.app.render();
  };
  const recoverRig = (where: string, error: unknown): void => {
    // Only a stalled loop is a black screen. Anything else — an image that failed, a rejected
    // promise from audio — must NOT cost the player her animated heroine.
    if (!tickerStalled()) return;
    const message = error instanceof Error ? error.message : String(error);
    const culprit = stage.liveEnabled && stage.live.currentArt !== null;
    if (stage.liveEnabled) stage.setLiveEnabled(false);
    restartLoop();
    if (culprit) reportRigFault(`${where}: ${message}`);
  };
  if (!isQa) {
    window.addEventListener('error', (e) => recoverRig('ошибка', e.error ?? e.message));
    window.addEventListener('unhandledrejection', (e) => recoverRig('промис', e.reason));
    // The swallowed case: something killed the loop without reaching a listener at all.
    window.setInterval(() => {
      if (!tickerStalled()) return;
      if (stage.liveEnabled) stage.setLiveEnabled(false);
      restartLoop();
    }, 1500);
  }

  // `?rig=0` forces flat plates, `?rig=1` forces the skeleton back on a device that gave up on it.
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get('rig') === '0') stage.setLiveEnabled(false);
  else if (urlParams.get('rig') === '1') writeFlag(RIG_OFF_KEY, null);
  else if (readFlag(RIG_OFF_KEY) === '1') stage.setLiveEnabled(false);

  // Which arts actually have a rig — asked once, from the same index the game could use.
  let riggedArts: Set<string> | null = null;
  void fetch('/rigs/index.json')
    .then((r) => (r.ok ? r.json() : null))
    .then((json: unknown) => {
      if (json && typeof json === 'object') {
        riggedArts = new Set(Object.keys(json as object));
        // Hand the list to the stage as well, so a plate without a rig never even asks for one.
        stage.riggedArts = riggedArts;
        void stage.syncLiveHeroine();
      }
    })
    .catch(() => undefined);

  const artOfPlate = (plate: string) => plate.replace(/^heroine_/, '').replace(/\.webp$/, '');

  ui.onTabChange = (tab: BottomTabId) => {
    lastPlayerInteractionMs = performance.now();
    stage.setDrawerOpen(tab !== 'stream');
  };

  /**
   * Which plate ladder the rig should wear for a saved `streamDay`. Days 3 and 4 each own a ladder,
   * and the rig falls back to the Day 2 art inside `setWardrobeDay` when that day's plates are not in
   * the build yet — so this map is about INTENT, never about availability.
   */
  const wardrobeDayOf = (streamDay: number): 1 | 2 | 3 | 4 | 5 | 6 | 8 | 9 =>
    streamDay >= 9
      ? 9
      : streamDay >= 8
        ? 8
        : streamDay >= 6
          ? 6
          : streamDay >= 5
            ? 5
            : streamDay === 4
              ? 4
              : streamDay === 3
                ? 3
                : streamDay === 2
                  ? 2
                  : 1;

  const syncAll = () => {
    const stats = computeStats(state);
    stage.setRingLampLevel(state.upgrades.ring_lamp ?? 0);
    stage.setHypeLevel(state.hype);
    stage.setMicTier(state.upgrades.desk_mic ?? 0);
    stage.rig.setBoldness(stats.boldness);
    stage.setWardrobeDay(wardrobeDayOf(state.streamDay));
    // The night gets later: the room follows the day, once, without being retuned by hand.
    sfx.setDay(state.streamDay);
    stage.setSubStage(state.displayedSubStage, false);
    ui.render(state, stats);
    // A closed day is an announcement, not a takeover: the finale card waits for the player's own
    // click (see UiController.openFinaleCard), so this only tells them the button exists. Without it
    // the HUD change is easy to miss while they are mid-click on her, and the day looks stuck.
    if (state.subscribers >= dayFinaleSubs(state.streamDay) && finaleAnnouncedDay !== state.streamDay) {
      finaleAnnouncedDay = state.streamDay;
      ui.pushChatMessage({
        id: `finale_open_${state.streamDay}_${Date.now()}`,
        author: 'StreamBot',
        color: '#ffd54f',
        badge: 'MOD',
        text: `★ День ${state.streamDay} закрыт на ${dayFinaleSubs(state.streamDay)} сабах. Эфир продолжается — карточку с переходом откроешь сам, когда накликаешься.`,
        isSystemHighlight: true,
      });
      ui.showSpeech(
        state.streamDay === 9
          ? 'Сто тридцать две тысячи, чат. Офисный день закрыт, и я даже не встала с кресла~'
          : state.streamDay === 8
          ? 'Сто тысяч, и пижама всё ещё на мне — только ниже, чем была. Финальная карточка ждёт~'
          : state.streamDay === 6
          ? 'Шестьдесят восемь тысяч! Урожай собран, чат, финальная карточка ждёт~'
          : state.streamDay === 5
          ? 'Сорок семь тысяч, и я всё ещё в кадре, развернутая ровно так, как вы просили. Карточка в углу — переходи, когда решишь~'
          : state.streamDay === 4
            ? 'Двадцать шесть тысяч, и я всё ещё сижу в кресле. Карточку держу — переходишь, когда решишь, что тебе нужнее: сон или следующий день.'
            : state.streamDay === 3
              ? 'Цель закрыта, чат, а я ещё в кадре. Кликай на здоровье — переход только когда скажешь.'
              : 'Днём я своё заработала. Не выгоняю: кликай сколько надо, а карточку я держу в углу.',
      );
    }
    if (!isQa && !adminSaveSuppressed) {
      localStorage.setItem(SAVE_STORAGE_KEY, serializeState(state));
    }
    // The console is a tool, not a load-bearing part of the game: a bug in it must not be able to
    // stop a frame from being drawn.
    try {
      adminPanel?.refresh();
    } catch (error) {
      console.warn('[admin] refresh failed (ignored)', error);
    }
  };

  const celebrateSubGoalUnlocks = (unlockedStages: SubGoalStageDef[]) => {
    if (unlockedStages.length === 0) return;
    lastCelebrationMs = performance.now();
    sfx.milestone();
    stage.playLiveMilestone();
    const latest = unlockedStages[unlockedStages.length - 1]!;
    stage.setSubStage(latest.stage, true, latest.removedItemLabel, latest.unlockEmotion);
    announce(latest.removedItemLabel, true, latest.stage);
    ui.showSpeech(latest.unlockLine, 2600);
    ui.showDonationAlert(
      `★ SUB GOAL ${latest.subsRequired} САБОВ ПРОБИТ!`,
      `${latest.removedItemLabel} • Доход вырос до x${latest.incomeMultiplier.toFixed(2)}!`,
    );

    const cascade = createSubGoalCascadeMessages(latest);
    cascade.forEach((msg, idx) => {
      if (idx === 0) {
        ui.pushChatMessage(msg);
      } else {
        window.setTimeout(() => {
          ui.pushChatMessage(msg);
        }, idx * 240);
      }
    });
  };

  // Every reaction callout the *game* makes goes through here, so QA can silence the script's
  // noise without silencing its own calls: the talk QA asks "does she answer a line", and it cannot
  // answer that if the game is answering lines of its own at the same time.
  let announceMuted = false;
  const announce = (tag: string, isFever = false, seed = 0) => {
    if (announceMuted) return;
    stage.spawnReactionCallout(tag, isFever, seed);
  };

  // What the director knows about her mood. `boldness` is the same number the rig's blush uses, so
  // the body and the face cannot disagree about how far along she is.
  stage.reactionInput = () => ({
    boldness: computeStats(state).boldness,
    hype: state.hype,
  });

  // She entertains herself and the chat notices — but only sometimes, and only when the room is
  // already talking: a chat that comments on every single head turn is a chat full of bots.
  let lastQuirkChatMs = -Infinity;
  stage.onLiveQuirk = (kind) => {
    const now = performance.now();
    if (now - lastQuirkChatMs < 18000) return;
    if (announceMuted) return;
    if (Math.random() > 0.45) return;
    lastQuirkChatMs = now;
    ui.pushChatMessage(createSelfQuirkMessage(kind, state.totalTaps + Math.floor(now / 1000), state.streamDay));
  };

  // She noticed the player staring, or noticed nobody is here. Either way the chat has something
  // to say — this is the cheapest fan-service in the game and the one that never stops working.
  stage.onAttention = (kind, zone) => {
    if (announceMuted) return;
    const now = performance.now();
    if (now - lastQuirkChatMs < 15000) return;
    lastQuirkChatMs = now;
    // "Caught" has three voices, one per zone: the chat noticing the same thing the player was
    // doing is what makes the reaction feel observed rather than scripted.
    const line: QuirkLineKind =
      kind !== 'caught'
        ? kind
        : zone === 'legs'
          ? 'caught_legs'
          : zone === 'feet'
            ? 'caught_feet'
            : 'caught_chest';
    ui.pushChatMessage(createSelfQuirkMessage(line, state.totalTaps + Math.floor(now / 1000), state.streamDay));
  };

  // Coming back. A hidden page does not tick, so an absence is a wall clock, not a countdown: she
  // notices a real one, says nothing about an alt-tab, and never greets twice inside the lockout.
  // This is the beat that keeps the room from feeling paused when the player is the one who left.
  let returnState: ReturnState = IDLE_RETURN;
  const greetReturn = (awayMs: number) => {
    const heat = stage.getBlushDebug().level;
    const lines = WELCOME_BACK_LINES[welcomeBackBand(heat)];
    const line = lines[Math.floor(Math.random() * lines.length)]!;
    lastPlayerInteractionMs = performance.now();
    ui.showSpeech(line, 2600);
    stage.playLiveTalk(Math.min(3200, 900 + line.length * 26));
    stage.rig.triggerEmotion(welcomeBackBand(heat) === 'bold' ? 'bold' : 'shy', 2000);
    if (!announceMuted) {
      ui.pushChatMessage({
        id: `return_${Date.now()}`,
        author: 'StreamBot',
        color: '#c084fc',
        badge: 'MOD',
        text: welcomeBackChatLine(awayMs),
        isSystemHighlight: true,
      });
    }
  };
  document.addEventListener('visibilitychange', () => {
    const now = performance.now();
    if (document.visibilityState === 'hidden') {
      returnState = markHidden(returnState, now);
      return;
    }
    const beat = welcomeBack(returnState, now);
    returnState = beat.state;
    if (beat.greet) greetReturn(beat.awayMs);
  });

  // The chat's dare, if one is live. One at a time, a few seconds long; every tap is fed in here so
  // the bar answers the click on the same frame, while the clock and the expiry are on the economy
  // timer below.
  let dare: DareState | null = null;
  let nextDareAtMs = performance.now() + 14000;
  let dareSeq = 0;

  const dareLabel = (state: DareState): string => {
    const def = DARES[state.kind];
    const now = def.unit === 'мс';
    const have = now ? (Math.min(state.progress, def.target) / 1000).toFixed(1) : String(state.progress);
    const need = now ? (def.target / 1000).toFixed(1) : String(def.target);
    return `${have} / ${need} ${now ? 'с' : 'тапов'}`;
  };

  let lastDareKind: DareState['kind'] | null = null;
  /** Who set the dare that is on the chip right now, and who set the one before it. */
  let dareOrigin: DareOrigin = 'chat';
  let lastDareOrigin: DareOrigin | null = null;

  /** The payout multiplier of the dare on screen: the streak always, her bonus only when she asked. */
  const dareMultiplier = (origin: DareOrigin): number =>
    dareStreakMultiplier(dareStreak) * (origin === 'her' ? HER_DARE_BONUS : 1);

  const showDareChip = (origin: DareOrigin): void => {
    const def = DARES[dare!.kind];
    const mult = dareMultiplier(origin);
    const streakLabel = dareStreak > 0 || origin === 'her' ? `×${Number(mult.toFixed(2))}` : '';
    // Her dare is not the chat's task in another colour: the instruction itself is hers.
    ui.showDare(origin === 'her' ? HER_HINTS[def.kind] : def.hint, dareLabel(dare!), streakLabel, origin === 'her');
  };

  const serveDare = (nowMs: number): void => {
    if (dare) return;
    dareSeq += 1;
    const stats = computeStats(state);
    // Banning the previous kind is what keeps two dares from reading as a script.
    const kind = pickDare(lastDareKind, stats.boldness, Math.random, state.streamDay);
    lastDareKind = kind;
    // Who asks. The chat teaches the verb; once there is heat and a streak, she takes it over.
    dareOrigin = pickDareOrigin({
      seq: dareSeq,
      streak: dareStreak,
      boldness: stats.boldness,
      lastOrigin: lastDareOrigin,
      random: Math.random,
    });
    lastDareOrigin = dareOrigin;
    dare = startDare(kind, nowMs);
    const def = DARES[kind];
    showDareChip(dareOrigin);
    sfx.dareAsk();
    if (dareOrigin === 'her') {
      // Her own dare is the one beat where she is not answering anybody: no "what?" face, no
      // sideways glance at the chat — she looks at the player and stays looking.
      stage.playLiveReaction('lean_in');
      stage.rig.triggerEmotion('tease', 2200);
      stage.playLiveTalk(1900);
      ui.showSpeech(HER_DARE_LINES.ask[Math.floor(Math.random() * HER_DARE_LINES.ask.length)]!, 2200);
    } else {
      // She *hears* the chat. Without this the dare is a HUD timer; with it, it is a request she
      // answered out loud — and her answer is the thing that makes the chip make sense.
      stage.playLiveReaction(state.streamDay >= 2 || dareStreak > 0 ? 'turn' : 'sway');
      stage.playLiveTalk(1500);
      ui.showSpeech(DARE_HEARD[Math.floor(Math.random() * DARE_HEARD.length)]!, 2000);
    }
    if (!announceMuted) {
      ui.pushChatMessage(
        createDareMessage('started', dareSeq + state.totalTaps, state.streamDay, def.ask, dareOrigin),
      );
    }
  };

  // --- chat pressure: the room works itself up, then spends it on her ---------------------------
  //
  // The dare above is a task the chat hands the player. This is the other half of a live room: the
  // chat piling on until it asks *her* for something, and her answer depending on how bold she is
  // and how much of her guard the room has already worn down. See `src/domain/chatPressure.ts` for
  // the rules; this is only the wiring.
  let pressure: PressureState = initialPressure(computeStats(state).boldness);
  let wish: { kind: WishKind; startedMs: number; outcome: WishOutcome } | null = null;
  let lastWishKind: WishKind | null = null;
  let wishSeq = 0;
  let nextPressureAskAtMs = performance.now() + 22000;
  let lastWishOutcome: { kind: WishKind; outcome: WishOutcome; paid: number; at: number } | null = null;
  /** QA reads this: the DOM evicts chat rows, so the count of answers is the only honest record. */
  // The chat DOM evicts rows, so what actually landed is counted here instead of read back.
  const wishSummary = { asked: 0, performed: 0, shy: 0, refused: 0, clips: 0 };

  const wishLabel = (): string => 'она думает…';

  const askWish = (nowMs: number): void => {
    if (wish || dare) return;
    wishSeq += 1;
    const stats = computeStats(state);
    const kind = pickWish(lastWishKind, stats.boldness, state.streamDay, Math.random);
    lastWishKind = kind;
    // The answer is decided now and revealed at the end of the window: the bar is suspense, not
    // input. What the *player* controls is how often this moment arrives.
    const outcome = resolveWish({
      boldness: stats.boldness,
      resistance: pressure.resistance,
      day: state.streamDay,
      random: Math.random,
    });
    const def = WISHES[kind];
    wish = { kind, startedMs: nowMs, outcome };
    wishSummary.asked += 1;
    // The room spent what it had.
    pressure = { ...pressure, value: 0 };
    ui.setPressure(0, 'quiet');
    ui.showDare(def.hint, wishLabel(), '', false, 'wish');
    ui.updateDare(0, WISH_WINDOW_MS, wishLabel());
    sfx.dareAsk();
    sfx.anticipation(WISH_WINDOW_MS);
    // The camera leans in for the length of the window and lets go as she answers. It is the only
    // hint that something is being decided: the chip says what, the frame says *she is thinking*.
    stage.emphasiseCamera(CAMERA_EMPHASIS.asking);
    stage.playLiveReaction('turn');
    stage.playLiveTalk(1300);
    ui.showSpeech(DARE_HEARD[Math.floor(Math.random() * DARE_HEARD.length)]!, 1300);
    if (!announceMuted) {
      ui.pushChatMessage(createWishMessage('ask', wishSeq + state.totalTaps, state.streamDay, def.ask));
    }
  };

  const settleWish = (nowMs: number): void => {
    if (!wish) return;
    const { kind, outcome } = wish;
    const def = WISHES[kind];
    const payoff = wishPayoff(outcome, state.streamDay);
    lastWishOutcome = { kind, outcome, paid: payoff.balance, at: nowMs };
    pressure = {
      value: 0,
      carry: nextCarry(pressure.carry, outcome),
      resistance: nextResistance(pressure.resistance, outcome),
    };
    wish = null;
    nextPressureAskAtMs = nowMs + nextAskGapMs(outcome);
    ui.hideDare(outcome === 'performs' ? 'Сделала' : outcome === 'shy' ? 'Почти' : 'Отказ');

    if (outcome === 'performs') {
      wishSummary.performed += 1;
      state = {
        ...state,
        balance: state.balance + payoff.balance,
        totalEarned: state.totalEarned + payoff.balance,
        hype: Math.min(100, state.hype + payoff.hype),
      };
      // The wish names a beat the plates actually carry — `tests/chatPressure.test.ts` keeps a new
      // wish from asking for one that no rig has.
      // The payoff of the whole loop, in the frame: this is the one moment the game is allowed a
      // proper close-up, and it is why the pressure meter was worth feeding. She looks at the lens
      // through it — a lean-in on someone watching your cursor is a zoom, the same lean on someone
      // watching *you* is the moment the whole loop was built for.
      stage.emphasiseCamera(CAMERA_EMPHASIS.closeUp);
      stage.forceGaze(GAZE_AT_LENS, 2300);
      stage.playLiveReaction(def.beat);
      stage.rig.triggerEmotion('tease', 2400);
      stage.playLiveTalk(1800);
      ui.showSpeech(def.perform, 2800);
      sfx.dareServed();
      stage.playLiveMilestone();
      announce(`♥ ЧАТ ДОЖАЛ: +${payoff.balance} ₽`, true, state.totalTaps);
      if (!announceMuted) {
        ui.pushChatMessage(createWishMessage('performs', state.totalTaps + wishSeq, state.streamDay));
        // The clip is the point of the whole loop, so it gets its own beat half a second later.
        window.setTimeout(() => {
          if (announceMuted) return;
          wishSummary.clips += 1;
          ui.pushChatMessage(createWishMessage('clip', state.totalTaps + wishSeq, state.streamDay));
        }, 520);
      }
      syncAll();
      return;
    }

    state = { ...state, hype: Math.min(100, state.hype + payoff.hype) };
    if (outcome === 'shy') {
      wishSummary.shy += 1;
      state = {
        ...state,
        balance: state.balance + payoff.balance,
        totalEarned: state.totalEarned + payoff.balance,
      };
      // She almost did it, and so does the camera: a lean that retreats faster than it went in, and
      // she looks away while it does.
      stage.emphasiseCamera(CAMERA_EMPHASIS.halfAgreed);
      stage.forceGaze(GAZE_AWAY, 1400);
      stage.playLiveReaction('shy_tuck');
      stage.rig.triggerEmotion('fluster', 2400);
      stage.playLiveTalk(1600);
      ui.showSpeech(def.shy, 2600);
      sfx.quirk();
      announce(`ЧАТ ПОЧТИ ДОЖАЛ: +${payoff.balance} ₽`, false, state.totalTaps);
    } else {
      // A no is content: she stays firm, the chat mocks the room, and the next fill is faster. She
      // does not look at you while she says it — that is the difference between a refusal and a
      // tease, and it is one number.
      wishSummary.refused += 1;
      stage.forceGaze(GAZE_AWAY, 1900);
      stage.playLiveReaction('shake');
      stage.rig.triggerEmotion('shy', 2000);
      ui.showSpeech(def.refuse, 2600);
      sfx.dareMissed();
    }
    if (!announceMuted) {
      ui.pushChatMessage(
        createWishMessage(outcome === 'shy' ? 'shy' : 'refuses', state.totalTaps + wishSeq, state.streamDay),
      );
    }
    syncAll();
  };

  let lastDareOutcome: { kind: string; won: boolean; reward: number; at: number; origin?: DareOrigin } | null =
    null;
  /** How many afterglow lines the chat actually got — QA reads this, the DOM evicts rows. */
  let herAfterglowPushes = 0;
  // How many dares in a row the player has served. The chat remembers; missing one resets it.
  let dareStreak = 0;

  const settleDare = (nowMs: number, won: boolean): void => {
    const def = DARES[dare!.kind];
    const origin = dareOrigin;
    const multiplier = won ? dareMultiplier(origin) : 1;
    const paid = Math.round(def.reward * multiplier);
    lastDareOutcome = { kind: def.kind, won, reward: won ? paid : 0, at: nowMs, origin };
    dareStreak = won ? dareStreak + 1 : 0;
    ui.hideDare(won ? 'Готово' : 'Провалено');
    dare = null;
    nextDareAtMs = nowMs + (won ? 24000 : 18000);
    if (won) {
      state = {
        ...state,
        balance: state.balance + paid,
        totalEarned: state.totalEarned + paid,
        hype: Math.min(100, state.hype + (origin === 'her' ? 10 : 6)),
      };
      // Her answer is a beat, not a toast: the milestone path is the one that presents her.
      sfx.dareServed();
      stage.playLiveMilestone();
      if (origin === 'her') {
        // Serving *her* dare is the one payout she reacts to with heat rather than with a joke.
        stage.rig.triggerEmotion('fluster', 2400);
        ui.showSpeech(HER_DARE_LINES.won[Math.floor(Math.random() * HER_DARE_LINES.won.length)]!, 2400);
      } else {
        ui.showSpeech(DARE_SPEECH.won[Math.floor(Math.random() * DARE_SPEECH.won.length)]!, 2400);
      }
      // Winning her own dare is the moment the audience loses the plot: they are watching her win
      // at her own game, and the chat says so twice instead of once. Flat timers, not a nested
      // chain — both lines are independent beats and neither should depend on the other firing.
      if (origin === 'her' && !announceMuted) {
        const pick = Math.floor(Math.random() * HER_DARE_AFTERGLOW.length);
        const lines = [
          HER_DARE_AFTERGLOW[pick]!,
          HER_DARE_AFTERGLOW[(pick + 1) % HER_DARE_AFTERGLOW.length]!,
        ];
        lines.forEach((text, i) => {
          window.setTimeout(() => {
            if (announceMuted) return;
            herAfterglowPushes += 1;
            ui.pushChatMessage({
              id: `her_dare_${Date.now()}_${i}`,
              author: 'StreamBot',
              color: '#c084fc',
              badge: 'MOD',
              text,
              isSystemHighlight: true,
            });
          }, 360 + i * 640);
        });
      }
      announce(
        `♥ ${origin === 'her' ? 'ЕЁ ЗАДАНИЕ' : 'ЧЕЛЛЕНДЖ ЧАТА'}${
          multiplier > 1 ? ` ×${multiplier.toFixed(2).replace(/0+$/, '').replace(/\.$/, '')}` : ''
        }: +${paid} ₽`,
        true,
        state.totalTaps,
      );
      syncAll();
    } else {
      sfx.dareMissed();
      stage.playLiveReaction('sway');
      ui.showSpeech(
        origin === 'her'
          ? HER_DARE_LINES.lost[Math.floor(Math.random() * HER_DARE_LINES.lost.length)]!
          : DARE_SPEECH.lost[Math.floor(Math.random() * DARE_SPEECH.lost.length)]!,
        2000,
      );
    }
    if (!announceMuted) {
      ui.pushChatMessage(createDareMessage(won ? 'done' : 'expired', state.totalTaps + dareSeq, state.streamDay));
    }
  };

  stage.onHeroineTap = (zone: TapZoneId) => {
    lastPlayerInteractionMs = performance.now();
    // A tap is the dare's only input on the frame it happens: the bar must move under the finger.
    if (dare && dare.status === 'active') {
      const before = dare;
      dare = dareEvent(dare, performance.now(), { type: 'tap', zone });
      if (dare.status === 'done') settleDare(performance.now(), true);
      else if (dare.status === 'expired') settleDare(performance.now(), false);
      else if (dare !== before) ui.updateDare(dareProgressRatio(dare), dareRemainingMs(dare, performance.now()), dareLabel(dare));
    }
    // The room feeds on every tap, not only on the ones a dare counted. A full meter is spent on
    // the spot: the ask has to feel like the answer to *this* tap, not to a poll that found it.
    pressure = pressureTap(pressure, state.hype / 100);
    if (pressureReady(pressure) && !wish && !dare && performance.now() >= nextPressureAskAtMs) {
      askWish(performance.now());
    }
    // Sound first, before any of the bookkeeping: the click has to land on the frame the player
    // clicked, and everything below this line can allocate.
    sfx.tap(state.hype / 100);
    const outcome = applyTap(state, zone);
    state = outcome.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);

    const isFever = state.hype >= 72;
    const isFeverTrigger = isFever && state.totalTaps % 4 === 0;

    // Day 3 tap gimmick: a «Бу!» and the sheet flashes up for a beat (crossfade to the reveal plate),
    // and the chat explodes with clips like any decent haunt would.
    const isBoo = state.streamDay === 3 && state.totalTaps % 3 === 0;
    // Yoga day owns the same crossfade: every third tap holds the finale frame for a beat and she asks
    // the chat «Готово?». The plate swap is the joke, so the copy never claims a garment moved.
    const isDone = state.streamDay === 4 && state.totalTaps % 3 === 0;
    const booFlashed =
      isBoo || isDone ? stage.triggerGhostBoo(state.hype >= 72 ? 700 : 480) : false;
    if (booFlashed && isDone) {
      ui.showSpeech(DAY4_DONE_LINES[state.totalTaps % DAY4_DONE_LINES.length]!);
      announce('♥ ГОТОВО? ЧАТ В КЛИПАХ!', true, state.totalTaps);
      ui.pushChatMessage(createZoneBurstMessage(zone, state.displayedSubStage, state.totalTaps, 4));
    } else if (booFlashed) {
      ui.showSpeech(GHOST_BOO_LINES[state.totalTaps % GHOST_BOO_LINES.length]!);
      announce('♥ БУ! ЧАТ В КЛИПАХ!', true, state.totalTaps);
      ui.pushChatMessage(createZoneBurstMessage(zone, state.displayedSubStage, state.totalTaps, 3));
    } else if (isFeverTrigger) {
      stage.rig.triggerArchStretch(afterStats.boldness >= 60 ? 'bold' : 'fluster');
      ui.showSpeech(pickFeverOverheatLine(zone, state.displayedSubStage, state.totalTaps, state.streamDay));
    } else if (state.streamDay >= 2 && state.totalTaps % 2 === 1) {
      // Day 2/3: every tap gets an answer from her, tuned to the stage she is actually on.
      ui.showSpeech(pickStageTapLine(zone, state.totalTaps, state.displayedSubStage, state.streamDay));
    } else {
      ui.showSpeech(outcome.line);
    }

    if (state.totalTaps % 2 === 0 || isFeverTrigger) {
      announce(
        pickReactionCalloutTag(zone, isFever, state.totalTaps),
        isFeverTrigger,
        state.totalTaps,
      );
    }

    if (outcome.gainedOrganicSubs > 0) {
      ui.pushChatMessage(
        createSubNotificationMessage(outcome.gainedOrganicSubs, false, state.subscribers),
      );
      if (outcome.newlyUnlockedSubStages.length === 0) {
        const shyLine = pickShySubGoalApproachLine(afterStats.nextSubGoalDef, state.subscribers);
        if (shyLine) {
          stage.rig.triggerEmotion(afterStats.boldness < 60 ? 'shy' : 'tease', 1900);
          ui.showSpeech(shyLine);
        }
      }
    }

    if (outcome.newlyUnlockedSubStages.length > 0) {
      celebrateSubGoalUnlocks(outcome.newlyUnlockedSubStages);
    } else {
      if (isFeverTrigger || state.totalTaps % 7 === 0) {
        ui.pushChatMessage(
          createViralClipChatMessage(zone, afterStats.onlineViewers, state.totalTaps, state.streamDay),
        );
      } else if (state.totalTaps % 2 === 1 || outcome.triggeredDonationAlert) {
        ui.pushChatMessage(
          createZoneBurstMessage(zone, state.displayedSubStage, state.totalTaps, state.streamDay),
        );
      }

      if (outcome.triggeredDonationAlert) {
        sfx.donation();
        stage.playLiveDonation();
        ui.showDonationAlert(
          `★ ГОРЯЧИЙ ДОНАТ +${outcome.earned} ₽`,
          '«Не прикрывайся, ты сводишь весь чат с ума! ♥»',
        );
        ui.pushChatMessage(createDonationChatMessage(outcome.earned, state.totalTaps, state.streamDay));
      }
    }

    for (const m of outcome.newlyUnlockedMilestones) {
      ui.pushChatMessage({
        id: `ms_${m.id}`,
        author: 'StreamBot',
        color: '#c084fc',
        badge: 'MOD',
        text: `Достигнута цель онлайна: ${m.title}! :Overheat: :Pog: :SubHype:`,
        isSystemHighlight: true,
      });
    }

    syncAll();
    return { earned: outcome.earned, alert: outcome.triggeredDonationAlert };
  };

  ui.onGiftSubs = (count: number) => {
    lastPlayerInteractionMs = performance.now();
    const res = buyGiftSubs(state, count);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);

    ui.pushChatMessage(createSubNotificationMessage(count, true, state.subscribers));

    if (res.newlyUnlockedSubStages.length > 0) {
      celebrateSubGoalUnlocks(res.newlyUnlockedSubStages);
    } else {
      const emo: Exclude<HeroineEmotion, 'neutral'> =
        afterStats.boldness < 50 ? 'shy' : afterStats.boldness < 78 ? 'fluster' : 'tease';
      stage.rig.triggerTapReaction('chest', emo);
      announce(`+${count} САБ ♥`, count >= 5, state.subscribers);
      const shyLine = pickShySubGoalApproachLine(
        afterStats.nextSubGoalDef,
        state.subscribers + count,
      );
      ui.showSpeech(
        shyLine ??
          `Ого, ещё +${count} подарочных сабов в чат! Вы меня совсем разбалуете, спонсоры~ ★ ♥`,
      );
      if (count >= 5) {
        ui.showDonationAlert(
          `★ ПОДАРЕНО ${count} ПОДПИСОК`,
          `VIP_Sponsor разгоняет фансервис! Всего: ${state.subscribers} сабов`,
        );
      }
      if (count >= 50) {
        // Mass drops are a channel event: the chat echoes it the way Twitch does on a 50+ gift run.
        ui.pushChatMessage({
          id: `legion_${state.subscribers}`,
          author: 'StreamBot',
          color: '#ffd54f',
          badge: 'MOD',
          text:
            count >= 100
              ? `ПОЛНЫЙ ЗАХВАТ ЧАТА: +${count} сабов одним дропом! Мия уже не знает, куда деть руки :AWOOGA: :SubHype:`
              : `ТЯЖЁЛЫЙ ЛЕГИОН: +${count} сабов! Мия, держись, это только начало :Pog: :SubHype:`,
          isSystemHighlight: true,
        });
        stage.rig.triggerArchStretch('bold');
      }
    }

    for (const m of res.newlyUnlockedMilestones) {
      ui.pushChatMessage({
        id: `ms_${m.id}`,
        author: 'StreamBot',
        color: '#c084fc',
        badge: 'MOD',
        text: `Достигнута цель онлайна: ${m.title}! :AWOOGA: :Pog: :SubHype:`,
        isSystemHighlight: true,
      });
    }
    syncAll();
  };

  ui.onSelectSubStage = (targetStage: SubGoalStageIndex) => {
    lastPlayerInteractionMs = performance.now();
    const res = selectDisplayedSubStage(state, targetStage);
    if (!res.ok) return;
    state = res.state;
    stage.setSubStage(state.displayedSubStage, true);
    syncAll();
  };

  ui.onBuyUpgrade = (id: UpgradeId) => {
    lastPlayerInteractionMs = performance.now();
    const res = buyUpgrade(state, id);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);
    stage.rig.triggerTapReaction(
      'chest',
      id === 'webcam_focus' || id === 'ring_lamp' ? 'shy' : 'tease',
    );
    if (id === 'desk_mic') {
      const tier = getMicTier(state.upgrades.desk_mic ?? 0);
      ui.showSpeech(tier?.reactionLine ?? UPGRADE_REACTION_LINES[id]);
      announce(
        tier ? `🎙 Тир ${tier.tier} ★` : '🎙 Микрофон ★',
        true,
        state.upgrades.desk_mic ?? 0,
      );
      ui.showDonationAlert(
        `🎙 МИКРОФОН ТИР ${state.upgrades.desk_mic ?? 0} НА СТОЛЕ!`,
        tier?.modelName ?? 'Новый микрофон!',
      );
    } else {
      ui.showSpeech(UPGRADE_REACTION_LINES[id]);
    }
    ui.pushChatMessage(createUpgradeChatMessage(id));
    syncAll();
  };

  // Every farewell beat of the Day 1 finale: a viewer goodbye in chat + a shy wave.
  ui.onFarewellBeat = (index: number) => {
    ui.pushChatMessage(createFarewellChatMessage(index, state.streamDay));
    // Which day is closing decides the beat count, the emotion curve and the last callout.
    const beats =
      state.streamDay === 9
        ? DAY9_FAREWELL_LINES.length
        : state.streamDay === 8
        ? DAY8_FAREWELL_LINES.length
        : state.streamDay === 6
        ? DAY6_FAREWELL_LINES.length
        : state.streamDay === 5
        ? DAY5_FAREWELL_LINES.length
        : state.streamDay === 4
          ? DAY4_FAREWELL_LINES.length
        : state.streamDay === 3
          ? DAY3_FAREWELL_LINES.length
          : state.streamDay === 2
            ? DAY2_FAREWELL_LINES.length
            : DAY1_FAREWELL_LINES.length;
    // Days 3 and 4 close on a wink, not on a blush: by now she likes being watched.
    stage.rig.triggerEmotion(
      state.streamDay >= 3 ? 'bold' : index >= beats - 2 ? 'tease' : 'shy',
      2300,
    );
    if (index === beats - 1) {
      announce(
        state.streamDay === 4
          ? '♥ ЙОГА-ДЕНЬ ЗАКРЫТ!'
          : state.streamDay === 3
            ? '♥ КОСПЛЕЙ-ДЕНЬ ЗАКРЫТ!'
            : '♥ ПОКА-ПОКА, ЧАТ!',
        true,
        index,
      );
    }
  };

  ui.onStartDay2 = () => {
    lastPlayerInteractionMs = performance.now();
    if (state.streamDay === 8) {
      startDay9Flow();
      return;
    }
    if (state.streamDay === 6) {
      startDay8Flow();
      return;
    }
    if (state.streamDay === 5) {
      startDay6Flow();
      return;
    }
    if (state.streamDay === 4) {
      startDay5Flow();
      return;
    }
    if (state.streamDay === 3) {
      startDay4Flow();
      return;
    }
    if (state.streamDay === 2) {
      startDay3Flow();
      return;
    }
    const res = startDay2(state);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);
    stage.setWardrobeDay(2);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY2_OPENING_LINE);
    // Day 2 arc: she is mortified about yesterday, the chat instantly starts provoking her.
    DAY2_SHAME_LINES.forEach((line, i) => {
      window.setTimeout(() => {
        // The arc is timed across ~20s, so a day change (the admin jump does exactly that) must cut it
        // off: Day 2's "I'm still blushing about yesterday" cannot be spoken over the bikini day.
        if (state.streamDay !== 2) return;
        ui.showSpeech(line);
        ui.pushChatMessage(createDay2ProvocationChatMessage(i));
        stage.rig.triggerEmotion(i % 2 === 0 ? 'shy' : 'fluster', 2400);
        if (i === DAY2_SHAME_LINES.length - 1) {
          announce('♥ ЧАТ ПОДНАИВАЕТ!', true, i);
        }
      }, 1500 + i * 4600);
    });
    ui.pushChatMessage({
      id: `day2_${Date.now()}`,
      author: 'StreamBot',
      color: '#c084fc',
      badge: 'MOD',
      text: '★ НАЧАЛСЯ ВТОРОЙ ДЕНЬ СТРИМА! Все улучшения и вещи из Дня 1 перенесены! :SubHype: :Pog:',
      isSystemHighlight: true,
    });
    ui.showDonationAlert('★ ДЕНЬ 2 НАЧАЛСЯ!', 'Улучшения, микрофон и гардероб перенесены!');
    syncAll();
  };

  /**
   * Day 3 = cosplay day. The finale card's single "next day" button routes here once Day 2 is
   * closed; same rule as Day 2: only money, subs, upgrades, items and boldness carry over.
   */
  // Day 3 unlocks itself the moment the cosplay plates land in /art - no flag flipping needed.
  // Day 4 rides the same trick with its own four yoga plates, so the ship order of art and code is
  // irrelevant: the buttons light up as soon as the files exist.
  void Promise.all([
    probeDay3Art(),
    probeDay4Art(),
    probeDay5Art(),
    probeDay6Art(),
    probeDay8Art(),
    probeDay9Art(),
  ]).then(() => {
    syncAll();
  });

  /**
   * Day 4 = yoga day «Растяжка с Мией». Same entry shape as Day 3: the plates are already probed, the
   * ladder swaps in one call, and the day's own flash beat («Готово?») is demoed immediately so the
   * player learns the crossfade exists without reading a word about it.
   */
  const startDay4Flow = () => {
    lastPlayerInteractionMs = performance.now();
    const res = startDay4(state);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);
    stage.setWardrobeDay(4);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY4_OPENING_LINE);
    window.setTimeout(() => {
      if (stage.triggerGhostBoo(760)) {
        ui.showSpeech(DAY4_DONE_LINES[0]!);
        announce('♥ ГОТОВО? МЫ ТОЛЬКО НАЧАЛИ!', true, 0);
      }
    }, 900);
    ui.pushChatMessage({
      id: `day4_${Date.now()}`,
      author: 'StreamBot',
      color: '#c084fc',
      badge: 'MOD',
      text: '★ ДЕНЬ 4: «РАСТЯЖКА С МИЕЙ»! Коврик дома, кресло в работе, вязаный топ без бретелей :SubHype: :Pog:',
      isSystemHighlight: true,
    });
    ui.showDonationAlert('★ ДЕНЬ 4: ЙОГА!', 'Гардероб перенесён, цели обновлены, кресло закреплено!');
    syncAll();
  };

  /**
   * Day 5 = «5 бикини стрим». Same entry shape as Days 3-4 — carry the run over, swap the ladder, say the
   * opening line — minus the flash demo: this day has no reveal plate (`DAY5_FLASH_PLATE` is null), so
   * there is nothing to crossfade and `triggerGhostBoo` answers false on purpose. What the player gets
   * instead is the price list: the chat is told the goal in the same breath she is introduced in.
   */
  const startDay6Flow = () => {
    lastPlayerInteractionMs = performance.now();
    const res = startDay6(state);
    if (!res.ok) return;
    state = res.state;
    stage.rig.setBoldness(computeStats(state).boldness);
    stage.setWardrobeDay(6);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY6_OPENING_LINE);
    ui.pushChatMessage({ id: `day6_${Date.now()}`, author: 'StreamBot', color: '#c084fc', badge: 'MOD', text: '★ ДЕНЬ 6: ДЕРЕВЕНСКАЯ ДЕВОЧКА! Аванс принят, урожай ждёт :SubHype:', isSystemHighlight: true });
    ui.showDonationAlert('★ ДЕНЬ 6: ДЕРЕВЕНСКАЯ ДЕВОЧКА!', 'Новые цели и новые заявки чата!');
    syncAll();
  };

  /**
   * Day 8 = «КИГУРУМИ». Same entry shape as Days 5-6: carry the run over, swap the ladder, say the opening
   * line, and let the day's own five-stage cascade do the talking. No flash plate — the reveal IS the ladder.
   */
  const startDay8Flow = () => {
    lastPlayerInteractionMs = performance.now();
    const res = startDay8(state);
    if (!res.ok) return;
    state = res.state;
    stage.rig.setBoldness(computeStats(state).boldness);
    stage.setWardrobeDay(8);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY8_OPENING_LINE);
    ui.pushChatMessage({
      id: `day8_${Date.now()}`,
      author: 'StreamBot',
      color: '#c084fc',
      badge: 'MOD',
      text: '★ ДЕНЬ 8: «КИГУРУМИ»! Ушки подняты, молния на три зуба, ажур в щели :SubHype: :Pog:',
      isSystemHighlight: true,
    });
    ui.showDonationAlert('★ ДЕНЬ 8: КИГУРУМИ!', 'Пять кадров, одна пижама, сто тысяч сабов!');
    syncAll();
  };

  /** Day 9 = «ОФИСНАЯ СИРЕНА». Barefoot office day: the wardrobe never changes, only the pose does. */
  const startDay9Flow = () => {
    lastPlayerInteractionMs = performance.now();
    const res = startDay9(state);
    if (!res.ok) return;
    state = res.state;
    stage.rig.setBoldness(computeStats(state).boldness);
    stage.setWardrobeDay(9);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY9_OPENING_LINE);
    ui.pushChatMessage({
      id: `day9_${Date.now()}`,
      author: 'StreamBot',
      color: '#c084fc',
      badge: 'MOD',
      text: '★ ДЕНЬ 9: «ОФИСНАЯ СИРЕНА»! Блузка на одном боку, юбка на молнии, один чулок и ни одной туфли :SubHype: :Pog:',
      isSystemHighlight: true,
    });
    ui.showDonationAlert('★ ДЕНЬ 9: ОФИСНАЯ СИРЕНА!', 'Гардероб не меняется — растёт только поза!');
    syncAll();
  };

  const startDay5Flow = () => {
    lastPlayerInteractionMs = performance.now();
    const res = startDay5(state);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);
    stage.setWardrobeDay(5);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY5_OPENING_LINE);
    ui.pushChatMessage({
      id: `day5_${Date.now()}`,
      author: 'StreamBot',
      color: '#c084fc',
      badge: 'MOD',
      text: '★ ДЕНЬ 5: «5 БИКИНИ СТРИМ»! Снимать нечего — двигаем позу и придвигаем камеру :SubHype: :Pog:',
      isSystemHighlight: true,
    });
    ui.showDonationAlert('★ ДЕНЬ 5: БИКИНИ-СТРИМ!', 'Гардероб перенесён, цели обновлены, кресло снова в работе!');
    syncAll();
  };

  const startDay3Flow = () => {
    lastPlayerInteractionMs = performance.now();
    const res = startDay3(state);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);
    stage.setWardrobeDay(3);
    stage.rig.triggerEmotion('bold', 2600);
    ui.showSpeech(DAY3_OPENING_LINE);
    // The ghost day opens with one free «Бу!» so the flash mechanic is discovered immediately.
    window.setTimeout(() => {
      if (stage.triggerGhostBoo(760)) {
        ui.showSpeech(GHOST_BOO_LINES[0]!);
        announce('♥ БУ! ПРИЗРАК НА СВЯЗИ!', true, 0);
      }
    }, 900);
    ui.pushChatMessage({
      id: `day3_${Date.now()}`,
      author: 'StreamBot',
      color: '#c084fc',
      badge: 'MOD',
      text: '★ ДЕНЬ 3: «ПРИЗРАЧНАЯ СТРИМЕРША»! Простыня надета, сетка на ногах, дырки для глаз вырезаны :SubHype: :Pog:',
      isSystemHighlight: true,
    });
    ui.showDonationAlert('★ ДЕНЬ 3: ПРИЗРАК!', 'Бу! Гардероб перенесён, цели обновлены, простыня на месте!');
    syncAll();
  };

  ui.onTriggerChallenge = (id: ChallengeId) => {
    lastPlayerInteractionMs = performance.now();
    const res = triggerStreamChallenge(state, id);
    if (!res.ok) return;
    state = res.state;
    const afterStats = computeStats(state);
    stage.rig.setBoldness(afterStats.boldness);

    if (id === 'arch_stretch' || id === 'lean_mic') {
      stage.rig.triggerArchStretch('bold');
    } else {
      stage.rig.triggerTapReaction(
        res.zoneFocus,
        id === 'pose_feet' || id === 'asmr_tease' ? 'tease' : 'bold',
      );
    }

    stage.spawnTapBurst(688, 320, res.reward, true, res.zoneFocus);
    announce('ФАНСЕРВИС ★ ♥', true, Math.floor(res.reward));

    ui.pushChatMessage({
      id: `ch_${Date.now()}`,
      author: 'VIP_Donater',
      color: '#ffd54f',
      badge: 'DONATE',
      text: res.chatBurst,
      isSystemHighlight: true,
    });
    window.setTimeout(() => {
      ui.pushChatMessage(
        createViralClipChatMessage(
          res.zoneFocus,
          afterStats.onlineViewers,
          Math.floor(res.reward),
          state.streamDay,
        ),
      );
    }, 380);

    if (res.newlyUnlockedSubStages.length > 0) {
      celebrateSubGoalUnlocks(res.newlyUnlockedSubStages);
    } else {
      ui.showSpeech(res.line);
      ui.showDonationAlert(
        `★ ФАНСЕРВИС-ЧЕЛЛЕНДЖ +${res.reward} ₽`,
        `Чат в восторге и подарил +${res.gainedSubs} саб!`,
      );
    }
    syncAll();
  };

  // Seed initial subtle floating stream chat matching current clothing stage
  for (let i = 1; i <= 3; i++) {
    ui.pushChatMessage(
      createAmbientChatMessage(3, state.displayedSubStage, i * 7, state.streamDay),
    );
  }
  syncAll();

  // Uncapped elapsed-ms economy loop + spontaneous idle fourth-wall teasing!
  let lastEconomyMs = performance.now();
  window.setInterval(() => {
    const nowPerf = performance.now();
    const elapsed = nowPerf - lastEconomyMs;
    lastEconomyMs = nowPerf;
    const res = tickEconomy(state, elapsed);
    state = res.state;

    // --- the chat's dare: clock, hover, next ask ---------------------------------------------
    if (dare) {
      if (dare.status === 'active') {
        const hover = stage.getHoverDebug();
        const hoverMs = hover.zone && hover.since > 0 ? nowPerf - hover.since : 0;
        dare = dareEvent(dare, nowPerf, { type: 'hover', zone: (hover.zone as TapZoneId | null) ?? null, hoverMs });
        dare = dareClock(dare, nowPerf);
        if (dare.status === 'active') {
          ui.updateDare(dareProgressRatio(dare), dareRemainingMs(dare, nowPerf), dareLabel(dare));
        } else {
          settleDare(nowPerf, dare.status === 'done');
        }
      }
    } else if (!isQa && nowPerf >= nextDareAtMs) {
      serveDare(nowPerf);
    }

    // --- the room's pressure: her answer clock, then the meter --------------------------------
    if (wish) {
      const elapsedWish = nowPerf - wish.startedMs;
      if (elapsedWish >= WISH_WINDOW_MS) {
        settleWish(nowPerf);
      } else {
        ui.updateDare(elapsedWish / WISH_WINDOW_MS, WISH_WINDOW_MS - elapsedWish, wishLabel());
      }
    } else {
      pressure = pressureDecay(pressure, elapsed);
      sfx.setHeat(state.hype / 100);
      ui.setPressure(pressure.value, pressureLevel(pressure));
      // The chat does not interrupt a dare or a celebration with an ask of its own.
      const quietMoment =
        !dare && !isQa && nowPerf >= nextPressureAskAtMs && nowPerf - lastCelebrationMs > 5000;
      if (quietMoment && pressureReady(pressure)) askWish(nowPerf);
    }

    // Nobody tapped for ~11s -> she notices the silence. Otherwise she still reacts to the live
    // numbers every ~19s: how close the next Sub Goal is, the hype bar, the mic tier, the crowd.
    const idleFor = nowPerf - lastPlayerInteractionMs;
    if (!isQa && (idleFor > 11000 || nowPerf >= nextRemarkAtMs) && nowPerf - lastCelebrationMs > 7000) {
      lastPlayerInteractionMs = nowPerf;
      idleTeaseCounter += 1;
      const statsNow = computeStats(state);
      const situation = idleFor <= 11000 || idleTeaseCounter % 2 === 1;
      nextRemarkAtMs = nowPerf + (situation ? 18000 + (idleTeaseCounter % 3) * 3000 : 14000);
      stage.rig.triggerEmotion(
        statsNow.boldness < 45 ? 'shy' : situation ? 'fluster' : 'tease',
        2200,
      );
      ui.showSpeech(
        situation
          ? pickSituationLine({
              streamDay: state.streamDay,
              stage: state.displayedSubStage,
              subs: state.subscribers,
              nextGoalSubs: statsNow.nextSubGoalDef?.subsRequired ?? null,
              boldness: statsNow.boldness,
              hype: state.hype,
              onlineViewers: statsNow.onlineViewers,
              micTier: state.upgrades.desk_mic ?? 0,
              balance: state.balance,
              seed: idleTeaseCounter,
            })
          : pickIdleTeaseLine(state.displayedSubStage, idleTeaseCounter, state.streamDay),
      );
    }

    if (res.gainedOrganicSubs > 0) {
      ui.pushChatMessage(
        createSubNotificationMessage(res.gainedOrganicSubs, false, state.subscribers),
      );
    }
    if (res.newlyUnlockedSubStages.length > 0) {
      celebrateSubGoalUnlocks(res.newlyUnlockedSubStages);
    }
    for (const m of res.newlyUnlockedMilestones) {
      ui.pushChatMessage({
        id: `ms_${m.id}`,
        author: 'StreamBot',
        color: '#c084fc',
        badge: 'MOD',
        text: `Достигнута цель онлайна: ${m.title}! :AWOOGA: :Pog: :SubHype:`,
        isSystemHighlight: true,
      });
    }
    syncAll();
  }, 250);

  // Ambient live chat ticker scaling with onlineViewers
  let chatCounter = 4;
  const scheduleNextAmbientChat = () => {
    const viewers = computeStats(state).onlineViewers;
    const delayMs = Math.max(850, 3200 - Math.min(2200, viewers * 28));
    window.setTimeout(() => {
      chatCounter += 1;
      ui.pushChatMessage(
        createAmbientChatMessage(viewers, state.displayedSubStage, chatCounter, state.streamDay),
      );
      scheduleNextAmbientChat();
    }, delayMs);
  };
  scheduleNextAmbientChat();

  // ---- Admin panel: jump the ladder instead of replaying it -------------------------------
  // Every button routes through `src/domain/debug.ts`, i.e. through the same engine gates a real run
  // crosses, so what the panel shows is reachable state — only the grind is skipped. Hidden in QA
  // mode (?qa), where the scripts drive the very same actions over `window.__qaScene`.
  const adminApplyJump = (day: number, stageIdx: SubGoalStageIndex) => {
    const before = state;
    const res = debugGotoDayStage(before, day, stageIdx);
    state = res.state;
    const dayChanged = state.streamDay !== before.streamDay;
    if (dayChanged) {
      stage.setWardrobeDay(wardrobeDayOf(state.streamDay));
      ui.pushChatMessage({
        id: `admin_day_${Date.now()}`,
        author: 'StreamBot',
        color: '#c084fc',
        badge: 'MOD',
        text: `★ ADMIN: перемотка на День ${state.streamDay}, стадия ${state.displayedSubStage}.`,
        isSystemHighlight: true,
      });
      const openLine =
        state.streamDay === 9
          ? DAY9_OPENING_LINE
          : state.streamDay === 8
          ? DAY8_OPENING_LINE
          : state.streamDay === 6
          ? DAY6_OPENING_LINE
          : state.streamDay === 5
          ? DAY5_OPENING_LINE
          : state.streamDay === 4
            ? DAY4_OPENING_LINE
          : state.streamDay === 3
            ? DAY3_OPENING_LINE
            : state.streamDay === 2
              ? DAY2_OPENING_LINE
              : null;
      if (openLine) ui.showSpeech(openLine);
    }
    const fresh = getSubGoalStagesForDay(state.streamDay).slice(
      dayChanged ? 0 : before.unlockedSubStage + 1,
      state.unlockedSubStage + 1,
    );
    syncAll();
    if (fresh.length > 0) {
      // The real unlock sequence (crossfade, callout, alert, her line) — a jump should not look
      // flatter than earning it, otherwise the panel hides exactly the feedback the ladder needs.
      celebrateSubGoalUnlocks(fresh);
    } else {
      stage.setSubStage(state.displayedSubStage, true);
    }
    stage.app.render();
    return res.note;
  };

  // ---- Rig console ---------------------------------------------------------------------------
  // Sliders write into the runtime's live constraint values (the same channel an animation timeline
  // uses), so tuning is felt on the next breath. What survives a reload is kept in localStorage:
  // tuning that vanishes when the phone locks is not tuning, it is a demo.
  const RIG_TUNING_KEY = 'mt_admin_rig_tuning_v1';
  let rigTuning: RigTuning = parseStoredTuning(readFlag(RIG_TUNING_KEY));
  if (Object.keys(rigTuning).length > 0) stage.live.setDefaultTuning(rigTuning);
  const saveRigTuning = (): void => writeFlag(RIG_TUNING_KEY, JSON.stringify(rigTuning));

  /** Animations that are a beat, not a loop — the console should not leave her mid-shake. */
  const ONESHOT = new Set([
  'shake', 'blink', 'smile', 'talk', 'tease', 'tickle', 'gasp',
  'giggle', 'lean_in', 'hair_flip', 'arch', 'shy_tuck', 'shiver', 'settle',
]);

  const rigApi: AdminRigApi = {
    snapshot: () => {
      const docTuning = stage.live.docTuning();
      const current = stage.live.tuning();
      const constraints = Object.keys(docTuning).map((id) => ({
        id,
        label: constraintLabel(id),
        values: current[id] ?? {},
        doc: docTuning[id] ?? {},
      }));
      const plate = stage.getActivePlateName();
      const art = artOfPlate(plate);
      const stats = stage.live.stats();
      return {
        enabled: stage.liveEnabled,
        art: stage.live.currentArt,
        plateHasRig: riggedArts?.has(art) ?? false,
        animations: stage.live.animations,
        current: stage.live.currentAnimation,
        constraints,
        stats: { ...stats, fps: stage.app.ticker.FPS },
        plate,
        changes: diffTuning(current, docTuning).map(
          (c) => `${c.label} ${c.keyLabel} ${displayValue(c.key, c.from)} → ${displayValue(c.key, c.to)}`,
        ),
      };
    },
    setEnabled: (on) => {
      stage.setLiveEnabled(on);
      adminPanel?.refresh();
    },
    play: (name) => {
      stage.live.playAnimation(name, !ONESHOT.has(name));
      stage.app.render();
      adminPanel?.refresh();
    },
    setParam: (id, key, value) => {
      rigTuning = mergeTuning(rigTuning, { [id]: { [key]: value } });
      stage.live.setDefaultTuning(rigTuning);
      saveRigTuning();
      adminPanel?.refresh();
    },
    resetConstraint: (id) => {
      const docTuning = stage.live.docTuning();
      stage.live.applyTuning({ [id]: docTuning[id] ?? {} });
      const next = { ...rigTuning };
      delete next[id];
      rigTuning = next;
      saveRigTuning();
      adminPanel?.refresh();
    },
    resetAll: () => {
      rigTuning = {};
      writeFlag(RIG_TUNING_KEY, null);
      stage.live.resetTuning();
      adminPanel?.refresh();
    },
    report: () => formatTuningReport(stage.live.tuning(), stage.live.docTuning()),
  };

  const adminApi: AdminPanelApi = {
    snapshot: () => {
      const stats = computeStats(state);
      return {
        day: state.streamDay,
        stage: state.displayedSubStage,
        unlockedStage: state.unlockedSubStage,
        subs: state.subscribers,
        balance: state.balance,
        hype: state.hype,
        boldness: stats.boldness,
        viewers: stats.onlineViewers,
        incomePerSec: stats.passivePerSec,
        // What is on screen right now, flash beat included — the panel should never lie about the
        // frame you are looking at, or it reads as a broken jump.
        plate: stage.isGhostFlashing()
          ? `${stage.getActivePlateName()} → flash`
          : stage.getActivePlateName(),
        ladder: getSubGoalStagesForDay(state.streamDay).map((d) => ({
          stage: d.stage,
          label: d.shortGoalTitle,
          subs: d.subsRequired,
        })),
        finaleSubs: finaleSubsForDay(state.streamDay),
        day3Unlocked: isDay3Unlocked(),
        day4Unlocked: isDay4Unlocked(),
        day5Unlocked: isDay5Unlocked(),
        day6Unlocked: isDay6Unlocked(),
        saveSuppressed: adminSaveSuppressed,
      };
    },
    gotoDay: (day) => {
      const note = adminApplyJump(day, 0);
      if (note) ui.showSpeech(note);
    },
    gotoStage: (stageIdx) => {
      const note = adminApplyJump(state.streamDay, stageIdx);
      if (note) ui.showSpeech(note);
    },
    addSubs: (delta) => {
      state = debugSetSubscribers(state, Math.max(0, state.subscribers + delta));
      syncAll();
    },
    setSubs: (count) => {
      state = debugSetSubscribers(state, count);
      syncAll();
    },
    dayFinale: () => {
      state = debugSetSubscribers(state, finaleSubsForDay(state.streamDay));
      syncAll();
      ui.showSpeech('★ Финал дня пробит — карточка ждёт кнопкой ★ в плашке Sub Goal слева вверху.');
    },
    addFunds: (amount) => {
      state = { ...state, balance: state.balance + amount, totalEarned: state.totalEarned + Math.max(0, amount) };
      syncAll();
    },
    maxOutShop: () => {
      const res = debugMaxOutShop(state);
      state = res.state;
      syncAll();
      stage.app.render();
      ui.showSpeech(
        res.levels > 0
          ? `★ Магазин выкуплен: +${res.levels} уровней за ${Math.round(res.spent).toLocaleString('ru-RU')} ₽.`
          : 'Магазин уже выкуплен до последней полки.',
      );
    },
    setBars: (hype, boldness) => {
      state = debugSetBars(state, hype, boldness);
      stage.rig.setBoldness(computeStats(state).boldness);
      stage.setHypeLevel(state.hype);
      syncAll();
      stage.app.render();
    },
    ghostBoo: () => {
      // The same button drives both flash gimmicks: the rig picks the plate for the live day.
      if (state.streamDay === 4) {
        if (stage.triggerGhostBoo(650)) ui.showSpeech(DAY4_DONE_LINES[0]!);
        else ui.showSpeech('«Готово?» живёт в Дне 4 — прыгни туда кнопкой «4».');
        return;
      }
      if (stage.triggerGhostBoo(650)) ui.showSpeech(GHOST_BOO_LINES[0]!);
      else ui.showSpeech('«Бу!» живёт только в Дне 3 — прыгни туда кнопкой «День 3».');
    },
    forceEmotion: (emo) => {
      stage.rig.triggerEmotion(emo, 3500);
      stage.rig.update(120);
      stage.app.render();
    },
    forceBlink: () => {
      stage.rig.triggerBlink();
      stage.rig.update(95);
      stage.app.render();
    },
    // The admin console's version of a tap goes through the same door as the pointer's: a debug
    // button that answers differently from the game is a debug button that lies.
    tapZone: (zone) => {
      stage.rig.triggerTapReaction(zone);
      stage.answerTapZone(zone, 688, 340);
    },
    setSaveSuppressed: (on) => {
      adminSaveSuppressed = on;
      if (!on) localStorage.setItem(SAVE_STORAGE_KEY, serializeState(state));
    },
    exportSave: () => serializeState(state),
    importSave: (raw) => {
      const trimmed = raw.trim();
      if (!trimmed) return;
      try {
        JSON.parse(trimmed) as unknown;
      } catch {
        ui.showSpeech('Это не JSON — импорт отменён, сейв не тронут.');
        return;
      }
      state = deserializeState(trimmed);
      stage.setWardrobeDay(wardrobeDayOf(state.streamDay));
      syncAll();
      ui.showSpeech('Сейв импортирован.');
    },
    resetSave: () => {
      localStorage.removeItem(SAVE_STORAGE_KEY);
      state = createInitialState();
      stage.setWardrobeDay(1);
      syncAll();
      ui.showSpeech('Сейв стёрт, День 1 начинается заново.');
    },
    rig: rigApi,
  };
  try {
    adminPanel = new AdminPanel(adminApi);
    adminPanel.init({ hidden: isQa || new URLSearchParams(window.location.search).has('noadmin') });
  } catch (error) {
    adminPanel = null;
    console.warn('[admin] panel failed to mount (game keeps running)', error);
  }

  if (isQa) {
    window.__pixiApp = stage.app;
    window.__heroineRig = stage.rig;
    // A timer that fires in up to a minute is not something a headless run can wait for.
    (window as unknown as { __stage?: unknown }).__stage = stage;
    // The audio graph is invisible by nature; QA reads its state instead of hearing it.
    (window as unknown as { __sfx?: unknown }).__sfx = sfx;
    window.__qaFreezeTicker = () => {
      stage.app.ticker.stop();
      stage.app.render();
    };
    window.__qaScene = {
      getState: () => state,
      getDeskMicDebug: () => stage.getDeskMicDebug(),
      getFaceAnchorDebug: () => stage.rig.getFaceAnchorDebug(),
      getActivePlateName: () => stage.getActivePlateName(),
      situationLine: (seed: number) => {
        const statsNow = computeStats(state);
        return pickSituationLine({
          streamDay: state.streamDay,
          stage: state.displayedSubStage,
          subs: state.subscribers,
          nextGoalSubs: statsNow.nextSubGoalDef?.subsRequired ?? null,
          boldness: statsNow.boldness,
          hype: state.hype,
          onlineViewers: statsNow.onlineViewers,
          micTier: state.upgrades.desk_mic ?? 0,
          balance: state.balance,
          seed,
        });
      },
      farewellLineCount: () =>
        state.streamDay === 9
          ? DAY9_FAREWELL_LINES.length
          : state.streamDay === 8
          ? DAY8_FAREWELL_LINES.length
          : state.streamDay === 6
          ? DAY6_FAREWELL_LINES.length
          : state.streamDay === 5
          ? DAY5_FAREWELL_LINES.length
          : state.streamDay === 4
            ? DAY4_FAREWELL_LINES.length
          : state.streamDay === 3
            ? DAY3_FAREWELL_LINES.length
            : state.streamDay === 2
              ? DAY2_FAREWELL_LINES.length
              : DAY1_FAREWELL_LINES.length,
      isWearingDay2Outfit: () => stage.rig.isWearingDay2Outfit(),
      getStats: () => computeStats(state),
      // The same path a real click takes — director, reaction, burst — so QA can assert on what
      // she actually plays instead of on a parallel implementation that only QA uses.
      tapZone: (zone: TapZoneId) => {
        stage.rig.triggerTapReaction(zone);
        stage.answerTapZone(zone, 688, 340);
      },
      zoneCenter: (zone: TapZoneId) => stage.rig.zoneCenterScreen(zone),
      lastTapBeat: () => stage.lastTapBeat,
      lastTapDebug: () => stage.lastTapDebug,
      hoverDebug: () => stage.getHoverDebug(),
      blushDebug: () => stage.getBlushDebug(),
      cameraDebug: () => stage.getCameraDebug(),
      dareDebug: () =>
        dare
          ? { kind: dare.kind, status: dare.status, progress: dare.progress, target: DARES[dare.kind].target }
          : null,
      lastDareDebug: () => lastDareOutcome,
      setDareStreak: (n) => {
        dareStreak = Math.max(0, Math.min(99, Math.floor(n)));
        return dareStreak;
      },
      startDare: (kind, origin) => {
        if (!(kind in DARES)) return false;
        dareOrigin = origin === 'her' ? 'her' : 'chat';
        lastDareOrigin = dareOrigin;
        dare = startDare(kind as DareState['kind'], performance.now());
        lastDareKind = dare.kind;
        showDareChip(dareOrigin);
        return true;
      },
      dareOriginDebug: () => dareOrigin,
      pressureDebug: () => ({
        value: Number(pressure.value.toFixed(3)),
        carry: Number(pressure.carry.toFixed(3)),
        resistance: Number(pressure.resistance.toFixed(3)),
        level: pressureLevel(pressure),
        wish: wish ? { kind: wish.kind, outcome: wish.outcome, windowMs: WISH_WINDOW_MS } : null,
        last: lastWishOutcome,
        asked: wishSummary.asked,
        performed: wishSummary.performed,
        shy: wishSummary.shy,
        refused: wishSummary.refused,
        clips: wishSummary.clips,
        nextAskInMs: Math.max(0, Math.round(nextPressureAskAtMs - performance.now())),
      }),
      // QA cannot tap thirty times through a real pointer and then wait four seconds for a verdict
      // in every scenario, so the meter and her guard are both writable from the outside.
      stokePressure: (value: number) => {
        const v = Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : 0;
        pressure = { ...pressure, value: v };
        ui.setPressure(v, pressureLevel(pressure));
        return pressure.value;
      },
      // The wish loop is decided by boldness, which normally takes a whole evening of tapping to
      // move. QA needs to stand in the middle of that arc without playing it.
      setBoldness: (value: number) => {
        const v = Number.isFinite(value) ? Math.max(0, Math.min(100, value)) : 0;
        state = { ...state, boldness: v };
        stage.rig.setBoldness(computeStats(state).boldness);
        return computeStats(state).boldness;
      },
      setResistance: (value: number) => {
        const v = Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : 0;
        pressure = { ...pressure, resistance: v };
        return pressure.resistance;
      },
      askWishNow: () => {
        askWish(performance.now());
        return wish !== null;
      },
      herAfterglowDebug: () => herAfterglowPushes,
      attentionDebug: () => stage.attentionDebug,
      gazeAimDebug: () => stage.gazeAimDebug,
      gazeForceDebug: () => stage.gazeForceDebug,
      gazeCountersDebug: () => stage.gazeCountersDebug,
      // The gaze decision without a renderer: on a software GL stack a frame can take a second, and a beat judged
      // by sampling frames is a test of the machine. This asks the scene where she is looking *now*.
      applyGazeNow: () => stage.applyGaze(performance.now()),
      chatGlanceDebug: () => stage.chatGlanceDebug,
      pushChatLine: (text) => {
        ui.pushChatMessage({ id: `qa-${Date.now()}-${Math.random()}`, author: 'qa_viewer', color: '#ff75c3', text });
        return stage.chatGlanceDebug.glances;
      },
      lastChatReadDebug: () => document.querySelectorAll('.chat-msg.read').length > 0,
      /**
       * QA cannot hide a tab on purpose, and the point of this beat is the *gate*, so the hook drives
       * the same state machine a real `visibilitychange` would: hidden at t, back with a given gap.
       */
      returnBeatDebug: (awayMs = 120_000) => {
        const now = performance.now();
        const hidden = markHidden(returnState, now - awayMs);
        const beat = welcomeBack(hidden, now);
        const greeted = beat.greet;
        if (greeted) {
          returnState = beat.state;
          greetReturn(beat.awayMs);
        }
        return { greeted, awayMs: beat.awayMs };
      },
      glareAtChat: () => {
        stage.glareAtChat(1500, true);
        stage.app.render();
        return stage.gazeAimDebug;
      },
      tickDebug: () => ({ frames: stage.frameCount, error: stage.tickError }),
      addFunds: (amount: number) => {
        state = {
          ...state,
          balance: state.balance + amount,
          totalEarned: state.totalEarned + amount,
        };
        syncAll();
      },
      setSubscribers: (count: number) => {
        state = debugSetSubscribers(state, count);
        syncAll();
        stage.app.render();
        return state.subscribers;
      },
      giftSubs: (count: number) => {
        const prevSubs = state.subscribers;
        ui.onGiftSubs?.(count);
        stage.app.render();
        return state.subscribers > prevSubs;
      },
      setSubStage: (targetStage: SubGoalStageIndex) => {
        const res = selectDisplayedSubStage(state, targetStage);
        if (!res.ok) return false;
        state = res.state;
        syncAll();
        stage.app.render();
        return true;
      },
      buyUpgrade: (id: UpgradeId) => {
        const prev = state.upgrades[id];
        ui.onBuyUpgrade?.(id);
        return state.upgrades[id] > prev;
      },
      // QA only: the same call a chat line makes, so a script can prove she speaks on THIS plate.
      // Straight to the stage, not through `announce`: a muted game must not mute the QA's own line.
      say: (text: string) => stage.spawnReactionCallout(text, false, 0),
      talk: (ms: number) => stage.playLiveTalk(ms),
      muteChat: (on: boolean) => {
        announceMuted = on;
      },
      // Which plate the stage is actually showing — the rig's own art name goes STALE the moment a
      // non-rigged plate hides it, so QA must never judge by that.
      plate: () => stage.getActivePlateName(),
      liveDebug: () => ({
        animation: stage.live.currentAnimation,
        animations: stage.live.animations,
        art: stage.live.currentArt,
        fault: stage.live.faultReason,
        enabled: stage.liveEnabled,
        talkUntil: stage.live.talkDebug.until,
        reactionUntil: stage.live.talkDebug.reactionUntil,
        lastUpdate: stage.live.talkDebug.lastUpdate,
        visible: stage.live.talkDebug.visible,
        now: performance.now(),
      }),
      isDay3Unlocked: () => isDay3Unlocked(),
      isDay4Unlocked: () => isDay4Unlocked(),
      isDay5Unlocked: () => isDay5Unlocked(),
      isDay6Unlocked: () => isDay6Unlocked(),
      startDay6: () => { startDay6Flow(); return state.streamDay === 6; },
      startDay8: () => { startDay8Flow(); return state.streamDay === 8; },
      startDay9: () => { startDay9Flow(); return state.streamDay === 9; },
      isDay8Unlocked: () => isDay8Unlocked(),
      isDay9Unlocked: () => isDay9Unlocked(),
      ghostBoo: (ms?: number) => stage.triggerGhostBoo(ms ?? 520),
      facePatchDebug: () => stage.facePatchDebug(),
      ghostInfo: () => ({
        unlocked: isDay3Unlocked(),
        flashLive: stage.hasGhostFlash(),
        day: state.streamDay,
      }),
      yogaInfo: () => ({
        unlocked: isDay4Unlocked(),
        plates: stage.rig.hasDay4Plates(),
        flashLive: stage.hasGhostFlash(),
        day: state.streamDay,
      }),
      // Day 5 reports `flashLive: false` on purpose — the day has no reveal plate, and a QA probe that
      // claimed one existed would be a lie about the ladder rather than a bug report.
      bikiniInfo: () => ({
        unlocked: isDay5Unlocked(),
        plates: stage.rig.hasDay5Plates(),
        flashLive: false,
        day: state.streamDay,
      }),
      tapLine: (zone: TapZoneId, seed: number, stage: number, day: number) =>
        pickStageTapLine(zone, seed, stage as SubGoalStageIndex, day),
      startDay3: () => {
        startDay3Flow();
        return state.streamDay === 3;
      },
      startDay4: () => {
        startDay4Flow();
        return state.streamDay === 4;
      },
      startDay5: () => {
        startDay5Flow();
        return state.streamDay === 5;
      },
      startDay2: () => {
        const prevDay = state.streamDay;
        ui.onStartDay2?.();
        return state.streamDay > prevDay;
      },
      runChallenge: (id: ChallengeId) => {
        const prevBold = state.boldness;
        ui.onTriggerChallenge?.(id);
        return state.boldness > prevBold;
      },
      switchTab: (tab: BottomTabId) => {
        ui.switchTab(tab);
      },
      forceBlink: () => {
        stage.rig.triggerBlink();
        stage.rig.update(95);
        stage.app.render();
      },
      forceFluster: () => {
        stage.rig.triggerEmotion('fluster', 3000);
        stage.rig.update(120);
        stage.app.render();
      },
      forceEmotion: (emo: Exclude<HeroineEmotion, 'neutral'>) => {
        stage.rig.triggerEmotion(emo, 3500);
        stage.rig.update(120);
        stage.app.render();
      },
      resetSave: () => {
        state = createInitialState();
        syncAll();
      },
    };
  }
}
