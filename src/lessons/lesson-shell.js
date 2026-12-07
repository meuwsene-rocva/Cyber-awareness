/* ==========================================================================
   ROC van Amsterdam (Alle mbo-colleges) — Complete 5-Phase Lesson Controller
   Classic ES5 Zero-CDN Runtime | SafeStorage | 3D Model | Video Studio | Narration
   ========================================================================== */
(function () {
  'use strict';

  var PHASE_TITLES = [
    { num: 1, short: 'Start', full: 'Fase 1 — Start & Activeren' },
    { num: 2, short: '3D & Video', full: 'Fase 2 — Instructie: 3D-Model & Video-uitleg' },
    { num: 3, short: 'Casus', full: 'Fase 3 — Verdieping: Echte Praktijkcasus & Naslagkaart' },
    { num: 4, short: 'Game', full: 'Fase 4 — Praktijkopdracht: Interactieve HTML-Game' },
    { num: 5, short: 'Reflectie', full: 'Fase 5 — Reflectie, Transfer & Afsluiting' }
  ];

  var PHASE_TITLES_N1 = [
    { num: 1, short: 'Start', full: 'Fase 1 — Start' },
    { num: 2, short: '3D & Video', full: 'Fase 2 — 3D en Video' },
    { num: 3, short: 'Casus', full: 'Fase 3 — Echte Casus' },
    { num: 4, short: 'Game', full: 'Fase 4 — Praktijkgame' },
    { num: 5, short: 'Reflectie', full: 'Fase 5 — Jouw Plan' }
  ];

  function el(doc, tag, attrs, text) {
    var node = doc.createElement(tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        var v = attrs[k];
        if (v === null || typeof v === 'undefined') {
          continue;
        }
        if (k === 'className') {
          node.className = v;
        } else if (k === 'hidden') {
          node.hidden = Boolean(v);
        } else {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (typeof text === 'string') {
      node.textContent = text;
    }
    return node;
  }

  function copyWithFallback(text, onDone) {
    if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === 'function') {
          p.then(function () { onDone(true); }, function () { fallbackCopy(text, onDone); });
          return;
        }
        onDone(true);
        return;
      } catch (_eClip) {
        // fall through
      }
    }
    fallbackCopy(text, onDone);
  }

  function fallbackCopy(text, onDone) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      var ok = typeof document.execCommand === 'function' ? document.execCommand('copy') : false;
      document.body.removeChild(ta);
      onDone(Boolean(ok));
    } catch (_eFb) {
      onDone(false);
    }
  }

  function parseQueryPhase() {
    try {
      if (typeof window !== 'undefined' && window.location && window.location.search) {
        var params = new URLSearchParams(window.location.search);
        var p = parseInt(params.get('fase') || params.get('phase') || '', 10);
        if (p >= 1 && p <= 5) {
          return p;
        }
      }
    } catch (_e) {}
    return 1;
  }

  function parseRendererOverride() {
    try {
      if (typeof window !== 'undefined' && window.location && window.location.search) {
        var params = new URLSearchParams(window.location.search);
        var r = String(params.get('renderer') || '').trim().toLowerCase();
        if (r === '2d' || r === 'canvas2d') {
          return 'canvas2d';
        }
      }
    } catch (_e) {}
    return undefined;
  }

  function initLesson() {
    var cfg = window.LESSON_CONFIG;
    var root = document.querySelector('[data-lesson-root]');
    if (!cfg || !root) {
      return;
    }

    var core = window.ROCvACyber || null;
    var narration = window.ROCvANarration || null;
    var engine3d = window.ROCvA3D || null;
    var videoStudio = window.ROCvAVideoStudio || null;
    var curriculum = window.ROCVA_CURRICULUM || null;

    if (core && core.EmbedMode && typeof core.EmbedMode.apply === 'function') {
      core.EmbedMode.apply();
    }

    var level = parseInt(cfg.level, 10) || 2;
    var week = parseInt(cfg.week, 10) || 1;
    var isN1 = level === 1;
    var wkMeta = cfg.weekMeta || {};
    var lvlData = cfg.levelData || {};
    var phaseMinutes = Array.isArray(lvlData.phaseMinutes) ? lvlData.phaseMinutes : [8, 15, 12, 12, 5];
    var phaseMetaList = isN1 ? PHASE_TITLES_N1 : PHASE_TITLES;
    var lessonKey = 'n' + level + '-w' + week;
    var doc = document;

    /* Initialize honest zero-404 Narration engine with scoped inlined manifest */
    if (narration && typeof narration.init === 'function') {
      try {
        narration.init(cfg.narrationManifest || { clips: {} }, {
          basePath: '../',
          allowFileAudio: false
        });
      } catch (_eNar) {}
    }

    /* Load persisted lesson progress via SafeStorage (top-level rocva_cyber_v1.lessons) */
    function readLessonState() {
      var saved = null;
      if (core && core.SafeStorage && typeof core.SafeStorage.getLessonProgress === 'function') {
        saved = core.SafeStorage.getLessonProgress(level, week);
      }
      if (!saved || typeof saved !== 'object') {
        return {
          completedPhases: [],
          openerAnswer: '',
          checkedChecklist: [],
          reflection: null,
          updatedAt: ''
        };
      }
      return {
        completedPhases: Array.isArray(saved.completedPhases) ? saved.completedPhases.slice() : [],
        openerAnswer: typeof saved.openerAnswer === 'string' ? saved.openerAnswer : '',
        checkedChecklist: Array.isArray(saved.checkedChecklist) ? saved.checkedChecklist.slice() : [],
        reflection: saved.reflection || null,
        updatedAt: saved.updatedAt || ''
      };
    }

    function readGameRecord() {
      if (!core || !core.SafeStorage || typeof core.SafeStorage.loadProgress !== 'function') {
        return null;
      }
      try {
        var prog = core.SafeStorage.loadProgress();
        if (prog && prog.games && Object.prototype.hasOwnProperty.call(prog.games, lessonKey)) {
          return prog.games[lessonKey];
        }
      } catch (_eG) {}
      return null;
    }

    var state = {
      activePhase: parseQueryPhase(),
      lesson: readLessonState(),
      model3dCtrl: null,
      videoCtrl: null,
      phase2Mounted: false
    };

    function persistLesson(patch) {
      if (patch) {
        if (Array.isArray(patch.completedPhases)) {
          state.lesson.completedPhases = patch.completedPhases.slice();
        }
        if (typeof patch.openerAnswer === 'string') {
          state.lesson.openerAnswer = patch.openerAnswer;
        }
        if (Array.isArray(patch.checkedChecklist)) {
          state.lesson.checkedChecklist = patch.checkedChecklist.slice();
        }
        if (typeof patch.reflection !== 'undefined') {
          state.lesson.reflection = patch.reflection;
        }
      }
      state.lesson.updatedAt = new Date().toISOString();
      if (core && core.SafeStorage && typeof core.SafeStorage.saveLessonProgress === 'function') {
        var saved = core.SafeStorage.saveLessonProgress(level, week, state.lesson);
        if (saved) {
          state.lesson = saved;
        }
      }
      syncProgressChrome();
    }

    function markPhaseComplete(phaseNum) {
      var n = parseInt(phaseNum, 10);
      if (!(n >= 1 && n <= 5)) {
        return;
      }
      if (state.lesson.completedPhases.indexOf(n) === -1) {
        var next = state.lesson.completedPhases.slice();
        next.push(n);
        next.sort(function (a, b) { return a - b; });
        persistLesson({ completedPhases: next });
      }
    }

    /* Check if game already passed -> ensure phase 4 reflected */
    var initGameRec = readGameRecord();
    if (initGameRec && initGameRec.passed && state.lesson.completedPhases.indexOf(4) === -1) {
      var initPhases = state.lesson.completedPhases.slice();
      initPhases.push(4);
      initPhases.sort(function (a, b) { return a - b; });
      state.lesson.completedPhases = initPhases;
    }

    /* References to dynamic chrome slots */
    var progressLabelEl = doc.querySelector('[data-lesson-progress-label]');
    var progressFillEl = doc.querySelector('[data-lesson-progress-fill]');
    var phaseButtons = [];
    var phasePanels = [];
    var gameBridgeStatusEl = null;

    function syncProgressChrome() {
      var doneCount = state.lesson.completedPhases.length;
      var pct = Math.round((doneCount / 5) * 100);
      if (progressLabelEl) {
        progressLabelEl.textContent = doneCount + ' / 5 fasen klaar (' + pct + '%)';
      }
      if (progressFillEl) {
        progressFillEl.style.width = pct + '%';
      }
      for (var i = 0; i < phaseButtons.length; i++) {
        var b = phaseButtons[i];
        var pn = i + 1;
        var isDone = state.lesson.completedPhases.indexOf(pn) !== -1;
        b.classList.toggle('is-done', isDone);
        var stEl = b.querySelector('.phase-btn__state');
        if (stEl) {
          stEl.textContent = isDone ? 'Klaar' : (phaseMinutes[i] ? (phaseMinutes[i] + ' min') : '');
        }
      }
    }

    function buildPhaseFooter(phaseNum) {
      var foot = el(doc, 'div', { className: 'phase-footer-nav no-print' });
      if (phaseNum > 1) {
        var prevBtn = el(doc, 'button', {
          type: 'button',
          className: 'btn btn-secondary'
        }, isN1 ? ('Terug: Fase ' + (phaseNum - 1)) : ('Vorige: Fase ' + (phaseNum - 1)));
        prevBtn.addEventListener('click', function () {
          setActivePhase(phaseNum - 1, true);
        });
        foot.appendChild(prevBtn);
      } else {
        foot.appendChild(el(doc, 'span', {}));
      }
      if (phaseNum < 5) {
        var nextBtn = el(doc, 'button', {
          type: 'button',
          className: 'btn btn-primary'
        }, isN1 ? ('Verder: Fase ' + (phaseNum + 1)) : ('Volgende: Fase ' + (phaseNum + 1)));
        nextBtn.addEventListener('click', function () {
          markPhaseComplete(phaseNum);
          setActivePhase(phaseNum + 1, true);
        });
        foot.appendChild(nextBtn);
      }
      return foot;
    }

    /* ======================================================================
       Build Top 5-Phase Stepper Navigation
       ====================================================================== */
    var stepperNav = el(doc, 'nav', {
      className: 'phase-nav no-print',
      'data-phase-nav': 'true',
      'aria-label': '5 fasen van deze les'
    });
    var stepperList = el(doc, 'div', { className: 'phase-nav__list', role: 'tablist' });
    for (var pi = 0; pi < 5; pi++) {
      (function (idx) {
        var pNum = idx + 1;
        var pMeta = phaseMetaList[idx];
        var btn = el(doc, 'button', {
          type: 'button',
          className: 'phase-btn',
          role: 'tab',
          id: 'lesson-tab-' + pNum,
          'data-phase-btn': String(pNum),
          'aria-controls': 'lesson-panel-' + pNum,
          'aria-selected': pNum === state.activePhase ? 'true' : 'false'
        });
        btn.appendChild(el(doc, 'span', { className: 'phase-btn__num' }, 'Fase ' + pNum));
        btn.appendChild(el(doc, 'span', { className: 'phase-btn__label' }, pMeta.short));
        btn.appendChild(el(doc, 'span', { className: 'phase-btn__state' }, phaseMinutes[idx] + ' min'));
        btn.addEventListener('click', function () {
          setActivePhase(pNum, false);
        });
        stepperList.appendChild(btn);
        phaseButtons.push(btn);
      })(pi);
    }
    stepperNav.appendChild(stepperList);
    root.appendChild(stepperNav);

    /* Printable A4 Naslagkaart Header (visible ONLY on @media print) */
    var printSheet = el(doc, 'section', { className: 'print-naslagkaart-sheet' });
    printSheet.appendChild(el(doc, 'h2', {}, 'ROC van Amsterdam — Naslagkaart Week ' + week + ' (Niveau ' + level + ')'));
    printSheet.appendChild(el(doc, 'p', {}, 'Les: ' + (wkMeta.title || ('Week ' + week)) + ' · Basisregel: ' + (wkMeta.themeRule || '')));
    root.appendChild(printSheet);

    /* ======================================================================
       FASE 1 — Start & Activeren
       ====================================================================== */
    var panel1 = el(doc, 'section', {
      id: 'lesson-panel-1',
      className: 'phase-panel',
      role: 'tabpanel',
      'aria-labelledby': 'lesson-tab-1',
      'data-phase-panel': '1'
    });
    var p1Head = el(doc, 'div', { className: 'phase-panel__head' });
    p1Head.appendChild(el(doc, 'h2', {}, phaseMetaList[0].full));
    p1Head.appendChild(el(doc, 'span', { className: 'phase-panel__time' }, phaseMinutes[0] + ' min'));
    panel1.appendChild(p1Head);

    /* Intro Narration Button */
    var introBar = el(doc, 'div', { className: 'lesson-card' });
    var introRow = el(doc, 'div', { className: 'lesson-voice-row' });
    var introBtn = el(doc, 'button', {
      type: 'button',
      className: 'btn btn-secondary',
      'data-intro-audio-btn': 'true'
    }, isN1 ? 'Luister naar start' : 'Beluister lesintroductie');
    var introBadge = el(doc, 'span', {
      className: 'lesson-voice-badge',
      'data-intro-voice-badge': 'true'
    });
    if (narration && typeof narration.applyBadge === 'function') {
      narration.applyBadge(introBadge, lvlData.introClipId || (lessonKey + '-intro'));
    } else {
      introBadge.textContent = 'Ondertiteling actief';
    }
    introBtn.addEventListener('click', function () {
      var clipId = lvlData.introClipId || (lessonKey + '-intro');
      if (narration && typeof narration.play === 'function') {
        if (narration.isPlaying && narration.isPlaying()) {
          narration.stop();
          introBtn.textContent = isN1 ? 'Luister naar start' : 'Beluister lesintroductie';
        } else {
          introBtn.textContent = 'Stop voorlezen';
          narration.play(clipId, {
            onSourceChange: function (info) {
              if (info && info.label) {
                introBadge.textContent = info.label;
              }
            },
            onEnd: function () {
              introBtn.textContent = isN1 ? 'Luister naar start' : 'Beluister lesintroductie';
            }
          });
        }
      }
    });
    introRow.appendChild(introBtn);
    introRow.appendChild(introBadge);
    introBar.appendChild(introRow);
    panel1.appendChild(introBar);

    /* Leerdoelen + BPV Context */
    var p1Grid = el(doc, 'div', { className: 'lesson-grid-2' });
    var goalCard = el(doc, 'article', { className: 'lesson-card' });
    goalCard.appendChild(el(doc, 'h3', {}, isN1 ? 'Dit leer je vandaag' : 'Leerdoelen (Herkennen · Voorkomen · Handelen)'));
    var goalUl = el(doc, 'ul', { className: 'lesson-list' });
    var goals = Array.isArray(lvlData.leerdoelen) ? lvlData.leerdoelen : [];
    for (var gi = 0; gi < goals.length; gi++) {
      goalUl.appendChild(el(doc, 'li', {}, String(goals[gi])));
    }
    goalCard.appendChild(goalUl);
    p1Grid.appendChild(goalCard);

    var bpvCard = el(doc, 'article', { className: 'lesson-card' });
    bpvCard.appendChild(el(doc, 'h3', {}, isN1 ? 'Jouw school en stage' : 'Koppeling met stage (BPV) & beroep'));
    bpvCard.appendChild(el(doc, 'p', {}, String(lvlData.bpvContext || '')));
    p1Grid.appendChild(bpvCard);
    panel1.appendChild(p1Grid);

    /* Trauma-informed care box on Week 5 */
    if (week === 5) {
      var careBox1 = el(doc, 'div', { className: 'lesson-card lesson-card--care' });
      careBox1.appendChild(el(doc, 'h3', {}, isN1 ? 'Belangrijk over sextortion' : 'Veilige lesafspraak — Sextortion & online afpersing'));
      careBox1.appendChild(el(doc, 'p', {}, isN1
        ? 'Het is niet jouw schuld. Vraag altijd hulp. Je hoeft niets te delen.'
        : 'Het is nooit jouw schuld. Niemand mag jou afpersen met echte of AI-beelden. Je hoeft in de klas geen persoonlijke ervaringen te delen; hulp via Helpwanted.nl, Politie Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101) is altijd bereikbaar.'));
      panel1.appendChild(careBox1);
    }

    /* Interactive Opener Dilemma */
    var opener = lvlData.opener || { prompt: '', options: [] };
    var openerCard = el(doc, 'article', { className: 'lesson-card lesson-card--white' });
    openerCard.appendChild(el(doc, 'h3', {}, isN1 ? 'Startvraag: wat doe jij?' : 'Activerende startvraag — Wat doe jij?'));
    openerCard.appendChild(el(doc, 'p', {}, String(opener.prompt || '')));
    var openerOptsWrap = el(doc, 'div', { className: 'opener-options' });
    var openerFeedbackEl = el(doc, 'div', {
      className: 'opener-feedback',
      role: 'status',
      'aria-live': 'polite',
      hidden: true
    });
    var openerOptionBtns = [];

    function selectOpenerOption(opt, saveNow) {
      for (var oi = 0; oi < openerOptionBtns.length; oi++) {
        var isSel = openerOptionBtns[oi].getAttribute('data-opener-option') === opt.id;
        openerOptionBtns[oi].classList.toggle('is-selected', isSel);
        openerOptionBtns[oi].setAttribute('aria-pressed', isSel ? 'true' : 'false');
      }
      openerFeedbackEl.hidden = false;
      openerFeedbackEl.className = opt.isRecommended ? 'opener-feedback' : 'opener-feedback opener-feedback--warn';
      openerFeedbackEl.textContent = '';
      var prefix = opt.isRecommended
        ? (isN1 ? 'Goed gekozen! ' : 'Sterke keuze: ')
        : (isN1 ? 'Let op! ' : 'Aandachtspunt: ');
      openerFeedbackEl.appendChild(el(doc, 'strong', {}, prefix));
      openerFeedbackEl.appendChild(doc.createTextNode(String(opt.feedback || '')));
      if (saveNow) {
        var nextPh = state.lesson.completedPhases.slice();
        if (nextPh.indexOf(1) === -1) {
          nextPh.push(1);
          nextPh.sort(function (a, b) { return a - b; });
        }
        persistLesson({ openerAnswer: opt.id, completedPhases: nextPh });
      }
    }

    var optsArr = Array.isArray(opener.options) ? opener.options : [];
    for (var oIdx = 0; oIdx < optsArr.length; oIdx++) {
      (function (opt) {
        var b = el(doc, 'button', {
          type: 'button',
          className: 'opener-btn',
          'data-opener-option': opt.id || ('opt-' + oIdx),
          'aria-pressed': 'false'
        }, String(opt.label || ''));
        b.addEventListener('click', function () {
          selectOpenerOption(opt, true);
        });
        openerOptsWrap.appendChild(b);
        openerOptionBtns.push(b);
        if (state.lesson.openerAnswer && state.lesson.openerAnswer === opt.id) {
          selectOpenerOption(opt, false);
        }
      })(optsArr[oIdx]);
    }
    openerCard.appendChild(openerOptsWrap);
    openerCard.appendChild(openerFeedbackEl);
    panel1.appendChild(openerCard);
    panel1.appendChild(buildPhaseFooter(1));
    root.appendChild(panel1);
    phasePanels.push(panel1);

    /* ======================================================================
       FASE 2 — Instructie: Theorie, 3D-Instructiemodel & Video-uitleg
       ====================================================================== */
    var panel2 = el(doc, 'section', {
      id: 'lesson-panel-2',
      className: 'phase-panel',
      role: 'tabpanel',
      'aria-labelledby': 'lesson-tab-2',
      'data-phase-panel': '2',
      hidden: true
    });
    var p2Head = el(doc, 'div', { className: 'phase-panel__head' });
    p2Head.appendChild(el(doc, 'h2', {}, phaseMetaList[1].full));
    p2Head.appendChild(el(doc, 'span', { className: 'phase-panel__time' }, phaseMinutes[1] + ' min'));
    panel2.appendChild(p2Head);

    /* Core Theory Cards */
    var theoryGrid = el(doc, 'div', { className: 'theory-grid' });
    var theoryBlocks = Array.isArray(lvlData.theoryBlocks) ? lvlData.theoryBlocks : [];
    for (var tbIdx = 0; tbIdx < theoryBlocks.length; tbIdx++) {
      var tb = theoryBlocks[tbIdx];
      var tc = el(doc, 'article', { className: 'theory-card' });
      tc.appendChild(el(doc, 'h3', {}, String(tb.heading || '')));
      tc.appendChild(el(doc, 'p', {}, String(tb.body || '')));
      if (tb.ruleRef) {
        tc.appendChild(el(doc, 'span', { className: 'theory-card__rule' }, String(tb.ruleRef)));
      }
      theoryGrid.appendChild(tc);
    }
    panel2.appendChild(theoryGrid);

    /* 3D Instructional Model Section */
    var m3dShell = el(doc, 'section', {
      className: 'model3d-shell',
      'data-model3d-container': 'true',
      'aria-label': 'Interactief 3D-instructiemodel'
    });
    var m3dHead = el(doc, 'div', { className: 'model3d-head' });
    m3dHead.appendChild(el(doc, 'h3', {}, '3D-Instructiemodel: ' + String(wkMeta.model3dTitle || ('Week ' + week))));
    var m3dHint = el(doc, 'span', { className: 'lesson-chip' }, isN1 ? 'Sleep om te draaien. Klik op 1 t/m 5.' : 'Sleep met muis/vinger of gebruik pijltjestoetsen & knoppen 1–5');
    m3dHead.appendChild(m3dHint);
    m3dShell.appendChild(m3dHead);

    var m3dLayout = el(doc, 'div', { className: 'model3d-layout' });
    var m3dLeft = el(doc, 'div', {});
    var m3dStage = el(doc, 'div', {
      className: 'model3d-stage',
      'data-model3d-stage': 'true',
      tabindex: '0',
      'aria-label': '3D-model weergave: ' + String(wkMeta.model3dTitle || '')
    });
    var m3dCanvas = el(doc, 'canvas', {
      'data-model3d-canvas': 'true',
      tabindex: '0',
      role: 'img',
      'aria-label': 'Interactief 3D-model voor ' + String(wkMeta.model3dTitle || ('Week ' + week))
    });
    var m3dHotspots = el(doc, 'div', { 'data-model3d-hotspots': 'true' });
    m3dStage.appendChild(m3dCanvas);
    m3dStage.appendChild(m3dHotspots);
    m3dLeft.appendChild(m3dStage);

    /* Accessible Rotate & Zoom Toolbar */
    var m3dToolbar = el(doc, 'div', { className: 'model3d-toolbar' });
    var ctrlDefs = [
      { attr: 'data-model3d-rotate', val: 'left', text: 'Draai links' },
      { attr: 'data-model3d-rotate', val: 'right', text: 'Draai rechts' },
      { attr: 'data-model3d-zoom', val: 'in', text: 'Zoom in' },
      { attr: 'data-model3d-zoom', val: 'out', text: 'Zoom uit' },
      { attr: 'data-model3d-rotate', val: 'reset', text: 'Reset zicht' }
    ];
    for (var ci = 0; ci < ctrlDefs.length; ci++) {
      var attrs = { type: 'button', className: 'btn btn-secondary' };
      attrs[ctrlDefs[ci].attr] = ctrlDefs[ci].val;
      m3dToolbar.appendChild(el(doc, 'button', attrs, ctrlDefs[ci].text));
    }
    var m3dNarrBtn = el(doc, 'button', {
      type: 'button',
      className: 'btn btn-primary',
      'data-model3d-speak': 'true'
    }, isN1 ? 'Lees stap voor' : 'Lees 3D-stap voor');
    m3dToolbar.appendChild(m3dNarrBtn);
    m3dLeft.appendChild(m3dToolbar);
    m3dLayout.appendChild(m3dLeft);

    /* Right Sidebar: 5 Step Buttons + Active Callout Card */
    var m3dSidebar = el(doc, 'div', { className: 'model3d-sidebar' });
    var m3dStepsWrap = el(doc, 'div', { className: 'model3d-steps', role: 'group', 'aria-label': '5 instructiestappen in het 3D-model' });
    var modelSteps = Array.isArray(lvlData.model3dSteps) ? lvlData.model3dSteps : [];
    for (var si = 0; si < 5; si++) {
      var stObj = modelSteps[si] || { step: si + 1, title: 'Stap ' + (si + 1), pillar: 'Herkennen', body: '' };
      var sBtn = el(doc, 'button', {
        type: 'button',
        className: 'model3d-step-btn' + (si === 0 ? ' is-active' : ''),
        'data-model3d-step': String(si + 1),
        'aria-pressed': si === 0 ? 'true' : 'false'
      }, (si + 1) + '. ' + String(stObj.title || ('Stap ' + (si + 1))));
      m3dStepsWrap.appendChild(sBtn);
    }
    m3dSidebar.appendChild(m3dStepsWrap);

    var m3dCallout = el(doc, 'article', {
      className: 'model3d-callout',
      'data-model3d-callout': 'true',
      'aria-live': 'polite'
    });
    m3dSidebar.appendChild(m3dCallout);
    m3dLayout.appendChild(m3dSidebar);
    m3dShell.appendChild(m3dLayout);
    panel2.appendChild(m3dShell);

    var current3dStepIdx = 0;
    function render3dCallout(stepNumber) {
      var idx = Math.max(0, Math.min(modelSteps.length - 1, (parseInt(stepNumber, 10) || 1) - 1));
      current3dStepIdx = idx;
      var st = modelSteps[idx] || {};
      m3dCallout.textContent = '';
      m3dCallout.appendChild(el(doc, 'span', { className: 'model3d-callout__pillar' }, 'Stap ' + (idx + 1) + ' van 5 · ' + String(st.pillar || 'Instructie')));
      m3dCallout.appendChild(el(doc, 'h4', {}, String(st.title || ('Stap ' + (idx + 1)))));
      m3dCallout.appendChild(el(doc, 'p', {}, String(st.body || '')));
    }
    render3dCallout(1);

    m3dNarrBtn.addEventListener('click', function () {
      var st = modelSteps[current3dStepIdx] || {};
      var cid = st.clipId || (lessonKey + '-3d-s' + (current3dStepIdx + 1));
      if (narration && typeof narration.play === 'function') {
        narration.play(cid, {});
      }
    });

    /* Video Studio Host */
    var videoHost = el(doc, 'section', {
      'aria-label': 'Interactieve uitlegvideo'
    });
    panel2.appendChild(videoHost);
    panel2.appendChild(buildPhaseFooter(2));
    root.appendChild(panel2);
    phasePanels.push(panel2);

    function ensurePhase2Mounted() {
      if (state.phase2Mounted) {
        if (state.model3dCtrl && typeof state.model3dCtrl.getState === 'function') {
          try {
            var curSt = state.model3dCtrl.getState();
            state.model3dCtrl.setStep(curSt.activeStep || 1);
          } catch (_eR) {}
        }
        return;
      }
      state.phase2Mounted = true;

      /* Mount 3D Model */
      if (engine3d && typeof engine3d.mount === 'function') {
        var modelsMap = window.ROCVA_3D_MODELS || {};
        var sceneKey = 'w' + week;
        var sceneDef = Object.prototype.hasOwnProperty.call(modelsMap, sceneKey) ? modelsMap[sceneKey] : null;
        if (sceneDef) {
          try {
            state.model3dCtrl = engine3d.mount(m3dStage, {
              scene: sceneDef,
              steps: modelSteps,
              controlsRoot: m3dShell,
              preferRenderer: parseRendererOverride(),
              onStepChange: function (stepInfo) {
                var num = (typeof stepInfo === 'number') ? stepInfo : (stepInfo && stepInfo.step ? stepInfo.step : 1);
                render3dCallout(num);
              },
              onInteract: function () {
                markPhaseComplete(2);
              }
            });
          } catch (_e3d) {}
        }
      }

      /* Mount Hybrid Motion-Video Studio */
      if (videoStudio && typeof videoStudio.mount === 'function') {
        try {
          state.videoCtrl = videoStudio.mount(videoHost, {
            week: week,
            level: level,
            videoTitle: wkMeta.videoTitle || ('Week ' + week + ' — Uitlegvideo'),
            themeRule: wkMeta.themeRule || 'Eerst checken, dan klikken.',
            storyboard: wkMeta.videoScenes || [],
            narrationClips: lvlData.videoNarration || [],
            narrationEngine: narration,
            mediaPaths: cfg.mediaPaths || null
          });
        } catch (_eVs) {}
      }
    }

    /* ======================================================================
       FASE 3 — Verdieping: Echte Praktijkcasus, Checklist & A4 Naslagkaart
       ====================================================================== */
    var panel3 = el(doc, 'section', {
      id: 'lesson-panel-3',
      className: 'phase-panel',
      role: 'tabpanel',
      'aria-labelledby': 'lesson-tab-3',
      'data-phase-panel': '3',
      hidden: true
    });
    var p3Head = el(doc, 'div', { className: 'phase-panel__head' });
    p3Head.appendChild(el(doc, 'h2', {}, phaseMetaList[2].full));
    var p3Actions = el(doc, 'div', { className: 'lesson-voice-row no-print' });
    p3Actions.appendChild(el(doc, 'span', { className: 'phase-panel__time' }, phaseMinutes[2] + ' min'));
    var printBtn = el(doc, 'button', {
      type: 'button',
      className: 'btn btn-secondary',
      'data-print-naslagkaart': 'true'
    }, isN1 ? 'Print kaart' : 'Print A4-Naslagkaart');
    printBtn.addEventListener('click', function () {
      if (typeof window.print === 'function') {
        window.print();
      }
    });
    p3Actions.appendChild(printBtn);
    p3Head.appendChild(p3Actions);
    panel3.appendChild(p3Head);

    var dossierData = lvlData.caseDossier || {};
    var dossierEl = el(doc, 'article', {
      className: 'lesson-card',
      'data-case-dossier': 'true'
    });
    if (dossierData.contextBadge) {
      dossierEl.appendChild(el(doc, 'span', { className: 'lesson-chip lesson-chip--red' }, String(dossierData.contextBadge)));
    }
    dossierEl.appendChild(el(doc, 'h3', {}, String(dossierData.title || 'Praktijkcasus')));
    dossierEl.appendChild(el(doc, 'p', {}, String(dossierData.scenarioNl || '')));

    /* Timeline */
    var timelineArr = Array.isArray(dossierData.timeline) ? dossierData.timeline : [];
    if (timelineArr.length) {
      dossierEl.appendChild(el(doc, 'h4', {}, isN1 ? 'Wat gebeurde er?' : 'Tijdlijn van het incident'));
      var tlOl = el(doc, 'ol', { className: 'case-timeline' });
      for (var tli = 0; tli < timelineArr.length; tli++) {
        var tItem = timelineArr[tli];
        var li = el(doc, 'li', { className: 'case-timeline__item' });
        li.appendChild(el(doc, 'span', { className: 'case-timeline__badge' }, String(tItem.dateLabel || ('Stap ' + (tli + 1)))));
        li.appendChild(el(doc, 'p', {}, String(tItem.event || '')));
        tlOl.appendChild(li);
      }
      dossierEl.appendChild(tlOl);
    }

    /* Analysis Questions with collapsible model answer */
    var qaArr = Array.isArray(dossierData.analysisQuestions) ? dossierData.analysisQuestions : [];
    if (qaArr.length) {
      dossierEl.appendChild(el(doc, 'h4', {}, isN1 ? 'Denkvragen' : 'Analysevragen voor zelfstudie of duo-overleg'));
      var qaWrap = el(doc, 'div', { className: 'case-qa' });
      for (var qi = 0; qi < qaArr.length; qi++) {
        var q = qaArr[qi];
        var qCard = el(doc, 'div', { className: 'case-qa__item' });
        qCard.appendChild(el(doc, 'p', {}, String(q.question || '')));
        var det = el(doc, 'details', { className: 'case-qa__details' });
        det.appendChild(el(doc, 'summary', {}, isN1 ? 'Bekijk antwoord' : 'Bekijk modelreflectie & tip'));
        if (q.hint) {
          det.appendChild(el(doc, 'p', {}, 'Tip: ' + String(q.hint)));
        }
        if (q.modelAnswer) {
          det.appendChild(el(doc, 'p', {}, String(q.modelAnswer)));
        }
        qCard.appendChild(det);
        qaWrap.appendChild(qCard);
      }
      dossierEl.appendChild(qaWrap);
    }
    panel3.appendChild(dossierEl);

    /* Interactive Herkennings-Checklist */
    var checklistCard = el(doc, 'article', {
      className: 'lesson-card lesson-card--white',
      'data-checklist-root': 'true'
    });
    checklistCard.appendChild(el(doc, 'h3', {}, String(dossierData.checklistTitle || (isN1 ? 'Jouw checklist' : 'Herkennings- & Actiechecklist'))));
    checklistCard.appendChild(el(doc, 'p', {}, isN1 ? 'Vink de regels aan.' : 'Vink elk controlepunt aan voordat je naar de praktijkgame gaat.'));
    var chkList = el(doc, 'div', { className: 'checklist-list' });
    var chkItems = Array.isArray(dossierData.checklistItems) ? dossierData.checklistItems : [];
    for (var chi = 0; chi < chkItems.length; chi++) {
      (function (item) {
        var itemId = String(item.id || ('chk-' + chi));
        var isChecked = state.lesson.checkedChecklist.indexOf(itemId) !== -1;
        var lbl = el(doc, 'label', {
          className: 'checklist-item' + (isChecked ? ' is-checked' : '')
        });
        var box = el(doc, 'input', {
          type: 'checkbox',
          'data-checklist-item': itemId
        });
        box.checked = isChecked;
        box.addEventListener('change', function () {
          var nextChecked = state.lesson.checkedChecklist.slice();
          var pos = nextChecked.indexOf(itemId);
          if (box.checked && pos === -1) {
            nextChecked.push(itemId);
          } else if (!box.checked && pos !== -1) {
            nextChecked.splice(pos, 1);
          }
          lbl.classList.toggle('is-checked', box.checked);
          var nextPh = state.lesson.completedPhases.slice();
          if (nextChecked.length > 0 && nextPh.indexOf(3) === -1) {
            nextPh.push(3);
            nextPh.sort(function (a, b) { return a - b; });
          }
          persistLesson({ checkedChecklist: nextChecked, completedPhases: nextPh });
        });
        lbl.appendChild(box);
        lbl.appendChild(el(doc, 'span', {}, String(item.text || '')));
        chkList.appendChild(lbl);
      })(chkItems[chi]);
    }
    checklistCard.appendChild(chkList);
    panel3.appendChild(checklistCard);
    panel3.appendChild(buildPhaseFooter(3));
    root.appendChild(panel3);
    phasePanels.push(panel3);

    /* ======================================================================
       FASE 4 — Praktijkopdracht: Interactieve HTML-Game (≥80%)
       ====================================================================== */
    var panel4 = el(doc, 'section', {
      id: 'lesson-panel-4',
      className: 'phase-panel',
      role: 'tabpanel',
      'aria-labelledby': 'lesson-tab-4',
      'data-phase-panel': '4',
      hidden: true
    });
    var p4Head = el(doc, 'div', { className: 'phase-panel__head' });
    p4Head.appendChild(el(doc, 'h2', {}, phaseMetaList[3].full));
    p4Head.appendChild(el(doc, 'span', { className: 'phase-panel__time' }, phaseMinutes[3] + ' min'));
    panel4.appendChild(p4Head);

    var gameMeta = (curriculum && typeof curriculum.getGameMeta === 'function')
      ? curriculum.getGameMeta(level, week)
      : null;

    var bridgeCard = el(doc, 'article', { className: 'game-bridge' });
    bridgeCard.appendChild(el(doc, 'h3', {}, gameMeta ? String(gameMeta.gameTitle) : ('Praktijkgame Week ' + week + ' (Niveau ' + level + ')')));
    bridgeCard.appendChild(el(doc, 'p', {}, isN1
      ? 'Speel nu de echte praktijkgame. Haal 80% voor je certificaat.'
      : 'Pas alles uit het 3D-model, de video en de casus direct toe in de praktijkgame. Vanaf 80% ontvang je jouw ROC van Amsterdam-certificaat en verificatiecode.'));

    gameBridgeStatusEl = el(doc, 'div', { className: 'game-bridge__status', 'data-game-bridge-status': 'true' });
    function refreshGameBridgeStatus() {
      var rec = readGameRecord();
      gameBridgeStatusEl.textContent = '';
      if (rec && rec.passed) {
        gameBridgeStatusEl.className = 'game-bridge__status game-bridge__status--passed';
        var msgPassed = isN1
          ? ('Gehaald! Score: ' + rec.score + '%.')
          : ('Praktijkgame behaald met ' + rec.score + '% (beste score: ' + (rec.bestScore || rec.score) + '%).');
        gameBridgeStatusEl.appendChild(el(doc, 'p', {}, msgPassed));
        if (rec.code) {
          var codeP = el(doc, 'p', {});
          codeP.appendChild(doc.createTextNode(isN1 ? 'Jouw code: ' : 'Verificatiecode voor Canvas: '));
          codeP.appendChild(el(doc, 'code', {}, rec.code));
          gameBridgeStatusEl.appendChild(codeP);
        }
        markPhaseComplete(4);
      } else if (rec && typeof rec.bestScore === 'number') {
        gameBridgeStatusEl.className = 'game-bridge__status';
        gameBridgeStatusEl.appendChild(el(doc, 'p', {}, isN1
          ? ('Beste score: ' + rec.bestScore + '%. Probeer nog een keer.')
          : ('Laatste poging opgeslagen (beste score: ' + rec.bestScore + '%). Behaal minimaal 80% voor jouw certificaatcode.')));
      } else {
        gameBridgeStatusEl.className = 'game-bridge__status';
        gameBridgeStatusEl.appendChild(el(doc, 'p', {}, isN1
          ? 'Nog niet gespeeld. Start de game hieronder.'
          : 'Nog niet afgerond in deze browser. Start de praktijkgame hieronder; je score en code worden automatisch opgeslagen.'));
      }
    }
    refreshGameBridgeStatus();
    bridgeCard.appendChild(gameBridgeStatusEl);

    var bridgeActions = el(doc, 'div', { className: 'game-bridge__actions' });
    var launchGameHref = cfg.gamePath || ('../games/' + lessonKey + '-' + (wkMeta.slug || 'phishing') + '.html');
    var launchGameLink = el(doc, 'a', {
      className: 'btn btn-primary',
      href: launchGameHref,
      'data-lesson-launch-game': lessonKey
    }, isN1 ? ('Start game (Niveau ' + level + ')') : ('Start Praktijkgame — Week ' + week + ' (Niveau ' + level + ')'));
    bridgeActions.appendChild(launchGameLink);
    bridgeCard.appendChild(bridgeActions);
    panel4.appendChild(bridgeCard);
    panel4.appendChild(buildPhaseFooter(4));
    root.appendChild(panel4);
    phasePanels.push(panel4);

    /* ======================================================================
       FASE 5 — Reflectie, Transfer & Afsluiting
       ====================================================================== */
    var panel5 = el(doc, 'section', {
      id: 'lesson-panel-5',
      className: 'phase-panel',
      role: 'tabpanel',
      'aria-labelledby': 'lesson-tab-5',
      'data-phase-panel': '5',
      hidden: true
    });
    var p5Head = el(doc, 'div', { className: 'phase-panel__head' });
    p5Head.appendChild(el(doc, 'h2', {}, phaseMetaList[4].full));
    p5Head.appendChild(el(doc, 'span', { className: 'phase-panel__time' }, phaseMinutes[4] + ' min'));
    panel5.appendChild(p5Head);

    var reflData = lvlData.reflection || {};
    var sumCard = el(doc, 'article', { className: 'lesson-card' });
    sumCard.appendChild(el(doc, 'h3', {}, isN1 ? 'Dit neem je mee' : 'Kernpunten van deze les'));
    var sumUl = el(doc, 'ul', { className: 'lesson-list' });
    var sumPts = Array.isArray(reflData.summaryPoints) ? reflData.summaryPoints : [];
    for (var smi = 0; smi < sumPts.length; smi++) {
      sumUl.appendChild(el(doc, 'li', {}, String(sumPts[smi])));
    }
    sumCard.appendChild(sumUl);
    panel5.appendChild(sumCard);

    var reflForm = el(doc, 'form', {
      className: 'lesson-card lesson-card--white reflection-form',
      'data-reflection-form': 'true',
      novalidate: 'novalidate'
    });
    reflForm.appendChild(el(doc, 'h3', {}, isN1 ? 'Jouw actieplan' : 'Transfer naar privé en stage (BPV)'));

    var savedRefl = state.lesson.reflection || {};
    var curConf = (typeof savedRefl.confidence === 'number' && savedRefl.confidence >= 1 && savedRefl.confidence <= 5)
      ? savedRefl.confidence
      : 4;

    /* Confidence radio group */
    var confField = el(doc, 'div', { className: 'reflection-field' });
    confField.appendChild(el(doc, 'label', {}, isN1 ? 'Hoe zeker voel je je? (1 tot 5)' : 'Hoe zeker ben je dat je dit in de praktijk herkent? (1 = weinig, 5 = heel zeker)'));
    var confGroup = el(doc, 'div', { className: 'confidence-group', role: 'radiogroup', 'aria-label': 'Zekerheidsscore 1 tot 5' });
    var confInputs = [];
    for (var cv = 1; cv <= 5; cv++) {
      var cLbl = el(doc, 'label', { className: 'confidence-option' });
      var cRad = el(doc, 'input', {
        type: 'radio',
        name: 'reflection-confidence',
        value: String(cv)
      });
      if (cv === curConf) {
        cRad.checked = true;
      }
      cLbl.appendChild(cRad);
      cLbl.appendChild(doc.createTextNode(String(cv)));
      confGroup.appendChild(cLbl);
      confInputs.push(cRad);
    }
    confField.appendChild(confGroup);
    reflForm.appendChild(confField);

    /* Private action textarea */
    var privField = el(doc, 'div', { className: 'reflection-field' });
    privField.appendChild(el(doc, 'label', { 'for': 'refl-private' }, isN1 ? 'Wat doe jij thuis?' : 'Mijn concrete actie privé (thuis / telefoon):'));
    var privInput = el(doc, 'textarea', {
      id: 'refl-private',
      name: 'privateAction',
      'data-reflection-field': 'private',
      rows: '3',
      placeholder: String(reflData.privatePlaceholder || 'Bijv. Ik check altijd eerst het echte domein.')
    });
    privInput.value = typeof savedRefl.privateAction === 'string' ? savedRefl.privateAction : '';
    privField.appendChild(privInput);
    reflForm.appendChild(privField);

    /* Stage action textarea */
    var stageField = el(doc, 'div', { className: 'reflection-field' });
    stageField.appendChild(el(doc, 'label', { 'for': 'refl-stage' }, isN1 ? 'Wat doe jij op stage?' : 'Mijn concrete actie op school of stage (BPV):'));
    var stageInput = el(doc, 'textarea', {
      id: 'refl-stage',
      name: 'stageAction',
      'data-reflection-field': 'stage',
      rows: '3',
      placeholder: String(reflData.stagePlaceholder || 'Bijv. Ik meld verdachte berichten direct bij mijn begeleider.')
    });
    stageInput.value = typeof savedRefl.stageAction === 'string' ? savedRefl.stageAction : '';
    stageField.appendChild(stageInput);
    reflForm.appendChild(stageField);

    var reflStatusEl = el(doc, 'div', {
      className: 'reflection-status',
      role: 'status',
      'aria-live': 'polite',
      hidden: true
    });

    function readFormReflection() {
      var chosenConf = 4;
      for (var k = 0; k < confInputs.length; k++) {
        if (confInputs[k].checked) {
          chosenConf = parseInt(confInputs[k].value, 10) || 4;
          break;
        }
      }
      return {
        confidence: chosenConf,
        privateAction: String(privInput.value || '').trim(),
        stageAction: String(stageInput.value || '').trim()
      };
    }

    var reflActions = el(doc, 'div', { className: 'reflection-actions' });
    var saveBtn = el(doc, 'button', {
      type: 'submit',
      className: 'btn btn-primary',
      'data-reflection-save': 'true'
    }, isN1 ? 'Sla op' : 'Reflectie opslaan');

    var copyBtn = el(doc, 'button', {
      type: 'button',
      className: 'btn btn-secondary',
      'data-reflection-copy': 'true'
    }, isN1 ? 'Kopieer voor Canvas' : 'Kopieer reflectie + code voor Canvas');

    reflActions.appendChild(saveBtn);
    reflActions.appendChild(copyBtn);
    reflForm.appendChild(reflActions);
    reflForm.appendChild(reflStatusEl);

    reflForm.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var reflObj = readFormReflection();
      var nextPh = state.lesson.completedPhases.slice();
      if (nextPh.indexOf(5) === -1) {
        nextPh.push(5);
        nextPh.sort(function (a, b) { return a - b; });
      }
      persistLesson({ reflection: reflObj, completedPhases: nextPh });
      reflStatusEl.hidden = false;
      reflStatusEl.textContent = isN1 ? 'Opgeslagen!' : 'Reflectie veilig opgeslagen in jouw lesvoortgang.';
    });

    copyBtn.addEventListener('click', function () {
      var reflObj = readFormReflection();
      var gRec = readGameRecord();
      var lines = [
        'ROC van Amsterdam — Cyber Awareness MBO (Niveau ' + level + ', Week ' + week + ')',
        'Les: ' + String(wkMeta.title || ('Week ' + week)),
        'Zekerheidsscore: ' + reflObj.confidence + '/5',
        'Actie privé: ' + (reflObj.privateAction || '(nog in te vullen)'),
        'Actie school/stage: ' + (reflObj.stageAction || '(nog in te vullen)')
      ];
      if (gRec && gRec.passed && gRec.code) {
        lines.push('Praktijkgame score: ' + gRec.score + '%');
        lines.push('Verificatiecode: ' + gRec.code);
      } else {
        lines.push('Praktijkgame status: speel de game in Fase 4 tot ≥80% voor jouw verificatiecode.');
      }
      var payload = lines.join('\n');
      copyWithFallback(payload, function (ok) {
        reflStatusEl.hidden = false;
        reflStatusEl.textContent = ok
          ? (isN1 ? 'Gekopieerd! Plak in Canvas.' : 'Reflectie en code gekopieerd naar klembord — plak direct in Canvas.')
          : 'Kopiëren gereed.';
      });
    });

    panel5.appendChild(reflForm);
    panel5.appendChild(buildPhaseFooter(5));
    root.appendChild(panel5);
    phasePanels.push(panel5);

    /* ======================================================================
       Phase Switching & Cross-Tab Storage Sync
       ====================================================================== */
    function setActivePhase(num, scrollTop) {
      var target = Math.max(1, Math.min(5, parseInt(num, 10) || 1));
      state.activePhase = target;
      for (var i = 0; i < 5; i++) {
        var isAct = (i + 1) === target;
        phaseButtons[i].classList.toggle('is-active', isAct);
        phaseButtons[i].setAttribute('aria-selected', isAct ? 'true' : 'false');
        phaseButtons[i].setAttribute('tabindex', isAct ? '0' : '-1');
        phasePanels[i].hidden = !isAct;
      }
      if (target === 2) {
        ensurePhase2Mounted();
      } else if (state.videoCtrl && typeof state.videoCtrl.pause === 'function') {
        try { state.videoCtrl.pause(); } catch (_eVp) {}
      }
      if (target === 4) {
        refreshGameBridgeStatus();
      }
      if (scrollTop && typeof panel1.scrollIntoView === 'function') {
        try {
          stepperNav.scrollIntoView({ behavior: 'auto', block: 'start' });
        } catch (_eSc) {}
      }
    }

    window.addEventListener('storage', function () {
      refreshGameBridgeStatus();
      syncProgressChrome();
    });
    window.addEventListener('focus', function () {
      refreshGameBridgeStatus();
      syncProgressChrome();
    });

    syncProgressChrome();
    setActivePhase(state.activePhase, false);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLesson);
  } else {
    initLesson();
  }
})();
