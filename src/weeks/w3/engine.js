(function () {
  'use strict';

  var CRITICAL_PENALTY = 7;
  var MINOR_PENALTY = 5;
  var MIN_TASK_EARNED = 4;

  /* ------------------------------------------------------------------------
   * Animation & Timer Registry (guaranteed zero leaked RAF loops or timers)
   * ------------------------------------------------------------------------ */
  var activeRafHandles = Object.create(null);
  var activeTimerIds = [];

  function isReducedMotion() {
    try {
      return Boolean(
        window.matchMedia &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches
      );
    } catch (_err) {
      return false;
    }
  }

  function stopAllAnimations() {
    var keys = Object.keys(activeRafHandles);
    for (var i = 0; i < keys.length; i++) {
      var id = Number(keys[i]);
      if (typeof window.cancelAnimationFrame === 'function') {
        window.cancelAnimationFrame(id);
      }
      delete activeRafHandles[keys[i]];
    }
    for (var j = 0; j < activeTimerIds.length; j++) {
      window.clearTimeout(activeTimerIds[j]);
    }
    activeTimerIds = [];
  }

  function scheduleRaf(fn) {
    if (typeof window.requestAnimationFrame !== 'function') {
      return 0;
    }
    var handle = window.requestAnimationFrame(function (ts) {
      delete activeRafHandles[String(handle)];
      fn(ts);
    });
    activeRafHandles[String(handle)] = true;
    return handle;
  }

  /* ------------------------------------------------------------------------
   * Safe String & Icon Helpers
   * ------------------------------------------------------------------------ */
  function esc(val) {
    if (window.ROCvASVG && typeof window.ROCvASVG.escapeXML === 'function') {
      return window.ROCvASVG.escapeXML(val);
    }
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function iconHtml(core, name, size) {
    var svgApi = (core && core.SVGScenes) || window.ROCvASVG;
    if (svgApi && typeof svgApi.icon === 'function') {
      return svgApi.icon(name, { size: size || 18 });
    }
    return '';
  }

  function normalizeDigits(str) {
    return String(str || '').replace(/\D+/g, '');
  }

  function formatDialDisplay(digits) {
    var d = normalizeDigits(digits);
    if (!d) return '';
    if (d === '112') return '112';
    if (d.length <= 4) return d;
    if (d.length <= 7) return d.slice(0, 4) + ' ' + d.slice(4);
    return d.slice(0, 3) + '-' + d.slice(3, 6) + ' ' + d.slice(6);
  }

  function formatProgressRatio(count, total, min, isN1Mode) {
    var safeTotal = Math.max(count, total || 0, min || 0);
    if (!isN1Mode && typeof min === 'number' && min > 0 && min < safeTotal) {
      return count + '/' + safeTotal + ' (min. ' + min + ')';
    }
    return count + '/' + safeTotal;
  }

  /* ------------------------------------------------------------------------
   * WCAG 2.1 AA Keyboard Focus Capture & Restoration across Stage Re-renders
   * ------------------------------------------------------------------------ */
  var FOCUS_VALUED_ATTRS = [
    'data-dial-key',
    'data-saved-contact',
    'data-policy-toggle',
    'data-shop-policy-toggle',
    'data-hex-seg',
    'data-clue-id',
    'data-waveform-marker',
    'data-forensic-zone',
    'data-check-tool',
    'data-dm-flag',
    'data-dm-action',
    'data-cfo-anomaly',
    'data-oob-channel',
    'data-cfo-action',
    'data-call-action',
    'data-unsafe-action',
    'data-verify-option',
    'data-shop-decision',
    'data-poison-action',
    'data-station-tab',
    'data-shop-tab',
    'data-dm-tab',
    'data-poison-tab'
  ];

  var FOCUS_BOOL_ATTRS = [
    'data-keurmerk-btn',
    'data-dm-check-btn',
    'data-cfo-challenge',
    'data-btn-hint',
    'data-btn-play-audio',
    'data-btn-next-station'
  ];

  function escapeAttrSelectorValue(val) {
    return String(val).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
  }

  function captureFocusDescriptor(rootEl) {
    var active = document.activeElement;
    if (!active || !rootEl || !rootEl.contains(active)) {
      return null;
    }
    for (var i = 0; i < FOCUS_VALUED_ATTRS.length; i++) {
      var attr = FOCUS_VALUED_ATTRS[i];
      if (active.hasAttribute(attr)) {
        return '[' + attr + '="' + escapeAttrSelectorValue(active.getAttribute(attr)) + '"]';
      }
    }
    for (var j = 0; j < FOCUS_BOOL_ATTRS.length; j++) {
      var bAttr = FOCUS_BOOL_ATTRS[j];
      if (active.hasAttribute(bAttr)) {
        return '[' + bAttr + ']';
      }
    }
    return '[data-station-container]';
  }

  function restoreFocus(rootEl, primarySelector, fallbackSelectors) {
    if (!rootEl) return;
    var candidates = [];
    if (primarySelector) {
      candidates.push(primarySelector);
    }
    if (Array.isArray(fallbackSelectors)) {
      for (var i = 0; i < fallbackSelectors.length; i++) {
        if (fallbackSelectors[i]) {
          candidates.push(fallbackSelectors[i]);
        }
      }
    }
    candidates.push('[data-btn-next-station]');
    candidates.push('[data-station-container]');

    for (var c = 0; c < candidates.length; c++) {
      var el = null;
      try {
        el = rootEl.querySelector(candidates[c]);
      } catch (_selErr) {
        el = null;
      }
      if (el && !el.disabled && typeof el.focus === 'function') {
        try {
          el.focus({ preventScroll: true });
        } catch (_focusErr) {
          el.focus();
        }
        return;
      }
    }
  }

  /* ------------------------------------------------------------------------
   * Live 2D Canvas Audio & Lip-Sync Telemetry Visualizer
   * - Always draws frame 0 synchronously (guaranteed non-blank immediately)
   * - In prefers-reduced-motion: reduce -> 0 requestAnimationFrame calls!
   * ------------------------------------------------------------------------ */
  function drawWaveformFrame(ctx, w, h, phase, opts) {
    var mode = (opts && opts.mode) || 'voice_note';
    var disconnected = Boolean(opts && opts.disconnected);
    var verified = Boolean(opts && opts.verified);
    var anomalies = (opts && opts.anomalies) || [];
    var inspectedMap = (opts && opts.inspectedMap) || {};

    // Studio anthracite backdrop
    ctx.fillStyle = '#1B1918';
    ctx.fillRect(0, 0, w, h);

    // Subtle oscilloscope grid lines
    ctx.strokeStyle = '#2E343D';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, Math.round(h / 2) + 0.5);
    ctx.lineTo(w, Math.round(h / 2) + 0.5);
    ctx.moveTo(0, Math.round(h * 0.25) + 0.5);
    ctx.lineTo(w, Math.round(h * 0.25) + 0.5);
    ctx.moveTo(0, Math.round(h * 0.75) + 0.5);
    ctx.lineTo(w, Math.round(h * 0.75) + 0.5);
    ctx.stroke();

    var barCount = mode === 'cfo_lipsync' ? 38 : 32;
    var padX = 12;
    var usableW = Math.max(40, w - padX * 2);
    var step = usableW / barCount;
    var barW = Math.max(3, Math.floor(step * 0.58));
    var midY = h / 2;

    for (var i = 0; i < barCount; i++) {
      var ratio = i / (barCount - 1);
      var x = padX + i * step;
      var amp;

      if (disconnected && !verified) {
        amp = 0.08 + 0.04 * Math.abs(Math.sin(i * 0.9 + phase * 0.4));
      } else if (verified) {
        amp = 0.22 + 0.34 * Math.abs(Math.sin(i * 0.38 + phase * 1.6));
      } else if (mode === 'ai_clone') {
        // Distinct 0 dB flat zone around 24%, vocoder spike around 54%, clipping around 82%
        if (ratio > 0.20 && ratio < 0.28) {
          amp = 0.05;
        } else if (ratio > 0.50 && ratio < 0.58) {
          amp = 0.88 + 0.08 * Math.sin(phase * 4 + i);
        } else if (ratio > 0.78 && ratio < 0.86) {
          amp = 0.92;
        } else {
          amp = 0.28 + 0.44 * Math.abs(Math.sin(i * 0.55 + phase * 2.4) * Math.cos(i * 0.27 - phase));
        }
      } else {
        amp = 0.24 + 0.58 * Math.abs(Math.sin(i * 0.52 + phase * 2.1) * Math.cos(i * 0.23 + phase * 0.9));
      }

      var barH = Math.max(6, Math.round(amp * (h - 24)));
      var y = Math.round(midY - barH / 2);

      if (verified) {
        ctx.fillStyle = '#6EE7B7';
      } else if (disconnected) {
        ctx.fillStyle = '#93C5FD';
      } else if (amp > 0.76) {
        ctx.fillStyle = '#ED1A3B';
      } else if (amp > 0.54) {
        ctx.fillStyle = '#FCD34D';
      } else {
        ctx.fillStyle = '#6EE7B7';
      }

      ctx.fillRect(Math.round(x), y, barW, barH);
    }

    // Dual-trace lip-sync telemetry curve for N4 deepfake_cfo
    if (mode === 'cfo_lipsync') {
      ctx.strokeStyle = disconnected ? '#6EE7B7' : '#93C5FD';
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      for (var px = padX; px <= w - padX; px += 4) {
        var nr = (px - padX) / usableW;
        var waveY = disconnected
          ? midY + Math.sin(nr * 14 + phase) * 3
          : midY + Math.sin(nr * 18 + phase * 2.6 - 1.35) * (h * 0.28) * Math.cos(nr * 5);
        if (px === padX) ctx.moveTo(px, waveY);
        else ctx.lineTo(px, waveY);
      }
      ctx.stroke();

      // Desync drift callout pill
      ctx.fillStyle = disconnected ? '#15803D' : '#B91C1C';
      ctx.fillRect(w - 134, 8, 124, 20);
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 11px ui-monospace, Menlo, Consolas, monospace';
      ctx.fillText(disconnected ? 'CALL VERBROKEN' : 'LIP-SYNC +180ms', w - 127, 22);
    }

    // Annotated anomaly time-markers for AI voice clone
    if (mode === 'ai_clone' && anomalies.length > 0) {
      ctx.font = 'bold 10px ui-monospace, Menlo, Consolas, monospace';
      for (var m = 0; m < anomalies.length; m++) {
        var an = anomalies[m];
        var mx = Math.round(padX + ((an.positionPct || 50) / 100) * usableW);
        var found = Boolean(inspectedMap[an.id]);
        ctx.strokeStyle = found ? '#6EE7B7' : '#FCD34D';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(mx + 0.5, 4);
        ctx.lineTo(mx + 0.5, h - 4);
        ctx.stroke();

        ctx.fillStyle = found ? '#15803D' : '#B45309';
        ctx.fillRect(mx - 16, 4, 34, 15);
        ctx.fillStyle = '#FFFFFF';
        ctx.fillText(an.timeLabel || ('#' + (m + 1)), mx - 13, 15);
      }
    }
  }

  function startWaveformVisualizer(canvasEl, opts) {
    if (!canvasEl || typeof canvasEl.getContext !== 'function') {
      return;
    }
    var ctx = canvasEl.getContext('2d');
    if (!ctx) {
      return;
    }

    var dpr = Math.min(2, window.devicePixelRatio || 1);
    var logicalW = Number(canvasEl.getAttribute('width')) || 320;
    var logicalH = Number(canvasEl.getAttribute('height')) || 84;
    canvasEl.width = Math.round(logicalW * dpr);
    canvasEl.height = Math.round(logicalH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Draw frame 0 synchronously so canvas is ALWAYS immediately non-blank
    drawWaveformFrame(ctx, logicalW, logicalH, 0.35, opts);

    // Honor prefers-reduced-motion: 0 requestAnimationFrame calls!
    if (isReducedMotion()) {
      return;
    }

    var startTs = null;
    function tick(ts) {
      if (!canvasEl.isConnected) {
        return;
      }
      if (startTs === null) startTs = ts;
      var elapsedSec = (ts - startTs) / 1000;
      drawWaveformFrame(ctx, logicalW, logicalH, 0.35 + elapsedSec * 1.4, opts);
      scheduleRaf(tick);
    }

    scheduleRaf(tick);
  }

  /* ------------------------------------------------------------------------
   * Bespoke Inline SVG Builders (Zero external assets, pure inline SVG)
   * ------------------------------------------------------------------------ */
  function buildCallerAvatarSVG(mode) {
    var bg = mode === 'whatsapp_family' ? '#075E54' : (mode === 'ai_voice_clone' ? '#1E3A8A' : '#991B1B');
    return (
      '<svg width="42" height="42" viewBox="0 0 42 42" aria-hidden="true" focusable="false">' +
        '<circle cx="21" cy="21" r="20" fill="' + bg + '"/>' +
        '<circle cx="21" cy="16" r="6" fill="#FFFFFF"/>' +
        '<path d="M10 33c2.2-5.4 6.1-8 11-8s8.8 2.6 11 8" fill="#FFFFFF"/>' +
        (mode === 'ai_voice_clone'
          ? '<rect x="23" y="25" width="17" height="12" rx="4" fill="#FCD34D"/><text x="31.5" y="34" text-anchor="middle" font-size="8" font-weight="bold" fill="#1B1918">AI</text>'
          : '') +
      '</svg>'
    );
  }

  function buildProductSVG(kind) {
    if (kind === 'sneaker') {
      return (
        '<svg viewBox="0 0 120 90" aria-hidden="true" focusable="false">' +
          '<rect width="120" height="90" rx="8" fill="#F4F5F7"/>' +
          '<path d="M16 62c8-16 20-26 30-26 9 0 14 10 26 12l24 4c5 1 8 5 8 10v6H16v-6z" fill="#1B1918"/>' +
          '<path d="M16 64h88v7H16z" fill="#FFFFFF" stroke="#1B1918" stroke-width="2"/>' +
          '<path d="M36 48l18 7 14-5" fill="none" stroke="#ED1A3B" stroke-width="4" stroke-linecap="round"/>' +
          '<circle cx="48" cy="40" r="2.2" fill="#FFFFFF"/><circle cx="55" cy="43" r="2.2" fill="#FFFFFF"/>' +
          '<rect x="74" y="12" width="36" height="18" rx="4" fill="#C8102E"/>' +
          '<text x="92" y="24" text-anchor="middle" font-size="10" font-weight="bold" fill="#FFFFFF">-85%</text>' +
        '</svg>'
      );
    }
    if (kind === 'scooter') {
      return (
        '<svg viewBox="0 0 120 90" aria-hidden="true" focusable="false">' +
          '<rect width="120" height="90" rx="8" fill="#F4F5F7"/>' +
          '<circle cx="30" cy="66" r="12" fill="#1B1918"/><circle cx="30" cy="66" r="5" fill="#DCE2EA"/>' +
          '<circle cx="88" cy="66" r="12" fill="#1B1918"/><circle cx="88" cy="66" r="5" fill="#DCE2EA"/>' +
          '<path d="M26 56h36l14-24h10l-8 24h14v10H26z" fill="#1D4ED8"/>' +
          '<rect x="34" y="42" width="24" height="7" rx="3" fill="#1B1918"/>' +
          '<path d="M76 32l-4-10h12" fill="none" stroke="#1B1918" stroke-width="3" stroke-linecap="round"/>' +
          '<rect x="6" y="10" width="64" height="17" rx="4" fill="#B45309"/>' +
          '<text x="38" y="22" text-anchor="middle" font-size="9" font-weight="bold" fill="#FFFFFF">GEEN PAP.</text>' +
        '</svg>'
      );
    }
    if (kind === 'elektro') {
      return (
        '<svg viewBox="0 0 120 90" aria-hidden="true" focusable="false">' +
          '<rect width="120" height="90" rx="8" fill="#F4F5F7"/>' +
          '<path d="M32 54V42a28 28 0 0 1 56 0v12" fill="none" stroke="#1B1918" stroke-width="6" stroke-linecap="round"/>' +
          '<rect x="24" y="46" width="14" height="26" rx="6" fill="#C8102E"/>' +
          '<rect x="82" y="46" width="14" height="26" rx="6" fill="#C8102E"/>' +
          '<rect x="35" y="50" width="4" height="18" rx="2" fill="#1B1918"/>' +
          '<rect x="81" y="50" width="4" height="18" rx="2" fill="#1B1918"/>' +
        '</svg>'
      );
    }
    if (kind === 'tools') {
      return (
        '<svg viewBox="0 0 120 90" aria-hidden="true" focusable="false">' +
          '<rect width="120" height="90" rx="8" fill="#F4F5F7"/>' +
          '<rect x="22" y="26" width="54" height="22" rx="5" fill="#1D4ED8"/>' +
          '<rect x="76" y="31" width="18" height="12" rx="2" fill="#1B1918"/>' +
          '<rect x="94" y="34" width="14" height="6" rx="1" fill="#4A5A6B"/>' +
          '<path d="M40 48l-6 26h18l4-26z" fill="#1B1918"/>' +
          '<rect x="28" y="70" width="30" height="10" rx="3" fill="#C8102E"/>' +
        '</svg>'
      );
    }
    // hardware B2B workstation
    return (
      '<svg viewBox="0 0 120 90" aria-hidden="true" focusable="false">' +
        '<rect width="120" height="90" rx="8" fill="#F4F5F7"/>' +
        '<rect x="18" y="16" width="84" height="50" rx="5" fill="#1B1918"/>' +
        '<rect x="24" y="22" width="72" height="38" rx="2" fill="#2B3440"/>' +
        '<rect x="30" y="30" width="34" height="6" rx="2" fill="#6EE7B7"/>' +
        '<rect x="30" y="40" width="50" height="4" rx="2" fill="#93C5FD"/>' +
        '<rect x="30" y="48" width="42" height="4" rx="2" fill="#FCD34D"/>' +
        '<rect x="48" y="66" width="24" height="7" fill="#4A5A6B"/>' +
        '<rect x="36" y="73" width="48" height="5" rx="2" fill="#1B1918"/>' +
      '</svg>'
    );
  }

  function buildKeurmerkSVG(label, tested) {
    var fill = tested ? '#B91C1C' : '#1D4ED8';
    var badge = tested ? 'NEP' : 'TEST';
    return (
      '<svg width="46" height="46" viewBox="0 0 46 46" aria-hidden="true" focusable="false">' +
        '<path d="M23 3l16 6v12c0 10.5-6.8 18.8-16 22C13.8 39.8 7 31.5 7 21V9l16-6z" fill="' + fill + '"/>' +
        '<path d="M23 7l12 4.5v9.5c0 8.2-5.1 14.8-12 17.5C16.1 35.8 11 29.2 11 21v-9.5L23 7z" fill="#FFFFFF" fill-opacity="0.16"/>' +
        '<text x="23" y="27" text-anchor="middle" font-size="10" font-weight="bold" fill="#FFFFFF">' + badge + '</text>' +
      '</svg>'
    );
  }

  function buildDeepfakeVideoGridSVG(callCtx, anomaliesFoundCount, challenged, rejected) {
    var cfoLabel = esc(callCtx.cfoName || 'CFO');
    var col1 = esc((callCtx.colleagues && callCtx.colleagues[0]) || 'Collega 1');
    var col2 = esc((callCtx.colleagues && callCtx.colleagues[1]) || 'Collega 2');
    var rawAmount = callCtx.requestedAmount || '€ 385.000';
    var compactAmount = rawAmount.replace(/\s*\((\d+)\s+deelbetalingen\)/i, ' ($1×)');
    var amount = esc(compactAmount);

    return (
      '<svg viewBox="0 0 480 230" role="img" aria-label="Groepsvideocall met CFO en twee collega\'s">' +
        '<rect width="480" height="230" fill="#141312"/>' +
        // Main CFO Tile
        '<rect x="12" y="12" width="292" height="206" rx="8" fill="#232830" stroke="' + (rejected ? '#15803D' : '#ED1A3B') + '" stroke-width="2"/>' +
        // CFO silhouette
        '<circle cx="158" cy="90" r="34" fill="#4A5A6B"/>' +
        '<path d="M98 190c8-34 30-52 60-52s52 18 60 52" fill="#2B3440"/>' +
        // Glasses + jawline artefact reticle
        '<rect x="136" y="82" width="18" height="10" rx="3" fill="none" stroke="#DCE2EA" stroke-width="2"/>' +
        '<rect x="162" y="82" width="18" height="10" rx="3" fill="none" stroke="#DCE2EA" stroke-width="2"/>' +
        '<line x1="154" y1="87" x2="162" y2="87" stroke="#DCE2EA" stroke-width="2"/>' +
        (!rejected
          ? '<path d="M126 112h64" stroke="#ED1A3B" stroke-width="2" stroke-dasharray="4 3"/>' +
            '<rect x="116" y="54" width="84" height="72" rx="6" fill="none" stroke="#FCD34D" stroke-width="1.5" stroke-dasharray="6 4"/>'
          : '') +
        // CFO Nameplate (fits strictly inside x=20..148 with >=8px horizontal padding)
        '<rect x="20" y="186" width="128" height="24" rx="4" fill="#1B1918"/>' +
        '<text x="28" y="202" font-size="11" font-weight="bold" fill="#FFFFFF">' + cfoLabel + '</text>' +
        // Live / Frozen / Disconnected Badge (fits strictly inside CFO tile x=12..304)
        '<rect x="20" y="20" width="' + (rejected ? '156' : (challenged ? '212' : '118')) + '" height="22" rx="4" fill="' + (rejected ? '#15803D' : '#B91C1C') + '"/>' +
        '<text x="28" y="35" font-size="10" font-weight="bold" fill="#FFFFFF">' +
          (rejected ? 'CALL BEËINDIGD' : (challenged ? 'BEELD BEVROREN (DEEPFAKE!)' : 'LIVE • OPNAME')) +
        '</text>' +
        // Requested transfer pill (compact label inside x=154..296, full detail in HTML panel)
        '<rect x="154" y="186" width="142" height="24" rx="4" fill="#92400E"/>' +
        '<text x="225" y="202" text-anchor="middle" font-size="10" font-weight="bold" fill="#FFFFFF">' + amount + '</text>' +
        // Colleague 1 Tile
        '<rect x="316" y="12" width="152" height="98" rx="8" fill="#1F242C" stroke="#4A5A6B" stroke-width="1.5"/>' +
        '<circle cx="392" cy="50" r="18" fill="#4A5A6B"/>' +
        '<path d="M362 96c5-16 15-24 30-24s25 8 30 24" fill="#2B3440"/>' +
        '<rect x="322" y="84" width="140" height="20" rx="3" fill="#1B1918"/>' +
        '<text x="328" y="98" font-size="10" font-weight="bold" fill="#C9D1DA">' + col1 + '</text>' +
        // Colleague 2 Tile
        '<rect x="316" y="120" width="152" height="98" rx="8" fill="#1F242C" stroke="#4A5A6B" stroke-width="1.5"/>' +
        '<circle cx="392" cy="158" r="18" fill="#4A5A6B"/>' +
        '<path d="M362 204c5-16 15-24 30-24s25 8 30 24" fill="#2B3440"/>' +
        '<rect x="322" y="192" width="140" height="20" rx="3" fill="#1B1918"/>' +
        '<text x="328" y="206" font-size="10" font-weight="bold" fill="#C9D1DA">' + col2 + '</text>' +
        // Forensic counter badge
        '<rect x="322" y="18" width="140" height="18" rx="3" fill="#292624"/>' +
        '<text x="328" y="30" font-size="9" font-weight="bold" fill="#FCD34D">FORENSICS: ' + anomaliesFoundCount + '/3 GESPOT</text>' +
      '</svg>'
    );
  }

  /* ------------------------------------------------------------------------
   * Idempotent Column 2 Drawer Stats Enrichment (from ROCVA_CURRICULUM)
   * ------------------------------------------------------------------------ */
  function enrichExplanationDrawer(cfg) {
    var drawer = document.querySelector('[data-explanation-drawer]');
    if (!drawer || drawer.dataset.w3Enriched === 'true') {
      return;
    }
    var curriculum = window.ROCVA_CURRICULUM;
    if (!curriculum || typeof curriculum.getStatsForWeek !== 'function') {
      return;
    }

    var allStats = curriculum.getStatsForWeek(3) || [];
    var targetIds = {
      'nvb-bankhelpdesk-2025': true,
      'whatsapp-fraude-nl': true,
      'aankoopfraude-piek-2025': true
    };
    var stats = [];
    for (var i = 0; i < allStats.length; i++) {
      if (targetIds[allStats[i].id]) {
        stats.push(allStats[i]);
      }
    }
    if (stats.length === 0) {
      return;
    }

    var cols = drawer.querySelectorAll('.explanation-col');
    var col2 = cols.length >= 2 ? cols[1] : drawer;

    var panel = document.createElement('div');
    panel.className = 'w3-stats-panel';
    panel.setAttribute('data-w3-stats-panel', '');

    var heading = document.createElement('h3');
    heading.textContent = cfg.level === 1 ? 'Echte cijfers uit Nederland' : 'Actuele Cijfers uit Nederland';
    panel.appendChild(heading);

    var n1Copy = {
      'nvb-bankhelpdesk-2025': 'Nederlanders verloren €25,8 miljoen door neppe bankhelpdesks.',
      'whatsapp-fraude-nl': '30% van de mensen kreeg een nep-appje. Gemiddelde schade: ruim €2.000.',
      'aankoopfraude-piek-2025': 'Steeds meer mensen werden opgelicht door nepwebshops op social media.'
    };

    for (var s = 0; s < stats.length; s++) {
      var st = stats[s];
      var card = document.createElement('div');
      card.className = 'w3-stat-card';
      card.setAttribute('data-stat-id', st.id);

      var top = document.createElement('div');
      top.className = 'w3-stat-top';

      var lbl = document.createElement('span');
      lbl.className = 'w3-stat-label';
      lbl.textContent = st.label;

      var metric = document.createElement('span');
      metric.className = 'w3-stat-metric';
      metric.textContent = st.metric;

      top.appendChild(lbl);
      top.appendChild(metric);
      card.appendChild(top);

      var sum = document.createElement('p');
      sum.className = 'w3-stat-summary';
      sum.textContent = (cfg.level === 1 && n1Copy[st.id]) ? n1Copy[st.id] : (st.detail || st.summary || '');
      card.appendChild(sum);

      if (st.source) {
        var src = document.createElement('span');
        src.className = 'w3-stat-source';
        src.textContent = 'Bron: ' + st.source;
        card.appendChild(src);
      }

      panel.appendChild(card);
    }

    col2.appendChild(panel);
    drawer.dataset.w3Enriched = 'true';
  }

  /* ------------------------------------------------------------------------
   * Main Week 3 Game Controller (window.initWeekGame)
   * ------------------------------------------------------------------------ */
  window.initWeekGame = function initWeekGame(cfg, core) {
    stopAllAnimations();

    var root = document.querySelector('[data-game-root]');
    var certPanel = document.querySelector('[data-certificate-panel]');
    if (!root || !cfg || !core) {
      return;
    }

    var tasks = Array.isArray(cfg.tasks) ? cfg.tasks : [];
    var isN1 = cfg.level === 1;
    var passThreshold = typeof cfg.passThreshold === 'number' ? cfg.passThreshold : 80;
    var scaffolding = cfg.scaffolding || {};
    var hintsEnabled = Boolean(scaffolding.hintsEnabled);
    var maxHints = typeof scaffolding.maxHints === 'number' ? scaffolding.maxHints : 0;

    enrichExplanationDrawer(cfg);

    function createTaskState(task) {
      var st = {
        completed: false,
        penalty: 0,
        earned: 0,
        hintOpen: false,
        hintUnlocked: false
      };

      if (task.type === 'phone_call_lab') {
        st.inspectedClues = Object.create(null);
        st.inspectedAnomalies = Object.create(null);
        st.hungUp = false;
        st.dialDigits = '';
        st.calledTrusted = false;
        st.audioPlayed = false;
      } else if (task.type === 'webshop_forensics') {
        st.activeTabIdx = 0;
        st.keurmerkTested = false;
        st.inspectedZones = Object.create(null);
        st.toolsRun = Object.create(null);
        st.policyState = Object.create(null);
        var pCtrls = Array.isArray(task.policyControls) ? task.policyControls : [];
        for (var p = 0; p < pCtrls.length; p++) {
          st.policyState[pCtrls[p].id] = false;
        }
      } else if (task.type === 'dm_triage') {
        st.activeCaseIdx = 0;
        st.caseStates = {};
        var dmCases = Array.isArray(task.cases) ? task.cases : [];
        for (var c = 0; c < dmCases.length; c++) {
          st.caseStates[dmCases[c].id] = {
            flagged: Object.create(null),
            checked: false,
            resolved: false
          };
        }
      } else if (task.type === 'address_poisoning') {
        st.activeCaseIdx = 0;
        st.caseStates = {};
        var pCases = Array.isArray(task.cases) ? task.cases : [];
        for (var a = 0; a < pCases.length; a++) {
          st.caseStates[pCases[a].id] = {
            foundIndices: Object.create(null),
            resolved: false
          };
        }
      } else if (task.type === 'deepfake_cfo') {
        st.inspectedAnomalies = Object.create(null);
        st.challengeDone = false;
        st.callRejected = false;
        st.oobVerified = false;
        st.policyState = Object.create(null);
        var cfoPols = Array.isArray(task.policyToggles) ? task.policyToggles : [];
        for (var t = 0; t < cfoPols.length; t++) {
          st.policyState[cfoPols[t].id] = false;
        }
      }
      return st;
    }

    var state = null;

    function createInitialState() {
      var taskStates = [];
      for (var i = 0; i < tasks.length; i++) {
        taskStates.push(createTaskState(tasks[i]));
      }
      return {
        activeIdx: 0,
        hintsUsed: 0,
        lastAutoAdvanceTs: 0,
        taskStates: taskStates
      };
    }

    function getTotalMaxPoints() {
      var sum = 0;
      for (var i = 0; i < tasks.length; i++) {
        sum += Number(tasks[i].points) || 25;
      }
      return sum || 100;
    }

    function computeTotals() {
      var completed = 0;
      var earned = 0;
      for (var i = 0; i < tasks.length; i++) {
        if (state.taskStates[i].completed) {
          completed += 1;
          earned += state.taskStates[i].earned;
        }
      }
      var maxPts = getTotalMaxPoints();
      var scorePct = Math.round((earned / maxPts) * 100);
      return { completed: completed, earned: earned, maxPts: maxPts, scorePct: scorePct };
    }

    function applyPenalty(taskIdx, delta, kind, title, explanation, ruleRef) {
      var task = tasks[taskIdx];
      var ts = state.taskStates[taskIdx];
      if (!task || !ts) return;

      if (!ts.completed) {
        var pts = Number(task.points) || 25;
        var maxPen = Math.max(0, pts - MIN_TASK_EARNED);
        ts.penalty = Math.min(maxPen, ts.penalty + delta);
        core.HUD.incrementErrors();
      }
      core.SoundFX.play('error');
      core.HUD.setFeedback(kind || 'danger', title, explanation, ruleRef || task.ruleRef || '');
    }

    function completeTask(taskIdx, title, explanation) {
      var task = tasks[taskIdx];
      var ts = state.taskStates[taskIdx];
      if (!task || !ts || ts.completed) return;

      var pts = Number(task.points) || 25;
      ts.completed = true;
      ts.earned = Math.max(MIN_TASK_EARNED, pts - ts.penalty);

      var totals = computeTotals();
      core.HUD.setProgress(totals.completed, tasks.length);
      core.HUD.setScore(totals.scorePct);
      core.SoundFX.play('success');
      core.HUD.setFeedback('success', title, explanation, task.ruleRef || '');

      renderStage('[data-btn-next-station]');

      if (totals.completed === tasks.length && certPanel) {
        core.Certificate.show(certPanel, {
          level: cfg.level,
          week: cfg.week,
          levelName: cfg.levelName,
          weekTitle: cfg.weekTitle,
          gameTitle: cfg.gameTitle,
          score: totals.scorePct,
          passThreshold: passThreshold,
          onRetry: handleReset
        });
      }
    }

    function handleReset() {
      stopAllAnimations();
      state = createInitialState();
      if (certPanel && core.Certificate && typeof core.Certificate.hide === 'function') {
        core.Certificate.hide(certPanel);
      }
      core.HUD.resetErrors();
      core.HUD.setProgress(0, tasks.length);
      core.HUD.setScore(0);
      setInitialFeedback();
      renderStage();
    }

    function setInitialFeedback() {
      if (isN1) {
        core.HUD.setFeedback(
          'info',
          'Start opdracht 1!',
          'Tik op de rode vlaggen. Hang op en bel zelf terug.',
          cfg.themeRule || ''
        );
      } else {
        core.HUD.setFeedback(
          'info',
          'Klaar voor opdracht 1 van ' + tasks.length,
          'Inspecteer eerst alle verdachte signalen en gebruik de juiste checks voordat je een beslissing neemt.',
          cfg.themeRule || ''
        );
      }
    }

    /* ----------------------------------------------------------------------
     * Station Renderer 1: phone_call_lab
     * ---------------------------------------------------------------------- */
    function renderPhoneCallLab(task, ts, taskIdx) {
      var p = task.phone || {};
      var clues = Array.isArray(task.clues) ? task.clues : [];
      var anomalies = Array.isArray(task.waveformAnomalies) ? task.waveformAnomalies : [];
      var unsafeActions = Array.isArray(task.unsafeActions) ? task.unsafeActions : [];
      var contacts = Array.isArray(task.savedContacts) ? task.savedContacts : [];
      var verifyOpts = Array.isArray(task.verifyOptions) ? task.verifyOptions : [];

      var inspectedClueCount = Object.keys(ts.inspectedClues).length;
      var inspectedAnomCount = Object.keys(ts.inspectedAnomalies).length;
      var minClues = typeof task.minCluesToInspect === 'number' ? task.minCluesToInspect : clues.length;
      var minAnom = task.requireWaveformAnomalies
        ? (typeof task.minWaveformAnomalies === 'number' ? task.minWaveformAnomalies : Math.min(2, anomalies.length))
        : 0;

      // Build Smartphone screen content
      var waveStatusText = ts.calledTrusted
        ? (isN1 ? 'Veilig verbonden!' : 'Out-of-band verbinding geverifieerd')
        : (ts.hungUp ? (isN1 ? 'Opgehangen!' : 'Verdachte call verbroken') : (p.statusLabel || 'Actieve audio'));

      var anomHtml = '';
      if (anomalies.length > 0) {
        anomHtml += '<div class="w3-anomaly-row">';
        for (var a = 0; a < anomalies.length; a++) {
          var an = anomalies[a];
          var anPressed = Boolean(ts.inspectedAnomalies[an.id]);
          anomHtml +=
            '<button type="button" class="w3-anomaly-chip" data-waveform-marker="' + esc(an.id) + '" aria-pressed="' + (anPressed ? 'true' : 'false') + '">' +
              iconHtml(core, anPressed ? 'check' : 'alert', 15) +
              '<span>' + esc(an.label) + '</span>' +
            '</button>';
        }
        anomHtml += '</div>';
        for (var al = 0; al < anomalies.length; al++) {
          if (ts.inspectedAnomalies[anomalies[al].id]) {
            anomHtml +=
              '<div class="w3-anomaly-log"><strong>' + esc(anomalies[al].timeLabel) + ':</strong> ' +
              esc(anomalies[al].explanation) + '</div>';
          }
        }
      }

      var cluesHtml = '<div class="w3-clue-list">';
      for (var c = 0; c < clues.length; c++) {
        var cl = clues[c];
        var isInspected = Boolean(ts.inspectedClues[cl.id]);
        cluesHtml +=
          '<button type="button" class="w3-clue-btn" data-clue-id="' + esc(cl.id) + '" aria-pressed="' + (isInspected ? 'true' : 'false') + '">' +
            '<span class="w3-clue-meta">' +
              '<span>' + iconHtml(core, isInspected ? 'warning' : 'search', 15) + ' ' +
              (isInspected ? esc(cl.flagRef + ' • ' + cl.badgeLabel) : (isN1 ? 'Tik om te checken' : 'Tik om dit signaal te inspecteren')) +
              '</span>' +
            '</span>' +
            '<span>' + esc(cl.bubbleText) + '</span>' +
            (isInspected ? '<span class="w3-clue-finding">' + esc(cl.explanation) + '</span>' : '') +
          '</button>';
      }
      cluesHtml += '</div>';

      var phoneContent =
        '<div class="w3-caller-strip">' +
          buildCallerAvatarSVG(task.mode) +
          '<div class="w3-caller-meta">' +
            '<div class="w3-caller-name">' + esc(p.callerName || 'Onbekend') + '</div>' +
            '<div class="w3-caller-sub">' + esc(p.statusLabel || '') + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="w3-waveform-card">' +
          '<div class="w3-waveform-head">' +
            '<span class="w3-waveform-status' + (ts.calledTrusted ? ' w3-waveform-status--safe' : '') + '">' +
              iconHtml(core, ts.calledTrusted ? 'check' : 'speaker', 15) +
              '<span>' + esc(waveStatusText) + '</span>' +
            '</span>' +
            '<span>' + (anomalies.length > 0 ? ('Anomalieën: ' + formatProgressRatio(inspectedAnomCount, anomalies.length, minAnom, isN1)) : 'Live 2D Audio') + '</span>' +
          '</div>' +
          '<canvas class="w3-waveform-canvas" data-waveform-canvas width="320" height="84" role="img" aria-label="' + esc(p.waveformLabel || 'Audiogolfvorm') + '"></canvas>' +
          '<button type="button" class="btn w3-audio-btn" data-btn-play-audio>' +
            iconHtml(core, 'speaker', 16) +
            '<span>' + (isN1 ? 'Speel belgeluid af' : 'Speel bel- / stemtoon af (Web Audio)') + '</span>' +
          '</button>' +
          anomHtml +
        '</div>' +
        cluesHtml;

      var phoneHtml = (core.SVGScenes && typeof core.SVGScenes.wrapSmartphoneFrame === 'function')
        ? core.SVGScenes.wrapSmartphoneFrame({
            carrier: p.carrier || 'KPN 5G',
            time: p.time || '14:22',
            battery: p.battery || '82%',
            appTitle: p.appTitle || 'Telefoon',
            appSubtitle: p.appSubtitle || '',
            appColor: p.appColor || '#1B1918',
            screenLabel: task.title,
            contentHtml: phoneContent
          })
        : phoneContent;

      // Build Right Pane: 3 structured hands-on steps
      var unsafeBtnsHtml = '';
      for (var u = 0; u < unsafeActions.length; u++) {
        unsafeBtnsHtml +=
          '<button type="button" class="btn btn-danger" data-unsafe-action="' + esc(unsafeActions[u].id) + '"' + (ts.completed ? ' disabled' : '') + '>' +
            iconHtml(core, 'danger', 16) +
            '<span>' + esc(unsafeActions[u].label) + '</span>' +
          '</button>';
      }

      var contactsHtml = '<div class="w3-contact-list">';
      for (var k = 0; k < contacts.length; k++) {
        var ct = contacts[k];
        contactsHtml +=
          '<button type="button" class="w3-contact-btn" data-saved-contact="' + esc(ct.number) + '"' + (!ts.hungUp || ts.calledTrusted ? ' disabled' : '') + '>' +
            '<span>' + esc(ct.label) + '</span>' +
            '<span class="w3-contact-num">' + esc(ct.number) + '</span>' +
          '</button>';
      }
      contactsHtml += '</div>';

      var dialKeys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'clear', '0', 'call'];
      var dialPadHtml = '<div class="w3-dialpad-grid">';
      for (var dk = 0; dk < dialKeys.length; dk++) {
        var keyVal = dialKeys[dk];
        var cls = 'w3-dial-key';
        var label = keyVal;
        if (keyVal === 'clear') {
          cls += ' w3-dial-key--clear';
          label = 'Wis';
        } else if (keyVal === 'call') {
          cls += ' w3-dial-key--call';
          label = iconHtml(core, 'phone', 16) + '<span>Bel</span>';
        }
        dialPadHtml +=
          '<button type="button" class="' + cls + '" data-dial-key="' + keyVal + '"' + (!ts.hungUp || ts.calledTrusted ? ' disabled' : '') + '>' +
            label +
          '</button>';
      }
      dialPadHtml += '</div>';

      var verifyHtml = '<div class="w3-action-stack">';
      for (var v = 0; v < verifyOpts.length; v++) {
        var vo = verifyOpts[v];
        verifyHtml +=
          '<button type="button" class="btn btn-secondary" data-verify-option="' + esc(vo.id) + '"' + (!ts.calledTrusted || ts.completed ? ' disabled' : '') + '>' +
            iconHtml(core, 'shield', 16) +
            '<span>' + esc(vo.label) + '</span>' +
          '</button>';
      }
      verifyHtml += '</div>';

      var step1Badge = ts.hungUp
        ? '<span class="w3-step-badge w3-step-badge--ok">' + iconHtml(core, 'check', 14) + ' Gedaan</span>'
        : '<span class="w3-step-badge' + (inspectedClueCount >= minClues ? ' w3-step-badge--ok' : '') + '">Signalen: ' + formatProgressRatio(inspectedClueCount, clues.length, minClues, isN1) + '</span>';

      var step2Badge = ts.calledTrusted
        ? '<span class="w3-step-badge w3-step-badge--ok">' + iconHtml(core, 'check', 14) + ' Verbonden</span>'
        : (ts.hungUp ? '<span class="w3-step-badge w3-step-badge--warn">Nu bellen</span>' : '<span class="w3-step-badge">Eerst stap 1</span>');

      var step3Badge = ts.completed
        ? '<span class="w3-step-badge w3-step-badge--ok">' + iconHtml(core, 'check', 14) + ' Afgerond</span>'
        : (ts.calledTrusted ? '<span class="w3-step-badge w3-step-badge--warn">Kies controle</span>' : '<span class="w3-step-badge">Eerst stap 2</span>');

      var rightPanelHtml =
        '<div class="w3-panel-stack">' +
          '<section class="w3-step-card' + (ts.hungUp ? ' w3-step-card--done' : '') + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 1: Directe actie</h3>' +
              step1Badge +
            '</div>' +
            '<p class="w3-step-desc">' + (isN1
              ? 'Tik links eerst op de rode vlaggen. Kies daarna je actie.'
              : (anomalies.length > 0
                ? 'Inspecteer eerst links de gesprekssignalen én golfvorm-anomalieën en kies daarna veilig handelen.'
                : 'Inspecteer eerst links de gesprekssignalen en kies daarna veilig handelen.')) + '</p>' +
            '<div class="w3-action-stack">' +
              '<button type="button" class="btn btn-success" data-call-action="hangup"' + (ts.hungUp ? ' disabled' : '') + '>' +
                iconHtml(core, 'phone', 16) +
                '<span>' + esc(task.hangupLabel || 'Ophangen') + '</span>' +
              '</button>' +
              unsafeBtnsHtml +
            '</div>' +
          '</section>' +
          '<section class="w3-step-card' + (ts.calledTrusted ? ' w3-step-card--done' : (!ts.hungUp ? ' w3-step-card--locked' : '')) + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 2: Zelf terugbellen (Dialpad)</h3>' +
              step2Badge +
            '</div>' +
            '<p class="w3-step-desc">' + (isN1 ? 'Kies het goede nummer. Druk daarna op de groene knop Bel.' : 'Kies een vertrouwd contact of toets het nummer handmatig in en druk op Bel.') + '</p>' +
            contactsHtml +
            '<div class="w3-dial-display" data-dial-display aria-live="polite">' +
              (ts.dialDigits
                ? '<span>' + esc(formatDialDisplay(ts.dialDigits)) + '</span>'
                : '<span class="w3-dial-placeholder">' + (isN1 ? 'Kies of toets een nummer...' : 'Toets nummer of kies opgeslagen contact...') + '</span>') +
            '</div>' +
            dialPadHtml +
            (ts.calledTrusted
              ? '<div class="w3-callback-banner">' + iconHtml(core, 'check', 16) + ' ' + esc(task.callbackSuccessMessage || '') + '</div>'
              : '') +
          '</section>' +
          '<section class="w3-step-card' + (ts.completed ? ' w3-step-card--done' : (!ts.calledTrusted ? ' w3-step-card--locked' : '')) + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 3: ' + (isN1 ? 'Codewoord & Afronden' : 'Verificatie & Melden') + '</h3>' +
              step3Badge +
            '</div>' +
            '<p class="w3-step-desc">' + esc(task.verifyPrompt || '') + '</p>' +
            verifyHtml +
          '</section>' +
        '</div>';

      return {
        leftHtml: '<div class="w3-phone-wrap">' + phoneHtml + '</div>',
        rightHtml: rightPanelHtml,
        bind: function (container) {
          var canvas = container.querySelector('[data-waveform-canvas]');
          if (canvas) {
            startWaveformVisualizer(canvas, {
              mode: p.waveformProfile || 'voice_note',
              disconnected: ts.hungUp,
              verified: ts.calledTrusted,
              anomalies: anomalies,
              inspectedMap: ts.inspectedAnomalies
            });
          }

          var audioBtn = container.querySelector('[data-btn-play-audio]');
          if (audioBtn) {
            audioBtn.addEventListener('click', function () {
              ts.audioPlayed = true;
              core.SoundFX.play(p.audioCue || 'ring');
              core.HUD.setFeedback(
                'info',
                isN1 ? 'Geluid speelt af!' : 'Audiovoorbeeld afgespeeld',
                isN1 ? 'Luister goed en kijk naar de rode vlaggen.' : 'Let op tijdsdruk, onnatuurlijke stempauzes en verzoeken om geld of meekijksoftware.',
                task.ruleRef || ''
              );
            });
          }

          var markerBtns = container.querySelectorAll('[data-waveform-marker]');
          for (var mi = 0; mi < markerBtns.length; mi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-waveform-marker');
                var anObj = null;
                for (var x = 0; x < anomalies.length; x++) {
                  if (anomalies[x].id === id) { anObj = anomalies[x]; break; }
                }
                if (!anObj) return;
                ts.inspectedAnomalies[id] = true;
                core.SoundFX.play('inspect');
                core.HUD.setFeedback('warning', 'Golfvorm-anomalie: ' + anObj.label, anObj.explanation, task.ruleRef || '');
                renderStage();
              });
            })(markerBtns[mi]);
          }

          var clueBtns = container.querySelectorAll('[data-clue-id]');
          for (var ci = 0; ci < clueBtns.length; ci++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-clue-id');
                var clObj = null;
                for (var x = 0; x < clues.length; x++) {
                  if (clues[x].id === id) { clObj = clues[x]; break; }
                }
                if (!clObj) return;
                ts.inspectedClues[id] = true;
                core.SoundFX.play('inspect');
                core.HUD.setFeedback('warning', clObj.flagRef + ': ' + clObj.badgeLabel, clObj.explanation, task.ruleRef || '');
                renderStage();
              });
            })(clueBtns[ci]);
          }

          var hangupBtn = container.querySelector('[data-call-action="hangup"]');
          if (hangupBtn) {
            hangupBtn.addEventListener('click', function () {
              if (ts.hungUp) return;
              ts.hungUp = true;
              core.SoundFX.play('click');
              core.HUD.setFeedback(
                'info',
                task.hangupFeedbackTitle || (isN1 ? 'Goed opgehangen!' : 'Verbinding verbroken'),
                task.hangupFeedback || (isN1 ? 'Bel nu zelf het goede nummer.' : 'Gebruik nu het dialpad om zelf terug te bellen.'),
                task.ruleRef || ''
              );
              renderStage('[data-saved-contact]:not(:disabled)', ['[data-dial-key="1"]:not(:disabled)']);
            });
          }

          var unsafeBtns = container.querySelectorAll('[data-unsafe-action]');
          for (var ui = 0; ui < unsafeBtns.length; ui++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-unsafe-action');
                var ua = null;
                for (var x = 0; x < unsafeActions.length; x++) {
                  if (unsafeActions[x].id === id) { ua = unsafeActions[x]; break; }
                }
                applyPenalty(
                  taskIdx,
                  CRITICAL_PENALTY,
                  'danger',
                  (ua && ua.feedbackTitle) || (isN1 ? 'Pas op! Dat is fout.' : 'Onveilige keuze!'),
                  (ua && ua.feedback) || (isN1 ? 'Trap hier niet in. Hang meteen op.' : 'Ga nooit in op het verzoek van een onverifieerde beller.'),
                  task.ruleRef
                );
              });
            })(unsafeBtns[ui]);
          }

          var contactBtns = container.querySelectorAll('[data-saved-contact]');
          for (var cti = 0; cti < contactBtns.length; cti++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (!ts.hungUp || ts.calledTrusted) return;
                ts.dialDigits = normalizeDigits(btn.getAttribute('data-saved-contact'));
                core.SoundFX.play('click');
                renderStage();
              });
            })(contactBtns[cti]);
          }

          var dialBtns = container.querySelectorAll('[data-dial-key]');
          for (var dbi = 0; dbi < dialBtns.length; dbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (!ts.hungUp || ts.calledTrusted) return;
                var key = btn.getAttribute('data-dial-key');
                if (key === 'clear') {
                  ts.dialDigits = '';
                  core.SoundFX.play('click');
                  renderStage();
                  return;
                }
                if (key === 'call') {
                  var dialed = normalizeDigits(ts.dialDigits);
                  var accepted = Array.isArray(task.acceptedCallbackNumbers) && task.acceptedCallbackNumbers.length > 0
                    ? task.acceptedCallbackNumbers.map(normalizeDigits)
                    : [normalizeDigits(task.expectedCallbackNumber)];
                  var isMatch = dialed.length > 0 && accepted.indexOf(dialed) !== -1;

                  if (isMatch) {
                    ts.calledTrusted = true;
                    core.SoundFX.play('ring');
                    core.HUD.setFeedback(
                      'success',
                      isN1 ? 'Goed gebeld!' : 'Vertrouwd nummer verbonden!',
                      task.callbackSuccessMessage || (isN1 ? 'Je spreekt nu de echte persoon.' : 'Out-of-band verbinding gelukt.'),
                      task.ruleRef || ''
                    );
                    renderStage('[data-verify-option]:not(:disabled)');
                  } else {
                    applyPenalty(
                      taskIdx,
                      MINOR_PENALTY,
                      'warning',
                      isN1 ? 'Verkeerd nummer!' : 'Onjuist terugbelnummer!',
                      !dialed
                        ? (isN1 ? 'Kies eerst een nummer. Druk dan op Bel.' : 'Toets eerst een nummer in of kies een vertrouwd contact uit het lijstje.')
                        : (isN1 ? 'Bel nooit het nieuwe of neppe nummer. Kies het oude of echte nummer.' : 'Bel nooit terug op het nummer uit het verdachte bericht of gesprek. Kies het opgeslagen of officiële nummer!'),
                      task.ruleRef
                    );
                  }
                  return;
                }
                if (/^[0-9]$/.test(key) && ts.dialDigits.length < 12) {
                  ts.dialDigits += key;
                  core.SoundFX.play('click');
                  renderStage();
                }
              });
            })(dialBtns[dbi]);
          }

          var verBtns = container.querySelectorAll('[data-verify-option]');
          for (var vi = 0; vi < verBtns.length; vi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (!ts.calledTrusted || ts.completed) return;
                var id = btn.getAttribute('data-verify-option');
                var vo = null;
                for (var x = 0; x < verifyOpts.length; x++) {
                  if (verifyOpts[x].id === id) { vo = verifyOpts[x]; break; }
                }
                if (!vo) return;

                if (!vo.isCorrect) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    isN1 ? 'Niet veilig!' : 'Onjuiste verificatiekeuze',
                    vo.feedback,
                    task.ruleRef
                  );
                  return;
                }

                // Prerequisite check: inspected clues + waveform anomalies
                var curClues = Object.keys(ts.inspectedClues).length;
                var curAnom = Object.keys(ts.inspectedAnomalies).length;
                if (curClues < minClues) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    isN1 ? 'Check eerst de rode vlaggen!' : 'Inspecteer eerst alle vereiste signalen!',
                    isN1
                      ? 'Tik links eerst op minstens ' + minClues + ' rode vlaggen.'
                      : 'Je hebt ' + curClues + ' van de ' + minClues + ' vereiste gesprekssignalen links geïnspecteerd. Tik ze eerst aan!',
                    task.ruleRef
                  );
                  return;
                }
                if (minAnom > 0 && curAnom < minAnom) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    'Inspecteer eerst de golfvorm-anomalieën!',
                    'Tik onder de audiogolfvorm links minstens ' + minAnom + ' AI-anomalieën aan (' + curAnom + '/' + minAnom + ' gevonden).',
                    task.ruleRef
                  );
                  return;
                }

                var cf = task.completionFeedback || {};
                completeTask(
                  taskIdx,
                  cf.title || (isN1 ? 'Goed gedaan!' : 'Opdracht voltooid!'),
                  cf.explanation || vo.feedback
                );
              });
            })(verBtns[vi]);
          }
        }
      };
    }

    /* ----------------------------------------------------------------------
     * Station Renderer 2: webshop_forensics
     * ---------------------------------------------------------------------- */
    function renderWebshopForensics(task, ts, taskIdx) {
      var tabs = Array.isArray(task.tabs) && task.tabs.length > 0 ? task.tabs : [];
      var activeTab = tabs[ts.activeTabIdx] || tabs[0];
      var tools = Array.isArray(task.checkTools) ? task.checkTools : [];
      var decisions = Array.isArray(task.decisions) ? task.decisions : [];
      var policyControls = Array.isArray(task.policyControls) ? task.policyControls : [];

      var minZones = typeof task.minZonesToInspect === 'number' ? task.minZonesToInspect : 2;
      var inspectedCount = Object.keys(ts.inspectedZones).length;
      var totalZones = 0;
      for (var tz = 0; tz < tabs.length; tz++) {
        totalZones += Array.isArray(tabs[tz].forensicZones) ? tabs[tz].forensicZones.length : 0;
      }
      totalZones = Math.max(totalZones, minZones, inspectedCount);
      var reqToolsTotal = 0;
      var reqToolsDone = 0;
      for (var rt = 0; rt < tools.length; rt++) {
        if (tools[rt].required !== false) {
          reqToolsTotal += 1;
          if (ts.toolsRun[tools[rt].id]) reqToolsDone += 1;
        }
      }

      var tabBarHtml = '';
      if (tabs.length > 1) {
        tabBarHtml = '<div class="w3-subtab-bar" role="tablist" aria-label="Browsertabbladen">';
        for (var ti = 0; ti < tabs.length; ti++) {
          var isSelected = ti === ts.activeTabIdx;
          tabBarHtml +=
            '<button type="button" role="tab" class="w3-subtab-btn" data-shop-tab="' + ti + '" aria-selected="' + (isSelected ? 'true' : 'false') + '">' +
              esc(tabs[ti].tabLabel || ('Tab ' + (ti + 1))) +
            '</button>';
        }
        tabBarHtml += '</div>';
      }

      var keurmerkHtml = '';
      if (activeTab && activeTab.keurmerk) {
        keurmerkHtml =
          '<div class="w3-keurmerk-wrap">' +
            '<button type="button" class="w3-keurmerk-btn" data-keurmerk-btn aria-pressed="' + (ts.keurmerkTested ? 'true' : 'false') + '">' +
              '<span>' +
                '<strong>' + esc(activeTab.keurmerk.label) + '</strong><br>' +
                '<small>' + (ts.keurmerkTested ? (isN1 ? 'Getest: nep keurmerk!' : 'Getest: valse zekerheid ontmaskerd!') : (isN1 ? 'Tik op het keurmerk om te testen' : 'Klik op het keurmerk om het register te testen')) + '</small>' +
              '</span>' +
              buildKeurmerkSVG(activeTab.keurmerk.label, ts.keurmerkTested) +
            '</button>' +
            (ts.keurmerkTested
              ? '<div class="w3-keurmerk-result" data-keurmerk-result>' + iconHtml(core, 'danger', 16) + ' ' + esc(activeTab.keurmerk.clickResult) + '</div>'
              : '') +
          '</div>';
      }

      var zones = (activeTab && Array.isArray(activeTab.forensicZones)) ? activeTab.forensicZones : [];
      var zonesHtml = '<div class="w3-zone-list">';
      for (var zi = 0; zi < zones.length; zi++) {
        var zn = zones[zi];
        var zDone = Boolean(ts.inspectedZones[zn.id]);
        zonesHtml +=
          '<button type="button" class="w3-zone-btn" data-forensic-zone="' + esc(zn.id) + '" aria-pressed="' + (zDone ? 'true' : 'false') + '">' +
            '<span class="w3-zone-top">' +
              '<span>' + iconHtml(core, zDone ? 'warning' : 'search', 15) + ' ' + esc(zn.label) + '</span>' +
              '<span>' + (zDone ? 'Gezien' : (isN1 ? 'Tik hier' : 'Inspecteer')) + '</span>' +
            '</span>' +
            '<span class="w3-zone-preview">' + esc(zn.preview) + '</span>' +
            (zDone ? '<span class="w3-zone-finding">' + esc(zn.finding) + '</span>' : '') +
          '</button>';
      }
      zonesHtml += '</div>';

      var shopInnerHtml =
        '<div class="w3-shop-body">' +
          '<div class="w3-shop-card">' +
            '<div class="w3-product-art">' + buildProductSVG(activeTab ? activeTab.productIcon : 'sneaker') + '</div>' +
            '<div class="w3-shop-info">' +
              '<span class="w3-shop-brand">' + esc(activeTab ? activeTab.shopName : '') + '</span>' +
              '<h3 class="w3-shop-product">' + esc(activeTab ? activeTab.productName : '') + '</h3>' +
              '<div class="w3-price-row">' +
                '<span class="w3-price-now">' + esc(activeTab ? activeTab.priceNow : '') + '</span>' +
                '<span class="w3-price-old">' + esc(activeTab ? activeTab.priceOriginal : '') + '</span>' +
              '</div>' +
              (activeTab && activeTab.badgeText
                ? '<span class="w3-promo-tag">' + iconHtml(core, 'alert', 14) + ' ' + esc(activeTab.badgeText) + '</span>'
                : '') +
            '</div>' +
          '</div>' +
          keurmerkHtml +
          zonesHtml +
        '</div>';

      var laptopHtml = (core.SVGScenes && typeof core.SVGScenes.wrapLaptopFrame === 'function')
        ? core.SVGScenes.wrapLaptopFrame({
            mode: 'browser',
            title: activeTab ? activeTab.title : task.title,
            url: activeTab ? activeTab.url : '',
            isHttps: activeTab ? activeTab.isHttps !== false : true,
            showSecurityWarning: Boolean(activeTab && activeTab.showSecurityWarning),
            toolbarHtml: tabBarHtml,
            contentHtml: shopInnerHtml,
            screenLabel: task.title
          })
        : (tabBarHtml + shopInnerHtml);

      // Right Pane: Dutch Check Tools + Optional N4 Policy Switchboard + Decisions
      var toolsHtml = '<div class="w3-tool-list">';
      for (var t = 0; t < tools.length; t++) {
        var tl = tools[t];
        var ran = Boolean(ts.toolsRun[tl.id]);
        toolsHtml +=
          '<button type="button" class="w3-tool-btn" data-check-tool="' + esc(tl.id) + '" aria-pressed="' + (ran ? 'true' : 'false') + '">' +
            '<span>' + iconHtml(core, ran ? 'check' : 'search', 16) + ' ' + esc(tl.label) + '</span>' +
            '<span class="w3-tool-query">' + esc(tl.query) + '</span>' +
          '</button>';
        if (ran) {
          toolsHtml +=
            '<div class="w3-tool-result" data-tool-result="' + esc(tl.id) + '">' +
              '<span class="w3-tool-result__title">' + iconHtml(core, 'danger', 16) + ' ' + esc(tl.verdictTitle) + '</span>' +
              '<span>' + esc(tl.verdictText) + '</span>' +
            '</div>';
        }
      }
      toolsHtml += '</div>';

      var policyHtml = '';
      if (policyControls.length > 0) {
        policyHtml +=
          '<section class="w3-step-card">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Betaalbeheersing (4 AAN, 2 schijnveiligheden UIT)</h3>' +
            '</div>' +
            '<div class="w3-switch-list">';
        for (var pc = 0; pc < policyControls.length; pc++) {
          var ctrl = policyControls[pc];
          var isOn = Boolean(ts.policyState[ctrl.id]);
          policyHtml +=
            '<button type="button" role="switch" aria-checked="' + (isOn ? 'true' : 'false') + '" class="w3-switch" data-shop-policy-toggle="' + esc(ctrl.id) + '"' + (ts.completed ? ' disabled' : '') + '>' +
              '<span>' + esc(ctrl.label) + '</span>' +
              '<span class="w3-switch-pill">' + (isOn ? 'AAN' : 'UIT') + '</span>' +
            '</button>';
        }
        policyHtml += '</div></section>';
      }

      var decHtml = '<div class="w3-action-stack">';
      for (var d = 0; d < decisions.length; d++) {
        var dc = decisions[d];
        decHtml +=
          '<button type="button" class="btn ' + (dc.isSafe ? 'btn-success' : 'btn-danger') + '" data-shop-decision="' + esc(dc.id) + '"' + (ts.completed ? ' disabled' : '') + '>' +
            iconHtml(core, dc.isSafe ? 'shield' : 'danger', 16) +
            '<span>' + esc(dc.label) + '</span>' +
          '</button>';
      }
      decHtml += '</div>';

      var rightHtml =
        '<div class="w3-panel-stack">' +
          '<section class="w3-step-card">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">' + (isN1 ? 'Check-knop' : 'Nederlandse Check-Tools') + '</h3>' +
              '<span class="w3-step-badge' + (reqToolsDone === reqToolsTotal ? ' w3-step-badge--ok' : '') + '">Tools: ' + reqToolsDone + '/' + reqToolsTotal + '</span>' +
            '</div>' +
            '<p class="w3-step-desc">' +
              (isN1
                ? 'Test links het keurmerk en 2 rode vlaggen. Druk hieronder op de check-knop.'
                : 'Inspecteer links het keurmerk en minstens ' + minZones + ' kenmerken (' + inspectedCount + '/' + totalZones + ' gezien), en voer de officiële check-tools uit.') +
            '</p>' +
            toolsHtml +
          '</section>' +
          policyHtml +
          '<section class="w3-step-card' + (ts.completed ? ' w3-step-card--done' : '') + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">' + (isN1 ? 'Jouw keuze' : 'Eindbeslissing') + '</h3>' +
              '<span class="w3-step-badge' + (ts.keurmerkTested ? ' w3-step-badge--ok' : '') + '">Keurmerk: ' + (ts.keurmerkTested ? 'Getest' : 'Nog testen') + '</span>' +
            '</div>' +
            decHtml +
          '</section>' +
        '</div>';

      return {
        leftHtml: laptopHtml,
        rightHtml: rightHtml,
        bind: function (container) {
          var tabBtns = container.querySelectorAll('[data-shop-tab]');
          for (var ti = 0; ti < tabBtns.length; ti++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                ts.activeTabIdx = Number(btn.getAttribute('data-shop-tab')) || 0;
                core.SoundFX.play('click');
                renderStage();
              });
            })(tabBtns[ti]);
          }

          var kBtn = container.querySelector('[data-keurmerk-btn]');
          if (kBtn && activeTab && activeTab.keurmerk) {
            kBtn.addEventListener('click', function () {
              ts.keurmerkTested = true;
              core.SoundFX.play('inspect');
              core.HUD.setFeedback(
                'warning',
                isN1 ? 'Keurmerk getest!' : 'Keurmerk-kliktest uitgevoerd (Valse zekerheid)',
                activeTab.keurmerk.clickResult,
                task.ruleRef || ''
              );
              renderStage();
            });
          }

          var zBtns = container.querySelectorAll('[data-forensic-zone]');
          for (var zbi = 0; zbi < zBtns.length; zbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-forensic-zone');
                var zObj = null;
                for (var x = 0; x < zones.length; x++) {
                  if (zones[x].id === id) { zObj = zones[x]; break; }
                }
                if (!zObj) return;
                ts.inspectedZones[id] = true;
                core.SoundFX.play('inspect');
                core.HUD.setFeedback('warning', zObj.label, zObj.finding, task.ruleRef || '');
                renderStage();
              });
            })(zBtns[zbi]);
          }

          var tBtns = container.querySelectorAll('[data-check-tool]');
          for (var tbi = 0; tbi < tBtns.length; tbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-check-tool');
                var tlObj = null;
                for (var x = 0; x < tools.length; x++) {
                  if (tools[x].id === id) { tlObj = tools[x]; break; }
                }
                if (!tlObj) return;
                ts.toolsRun[id] = true;
                core.SoundFX.play('inspect');
                core.HUD.setFeedback('danger', tlObj.label + ': ' + tlObj.verdictTitle, tlObj.verdictText, task.ruleRef || '');
                renderStage();
              });
            })(tBtns[tbi]);
          }

          var pBtns = container.querySelectorAll('[data-shop-policy-toggle]');
          for (var pbi = 0; pbi < pBtns.length; pbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (ts.completed) return;
                var id = btn.getAttribute('data-shop-policy-toggle');
                ts.policyState[id] = !ts.policyState[id];
                core.SoundFX.play('click');
                renderStage();
              });
            })(pBtns[pbi]);
          }

          var dBtns = container.querySelectorAll('[data-shop-decision]');
          for (var dbi = 0; dbi < dBtns.length; dbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (ts.completed) return;
                var id = btn.getAttribute('data-shop-decision');
                var dc = null;
                for (var x = 0; x < decisions.length; x++) {
                  if (decisions[x].id === id) { dc = decisions[x]; break; }
                }
                if (!dc) return;

                if (!dc.isSafe) {
                  applyPenalty(
                    taskIdx,
                    CRITICAL_PENALTY,
                    'danger',
                    dc.feedbackTitle || (isN1 ? 'Stop! Koop hier niet.' : 'Onveilige keuze!'),
                    dc.feedback,
                    task.ruleRef
                  );
                  return;
                }

                // Check prerequisites
                if (task.requireKeurmerkTest && !ts.keurmerkTested) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    isN1 ? 'Test eerst het keurmerk!' : 'Test eerst het keurmerk!',
                    isN1 ? 'Tik links op het keurmerk-plaatje om te checken.' : 'Klik links op het keurmerk-logo (op tab 1) om te testen of het naar een echt register linkt.',
                    task.ruleRef
                  );
                  return;
                }

                var curZones = Object.keys(ts.inspectedZones).length;
                if (curZones < minZones) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    isN1 ? 'Check eerst meer rode vlaggen!' : 'Inspecteer eerst meer winkelkenmerken!',
                    isN1
                      ? 'Tik links op minstens ' + minZones + ' kenmerken.'
                      : 'Je hebt ' + curZones + ' van de ' + minZones + ' kenmerken geïnspecteerd (controleer ook eventuele andere browsertabs).',
                    task.ruleRef
                  );
                  return;
                }

                for (var tr = 0; tr < tools.length; tr++) {
                  if (tools[tr].required !== false && !ts.toolsRun[tools[tr].id]) {
                    applyPenalty(
                      taskIdx,
                      MINOR_PENALTY,
                      'warning',
                      isN1 ? 'Gebruik eerst de check-knop!' : 'Voer eerst alle verplichte check-tools uit!',
                      isN1
                        ? 'Druk eerst op ' + tools[tr].label + '.'
                        : 'Voer eerst de controle uit via ' + tools[tr].label + ' voordat je beslist.',
                      task.ruleRef
                    );
                    return;
                  }
                }

                if (policyControls.length > 0) {
                  for (var pc = 0; pc < policyControls.length; pc++) {
                    var ctrl = policyControls[pc];
                    var actual = Boolean(ts.policyState[ctrl.id]);
                    if (actual !== Boolean(ctrl.shouldEnable)) {
                      applyPenalty(
                        taskIdx,
                        MINOR_PENALTY,
                        'warning',
                        'Controleer het betaalbeheersingsprotocol!',
                        ctrl.shouldEnable
                          ? 'Zet deze sterke maatregel AAN: "' + ctrl.label + '".'
                          : 'Schakel deze schijnveiligheid UIT: "' + ctrl.label + '" (NCSC / valse zekerheid!).',
                        task.ruleRef
                      );
                      return;
                    }
                  }
                }

                var cf = task.completionFeedback || {};
                completeTask(
                  taskIdx,
                  cf.title || dc.feedbackTitle || 'Goed gedaan!',
                  cf.explanation || dc.feedback
                );
              });
            })(dBtns[dbi]);
          }
        }
      };
    }

    /* ----------------------------------------------------------------------
     * Station Renderer 3: dm_triage (Geldezels, Nepvacatures, Crypto, Coaching)
     * ---------------------------------------------------------------------- */
    function renderDmTriage(task, ts, taskIdx) {
      var cases = Array.isArray(task.cases) ? task.cases : [];
      var activeCase = cases[ts.activeCaseIdx] || cases[0];
      var cState = ts.caseStates[activeCase.id];
      var flags = Array.isArray(activeCase.flags) ? activeCase.flags : [];
      var minFlags = typeof activeCase.minFlags === 'number' ? activeCase.minFlags : flags.length;
      var flaggedCount = Object.keys(cState.flagged).length;
      var widget = activeCase.checkWidget || null;
      var actions = Array.isArray(activeCase.actions) ? activeCase.actions : [];

      var caseTabsHtml = '';
      if (cases.length > 1) {
        caseTabsHtml = '<div class="w3-subtab-bar" role="tablist" aria-label="Berichten in inbox">';
        for (var ci = 0; ci < cases.length; ci++) {
          var cs = ts.caseStates[cases[ci].id];
          var sel = ci === ts.activeCaseIdx;
          caseTabsHtml +=
            '<button type="button" role="tab" class="w3-subtab-btn' + (cs.resolved ? ' w3-subtab-btn--solved' : '') + '" data-dm-tab="' + ci + '" aria-selected="' + (sel ? 'true' : 'false') + '">' +
              (cs.resolved ? iconHtml(core, 'check', 15) : '') +
              '<span>' + esc(cases[ci].tabLabel || ('Bericht ' + (ci + 1))) + (cs.resolved ? ' (Klaar)' : '') + '</span>' +
            '</button>';
        }
        caseTabsHtml += '</div>';
      }

      var flagsHtml = '<div class="w3-clue-list">';
      for (var fi = 0; fi < flags.length; fi++) {
        var fl = flags[fi];
        var isFlagged = Boolean(cState.flagged[fl.id]);
        flagsHtml +=
          '<button type="button" class="w3-clue-btn" data-dm-flag="' + esc(fl.id) + '" aria-pressed="' + (isFlagged ? 'true' : 'false') + '">' +
            '<span class="w3-clue-meta">' +
              '<span>' + iconHtml(core, isFlagged ? 'warning' : 'search', 15) + ' ' +
              (isFlagged ? esc(fl.tag) : (isN1 ? 'Tik op de rode vlag' : 'Tik om dit signaal te markeren')) +
              '</span>' +
            '</span>' +
            '<span>' + esc(fl.text) + '</span>' +
            (isFlagged ? '<span class="w3-clue-finding">' + esc(fl.explanation) + '</span>' : '') +
          '</button>';
      }
      flagsHtml += '</div>';

      var msgBody =
        '<div class="w3-dm-card">' +
          '<div class="w3-dm-meta">' +
            '<span class="w3-dm-sender">' + esc(activeCase.sender) + '</span>' +
            '<span class="w3-dm-subject">' + esc(activeCase.subject) + '</span>' +
          '</div>' +
          flagsHtml +
        '</div>';

      var framedMsg = '';
      if (activeCase.device === 'laptop' && core.SVGScenes && typeof core.SVGScenes.wrapLaptopFrame === 'function') {
        framedMsg = core.SVGScenes.wrapLaptopFrame({
          mode: 'email',
          title: activeCase.platform || 'Postvak IN',
          url: activeCase.sender || '',
          isHttps: true,
          showSecurityWarning: true,
          contentHtml: '<div class="w3-shop-body">' + msgBody + '</div>',
          screenLabel: activeCase.subject
        });
      } else if (core.SVGScenes && typeof core.SVGScenes.wrapSmartphoneFrame === 'function') {
        framedMsg = '<div class="w3-phone-wrap">' + core.SVGScenes.wrapSmartphoneFrame({
          carrier: 'KPN 5G',
          time: '15:24',
          battery: '79%',
          appTitle: activeCase.platform || 'Berichten',
          appSubtitle: activeCase.sender || '',
          appColor: activeCase.platformColor || '#1B1918',
          screenLabel: activeCase.subject,
          contentHtml: msgBody
        }) + '</div>';
      } else {
        framedMsg = msgBody;
      }

      // Build Domain Check Widget (HALT Gevolgenmeter / AFM Guard / EBA / Coaching)
      var widgetResultHtml = '';
      if (widget && cState.checked) {
        var items = Array.isArray(widget.items) ? widget.items : [];
        if (widget.kind === 'halt_meter') {
          widgetResultHtml += '<div class="w3-halt-meter" data-dm-check-result>';
          widgetResultHtml += '<h4 class="w3-halt-title">' + iconHtml(core, 'alert', 18) + ' ' + esc(widget.title) + '</h4>';
          if (widget.summary) {
            widgetResultHtml += '<p class="w3-step-desc">' + esc(widget.summary) + '</p>';
          }
          for (var hi = 0; hi < items.length; hi++) {
            var it = items[hi];
            var sev = Math.max(20, Math.min(100, Number(it.severity) || 90));
            widgetResultHtml +=
              '<div class="w3-halt-row">' +
                '<div class="w3-halt-row__top"><span>' + esc(it.label) + '</span><span>HOOG RISICO</span></div>' +
                '<div class="w3-halt-track"><div class="w3-halt-fill" style="width:' + sev + '%"></div></div>' +
                '<div class="w3-halt-detail">' + esc(it.detail) + '</div>' +
              '</div>';
          }
          widgetResultHtml += '</div>';
        } else {
          var extraCls = widget.kind === 'coaching_guide' ? ' w3-widget-result--coach' : '';
          widgetResultHtml += '<div class="w3-widget-result' + extraCls + '" data-dm-check-result>';
          widgetResultHtml += '<strong>' + iconHtml(core, widget.kind === 'coaching_guide' ? 'shield' : 'info', 16) + ' ' + esc(widget.title) + '</strong>';
          if (widget.summary) {
            widgetResultHtml += '<p class="w3-step-desc">' + esc(widget.summary) + '</p>';
          }
          widgetResultHtml += '<ul class="w3-widget-list">';
          for (var wi = 0; wi < items.length; wi++) {
            widgetResultHtml += '<li><strong>' + esc(items[wi].label) + ':</strong> ' + esc(items[wi].detail) + '</li>';
          }
          widgetResultHtml += '</ul></div>';
        }
      }

      var actionBtnsHtml = '<div class="w3-action-stack">';
      for (var ai = 0; ai < actions.length; ai++) {
        var ac = actions[ai];
        actionBtnsHtml +=
          '<button type="button" class="btn ' + (ac.isSafe ? 'btn-success' : 'btn-danger') + '" data-dm-action="' + esc(ac.id) + '"' + (cState.resolved ? ' disabled' : '') + '>' +
            iconHtml(core, ac.isSafe ? 'shield' : 'danger', 16) +
            '<span>' + esc(ac.label) + '</span>' +
          '</button>';
      }
      actionBtnsHtml += '</div>';

      var rightHtml =
        '<div class="w3-panel-stack">' +
          (widget
            ? '<section class="w3-step-card' + (cState.checked ? ' w3-step-card--done' : '') + '">' +
                '<div class="w3-step-head">' +
                  '<h3 class="w3-step-title">Stap 1: ' + (isN1 ? 'Doe de HALT-check' : 'Controle & Context') + '</h3>' +
                  '<span class="w3-step-badge' + (flaggedCount >= minFlags ? ' w3-step-badge--ok' : '') + '">Signalen: ' + formatProgressRatio(flaggedCount, flags.length, minFlags, isN1) + '</span>' +
                '</div>' +
                '<button type="button" class="btn btn-info" data-dm-check-btn aria-pressed="' + (cState.checked ? 'true' : 'false') + '">' +
                  iconHtml(core, cState.checked ? 'check' : 'search', 16) +
                  '<span>' + esc(widget.buttonLabel) + '</span>' +
                '</button>' +
                widgetResultHtml +
              '</section>'
            : '') +
          '<section class="w3-step-card' + (cState.resolved ? ' w3-step-card--done' : '') + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 2: ' + (isN1 ? 'Kies wat je doet' : 'Kies de juiste reactie') + '</h3>' +
              (cState.resolved ? '<span class="w3-step-badge w3-step-badge--ok">' + iconHtml(core, 'check', 14) + ' Afgehandeld</span>' : '') +
            '</div>' +
            actionBtnsHtml +
          '</section>' +
        '</div>';

      return {
        leftHtml: '<div class="w3-panel-stack">' + caseTabsHtml + framedMsg + '</div>',
        rightHtml: rightHtml,
        bind: function (container) {
          var tabsEls = container.querySelectorAll('[data-dm-tab]');
          for (var ti = 0; ti < tabsEls.length; ti++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                ts.activeCaseIdx = Number(btn.getAttribute('data-dm-tab')) || 0;
                core.SoundFX.play('click');
                renderStage();
              });
            })(tabsEls[ti]);
          }

          var fBtns = container.querySelectorAll('[data-dm-flag]');
          for (var fbi = 0; fbi < fBtns.length; fbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-dm-flag');
                var flObj = null;
                for (var x = 0; x < flags.length; x++) {
                  if (flags[x].id === id) { flObj = flags[x]; break; }
                }
                if (!flObj) return;
                cState.flagged[id] = true;
                core.SoundFX.play('inspect');
                core.HUD.setFeedback('warning', flObj.tag, flObj.explanation, task.ruleRef || '');
                renderStage();
              });
            })(fBtns[fbi]);
          }

          var chkBtn = container.querySelector('[data-dm-check-btn]');
          if (chkBtn && widget) {
            chkBtn.addEventListener('click', function () {
              cState.checked = true;
              core.SoundFX.play('inspect');
              core.HUD.setFeedback('info', widget.title, widget.summary || '', task.ruleRef || '');
              renderStage();
            });
          }

          var acBtns = container.querySelectorAll('[data-dm-action]');
          for (var abi = 0; abi < acBtns.length; abi++) {
            (function (btn) {
              btn.addEventListener('click', function (ev) {
                if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
                  return;
                }
                if (ev.detail <= 1) {
                  state.lastAutoAdvanceTs = 0;
                }
                if (cState.resolved) return;
                var id = btn.getAttribute('data-dm-action');
                var ac = null;
                for (var x = 0; x < actions.length; x++) {
                  if (actions[x].id === id) { ac = actions[x]; break; }
                }
                if (!ac) return;

                if (!ac.isSafe) {
                  applyPenalty(
                    taskIdx,
                    CRITICAL_PENALTY,
                    'danger',
                    ac.feedbackTitle || (isN1 ? 'Niet doen!' : 'Onveilige actie!'),
                    ac.feedback,
                    task.ruleRef
                  );
                  return;
                }

                var curFlags = Object.keys(cState.flagged).length;
                if (curFlags < minFlags) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    isN1 ? 'Tik eerst op de rode vlaggen!' : 'Markeer eerst alle rode vlaggen!',
                    isN1
                      ? 'Tik links eerst op minstens ' + minFlags + ' rode vlaggen.'
                      : 'Je hebt ' + curFlags + ' van de ' + minFlags + ' vereiste signalen links aangeklikt.',
                    task.ruleRef
                  );
                  return;
                }

                if (widget && !cState.checked) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    isN1 ? 'Open eerst de HALT-check!' : 'Voer eerst de controle uit!',
                    isN1
                      ? 'Druk eerst op de blauwe knop voor de HALT-check.'
                      : 'Klik eerst op "' + widget.buttonLabel + '" voordat je dit bericht afhandelt.',
                    task.ruleRef
                  );
                  return;
                }

                cState.resolved = true;

                // Check if another unresolved DM case remains in this station
                var nextUnresolved = -1;
                for (var n = 0; n < cases.length; n++) {
                  if (!ts.caseStates[cases[n].id].resolved) {
                    nextUnresolved = n;
                    break;
                  }
                }

                if (nextUnresolved !== -1) {
                  ts.activeCaseIdx = nextUnresolved;
                  state.lastAutoAdvanceTs = Date.now();
                  core.SoundFX.play('success');
                  core.HUD.setFeedback(
                    'success',
                    ac.feedbackTitle || 'Bericht afgehandeld!',
                    ac.feedback + ' Behandel nu ook het volgende bericht in deze inbox.',
                    task.ruleRef || ''
                  );
                  renderStage('[data-dm-tab="' + nextUnresolved + '"]', ['[data-dm-flag]:not(:disabled)']);
                } else {
                  var cf = task.completionFeedback || {};
                  completeTask(
                    taskIdx,
                    cf.title || ac.feedbackTitle || 'Goed gedaan!',
                    cf.explanation || ac.feedback
                  );
                }
              });
            })(acBtns[abi]);
          }
        }
      };
    }

    /* ----------------------------------------------------------------------
     * Station Renderer 4: address_poisoning (N3 & N4 Dual Hex + IBAN)
     * ---------------------------------------------------------------------- */
    function renderCharDiffHtml(trustedStr, pastedStr) {
      var len = Math.max(trustedStr.length, pastedStr.length);
      var out = '';
      for (var i = 0; i < len; i++) {
        var tc = trustedStr.charAt(i);
        var pc = pastedStr.charAt(i);
        if (tc === pc) {
          out += '<span class="w3-char-ok">' + esc(pc) + '</span>';
        } else {
          out += '<span class="w3-char-diff">' + esc(pc || '·') + '</span>';
        }
      }
      return out;
    }

    function renderAddressPoisoning(task, ts, taskIdx) {
      var cases = Array.isArray(task.cases) ? task.cases : [];
      var activeCase = cases[ts.activeCaseIdx] || cases[0];
      var cState = ts.caseStates[activeCase.id];
      var trustedSegs = activeCase.trustedSegments || [];
      var pastedSegs = activeCase.pastedSegments || [];
      var mismatched = activeCase.mismatchedIndices || [];
      var foundCount = Object.keys(cState.foundIndices).length;

      var caseTabsHtml = '';
      if (cases.length > 1) {
        caseTabsHtml = '<div class="w3-subtab-bar" role="tablist" aria-label="Betalingsdossiers">';
        for (var ci = 0; ci < cases.length; ci++) {
          var cs = ts.caseStates[cases[ci].id];
          var sel = ci === ts.activeCaseIdx;
          caseTabsHtml +=
            '<button type="button" role="tab" class="w3-subtab-btn' + (cs.resolved ? ' w3-subtab-btn--solved' : '') + '" data-poison-tab="' + ci + '" aria-selected="' + (sel ? 'true' : 'false') + '">' +
              (cs.resolved ? iconHtml(core, 'check', 15) : '') +
              '<span>' + esc(cases[ci].tabLabel || ('Casus ' + (ci + 1))) + (cs.resolved ? ' (Klaar)' : '') + '</span>' +
            '</button>';
        }
        caseTabsHtml += '</div>';
      }

      var trustedRowHtml = '<div class="w3-hex-row">';
      for (var t = 0; t < trustedSegs.length; t++) {
        trustedRowHtml += '<span class="w3-trusted-seg" data-trusted-seg="' + t + '">' + esc(trustedSegs[t]) + '</span>';
      }
      trustedRowHtml += '</div>';

      var pastedRowHtml = '<div class="w3-hex-row">';
      for (var p = 0; p < pastedSegs.length; p++) {
        var found = Boolean(cState.foundIndices[p]);
        pastedRowHtml +=
          '<button type="button" class="w3-hex-btn" data-hex-seg="' + p + '" aria-pressed="' + (found ? 'true' : 'false') + '">' +
            (found ? iconHtml(core, 'danger', 14) : '') +
            '<span>' + esc(pastedSegs[p]) + '</span>' +
          '</button>';
      }
      pastedRowHtml += '</div>';

      var diffHtml = '<div class="w3-diff-log" data-diff-log>';
      if (foundCount === 0) {
        diffHtml += '<span>' + esc(activeCase.contextNote || 'Klik op de exacte afwijkende middenblokken hierboven.') + '</span>';
      } else {
        for (var d = 0; d < mismatched.length; d++) {
          var idx = mismatched[d];
          if (cState.foundIndices[idx]) {
            diffHtml +=
              '<div class="w3-diff-row">' +
                '<strong>Blok ' + (idx + 1) + ':</strong>' +
                '<span>Echt: <span class="w3-char-ok">' + esc(trustedSegs[idx]) + '</span></span>' +
                '<span>→ Vervalst: ' + renderCharDiffHtml(trustedSegs[idx], pastedSegs[idx]) + '</span>' +
              '</div>';
          }
        }
      }
      diffHtml += '</div>';

      var boardHtml =
        '<div class="w3-address-board">' +
          '<div class="w3-tx-header">' +
            '<span class="w3-tx-title">' + esc(activeCase.label) + ' • ' + esc(activeCase.recipient) + '</span>' +
            '<span class="w3-tx-amount">' + esc(activeCase.amount) + '</span>' +
          '</div>' +
          '<div class="w3-dust-alert">' + iconHtml(core, 'warning', 15) + ' ' + esc(activeCase.dustNote) + '</div>' +
          '<div class="w3-seg-group">' +
            '<span class="w3-seg-label">1. Vertrouwd adresboek (Geverifieerd register)</span>' +
            trustedRowHtml +
          '</div>' +
          '<div class="w3-seg-group">' +
            '<span class="w3-seg-label">2. Gekopieerd uit historie / mail (Klik de afwijkende middenblokken!)</span>' +
            pastedRowHtml +
          '</div>' +
          diffHtml +
        '</div>';

      var laptopHtml = (core.SVGScenes && typeof core.SVGScenes.wrapLaptopFrame === 'function')
        ? core.SVGScenes.wrapLaptopFrame({
            mode: 'terminal',
            title: 'Address Poisoning & IBAN Forensic Comparator',
            url: 'wallet-audit://interne-verificatie/' + activeCase.id,
            isHttps: true,
            showSecurityWarning: false,
            toolbarHtml: caseTabsHtml,
            contentHtml: boardHtml,
            screenLabel: activeCase.label
          })
        : (caseTabsHtml + boardHtml);

      var rightHtml =
        '<div class="w3-panel-stack">' +
          '<section class="w3-step-card' + (cState.resolved ? ' w3-step-card--done' : '') + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Audit-status</h3>' +
              '<span class="w3-step-badge' + (foundCount === mismatched.length ? ' w3-step-badge--ok' : ' w3-step-badge--warn') + '">Middenblokken: ' + foundCount + '/' + mismatched.length + '</span>' +
            '</div>' +
            '<p class="w3-step-desc">Vergelijk elk blok van het gekopieerde adres met het vertrouwde register. Klik precies de afwijkende middenblokken aan voordat je de transactie blokkeert.</p>' +
            '<div class="w3-action-stack">' +
              '<button type="button" class="btn btn-success" data-poison-action="block_restore"' + (cState.resolved ? ' disabled' : '') + '>' +
                iconHtml(core, 'shield', 16) +
                '<span>' + esc(task.safeActionLabel || 'Blokkeer transactie & herstel vertrouwd adres') + '</span>' +
              '</button>' +
              '<button type="button" class="btn btn-danger" data-poison-action="sign"' + (cState.resolved ? ' disabled' : '') + '>' +
                iconHtml(core, 'danger', 16) +
                '<span>' + esc(task.unsafeActionLabel || 'Transactie direct ondertekenen & versturen') + '</span>' +
              '</button>' +
            '</div>' +
          '</section>' +
        '</div>';

      return {
        leftHtml: laptopHtml,
        rightHtml: rightHtml,
        bind: function (container) {
          var tabBtns = container.querySelectorAll('[data-poison-tab]');
          for (var ti = 0; ti < tabBtns.length; ti++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                ts.activeCaseIdx = Number(btn.getAttribute('data-poison-tab')) || 0;
                core.SoundFX.play('click');
                renderStage();
              });
            })(tabBtns[ti]);
          }

          var segBtns = container.querySelectorAll('[data-hex-seg]');
          for (var si = 0; si < segBtns.length; si++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (cState.resolved) return;
                var segIdx = Number(btn.getAttribute('data-hex-seg'));
                if (mismatched.indexOf(segIdx) !== -1) {
                  cState.foundIndices[segIdx] = true;
                  core.SoundFX.play('inspect');
                  core.HUD.setFeedback(
                    'warning',
                    'Afwijkend middenblok ' + (segIdx + 1) + ' ontmaskerd!',
                    'Echt: ' + trustedSegs[segIdx] + ' ≠ Vervalst: ' + pastedSegs[segIdx] + '. Controleer of er nog meer middenblokken afwijken.',
                    task.ruleRef || ''
                  );
                  renderStage();
                } else {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    'Dit blok komt exact overeen!',
                    'Bij address poisoning (EBA) maken aanvallers begin- en eindtekens opzettelijk identiek (' + pastedSegs[segIdx] + '). Zoek het verschil in de middelste blokken!',
                    task.ruleRef
                  );
                }
              });
            })(segBtns[si]);
          }

          var signBtn = container.querySelector('[data-poison-action="sign"]');
          if (signBtn) {
            signBtn.addEventListener('click', function (ev) {
              if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
                return;
              }
              if (ev.detail <= 1) {
                state.lastAutoAdvanceTs = 0;
              }
              if (cState.resolved) return;
              applyPenalty(
                taskIdx,
                CRITICAL_PENALTY,
                'danger',
                'Kritieke fout! Betaling naar vergiftigd adres gestuurd.',
                'Crypto-transacties en snelle overboekingen zijn vrijwel onomkeerbaar. Kopieer nooit blind adressen uit je historie zonder de midden-tekens te controleren!',
                task.ruleRef
              );
            });
          }

          var blockBtn = container.querySelector('[data-poison-action="block_restore"]');
          if (blockBtn) {
            blockBtn.addEventListener('click', function (ev) {
              if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
                return;
              }
              if (ev.detail <= 1) {
                state.lastAutoAdvanceTs = 0;
              }
              if (cState.resolved) return;
              var curFound = Object.keys(cState.foundIndices).length;
              if (curFound < mismatched.length) {
                applyPenalty(
                  taskIdx,
                  MINOR_PENALTY,
                  'warning',
                  'Ontmasker eerst alle afwijkende middenblokken!',
                  'Je hebt ' + curFound + ' van de ' + mismatched.length + ' gemanipuleerde middenblokken in dit adres aangeklikt.',
                  task.ruleRef
                );
                return;
              }

              cState.resolved = true;
              var nextUnresolved = -1;
              for (var n = 0; n < cases.length; n++) {
                if (!ts.caseStates[cases[n].id].resolved) {
                  nextUnresolved = n;
                  break;
                }
              }

              if (nextUnresolved !== -1) {
                ts.activeCaseIdx = nextUnresolved;
                state.lastAutoAdvanceTs = Date.now();
                core.SoundFX.play('success');
                core.HUD.setFeedback(
                  'success',
                  'Vergiftigd adres geblokkeerd!',
                  'Ga nu verder met de volgende controle (' + cases[nextUnresolved].tabLabel + ').',
                  task.ruleRef || ''
                );
                renderStage('[data-poison-tab="' + nextUnresolved + '"]', ['[data-hex-seg]:not(:disabled)']);
              } else {
                var cf = task.completionFeedback || {};
                completeTask(
                  taskIdx,
                  cf.title || 'Alle manipulaties ontmaskerd!',
                  cf.explanation || 'Je voorkwam verlies door de middelste tekens te verifiëren.'
                );
              }
            });
          }
        }
      };
    }

    /* ----------------------------------------------------------------------
     * Station Renderer 5: deepfake_cfo (N4 Arup 2024 $25M CFO Deepfake)
     * ---------------------------------------------------------------------- */
    function renderDeepfakeCfo(task, ts, taskIdx) {
      var callCtx = task.callContext || {};
      var anomalies = Array.isArray(task.anomalies) ? task.anomalies : [];
      var challenge = task.liveChallenge || null;
      var oobOpts = Array.isArray(task.oobOptions) ? task.oobOptions : [];
      var policies = Array.isArray(task.policyToggles) ? task.policyToggles : [];
      var foundAnomCount = Object.keys(ts.inspectedAnomalies).length;

      var anomBtnsHtml = '<div class="w3-clue-list">';
      for (var i = 0; i < anomalies.length; i++) {
        var an = anomalies[i];
        var pressed = Boolean(ts.inspectedAnomalies[an.id]);
        anomBtnsHtml +=
          '<button type="button" class="w3-clue-btn" data-cfo-anomaly="' + esc(an.id) + '" aria-pressed="' + (pressed ? 'true' : 'false') + '">' +
            '<span class="w3-clue-meta">' +
              '<span>' + iconHtml(core, pressed ? 'warning' : 'eye', 15) + ' ' + esc(an.label) + '</span>' +
              '<span>' + (pressed ? esc(an.flagRef) : 'Inspecteer signaal') + '</span>' +
            '</span>' +
            (pressed ? '<span class="w3-clue-finding">' + esc(an.explanation) + '</span>' : '') +
          '</button>';
      }
      anomBtnsHtml += '</div>';

      var challengeHtml = '';
      if (challenge) {
        challengeHtml =
          '<button type="button" class="btn btn-warning" data-cfo-challenge aria-pressed="' + (ts.challengeDone ? 'true' : 'false') + '">' +
            iconHtml(core, ts.challengeDone ? 'check' : 'alert', 16) +
            '<span>' + esc(challenge.buttonLabel) + '</span>' +
          '</button>' +
          (ts.challengeDone
            ? '<div class="w3-challenge-result" data-cfo-challenge-result><strong>' + esc(challenge.resultTitle) + '</strong><br>' + esc(challenge.resultText) + '</div>'
            : '');
      }

      var videoInnerHtml =
        '<div class="w3-video-shell">' +
          '<div class="w3-video-svg-wrap">' +
            buildDeepfakeVideoGridSVG(callCtx, foundAnomCount, ts.challengeDone, ts.callRejected) +
          '</div>' +
          '<div class="w3-waveform-card">' +
            '<div class="w3-waveform-head">' +
              '<span class="w3-waveform-status' + (ts.callRejected ? ' w3-waveform-status--safe' : '') + '">' +
                iconHtml(core, ts.callRejected ? 'check' : 'alert', 15) +
                '<span>' + (ts.callRejected ? 'Videocall beëindigd — telemetrie gelogd' : 'Audio vs Lip-Sync Telemetrie (+180 ms drift)') + '</span>' +
              '</span>' +
              '<span>Arup 2024 ($25M) patroon</span>' +
            '</div>' +
            '<canvas class="w3-waveform-canvas w3-waveform-canvas--tall" data-waveform-canvas width="440" height="96" role="img" aria-label="Dual-trace audio en lip-sync telemetriegrafiek van de CFO-videocall"></canvas>' +
            '<button type="button" class="btn w3-audio-btn" data-btn-play-audio>' +
              iconHtml(core, 'speaker', 16) +
              '<span>Speel telemetrie-alarmsignaal af (Web Audio)</span>' +
            '</button>' +
          '</div>' +
          (callCtx.emailQuote
            ? '<div class="w3-email-excerpt"><strong>Mail vooraf:</strong> ' + esc(callCtx.emailQuote) +
              (callCtx.requestedAmount ? ' • Bedrag: <strong>' + esc(callCtx.requestedAmount) + '</strong>' : '') +
              ' • Doel-IBAN: <code>' + esc(callCtx.targetIban || '') + '</code></div>'
            : '') +
          anomBtnsHtml +
          challengeHtml +
        '</div>';

      var laptopHtml = (core.SVGScenes && typeof core.SVGScenes.wrapLaptopFrame === 'function')
        ? core.SVGScenes.wrapLaptopFrame({
            mode: 'browser',
            title: callCtx.meetingTitle || 'Directie VideoCall',
            url: 'https://meet-horizon-secure.example/room/cfo-spoed',
            isHttps: true,
            showSecurityWarning: !ts.callRejected,
            contentHtml: videoInnerHtml,
            screenLabel: task.title
          })
        : videoInnerHtml;

      // Right Pane: Step 1 Reject/Approve, Step 2 Out-of-Band Callback, Step 3 4-Eyes Policy Switchboard
      var oobHtml = '<div class="w3-action-stack">';
      for (var oi = 0; oi < oobOpts.length; oi++) {
        var op = oobOpts[oi];
        oobHtml +=
          '<button type="button" class="btn btn-secondary" data-oob-channel="' + esc(op.id) + '"' + (ts.oobVerified ? ' disabled' : '') + '>' +
            iconHtml(core, 'phone', 16) +
            '<span>' + esc(op.label) + '</span>' +
          '</button>';
      }
      oobHtml += '</div>';

      var swHtml = '<div class="w3-switch-list">';
      for (var pi = 0; pi < policies.length; pi++) {
        var pol = policies[pi];
        var checked = Boolean(ts.policyState[pol.id]);
        swHtml +=
          '<button type="button" role="switch" aria-checked="' + (checked ? 'true' : 'false') + '" class="w3-switch" data-policy-toggle="' + esc(pol.id) + '"' + (ts.completed ? ' disabled' : '') + '>' +
            '<span>' + esc(pol.label) + '</span>' +
            '<span class="w3-switch-pill">' + (checked ? 'AAN' : 'UIT') + '</span>' +
          '</button>';
      }
      swHtml += '</div>';

      var rightHtml =
        '<div class="w3-panel-stack">' +
          '<section class="w3-step-card' + (ts.callRejected ? ' w3-step-card--done' : '') + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 1: Call bevriezen & inspecteren</h3>' +
              '<span class="w3-step-badge' + (foundAnomCount === anomalies.length && ts.challengeDone ? ' w3-step-badge--ok' : '') + '">Forensics: ' + foundAnomCount + '/' + anomalies.length + '</span>' +
            '</div>' +
            '<div class="w3-action-stack">' +
              '<button type="button" class="btn btn-success" data-cfo-action="reject_call"' + (ts.callRejected ? ' disabled' : '') + '>' +
                iconHtml(core, 'phone', 16) +
                '<span>Videocall beëindigen & €385.000 overboeking bevriezen</span>' +
              '</button>' +
              '<button type="button" class="btn btn-danger" data-cfo-action="approve_transfer"' + (ts.completed ? ' disabled' : '') + '>' +
                iconHtml(core, 'danger', 16) +
                '<span>€385.000 spoedbetaling direct vrijgeven (geheim)</span>' +
              '</button>' +
            '</div>' +
          '</section>' +
          '<section class="w3-step-card' + (ts.oobVerified ? ' w3-step-card--done' : (!ts.callRejected ? ' w3-step-card--locked' : '')) + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 2: Out-of-band verificatie</h3>' +
              (ts.oobVerified ? '<span class="w3-step-badge w3-step-badge--ok">' + iconHtml(core, 'check', 14) + ' Geverifieerd</span>' : '<span class="w3-step-badge">Kies kanaal</span>') +
            '</div>' +
            oobHtml +
          '</section>' +
          '<section class="w3-step-card' + (ts.completed ? ' w3-step-card--done' : (!ts.oobVerified ? ' w3-step-card--locked' : '')) + '">' +
            '<div class="w3-step-head">' +
              '<h3 class="w3-step-title">Stap 3: 4-Ogen Betaalcontrole-Protocol</h3>' +
              (ts.completed ? '<span class="w3-step-badge w3-step-badge--ok">' + iconHtml(core, 'check', 14) + ' Actief</span>' : '<span class="w3-step-badge">Switchboard</span>') +
            '</div>' +
            '<p class="w3-step-desc">Activeer de vereiste verdedigingsregels en laat de onveilige uitzondering UIT.</p>' +
            swHtml +
            '<button type="button" class="btn btn-primary" data-cfo-action="activate_protocol"' + (ts.completed ? ' disabled' : '') + '>' +
              iconHtml(core, 'shield', 16) +
              '<span>4-Ogenprotocol activeren & incident escaleren</span>' +
            '</button>' +
          '</section>' +
        '</div>';

      return {
        leftHtml: laptopHtml,
        rightHtml: rightHtml,
        bind: function (container) {
          var canvas = container.querySelector('[data-waveform-canvas]');
          if (canvas) {
            startWaveformVisualizer(canvas, {
              mode: 'cfo_lipsync',
              disconnected: ts.callRejected,
              verified: ts.oobVerified
            });
          }

          var audioBtn = container.querySelector('[data-btn-play-audio]');
          if (audioBtn) {
            audioBtn.addEventListener('click', function () {
              core.SoundFX.play('alert');
              core.HUD.setFeedback(
                'warning',
                'Telemetrie-alert: +180 ms lip-sync drift',
                'De gesynthetiseerde audio loopt zichtbaar achter op de videostream.',
                task.ruleRef || ''
              );
            });
          }

          var anBtns = container.querySelectorAll('[data-cfo-anomaly]');
          for (var ai = 0; ai < anBtns.length; ai++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                var id = btn.getAttribute('data-cfo-anomaly');
                var anObj = null;
                for (var x = 0; x < anomalies.length; x++) {
                  if (anomalies[x].id === id) { anObj = anomalies[x]; break; }
                }
                if (!anObj) return;
                ts.inspectedAnomalies[id] = true;
                core.SoundFX.play('inspect');
                core.HUD.setFeedback('warning', anObj.flagRef + ': ' + anObj.label, anObj.explanation, task.ruleRef || '');
                renderStage();
              });
            })(anBtns[ai]);
          }

          var chalBtn = container.querySelector('[data-cfo-challenge]');
          if (chalBtn && challenge) {
            chalBtn.addEventListener('click', function () {
              ts.challengeDone = true;
              core.SoundFX.play('alert');
              core.HUD.setFeedback('danger', challenge.resultTitle, challenge.resultText, task.ruleRef || '');
              renderStage();
            });
          }

          var rejBtn = container.querySelector('[data-cfo-action="reject_call"]');
          if (rejBtn) {
            rejBtn.addEventListener('click', function () {
              if (ts.callRejected) return;
              ts.callRejected = true;
              core.SoundFX.play('click');
              core.HUD.setFeedback(
                'info',
                'Videocall beëindigd en overboeking bevroren!',
                'Kies nu in Stap 2 het juiste out-of-band terugbelkanaal.',
                task.ruleRef || ''
              );
              renderStage('[data-oob-channel]:not(:disabled)');
            });
          }

          var appBtn = container.querySelector('[data-cfo-action="approve_transfer"]');
          if (appBtn) {
            appBtn.addEventListener('click', function () {
              if (ts.completed) return;
              applyPenalty(
                taskIdx,
                CRITICAL_PENALTY,
                'danger',
                'Kritieke fout! €385.000 naar deepfake-criminelen vrijgegeven.',
                'Net als bij Arup (2024, $25 miljoen) en Pathé (2018, €19,2 miljoen) is live beeld/stem nooit genoeg voor vrijgave zonder out-of-band 4-ogenverificatie!',
                task.ruleRef
              );
            });
          }

          var oobBtns = container.querySelectorAll('[data-oob-channel]');
          for (var obi = 0; obi < oobBtns.length; obi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (ts.oobVerified) return;
                var id = btn.getAttribute('data-oob-channel');
                var op = null;
                for (var x = 0; x < oobOpts.length; x++) {
                  if (oobOpts[x].id === id) { op = oobOpts[x]; break; }
                }
                if (!op) return;

                if (!ts.callRejected) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    'Beëindig eerst de verdachte videocall!',
                    'Klik in Stap 1 eerst op "Videocall beëindigen & €385.000 overboeking bevriezen" voordat je out-of-band terugbelt.',
                    task.ruleRef
                  );
                  return;
                }

                if (!op.isCorrect) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    'Onbetrouwbaar verificatiekanaal!',
                    op.feedback,
                    task.ruleRef
                  );
                  return;
                }

                ts.oobVerified = true;
                core.SoundFX.play('ring');
                core.HUD.setFeedback('success', 'Out-of-band CFO-verificatie geslaagd!', op.feedback, task.ruleRef || '');
                renderStage('[data-policy-toggle]:not(:disabled)');
              });
            })(oobBtns[obi]);
          }

          var polBtns = container.querySelectorAll('[data-policy-toggle]');
          for (var pbi = 0; pbi < polBtns.length; pbi++) {
            (function (btn) {
              btn.addEventListener('click', function () {
                if (ts.completed) return;
                var id = btn.getAttribute('data-policy-toggle');
                ts.policyState[id] = !ts.policyState[id];
                core.SoundFX.play('click');
                renderStage();
              });
            })(polBtns[pbi]);
          }

          var actBtn = container.querySelector('[data-cfo-action="activate_protocol"]');
          if (actBtn) {
            actBtn.addEventListener('click', function () {
              if (ts.completed) return;

              var curAnom = Object.keys(ts.inspectedAnomalies).length;
              if (curAnom < anomalies.length) {
                applyPenalty(
                  taskIdx,
                  MINOR_PENALTY,
                  'warning',
                  'Inspecteer eerst alle 3 deepfake-signalen!',
                  'Je hebt ' + curAnom + ' van de ' + anomalies.length + ' forensische signalen links aangeklikt.',
                  task.ruleRef
                );
                return;
              }
              if (challenge && !ts.challengeDone) {
                applyPenalty(
                  taskIdx,
                  MINOR_PENALTY,
                  'warning',
                  'Voer eerst de live verificatietest uit!',
                  'Klik links op de gele knop om de live hand-voor-gezicht & projectcode-test uit te voeren.',
                  task.ruleRef
                );
                return;
              }
              if (!ts.callRejected) {
                applyPenalty(
                  taskIdx,
                  MINOR_PENALTY,
                  'warning',
                  'Beëindig eerst de videocall in Stap 1!',
                  'Bevries de overboeking en sluit de deepfake-videocall af voordat je het protocol activeert.',
                  task.ruleRef
                );
                return;
              }
              if (!ts.oobVerified) {
                applyPenalty(
                  taskIdx,
                  MINOR_PENALTY,
                  'warning',
                  'Voer eerst de out-of-band callback in Stap 2 uit!',
                  'Bel de echte CFO eerst terug via het vaste nummer uit het interne bedrijfsregister.',
                  task.ruleRef
                );
                return;
              }
              for (var p = 0; p < policies.length; p++) {
                var pol = policies[p];
                if (Boolean(ts.policyState[pol.id]) !== Boolean(pol.shouldEnable)) {
                  applyPenalty(
                    taskIdx,
                    MINOR_PENALTY,
                    'warning',
                    'Onjuiste instelling in 4-ogen switchboard!',
                    pol.shouldEnable
                      ? 'Zet deze verplichte verdediging AAN: "' + pol.label + '".'
                      : 'Laat deze onveilige uitzondering UIT: "' + pol.label + '".',
                    task.ruleRef
                  );
                  return;
                }
              }

              var cf = task.completionFeedback || {};
              completeTask(
                taskIdx,
                cf.title || '4-Ogenprotocol geactiveerd!',
                cf.explanation || 'CFO-deepfake succesvol geblokkeerd.'
              );
            });
          }
        }
      };
    }

    /* ----------------------------------------------------------------------
     * Master Stage Renderer
     * ---------------------------------------------------------------------- */
    function renderStage(explicitFocusSelector, fallbackFocusSelectors) {
      var capturedFocus = captureFocusDescriptor(root);
      var shouldRestoreFocus = Boolean(explicitFocusSelector || capturedFocus);
      var focusTargetSelector = explicitFocusSelector || capturedFocus;

      stopAllAnimations();

      var taskIdx = state.activeIdx;
      var task = tasks[taskIdx];
      var ts = state.taskStates[taskIdx];
      if (!task || !ts) return;

      // 1. Station Navigation Checklist
      var navHtml = '<nav class="w3-station-nav" aria-label="Opdrachtstappen"><ol class="w3-station-list">';
      for (var i = 0; i < tasks.length; i++) {
        var tItem = tasks[i];
        var tState = state.taskStates[i];
        var stepState = tState.completed ? 'done' : (i === taskIdx ? 'active' : 'idle');
        navHtml +=
          '<li>' +
            '<button type="button" class="w3-station-tab" data-station-tab="' + i + '" data-step-state="' + stepState + '"' + (i === taskIdx ? ' aria-current="step"' : '') + '>' +
              '<span class="w3-station-num">' + (tState.completed ? '✓' : String(i + 1)) + '</span>' +
              '<span class="w3-station-tab-text">' + esc(tItem.shortLabel || tItem.title) + '</span>' +
            '</button>' +
          '</li>';
      }
      navHtml += '</ol></nav>';

      // 2. Station Intro + Optional Hint Bar (N1/N2 only)
      var hintHtml = '';
      if (hintsEnabled && task.hint) {
        var hintsRemaining = Math.max(0, maxHints - state.hintsUsed);
        var hintBtnLabel = ts.hintOpen
          ? 'Verberg hint'
          : (maxHints >= 90
              ? 'Toon hint'
              : (ts.hintUnlocked
                  ? 'Toon hint (al geopend)'
                  : 'Toon hint (' + hintsRemaining + ' over)'));
        hintHtml =
          '<div class="w3-hint-row">' +
            '<button type="button" class="btn btn-secondary" data-btn-hint data-hints-remaining="' + hintsRemaining + '" aria-expanded="' + (ts.hintOpen ? 'true' : 'false') + '">' +
              iconHtml(core, 'info', 16) +
              '<span>' + esc(hintBtnLabel) + '</span>' +
            '</button>' +
            '<div class="w3-hint-box" data-hint-box' + (ts.hintOpen ? '' : ' hidden') + '>' +
              '<strong>Hint:</strong> ' + esc(task.hint) +
            '</div>' +
          '</div>';
      }

      var ptsLabel = ts.completed
        ? ('Behaald: ' + ts.earned + ' / ' + (task.points || 25) + ' pt')
        : ((task.points || 25) + ' punten');

      var bannerHtml =
        '<div class="w3-station-banner">' +
          '<div class="w3-station-banner__top">' +
            '<span class="w3-station-kicker">' + iconHtml(core, 'shield', 16) + ' Opdracht ' + (taskIdx + 1) + ' van ' + tasks.length + '</span>' +
            '<span class="w3-points-pill' + (ts.completed ? ' w3-points-pill--done' : '') + '">' + esc(ptsLabel) + '</span>' +
          '</div>' +
          '<h2 class="w3-station-title">' + esc(task.title) + '</h2>' +
          '<p class="w3-station-instruction">' + esc(task.instruction) + '</p>' +
          hintHtml +
        '</div>';

      // 3. Dispatch to Specific Hands-On Station Renderer
      var rendered = null;
      if (task.type === 'phone_call_lab') {
        rendered = renderPhoneCallLab(task, ts, taskIdx);
      } else if (task.type === 'webshop_forensics') {
        rendered = renderWebshopForensics(task, ts, taskIdx);
      } else if (task.type === 'dm_triage') {
        rendered = renderDmTriage(task, ts, taskIdx);
      } else if (task.type === 'address_poisoning') {
        rendered = renderAddressPoisoning(task, ts, taskIdx);
      } else if (task.type === 'deepfake_cfo') {
        rendered = renderDeepfakeCfo(task, ts, taskIdx);
      }

      // 4. Completion Action Bar (Next Station or Jump to Certificate)
      var nextHtml = '';
      if (ts.completed) {
        var nextIdx = -1;
        for (var nx = 0; nx < tasks.length; nx++) {
          if (!state.taskStates[nx].completed) {
            nextIdx = nx;
            break;
          }
        }
        var nextLabel = nextIdx !== -1
          ? (isN1 ? 'Volgende opdracht →' : 'Naar opdracht ' + (nextIdx + 1) + ': ' + tasks[nextIdx].shortLabel + ' →')
          : (isN1 ? 'Bekijk je certificaat ↓' : 'Bekijk eindscore & certificaat ↓');

        nextHtml =
          '<div class="w3-next-card">' +
            '<div class="w3-next-summary">' +
              '<span class="w3-next-title">' + iconHtml(core, 'check', 18) + ' ' + (isN1 ? 'Opdracht klaar!' : 'Opdracht voltooid!') + '</span>' +
              '<span class="w3-next-meta">Score deze opdracht: ' + ts.earned + ' / ' + (task.points || 25) + ' pt</span>' +
            '</div>' +
            '<button type="button" class="btn btn-primary" data-btn-next-station data-next-idx="' + nextIdx + '">' +
              '<span>' + esc(nextLabel) + '</span>' +
            '</button>' +
          '</div>';
      }

      root.innerHTML =
        '<div class="w3-stage">' +
          navHtml +
          bannerHtml +
          '<div class="scene-workspace w3-workspace" data-station-container tabindex="-1" data-station-type="' + esc(task.type) + '" data-task-id="' + esc(task.id) + '">' +
            '<div class="scene-stage">' + (rendered ? rendered.leftHtml : '') + '</div>' +
            '<div class="scene-panel">' + (rendered ? rendered.rightHtml : '') + '</div>' +
          '</div>' +
          nextHtml +
        '</div>';

      // Bind Station Tabs
      var stationTabBtns = root.querySelectorAll('[data-station-tab]');
      for (var st = 0; st < stationTabBtns.length; st++) {
        (function (btn) {
          btn.addEventListener('click', function () {
            var targetIdx = Number(btn.getAttribute('data-station-tab'));
            if (targetIdx >= 0 && targetIdx < tasks.length && targetIdx !== state.activeIdx) {
              state.activeIdx = targetIdx;
              core.SoundFX.play('click');
              renderStage();
            }
          });
        })(stationTabBtns[st]);
      }

      // Bind Optional Hint Button (re-opening an already-unlocked station hint never burns extra budget)
      var hintBtn = root.querySelector('[data-btn-hint]');
      if (hintBtn) {
        hintBtn.addEventListener('click', function () {
          if (ts.hintOpen) {
            ts.hintOpen = false;
            core.SoundFX.play('click');
            renderStage();
            return;
          }
          if (ts.hintUnlocked) {
            ts.hintOpen = true;
            core.SoundFX.play('click');
            renderStage();
            return;
          }
          if (maxHints < 90 && state.hintsUsed >= maxHints) {
            core.SoundFX.play('error');
            core.HUD.setFeedback(
              'warning',
              'Geen hints meer over',
              'Je hebt alle ' + maxHints + ' hints voor dit niveau al gebruikt. Kijk goed naar de signalen links!',
              task.ruleRef || ''
            );
            return;
          }
          ts.hintOpen = true;
          ts.hintUnlocked = true;
          state.hintsUsed += 1;
          core.SoundFX.play('click');
          renderStage();
        });
      }

      // Bind Next Station Button
      var nextBtn = root.querySelector('[data-btn-next-station]');
      if (nextBtn) {
        nextBtn.addEventListener('click', function () {
          var target = Number(nextBtn.getAttribute('data-next-idx'));
          core.SoundFX.play('click');
          if (target >= 0 && target < tasks.length) {
            state.activeIdx = target;
            renderStage('[data-station-tab="' + target + '"]');
          } else if (certPanel && typeof certPanel.scrollIntoView === 'function') {
            certPanel.scrollIntoView({ behavior: isReducedMotion() ? 'auto' : 'smooth', block: 'start' });
          }
        });
      }

      // Bind Active Station Interactive Mechanics
      var stationContainer = root.querySelector('[data-station-container]');
      if (rendered && typeof rendered.bind === 'function' && stationContainer) {
        rendered.bind(stationContainer);
      }

      // Restore WCAG keyboard focus cleanly when interaction originated inside [data-game-root]
      if (shouldRestoreFocus) {
        restoreFocus(root, focusTargetSelector, fallbackFocusSelectors);
      }
    }

    // Initialize clean game session (NO redundant HUD.mount / SoundFX.play on load!)
    state = createInitialState();
    core.HUD.onReset(handleReset);
    core.HUD.setProgress(0, tasks.length);
    core.HUD.setScore(0);
    setInitialFeedback();
    renderStage();
  };
})();
