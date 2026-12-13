/* Баланс игры. Меняется без правки логики: game.js читает только window.BALANCE. */
window.BALANCE = {
  saveVersion: 1,

  tap: {
    base: 1,          // хайп за тап
    lightBonus: 0.7,  // + за уровень света
    heatPerTap: 0.05  // накал за тап (деликатно, не растёт от одних кликов бесконечно)
  },

  passive: {
    basePerSec: 1.1,      // пассивный хайп
    cameraBonusPerSec: 0.9,
    viewerFactor: 0.015   // вклад зрителей в пассив
  },

  subsPerHype: 0.5,   // 2 хайпа = 1 саб
  viewers: { base: 12, perDecor: 9, perHype: 0.05, decay: 0.985 },

  rewards: {
    tipsPerSub: 0.6,
    decorBonus: 0.04,   // + % чаевых за уровень декора
    confidencePerStream: 3,
    heatPerStream: 2.5,
    trustPerStream: 2,
    autonomyPerStream: 2
  },

  beats: { rewards: { hype: 18, heat: 1.2, confidence: 0.8, autonomy: 0.6 } },

  upgrades: {
    light:  { name: 'Свет',   desc: '+0.7 хайпа за тап', baseCost: 30, growth: 1.65, max: 8 },
    camera: { name: 'Камера', desc: '+0.9 пассивного хайпа', baseCost: 40, growth: 1.7, max: 8 },
    decor:  { name: 'Декор',  desc: '+9 зрителей, +4% чаевых', baseCost: 55, growth: 1.75, max: 8 }
  },

  ending: { format: 40, favorite: 70 }
};
