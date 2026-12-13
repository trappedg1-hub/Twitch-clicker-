/* Нимфа эфира — игровая логика. Без модулей и fetch: всё из window.* */
(function () {
  'use strict';

  var B = window.BALANCE;
  var D = window.GAME_DATA;
  var SAVE_KEY = 'nympha-stream-save';

  var $ = function (id) { return document.getElementById(id); };
  var el = {};

  var state = null;
  var timer = null;
  var tickAcc = 0;
  var uptime = 0;

  /* ---------------- сохранение ---------------- */

  function freshState() {
    return {
      version: B.saveVersion,
      ep: 0,
      live: false,
      hype: 0,
      subs: 0,
      totalSubs: 0,
      viewers: B.viewers.base,
      tips: 0,
      confidence: 8,
      heat: 4,
      trust: 6,
      autonomy: 5,
      light: 0, camera: 0, decor: 0,
      unlocked: 1,
      wardrobeEp: 0,
      footcamOn: false,
      beatsDone: [],
      sound: false,
      motion: 'full',
      finished: null,
      seenStart: false
    };
  }

  function save() {
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(state)); } catch (e) { /* приватный режим */ }
  }

  function load() {
    try {
      var raw = localStorage.getItem(SAVE_KEY);
      if (!raw) return null;
      var s = JSON.parse(raw);
      if (!s || s.version !== B.saveVersion) return null;
      return Object.assign(freshState(), s);
    } catch (e) { return null; }
  }

  function clearSave() {
    try { localStorage.removeItem(SAVE_KEY); } catch (e) { /* noop */ }
  }

  /* ---------------- хелперы ---------------- */

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ep() { return D.episodes[Math.min(state.ep, D.episodes.length - 1)]; }
  function epNo(n) { return pad(n); }
  function tapValue() { return B.tap.base + state.light * B.tap.lightBonus; }
  function passiveValue() {
    return B.passive.basePerSec
      + state.camera * B.passive.cameraBonusPerSec
      + state.viewers * B.passive.viewerFactor;
  }
  function upgradeCost(kind) {
    var u = B.upgrades[kind];
    var lvl = state[kind];
    return Math.round(u.baseCost * Math.pow(u.growth, lvl));
  }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }

  /* ---------------- арт: путь + запасной вариант ---------------- */

  /* Кадры героини: idle / talking / reaction на каждый эфир. */
  function artPath(kind, n) {
    var p = epNo(n);
    if (kind === 'live') return 'assets/character/live/ep' + p + '-idle.webp';
    if (kind === 'talk') return 'assets/character/live/ep' + p + '-talk.webp';
    if (kind === 'react') return 'assets/character/live/ep' + p + '-react.webp';
    if (kind === 'reveal') return 'assets/character/reveal/ep' + p + '.webp';
    if (kind === 'foot') return 'assets/footcam/ep' + p + '.webp';
    if (kind === 'thumb') return 'assets/thumbnails/ep' + p + '.webp';
    return 'assets/character/reference/canon.webp';
  }
  var FALLBACK = 'assets/character/reference/canon.webp';
  function setImg(img, src, alt) {
    if (alt) img.alt = alt;
    img.onerror = function () {
      img.onerror = null;
      if (img.src.indexOf(FALLBACK) === -1) img.src = FALLBACK;
    };
    img.src = src;
  }
  function bgPath(level) { return 'assets/backgrounds/room-0' + clamp(level, 1, 4) + '.webp'; }

  /* ---------------- отрисовка ---------------- */

  function renderAll() {
    renderStream();
    renderStats();
    renderUpgrades();
    renderWardrobe();
    renderOutfit();
  }

  /* Состояние героини: класс на сцене + нужный кадр (idle/talk/react). */
  var heroState = 'offline';
  var heroTimer = null;

  function setHeroState(name, ms) {
    heroState = name;
    var cls = el.stage.classList;
    ['is-reading', 'is-talking', 'is-shy', 'is-flirty', 'is-confident', 'is-react'].forEach(function (c) {
      cls.remove(c);
    });
    var map = {
      readingChat: 'is-reading', talking: 'is-talking', shy: 'is-shy',
      flirty: 'is-flirty', confident: 'is-confident', alertReaction: 'is-react',
      goalCelebration: 'is-react', idle: '', offline: '', footcam: ''
    };
    if (map[name]) cls.add(map[name]);

    if (state.live) {
      var kind = name === 'talking' ? 'talk' : (name === 'alertReaction' || name === 'goalCelebration') ? 'react' : 'live';
      setImg(el.stageHero, artPath(kind, ep().n), 'Героиня в образе: ' + ep().outfit);
    }
    clearTimeout(heroTimer);
    if (ms) heroTimer = setTimeout(function () { setHeroState(autoState()); }, ms);
  }

  /* Базовое состояние зависит от этапа: застенчивая -> кокетливая -> уверенная. */
  function autoState() {
    var n = ep().n;
    if (!state.live) return 'offline';
    if (n <= 4) return 'shy';
    if (n <= 9) return 'flirty';
    return 'confident';
  }

  function renderStream() {
    var e = ep();
    el.liveBadge.hidden = !state.live;
    el.hudLive.hidden = !state.live;
    el.stage.classList.toggle('is-live', state.live);
    el.idleNote.hidden = state.live || !!state.finished;
    el.subgoal.style.opacity = state.live ? '1' : '.55';
    el.streamTitle.textContent = e.title;
    el.streamSub.textContent = e.sub;
    el.subGoal.textContent = e.goal;
    el.subNow.textContent = Math.floor(state.subs);
    el.subFill.style.width = clamp(state.subs / e.goal * 100, 0, 100) + '%';
    el.chatStatus.textContent = state.live ? 'в эфире' : 'офлайн';
    el.chatStatus.classList.toggle('is-on', state.live);
    el.btnFootcam.setAttribute('aria-pressed', String(state.footcamOn));
    el.btnFootcam.disabled = !state.live;
    if (state.live) {
      setImg(el.stageHero, artPath(heroState === 'talking' ? 'talk' : 'live', e.n),
        'Героиня в образе: ' + e.outfit);
      if (heroState === 'offline') heroState = autoState();
    } else {
      setImg(el.stageHero, artPath('live', e.n), 'Героиня');
    }
    setImg(el.stageBg, bgPath(e.bg), 'Комната стримерши, эфир ' + e.n);
    syncFootcam();
  }

  function renderStats() {
    el.sHype.textContent = Math.floor(state.hype);
    el.sViewers.textContent = Math.round(state.viewers);
    el.hudViewers.textContent = '👁 ' + Math.round(state.viewers);
    el.sSubs.textContent = Math.floor(state.totalSubs);
    el.sTips.textContent = Math.floor(state.tips);
    el.sConf.textContent = Math.round(state.confidence);
    el.sHeat.textContent = Math.round(state.heat);
    var dots = el.heatDots.children;
    var on = Math.round(clamp(state.heat / 100 * dots.length, 0, dots.length));
    for (var i = 0; i < dots.length; i++) dots[i].classList.toggle('on', i < on);
  }

  /* описание текущего образа: эфир, костюм, поза, как она подаёт */
  function renderOutfit() {
    var e = ep();
    var stage = D.stage.filter(function (s) { return e.n >= s.from && e.n <= s.to; })[0];
    el.outfitEp.textContent = 'образ ' + epNo(e.n) + ' / 15';
    el.outfitName.textContent = e.outfit;
    el.outfitPose.textContent = e.pose;
    el.outfitMood.textContent = stage ? stage.blurb : '';
    var lb = B.upgrades.light;
    el.upgradesMeta.textContent = 'свет ' + state.light + '/' + lb.max;
  }

  function renderUpgrades() {
    el.upgrades.innerHTML = '';
    Object.keys(B.upgrades).forEach(function (kind) {
      var u = B.upgrades[kind];
      var lvl = state[kind];
      var cost = upgradeCost(kind);
      var maxed = lvl >= u.max;
      var li = document.createElement('li');
      li.className = 'upgrade';
      li.innerHTML =
        '<div><div class="upgrade__name">' + u.name +
        ' <span class="upgrade__lvl">ур. ' + lvl + '/' + u.max + '</span></div>' +
        '<div class="upgrade__desc">' + u.desc + '</div></div>';
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn upgrade__btn';
      btn.textContent = maxed ? 'макс' : cost + ' 💜';
      btn.disabled = maxed || state.tips < cost;
      btn.setAttribute('aria-label', 'Улучшить: ' + u.name + (maxed ? ' — максимум' : ', цена ' + cost + ' чаевых'));
      btn.addEventListener('click', function () { buyUpgrade(kind); });
      li.appendChild(btn);
      el.upgrades.appendChild(li);
    });
  }

  function renderWardrobe() {
    el.wardrobe.innerHTML = '';
    D.episodes.forEach(function (e, i) {
      var unlocked = i < state.unlocked;
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'ward' + (unlocked ? '' : ' is-locked') + (i === state.wardrobeEp ? ' is-active' : '');
      b.disabled = !unlocked;
      b.setAttribute('aria-label', 'Образ ' + e.n + ': ' + e.outfit + (unlocked ? '' : ' — закрыт'));
      var img = document.createElement('img');
      setImg(img, artPath('thumb', e.n), 'Образ ' + e.n + ': ' + e.outfit);
      b.appendChild(img);
      var n = document.createElement('span');
      n.className = 'ward__n';
      n.textContent = e.n;
      b.appendChild(n);
      if (!unlocked) {
        var lock = document.createElement('span');
        lock.className = 'ward__lock';
        lock.textContent = '🔒';
        b.appendChild(lock);
      }
      b.addEventListener('click', function () {
        state.wardrobeEp = i;
        renderWardrobe();
        chatLine('sys', 'образ ' + e.n + ' выбран: ' + e.outfit);
      });
      el.wardrobe.appendChild(b);
    });
  }

  /* ---------------- чат ---------------- */

  var NICKS = ['moonlit', 'kiska_nya', 'streamgremlin', 'vanya_hz', 'purplefox',
    'no_sleep_club', 'sofa_king', 'tea_enjoyer', 'gg_machine', 'lurker_o7',
    'softlight', 'one_more_stream'];

  function chatLine(kind, text, nick) {
    var row = document.createElement('div');
    row.className = 'msg msg--' + kind;
    if (kind === 'her') {
      var s = document.createElement('span');
      s.className = 'msg__nick';
      s.textContent = 'она';
      row.appendChild(s);
    } else if (nick) {
      var n = document.createElement('span');
      n.className = 'msg__nick';
      n.style.color = nickColor(nick);
      n.textContent = nick;
      row.appendChild(n);
    }
    row.appendChild(document.createTextNode(text));

    var list = el.chatList;
    var atBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 60;
    list.appendChild(row);
    while (list.children.length > 120) list.removeChild(list.firstChild);
    if (atBottom) list.scrollTop = list.scrollHeight;
    el.chatCount.textContent = String(list.children.length);
  }

  function nickColor(nick) {
    var h = 0;
    for (var i = 0; i < nick.length; i++) h = (h * 31 + nick.charCodeAt(i)) % 360;
    return 'hsl(' + h + ',70%,72%)';
  }

  function chatRandom(pool) {
    var arr = pool;
    chatLine('chat', arr[Math.floor(Math.random() * arr.length)], NICKS[Math.floor(Math.random() * NICKS.length)]);
  }

  /* ---------------- частицы ---------------- */

  function particle(x, y, text) {
    if (state.motion === 'reduced') return;
    var p = document.createElement('span');
    p.className = 'particle';
    p.textContent = text || '+1 хайп';
    p.style.left = x + 'px';
    p.style.top = y + 'px';
    p.style.transform = 'translate(-50%, 0)';
    el.particles.appendChild(p);
    setTimeout(function () { p.remove(); }, 950);
  }

  /* ---------------- клик ---------------- */

  function tap(ev) {
    if (!state.live) return;
    var rect = el.stage.getBoundingClientRect();
    var x = (ev && ev.clientX ? ev.clientX - rect.left : rect.width / 2);
    var y = (ev && ev.clientY ? ev.clientY - rect.top : rect.height * 0.4);

    var gain = tapValue();
    addHype(gain);
    state.heat = clamp(state.heat + B.tap.heatPerTap, 0, 100);

    state.viewers = clamp(state.viewers + 0.15, 5, 100000);
    particle(x, y, '+' + (Math.round(gain * 10) / 10) + ' хайп');

    el.stage.classList.add('is-bounce');
    setTimeout(function () { el.stage.classList.remove('is-bounce'); }, 170);

    if (Math.random() < 0.22) chatRandom(D.chatPool.tap);
    if (Math.random() < 0.3) setHeroState('alertReaction', 500);
    renderStats();
    renderUpgrades();
    save();
  }

  function addHype(v) {
    state.hype += v;
    state.subs += v * B.subsPerHype;
    checkBeats();
    if (state.subs >= ep().goal) endStream();
  }

  function checkBeats() {
    var goal = ep().goal;
    var pct = state.subs / goal;
    D.beats.forEach(function (b, i) {
      if (pct >= b.at && state.beatsDone.indexOf(i) === -1) {
        state.beatsDone.push(i);
        openBeat(b);
      }
    });
  }

  function openBeat(b) {
    var m = modal();
    m.innerHTML =
      '<h2>' + b.prompt + '</h2>' +
      '<p>Решение за ней. Любой вариант поддерживает эфир — отказаться от своей границы она не может.</p>' +
      '<div class="modal__options"></div>';
    var box = m.querySelector('.modal__options');
    b.options.forEach(function (o) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'modal__opt';
      btn.innerHTML = '<b>' + o.label + '</b><span>' + o.reply + '</span>';
      btn.addEventListener('click', function () {
        closeModal();
        chatLine('her', o.reply);
        setHeroState('talking', 2600);
        chatRandom(D.chatPool.beat);
        var r = B.beats.rewards;
        addHype(r.hype);
        state.heat = clamp(state.heat + r.heat, 0, 100);
        state.confidence = clamp(state.confidence + r.confidence, 0, 100);
        state.autonomy = clamp(state.autonomy + r.autonomy, 0, 100);
        if (b.kind === 'foot') { state.footcamOn = true; syncFootcam(); }
        renderStats();
        save();
      });
      box.appendChild(btn);
    });
    chatLine('sys', 'чат предложил: ' + b.prompt.toLowerCase());
  }

  /* ---------------- эфир ---------------- */

  function startStream() {
    if (state.live) return;
    state.live = true;
    state.hype = 0;
    state.subs = 0;
    state.beatsDone = [];
    uptime = 0;
    var e = ep();
    chatLine('sys', 'эфир ' + e.n + ' начался: ' + e.title);
    chatLine('her', e.lines[0]);
    for (var i = 0; i < 2; i++) chatRandom(e.chat);
    renderAll();
    renderStats();
    setHeroState(autoState());
    save();
    tick();
  }

  function endStream() {
    if (!state.live) return;
    state.live = false;
    var e = ep();
    var reward = Math.round(10 + state.subs * B.rewards.tipsPerSub * (1 + state.decor * B.rewards.decorBonus));
    state.tips += reward;
    state.totalSubs += Math.floor(state.subs);
    state.confidence = clamp(state.confidence + B.rewards.confidencePerStream, 0, 100);
    state.heat = clamp(state.heat + B.rewards.heatPerStream, 0, 100);
    state.trust = clamp(state.trust + B.rewards.trustPerStream, 0, 100);
    state.autonomy = clamp(state.autonomy + B.rewards.autonomyPerStream, 0, 100);
    state.footcamOn = false;

    if (state.unlocked < e.n + 1) state.unlocked = Math.min(e.n + 1, D.episodes.length);
    state.wardrobeEp = Math.min(state.ep, D.episodes.length - 1);

    // короткий показ полного образа
    setImg(el.revealImg, artPath('reveal', e.n), 'Полный образ эфира ' + e.n + ': ' + e.outfit);
    el.revealCap.textContent = e.outfit;
    el.reveal.hidden = false;
    setHeroState('goalCelebration', 1500);
    chatLine('sys', 'саб-гол закрыт — ' + e.outfit);
    chatRandom(D.chatPool.sub);

    renderStats();
    renderAll();
    save();

    setTimeout(function () {
      el.reveal.hidden = true;
      showSummary(e, reward);
    }, state.motion === 'reduced' ? 400 : 2600);
  }

  function showSummary(e, reward) {
    var last = e.n >= D.episodes.length;
    var m = modal();
    m.innerHTML =
      '<h2>' + (last ? 'Сезон пройден' : 'Эфир ' + e.n + ' закрыт') + '</h2>' +
      '<p>' + e.intro + '</p>' +
      '<p style="margin-top:10px;color:var(--text)">+ ' + reward + ' 💜 чаевых · уверенность ' +
      Math.round(state.confidence) + ' · накал ' + Math.round(state.heat) + '</p>' +
      '<div class="modal__actions"></div>';
    var acts = m.querySelector('.modal__actions');

    if (last) {
      var endBtn = document.createElement('button');
      endBtn.type = 'button';
      endBtn.className = 'btn btn--primary';
      endBtn.textContent = 'Смотреть финал';
      endBtn.addEventListener('click', function () { closeModal(); showEnding(); });
      acts.appendChild(endBtn);
    } else {
      var next = document.createElement('button');
      next.type = 'button';
      next.className = 'btn btn--primary';
      next.textContent = 'Дальше: ' + D.episodes[e.n].title;
      next.addEventListener('click', function () {
        closeModal();
        state.ep = e.n;                       // ep — индекс (n-1), e.n — номер
        state.hype = 0; state.subs = 0; state.beatsDone = [];
        renderAll(); renderStats(); save();
        startStream();
      });
      acts.appendChild(next);
    }
    var stay = document.createElement('button');
    stay.type = 'button';
    stay.className = 'btn';
    stay.textContent = 'В гардероб';
    stay.addEventListener('click', function () { closeModal(); });
    acts.appendChild(stay);
  }

  function showEnding() {
    var key = 'format';
    if (state.confidence >= B.ending.favorite && state.autonomy >= B.ending.format) key = 'nymph';
    else if (state.confidence >= B.ending.format) key = 'favorite';
    var e = D.endings[key];
    state.finished = key;
    save();
    var m = modal();
    m.innerHTML =
      '<h2>' + e.title + '</h2>' +
      '<p>' + e.text + '</p>' +
      '<p style="margin-top:12px">Уверенность ' + Math.round(state.confidence) +
      ' · накал ' + Math.round(state.heat) + ' · самостоятельность ' + Math.round(state.autonomy) + '</p>' +
      '<div class="modal__actions"><button class="btn btn--primary" id="end-restart" type="button">Начать сезон заново</button></div>';
    m.querySelector('#end-restart').addEventListener('click', function () {
      closeModal();
      resetGame();
    });
  }

  /* ---------------- улучшения и foot-cam ---------------- */

  function buyUpgrade(kind) {
    var cost = upgradeCost(kind);
    if (state.tips < cost || state[kind] >= B.upgrades[kind].max) return;
    state.tips -= cost;
    state[kind] += 1;
    if (kind === 'decor') state.viewers = clamp(state.viewers + B.viewers.perDecor, 5, 100000);
    chatLine('sys', B.upgrades[kind].name + ' → уровень ' + state[kind]);
    renderStats();
    renderUpgrades();
    save();
  }

  function syncFootcam() {
    var show = state.live && state.footcamOn;
    el.footcam.hidden = !show;
    if (show) setImg(el.footcamImg, artPath('foot', ep().n), 'Foot-cam: обувь образа ' + ep().n);
  }

  /* ---------------- такт ---------------- */

  function tick() {
    clearInterval(timer);
    timer = setInterval(function () {
      if (!state.live) { clearInterval(timer); return; }

      uptime++;
      el.hudUptime.textContent = pad(Math.floor(uptime / 60)) + ':' + pad(uptime % 60);

      tickAcc += 1;
      var p = passiveValue();
      state.hype += p;
      state.subs += p * B.subsPerHype;
      state.tips += p * 0.05 * (1 + state.decor * B.rewards.decorBonus);

      var drift = (Math.sin(tickAcc / 7) * 0.9 + (Math.random() - 0.45) * 0.8);
      state.viewers = clamp(state.viewers * 0.999 + drift + state.hype * 0.0004, 5, 100000);

      if (tickAcc % 9 === 0) chatRandom(ep().chat);
      if (tickAcc % 17 === 0) {
        chatLine('her', ep().lines[1 + Math.floor(Math.random() * (ep().lines.length - 1))]);
        setHeroState('talking', 3200);
      }
      if (tickAcc % 13 === 0) setHeroState('readingChat', 1400);

      checkBeats();
      if (state.subs >= ep().goal) { endStream(); return; }

      renderStats();
      renderUpgrades();
      if (tickAcc % 5 === 0) save();
    }, 1000);
  }

  /* ---------------- модалки ---------------- */

  function modal() {
    el.modalRoot.hidden = false;
    el.modalRoot.innerHTML = '';
    var m = document.createElement('div');
    m.className = 'modal';
    m.setAttribute('role', 'dialog');
    m.setAttribute('aria-modal', 'true');
    el.modalRoot.appendChild(m);
    return m;
  }
  function closeModal() {
    el.modalRoot.hidden = true;
    el.modalRoot.innerHTML = '';
  }

  function openSettings() {
    var m = modal();
    var key = 'nympha-stream-save';
    var saved = state.finished ? 'сезон пройден (' + D.endings[state.finished].title + ')' :
      'эфир ' + (state.ep + 1) + ' из 15';
    m.innerHTML =
      '<h2>Настройки</h2>' +
      '<p>Прогресс: ' + saved + '. Автосохранение в этом браузере, ключ <code>' + key + '</code>.</p>' +
      '<div class="modal__options">' +
      '<button class="modal__opt" id="set-sound" type="button"><b>Звук: ' + (state.sound ? 'вкл' : 'выкл') + '</b><span>Короткие эффекты клика и подписки</span></button>' +
      '<button class="modal__opt" id="set-motion" type="button"><b>Движение: ' + (state.motion === 'reduced' ? 'уменьшено' : 'полное') + '</b><span>Отключает bounce и частицы</span></button>' +
      '<button class="modal__opt" id="set-reset" type="button"><b>Сбросить прогресс</b><span>Удаляет сохранение без возможности отмены</span></button>' +
      '</div>' +
      '<div class="modal__actions"><button class="btn" id="set-close" type="button">Закрыть</button></div>';

    m.querySelector('#set-close').addEventListener('click', closeModal);
    m.querySelector('#set-sound').addEventListener('click', function () {
      state.sound = !state.sound; el.btnSound.setAttribute('aria-pressed', String(state.sound));
      el.btnSound.textContent = state.sound ? '🔊' : '🔈'; save(); openSettings();
    });
    m.querySelector('#set-motion').addEventListener('click', function () {
      state.motion = state.motion === 'reduced' ? 'full' : 'reduced';
      applyMotion(); save(); openSettings();
    });
    m.querySelector('#set-reset').addEventListener('click', function () {
      var c = modal();
      c.innerHTML = '<h2>Сбросить всё?</h2><p>Эфиры, образы и студия вернутся к началу. Отменить это нельзя.</p>' +
        '<div class="modal__actions"><button class="btn btn--primary" id="cf-yes" type="button">Да, сбросить</button>' +
        '<button class="btn" id="cf-no" type="button">Отмена</button></div>';
      c.querySelector('#cf-no').addEventListener('click', closeModal);
      c.querySelector('#cf-yes').addEventListener('click', function () { closeModal(); resetGame(); });
    });
  }

  function applyMotion() {
    var reduced = state.motion === 'reduced';
    document.documentElement.setAttribute('data-motion', reduced ? 'reduced' : 'full');
    el.btnMotion.setAttribute('aria-pressed', String(reduced));
  }

  /* ---------------- запуск / сброс ---------------- */

  function bindEls() {
    el = {
      stage: $('stage'), stageBg: $('stage-bg'), stageHero: $('stage-hero'),
      liveBadge: $('live-badge'), hudLive: $('hud-live'), hudViewers: $('hud-viewers'),
      hudUptime: $('hud-uptime'), subGoal: $('subgoal-goal'), subNow: $('subgoal-now'),
      subFill: $('subgoal-fill'), subgoal: $('subgoal'),
      streamTitle: $('stream-title'), streamSub: $('stream-sub'),
      sHype: $('s-hype'), sViewers: $('s-viewers'), sSubs: $('s-subs'), sTips: $('s-tips'),
      sConf: $('s-confidence'), sHeat: $('s-heat'), heatDots: $('heat-dots'),
      upgrades: $('upgrades'), wardrobe: $('wardrobe'),
      outfitEp: $('outfit-ep'), outfitName: $('outfit-name'), outfitPose: $('outfit-pose'),
      outfitMood: $('outfit-mood'), upgradesMeta: $('upgrades-meta'),
      chatList: $('chat-list'), chatForm: $('chat-form'), chatInput: $('chat-input'),
      chatStatus: $('chat-status'), chatCount: $('chat-count'), chatToggle: $('chat-toggle'),
      chatPanel: $('chat-panel'),
      footcam: $('footcam'), footcamImg: $('footcam-img'), btnFootcam: $('btn-footcam'),
      reveal: $('reveal'), revealImg: $('reveal-img'), revealCap: $('reveal-cap'),
      idleNote: $('idle-note'), btnStart: $('btn-start'), particles: $('particles'),
      modalRoot: $('modal-root'), startScreen: $('start-screen'),
      btnSound: $('btn-sound'), btnMotion: $('btn-motion'), btnSettings: $('btn-settings'),
      btnWardrobe: $('btn-wardrobe'), channel: $('channel-name')
    };
  }

  function bindEvents() {
    el.stage.addEventListener('click', tap);
    el.stage.addEventListener('keydown', function (e) {
      if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); tap(null); }
    });
    el.btnStart.addEventListener('click', function (e) { e.stopPropagation(); startStream(); });

    el.btnFootcam.addEventListener('click', function () {
      state.footcamOn = !state.footcamOn;
      syncFootcam();
      el.btnFootcam.setAttribute('aria-pressed', String(state.footcamOn));
      chatLine('sys', state.footcamOn ? 'foot-cam включена' : 'foot-cam выключена');
      save();
    });
    el.btnWardrobe.addEventListener('click', function () {
      var target = el.wardrobe;
      if (target) {
        target.scrollIntoView({ behavior: state.motion === 'reduced' ? 'auto' : 'smooth', block: 'center' });
        if (window.innerWidth <= 1080) { el.chatPanel.classList.add('is-open'); el.chatToggle.setAttribute('aria-expanded', 'true'); }
      }
    });
    el.btnSettings.addEventListener('click', openSettings);

    el.btnSound.addEventListener('click', function () {
      state.sound = !state.sound;
      el.btnSound.setAttribute('aria-pressed', String(state.sound));
      el.btnSound.textContent = state.sound ? '🔊' : '🔈';
      el.btnSound.setAttribute('aria-label', state.sound ? 'Звук включён' : 'Звук выключен');
      save();
    });
    el.btnMotion.addEventListener('click', function () {
      state.motion = state.motion === 'reduced' ? 'full' : 'reduced';
      applyMotion(); save();
    });

    el.chatToggle.addEventListener('click', function () {
      var open = el.chatPanel.classList.toggle('is-open');
      el.chatToggle.setAttribute('aria-expanded', String(open));
    });

    el.chatForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var v = el.chatInput.value.trim();
      if (!v) return;
      chatLine('chat', v, 'ты');
      el.chatInput.value = '';
      if (state.live) addHype(1.5);
      save();
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeModal();
      if (state.live && !el.modalRoot.hidden) return;
      if ((e.key === ' ' || e.key === 'Enter') && document.activeElement === document.body) {
        e.preventDefault(); tap(null);
      }
    });
  }

  function boot(saved) {
    state = saved || freshState();
    bindEls();
    bindEvents();

    el.heatDots.innerHTML = '';
    for (var i = 0; i < 8; i++) el.heatDots.appendChild(document.createElement('i'));

    el.channel.textContent = D.channelName;
    el.btnSound.setAttribute('aria-pressed', String(state.sound));
    el.btnSound.textContent = state.sound ? '🔊' : '🔈';
    applyMotion();

    // первый эфир: короткий вводный текст в чат
    chatLine('sys', 'добро пожаловать на канал');
    renderAll();
    renderStats();

    if (!saved) {
      chatLine('chat', 'первый раз тут', NICKS[0]);
    }
  }

  function resetGame() {
    clearSave();
    clearInterval(timer);
    state = freshState();
    el.chatList.innerHTML = '';
    el.reveal.hidden = true;
    el.startScreen.hidden = true;
    chatLine('sys', 'новая история началась');
    renderAll(); renderStats(); save();
  }

  /* ---------------- стартовый экран ---------------- */

  function initStart() {
    // dev-режим: ?dev=1 открывает Asset Studio, игру не запускает
    if (/[?&]dev=1/.test(window.location.search)) {
      window.location.replace('tools/asset-studio.html');
      return;
    }
    var saved = load();
    var cont = $('btn-continue');
    if (saved && (saved.ep > 0 || saved.totalSubs > 0 || saved.finished)) cont.hidden = false;

    $('btn-new').addEventListener('click', function () {
      if (saved) clearSave();
      $('start-screen').hidden = true;
      boot(freshState());
      save();
    });
    cont.addEventListener('click', function () {
      $('start-screen').hidden = true;
      boot(saved);
    });
  }

  initStart();
})();
