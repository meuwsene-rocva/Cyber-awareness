/* ==========================================================================
   ROC van Amsterdam (Alle mbo-colleges) Shared Interactive Core
   SafeStorage, EmbedMode, SoundFX, VerifyCode (FNV-1a), HUD, Certificate
   Zero top-level DOM/storage side effects | Browser + Node CommonJS
   ========================================================================== */

(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCvACyber = api;
  } else if (root && typeof root === 'object') {
    root.ROCvACyber = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var STORAGE_KEY = 'rocva_cyber_v1';
  var VERIFY_SALT = 'ROCVA_CYBER_MBO_2026';
  var FNV_OFFSET_BASIS = 0x811c9dc5;
  var FNV_PRIME = 0x01000193;

  function getDoc() {
    if (typeof document !== 'undefined') {
      return document;
    }
    return root && root.document ? root.document : null;
  }

  function getWin() {
    if (typeof window !== 'undefined') {
      return window;
    }
    return root || null;
  }

  function getSVGScenes() {
    var w = getWin();
    if (w && w.ROCvASVG) {
      return w.ROCvASVG;
    }
    return root && root.ROCvASVG ? root.ROCvASVG : null;
  }

  function getCurriculumData() {
    var w = getWin();
    if (w && w.ROCVA_CURRICULUM) {
      return w.ROCVA_CURRICULUM;
    }
    return root && root.ROCVA_CURRICULUM ? root.ROCVA_CURRICULUM : null;
  }

  function stripXmlInvalidChars(str) {
    var out = '';
    for (var i = 0; i < str.length; i++) {
      var code = str.charCodeAt(i);
      if (code >= 0xd800 && code <= 0xdbff) {
        if (i + 1 < str.length) {
          var next = str.charCodeAt(i + 1);
          if (next >= 0xdc00 && next <= 0xdfff) {
            out += str.charAt(i) + str.charAt(i + 1);
            i++;
            continue;
          }
        }
        continue;
      }
      if (code >= 0xdc00 && code <= 0xdfff) {
        continue;
      }
      if (
        (code >= 0x00 && code <= 0x08) ||
        code === 0x0b ||
        code === 0x0c ||
        (code >= 0x0e && code <= 0x1f) ||
        code === 0x7f ||
        code === 0xfffe ||
        code === 0xffff
      ) {
        continue;
      }
      out += str.charAt(i);
    }
    return out;
  }

  function escapeXml(value) {
    if (value === null || typeof value === 'undefined') {
      return '';
    }
    return stripXmlInvalidChars(String(value))
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&apos;');
  }

  function defineOwnProp(target, key, val) {
    Object.defineProperty(target, key, {
      value: val,
      enumerable: true,
      writable: true,
      configurable: true
    });
  }

  function copyToNullMap(source) {
    var map = Object.create(null);
    if (source && typeof source === 'object' && !Array.isArray(source)) {
      var keys = Object.keys(source);
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        defineOwnProp(map, k, source[k]);
      }
    }
    return map;
  }

  function tryCloneSerializable(val) {
    var t = typeof val;
    if (t === 'undefined' || t === 'bigint' || t === 'symbol' || t === 'function') {
      return { ok: false, value: null };
    }
    if (val === null || t !== 'object') {
      return { ok: true, value: val };
    }
    try {
      var json = JSON.stringify(val);
      if (typeof json !== 'string') {
        return { ok: false, value: null };
      }
      return { ok: true, value: JSON.parse(json) };
    } catch (_e) {
      return { ok: false, value: null };
    }
  }

  function cloneValue(val) {
    var res = tryCloneSerializable(val);
    return res.ok ? res.value : val;
  }

  function utf8Bytes(str) {
    var w = getWin();
    if (typeof TextEncoder === 'function') {
      return new TextEncoder().encode(str);
    }
    if (w && typeof w.TextEncoder === 'function') {
      return new w.TextEncoder().encode(str);
    }
    // Pure-JS UTF-8 encoder fallback
    var out = [];
    for (var i = 0; i < str.length; i++) {
      var codePoint = str.charCodeAt(i);
      if (codePoint >= 0xd800 && codePoint <= 0xdbff && i + 1 < str.length) {
        var next = str.charCodeAt(i + 1);
        if (next >= 0xdc00 && next <= 0xdfff) {
          codePoint = ((codePoint - 0xd800) << 10) + (next - 0xdc00) + 0x10000;
          i++;
        }
      }
      if (codePoint < 0x80) {
        out.push(codePoint);
      } else if (codePoint < 0x800) {
        out.push(0xc0 | (codePoint >> 6), 0x80 | (codePoint & 0x3f));
      } else if (codePoint < 0x10000) {
        out.push(
          0xe0 | (codePoint >> 12),
          0x80 | ((codePoint >> 6) & 0x3f),
          0x80 | (codePoint & 0x3f)
        );
      } else {
        out.push(
          0xf0 | (codePoint >> 18),
          0x80 | ((codePoint >> 12) & 0x3f),
          0x80 | ((codePoint >> 6) & 0x3f),
          0x80 | (codePoint & 0x3f)
        );
      }
    }
    return out;
  }

  function fallbackIconSvg(kind, size) {
    var s = typeof size === 'number' && isFinite(size) && size > 0 ? size : 20;
    var k = String(kind || 'info').toLowerCase();
    var paths = {
      success: '<circle cx="12" cy="12" r="9.5"/><path d="M8.2 12.3l2.6 2.6 5.2-5.4"/>',
      warning: '<path d="M10.3 3.8L2.4 18a1.9 1.9 0 0 0 1.7 2.8h15.8a1.9 1.9 0 0 0 1.7-2.8L13.7 3.8a1.9 1.9 0 0 0-3.4 0z"/><line x1="12" y1="9.2" x2="12" y2="13.8"/><circle cx="12" cy="17" r="0.9" fill="currentColor" stroke="none"/>',
      danger: '<polygon points="7.8,2.5 16.2,2.5 21.5,7.8 21.5,16.2 16.2,21.5 7.8,21.5 2.5,16.2 2.5,7.8"/><line x1="9" y1="9" x2="15" y2="15"/><line x1="15" y1="9" x2="9" y2="15"/>',
      error: '<polygon points="7.8,2.5 16.2,2.5 21.5,7.8 21.5,16.2 16.2,21.5 7.8,21.5 2.5,16.2 2.5,7.8"/><line x1="9" y1="9" x2="15" y2="15"/><line x1="15" y1="9" x2="9" y2="15"/>',
      speaker: '<polygon points="4,9.5 8.5,9.5 13.5,5.5 13.5,18.5 8.5,14.5 4,14.5"/><path d="M16.5 8.8a4.8 4.8 0 0 1 0 6.4"/>',
      mute: '<polygon points="4,9.5 8.5,9.5 13.5,5.5 13.5,18.5 8.5,14.5 4,14.5"/><line x1="16.5" y1="9" x2="21.5" y2="15"/><line x1="21.5" y1="9" x2="16.5" y2="15"/>',
      reset: '<path d="M4.2 12a7.8 7.8 0 1 0 2.3-5.5L4.2 8.8"/><polyline points="4.2,4.2 4.2,8.8 8.8,8.8"/>',
      print: '<path d="M7 8V3.5h10V8"/><rect x="3.5" y="8" width="17" height="8.5" rx="2"/><rect x="7" y="13.5" width="10" height="7"/>',
      download: '<path d="M12 3.5v11.5"/><path d="M7.5 11.2L12 15.6l4.5-4.4"/><path d="M4 18.5v1.5h16v-1.5"/>',
      copy: '<rect x="9" y="8.5" width="11" height="12.5" rx="1.8"/><path d="M15 8.5V5.3A1.8 1.8 0 0 0 13.2 3.5H5.8A1.8 1.8 0 0 0 4 5.3v10.4A1.8 1.8 0 0 0 5.8 17.5H9"/>',
      info: '<circle cx="12" cy="12" r="9.5"/><line x1="12" y1="11" x2="12" y2="16.2"/><circle cx="12" cy="7.8" r="0.9" fill="currentColor" stroke="none"/>'
    };
    var inner = Object.prototype.hasOwnProperty.call(paths, k) ? paths[k] : paths.info;
    return (
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="' + s + '" height="' + s +
      '" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
      inner + '</svg>'
    );
  }

  function renderIcon(name, size) {
    var svg = getSVGScenes();
    if (svg && typeof svg.icon === 'function') {
      return svg.icon(name, { size: size || 18 });
    }
    return fallbackIconSvg(name, size || 18);
  }

  function renderStatusIcon(kind, size) {
    var svg = getSVGScenes();
    if (svg && typeof svg.getStatusIcon === 'function') {
      return svg.getStatusIcon(kind, { size: size || 20 });
    }
    return fallbackIconSvg(kind, size || 20);
  }

  /* ========================================================================
     1. SafeStorage — Sandboxed-iframe & QuotaExceeded-proof single-key store
     ======================================================================== */
  var SafeStorage = (function () {
    var memoryStore = Object.create(null);
    var writeFallbackActive = false;

    function createEmptyStore() {
      return {
        version: 1,
        prefs: {
          muted: false,
          selectedLevel: null,
          studentName: '',
          studentClass: ''
        },
        games: Object.create(null),
        lessons: Object.create(null),
        kv: Object.create(null)
      };
    }

    var CANONICAL_GAME_KEY_RE = /^n([1-4])-w([1-5])$/;

    function parseFiniteScore(val) {
      if (typeof val !== 'number' || !isFinite(val)) {
        return null;
      }
      return Math.max(0, Math.min(100, Math.round(val)));
    }

    function sanitizeGameRecord(gameKey, rawRec) {
      var match = CANONICAL_GAME_KEY_RE.exec(gameKey);
      if (!match) {
        return null;
      }
      if (!rawRec || typeof rawRec !== 'object' || Array.isArray(rawRec)) {
        return null;
      }
      var level = parseInt(match[1], 10);
      var week = parseInt(match[2], 10);
      if (typeof rawRec.level !== 'undefined' && rawRec.level !== level) {
        return null;
      }
      if (typeof rawRec.week !== 'undefined' && rawRec.week !== week) {
        return null;
      }

      var sBest = parseFiniteScore(rawRec.bestScore);
      var sScore = parseFiniteScore(rawRec.score);
      var sLast = parseFiniteScore(rawRec.lastScore);
      if (sBest === null && sScore === null && sLast === null) {
        return null;
      }

      var score = sScore !== null ? sScore : (sBest !== null ? sBest : sLast);
      var lastScore = sLast !== null ? sLast : score;
      var bestScore = sBest !== null ? Math.max(sBest, score) : Math.max(score, lastScore);
      var passed = Boolean(rawRec.passed) && bestScore >= 80;
      var code = passed && typeof rawRec.code === 'string' ? rawRec.code.trim() : '';
      var studentName = typeof rawRec.studentName === 'string' ? rawRec.studentName.trim() : '';
      var studentClass = typeof rawRec.studentClass === 'string' ? rawRec.studentClass.trim() : '';
      var completedAt = typeof rawRec.completedAt === 'string' ? rawRec.completedAt : '';
      var attempts = (typeof rawRec.attempts === 'number' && isFinite(rawRec.attempts) && rawRec.attempts >= 1)
        ? Math.floor(rawRec.attempts)
        : 1;

      return {
        level: level,
        week: week,
        score: score,
        bestScore: bestScore,
        lastScore: lastScore,
        passed: passed,
        code: code,
        studentName: studentName,
        studentClass: studentClass,
        completedAt: completedAt,
        attempts: attempts
      };
    }

    function sanitizeLessonRecord(lessonKey, rawRec) {
      if (!CANONICAL_GAME_KEY_RE.test(lessonKey)) {
        return null;
      }
      if (!rawRec || typeof rawRec !== 'object' || Array.isArray(rawRec)) {
        return null;
      }
      var cloned = tryCloneSerializable(rawRec);
      if (!cloned.ok || !cloned.value || typeof cloned.value !== 'object' || Array.isArray(cloned.value)) {
        return null;
      }
      var src = cloned.value;
      var phases = [];
      if (Array.isArray(src.completedPhases)) {
        for (var p = 0; p < src.completedPhases.length; p++) {
          var pn = parseInt(src.completedPhases[p], 10);
          if (pn >= 1 && pn <= 5 && phases.indexOf(pn) === -1) {
            phases.push(pn);
          }
        }
        phases.sort(function (a, b) { return a - b; });
      }
      var checked = [];
      if (Array.isArray(src.checkedChecklist)) {
        for (var c = 0; c < src.checkedChecklist.length; c++) {
          var cid = String(src.checkedChecklist[c] || '').trim();
          if (cid && checked.indexOf(cid) === -1) {
            checked.push(cid);
          }
        }
      }
      var reflRaw = (src.reflection && typeof src.reflection === 'object' && !Array.isArray(src.reflection))
        ? src.reflection
        : null;
      var refl = null;
      if (reflRaw) {
        var confNum = parseInt(reflRaw.confidence, 10);
        refl = {
          confidence: (confNum >= 1 && confNum <= 5) ? confNum : 3,
          privateAction: typeof reflRaw.privateAction === 'string' ? reflRaw.privateAction : '',
          stageAction: typeof reflRaw.stageAction === 'string' ? reflRaw.stageAction : ''
        };
      }
      return {
        completedPhases: phases,
        openerAnswer: typeof src.openerAnswer === 'string' ? src.openerAnswer : '',
        checkedChecklist: checked,
        reflection: refl,
        updatedAt: typeof src.updatedAt === 'string' ? src.updatedAt : ''
      };
    }

    function normalizeStore(parsed) {
      var base = createEmptyStore();
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
        return base;
      }
      if (parsed.prefs && typeof parsed.prefs === 'object' && !Array.isArray(parsed.prefs)) {
        base.prefs.muted = Boolean(parsed.prefs.muted);
        base.prefs.selectedLevel = typeof parsed.prefs.selectedLevel === 'number' ? parsed.prefs.selectedLevel : null;
        base.prefs.studentName = typeof parsed.prefs.studentName === 'string' ? parsed.prefs.studentName : '';
        base.prefs.studentClass = typeof parsed.prefs.studentClass === 'string' ? parsed.prefs.studentClass : '';
      }
      if (parsed.games && typeof parsed.games === 'object' && !Array.isArray(parsed.games)) {
        var gameKeys = Object.keys(parsed.games);
        for (var i = 0; i < gameKeys.length; i++) {
          var gk = gameKeys[i];
          if (!Object.prototype.hasOwnProperty.call(parsed.games, gk)) {
            continue;
          }
          var cleanRec = sanitizeGameRecord(gk, parsed.games[gk]);
          if (cleanRec) {
            defineOwnProp(base.games, gk, cleanRec);
          }
        }
      }
      if (parsed.lessons && typeof parsed.lessons === 'object' && !Array.isArray(parsed.lessons)) {
        var lessonKeys = Object.keys(parsed.lessons);
        for (var j = 0; j < lessonKeys.length; j++) {
          var lk = lessonKeys[j];
          if (!Object.prototype.hasOwnProperty.call(parsed.lessons, lk)) {
            continue;
          }
          var cleanLesson = sanitizeLessonRecord(lk, parsed.lessons[lk]);
          if (cleanLesson) {
            defineOwnProp(base.lessons, lk, cleanLesson);
          }
        }
      }
      if (parsed.kv && typeof parsed.kv === 'object' && !Array.isArray(parsed.kv)) {
        base.kv = copyToNullMap(parsed.kv);
      }
      return base;
    }

    function getNativeStorage() {
      try {
        var w = getWin();
        if (w && w.localStorage) {
          return w.localStorage;
        }
      } catch (_secErr) {
        return null;
      }
      return null;
    }

    function readRaw(key) {
      if (!writeFallbackActive) {
        var ls = getNativeStorage();
        if (ls) {
          try {
            var val = ls.getItem(key);
            if (val === null || typeof val === 'undefined') {
              delete memoryStore[key];
              return null;
            }
            memoryStore[key] = val;
            return val;
          } catch (_err) {
            // Fall through to in-memory mirror when native getItem throws
          }
        }
      }
      return Object.prototype.hasOwnProperty.call(memoryStore, key) ? memoryStore[key] : null;
    }

    function writeRaw(key, serialized) {
      memoryStore[key] = serialized;
      try {
        var ls = getNativeStorage();
        if (ls) {
          ls.setItem(key, serialized);
          writeFallbackActive = false;
          return true;
        }
      } catch (_err) {
        writeFallbackActive = true;
        return false;
      }
      writeFallbackActive = true;
      return false;
    }

    function removeRaw(key) {
      delete memoryStore[key];
      try {
        var ls = getNativeStorage();
        if (ls) {
          ls.removeItem(key);
          writeFallbackActive = false;
          return true;
        }
      } catch (_err) {
        writeFallbackActive = true;
        return false;
      }
      return false;
    }

    function readStore() {
      var raw = readRaw(STORAGE_KEY);
      if (!raw || typeof raw !== 'string') {
        return createEmptyStore();
      }
      try {
        return normalizeStore(JSON.parse(raw));
      } catch (_parseErr) {
        return createEmptyStore();
      }
    }

    function writeStore(store) {
      var serialized;
      try {
        serialized = JSON.stringify(store);
        if (typeof serialized !== 'string') {
          return false;
        }
      } catch (_serErr) {
        return false;
      }
      return writeRaw(STORAGE_KEY, serialized);
    }

    function isPersistent() {
      var probeKey = '__rocva_probe__';
      try {
        var ls = getNativeStorage();
        if (!ls) {
          return false;
        }
        ls.setItem(probeKey, '1');
        ls.removeItem(probeKey);
        return true;
      } catch (_err) {
        return false;
      }
    }

    function get(key, fallback) {
      var defaultVal = typeof fallback === 'undefined' ? null : fallback;
      if (typeof key !== 'string' || !key) {
        return defaultVal;
      }
      var store = readStore();
      if (Object.prototype.hasOwnProperty.call(store.kv, key) && typeof store.kv[key] !== 'undefined') {
        return cloneValue(store.kv[key]);
      }
      return defaultVal;
    }

    function set(key, value) {
      if (typeof key !== 'string' || !key) {
        return false;
      }
      var cloned = tryCloneSerializable(value);
      if (!cloned.ok) {
        return false;
      }
      var store = readStore();
      defineOwnProp(store.kv, key, cloned.value);
      if (key === 'sound_muted') {
        store.prefs.muted = Boolean(cloned.value);
      }
      return writeStore(store);
    }

    function remove(key) {
      if (typeof key !== 'string' || !key) {
        return false;
      }
      var store = readStore();
      if (Object.prototype.hasOwnProperty.call(store.kv, key)) {
        delete store.kv[key];
      }
      return writeStore(store);
    }

    function loadProgress() {
      var store = readStore();
      var byLevel = {
        1: { completed: 0, total: 5 },
        2: { completed: 0, total: 5 },
        3: { completed: 0, total: 5 },
        4: { completed: 0, total: 5 }
      };
      var completedCount = 0;
      var gameKeys = Object.keys(store.games);
      for (var i = 0; i < gameKeys.length; i++) {
        var rec = store.games[gameKeys[i]];
        if (
          rec &&
          rec.passed &&
          typeof rec.level === 'number' &&
          Number.isInteger(rec.level) &&
          Object.prototype.hasOwnProperty.call(byLevel, rec.level)
        ) {
          completedCount++;
          byLevel[rec.level].completed++;
        }
      }
      return {
        version: 1,
        games: cloneValue(store.games),
        lessons: cloneValue(store.lessons),
        prefs: cloneValue(store.prefs),
        summary: {
          completedCount: completedCount,
          totalGames: 20,
          byLevel: byLevel
        }
      };
    }

    function getLessonProgress(level, week) {
      var l = parseInt(level, 10);
      var w = parseInt(week, 10);
      if (!(l >= 1 && l <= 4) || !(w >= 1 && w <= 5)) {
        return null;
      }
      var store = readStore();
      var key = 'n' + l + '-w' + w;
      if (Object.prototype.hasOwnProperty.call(store.lessons, key)) {
        return cloneValue(store.lessons[key]);
      }
      return null;
    }

    function saveLessonProgress(level, week, patch) {
      var l = parseInt(level, 10);
      var w = parseInt(week, 10);
      if (!(l >= 1 && l <= 4) || !(w >= 1 && w <= 5)) {
        return null;
      }
      var store = readStore();
      var key = 'n' + l + '-w' + w;
      var prev = Object.prototype.hasOwnProperty.call(store.lessons, key) && store.lessons[key]
        ? cloneValue(store.lessons[key])
        : {
            completedPhases: [],
            openerAnswer: '',
            checkedChecklist: [],
            reflection: null,
            updatedAt: ''
          };
      var data = (patch && typeof patch === 'object' && !Array.isArray(patch)) ? patch : {};
      var merged = {
        completedPhases: Array.isArray(data.completedPhases) ? data.completedPhases : prev.completedPhases,
        openerAnswer: typeof data.openerAnswer === 'string' ? data.openerAnswer : prev.openerAnswer,
        checkedChecklist: Array.isArray(data.checkedChecklist) ? data.checkedChecklist : prev.checkedChecklist,
        reflection: (typeof data.reflection !== 'undefined') ? data.reflection : prev.reflection,
        updatedAt: typeof data.updatedAt === 'string' && data.updatedAt ? data.updatedAt : new Date().toISOString()
      };
      var clean = sanitizeLessonRecord(key, merged);
      if (!clean) {
        return null;
      }
      defineOwnProp(store.lessons, key, clean);
      store.prefs.selectedLevel = l;
      writeStore(store);
      return cloneValue(clean);
    }

    function saveGameResult(entry) {
      var data = entry || {};
      var level = data.level;
      var week = data.week;
      if (typeof level !== 'number' || !Number.isInteger(level) || level < 1 || level > 4) {
        throw new RangeError('Ongeldig MBO-niveau (verwacht 1..4): ' + data.level);
      }
      if (typeof week !== 'number' || !Number.isInteger(week) || week < 1 || week > 5) {
        throw new RangeError('Ongeldige week (verwacht 1..5): ' + data.week);
      }
      var rawScore = Number(data.score);
      var score = isFinite(rawScore) ? Math.max(0, Math.min(100, Math.round(rawScore))) : 0;

      var store = readStore();
      var gameKey = 'n' + level + '-w' + week;
      var prev = Object.prototype.hasOwnProperty.call(store.games, gameKey) && store.games[gameKey] && typeof store.games[gameKey] === 'object'
        ? store.games[gameKey]
        : {};

      var isPassedNow = typeof data.passed === 'boolean' ? (data.passed && score >= 80) : score >= 80;
      var prevPassed = Boolean(prev.passed);
      var prevCode = typeof prev.code === 'string' ? prev.code.trim() : '';
      var prevName = typeof prev.studentName === 'string' ? prev.studentName.trim() : '';
      var prevClass = typeof prev.studentClass === 'string' ? prev.studentClass.trim() : '';
      var prevCompletedAt = typeof prev.completedAt === 'string' ? prev.completedAt : '';
      var prevScore = typeof prev.score === 'number' && isFinite(prev.score) ? prev.score : 0;
      var prevBest = typeof prev.bestScore === 'number' && isFinite(prev.bestScore) ? prev.bestScore : prevScore;
      var finalPassed = Boolean(isPassedNow || prevPassed);
      var bestScore = Math.max(prevBest, score);
      var attempts = (typeof prev.attempts === 'number' && isFinite(prev.attempts) ? prev.attempts : 0) + 1;

      var cleanName = typeof data.studentName === 'string' ? data.studentName.trim() : '';
      var cleanClass = typeof data.studentClass === 'string' ? data.studentClass.trim() : '';
      var cleanCode = typeof data.code === 'string' ? data.code.trim() : '';
      var timestamp = typeof data.completedAt === 'string' && data.completedAt
        ? data.completedAt
        : new Date().toISOString();

      var recordScore;
      var recordCode;
      var recordName;
      var recordClass;
      var recordCompletedAt;

      if (prevPassed && prevCode) {
        if (isPassedNow && Boolean(cleanCode) && score >= prevScore) {
          recordScore = score;
          recordCode = cleanCode;
          recordName = cleanName || prevName || '';
          recordClass = cleanClass || prevClass || '';
          recordCompletedAt = timestamp;
        } else {
          recordScore = prevScore;
          recordCode = prevCode;
          recordName = prevName || '';
          recordClass = prevClass || '';
          recordCompletedAt = prevCompletedAt || timestamp;
        }
      } else if (prevPassed && !prevCode) {
        if (isPassedNow && Boolean(cleanCode)) {
          recordScore = score;
          recordCode = cleanCode;
          recordName = cleanName || prevName || '';
          recordClass = cleanClass || prevClass || '';
          recordCompletedAt = timestamp;
        } else {
          recordScore = Math.max(prevScore, isPassedNow ? score : 0);
          recordCode = '';
          recordName = prevName || cleanName || '';
          recordClass = prevClass || cleanClass || '';
          recordCompletedAt = prevCompletedAt || timestamp;
        }
      } else {
        recordScore = score;
        recordCode = isPassedNow ? cleanCode : '';
        recordName = cleanName || prevName || '';
        recordClass = cleanClass || prevClass || '';
        recordCompletedAt = timestamp;
      }

      var record = {
        level: level,
        week: week,
        score: recordScore,
        bestScore: bestScore,
        lastScore: score,
        passed: finalPassed,
        code: recordCode,
        studentName: recordName,
        studentClass: recordClass,
        completedAt: recordCompletedAt,
        attempts: attempts
      };

      defineOwnProp(store.games, gameKey, record);
      if (cleanName) {
        store.prefs.studentName = cleanName;
      }
      if (cleanClass) {
        store.prefs.studentClass = cleanClass;
      }
      store.prefs.selectedLevel = level;
      writeStore(store);
      return cloneValue(record);
    }

    function clearAll() {
      writeFallbackActive = false;
      removeRaw(STORAGE_KEY);
      return true;
    }

    return {
      get: get,
      set: set,
      remove: remove,
      loadProgress: loadProgress,
      getLessonProgress: getLessonProgress,
      saveLessonProgress: saveLessonProgress,
      saveGameResult: saveGameResult,
      isPersistent: isPersistent,
      clearAll: clearAll
    };
  })();

  /* ========================================================================
     2. EmbedMode — Canvas LMS ?embed=true & iframe auto-detection
     ======================================================================== */
  var EmbedMode = (function () {
    function isEmbed() {
      var w = getWin();
      if (!w) {
        return false;
      }
      var queryEmbed = false;
      try {
        if (w.location && typeof w.location.search === 'string') {
          var params = new URLSearchParams(w.location.search);
          var val = (params.get('embed') || '').trim().toLowerCase();
          queryEmbed = val === 'true' || val === '1';
        }
      } catch (_qErr) {
        queryEmbed = false;
      }

      var inIframe = false;
      try {
        if (typeof w.self !== 'undefined' && typeof w.top !== 'undefined') {
          inIframe = w.self !== w.top;
        }
      } catch (_crossOriginErr) {
        inIframe = true;
      }

      return queryEmbed || inIframe;
    }

    function apply() {
      var doc = getDoc();
      if (!doc || !doc.documentElement) {
        return false;
      }
      var embedded = isEmbed();
      if (embedded) {
        doc.documentElement.dataset.embed = 'true';
        var targets = doc.querySelectorAll('[data-hide-in-embed]');
        for (var i = 0; i < targets.length; i++) {
          targets[i].hidden = true;
          targets[i].setAttribute('aria-hidden', 'true');
        }
      } else {
        if (doc.documentElement.dataset && 'embed' in doc.documentElement.dataset) {
          delete doc.documentElement.dataset.embed;
        }
        doc.documentElement.removeAttribute('data-embed');
      }
      return embedded;
    }

    return {
      isEmbed: isEmbed,
      apply: apply
    };
  })();

  /* ========================================================================
     3. SoundFX — Lazy Web Audio Synthesizer (7 procedural cues + mute persist)
     ======================================================================== */
  var SoundFX = (function () {
    var audioCtx = null;
    var initialized = false;

    function isMuted() {
      return Boolean(SafeStorage.get('sound_muted', false));
    }

    function syncMuteButtons() {
      var doc = getDoc();
      if (!doc) {
        return;
      }
      var muted = isMuted();
      var buttons = doc.querySelectorAll('[data-btn-mute]');
      for (var i = 0; i < buttons.length; i++) {
        var btn = buttons[i];
        btn.setAttribute('aria-pressed', muted ? 'true' : 'false');
        btn.setAttribute(
          'aria-label',
          muted
            ? 'Geluid staat uit — klik om geluid aan te zetten'
            : 'Geluid staat aan — klik om geluid uit te zetten'
        );
        btn.innerHTML = renderIcon(muted ? 'mute' : 'speaker', 18) + '<span>' + (muted ? 'Geluid uit' : 'Geluid aan') + '</span>';
      }
    }

    function ensureContext() {
      try {
        var w = getWin();
        var AudioCtor = w && (w.AudioContext || w.webkitAudioContext);
        if (!AudioCtor) {
          return null;
        }
        if (!audioCtx) {
          audioCtx = new AudioCtor();
        }
        if (audioCtx && audioCtx.state === 'suspended' && typeof audioCtx.resume === 'function') {
          var p = audioCtx.resume();
          if (p && typeof p.catch === 'function') {
            p.catch(function () {});
          }
        }
        return audioCtx;
      } catch (_err) {
        return null;
      }
    }

    function unlockContext() {
      if (!isMuted()) {
        ensureContext();
      }
    }

    function init() {
      var doc = getDoc();
      if (doc && !initialized) {
        initialized = true;
        try {
          doc.addEventListener('pointerdown', unlockContext, { once: true, passive: true });
          doc.addEventListener('keydown', unlockContext, { once: true, passive: true });
        } catch (_e) {
          // Ignore listener failures in restricted environments
        }
      }
      syncMuteButtons();
      return true;
    }

    function setMuted(bool) {
      var next = Boolean(bool);
      SafeStorage.set('sound_muted', next);
      syncMuteButtons();
      return next;
    }

    function toggleMute() {
      var next = !isMuted();
      setMuted(next);
      if (!next) {
        play('click');
      }
      return next;
    }

    function scheduleTone(ctx, opts) {
      var now = opts.startTime;
      var dur = opts.duration;
      var peak = opts.gain || 0.08;
      var osc = ctx.createOscillator();
      var gainNode = ctx.createGain();
      osc.type = opts.wave || 'sine';
      osc.frequency.setValueAtTime(opts.freqStart, now);
      if (opts.freqEnd && opts.freqEnd !== opts.freqStart) {
        osc.frequency.exponentialRampToValueAtTime(Math.max(40, opts.freqEnd), now + dur);
      }

      gainNode.gain.setValueAtTime(0.0001, now);
      gainNode.gain.exponentialRampToValueAtTime(peak, now + Math.min(0.015, dur * 0.25));
      gainNode.gain.exponentialRampToValueAtTime(0.0001, now + dur);

      if (opts.lowpass) {
        var filter = ctx.createBiquadFilter();
        filter.type = 'lowpass';
        filter.frequency.setValueAtTime(opts.lowpass, now);
        osc.connect(filter);
        filter.connect(gainNode);
      } else {
        osc.connect(gainNode);
      }
      gainNode.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + dur + 0.01);
    }

    function play(type) {
      if (isMuted()) {
        return false;
      }
      var ctx = ensureContext();
      if (!ctx) {
        return false;
      }
      try {
        var t = ctx.currentTime;
        var cue = typeof type === 'string' ? type.toLowerCase() : 'click';

        if (cue === 'inspect') {
          scheduleTone(ctx, { wave: 'triangle', freqStart: 740, freqEnd: 988, startTime: t, duration: 0.095, gain: 0.09 });
        } else if (cue === 'success') {
          scheduleTone(ctx, { wave: 'triangle', freqStart: 523.25, startTime: t, duration: 0.085, gain: 0.11 });
          scheduleTone(ctx, { wave: 'triangle', freqStart: 659.25, startTime: t + 0.085, duration: 0.105, gain: 0.12 });
          scheduleTone(ctx, { wave: 'triangle', freqStart: 783.99, startTime: t + 0.19, duration: 0.16, gain: 0.12 });
        } else if (cue === 'error') {
          scheduleTone(ctx, { wave: 'sawtooth', freqStart: 210, startTime: t, duration: 0.10, gain: 0.08, lowpass: 600 });
          scheduleTone(ctx, { wave: 'sawtooth', freqStart: 160, startTime: t + 0.105, duration: 0.15, gain: 0.08, lowpass: 600 });
        } else if (cue === 'alert') {
          scheduleTone(ctx, { wave: 'square', freqStart: 880, startTime: t, duration: 0.065, gain: 0.07, lowpass: 1400 });
          scheduleTone(ctx, { wave: 'square', freqStart: 660, startTime: t + 0.07, duration: 0.065, gain: 0.07, lowpass: 1400 });
          scheduleTone(ctx, { wave: 'square', freqStart: 880, startTime: t + 0.14, duration: 0.065, gain: 0.07, lowpass: 1400 });
          scheduleTone(ctx, { wave: 'square', freqStart: 660, startTime: t + 0.21, duration: 0.065, gain: 0.07, lowpass: 1400 });
        } else if (cue === 'ring') {
          scheduleTone(ctx, { wave: 'sine', freqStart: 440, startTime: t, duration: 0.13, gain: 0.06 });
          scheduleTone(ctx, { wave: 'sine', freqStart: 480, startTime: t, duration: 0.13, gain: 0.06 });
          scheduleTone(ctx, { wave: 'sine', freqStart: 440, startTime: t + 0.195, duration: 0.13, gain: 0.06 });
          scheduleTone(ctx, { wave: 'sine', freqStart: 480, startTime: t + 0.195, duration: 0.13, gain: 0.06 });
        } else if (cue === 'fanfare') {
          scheduleTone(ctx, { wave: 'triangle', freqStart: 523.25, startTime: t, duration: 0.11, gain: 0.11 });
          scheduleTone(ctx, { wave: 'triangle', freqStart: 659.25, startTime: t + 0.10, duration: 0.11, gain: 0.12 });
          scheduleTone(ctx, { wave: 'triangle', freqStart: 783.99, startTime: t + 0.20, duration: 0.12, gain: 0.12 });
          scheduleTone(ctx, { wave: 'triangle', freqStart: 1046.50, startTime: t + 0.31, duration: 0.25, gain: 0.13 });
          scheduleTone(ctx, { wave: 'sine', freqStart: 523.25, startTime: t + 0.31, duration: 0.25, gain: 0.07 });
        } else {
          // Default & 'click'
          scheduleTone(ctx, { wave: 'sine', freqStart: 620, freqEnd: 480, startTime: t, duration: 0.045, gain: 0.08 });
        }
        return true;
      } catch (_playErr) {
        return false;
      }
    }

    return {
      init: init,
      play: play,
      isMuted: isMuted,
      setMuted: setMuted,
      toggleMute: toggleMute
    };
  })();

  /* ========================================================================
     4. VerifyCode — Normative Cross-Runtime FNV-1a 32-bit Verification Codes
     ======================================================================== */
  var VerifyCode = (function () {
    function normalizeName(name) {
      if (typeof name !== 'string') {
        return '';
      }
      return name.trim().toLowerCase().replace(/\s+/g, ' ');
    }

    function validateParams(level, week, score, name) {
      if (typeof level !== 'number' || !Number.isInteger(level) || level < 1 || level > 4) {
        throw new RangeError('Ongeldig MBO-niveau: verwacht geheel getal 1 t/m 4.');
      }
      if (typeof week !== 'number' || !Number.isInteger(week) || week < 1 || week > 5) {
        throw new RangeError('Ongeldige week: verwacht geheel getal 1 t/m 5.');
      }
      if (typeof score !== 'number' || !Number.isInteger(score) || score < 80 || score > 100) {
        throw new RangeError('Ongeldige score voor certificaatcode: verwacht geheel getal 80 t/m 100.');
      }
      var normalized = normalizeName(name);
      if (!normalized) {
        throw new RangeError('Vul een geldige naam in om een verificatiecode te maken.');
      }
      return normalized;
    }

    function computeChecksum(level, week, score, name) {
      var normalized = validateParams(level, week, score, name);
      var payload = 'v1|N' + level + '|W' + week + '|' + score + '|' + normalized + '|' + VERIFY_SALT;
      var bytes = utf8Bytes(payload);
      var h = FNV_OFFSET_BASIS;
      for (var i = 0; i < bytes.length; i++) {
        h ^= bytes[i];
        h = Math.imul(h, FNV_PRIME) >>> 0;
      }
      var folded = ((h >>> 16) ^ (h & 0xffff)) & 0xffff;
      return folded.toString(16).toUpperCase().padStart(4, '0');
    }

    function generate(level, week, score, name) {
      var hex = computeChecksum(level, week, score, name);
      return 'ROCVA-N' + level + '-W' + week + '-' + score + '-' + hex;
    }

    function verify(code, name) {
      if (typeof code !== 'string' || !code.trim()) {
        return { valid: false, reason: 'Geen verificatiecode ingevuld.' };
      }
      var normalized = normalizeName(name);
      if (!normalized) {
        return { valid: false, reason: 'Geen studentnaam ingevuld.' };
      }

      var cleaned = code.trim().toUpperCase();
      var match = /^ROCVA-N(\d+)-W(\d+)-(\d+)-([0-9A-F]{4})$/.exec(cleaned);
      if (!match) {
        return { valid: false, reason: 'Code heeft niet het juiste formaat (ROCVA-N<1-4>-W<1-5>-<80-100>-<4HEX>).' };
      }

      var rawLevel = match[1];
      var rawWeek = match[2];
      var rawScore = match[3];
      var providedHex = match[4];

      var level = parseInt(rawLevel, 10);
      var week = parseInt(rawWeek, 10);
      var score = parseInt(rawScore, 10);

      // Reject leading zeros (e.g. N01, W02, 080)
      if (String(level) !== rawLevel || String(week) !== rawWeek || String(score) !== rawScore) {
        return { valid: false, reason: 'Ongeldige notatie met voorloopnullen in verificatiecode.' };
      }

      if (level < 1 || level > 4) {
        return { valid: false, reason: 'Ongeldig MBO-niveau in verificatiecode (1 t/m 4 vereist).' };
      }
      if (week < 1 || week > 5) {
        return { valid: false, reason: 'Ongeldige week in verificatiecode (1 t/m 5 vereist).' };
      }
      if (score < 80 || score > 100) {
        return { valid: false, reason: 'Ongeldige score in verificatiecode (minimaal 80 en maximaal 100 vereist).' };
      }

      var expectedHex = computeChecksum(level, week, score, normalized);
      if (providedHex !== expectedHex) {
        return {
          valid: false,
          level: level,
          week: week,
          score: score,
          reason: 'Controlecode klopt niet bij deze naam, week, niveau of score.'
        };
      }

      return {
        valid: true,
        level: level,
        week: week,
        score: score,
        normalizedName: normalized,
        code: cleaned
      };
    }

    return {
      normalizeName: normalizeName,
      computeChecksum: computeChecksum,
      generate: generate,
      verify: verify
    };
  })();

  /* ========================================================================
     5. HUD — Progress, Score, Errors, Reset, Mute, N1 Read-Aloud & Feedback
     ======================================================================== */
  var HUD = (function () {
    var hostEl = null;
    var resetCallback = null;
    var isSpeaking = false;
    var state = {
      level: 1,
      week: 1,
      done: 0,
      total: 0,
      score: 0,
      errors: 0,
      passThreshold: 80,
      readAloud: false,
      feedback: {
        kind: 'neutral',
        title: '',
        explanation: '',
        ruleRef: ''
      }
    };

    var ALLOWED_KINDS = {
      neutral: true,
      info: true,
      success: true,
      warning: true,
      danger: true,
      error: true
    };

    function updateReadAloudButton(speaking) {
      isSpeaking = Boolean(speaking);
      if (!hostEl) return;
      var btn = hostEl.querySelector('[data-btn-read-aloud]');
      if (btn) {
        btn.setAttribute('aria-pressed', isSpeaking ? 'true' : 'false');
        var labelSpan = btn.querySelector('span');
        if (labelSpan) {
          labelSpan.textContent = isSpeaking ? 'Stop voorlezen' : 'Lees voor';
        }
      }
    }

    function speak(text) {
      var w = getWin();
      var doc = getDoc();
      try {
        if (!w || typeof w.speechSynthesis !== 'object' || !w.speechSynthesis || typeof w.SpeechSynthesisUtterance !== 'function') {
          updateReadAloudButton(false);
          return false;
        }
        var cleanText = typeof text === 'string' ? text.trim() : '';
        if (!cleanText) {
          var parts = [];
          if (state.feedback.title) parts.push(state.feedback.title);
          if (state.feedback.explanation) parts.push(state.feedback.explanation);
          cleanText = parts.join('. ').trim();
        }
        if (!cleanText && doc) {
          var rootEl = doc.querySelector('[data-game-root]');
          var h1El = doc.querySelector('h1');
          var subEl = doc.querySelector('.game-subtitle');
          var fallbackParts = [];
          if (h1El && h1El.textContent) fallbackParts.push(h1El.textContent.trim());
          if (subEl && subEl.textContent) fallbackParts.push(subEl.textContent.trim());
          if (rootEl && rootEl.textContent && !fallbackParts.length) {
            fallbackParts.push(rootEl.textContent.trim().slice(0, 260));
          }
          cleanText = fallbackParts.join('. ').trim();
        }
        if (!cleanText) {
          return false;
        }

        w.speechSynthesis.cancel();
        var utterance = new w.SpeechSynthesisUtterance(cleanText);
        utterance.lang = 'nl-NL';
        utterance.rate = 0.95;

        try {
          var voices = typeof w.speechSynthesis.getVoices === 'function' ? w.speechSynthesis.getVoices() : [];
          if (Array.isArray(voices) && voices.length > 0) {
            for (var i = 0; i < voices.length; i++) {
              if (voices[i] && typeof voices[i].lang === 'string' && voices[i].lang.toLowerCase().indexOf('nl') === 0) {
                utterance.voice = voices[i];
                break;
              }
            }
          }
        } catch (_vErr) {
          // Proceed cleanly without specific voice
        }

        utterance.onstart = function () { updateReadAloudButton(true); };
        utterance.onend = function () { updateReadAloudButton(false); };
        utterance.onerror = function () { updateReadAloudButton(false); };
        w.speechSynthesis.speak(utterance);
        return true;
      } catch (_ttsErr) {
        updateReadAloudButton(false);
        return false;
      }
    }

    function renderMetrics() {
      if (!hostEl) return;
      var progEl = hostEl.querySelector('[data-hud-progress]');
      var barEl = hostEl.querySelector('[data-hud-progressbar]');
      var fillEl = hostEl.querySelector('[data-hud-progress-fill]');
      var scoreEl = hostEl.querySelector('[data-hud-score]');
      var errEl = hostEl.querySelector('[data-hud-errors]');

      var safeTotal = Math.max(0, state.total);
      var safeDone = Math.max(0, Math.min(safeTotal || state.done, state.done));
      var pctDone = safeTotal > 0 ? Math.round((safeDone / safeTotal) * 100) : 0;

      if (progEl) {
        progEl.textContent = safeDone + ' / ' + safeTotal;
      }
      if (barEl) {
        barEl.setAttribute('aria-valuemax', String(safeTotal));
        barEl.setAttribute('aria-valuenow', String(safeDone));
      }
      if (fillEl) {
        fillEl.style.width = pctDone + '%';
        if (safeTotal > 0 && safeDone >= safeTotal) {
          fillEl.classList.add('is-complete');
        } else {
          fillEl.classList.remove('is-complete');
        }
      }
      if (scoreEl) {
        var passing = state.score >= state.passThreshold;
        scoreEl.textContent = state.score + '%';
        scoreEl.dataset.passing = passing ? 'true' : 'false';
        if (passing) {
          scoreEl.classList.add('is-passing');
        } else {
          scoreEl.classList.remove('is-passing');
        }
      }
      if (errEl) {
        errEl.textContent = String(state.errors);
        if (state.errors > 0) {
          errEl.classList.add('has-errors');
        } else {
          errEl.classList.remove('has-errors');
        }
      }
    }

    function setProgress(done, total) {
      var d = Number(done);
      var t = typeof total !== 'undefined' ? Number(total) : state.total;
      state.done = isFinite(d) && d >= 0 ? Math.round(d) : 0;
      state.total = isFinite(t) && t >= 0 ? Math.round(t) : state.total;
      renderMetrics();
      return HUD;
    }

    function setScore(pct) {
      var s = Number(pct);
      state.score = isFinite(s) ? Math.max(0, Math.min(100, Math.round(s))) : 0;
      renderMetrics();
      return HUD;
    }

    function incrementErrors() {
      state.errors += 1;
      renderMetrics();
      return state.errors;
    }

    function resetErrors() {
      state.errors = 0;
      renderMetrics();
      return state.errors;
    }

    function setFeedback(kind, title, explanation, ruleRef) {
      var lowerKind = typeof kind === 'string' ? kind.toLowerCase() : '';
      var normalizedKind = Object.prototype.hasOwnProperty.call(ALLOWED_KINDS, lowerKind)
        ? lowerKind
        : 'neutral';
      state.feedback = {
        kind: normalizedKind,
        title: typeof title === 'string' ? title : '',
        explanation: typeof explanation === 'string' ? explanation : '',
        ruleRef: typeof ruleRef === 'string' ? ruleRef : ''
      };

      if (!hostEl) return HUD;
      var banner = hostEl.querySelector('[data-feedback-banner]');
      if (!banner) return HUD;

      banner.setAttribute('data-feedback-kind', normalizedKind);

      var iconEl = banner.querySelector('.feedback-banner__icon');
      var titleEl = banner.querySelector('[data-feedback-title]');
      var textEl = banner.querySelector('[data-feedback-explanation]');
      var ruleEl = banner.querySelector('[data-feedback-rule]');

      if (iconEl) {
        iconEl.innerHTML = renderStatusIcon(normalizedKind, 20);
      }
      if (titleEl) {
        titleEl.textContent = state.feedback.title;
      }
      if (textEl) {
        textEl.textContent = state.feedback.explanation;
      }
      if (ruleEl) {
        if (state.feedback.ruleRef) {
          ruleEl.textContent = state.feedback.ruleRef;
          ruleEl.hidden = false;
        } else {
          ruleEl.textContent = '';
          ruleEl.hidden = true;
        }
      }
      return HUD;
    }

    function onReset(fn) {
      resetCallback = typeof fn === 'function' ? fn : null;
      return HUD;
    }

    function getState() {
      return cloneValue(state);
    }

    function mount(containerEl, opts) {
      if (!containerEl) {
        return HUD;
      }
      var o = opts || {};
      hostEl = containerEl;
      state.level = Number.isInteger(o.level) && o.level >= 1 && o.level <= 4 ? o.level : state.level;
      state.week = Number.isInteger(o.week) && o.week >= 1 && o.week <= 5 ? o.week : state.week;
      state.total = typeof o.totalTasks === 'number' && isFinite(o.totalTasks) && o.totalTasks >= 0 ? Math.round(o.totalTasks) : 0;
      state.done = 0;
      state.score = 0;
      state.errors = 0;
      state.passThreshold = (typeof o.passThreshold === 'number' && isFinite(o.passThreshold))
        ? Math.max(80, Math.min(100, Math.round(o.passThreshold)))
        : 80;
      state.readAloud = Boolean(o.readAloud);
      resetCallback = typeof o.onReset === 'function' ? o.onReset : null;

      var readAloudBtnHtml = state.readAloud
        ? '<button type="button" class="btn btn-secondary" data-btn-read-aloud aria-pressed="false">' +
          renderIcon('speaker', 18) + '<span>Lees voor</span></button>'
        : '';

      containerEl.innerHTML =
        '<div class="hud-bar">' +
        '<div class="hud-metrics">' +
        '<div class="hud-metric hud-metric--progress">' +
        '<div class="hud-progress-row">' +
        '<span class="hud-label">Voortgang</span>' +
        '<span class="hud-value" data-hud-progress>0 / ' + state.total + '</span>' +
        '</div>' +
        '<div class="hud-progress-track" data-hud-progressbar role="progressbar" aria-label="Voortgang opdrachten" aria-valuemin="0" aria-valuemax="' + state.total + '" aria-valuenow="0">' +
        '<div class="hud-progress-fill" data-hud-progress-fill></div>' +
        '</div>' +
        '</div>' +
        '<div class="hud-metric">' +
        '<span class="hud-label">Score</span>' +
        '<span class="hud-badge" data-hud-score data-passing="false">0%</span>' +
        '</div>' +
        '<div class="hud-metric">' +
        '<span class="hud-label">Fouten</span>' +
        '<span class="hud-badge" data-hud-errors>0</span>' +
        '</div>' +
        '</div>' +
        '<div class="hud-actions">' +
        readAloudBtnHtml +
        '<button type="button" class="btn btn-secondary" data-btn-mute aria-pressed="false"></button>' +
        '<button type="button" class="btn btn-secondary" data-btn-reset>' + renderIcon('reset', 18) + '<span>Opnieuw</span></button>' +
        '</div>' +
        '</div>' +
        '<div data-feedback-banner data-feedback-kind="neutral" role="status" aria-live="polite" aria-atomic="true">' +
        '<span class="feedback-banner__icon" aria-hidden="true"></span>' +
        '<div class="feedback-banner__body">' +
        '<div class="feedback-banner__title" data-feedback-title></div>' +
        '<div class="feedback-banner__text" data-feedback-explanation></div>' +
        '<span class="feedback-rule-ref" data-feedback-rule hidden></span>' +
        '</div>' +
        '</div>';

      // Sync mute button label and attach listeners cleanly (re-mount replaces innerHTML so zero duplicate listeners)
      SoundFX.init();

      var muteBtn = containerEl.querySelector('[data-btn-mute]');
      if (muteBtn) {
        muteBtn.addEventListener('click', function () {
          SoundFX.toggleMute();
        });
      }

      var resetBtn = containerEl.querySelector('[data-btn-reset]');
      if (resetBtn) {
        resetBtn.addEventListener('click', function () {
          SoundFX.play('click');
          resetErrors();
          setFeedback('neutral', 'Opdracht opnieuw gestart', 'Je kunt nu opnieuw beginnen.');
          if (typeof resetCallback === 'function') {
            resetCallback();
          }
        });
      }

      var readBtn = containerEl.querySelector('[data-btn-read-aloud]');
      if (readBtn) {
        readBtn.addEventListener('click', function () {
          var w = getWin();
          if (isSpeaking && w && w.speechSynthesis) {
            try {
              w.speechSynthesis.cancel();
            } catch (_c) {}
            updateReadAloudButton(false);
          } else {
            speak();
          }
        });
      }

      renderMetrics();
      if (typeof o.initialFeedback === 'string' && o.initialFeedback.trim()) {
        setFeedback('info', 'Aan de slag', o.initialFeedback.trim());
      } else {
        setFeedback('neutral', 'Klaar om te starten', 'Voer de acties uit in de praktijkgame. Minimaal ' + state.passThreshold + '% is nodig voor het ROCvA Certificaat.');
      }

      return HUD;
    }

    return {
      mount: mount,
      setProgress: setProgress,
      setScore: setScore,
      incrementErrors: incrementErrors,
      resetErrors: resetErrors,
      setFeedback: setFeedback,
      onReset: onReset,
      speak: speak,
      getState: getState
    };
  })();

  /* ========================================================================
     6. Certificate — >=80% Unlock, SVG Preview, Print/PDF, Download, Copy
     ======================================================================== */
  var Certificate = (function () {
    var activeCelebration = null;

    function buildFallbackCertificateSvg(data, opts) {
      var o = opts || {};
      var safeName = escapeXml(data.studentName || 'Student MBO');
      var safeClass = escapeXml(data.studentClass || '');
      var safeGame = escapeXml(data.gameTitle || 'Cyber Awareness Praktijkgame');
      var safeWeek = escapeXml(data.weekTitle || ('Week ' + data.week));
      var safeLevel = escapeXml(data.levelName || ('MBO Niveau ' + data.level));
      var safeCode = escapeXml(data.verifyCode || data.code || '');
      var safeDate = escapeXml(data.issuedDate || data.dateStr || '');
      var scoreNum = Math.round(Number(data.score) || 80);

      var svg =
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 794" width="1120" height="794" role="img" aria-label="ROC van Amsterdam Certificaat voor ' + safeName + '">' +
        '<rect x="0" y="0" width="1120" height="794" fill="#FFFFFF"/>' +
        '<rect x="24" y="24" width="1072" height="746" rx="8" fill="none" stroke="#1B1918" stroke-width="3"/>' +
        '<rect x="24" y="24" width="1072" height="16" fill="#ED1A3B"/>' +
        '<text x="560" y="130" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="22" font-weight="700">ROC van Amsterdam — Alle mbo-colleges</text>' +
        '<text x="560" y="190" text-anchor="middle" fill="#C8102E" font-family="system-ui, sans-serif" font-size="16" font-weight="700">CERTIFICAAT CYBER AWARENESS MBO</text>' +
        '<text x="560" y="290" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="34" font-weight="800">' + safeName + '</text>' +
        (safeClass ? '<text x="560" y="334" text-anchor="middle" fill="#4A5A6B" font-family="system-ui, sans-serif" font-size="16">Klas: ' + safeClass + '</text>' : '') +
        '<text x="560" y="400" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="22" font-weight="700">' + safeGame + '</text>' +
        '<text x="560" y="440" text-anchor="middle" fill="#4A5A6B" font-family="system-ui, sans-serif" font-size="16">' + safeWeek + ' • ' + safeLevel + ' • Score: ' + scoreNum + '%</text>' +
        '<rect x="260" y="510" width="600" height="68" rx="8" fill="#1B1918"/>' +
        '<text x="560" y="553" text-anchor="middle" fill="#FFFFFF" font-family="ui-monospace, monospace" font-size="22" font-weight="700">' + safeCode + '</text>' +
        '<text x="560" y="640" text-anchor="middle" fill="#596775" font-family="system-ui, sans-serif" font-size="14">Uitgereikt op ' + safeDate + '</text>' +
        '</svg>';
      return o.xmlProlog ? '<?xml version="1.0" encoding="UTF-8"?>\n' + svg : svg;
    }

    function drawFallbackCelebration(canvasEl) {
      if (!canvasEl || typeof canvasEl.getContext !== 'function') {
        return { stop: function () {} };
      }
      var ctx = null;
      try {
        ctx = canvasEl.getContext('2d');
      } catch (_e) {
        return { stop: function () {} };
      }
      if (!ctx) return { stop: function () {} };
      var w = canvasEl.width || 560;
      var h = canvasEl.height || 120;
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = '#ED1A3B';
      ctx.beginPath();
      ctx.moveTo(w / 2, 18);
      ctx.lineTo(w / 2 + 28, 30);
      ctx.lineTo(w / 2 + 28, 62);
      ctx.lineTo(w / 2, 102);
      ctx.lineTo(w / 2 - 28, 62);
      ctx.lineTo(w / 2 - 28, 30);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(w / 2 - 10, 58);
      ctx.lineTo(w / 2 - 2, 68);
      ctx.lineTo(w / 2 + 12, 48);
      ctx.stroke();
      return { stop: function () {} };
    }

    function copyTextWithFallback(text, codeOutputEl, statusEl) {
      var w = getWin();
      var doc = getDoc();

      function setStatus(msg) {
        if (statusEl) {
          statusEl.textContent = msg;
        }
      }

      function tryExecCommandFallback() {
        if (!doc || !doc.body) {
          setStatus('Selecteer de code en druk op Ctrl+C / Cmd+C.');
          return;
        }
        var ta = doc.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        ta.style.top = '0';
        doc.body.appendChild(ta);
        var copied = false;
        try {
          ta.focus();
          ta.select();
          if (typeof doc.execCommand === 'function') {
            copied = Boolean(doc.execCommand('copy'));
          }
        } catch (_copyErr) {
          copied = false;
        } finally {
          if (ta.parentNode) {
            ta.parentNode.removeChild(ta);
          }
        }
        if (copied) {
          setStatus('Verificatiecode gekopieerd!');
        } else {
          try {
            if (codeOutputEl && w && typeof w.getSelection === 'function' && doc.createRange) {
              var range = doc.createRange();
              range.selectNodeContents(codeOutputEl);
              var sel = w.getSelection();
              sel.removeAllRanges();
              sel.addRange(range);
            }
          } catch (_selErr) {}
          setStatus('Selecteer de code en druk op Ctrl+C / Cmd+C.');
        }
      }

      try {
        if (w && w.navigator && w.navigator.clipboard && typeof w.navigator.clipboard.writeText === 'function') {
          w.navigator.clipboard.writeText(text).then(
            function () {
              setStatus('Verificatiecode gekopieerd!');
            },
            function () {
              tryExecCommandFallback();
            }
          );
          return;
        }
      } catch (_navErr) {
        // Fall through cleanly
      }
      tryExecCommandFallback();
    }

    function formatDutchDate(dateObj) {
      var d = dateObj instanceof Date ? dateObj : new Date();
      var months = [
        'januari', 'februari', 'maart', 'april', 'mei', 'juni',
        'juli', 'augustus', 'september', 'oktober', 'november', 'december'
      ];
      return d.getDate() + ' ' + months[d.getMonth()] + ' ' + d.getFullYear();
    }

    function safeFileSlug(name) {
      var slug = String(name || 'student')
        .toLowerCase()
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '')
        .slice(0, 32);
      return slug || 'student';
    }

    function hide(containerEl) {
      if (activeCelebration && typeof activeCelebration.stop === 'function') {
        activeCelebration.stop();
        activeCelebration = null;
      }
      if (!containerEl) return;
      containerEl.hidden = true;
      containerEl.innerHTML = '';
    }

    function show(containerEl, opts) {
      if (!containerEl) return;
      if (activeCelebration && typeof activeCelebration.stop === 'function') {
        activeCelebration.stop();
        activeCelebration = null;
      }

      var o = opts || {};
      var level = Number.isInteger(o.level) && o.level >= 1 && o.level <= 4 ? o.level : 1;
      var week = Number.isInteger(o.week) && o.week >= 1 && o.week <= 5 ? o.week : 1;
      var threshold = (typeof o.passThreshold === 'number' && isFinite(o.passThreshold))
        ? Math.max(80, Math.min(100, Math.round(o.passThreshold)))
        : 80;
      var rawFinalScore = Number(o.score);
      var finalScore = isFinite(rawFinalScore) ? Math.max(0, Math.min(100, Math.round(rawFinalScore))) : 0;
      var passed = finalScore >= threshold;

      var curriculum = getCurriculumData();
      var levelMeta = curriculum && typeof curriculum.getLevel === 'function' ? curriculum.getLevel(level) : null;
      var weekMeta = curriculum && typeof curriculum.getWeek === 'function' ? curriculum.getWeek(week) : null;
      var levelName = o.levelName || (levelMeta ? levelMeta.name : ('MBO Niveau ' + level));
      var weekTitle = o.weekTitle || (weekMeta ? weekMeta.title : ('Week ' + week + ' — Cyber Awareness MBO'));
      var gameTitle = o.gameTitle || 'Cyber Awareness Praktijkgame';

      containerEl.hidden = false;
      containerEl.setAttribute('data-certificate-panel', '');
      containerEl.dataset.passed = passed ? 'true' : 'false';

      if (!passed) {
        SoundFX.play('error');
        try {
          SafeStorage.saveGameResult({
            level: level,
            week: week,
            score: finalScore,
            passed: false,
            code: ''
          });
        } catch (_saveErr) {}

        containerEl.innerHTML =
          '<div class="cert-retry-card">' +
          '<div class="cert-header">' +
          '<div>' +
          '<h2>Nog niet gehaald — probeer het nog een keer!</h2>' +
          '<p>Je hebt <strong>' + finalScore + '%</strong> behaald. Voor het ROC van Amsterdam Certificaat heb je minimaal <strong>' + threshold + '%</strong> nodig.</p>' +
          '</div>' +
          '<span class="cert-score-pill cert-score-pill--retry">' + renderStatusIcon('warning', 20) + '<span>' + finalScore + '% / ' + threshold + '%</span></span>' +
          '</div>' +
          '<p>Tip: open eerst <em>Uitleg, leerdoelen &amp; echte gebeurtenissen</em> bovenaan de pagina, bekijk de basisregels en speel de opdracht opnieuw.</p>' +
          '<div class="btn-group">' +
          '<button type="button" class="btn btn-primary" data-btn-retry>' + renderIcon('reset', 18) + '<span>Opnieuw proberen</span></button>' +
          '</div>' +
          '</div>';

        var retryBtn = containerEl.querySelector('[data-btn-retry]');
        if (retryBtn) {
          retryBtn.addEventListener('click', function () {
            SoundFX.play('click');
            hide(containerEl);
            if (typeof o.onRetry === 'function') {
              o.onRetry();
            }
          });
        }
        return;
      }

      // Passed >= threshold
      SoundFX.play('fanfare');
      var progress = SafeStorage.loadProgress();
      var savedName = progress && progress.prefs && progress.prefs.studentName ? progress.prefs.studentName : '';
      var savedClass = progress && progress.prefs && progress.prefs.studentClass ? progress.prefs.studentClass : '';

      containerEl.innerHTML =
        '<div class="cert-card">' +
        '<canvas class="cert-celebration-canvas no-print" data-cert-celebration width="560" height="120" aria-hidden="true"></canvas>' +
        '<div class="cert-header cert-controls-no-print no-print">' +
        '<div>' +
        '<h2>Gefeliciteerd! Praktijkgame gehaald</h2>' +
        '<p>Vul je naam in om jouw officiële ROC van Amsterdam Certificaat en Canvas verificatiecode aan te maken.</p>' +
        '</div>' +
        '<span class="cert-score-pill cert-score-pill--pass">' + renderStatusIcon('success', 20) + '<span>Score: ' + finalScore + '%</span></span>' +
        '</div>' +
        '<form class="cert-form cert-controls-no-print no-print" data-cert-form novalidate>' +
        '<div class="cert-form-row">' +
        '<div class="form-field">' +
        '<label class="form-label" for="rocva-student-name">Volledige naam (verplicht)</label>' +
        '<input id="rocva-student-name" class="input" type="text" data-student-name-input required maxlength="80" autocomplete="name" placeholder="Bijv. Sanne de Vries">' +
        '</div>' +
        '<div class="form-field">' +
        '<label class="form-label" for="rocva-student-class">Klas / groep (optioneel)</label>' +
        '<input id="rocva-student-class" class="input" type="text" data-student-class-input maxlength="30" placeholder="Bijv. MBO2-A">' +
        '</div>' +
        '</div>' +
        '<p class="cert-form-error" data-cert-form-error role="alert" hidden></p>' +
        '<div class="btn-group">' +
        '<button type="submit" class="btn btn-primary" data-generate-cert-btn>' + renderIcon('shield', 18) + '<span>Genereer certificaat &amp; code</span></button>' +
        '</div>' +
        '</form>' +
        '<div data-cert-result hidden>' +
        '<div class="cert-code-box cert-controls-no-print no-print">' +
        '<div class="cert-code-meta">' +
        '<span class="cert-code-label">Jouw Canvas verificatiecode</span>' +
        '<code data-verify-code-output></code>' +
        '<span class="cert-copy-status" data-copy-status role="status" aria-live="polite"></span>' +
        '</div>' +
        '<button type="button" class="btn btn-dark" data-btn-copy-code>' + renderIcon('copy', 18) + '<span>Kopieer verificatiecode</span></button>' +
        '</div>' +
        '<div class="cert-actions cert-controls-no-print no-print" style="margin-top: 12px; margin-bottom: 12px;">' +
        '<button type="button" class="btn btn-primary" data-btn-print-cert>' + renderIcon('print', 18) + '<span>Printen / Opslaan als PDF</span></button>' +
        '<button type="button" class="btn btn-secondary" data-btn-download-cert>' + renderIcon('download', 18) + '<span>Download Certificaat (SVG)</span></button>' +
        '</div>' +
        '<div class="cert-print-sheet" data-cert-preview></div>' +
        '</div>' +
        '</div>';

      var nameInput = containerEl.querySelector('[data-student-name-input]');
      var classInput = containerEl.querySelector('[data-student-class-input]');
      if (nameInput && savedName) nameInput.value = savedName;
      if (classInput && savedClass) classInput.value = savedClass;

      var canvasEl = containerEl.querySelector('[data-cert-celebration]');
      var svgToolkit = getSVGScenes();
      if (canvasEl) {
        if (svgToolkit && typeof svgToolkit.playShieldCelebration === 'function') {
          activeCelebration = svgToolkit.playShieldCelebration(canvasEl);
        } else if (svgToolkit && typeof svgToolkit.animateShieldCelebration === 'function') {
          activeCelebration = svgToolkit.animateShieldCelebration(canvasEl);
        } else {
          activeCelebration = drawFallbackCelebration(canvasEl);
        }
      }

      var formEl = containerEl.querySelector('[data-cert-form]');
      var errorEl = containerEl.querySelector('[data-cert-form-error]');
      var resultEl = containerEl.querySelector('[data-cert-result]');
      var codeOutEl = containerEl.querySelector('[data-verify-code-output]');
      var copyStatusEl = containerEl.querySelector('[data-copy-status]');
      var previewEl = containerEl.querySelector('[data-cert-preview]');
      var copyBtn = containerEl.querySelector('[data-btn-copy-code]');
      var printBtn = containerEl.querySelector('[data-btn-print-cert]');
      var downloadBtn = containerEl.querySelector('[data-btn-download-cert]');

      var currentCode = '';
      var currentDownloadSvg = '';
      var currentName = '';

      if (formEl) {
        formEl.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var rawName = nameInput ? nameInput.value.trim() : '';
          var rawClass = classInput ? classInput.value.trim() : '';

          if (!rawName) {
            if (nameInput) {
              nameInput.setAttribute('aria-invalid', 'true');
            }
            if (errorEl) {
              errorEl.textContent = 'Vul eerst je volledige naam in.';
              errorEl.hidden = false;
            }
            SoundFX.play('error');
            if (nameInput) nameInput.focus();
            return;
          }

          if (nameInput) {
            nameInput.removeAttribute('aria-invalid');
          }
          if (errorEl) {
            errorEl.textContent = '';
            errorEl.hidden = true;
          }

          var code = VerifyCode.generate(level, week, finalScore, rawName);
          var issuedDate = formatDutchDate(new Date());
          currentCode = code;
          currentName = rawName;

          var certPayload = {
            studentName: rawName,
            studentClass: rawClass,
            level: level,
            levelName: levelName,
            week: week,
            weekTitle: weekTitle,
            gameTitle: gameTitle,
            score: finalScore,
            verifyCode: code,
            code: code,
            issuedDate: issuedDate,
            dateStr: issuedDate
          };

          var toolkit = getSVGScenes();
          var previewSvg = '';
          if (toolkit && typeof toolkit.buildCertificateSVG === 'function') {
            previewSvg = toolkit.buildCertificateSVG(certPayload, { xmlProlog: false });
            currentDownloadSvg = toolkit.buildCertificateSVG(certPayload, { xmlProlog: true });
          } else {
            previewSvg = buildFallbackCertificateSvg(certPayload, { xmlProlog: false });
            currentDownloadSvg = buildFallbackCertificateSvg(certPayload, { xmlProlog: true });
          }

          if (codeOutEl) codeOutEl.textContent = code;
          if (copyStatusEl) copyStatusEl.textContent = '';
          if (previewEl) previewEl.innerHTML = previewSvg;
          if (resultEl) resultEl.hidden = false;

          SoundFX.play('success');

          try {
            SafeStorage.saveGameResult({
              level: level,
              week: week,
              score: finalScore,
              passed: true,
              code: code,
              studentName: rawName,
              studentClass: rawClass,
              completedAt: new Date().toISOString()
            });
          } catch (_sErr) {}

          try {
            var w = getWin();
            if (w && typeof w.CustomEvent === 'function') {
              containerEl.dispatchEvent(new w.CustomEvent('rocva:certificate-generated', {
                bubbles: true,
                detail: {
                  level: level,
                  week: week,
                  score: finalScore,
                  code: code,
                  studentName: rawName,
                  studentClass: rawClass
                }
              }));
            }
          } catch (_evtErr) {}
        });
      }

      if (copyBtn) {
        copyBtn.addEventListener('click', function () {
          if (!currentCode) return;
          SoundFX.play('click');
          copyTextWithFallback(currentCode, codeOutEl, copyStatusEl);
        });
      }

      if (printBtn) {
        printBtn.addEventListener('click', function () {
          SoundFX.play('click');
          try {
            var w = getWin();
            if (w && typeof w.print === 'function') {
              w.print();
            }
          } catch (_printErr) {}
        });
      }

      if (downloadBtn) {
        downloadBtn.addEventListener('click', function () {
          if (!currentDownloadSvg) return;
          SoundFX.play('click');
          var w = getWin();
          var doc = getDoc();
          if (!w || !doc || typeof w.Blob !== 'function' || !w.URL || typeof w.URL.createObjectURL !== 'function') {
            return;
          }
          try {
            var blob = new w.Blob([currentDownloadSvg], { type: 'image/svg+xml;charset=utf-8' });
            var url = w.URL.createObjectURL(blob);
            var link = doc.createElement('a');
            link.href = url;
            link.download = 'rocva-certificaat-n' + level + '-w' + week + '-' + safeFileSlug(currentName) + '.svg';
            doc.body.appendChild(link);
            link.click();
            if (link.parentNode) {
              link.parentNode.removeChild(link);
            }
            if (typeof w.setTimeout === 'function') {
              w.setTimeout(function () {
                try {
                  w.URL.revokeObjectURL(url);
                } catch (_rErr) {}
              }, 1000);
            }
          } catch (_dlErr) {}
        });
      }
    }

    return {
      show: show,
      hide: hide
    };
  })();

  /* ========================================================================
     7. hydrateExplanationDrawer — Uitleg, Leerdoelen, Kaders & Echte Gebeurtenissen
     ======================================================================== */
  function hydrateExplanationDrawer(config, curriculumArg) {
    var doc = getDoc();
    if (!doc) return false;

    var cfg = config || {};
    var curriculum = curriculumArg || getCurriculumData();
    var toggleBtn = doc.querySelector('[data-explanation-toggle]');
    var drawer = doc.querySelector('[data-explanation-drawer]');
    if (!toggleBtn || !drawer) {
      return false;
    }

    if (toggleBtn.dataset.rocvaWired !== 'true') {
      toggleBtn.dataset.rocvaWired = 'true';
      toggleBtn.addEventListener('click', function () {
        var expanded = toggleBtn.getAttribute('aria-expanded') === 'true';
        var next = !expanded;
        toggleBtn.setAttribute('aria-expanded', next ? 'true' : 'false');
        drawer.hidden = !next;
        SoundFX.play('click');
      });
    }

    var levelNum = Number.isInteger(cfg.level) ? cfg.level : 2;
    var useSimpleNl = levelNum <= 2;

    // Resolve incidents safely (supports array or object map in curriculum.incidents)
    var resolvedIncidents = [];
    var reqIds = Array.isArray(cfg.incidentIds) ? cfg.incidentIds : [];
    if (curriculum && reqIds.length > 0) {
      if (typeof curriculum.getIncidentsByIds === 'function') {
        resolvedIncidents = curriculum.getIncidentsByIds(reqIds);
      } else if (Array.isArray(curriculum.incidents)) {
        var idxMap = Object.create(null);
        for (var i = 0; i < curriculum.incidents.length; i++) {
          idxMap[curriculum.incidents[i].id] = curriculum.incidents[i];
        }
        for (var j = 0; j < reqIds.length; j++) {
          if (idxMap[reqIds[j]]) resolvedIncidents.push(idxMap[reqIds[j]]);
        }
      } else if (curriculum.incidents && typeof curriculum.incidents === 'object') {
        for (var k = 0; k < reqIds.length; k++) {
          if (curriculum.incidents[reqIds[k]]) resolvedIncidents.push(curriculum.incidents[reqIds[k]]);
        }
      }
    }

    // Resolve matching week basisregel
    var weekMeta = curriculum && typeof curriculum.getWeek === 'function' ? curriculum.getWeek(cfg.week) : null;
    var basisregel = weekMeta && curriculum && typeof curriculum.getBasisregel === 'function'
      ? curriculum.getBasisregel(weekMeta.themeRuleId)
      : null;

    drawer.innerHTML = '';
    var grid = doc.createElement('div');
    grid.className = 'explanation-grid';

    // Column 1: Uitleg, Basisregel, Leerdoelen & Kaders
    var col1 = doc.createElement('div');
    col1.className = 'explanation-col';

    var hLeft = doc.createElement('h2');
    hLeft.className = 'explanation-heading';
    hLeft.textContent = 'Uitleg & Leerdoelen';
    col1.appendChild(hLeft);

    if (cfg.themeRule || basisregel) {
      var ruleBox = doc.createElement('div');
      ruleBox.className = 'explanation-rule-callout';
      var strongEl = doc.createElement('strong');
      strongEl.textContent = 'Basisregel van deze week: ';
      ruleBox.appendChild(strongEl);
      var ruleText = doc.createTextNode(cfg.themeRule || (basisregel ? basisregel.rule : ''));
      ruleBox.appendChild(ruleText);
      if (basisregel) {
        var extraP = doc.createElement('p');
        extraP.style.marginTop = '6px';
        extraP.textContent = levelNum === 1 && basisregel.simpleNl ? basisregel.simpleNl : basisregel.explanation;
        ruleBox.appendChild(extraP);
      }
      col1.appendChild(ruleBox);
    }

    if (typeof cfg.introHtml === 'string' && cfg.introHtml.trim()) {
      var introDiv = doc.createElement('div');
      introDiv.className = 'explanation-intro';
      introDiv.innerHTML = cfg.introHtml;
      col1.appendChild(introDiv);
    }

    if (Array.isArray(cfg.leerdoelen) && cfg.leerdoelen.length > 0) {
      var hDoelen = doc.createElement('h3');
      hDoelen.textContent = 'Wat je leert (Herkennen • Voorkomen • Handelen)';
      col1.appendChild(hDoelen);
      var ul = doc.createElement('ul');
      ul.className = 'explanation-list';
      for (var l = 0; l < cfg.leerdoelen.length; l++) {
        var li = doc.createElement('li');
        li.textContent = String(cfg.leerdoelen[l]);
        ul.appendChild(li);
      }
      col1.appendChild(ul);
    }

    if (cfg.frameworks && typeof cfg.frameworks === 'object') {
      var fwWrap = doc.createElement('div');
      fwWrap.className = 'framework-tags';
      var fwPairs = [
        ['MBO Raad 3.1', cfg.frameworks.mboRaad],
        ['DigComp 3.0', Array.isArray(cfg.frameworks.digComp) ? cfg.frameworks.digComp.join(', ') : cfg.frameworks.digComp],
        ['SBB', cfg.frameworks.sbb],
        ['Burgerschap', cfg.frameworks.burgerschap]
      ];
      for (var f = 0; f < fwPairs.length; f++) {
        if (fwPairs[f][1]) {
          var tag = doc.createElement('span');
          tag.className = 'framework-tag';
          tag.textContent = fwPairs[f][0] + ': ' + String(fwPairs[f][1]);
          fwWrap.appendChild(tag);
        }
      }
      if (fwWrap.childNodes.length > 0) {
        col1.appendChild(fwWrap);
      }
    }

    // Column 2: Echte Gebeurtenissen
    var col2 = doc.createElement('div');
    col2.className = 'explanation-col';

    var hRight = doc.createElement('h2');
    hRight.className = 'explanation-heading';
    hRight.textContent = 'Echte Gebeurtenissen';
    col2.appendChild(hRight);

    if (resolvedIncidents.length > 0) {
      for (var r = 0; r < resolvedIncidents.length; r++) {
        var inc = resolvedIncidents[r];
        var card = doc.createElement('article');
        card.className = 'incident-dossier';
        card.setAttribute('data-incident-id', inc.id);

        var head = doc.createElement('div');
        head.className = 'incident-dossier__header';
        var titleEl = doc.createElement('h3');
        titleEl.className = 'incident-dossier__title';
        titleEl.textContent = inc.title;
        var metaEl = doc.createElement('span');
        metaEl.className = 'incident-dossier__meta';
        metaEl.textContent = (inc.dateLabel || (inc.year ? String(inc.year) : '')) + (inc.region ? ' • ' + inc.region : '');
        head.appendChild(titleEl);
        head.appendChild(metaEl);
        card.appendChild(head);

        var impactEl = doc.createElement('p');
        impactEl.className = 'incident-dossier__impact';
        impactEl.textContent = inc.impact || inc.mechanism || '';
        card.appendChild(impactEl);

        var lessonEl = doc.createElement('p');
        lessonEl.className = 'incident-dossier__lesson';
        var lessonStrong = doc.createElement('strong');
        lessonStrong.textContent = 'Wat leer je hiervan? ';
        lessonEl.appendChild(lessonStrong);
        lessonEl.appendChild(doc.createTextNode(
          useSimpleNl
            ? (inc.lessonSimpleNl || inc.lessonDetailedNl || '')
            : (inc.lessonDetailedNl || inc.lessonSimpleNl || '')
        ));
        card.appendChild(lessonEl);

        col2.appendChild(card);
      }
    } else {
      var emptyP = doc.createElement('p');
      emptyP.textContent = 'Bekijk in het online portaal alle echte Nederlandse en internationale cyberincidenten bij deze week.';
      col2.appendChild(emptyP);
    }

    grid.appendChild(col1);
    grid.appendChild(col2);
    drawer.appendChild(grid);
    return true;
  }

  return {
    VERSION: VERSION,
    STORAGE_KEY: STORAGE_KEY,
    SafeStorage: SafeStorage,
    EmbedMode: EmbedMode,
    SoundFX: SoundFX,
    VerifyCode: VerifyCode,
    HUD: HUD,
    Certificate: Certificate,
    hydrateExplanationDrawer: hydrateExplanationDrawer,
    get CurriculumData() {
      return getCurriculumData();
    },
    get SVGScenes() {
      return getSVGScenes();
    }
  };
});
