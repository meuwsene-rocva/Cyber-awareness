/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   Honest Zero-404 Multi-Tier Dutch Narration Engine (window.ROCvANarration)
   Priority 1: Verified local ElevenLabs MP3 (ONLY when status === "generated")
   Priority 2: Browser Dutch speechSynthesis (nl-NL, silent-safe onerror)
   Priority 3: Deterministic timed subtitle cue playback (captions-only)
   Pure ES5 · Dual-runtime (Browser window.ROCvANarration + Node CommonJS)
   Zero top-level DOM, storage, or network side effects.
   ========================================================================== */

(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCvANarration = api;
  } else if (root && typeof root === 'object') {
    root.ROCvANarration = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (root) {
  'use strict';

  var SAFE_AUDIO_PATH_RE = /^assets\/audio\/n([1-4])\/w([1-5])\/n\1-w\2-[a-z0-9-]+\.mp3$/;
  var SAFE_BASE_PATH_RE = /^(?:\.\.\/|\.\/)*$/;

  var clipsMap = Object.create(null);
  var failedMp3Clips = Object.create(null);
  var manifestVoiceId = null;
  var manifestVoiceName = null;

  var options = {
    basePath: '',
    allowFileAudio: false,
    badgeEl: null,
    speechWatchdogMs: 700,
    tickMs: 50
  };

  var rate = 1.0;
  var muted = false;
  var speechSynthesisFailed = false;
  var pagehideBound = false;

  // Active playback session state
  var sessionToken = 0;
  var playing = false;
  var paused = false;
  var endedFired = false;
  var currentClipId = null;
  var activeSource = null;
  var activeCallbacks = null;
  var activeAudio = null;
  var activeUtterance = null;
  var speechStarted = false;
  var cueIntervalId = null;
  var speechWatchdogId = null;
  var virtualElapsedSec = 0;
  var lastTickMs = 0;
  var lastEmittedCueIdx = -1;

  function getWin() {
    if (typeof window !== 'undefined' && window) {
      return window;
    }
    if (root && typeof root === 'object' && root.window) {
      return root.window;
    }
    return null;
  }

  function getDoc() {
    var w = getWin();
    if (w && w.document) {
      return w.document;
    }
    if (typeof document !== 'undefined' && document) {
      return document;
    }
    return null;
  }

  function clampNumber(val, low, high, fallback) {
    var num = typeof val === 'number' ? val : parseFloat(val);
    if (typeof num !== 'number' || isNaN(num) || !isFinite(num)) {
      return fallback;
    }
    if (num < low) {
      return low;
    }
    if (num > high) {
      return high;
    }
    return num;
  }

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function isFileProtocol() {
    var w = getWin();
    try {
      return !!(w && w.location && w.location.protocol === 'file:');
    } catch (e) {
      return false;
    }
  }

  function isSafeAudioPath(filePath) {
    if (typeof filePath !== 'string' || !filePath) {
      return false;
    }
    if (
      filePath.indexOf('..') !== -1 ||
      filePath.indexOf('\\') !== -1 ||
      filePath.indexOf('//') !== -1 ||
      filePath.indexOf(':') !== -1 ||
      filePath.indexOf('?') !== -1 ||
      filePath.indexOf('#') !== -1 ||
      /[\s\x00-\x1f\x7f]/.test(filePath)
    ) {
      return false;
    }
    return SAFE_AUDIO_PATH_RE.test(filePath);
  }

  function sanitizeBasePath(rawBasePath) {
    if (typeof rawBasePath !== 'string' || !rawBasePath) {
      return '';
    }
    return SAFE_BASE_PATH_RE.test(rawBasePath) ? rawBasePath : '';
  }

  function canConstructAudio() {
    var w = getWin();
    if (w && typeof w.Audio === 'function') {
      return true;
    }
    var doc = getDoc();
    return !!(doc && typeof doc.createElement === 'function');
  }

  function createAudioElement() {
    var w = getWin();
    if (w && typeof w.Audio === 'function') {
      return new w.Audio();
    }
    var doc = getDoc();
    if (doc && typeof doc.createElement === 'function') {
      return doc.createElement('audio');
    }
    return null;
  }

  function getSpeechSynthesisApi() {
    var w = getWin();
    if (!w) {
      return null;
    }
    try {
      var synth = w.speechSynthesis;
      if (
        typeof synth === 'object' &&
        synth !== null &&
        typeof synth.speak === 'function' &&
        typeof w.SpeechSynthesisUtterance === 'function'
      ) {
        return synth;
      }
    } catch (e) {
      return null;
    }
    return null;
  }

  function hasUsableSpeechSynthesis() {
    if (speechSynthesisFailed) {
      return false;
    }
    return getSpeechSynthesisApi() !== null;
  }

  function isSafeClipKey(key) {
    if (typeof key !== 'string' || !key) {
      return false;
    }
    if (key === '__proto__' || key === 'constructor' || key === 'prototype') {
      return false;
    }
    if (/[\s\x00-\x1f\x7f]/.test(key)) {
      return false;
    }
    return true;
  }

  function getClip(clipId) {
    if (!isSafeClipKey(clipId)) {
      return null;
    }
    if (!hasOwn(clipsMap, clipId)) {
      return null;
    }
    return clipsMap[clipId];
  }

  function canUseElevenLabsForClip(clip) {
    if (!clip || typeof clip !== 'object') {
      return false;
    }
    if (clip.status !== 'generated') {
      return false;
    }
    if (!isSafeAudioPath(clip.file)) {
      return false;
    }
    if (clip.id && hasOwn(failedMp3Clips, clip.id) && failedMp3Clips[clip.id]) {
      return false;
    }
    if (!canConstructAudio()) {
      return false;
    }
    if (isFileProtocol() && !options.allowFileAudio) {
      return false;
    }
    return true;
  }

  function allClipsUseElevenLabs() {
    var keys = Object.keys(clipsMap);
    if (keys.length === 0) {
      return false;
    }
    for (var i = 0; i < keys.length; i++) {
      if (!canUseElevenLabsForClip(clipsMap[keys[i]])) {
        return false;
      }
    }
    return true;
  }

  function getVoiceSource(clipId) {
    if (playing && currentClipId && (!clipId || clipId === currentClipId) && activeSource) {
      return activeSource;
    }
    if (clipId) {
      var clip = getClip(clipId);
      if (clip && canUseElevenLabsForClip(clip)) {
        return 'elevenlabs';
      }
    } else if (allClipsUseElevenLabs()) {
      return 'elevenlabs';
    }
    if (hasUsableSpeechSynthesis()) {
      return 'speech-synthesis';
    }
    return 'captions-only';
  }

  function getBadgeInfo(clipId) {
    var source = getVoiceSource(clipId);
    if (source === 'elevenlabs') {
      return {
        source: 'elevenlabs',
        label: manifestVoiceName
          ? 'Docentstem: ' + manifestVoiceName + ' (ElevenLabs)'
          : 'Docentstem (ElevenLabs MP3)',
        detail: 'Lokale ElevenLabs-docentstem actief met gesynchroniseerde ondertiteling.',
        isElevenLabs: true
      };
    }
    if (source === 'speech-synthesis') {
      return {
        source: 'speech-synthesis',
        label: 'Browser-voorleesstem (nl-NL) + ondertiteling',
        detail: 'ElevenLabs docentstem nog niet gegenereerd — browser-voorleesstem (nl-NL) actief.',
        isElevenLabs: false
      };
    }
    return {
      source: 'captions-only',
      label: 'Ondertiteling & transcript actief',
      detail: 'Geen spraakengine beschikbaar — ondertiteling en transcript lopen automatisch mee.',
      isElevenLabs: false
    };
  }

  function applyBadge(el, clipId) {
    var info = getBadgeInfo(clipId);
    if (el && typeof el.setAttribute === 'function') {
      el.setAttribute('data-voice-source', info.source);
      el.textContent = info.label;
    }
    return info;
  }

  function syncDefaultBadge(clipId) {
    if (options.badgeEl) {
      applyBadge(options.badgeEl, clipId);
    }
  }

  function clearTimers() {
    if (cueIntervalId !== null) {
      clearInterval(cueIntervalId);
      cueIntervalId = null;
    }
    if (speechWatchdogId !== null) {
      clearTimeout(speechWatchdogId);
      speechWatchdogId = null;
    }
  }

  function teardownAudio() {
    if (!activeAudio) {
      return;
    }
    var audio = activeAudio;
    activeAudio = null;
    try {
      audio.onended = null;
      audio.onerror = null;
      audio.ontimeupdate = null;
      if (typeof audio.pause === 'function') {
        audio.pause();
      }
      if (typeof audio.removeAttribute === 'function') {
        audio.removeAttribute('src');
      }
    } catch (e) {
      // Silent safe teardown
    }
  }

  function cancelSpeechSafe() {
    if (activeUtterance) {
      try {
        activeUtterance.onstart = null;
        activeUtterance.onend = null;
        activeUtterance.onerror = null;
      } catch (e) {
        // ignore
      }
      activeUtterance = null;
    }
    speechStarted = false;
    var synth = getSpeechSynthesisApi();
    if (synth && typeof synth.cancel === 'function') {
      try {
        synth.cancel();
      } catch (e2) {
        // ignore
      }
    }
  }

  function getSubtitlesForClip(clip) {
    if (clip && Array.isArray(clip.subtitles) && clip.subtitles.length > 0) {
      return clip.subtitles;
    }
    var dur = getDurationForClip(clip);
    return [{ start: 0, end: dur, text: (clip && clip.text) ? String(clip.text) : '' }];
  }

  function getDurationForClip(clip) {
    if (clip && typeof clip.durationSec === 'number' && isFinite(clip.durationSec) && clip.durationSec > 0) {
      return clip.durationSec;
    }
    if (clip && typeof clip.estimatedDurationSec === 'number' && isFinite(clip.estimatedDurationSec) && clip.estimatedDurationSec > 0) {
      return clip.estimatedDurationSec;
    }
    if (clip && Array.isArray(clip.subtitles) && clip.subtitles.length > 0) {
      var lastEnd = clip.subtitles[clip.subtitles.length - 1].end;
      if (typeof lastEnd === 'number' && isFinite(lastEnd) && lastEnd > 0) {
        return lastEnd;
      }
    }
    return 3.0;
  }

  function emitCueForTime(clip, currentSec) {
    var subs = getSubtitlesForClip(clip);
    var matchedIdx = 0;
    for (var i = 0; i < subs.length; i++) {
      if (currentSec >= subs[i].start) {
        matchedIdx = i;
      } else {
        break;
      }
    }
    if (matchedIdx !== lastEmittedCueIdx) {
      lastEmittedCueIdx = matchedIdx;
      if (activeCallbacks && typeof activeCallbacks.onCue === 'function') {
        try {
          activeCallbacks.onCue(subs[matchedIdx], matchedIdx);
        } catch (e) {
          // isolate user callback errors
        }
      }
    }
  }

  function notifySourceChange(clipId) {
    var info = getBadgeInfo(clipId);
    syncDefaultBadge(clipId);
    if (activeCallbacks && typeof activeCallbacks.onSourceChange === 'function') {
      try {
        activeCallbacks.onSourceChange(info);
      } catch (e) {
        // isolate user callback errors
      }
    }
    return info;
  }

  function finishSession(token) {
    if (token !== sessionToken || endedFired) {
      return;
    }
    endedFired = true;
    clearTimers();
    teardownAudio();
    activeUtterance = null;
    speechStarted = false;
    var cb = activeCallbacks;
    var clipId = currentClipId;
    playing = false;
    paused = false;
    currentClipId = null;
    activeSource = null;
    activeCallbacks = null;
    syncDefaultBadge(clipId);
    if (cb && typeof cb.onEnd === 'function') {
      try {
        cb.onEnd({ clipId: clipId });
      } catch (e) {
        // isolate user callback errors
      }
    }
  }

  function startTimedCaptionLoop(clip, token) {
    clearIntervalSafe();
    var totalDur = getDurationForClip(clip);
    lastTickMs = Date.now();
    emitCueForTime(clip, virtualElapsedSec);
    cueIntervalId = setInterval(function () {
      if (token !== sessionToken || !playing || paused) {
        clearIntervalSafe();
        return;
      }
      var now = Date.now();
      var dtSec = Math.max(0, (now - lastTickMs) / 1000);
      lastTickMs = now;
      virtualElapsedSec += dtSec * rate;
      emitCueForTime(clip, virtualElapsedSec);
      if (virtualElapsedSec >= totalDur) {
        // In captions-only mode (or when muted / speech didn't start), finish cleanly here.
        if (activeSource === 'captions-only' || muted || !speechStarted) {
          cancelSpeechSafe();
          finishSession(token);
        }
      }
    }, options.tickMs);
  }

  function clearIntervalSafe() {
    if (cueIntervalId !== null) {
      clearInterval(cueIntervalId);
      cueIntervalId = null;
    }
  }

  function clearWatchdogSafe() {
    if (speechWatchdogId !== null) {
      clearTimeout(speechWatchdogId);
      speechWatchdogId = null;
    }
  }

  function degradeToCaptionsOnly(clip, token) {
    if (token !== sessionToken || !playing) {
      return;
    }
    clearWatchdogSafe();
    speechSynthesisFailed = true;
    cancelSpeechSafe();
    var changed = activeSource !== 'captions-only';
    activeSource = 'captions-only';
    if (changed) {
      notifySourceChange(clip.id);
    }
    if (cueIntervalId === null && !paused) {
      startTimedCaptionLoop(clip, token);
    }
  }

  function startSpeechSynthesis(clip, token) {
    if (token !== sessionToken || !playing || paused) {
      return;
    }
    var synth = getSpeechSynthesisApi();
    if (!synth || speechSynthesisFailed) {
      startCaptionsOnly(clip, token);
      return;
    }
    activeSource = 'speech-synthesis';
    notifySourceChange(clip.id);
    startTimedCaptionLoop(clip, token);

    if (muted) {
      return;
    }

    var w = getWin();
    try {
      if (typeof synth.cancel === 'function') {
        synth.cancel();
      }
      var utt = new w.SpeechSynthesisUtterance(String(clip.text || ''));
      utt.lang = 'nl-NL';
      var baseRate = clip.level === 1 ? 0.9 : 1.0;
      utt.rate = clampNumber(baseRate * rate, 0.5, 2.0, 1.0);
      try {
        if (typeof synth.getVoices === 'function') {
          var voices = synth.getVoices() || [];
          for (var i = 0; i < voices.length; i++) {
            if (voices[i] && typeof voices[i].lang === 'string' && /^nl/i.test(voices[i].lang)) {
              utt.voice = voices[i];
              break;
            }
          }
        }
      } catch (voiceErr) {
        // ignore voice selection errors
      }

      activeUtterance = utt;
      speechStarted = false;

      utt.onstart = function () {
        if (token !== sessionToken) {
          return;
        }
        speechStarted = true;
        clearWatchdogSafe();
      };

      utt.onerror = function (ev) {
        if (token !== sessionToken) {
          return;
        }
        var errCode = ev && ev.error ? String(ev.error).toLowerCase() : '';
        if (errCode === 'canceled' || errCode === 'interrupted') {
          return;
        }
        degradeToCaptionsOnly(clip, token);
      };

      utt.onend = function () {
        if (token !== sessionToken) {
          return;
        }
        clearWatchdogSafe();
        if (activeSource === 'speech-synthesis' && speechStarted) {
          var subs = getSubtitlesForClip(clip);
          emitCueForTime(clip, subs[subs.length - 1].start);
          finishSession(token);
        }
      };

      clearWatchdogSafe();
      speechWatchdogId = setTimeout(function () {
        speechWatchdogId = null;
        if (token !== sessionToken || !playing || paused) {
          return;
        }
        if (!speechStarted && activeSource === 'speech-synthesis') {
          degradeToCaptionsOnly(clip, token);
        }
      }, options.speechWatchdogMs);

      synth.speak(utt);
    } catch (speakErr) {
      degradeToCaptionsOnly(clip, token);
    }
  }

  function startCaptionsOnly(clip, token) {
    if (token !== sessionToken || !playing || paused) {
      return;
    }
    activeSource = 'captions-only';
    notifySourceChange(clip.id);
    startTimedCaptionLoop(clip, token);
  }

  function startElevenLabsAudio(clip, token) {
    if (token !== sessionToken || !playing || paused) {
      return;
    }
    var audio = createAudioElement();
    if (!audio) {
      failedMp3Clips[clip.id] = true;
      startFallbackAfterAudioFailure(clip, token);
      return;
    }

    activeAudio = audio;
    activeSource = 'elevenlabs';
    notifySourceChange(clip.id);
    emitCueForTime(clip, 0);

    var audioFailed = false;
    var handleAudioFailure = function () {
      if (audioFailed || token !== sessionToken || !playing || paused || activeSource !== 'elevenlabs') {
        return;
      }
      audioFailed = true;
      clearIntervalSafe();
      clearWatchdogSafe();
      teardownAudio();
      failedMp3Clips[clip.id] = true;
      startFallbackAfterAudioFailure(clip, token);
    };

    try {
      audio.preload = 'auto';
      audio.playbackRate = rate;
      audio.muted = muted;
      audio.ontimeupdate = function () {
        if (token !== sessionToken || !playing || paused || !activeAudio) {
          return;
        }
        virtualElapsedSec = activeAudio.currentTime || 0;
        emitCueForTime(clip, virtualElapsedSec);
      };
      audio.onended = function () {
        if (token !== sessionToken) {
          return;
        }
        var subs = getSubtitlesForClip(clip);
        emitCueForTime(clip, subs[subs.length - 1].start);
        finishSession(token);
      };
      audio.onerror = function () {
        handleAudioFailure();
      };
      audio.src = options.basePath + clip.file;
    } catch (setupErr) {
      handleAudioFailure();
      return;
    }

    clearIntervalSafe();
    cueIntervalId = setInterval(function () {
      if (token !== sessionToken || !playing || paused || !activeAudio) {
        clearIntervalSafe();
        return;
      }
      virtualElapsedSec = activeAudio.currentTime || virtualElapsedSec;
      emitCueForTime(clip, virtualElapsedSec);
    }, options.tickMs);

    try {
      var playPromise = audio.play();
      if (playPromise && typeof playPromise.then === 'function') {
        playPromise.then(
          function () {
            // Audio playback resolved cleanly
          },
          function (err) {
            if (
              token !== sessionToken ||
              !playing ||
              paused ||
              activeSource !== 'elevenlabs' ||
              (err && err.name === 'AbortError')
            ) {
              return;
            }
            handleAudioFailure();
          }
        );
      }
    } catch (playErr) {
      if (!paused && (!playErr || playErr.name !== 'AbortError')) {
        handleAudioFailure();
      }
    }
  }

  function startFallbackAfterAudioFailure(clip, token) {
    if (token !== sessionToken || !playing || paused) {
      return;
    }
    if (hasUsableSpeechSynthesis()) {
      startSpeechSynthesis(clip, token);
    } else {
      startCaptionsOnly(clip, token);
    }
  }

  function bindPagehideOnce() {
    if (pagehideBound) {
      return;
    }
    var w = getWin();
    if (w && typeof w.addEventListener === 'function') {
      try {
        w.addEventListener('pagehide', function () {
          stop();
        });
        pagehideBound = true;
      } catch (e) {
        // ignore
      }
    }
  }

  function init(manifest, opts) {
    stop();
    clipsMap = Object.create(null);
    failedMp3Clips = Object.create(null);
    manifestVoiceId = null;
    manifestVoiceName = null;

    var cfg = (opts && typeof opts === 'object') ? opts : {};
    options.basePath = sanitizeBasePath(cfg.basePath);
    options.allowFileAudio = cfg.allowFileAudio === true;
    options.badgeEl = cfg.badgeEl || null;
    options.speechWatchdogMs = clampNumber(cfg.speechWatchdogMs, 50, 10000, 700);
    options.tickMs = clampNumber(cfg.tickMs, 10, 250, 50);

    if (typeof cfg.rate === 'number') {
      rate = clampNumber(cfg.rate, 0.5, 2.0, 1.0);
    }
    if (typeof cfg.muted === 'boolean') {
      muted = cfg.muted;
    } else {
      var w = getWin();
      try {
        if (w && w.ROCvACyber && w.ROCvACyber.SoundFX && typeof w.ROCvACyber.SoundFX.isMuted === 'function') {
          muted = !!w.ROCvACyber.SoundFX.isMuted();
        }
      } catch (e) {
        // ignore if core.js absent
      }
    }

    if (manifest && typeof manifest === 'object') {
      manifestVoiceId = typeof manifest.voiceId === 'string' ? manifest.voiceId : null;
      manifestVoiceName = typeof manifest.voiceName === 'string' ? manifest.voiceName : null;
      if (manifest.clips && typeof manifest.clips === 'object') {
        var keys = Object.keys(manifest.clips);
        for (var i = 0; i < keys.length; i++) {
          var k = keys[i];
          if (!isSafeClipKey(k) || !hasOwn(manifest.clips, k)) {
            continue;
          }
          var entry = manifest.clips[k];
          if (entry && typeof entry === 'object') {
            clipsMap[k] = entry;
          }
        }
      }
    }

    bindPagehideOnce();
    syncDefaultBadge(null);
    return api;
  }

  function play(clipId, callbacks) {
    var clip = getClip(clipId);
    stop();
    if (!clip) {
      if (callbacks && typeof callbacks.onError === 'function') {
        try {
          callbacks.onError(new Error('Onbekende narration clipId: ' + String(clipId)));
        } catch (e) {
          // ignore
        }
      }
      return false;
    }

    sessionToken += 1;
    var token = sessionToken;
    playing = true;
    paused = false;
    endedFired = false;
    currentClipId = clip.id || clipId;
    activeCallbacks = (callbacks && typeof callbacks === 'object') ? callbacks : {};
    virtualElapsedSec = 0;
    lastEmittedCueIdx = -1;

    if (canUseElevenLabsForClip(clip)) {
      startElevenLabsAudio(clip, token);
    } else if (hasUsableSpeechSynthesis()) {
      startSpeechSynthesis(clip, token);
    } else {
      startCaptionsOnly(clip, token);
    }
    return true;
  }

  function pause() {
    if (!playing || paused) {
      return false;
    }
    paused = true;
    clearTimers();
    if (activeSource === 'elevenlabs' && activeAudio) {
      try {
        activeAudio.pause();
      } catch (e) {
        // ignore
      }
    } else if (activeSource === 'speech-synthesis') {
      var synth = getSpeechSynthesisApi();
      if (synth && typeof synth.pause === 'function') {
        try {
          synth.pause();
        } catch (e2) {
          // ignore
        }
      }
    }
    return true;
  }

  function resume() {
    if (!playing || !paused) {
      return false;
    }
    var clip = getClip(currentClipId);
    if (!clip) {
      stop();
      return false;
    }
    paused = false;
    var token = sessionToken;

    if (activeSource === 'elevenlabs' && activeAudio) {
      var resumeFailed = false;
      var handleResumeAudioFailure = function () {
        if (resumeFailed || token !== sessionToken || !playing || paused || activeSource !== 'elevenlabs') {
          return;
        }
        resumeFailed = true;
        clearIntervalSafe();
        clearWatchdogSafe();
        teardownAudio();
        failedMp3Clips[clip.id] = true;
        startFallbackAfterAudioFailure(clip, token);
      };
      try {
        var p = activeAudio.play();
        if (p && typeof p.then === 'function') {
          p.then(
            function () {
              // Audio resumed cleanly
            },
            function (err) {
              if (
                token !== sessionToken ||
                !playing ||
                paused ||
                activeSource !== 'elevenlabs' ||
                (err && err.name === 'AbortError')
              ) {
                return;
              }
              handleResumeAudioFailure();
            }
          );
        }
      } catch (e) {
        if (!paused && (!e || e.name !== 'AbortError')) {
          handleResumeAudioFailure();
        }
        return true;
      }
      clearIntervalSafe();
      cueIntervalId = setInterval(function () {
        if (token !== sessionToken || !playing || paused || !activeAudio) {
          clearIntervalSafe();
          return;
        }
        virtualElapsedSec = activeAudio.currentTime || virtualElapsedSec;
        emitCueForTime(clip, virtualElapsedSec);
      }, options.tickMs);
      return true;
    }

    if (activeSource === 'speech-synthesis') {
      var synth = getSpeechSynthesisApi();
      if (synth && typeof synth.resume === 'function' && !muted) {
        try {
          synth.resume();
        } catch (e2) {
          // ignore
        }
      }
      startTimedCaptionLoop(clip, token);
      return true;
    }

    startTimedCaptionLoop(clip, token);
    return true;
  }

  function stop() {
    var prevClipId = currentClipId;
    sessionToken += 1;
    clearTimers();
    teardownAudio();
    cancelSpeechSafe();
    playing = false;
    paused = false;
    endedFired = false;
    currentClipId = null;
    activeSource = null;
    activeCallbacks = null;
    virtualElapsedSec = 0;
    lastEmittedCueIdx = -1;
    syncDefaultBadge(prevClipId);
    return true;
  }

  function isPlaying() {
    return playing && !paused;
  }

  function setRate(newRate) {
    var clamped = clampNumber(newRate, 0.5, 2.0, rate);
    rate = clamped;
    if (activeAudio) {
      try {
        activeAudio.playbackRate = rate;
      } catch (e) {
        // ignore
      }
    }
    return rate;
  }

  function setMuted(isMuted) {
    muted = !!isMuted;
    if (activeAudio) {
      try {
        activeAudio.muted = muted;
      } catch (e) {
        // ignore
      }
    }
    if (muted && activeSource === 'speech-synthesis') {
      cancelSpeechSafe();
    }
    return muted;
  }

  function getCurrentClipId() {
    return currentClipId;
  }

  function getState() {
    return {
      playing: playing && !paused,
      paused: paused,
      currentClipId: currentClipId,
      activeSource: activeSource,
      rate: rate,
      muted: muted,
      speechSynthesisFailed: speechSynthesisFailed,
      clipCount: Object.keys(clipsMap).length
    };
  }

  function resetEngineState() {
    stop();
    clipsMap = Object.create(null);
    failedMp3Clips = Object.create(null);
    manifestVoiceId = null;
    manifestVoiceName = null;
    speechSynthesisFailed = false;
    rate = 1.0;
    muted = false;
    options.basePath = '';
    options.allowFileAudio = false;
    options.badgeEl = null;
    options.speechWatchdogMs = 700;
    options.tickMs = 50;
  }

  var api = {
    version: '1.0.0',
    init: init,
    getClip: getClip,
    getVoiceSource: getVoiceSource,
    getBadgeInfo: getBadgeInfo,
    play: play,
    pause: pause,
    resume: resume,
    stop: stop,
    isPlaying: isPlaying,
    setRate: setRate,
    setMuted: setMuted,
    getCurrentClipId: getCurrentClipId,
    getState: getState,
    isSafeAudioPath: isSafeAudioPath,
    applyBadge: applyBadge,
    resetEngineState: resetEngineState
  };

  return api;
});
