/* ==========================================================================
   ROC van Amsterdam — MBO College Westpoort | Week 2 Practical Game Engine
   Accounts, Wachtwoorden, 2FA & KopieID (Niveaus 1–4)
   Zero-CDN | Zero MCQ Radios | Live Canvas 2D + Interactive SVG Simulations
   ========================================================================== */
(function () {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';

  var LEAKED_PATTERNS = [
    'welkom2020',
    'welkom',
    'wachtwoord',
    'password',
    '123456',
    'qwerty',
    'admin',
    'zomer2025',
    'sanne2007',
    'stage2026',
    'p@s1!w0rd',
    'k@t12!',
    'geboortejaar',
    'mijnnaam'
  ];

  var QUOTE_PATTERNS = [
    'langzalzeleven',
    'tobeornottobe',
    'alleendjeszwemmen',
    'kortjakje'
  ];

  var KOPIEID_HOTSPOTS = [
    { key: 'photo', label: 'Pasfoto', x: 28, y: 92, w: 134, h: 168 },
    { key: 'holderName', label: 'Naam', x: 184, y: 92, w: 190, h: 48 },
    { key: 'docNumber', label: 'Documentnummer', x: 384, y: 92, w: 128, h: 48 },
    { key: 'bsn', label: 'BSN / Persoonsnummer', x: 184, y: 228, w: 328, h: 52 },
    { key: 'mrz', label: 'MRZ-strook onderaan', x: 24, y: 284, w: 492, h: 52 }
  ];

  function esc(val) {
    if (window.ROCvASVG && typeof window.ROCvASVG.escapeXML === 'function') {
      return window.ROCvASVG.escapeXML(val == null ? '' : String(val));
    }
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function svgIcon(name, size) {
    if (window.ROCvASVG && typeof window.ROCvASVG.icon === 'function') {
      return window.ROCvASVG.icon(name, { size: size || 18 });
    }
    return '';
  }

  function prefersReducedMotion() {
    return Boolean(
      window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function createSvgEl(tag, attrs) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i++) {
        el.setAttribute(keys[i], String(attrs[keys[i]]));
      }
    }
    return el;
  }

  function buildWatermarkText(purpose, date) {
    var p = String(purpose || '').trim();
    var d = String(date || '').trim();
    if (!p && !d) return '';
    var combined = p && d ? (p + ' - ' + d) : (p || d);
    if (combined.length > 44) {
      combined = combined.slice(0, 44).trim();
    }
    return combined;
  }

  /* ------------------------------------------------------------------------
     Deterministic Password Entropy & Crack-Time Evaluator
     ------------------------------------------------------------------------ */
  function analyzePassword(raw, task, level) {
    var str = String(raw || '');
    var len = str.length;
    var minChars = (task && task.minChars) || 18;
    var minWords = (task && task.minWords) || 3;

    if (len === 0) {
      return {
        empty: true,
        length: 0,
        bits: 0,
        segments: 0,
        tone: 'neutral',
        verdict: level === 1 ? 'Klaar om te testen' : 'Wacht op oefeninvoer',
        crackTime: '—',
        crackTimeShort: '—',
        barFraction: 0.04,
        cracked: false,
        dictHit: false,
        quoteHit: false,
        isStrong: false,
        reason: level === 1
          ? 'Klik eerst op Test Welkom2020 of op woordtegels.'
          : 'Klik een voorbeeld of typ/bouw een wachtwoordzin.'
      };
    }

    var lower = str.toLowerCase();
    var compact = lower.replace(/[\s\-_!.,;:+/]+/g, '');
    var pool = 0;
    if (/[a-z]/.test(str)) pool += 26;
    if (/[A-Z]/.test(str)) pool += 26;
    if (/[0-9]/.test(str)) pool += 10;
    if (/[^a-zA-Z0-9]/.test(str)) pool += 33;
    if (pool < 10) pool = 26;

    var rawSegments = str.trim().split(/[\s\-_!.,;:+/]+/).filter(function (s) {
      return s.length > 0;
    });
    var wordCount = rawSegments.length;
    if (wordCount === 1) {
      var camelParts = str.replace(/([a-z])([A-Z])/g, '$1 $2').split(/\s+/).filter(Boolean);
      if (camelParts.length > 1) wordCount = camelParts.length;
    }

    var dictHit = false;
    var quoteHit = false;
    var hitReason = '';
    var i;

    for (i = 0; i < QUOTE_PATTERNS.length; i++) {
      if (compact.indexOf(QUOTE_PATTERNS[i]) !== -1) {
        quoteHit = true;
        hitReason = level === 1
          ? 'Bekende zinnen zijn te makkelijk te raden.'
          : 'Bekend citaat of liedtekst: aanvallers testen citaten automatisch.';
        break;
      }
    }

    if (!quoteHit) {
      for (i = 0; i < LEAKED_PATTERNS.length; i++) {
        if (lower.indexOf(LEAKED_PATTERNS[i]) !== -1 || compact.indexOf(LEAKED_PATTERNS[i]) !== -1) {
          dictHit = true;
          if (lower.indexOf('welkom2020') !== -1) {
            hitReason = level === 1
              ? 'Welkom2020 ging mis bij Hof van Twente.'
              : 'Hof van Twente (2020): gelekt wachtwoord direct in woordenboek!';
          } else {
            hitReason = level === 1
              ? 'Dit is een makkelijk en bekend wachtwoord.'
              : 'Komt voor in gelekte woordenboek- en credential-stuffinglijsten.';
          }
          break;
        }
      }
    }

    var patternHit = !dictHit && !quoteHit && len <= 14 && /^[a-zA-Z@!$]+[0-9]{2,4}[!?.@#]?$/.test(str);
    if (patternHit) {
      hitReason = level === 1
        ? 'Een woord met cijfers is veel te kort.'
        : 'Woord + cijfers/jaartal is kort en staat bovenaan GPU-regellijsten.';
    }

    var bits;
    if (dictHit) {
      bits = Math.min(18, Math.max(8, Math.round(len * 1.4)));
    } else if (quoteHit) {
      bits = 26;
    } else if (patternHit) {
      bits = Math.min(28, Math.round(len * 2.4));
    } else {
      bits = Math.round(len * (Math.log(pool) / Math.LN2));
      if (wordCount >= 3 && len >= 18) bits += 8;
      if (bits > 160) bits = 160;
    }

    var tone = 'danger';
    var crackTime = '< 1 seconde';
    var crackTimeShort = '< 1 sec';
    var barFraction = 1.0;
    var cracked = true;
    var verdict = level === 1 ? 'ZEER ZWAK' : 'ZEER ZWAK — Direct gekraakt';

    if (bits <= 22) {
      tone = 'danger';
      crackTime = '< 1 seconde';
      crackTimeShort = '< 1 sec';
      barFraction = 1.0;
      cracked = true;
      verdict = level === 1 ? 'ZEER ZWAK' : 'ZEER ZWAK — Direct gekraakt';
    } else if (bits <= 34) {
      tone = 'danger';
      crackTime = 'enkele seconden';
      crackTimeShort = 'enkele sec';
      barFraction = 0.9;
      cracked = true;
      verdict = level === 1 ? 'ZWAK' : 'ZWAK — Snel gekraakt';
    } else if (bits <= 48) {
      tone = 'warning';
      crackTime = 'enkele minuten';
      crackTimeShort = 'minuten';
      barFraction = 0.72;
      cracked = true;
      verdict = level === 1 ? 'MATIG' : 'MATIG — Nog te kort';
    } else if (bits <= 66) {
      tone = 'warning';
      crackTime = 'enkele dagen';
      crackTimeShort = 'dagen';
      barFraction = 0.44;
      cracked = false;
      verdict = level === 1 ? 'BIJNA STERK' : 'REDELIJK — Maak langer';
    } else if (bits <= 90) {
      tone = 'success';
      crackTime = 'miljoenen jaren';
      crackTimeShort = 'miljoenen jr';
      barFraction = 0.1;
      cracked = false;
      verdict = level === 1 ? 'STERK & VEILIG' : 'STERK — Veilig tegen kraken';
    } else {
      tone = 'success';
      crackTime = 'miljarden jaren (eeuwen+)';
      crackTimeShort = 'eeuwen+';
      barFraction = 0.04;
      cracked = false;
      verdict = level === 1 ? 'STERK & VEILIG' : 'ZEER STERK — Eeuwen veilig';
    }

    var isStrong = !dictHit && !quoteHit && !patternHit && len >= minChars && wordCount >= minWords && bits >= 68;
    if (!isStrong && tone === 'success') {
      tone = 'warning';
      verdict = level === 1 ? 'MAAK LANGER' : 'NOG TE KORT VOOR DOEL';
      barFraction = 0.32;
      if (!hitReason) {
        hitReason = level === 1
          ? 'Kies minstens ' + minWords + ' woorden en ' + minChars + ' tekens.'
          : 'Gebruik minstens ' + minChars + ' tekens en ' + minWords + ' losse woorden.';
      }
    }

    if (isStrong) {
      tone = 'success';
      hitReason = level === 1
        ? 'Lange zin met losse woorden. Heel sterk!'
        : 'Sterke, lange wachtwoordzin zonder woordenboek- of citaatvalkuil.';
    }

    return {
      empty: false,
      length: len,
      bits: bits,
      segments: wordCount,
      tone: tone,
      verdict: verdict,
      crackTime: crackTime,
      crackTimeShort: crackTimeShort,
      barFraction: barFraction,
      cracked: cracked,
      dictHit: dictHit,
      quoteHit: quoteHit,
      patternHit: patternHit,
      isStrong: isStrong,
      reason: hitReason
    };
  }

  /* ------------------------------------------------------------------------
     Canvas 2D Renderer for Live Password Crack Lab (ROCvA Palette)
     ------------------------------------------------------------------------ */
  function drawCrackCanvas(canvas, analysis, animT, rawPw, level) {
    if (!canvas || !canvas.getContext) return;
    var ctx = canvas.getContext('2d');
    if (!ctx) return;

    var W = 640;
    var H = 330;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    var targetW = Math.round(W * dpr);
    var targetH = Math.round(H * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    var t = Math.max(0, Math.min(1, animT == null ? 1 : animT));
    var accent = '#93C5FD';
    var textAccent = '#93C5FD';
    var badgeBg = '#1E40AF';
    var badgeText = '#FFFFFF';
    if (analysis.tone === 'danger') {
      accent = '#ED1A3B';
      textAccent = '#FCA5A5';
      badgeBg = '#B91C1C';
    } else if (analysis.tone === 'warning') {
      accent = '#FCD34D';
      textAccent = '#FCD34D';
      badgeBg = '#92400E';
    } else if (analysis.tone === 'success') {
      accent = '#6EE7B7';
      textAccent = '#6EE7B7';
      badgeBg = '#15803D';
    }

    // 1. Dark ROCvA Anthracite Terminal Surface + Subtle Grid
    ctx.fillStyle = '#1B1918';
    ctx.fillRect(0, 0, W, H);

    ctx.strokeStyle = 'rgba(255, 255, 255, 0.06)';
    ctx.lineWidth = 1;
    var gx, gy;
    for (gx = 32; gx < W; gx += 32) {
      ctx.beginPath();
      ctx.moveTo(gx, 0);
      ctx.lineTo(gx, H);
      ctx.stroke();
    }
    for (gy = 32; gy < H; gy += 32) {
      ctx.beginPath();
      ctx.moveTo(0, gy);
      ctx.lineTo(W, gy);
      ctx.stroke();
    }

    // Top ROCvA accent stripe
    ctx.fillStyle = accent;
    ctx.fillRect(0, 0, W, 5);

    // 2. Telemetry Header Strip
    ctx.fillStyle = '#292624';
    ctx.fillRect(16, 16, W - 32, 36);
    ctx.strokeStyle = 'rgba(255,255,255,0.16)';
    ctx.strokeRect(16.5, 16.5, W - 33, 35);

    ctx.fillStyle = '#FFFFFF';
    ctx.font = '700 12px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    ctx.fillText('ROCVA OFFLINE KRAAK-LAB', 28, 38);

    ctx.fillStyle = '#93C5FD';
    ctx.fillText('8x GPU: 10 MLD/SEC', 240, 38);

    ctx.fillStyle = '#FCD34D';
    ctx.fillText('LENGTE: ' + analysis.length + 't', 418, 38);

    ctx.fillStyle = textAccent;
    ctx.fillText(analysis.bits + ' BITS', 540, 38);

    // 3. Live Candidate Window (Left) + Vector Padlock Card (Right)
    ctx.fillStyle = '#292624';
    ctx.fillRect(16, 64, 444, 134);
    ctx.strokeStyle = accent;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(16.5, 64.5, 443, 133);

    var shownPw = rawPw ? String(rawPw) : '';
    if (shownPw.length > 34) shownPw = shownPw.slice(0, 31) + '...';

    ctx.fillStyle = '#C9D1DA';
    ctx.font = '600 11px system-ui, -apple-system, sans-serif';
    ctx.fillText('GETESTE OEFENINVOER (100% LOKAAL):', 28, 84);

    ctx.fillStyle = '#FFFFFF';
    ctx.font = '700 16px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    ctx.fillText(shownPw || 'Klik een voorbeeld of woordtegels...', 28, 108);

    // Candidate cracking sweep lines
    var guesses;
    if (analysis.empty) {
      guesses = [
        '> Status: klaar voor test (Hof van Twente: Welkom2020)',
        '> Tip: lengte verslaat korte tekens'
      ];
    } else if (analysis.dictHit || analysis.quoteHit) {
      var stepTag = t < 0.5 ? 'Zoeken in woordenboek...' : 'WOORDENBOEK-HIT!';
      var pwPart = shownPw.length > 18 ? (shownPw.slice(0, 15) + '...') : (shownPw || 'match');
      guesses = [
        '> Test: Welkom2019 -> Welkom2020 -> ' + pwPart,
        '> Resultaat: ' + stepTag + ' (' + analysis.crackTimeShort + ')'
      ];
    } else if (analysis.isStrong) {
      var pctDone = (0.0001 * (0.5 + t * 0.5)).toFixed(4);
      guesses = [
        '> Pogingen: 10.000.000.000/sec -> voortgang ' + pctDone + '%',
        '> Resultaat: ONKRAAKBAAR (' + analysis.crackTime + ')'
      ];
    } else {
      guesses = [
        '> GPU-aanval: ' + Math.round(t * 100) + '% van korte patronen getest',
        '> Geschatte kraaktijd: ' + analysis.crackTime
      ];
    }

    ctx.fillStyle = textAccent;
    ctx.font = '600 11.5px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    ctx.fillText(guesses[0], 28, 134);
    ctx.fillText(guesses[1], 28, 152);

    // Crack progress bar inside candidate box
    var barX = 28;
    var barY = 166;
    var barW = 420;
    var barH = 18;
    ctx.fillStyle = '#1B1918';
    ctx.fillRect(barX, barY, barW, barH);
    ctx.strokeStyle = 'rgba(255,255,255,0.22)';
    ctx.lineWidth = 1;
    ctx.strokeRect(barX + 0.5, barY + 0.5, barW - 1, barH - 1);

    var fillFrac = analysis.empty ? 0.04 : Math.max(0.03, analysis.barFraction * (0.35 + 0.65 * t));
    ctx.fillStyle = accent;
    ctx.fillRect(barX + 2, barY + 2, Math.max(8, Math.round((barW - 4) * fillFrac)), barH - 4);

    // 4. Right Status / Vector Padlock Card
    ctx.fillStyle = '#292624';
    ctx.fillRect(472, 64, 152, 134);
    ctx.strokeStyle = accent;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(472.5, 64.5, 151, 133);

    var cx = 548;
    var cy = 114;
    // Padlock shackle (open when weak/cracked, closed when strong)
    ctx.strokeStyle = accent;
    ctx.lineWidth = 5;
    ctx.beginPath();
    if (analysis.tone === 'danger') {
      ctx.arc(cx + 8, cy - 16, 15, Math.PI, Math.PI * 1.92, false);
    } else {
      ctx.arc(cx, cy - 14, 15, Math.PI, 0, false);
      ctx.lineTo(cx + 15, cy - 2);
      ctx.moveTo(cx - 15, cy - 14);
      ctx.lineTo(cx - 15, cy - 2);
    }
    ctx.stroke();

    // Padlock body
    ctx.fillStyle = badgeBg;
    ctx.fillRect(cx - 22, cy - 4, 44, 34);
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(cx - 22, cy - 4, 44, 34);

    // Keyhole or checkmark inside padlock
    ctx.strokeStyle = '#FFFFFF';
    ctx.fillStyle = '#FFFFFF';
    if (analysis.isStrong) {
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx - 9, cy + 13);
      ctx.lineTo(cx - 2, cy + 20);
      ctx.lineTo(cx + 10, cy + 7);
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.arc(cx, cy + 10, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillRect(cx - 2, cy + 13, 4, 9);
    }

    // Verdict pill inside right card
    ctx.fillStyle = badgeBg;
    ctx.fillRect(482, 162, 132, 26);
    ctx.fillStyle = badgeText;
    ctx.font = '700 11px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    var shortBadge = analysis.isStrong
      ? 'SLOT DICHT'
      : (analysis.tone === 'danger' ? 'GEKRAAKT!' : (analysis.empty ? 'TEST KLAAR' : 'NOG ZWAK'));
    ctx.fillText(shortBadge, 548, 179);
    ctx.textAlign = 'left';

    // 5. Bottom Log-Scale Comparison Panel (Length Beats Short Complexity)
    ctx.fillStyle = '#292624';
    ctx.fillRect(16, 210, W - 32, 104);
    ctx.strokeStyle = 'rgba(255,255,255,0.16)';
    ctx.lineWidth = 1;
    ctx.strokeRect(16.5, 210.5, W - 33, 103);

    ctx.fillStyle = '#FFFFFF';
    ctx.font = '700 11.5px system-ui, -apple-system, sans-serif';
    var cmpHeading = level === 1
      ? 'VERGELIJKING: KORT WACHTWOORD VS JOUW WACHTWOORDZIN'
      : 'LOG-SCHAAL VERGELIJKING: LENGTE VERSLAAT KORTE COMPLEXITEIT';
    ctx.fillText(cmpHeading, 28, 230);

    // Row 1: Short + symbols baseline
    ctx.fillStyle = '#C9D1DA';
    ctx.font = '600 11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    ctx.fillText('P@s1!w0rd (kort)', 28, 256);
    ctx.fillStyle = '#1B1918';
    ctx.fillRect(190, 244, 324, 16);
    ctx.fillStyle = '#ED1A3B';
    ctx.fillRect(190, 244, 48, 16);
    ctx.fillStyle = '#FCA5A5';
    ctx.fillText('seconden', 524, 256);

    // Row 2: Student's current input
    ctx.fillStyle = '#FFFFFF';
    ctx.fillText('Jouw invoer', 28, 286);
    ctx.fillStyle = '#1B1918';
    ctx.fillRect(190, 274, 324, 16);
    var strengthNorm = analysis.empty ? 0.06 : Math.max(0.06, Math.min(1, analysis.bits / 110));
    var userBarW = Math.round(324 * strengthNorm * (0.4 + 0.6 * t));
    ctx.fillStyle = analysis.isStrong ? '#15803D' : (analysis.tone === 'warning' ? '#B45309' : '#ED1A3B');
    ctx.fillRect(190, 274, Math.max(16, userBarW), 16);
    if (analysis.isStrong) {
      ctx.fillStyle = '#6EE7B7';
      ctx.fillRect(190, 274, Math.max(16, userBarW), 5);
    }
    ctx.fillStyle = textAccent;
    ctx.fillText(analysis.empty ? '—' : analysis.crackTimeShort, 524, 286);

    // Bottom status note
    ctx.fillStyle = '#C9D1DA';
    ctx.font = '500 10.5px system-ui, -apple-system, sans-serif';
    ctx.fillText(analysis.reason, 28, 306);
  }

  /* ------------------------------------------------------------------------
     SVG Scene Builders for Stations 2, 3 & 4
     ------------------------------------------------------------------------ */
  function wrapSvgLines(text, maxChars) {
    var s = String(text || '').trim();
    if (!s || s.length <= maxChars) return [s];
    var dashIdx = s.indexOf(' — ');
    if (dashIdx !== -1) {
      var leftPart = s.slice(0, dashIdx).trim();
      var rightPart = '— ' + s.slice(dashIdx + 3).trim();
      if (leftPart.length <= maxChars && rightPart.length <= maxChars) {
        return [leftPart, rightPart];
      }
    }
    var words = s.split(/\s+/);
    var lines = [];
    var cur = '';
    for (var i = 0; i < words.length; i++) {
      var w = words[i];
      var next = cur ? (cur + ' ' + w) : w;
      if (next.length <= maxChars || !cur) {
        cur = next;
      } else {
        if (cur.slice(-2) === ' —') {
          lines.push(cur.slice(0, -2));
          cur = '— ' + w;
        } else {
          lines.push(cur);
          cur = w;
        }
      }
    }
    if (cur) lines.push(cur);
    return lines;
  }

  function renderSvgWrappedText(lines, x, ySingle, yMultiStart, lineStep, fill, fontSize, fontWeight) {
    var arr = Array.isArray(lines) && lines.length ? lines : [''];
    if (arr.length === 1) {
      return (
        '<text x="' + x + '" y="' + ySingle + '" fill="' + fill + '" font-family="system-ui,sans-serif" font-size="' + fontSize + '" font-weight="' + fontWeight + '">' +
        esc(arr[0]) +
        '</text>'
      );
    }
    var spans = '';
    for (var i = 0; i < arr.length; i++) {
      var suffix = i < arr.length - 1 ? ' ' : '';
      spans += '<tspan x="' + x + '" dy="' + (i === 0 ? 0 : lineStep) + '">' + esc(arr[i] + suffix) + '</tspan>';
    }
    return (
      '<text x="' + x + '" y="' + yMultiStart + '" fill="' + fill + '" font-family="system-ui,sans-serif" font-size="' + fontSize + '" font-weight="' + fontWeight + '">' +
      spans +
      '</text>'
    );
  }
  function buildMfaPhoneSvg(task, st) {
    var phase = st.phase;
    if (phase === 'pair' || phase === 'confirm') {
      var cats = [];
      var selected = st.selectedFactors || [];
      for (var i = 0; i < selected.length; i++) {
        for (var f = 0; f < task.factors.length; f++) {
          if (task.factors[f].id === selected[i]) {
            cats.push(task.factors[f].category.toUpperCase());
          }
        }
      }
      var slot1 = cats[0] || 'KIES 1';
      var slot2 = cats[1] || 'KIES 2';
      var distinct = cats.length === 2 && cats[0] !== cats[1];
      var s1Color = cats[0] ? '#15803D' : '#4A5A6B';
      var s2Color = distinct ? '#15803D' : (cats.length === 2 ? '#B91C1C' : '#4A5A6B');
      var lockColor = phase === 'confirm' || distinct ? '#15803D' : '#1B1918';
      var codeFormatted = String(task.pairingCode || '482917').replace(/^(\d{3})(\d{3})$/, '$1 $2');

      return (
        '<svg class="scene-svg w2-mfa-svg" xmlns="' + SVG_NS + '" viewBox="0 0 320 260" width="320" height="260" role="img" aria-label="2FA authenticatie-slot en 6-cijferige code">' +
        '<rect x="0" y="0" width="320" height="260" fill="#F4F5F7"/>' +
        '<rect x="14" y="14" width="292" height="106" rx="10" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.5"/>' +
        '<text x="160" y="34" text-anchor="middle" fill="#1B1918" font-family="system-ui,sans-serif" font-size="11" font-weight="800">2FA FACTOR-KOPPELING</text>' +
        '<rect x="28" y="46" width="96" height="44" rx="8" fill="#F4F5F7" stroke="' + s1Color + '" stroke-width="2"/>' +
        '<text x="76" y="64" text-anchor="middle" fill="#4A5A6B" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">SLOT 1</text>' +
        '<text x="76" y="81" text-anchor="middle" fill="' + s1Color + '" font-family="system-ui,sans-serif" font-size="11.5" font-weight="800">' + esc(slot1) + '</text>' +
        '<text x="142" y="74" text-anchor="middle" fill="#1B1918" font-family="system-ui,sans-serif" font-size="16" font-weight="800">+</text>' +
        '<rect x="160" y="46" width="96" height="44" rx="8" fill="#F4F5F7" stroke="' + s2Color + '" stroke-width="2"/>' +
        '<text x="208" y="64" text-anchor="middle" fill="#4A5A6B" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">SLOT 2</text>' +
        '<text x="208" y="81" text-anchor="middle" fill="' + s2Color + '" font-family="system-ui,sans-serif" font-size="11.5" font-weight="800">' + esc(slot2) + '</text>' +
        '<circle cx="282" cy="68" r="14" fill="' + lockColor + '"/>' +
        '<rect x="275" y="65" width="14" height="10" rx="2" fill="#FFFFFF"/>' +
        '<path d="M278 65V62a4 4 0 0 1 8 0v3" fill="none" stroke="#FFFFFF" stroke-width="2"/>' +
        '<text x="160" y="109" text-anchor="middle" fill="' + (distinct ? '#15803D' : '#596775') + '" font-family="system-ui,sans-serif" font-size="10" font-weight="700">' +
        (distinct ? 'Twee verschillende factoren gekozen' : 'Combineer 2 verschillende factoren') + '</text>' +
        '<rect x="14" y="132" width="292" height="114" rx="10" fill="#1B1918"/>' +
        '<text x="28" y="154" fill="#C9D1DA" font-family="system-ui,sans-serif" font-size="10" font-weight="700">TOTP AUTHENTICATOR CODE</text>' +
        '<text x="28" y="192" fill="#6EE7B7" font-family="ui-monospace,Consolas,monospace" font-size="30" font-weight="800" letter-spacing="2">' + esc(codeFormatted) + '</text>' +
        '<circle cx="268" cy="184" r="20" fill="none" stroke="#4A5A6B" stroke-width="4"/>' +
        '<circle cx="268" cy="184" r="20" fill="none" stroke="#6EE7B7" stroke-width="4" stroke-dasharray="92 126" transform="rotate(-90 268 184)"/>' +
        '<text x="268" y="188" text-anchor="middle" fill="#FFFFFF" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">24s</text>' +
        '<text x="28" y="226" fill="#FCD34D" font-family="system-ui,sans-serif" font-size="10" font-weight="700">Deel deze code NOOIT met anderen!</text>' +
        '</svg>'
      );
    }

    var prompt = task.prompts[st.promptIdx] || task.prompts[task.prompts.length - 1];
    var isUrgent = Boolean(prompt && prompt.urgentBanner);
    var isCall = prompt && prompt.correctAction === 'hangup';
    var headerBg = isUrgent || isCall ? '#B91C1C' : '#1D4ED8';
    var badgeLabel = isUrgent ? 'PUSH-BOMBING ALERT' : (isCall ? 'INKOMENDE OPROEP' : '2FA INLOGMELDING');
    var timeLines = wrapSvgLines(prompt ? prompt.time : '', 30);
    var locLines = wrapSvgLines(prompt ? prompt.location : '', 28);
    var devLines = wrapSvgLines(prompt ? prompt.device : '', 28);
    var trigLines = wrapSvgLines(prompt ? prompt.trigger : '', 38);

    return (
      '<svg class="scene-svg w2-mfa-svg" xmlns="' + SVG_NS + '" viewBox="0 0 320 300" width="320" height="300" role="img" aria-label="Inkomende 2FA melding op smartphone">' +
      '<rect x="0" y="0" width="320" height="300" fill="#F4F5F7"/>' +
      '<rect x="12" y="10" width="296" height="44" rx="8" fill="' + headerBg + '"/>' +
      '<text x="24" y="27" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="9.5" font-weight="800">' + esc(badgeLabel) + '</text>' +
      '<text x="24" y="44" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="11.5" font-weight="700">' + esc(prompt ? prompt.app : 'Authenticator') + '</text>' +
      '<rect x="12" y="62" width="296" height="226" rx="10" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<text x="24" y="84" fill="#596775" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">TIJDSTIP</text>' +
      renderSvgWrappedText(timeLines, 94, 84, 79, 13, '#1B1918', '10', '700') +
      '<line x1="24" y1="98" x2="296" y2="98" stroke="#EAECEF" stroke-width="1"/>' +
      '<text x="24" y="118" fill="#596775" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">LOCATIE</text>' +
      renderSvgWrappedText(locLines, 94, 118, 113, 13, '#1B1918', '10', '700') +
      '<line x1="24" y1="136" x2="296" y2="136" stroke="#EAECEF" stroke-width="1"/>' +
      '<text x="24" y="156" fill="#596775" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">APPARAAT</text>' +
      renderSvgWrappedText(devLines, 94, 156, 151, 13, '#1B1918', '10', '700') +
      '<rect x="22" y="176" width="276" height="100" rx="8" fill="' + (isUrgent ? '#FEE2E2' : '#EFF6FF') + '" stroke="' + (isUrgent ? '#B91C1C' : '#1D4ED8') + '" stroke-width="1.2"/>' +
      renderSvgWrappedText(trigLines, 34, 202, 196, 14, '#1B1918', '10', '700') +
      '<text x="34" y="236" fill="#2B3440" font-family="system-ui,sans-serif" font-size="10">' + esc('Melding ' + (st.promptIdx + 1) + ' van ' + task.prompts.length + ' — inspecteer eerst!') + '</text>' +
      '<text x="34" y="258" fill="#C8102E" font-family="system-ui,sans-serif" font-size="10" font-weight="700">Basisregel 5: deel nooit inlogcodes</text>' +
      '</svg>'
    );
  }

  function buildPcHygieneSvg(task, st) {
    var fixed = st.fixed || {};
    var selectedId = st.selectedId || task.hazards[0].id;
    var allLocked = Boolean(fixed['screen-lock']);
    var browserFixed = Boolean(fixed['browser-save']);
    var sessionFixed = Boolean(fixed['active-session']);
    var stickyHazard = null;
    for (var i = 0; i < task.hazards.length; i++) {
      if (task.hazards[i].id === 'sticky-note') stickyHazard = task.hazards[i];
    }
    var stickyFixed = stickyHazard ? Boolean(fixed['sticky-note']) : true;

    var hotspotsSvg = '';
    for (var h = 0; h < task.hazards.length; h++) {
      var hz = task.hazards[h];
      var isDone = Boolean(fixed[hz.id]);
      var isSel = selectedId === hz.id;
      var stroke = isDone ? '#15803D' : (isSel ? '#ED1A3B' : '#B91C1C');
      hotspotsSvg +=
        '<g class="svg-hotspot" data-pc-hotspot="' + esc(hz.id) + '" role="button" tabindex="0" aria-pressed="' + (isSel ? 'true' : 'false') + '" aria-label="' + esc(hz.label + (isDone ? ' — veilig opgelost' : ' — klik om op te lossen')) + '">' +
        '<rect class="w2-hotspot-ring" x="' + hz.x + '" y="' + hz.y + '" width="' + hz.w + '" height="' + hz.h + '" rx="8" fill="transparent" stroke="' + stroke + '" stroke-width="' + (isSel ? '3.5' : '2') + '" stroke-dasharray="' + (isDone ? '' : '6 4') + '" pointer-events="all"/>' +
        '<circle cx="' + (hz.x + hz.w - 16) + '" cy="' + (hz.y + 16) + '" r="13" fill="' + (isDone ? '#15803D' : '#C8102E') + '"/>' +
        '<text x="' + (hz.x + hz.w - 16) + '" y="' + (hz.y + 20) + '" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="12" font-weight="800">' + (isDone ? '✓' : (h + 1)) + '</text>' +
        '</g>';
    }

    var screenBody;
    if (allLocked && browserFixed && sessionFixed && stickyFixed) {
      screenBody =
        '<rect x="92" y="64" width="600" height="292" rx="6" fill="#1B1918"/>' +
        '<circle cx="392" cy="182" r="42" fill="#15803D"/>' +
        '<rect x="374" y="176" width="36" height="28" rx="4" fill="#FFFFFF"/>' +
        '<path d="M382 176v-10a10 10 0 0 1 20 0v10" fill="none" stroke="#FFFFFF" stroke-width="4"/>' +
        '<text x="392" y="256" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="18" font-weight="800">SCHERM VERGRENDELD (Win + L)</text>' +
        '<text x="392" y="282" text-anchor="middle" fill="#6EE7B7" font-family="system-ui,sans-serif" font-size="13" font-weight="700">Uitgelogd &amp; pauzeklaar — veilig!</text>';
    } else {
      screenBody =
        '<rect x="92" y="64" width="600" height="292" rx="6" fill="#EFF6FF"/>' +
        // Browser top bar
        '<rect x="92" y="64" width="600" height="32" rx="6" fill="#1B1918"/>' +
        '<text x="110" y="84" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="12" font-weight="700">Schoolbrowser — ROCvA Westpoort</text>' +
        // Session pane (left)
        '<rect x="104" y="112" width="292" height="148" rx="6" fill="' + (sessionFixed ? '#F0FDF4' : '#FFFFFF') + '" stroke="' + (sessionFixed ? '#15803D' : '#B91C1C') + '" stroke-width="1.5"/>' +
        '<text x="118" y="138" fill="#1B1918" font-family="system-ui,sans-serif" font-size="13" font-weight="800">' + (sessionFixed ? 'UITGELOGD ✓' : 'OPEN: CANVAS &amp; MAIL') + '</text>' +
        '<text x="118" y="164" fill="' + (sessionFixed ? '#15803D' : '#B91C1C') + '" font-family="system-ui,sans-serif" font-size="12" font-weight="700">' + (sessionFixed ? 'Geen actieve sessies meer' : 'Ingelogd als student — 3 mails open') + '</text>' +
        '<rect x="118" y="184" width="220" height="12" rx="4" fill="#DCE2EA"/>' +
        '<rect x="118" y="206" width="170" height="12" rx="4" fill="#DCE2EA"/>' +
        // Browser password popup (right)
        '<rect x="424" y="72" width="260" height="96" rx="8" fill="' + (browserFixed ? '#F0FDF4' : '#FEF1F3') + '" stroke="' + (browserFixed ? '#15803D' : '#C8102E') + '" stroke-width="1.5"/>' +
        '<text x="438" y="102" fill="#1B1918" font-family="system-ui,sans-serif" font-size="13" font-weight="800">' + (browserFixed ? 'Niet opgeslagen ✓' : 'Wachtwoord opslaan?') + '</text>' +
        '<text x="438" y="126" fill="#4A5A6B" font-family="system-ui,sans-serif" font-size="11.5">' + (browserFixed ? 'Browser onthoudt niets.' : 'Wil je inlog bewaren op deze pc?') + '</text>' +
        '<rect x="438" y="138" width="96" height="20" rx="4" fill="' + (browserFixed ? '#15803D' : '#C8102E') + '"/>' +
        '<text x="486" y="152" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="10.5" font-weight="700">' + (browserFixed ? 'VEILIG' : 'ACTIE NODIG') + '</text>' +
        // Taskbar & Lock strip (bottom)
        '<rect x="100" y="280" width="584" height="66" rx="6" fill="' + (allLocked ? '#DCFCE7' : '#FEF3C7') + '" stroke="' + (allLocked ? '#15803D' : '#B45309') + '" stroke-width="1.5"/>' +
        '<text x="118" y="308" fill="#1B1918" font-family="system-ui,sans-serif" font-size="13" font-weight="800">' + (allLocked ? 'Scherm op slot (Win + L) ✓' : 'Scherm staat ONTGRENDELD — Pauze ' + esc(task.clockTime || '12:15')) + '</text>' +
        '<text x="118" y="330" fill="#4A5A6B" font-family="system-ui,sans-serif" font-size="11.5">' + (allLocked ? 'Niemand kan nu op jouw account.' : 'Vergrendel altijd het scherm voordat je wegloopt.') + '</text>';
    }

    var stickySvg = '';
    if (stickyHazard) {
      stickySvg = stickyFixed
        ? '<rect x="688" y="176" width="92" height="88" rx="6" fill="#F0FDF4" stroke="#15803D" stroke-width="1.5" stroke-dasharray="4 3"/>' +
          '<text x="734" y="216" text-anchor="middle" fill="#15803D" font-family="system-ui,sans-serif" font-size="11" font-weight="800">POST-IT</text>' +
          '<text x="734" y="234" text-anchor="middle" fill="#15803D" font-family="system-ui,sans-serif" font-size="11" font-weight="800">WEG ✓</text>'
        : '<rect x="688" y="176" width="92" height="88" rx="4" fill="#FEF08A" stroke="#B45309" stroke-width="1.5"/>' +
          '<text x="734" y="200" text-anchor="middle" fill="#92400E" font-family="system-ui,sans-serif" font-size="10" font-weight="800">WACHTWOORD</text>' +
          '<text x="734" y="222" text-anchor="middle" fill="#1B1918" font-family="ui-monospace,Consolas,monospace" font-size="11.5" font-weight="800">Stage2026!</text>' +
          '<text x="734" y="246" text-anchor="middle" fill="#B91C1C" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">ONVEILIG!</text>';
    }

    return (
      '<svg class="scene-svg w2-pc-svg" xmlns="' + SVG_NS + '" viewBox="0 0 800 480" width="800" height="480" role="group" aria-label="' + esc(task.sceneLabel || 'Gedeelde schoolcomputer') + '">' +
      '<rect x="0" y="0" width="800" height="480" fill="#F4F5F7"/>' +
      // Wall & clock
      '<rect x="0" y="388" width="800" height="92" fill="#DCE2EA"/>' +
      '<line x1="0" y1="388" x2="800" y2="388" stroke="#B8C3D1" stroke-width="2"/>' +
      '<rect x="684" y="20" width="96" height="40" rx="8" fill="#1B1918"/>' +
      '<text x="732" y="36" text-anchor="middle" fill="#C9D1DA" font-family="system-ui,sans-serif" font-size="9.5" font-weight="700">PAUZE</text>' +
      '<text x="732" y="53" text-anchor="middle" fill="#FFFFFF" font-family="ui-monospace,Consolas,monospace" font-size="13" font-weight="800">' + esc(task.clockTime || '12:15') + '</text>' +
      // Monitor bezel & stand
      '<rect x="76" y="48" width="632" height="324" rx="14" fill="#1B1918" stroke="#4A5A6B" stroke-width="2"/>' +
      '<rect x="348" y="372" width="88" height="28" fill="#4A5A6B"/>' +
      '<rect x="296" y="396" width="192" height="12" rx="6" fill="#2B3440"/>' +
      screenBody +
      stickySvg +
      // Keyboard with Win+L badge
      '<rect x="190" y="420" width="404" height="44" rx="8" fill="#FFFFFF" stroke="#768394" stroke-width="1.5"/>' +
      '<rect x="210" y="430" width="72" height="24" rx="4" fill="#1B1918"/>' +
      '<text x="246" y="446" text-anchor="middle" fill="#FFFFFF" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">Win + L</text>' +
      '<text x="302" y="446" fill="#4A5A6B" font-family="system-ui,sans-serif" font-size="12" font-weight="600">Sneltoets om je scherm direct te vergrendelen</text>' +
      hotspotsSvg +
      '</svg>'
    );
  }

  function buildAccountHealthSvg(task, st) {
    var rogueSessLeft = 0;
    var i;
    for (i = 0; i < task.sessions.length; i++) {
      if (task.sessions[i].rogue && !st.revokedSessions[task.sessions[i].id]) rogueSessLeft++;
    }
    var rogueRuleLeft = 0;
    for (i = 0; i < task.rules.length; i++) {
      if (task.rules[i].rogue && !st.deletedRules[task.rules[i].id]) rogueRuleLeft++;
    }
    var nodes = [
      { label: 'Checkjehack', ok: Boolean(st.breachScanned) },
      { label: 'Sessies', ok: rogueSessLeft === 0 },
      { label: 'Doorstuurregel', ok: rogueRuleLeft === 0 },
      { label: 'Herstelmail', ok: Boolean(st.recoveryRemoved) },
      { label: 'Nieuw WW + 2FA', ok: Boolean(st.credsRotated) }
    ];
    var doneCount = 0;
    for (i = 0; i < nodes.length; i++) if (nodes[i].ok) doneCount++;

    var boxes = '';
    for (i = 0; i < nodes.length; i++) {
      var x = 22 + i * 130;
      var ok = nodes[i].ok;
      if (i > 0) {
        boxes += '<line x1="' + (x - 16) + '" y1="98" x2="' + x + '" y2="98" stroke="' + (ok ? '#15803D' : '#B8C3D1') + '" stroke-width="3"/>';
      }
      boxes +=
        '<rect x="' + x + '" y="62" width="114" height="72" rx="10" fill="' + (ok ? '#F0FDF4' : '#FEF2F2') + '" stroke="' + (ok ? '#15803D' : '#B91C1C') + '" stroke-width="2"/>' +
        '<circle cx="' + (x + 57) + '" cy="86" r="13" fill="' + (ok ? '#15803D' : '#B91C1C') + '"/>' +
        '<text x="' + (x + 57) + '" y="90" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="12" font-weight="800">' + (ok ? '✓' : '!') + '</text>' +
        '<text x="' + (x + 57) + '" y="118" text-anchor="middle" fill="#1B1918" font-family="system-ui,sans-serif" font-size="11" font-weight="700">' + esc(nodes[i].label) + '</text>';
    }

    return (
      '<svg class="scene-svg w2-health-svg" xmlns="' + SVG_NS + '" viewBox="0 0 680 164" width="680" height="164" role="img" aria-label="Account-gezondheidsmeter: ' + doneCount + ' van 5 stappen veilig">' +
      '<rect x="0" y="0" width="680" height="164" rx="10" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<rect x="0" y="0" width="680" height="42" rx="10" fill="#1B1918"/>' +
      '<text x="20" y="26" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="13" font-weight="800">ACCOUNT-GEZONDHEIDSMETER — STAP 4 INCIDENTPLAN</text>' +
      '<text x="660" y="26" text-anchor="end" fill="' + (doneCount === 5 ? '#6EE7B7' : '#FCD34D') + '" font-family="ui-monospace,Consolas,monospace" font-size="13" font-weight="800">' + doneCount + ' / 5 SCHOON</text>' +
      boxes +
      '</svg>'
    );
  }

  function buildEnterpriseTopologySvg(task, st) {
    var sw = st.switches || {};
    var rdpSafe = Boolean(sw.rdp_vpn) && !sw.shared_admin;
    var m365Safe = Boolean(sw.m365_fido2) && Boolean(sw.gal_hardening);
    var backupSafe = Boolean(sw.admin_passphrase_backup) && !sw.disable_audit_log;
    var safeCount = (rdpSafe ? 1 : 0) + (m365Safe ? 1 : 0) + (backupSafe ? 1 : 0);

    function nodeCard(x, title, line1, line2, ok) {
      return (
        '<rect x="' + x + '" y="94" width="218" height="164" rx="12" fill="' + (ok ? '#F0FDF4' : '#FEF2F2') + '" stroke="' + (ok ? '#15803D' : '#B91C1C') + '" stroke-width="2.2"/>' +
        '<rect x="' + x + '" y="94" width="218" height="36" rx="10" fill="' + (ok ? '#15803D' : '#B91C1C') + '"/>' +
        '<text x="' + (x + 109) + '" y="117" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="12" font-weight="800">' + esc(title) + '</text>' +
        '<text x="' + (x + 109) + '" y="160" text-anchor="middle" fill="#1B1918" font-family="system-ui,sans-serif" font-size="12.5" font-weight="800">' + esc(ok ? 'GEHARD ✓' : 'KWETSBAAR!') + '</text>' +
        '<text x="' + (x + 109) + '" y="190" text-anchor="middle" fill="#2B3440" font-family="system-ui,sans-serif" font-size="11">' + esc(line1) + '</text>' +
        '<text x="' + (x + 109) + '" y="214" text-anchor="middle" fill="#4A5A6B" font-family="ui-monospace,Consolas,monospace" font-size="10.5">' + esc(line2) + '</text>'
      );
    }

    return (
      '<svg class="scene-svg w2-topo-svg" xmlns="' + SVG_NS + '" viewBox="0 0 760 330" width="760" height="330" role="img" aria-label="Enterprise RDP en Microsoft 365 beveiligingstopologie">' +
      '<rect x="0" y="0" width="760" height="330" rx="12" fill="#1B1918"/>' +
      '<rect x="0" y="0" width="760" height="6" fill="' + (safeCount === 3 ? '#15803D' : '#ED1A3B') + '"/>' +
      '<text x="24" y="38" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="15" font-weight="800">ENTERPRISE IAM &amp; INFRASTRUCTUUR-TOPOLOGIE</text>' +
      '<text x="24" y="58" fill="#C9D1DA" font-family="system-ui,sans-serif" font-size="11.5">Casussen: Gemeente Hof van Twente (2020) • Politie Nederland M365 (2024) • DNC</text>' +
      '<line x1="242" y1="176" x2="270" y2="176" stroke="' + (rdpSafe ? '#6EE7B7' : '#FCA5A5') + '" stroke-width="4"/>' +
      '<line x1="488" y1="176" x2="516" y2="176" stroke="' + (m365Safe ? '#6EE7B7' : '#FCA5A5') + '" stroke-width="4"/>' +
      nodeCard(24, 'INTERNET -> RDP :3389', rdpSafe ? 'VPN + Jump Host actief' : 'Open poort 3389 / gedeeld admin', rdpSafe ? 'Persoonlijk JIT-beheer' : 'Risico: Welkom2020', rdpSafe) +
      nodeCard(271, 'MICROSOFT 365 + GAL', m365Safe ? 'FIDO2 MFA + GAL beperkt' : 'Legacy Auth / Open GAL', m365Safe ? 'Beveiligingsadvies actief' : 'Risico: ~63.000 lek', m365Safe) +
      nodeCard(518, 'BACK-UPS & AUDIT-LOG', backupSafe ? 'Offline/Immutable + Logs' : 'Online gekoppeld / geen log', backupSafe ? '30t Passphrase + Logs AAN' : 'Ransomware wist back-up', backupSafe) +
      '<rect x="24" y="276" width="712" height="34" rx="8" fill="#292624" stroke="rgba(255,255,255,0.2)"/>' +
      '<text x="40" y="298" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="12" font-weight="700">STATUS HARDENING:</text>' +
      '<text x="720" y="298" text-anchor="end" fill="' + (safeCount === 3 ? '#6EE7B7' : '#FCD34D') + '" font-family="ui-monospace,Consolas,monospace" font-size="13" font-weight="800">' + safeCount + ' / 3 DOMEINEN VEILIG</text>' +
      '</svg>'
    );
  }

  function buildRbacRiskSvg(task, st) {
    var overBroad = 0;
    var brokenCore = 0;
    for (var r = 0; r < task.roles.length; r++) {
      var role = task.roles[r];
      var row = st.matrix[role.id] || {};
      for (var c = 0; c < task.columns.length; c++) {
        var colId = task.columns[c].id;
        var cur = Boolean(row[colId]);
        var tgt = Boolean(role.target[colId]);
        if (cur && !tgt) overBroad++;
        if (!cur && tgt) brokenCore++;
      }
    }
    var exposedAccounts = overBroad === 0 ? 0 : Math.min(26000, Math.round((overBroad / 7) * 26000));
    var safe = overBroad === 0 && brokenCore === 0;
    var barW = safe
      ? 628
      : (overBroad > 0
        ? Math.min(628, Math.max(24, Math.round((overBroad / 7) * 560)))
        : Math.min(628, Math.max(80, brokenCore * 140)));
    var barFill = safe ? '#15803D' : (overBroad > 0 ? '#ED1A3B' : '#B45309');
    var statusColor = safe ? '#6EE7B7' : (overBroad > 0 ? '#FCA5A5' : '#FCD34D');
    var statusLabel = safe
      ? '0 BULK-EXPORT RISICO — LEAST PRIVILEGE BEREIKT ✓'
      : (overBroad > 0
        ? exposedAccounts.toLocaleString('nl-NL') + ' ACCOUNTS MET TE BREDE BSN-/EXPORTRECHTEN'
        : 'NOODZAKELIJKE TAAKRECHTEN GEBLOKKEERD (' + brokenCore + ' ROLLEN)');

    return (
      '<svg class="scene-svg w2-rbac-svg" xmlns="' + SVG_NS + '" viewBox="0 0 680 182" width="680" height="182" role="img" aria-label="AVG Datalek-Risicometer GGD CoronIT">' +
      '<rect x="0" y="0" width="680" height="182" rx="12" fill="#1B1918"/>' +
      '<rect x="0" y="0" width="680" height="5" fill="' + (safe ? '#15803D' : '#ED1A3B') + '"/>' +
      '<text x="22" y="34" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="14" font-weight="800">AVG DATALEK-RISICOMETER (GGD CORONIT 2021)</text>' +
      '<text x="22" y="56" fill="#C9D1DA" font-family="system-ui,sans-serif" font-size="11.5">~6,5 mln Nederlanders — Least Privilege (minimale rechten) voorkomt grootschalige BSN-export</text>' +
      '<rect x="22" y="74" width="636" height="24" rx="6" fill="#292624" stroke="rgba(255,255,255,0.2)"/>' +
      '<rect data-rbac-bar="true" x="26" y="78" width="' + barW + '" height="16" rx="4" fill="' + barFill + '"/>' +
      '<text data-rbac-status="true" x="22" y="124" fill="' + statusColor + '" font-family="ui-monospace,Consolas,monospace" font-size="14" font-weight="800">' +
      esc(statusLabel) + '</text>' +
      '<text x="22" y="152" fill="#FCD34D" font-family="system-ui,sans-serif" font-size="11.5" font-weight="700">' +
      'Te brede rechten open: ' + overBroad + '  |  Ontbrekende noodzakelijke taakrechten: ' + brokenCore + '</text>' +
      '</svg>'
    );
  }

  /* ------------------------------------------------------------------------
     Idempotent Explanation Drawer Supplement
     ------------------------------------------------------------------------ */
  function appendExplanationSupplement(config, core) {
    var drawer = document.querySelector('[data-explanation-drawer]');
    if (!drawer || drawer.querySelector('[data-w2-drawer-extra]')) return;

    var cur = window.ROCVA_CURRICULUM || (core && core.CurriculumData) || null;
    var level = config.level;
    var isN1 = level === 1;

    var rules = [];
    var ruleIds = ['regel-1', 'regel-5', 'regel-6'];
    var i;
    if (cur && Array.isArray(cur.basisregels)) {
      for (i = 0; i < cur.basisregels.length; i++) {
        var r = cur.basisregels[i];
        if (ruleIds.indexOf(r.id) !== -1) {
          rules.push(isN1 ? r.simpleNl : ((r.rule || r.simpleNl) + ' — ' + r.explanation));
        }
      }
    }
    if (!rules.length) {
      rules = [
        isN1 ? 'Geef nooit je wachtwoord, code of ID weg.' : 'Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.'
      ];
    }

    var flags = [];
    var flagIds = ['rf-2', 'rf-1', 'rf-8'];
    if (cur && Array.isArray(cur.redFlags)) {
      for (i = 0; i < cur.redFlags.length; i++) {
        var rf = cur.redFlags[i];
        if (flagIds.indexOf(rf.id) !== -1) {
          flags.push(isN1 ? rf.simpleNl : ((rf.label || rf.simpleNl) + ': ' + rf.description));
        }
      }
    }

    var meldpunten;
    if (isN1) {
      meldpunten = [
        'KopieID-app: maak je BSN zwart en zet een watermerk.',
        'Politie (0900-8844): doe aangifte bij hacken of ID-misbruik.',
        'Je eigen bank: bel direct als je code is gedeeld.',
        'Veiliginternetten.nl: lees korte tips over sterke wachtwoorden.'
      ];
    } else if (level === 2) {
      meldpunten = [
        'KopieID-app (Rijksoverheid): scherm BSN, documentnummer en MRZ af met doel + datum watermerk.',
        'Checkjehack.nl: controleer of jouw e-mailadres in een bekend datalek staat.',
        'CMI (088-900 1000 / rvig.nl/cmi) & Politie (0900-8844): melden bij identiteitsfraude.',
        'HALT & RPS: je ID uitlenen is strafbaar (boete, Halt, Register paspoortsignaleringen).',
        'Je eigen bank & Veiliginternetten.nl: hulp bij bankcodes en wachtwoordmanagers.'
      ];
    } else if (level === 3) {
      meldpunten = [
        'Checkjehack.nl: controleer BPV- en privé-adressen op datalekken en credential stuffing.',
        'Stap 4 Accountovername: wijzig wachtwoord, zet 2FA/Passkey aan, trek vreemde sessies in, wis doorstuurregels en herstelmail.',
        'KopieID-app (Rijksoverheid): scherm ook je pasfoto af als die niet wettelijk nodig is.',
        'CMI (088-900 1000 / rvig.nl/cmi) & Politie (0900-8844): altijd samen inschakelen bij ID-misbruik.',
        'Je eigen bank & Veiliginternetten.nl: officiële Nederlandse hulplijnen.'
      ];
    } else {
      meldpunten = [
        'Autoriteit Persoonsgegevens (AP): wettelijke AVG 72-uursmeldplicht bij gelekte persoonsgegevens/ID-kopieën.',
        'Checkjehack.nl & M365/IAM-audit: monitor credential leaks, beperk GAL en handhaaf least privilege (RBAC).',
        'KopieID-app, CMI (088-900 1000 / rvig.nl/cmi) & Politie (0900-8844): ID-fraude voorkomen en opvolgen.',
        'HALT (computervredebreuk): hacken is strafbaar (max 2 jaar cel / €20.500 boete / risico geen VOG); ethisch alternatief ChangeYourGame.',
        'Veiliginternetten.nl & Je eigen bank: NCSC-richtlijnen (FS-2015-02) en bancaire opvolging.'
      ];
    }

    var extra = document.createElement('div');
    extra.className = 'w2-drawer-extra';
    extra.setAttribute('data-w2-drawer-extra', 'true');
    extra.innerHTML =
      '<div class="w2-drawer-card">' +
        '<h4>' + (isN1 ? 'Belangrijke regels' : 'Basisregels van Week 2') + '</h4>' +
        '<ul class="w2-drawer-list">' + rules.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      '</div>' +
      '<div class="w2-drawer-card">' +
        '<h4>' + (isN1 ? 'Rode vlaggen' : 'Rode vlaggen bij accounts &amp; ID') + '</h4>' +
        '<ul class="w2-drawer-list">' + flags.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      '</div>' +
      '<div class="w2-drawer-card">' +
        '<h4>' + (isN1 ? 'Hulp in Nederland' : 'Nederlandse check-tools &amp; meldpunten') + '</h4>' +
        '<ul class="w2-drawer-list">' + meldpunten.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      '</div>';

    drawer.appendChild(extra);
  }

  /* ------------------------------------------------------------------------
     Main Week 2 Game Initializer
     ------------------------------------------------------------------------ */
  window.initWeekGame = function (config, core) {
    var root = document.querySelector('[data-game-root]');
    var certPanel = document.querySelector('[data-certificate-panel]');
    if (!root || !config || !core) return;

    var tasks = Array.isArray(config.tasks) ? config.tasks : [];
    var level = Number(config.level) || 1;
    var isN1 = level === 1;
    var passThreshold = Number(config.passThreshold) || 80;
    var errorPenalty = isN1 ? 6 : 7;
    var hintsEnabled = Boolean(config.scaffolding && config.scaffolding.hintsEnabled);
    var maxHints = (config.scaffolding && typeof config.scaffolding.maxHints === 'number')
      ? config.scaffolding.maxHints
      : (hintsEnabled ? 99 : 0);

    appendExplanationSupplement(config, core);

    var activeRafId = null;
    function cancelCrackAnim() {
      if (activeRafId !== null && typeof window.cancelAnimationFrame === 'function') {
        window.cancelAnimationFrame(activeRafId);
        activeRafId = null;
      }
    }

    function createFreshStationStates() {
      var map = {};
      for (var i = 0; i < tasks.length; i++) {
        var t = tasks[i];
        if (t.type === 'password_lab') {
          var reuseSecured = {};
          var policyState = {};
          if (Array.isArray(t.policyToggles)) {
            for (var p = 0; p < t.policyToggles.length; p++) {
              policyState[t.policyToggles[p].id] = Boolean(t.policyToggles[p].initial);
            }
          }
          map[t.id] = {
            value: '',
            separator: '-',
            selectedTiles: [],
            reuseSecured: reuseSecured,
            policyState: policyState
          };
        } else if (t.type === 'mfa_defense') {
          map[t.id] = {
            phase: 'pair',
            selectedFactors: [],
            promptIdx: 0,
            inspected: {},
            upgradeSelected: {}
          };
        } else if (t.type === 'enterprise_hardening') {
          map[t.id] = {
            switches: {}
          };
        } else if (t.type === 'pc_hygiene') {
          map[t.id] = {
            selectedId: t.hazards && t.hazards[0] ? t.hazards[0].id : '',
            fixed: {}
          };
        } else if (t.type === 'account_cleanup') {
          map[t.id] = {
            breachScanned: false,
            revokedSessions: {},
            deletedRules: {},
            recoveryRemoved: false,
            credsRotated: false
          };
        } else if (t.type === 'rbac_audit') {
          var matrix = {};
          for (var r = 0; r < t.roles.length; r++) {
            var role = t.roles[r];
            matrix[role.id] = {};
            for (var c = 0; c < t.columns.length; c++) {
              var cid = t.columns[c].id;
              matrix[role.id][cid] = Boolean(role.initial[cid]);
            }
          }
          map[t.id] = { matrix: matrix };
        } else if (t.type === 'kopieid') {
          map[t.id] = {
            redacted: {},
            purpose: '',
            date: '',
            selectedPreset: -1,
            idLoanDecision: '',
            reportSelected: {},
            avgSelected: {}
          };
        }
      }
      return map;
    }

    var state = {
      currentIdx: 0,
      completed: tasks.map(function () { return false; }),
      taskErrors: tasks.map(function () { return 0; }),
      taskScores: tasks.map(function () { return 0; }),
      hintsUsed: 0,
      hintRevealedIdx: tasks.map(function () { return -1; }),
      stations: createFreshStationStates(),
      certShown: false,
      lastAutoAdvanceTs: 0
    };

    function getTotalScore() {
      var sum = 0;
      for (var i = 0; i < state.taskScores.length; i++) {
        sum += state.taskScores[i];
      }
      return Math.min(100, Math.max(0, sum));
    }

    function getCompletedCount() {
      var c = 0;
      for (var i = 0; i < state.completed.length; i++) {
        if (state.completed[i]) c++;
      }
      return c;
    }

    function recordError(idx, title, explanation, ruleRef) {
      if (!state.completed[idx] && !state.certShown) {
        state.taskErrors[idx] += 1;
        core.HUD.incrementErrors();
      }
      core.SoundFX.play('error');
      core.HUD.setFeedback('error', title, explanation, ruleRef || config.themeRule);
    }

    function showCertificatePanel() {
      if (!certPanel) return;
      state.certShown = true;
      var finalScore = getTotalScore();
      core.Certificate.show(certPanel, {
        level: level,
        week: config.week,
        levelName: config.levelName,
        weekTitle: config.weekTitle,
        gameTitle: config.gameTitle,
        score: finalScore,
        passThreshold: passThreshold,
        onRetry: resetGame
      });
    }

    function completeTask(idx) {
      var task = tasks[idx];
      if (!state.completed[idx]) {
        state.completed[idx] = true;
        state.taskScores[idx] = Math.max(8, 25 - state.taskErrors[idx] * errorPenalty);
      }
      var done = getCompletedCount();
      var score = getTotalScore();
      core.HUD.setProgress(done, tasks.length);
      core.HUD.setScore(score);
      core.SoundFX.play('success');
      core.HUD.setFeedback('success', task.successTitle, task.successExplanation, task.ruleRef);

      renderStation();

      if (done === tasks.length && !state.certShown) {
        showCertificatePanel();
      }
    }

    function setInitialFeedback() {
      if (isN1) {
        core.HUD.setFeedback(
          'info',
          'Start stap 1: Wachtwoord-Lab',
          'Test eerst Welkom2020. Bouw daarna een sterke wachtwoordzin.',
          'Basisregel 5'
        );
      } else {
        core.HUD.setFeedback(
          'info',
          'Start opdracht 1 van ' + tasks.length,
          'Voer de interactieve acties uit in het werkstation. Je behaalt je ROCvA-certificaat vanaf ' + passThreshold + '%.',
          config.themeRule
        );
      }
    }

    function resetGame() {
      cancelCrackAnim();
      state.currentIdx = 0;
      state.completed = tasks.map(function () { return false; });
      state.taskErrors = tasks.map(function () { return 0; });
      state.taskScores = tasks.map(function () { return 0; });
      state.hintsUsed = 0;
      state.hintRevealedIdx = tasks.map(function () { return -1; });
      state.stations = createFreshStationStates();
      state.certShown = false;
      state.lastAutoAdvanceTs = 0;

      core.HUD.resetErrors();
      core.HUD.setProgress(0, tasks.length);
      core.HUD.setScore(0);
      if (certPanel) {
        core.Certificate.hide(certPanel);
      }
      renderStation();
      setInitialFeedback();
    }

    core.HUD.onReset(resetGame);

    /* ----------------------------------------------------------------------
       Shared Header, Roadmap, Hint & Footer Builders
       ---------------------------------------------------------------------- */
    function renderRoadmapHtml() {
      var items = '';
      for (var i = 0; i < tasks.length; i++) {
        var stepState = 'pending';
        if (state.completed[i]) {
          stepState = 'done';
        } else if (i === state.currentIdx) {
          stepState = 'active';
        }
        var prefix = state.completed[i] ? '✓ ' : '';
        items +=
          '<li class="progress-checklist__item" data-step-state="' + stepState + '">' +
          esc(prefix + tasks[i].stepLabel) +
          '</li>';
      }
      return '<nav class="w2-roadmap" aria-label="Voortgang opdrachten"><ol class="progress-checklist">' + items + '</ol></nav>';
    }

    function renderStationHeaderHtml(task, idx) {
      var hints = Array.isArray(task.hints) ? task.hints : [];
      var canShowHint = hintsEnabled && hints.length > 0;
      var revealed = state.hintRevealedIdx[idx];
      var remaining = maxHints >= 50 ? '' : ' (' + Math.max(0, maxHints - state.hintsUsed) + ')';
      var hintBtnHtml = canShowHint
        ? '<button type="button" class="btn btn-info" data-btn-hint>' +
            svgIcon('info', 18) +
            '<span>' + (isN1 ? 'Hulp / Hint' : 'Hint tonen' + remaining) + '</span>' +
          '</button>'
        : '';

      var hintBoxHtml = '';
      if (canShowHint && revealed >= 0 && hints[revealed]) {
        hintBoxHtml =
          '<div class="w2-hint-box" role="note" aria-live="polite" data-w2-hint-box>' +
          svgIcon('info', 18) +
          '<p><strong>Hint:</strong> ' + esc(hints[revealed]) + '</p>' +
          '</div>';
      }

      return (
        '<div class="w2-station-header">' +
          '<div class="w2-station-header__text">' +
            '<span class="w2-station-kicker">Opdracht ' + (idx + 1) + ' van ' + tasks.length + '</span>' +
            '<h2>' + esc(task.title) + '</h2>' +
            '<p class="w2-station-instruction">' + esc(task.instruction) + '</p>' +
          '</div>' +
          hintBtnHtml +
        '</div>' +
        hintBoxHtml
      );
    }

    function renderFooterHtml(idx) {
      var isDone = state.completed[idx];
      var isLast = idx === tasks.length - 1;
      var completeBanner = '';
      if (isDone) {
        var finalScoreNow = getTotalScore();
        var finalPassed = !isLast || finalScoreNow >= passThreshold;
        var bannerClass = finalPassed ? 'w2-complete-banner' : 'w2-complete-banner w2-complete-banner--warn';
        var bannerMsg;
        if (isLast) {
          if (finalPassed) {
            bannerMsg = isN1
              ? 'Alle opdrachten klaar! Bekijk je certificaat hieronder.'
              : 'Alle 4 opdrachten afgerond! Bekijk je score en ROCvA-certificaat hieronder.';
          } else {
            bannerMsg = isN1
              ? 'Alle opdrachten klaar. Bekijk je eindresultaat hieronder.'
              : 'Alle 4 opdrachten afgerond (' + finalScoreNow + '%). Minimaal ' + passThreshold + '% nodig voor je certificaat — bekijk je eindresultaat hieronder.';
          }
        } else {
          bannerMsg = isN1
            ? 'Goed gedaan! Ga naar de volgende opdracht.'
            : 'Opdracht behaald (' + state.taskScores[idx] + '/25 pt). Ga verder naar de volgende stap.';
        }
        var lastCta = finalPassed
          ? '<button type="button" class="btn btn-success" data-w2-scroll-cert>' + (isN1 ? 'Naar certificaat' : 'Bekijk certificaat') + '</button>'
          : '<button type="button" class="btn btn-secondary" data-w2-scroll-cert>Bekijk eindresultaat</button>';

        completeBanner =
          '<div class="' + bannerClass + '" data-w2-station-complete data-passed="' + (finalPassed ? 'true' : 'false') + '">' +
            '<div class="w2-complete-banner__text">' +
              '<strong>' + esc(tasks[idx].successTitle) + '</strong>' +
              '<span>' + esc(bannerMsg) + '</span>' +
            '</div>' +
            (!isLast
              ? '<button type="button" class="btn btn-primary" data-w2-next-station>' + (isN1 ? 'Volgende opdracht →' : 'Ga verder naar stap ' + (idx + 2) + ' →') + '</button>'
              : lastCta) +
          '</div>';
      }

      var navBtns = '';
      if (idx > 0 || (isDone && !isLast)) {
        navBtns =
          '<div class="w2-stage-footer">' +
            (idx > 0
              ? '<button type="button" class="btn btn-secondary" data-w2-prev-station>← ' + (isN1 ? 'Vorige stap' : 'Vorige opdracht') + '</button>'
              : '<span></span>') +
            (isDone && !isLast
              ? '<button type="button" class="btn btn-primary" data-w2-next-station>' + (isN1 ? 'Volgende stap →' : 'Volgende opdracht →') + '</button>'
              : '') +
          '</div>';
      }
      return completeBanner + navBtns;
    }

    function wireCommonControls(idx) {
      var task = tasks[idx];
      var hintBtn = root.querySelector('[data-btn-hint]');
      if (hintBtn) {
        hintBtn.addEventListener('click', function () {
          var hints = Array.isArray(task.hints) ? task.hints : [];
          if (!hints.length) return;
          if (state.hintRevealedIdx[idx] < hints.length - 1) {
            if (state.hintsUsed >= maxHints && state.hintRevealedIdx[idx] === -1) {
              core.HUD.setFeedback('warning', 'Geen hints meer over', 'Je hebt alle hints gebruikt. Kijk goed naar de uitleg op het scherm.');
              return;
            }
            if (state.hintRevealedIdx[idx] === -1) {
              state.hintsUsed += 1;
            }
            state.hintRevealedIdx[idx] += 1;
          } else {
            state.hintRevealedIdx[idx] = 0;
          }
          core.SoundFX.play('inspect');
          renderStation();
        });
      }

      var nextBtns = root.querySelectorAll('[data-w2-next-station]');
      for (var n = 0; n < nextBtns.length; n++) {
        nextBtns[n].addEventListener('click', function () {
          if (state.currentIdx < tasks.length - 1) {
            cancelCrackAnim();
            core.SoundFX.play('click');
            state.currentIdx += 1;
            renderStation();
          }
        });
      }

      var prevBtn = root.querySelector('[data-w2-prev-station]');
      if (prevBtn) {
        prevBtn.addEventListener('click', function () {
          if (state.currentIdx > 0) {
            cancelCrackAnim();
            core.SoundFX.play('click');
            state.currentIdx -= 1;
            renderStation();
          }
        });
      }

      var scrollCertBtn = root.querySelector('[data-w2-scroll-cert]');
      if (scrollCertBtn && certPanel) {
        scrollCertBtn.addEventListener('click', function () {
          core.SoundFX.play('click');
          if (certPanel.hidden) showCertificatePanel();
          if (typeof certPanel.scrollIntoView === 'function') {
            certPanel.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' });
          }
        });
      }
    }

    /* ----------------------------------------------------------------------
       STATION 1: Password Crack Lab (Canvas 2D)
       ---------------------------------------------------------------------- */
    function renderPasswordLab(task, idx) {
      var st = state.stations[task.id];
      var analysis = analyzePassword(st.value, task, level);

      var laptopBody =
        '<div class="w2-crack-wrap">' +
          '<canvas class="scene-canvas w2-crack-canvas" data-w2-crack-canvas width="640" height="330" role="img" aria-label="Live wachtwoord kraak-simulator en entropiemeter"></canvas>' +
          '<div class="w2-telemetry-strip">' +
            '<div class="w2-metric-pill" data-tone="' + analysis.tone + '" data-w2-pw-verdict-box>' +
              '<span class="w2-metric-pill__label">Status</span>' +
              '<span class="w2-metric-pill__value" data-w2-pw-verdict>' + esc(analysis.verdict) + '</span>' +
            '</div>' +
            '<div class="w2-metric-pill" data-tone="' + analysis.tone + '" data-w2-pw-time-box>' +
              '<span class="w2-metric-pill__label">Kraaktijd (GPU)</span>' +
              '<span class="w2-metric-pill__value" data-w2-pw-cracktime>' + esc(analysis.crackTime) + '</span>' +
            '</div>' +
            '<div class="w2-metric-pill">' +
              '<span class="w2-metric-pill__label">Entropie</span>' +
              '<span class="w2-metric-pill__value" data-w2-pw-entropy>' + analysis.bits + ' bits</span>' +
            '</div>' +
            '<div class="w2-metric-pill">' +
              '<span class="w2-metric-pill__label">Lengte / Doel</span>' +
              '<span class="w2-metric-pill__value" data-w2-pw-length>' + analysis.length + ' / ' + task.minChars + ' tekens</span>' +
            '</div>' +
          '</div>' +
        '</div>';

      var laptopHtml = window.ROCvASVG && window.ROCvASVG.wrapLaptopFrame
        ? window.ROCvASVG.wrapLaptopFrame({
            mode: 'terminal',
            title: isN1 ? 'Wachtwoord Kraak-Lab' : 'Offline GPU Kraak-Lab',
            url: 'lokaal://rocva-wachtwoord-lab',
            isHttps: true,
            screenLabel: 'Lokaal wachtwoord kraak-lab op laptopscherm',
            contentHtml: laptopBody
          })
        : laptopBody;

      var presetsHtml = (task.presets || []).map(function (pr) {
        return (
          '<button type="button" class="btn btn-secondary" data-w2-preset="' + esc(pr.value) + '">' +
            svgIcon('alert', 16) +
            '<span>' + esc(pr.label) + '</span>' +
          '</button>'
        );
      }).join('');

      var seps = [
        { val: '-', label: 'Streepje (-)' },
        { val: ' ', label: 'Spatie' },
        { val: '!', label: 'Uitroepteken (!)' }
      ];
      var sepHtml = seps.map(function (sp) {
        var active = st.separator === sp.val;
        return (
          '<button type="button" class="chip" data-w2-sep="' + esc(sp.val) + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
            esc(sp.label) +
          '</button>'
        );
      }).join('');

      var tilesHtml = (task.wordTiles || []).map(function (tl) {
        var isPicked = st.selectedTiles.indexOf(tl.word) !== -1;
        var trapActive = Boolean(tl.trap && isPicked);
        return (
          '<button type="button" class="option-tile w2-word-tile" data-w2-word-tile="' + esc(tl.word) + '"' +
            ' data-trap="' + (tl.trap ? 'true' : 'false') + '"' +
            ' data-trap-active="' + (trapActive ? 'true' : 'false') + '"' +
            ' aria-pressed="' + (isPicked ? 'true' : 'false') + '">' +
            esc(tl.word) +
          '</button>'
        );
      }).join('');

      var extraHtml = '';
      if (Array.isArray(task.reuseAccounts) && task.reuseAccounts.length) {
        var accCards = task.reuseAccounts.map(function (acc) {
          var sec = Boolean(st.reuseSecured[acc.id]);
          return (
            '<div class="w2-reuse-card" data-secured="' + (sec ? 'true' : 'false') + '">' +
              '<div class="w2-reuse-card__meta">' +
                '<span class="w2-reuse-card__name">' + esc(acc.name) + '</span>' +
                '<span class="w2-reuse-card__pw">' + esc(sec ? acc.newPw + ' (UNIEK ✓)' : acc.oldPw) + '</span>' +
              '</div>' +
              '<button type="button" class="btn ' + (sec ? 'btn-success' : 'btn-secondary') + '" data-w2-unique-account="' + esc(acc.id) + '" aria-pressed="' + (sec ? 'true' : 'false') + '">' +
                svgIcon(sec ? 'check' : 'lock', 16) +
                '<span>' + (sec ? 'Uniek in kluis' : 'Maak uniek') + '</span>' +
              '</button>' +
            '</div>'
          );
        }).join('');
        extraHtml =
          '<div class="w2-subbox">' +
            '<p class="w2-section-label">Wachtwoordmanager (stop hergebruik tegen credential stuffing):</p>' +
            accCards +
          '</div>';
      }

      if (Array.isArray(task.policyToggles) && task.policyToggles.length) {
        var polBtns = task.policyToggles.map(function (pol) {
          var on = Boolean(st.policyState[pol.id]);
          return (
            '<button type="button" class="option-tile w2-policy-btn" data-w2-policy-toggle="' + esc(pol.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
              '<span>' + esc(pol.label) + '</span>' +
              '<span class="w2-switch-pill">' + (on ? 'AAN' : 'UIT') + '</span>' +
            '</button>'
          );
        }).join('');
        extraHtml =
          '<div class="w2-subbox">' +
            '<p class="w2-section-label">Enterprise wachtwoordbeleid (zet legacy uit, zet NCSC-beleid aan):</p>' +
            polBtns +
          '</div>';
      }

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          '<div class="scene-workspace">' +
            '<div class="scene-stage">' + laptopHtml + '</div>' +
            '<div class="scene-panel">' +
              '<div class="w2-ncsc-notice" role="note">' +
                svgIcon('info', 18) +
                '<span>' + esc(task.ncscWarning) + '</span>' +
              '</div>' +
              '<div class="panel-card">' +
                '<p class="w2-section-label">' + (isN1 ? 'Stap 1: Test een zwak voorbeeld' : '1. Test zwakke voorbeelden op het GPU-canvas') + '</p>' +
                '<div class="btn-group">' +
                  presetsHtml +
                  '<button type="button" class="btn btn-dark" data-w2-run-crack>' + svgIcon('search', 16) + '<span>' + (isN1 ? 'Test snelheid' : 'Test kraaksnelheid') + '</span></button>' +
                '</div>' +
              '</div>' +
              '<div class="panel-card">' +
                '<div class="form-field">' +
                  '<label class="form-label" for="w2-pw-input">' + (isN1 ? 'Stap 2: Bouw of typ je oefen-wachtwoordzin' : '2. Wachtwoordzin-bouwer (≥' + task.minChars + ' tekens, ' + task.minWords + '+ losse woorden)') + '</label>' +
                  '<div class="w2-input-row">' +
                    '<input id="w2-pw-input" type="text" class="input w2-pw-input" data-w2-pw-input autocomplete="off" spellcheck="false" value="' + esc(st.value) + '" placeholder="' + esc(isN1 ? 'Klik woorden of typ een zin...' : 'Typ oefen-wachtwoordzin of klik woordtegels...') + '">' +
                    '<button type="button" class="btn btn-secondary" data-w2-pw-clear>' + (isN1 ? 'Wissen' : 'Leegmaken') + '</button>' +
                  '</div>' +
                '</div>' +
                '<div class="w2-sep-row" style="margin-top: 10px;">' +
                  '<span class="form-hint">' + (isN1 ? 'Teken tussen woorden:' : 'Scheidingsteken:') + '</span>' +
                  sepHtml +
                '</div>' +
                '<div class="w2-tile-grid" style="margin-top: 10px;">' + tilesHtml + '</div>' +
              '</div>' +
              extraHtml +
              '<div class="btn-group">' +
                '<button type="button" class="btn btn-primary" data-w2-verify-pw>' + svgIcon('lock', 18) + '<span>' + (isN1 ? 'Controleer wachtwoordzin' : 'Controleer &amp; vergrendel kluis') + '</span></button>' +
              '</div>' +
            '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      var canvas = root.querySelector('[data-w2-crack-canvas]');
      var pwInput = root.querySelector('[data-w2-pw-input]');

      function syncTelemetryAndCanvas(animate) {
        var curVal = st.value;
        var res = analyzePassword(curVal, task, level);
        var elVerdict = root.querySelector('[data-w2-pw-verdict]');
        var elTime = root.querySelector('[data-w2-pw-cracktime]');
        var elEnt = root.querySelector('[data-w2-pw-entropy]');
        var elLen = root.querySelector('[data-w2-pw-length]');
        var boxV = root.querySelector('[data-w2-pw-verdict-box]');
        var boxT = root.querySelector('[data-w2-pw-time-box]');
        if (elVerdict) elVerdict.textContent = res.verdict;
        if (elTime) elTime.textContent = res.crackTime;
        if (elEnt) elEnt.textContent = res.bits + ' bits';
        if (elLen) elLen.textContent = res.length + ' / ' + task.minChars + ' tekens';
        if (boxV) boxV.setAttribute('data-tone', res.tone);
        if (boxT) boxT.setAttribute('data-tone', res.tone);

        cancelCrackAnim();
        // Always draw complete live frame immediately so first paint & fast inputs reflect exact verdict!
        drawCrackCanvas(canvas, res, 1, curVal, level);

        if (animate && !prefersReducedMotion() && typeof window.requestAnimationFrame === 'function') {
          var startTs = null;
          var duration = 620;
          function step(ts) {
            if (startTs === null) startTs = ts;
            var elapsed = ts - startTs;
            var prog = Math.min(1, elapsed / duration);
            drawCrackCanvas(canvas, res, prog, curVal, level);
            if (prog < 1) {
              activeRafId = window.requestAnimationFrame(step);
            } else {
              activeRafId = null;
            }
          }
          activeRafId = window.requestAnimationFrame(step);
        }
        return res;
      }

      // Draw synchronously on mount (never blank!)
      syncTelemetryAndCanvas(false);

      if (pwInput) {
        pwInput.addEventListener('input', function () {
          st.value = pwInput.value;
          // Sync tile pressed indicators to match typed text
          var lowerVal = st.value.toLowerCase();
          var newSel = [];
          var tileEls = root.querySelectorAll('[data-w2-word-tile]');
          for (var ti = 0; ti < tileEls.length; ti++) {
            var w = tileEls[ti].getAttribute('data-w2-word-tile') || '';
            var present = lowerVal.indexOf(w.toLowerCase()) !== -1;
            tileEls[ti].setAttribute('aria-pressed', present ? 'true' : 'false');
            if (present) {
              newSel.push(w);
              if (tileEls[ti].getAttribute('data-trap') === 'true') {
                tileEls[ti].setAttribute('data-trap-active', 'true');
              }
            } else {
              tileEls[ti].setAttribute('data-trap-active', 'false');
            }
          }
          st.selectedTiles = newSel;
          syncTelemetryAndCanvas(false);
        });
      }

      var presetBtns = root.querySelectorAll('[data-w2-preset]');
      for (var pi = 0; pi < presetBtns.length; pi++) {
        presetBtns[pi].addEventListener('click', function () {
          var val = this.getAttribute('data-w2-preset') || '';
          st.value = val;
          st.selectedTiles = [];
          var tileElsReset = root.querySelectorAll('[data-w2-word-tile]');
          for (var tr = 0; tr < tileElsReset.length; tr++) {
            tileElsReset[tr].setAttribute('aria-pressed', 'false');
            tileElsReset[tr].setAttribute('data-trap-active', 'false');
          }
          if (pwInput) pwInput.value = val;
          var res = syncTelemetryAndCanvas(true);
          core.SoundFX.play('alert');
          var note = res.reason;
          for (var j = 0; j < (task.presets || []).length; j++) {
            if (task.presets[j].value === val && task.presets[j].note) {
              note = task.presets[j].note;
            }
          }
          core.HUD.setFeedback('warning', val + ': ' + res.crackTime, note, 'Hof van Twente (2020)');
        });
      }

      var runBtn = root.querySelector('[data-w2-run-crack]');
      if (runBtn) {
        runBtn.addEventListener('click', function () {
          if (!st.value) {
            st.value = 'Welkom2020';
            if (pwInput) pwInput.value = st.value;
          }
          var res = syncTelemetryAndCanvas(true);
          core.SoundFX.play(res.isStrong ? 'success' : 'inspect');
          core.HUD.setFeedback(
            res.isStrong ? 'success' : 'warning',
            'Kraak-test: ' + res.verdict,
            res.reason
          );
        });
      }

      var clearBtn = root.querySelector('[data-w2-pw-clear]');
      if (clearBtn) {
        clearBtn.addEventListener('click', function () {
          core.SoundFX.play('click');
          st.value = '';
          st.selectedTiles = [];
          renderStation();
        });
      }

      var sepBtns = root.querySelectorAll('[data-w2-sep]');
      for (var si = 0; si < sepBtns.length; si++) {
        sepBtns[si].addEventListener('click', function () {
          core.SoundFX.play('click');
          st.separator = this.getAttribute('data-w2-sep') || '-';
          if (st.selectedTiles.length > 0) {
            st.value = st.selectedTiles.join(st.separator);
          }
          renderStation();
        });
      }

      var wordBtns = root.querySelectorAll('[data-w2-word-tile]');
      for (var wi = 0; wi < wordBtns.length; wi++) {
        wordBtns[wi].addEventListener('click', function () {
          var word = this.getAttribute('data-w2-word-tile') || '';
          var isTrap = this.getAttribute('data-trap') === 'true';
          var pos = st.selectedTiles.indexOf(word);
          if (pos === -1) {
            st.selectedTiles.push(word);
          } else {
            st.selectedTiles.splice(pos, 1);
          }
          st.value = st.selectedTiles.join(st.separator);
          if (pwInput) pwInput.value = st.value;
          var res = syncTelemetryAndCanvas(false);
          if (isTrap && pos === -1) {
            core.SoundFX.play('alert');
            var reason = res.reason;
            for (var wt = 0; wt < task.wordTiles.length; wt++) {
              if (task.wordTiles[wt].word === word && task.wordTiles[wt].trapReason) {
                reason = task.wordTiles[wt].trapReason;
              }
            }
            core.HUD.setFeedback('warning', 'Valkuil-tegel: ' + word, reason);
          } else {
            core.SoundFX.play('click');
          }
          renderStation();
        });
      }

      var uniqBtns = root.querySelectorAll('[data-w2-unique-account]');
      for (var ui = 0; ui < uniqBtns.length; ui++) {
        uniqBtns[ui].addEventListener('click', function () {
          var aid = this.getAttribute('data-w2-unique-account');
          st.reuseSecured[aid] = true;
          core.SoundFX.play('success');
          core.HUD.setFeedback(
            'info',
            'Uniek wachtwoord opgeslagen',
            'Dit account heeft nu een eigen unieke wachtwoordzin in de wachtwoordmanager.'
          );
          renderStation();
        });
      }

      var polBtns = root.querySelectorAll('[data-w2-policy-toggle]');
      for (var pli = 0; pli < polBtns.length; pli++) {
        polBtns[pli].addEventListener('click', function () {
          var pid = this.getAttribute('data-w2-policy-toggle');
          st.policyState[pid] = !st.policyState[pid];
          core.SoundFX.play('click');
          renderStation();
        });
      }

      var verifyBtn = root.querySelector('[data-w2-verify-pw]');
      if (verifyBtn) {
        verifyBtn.addEventListener('click', function () {
          var res = syncTelemetryAndCanvas(true);
          if (!res.isStrong) {
            recordError(
              idx,
              isN1 ? 'Wachtwoord nog te zwak' : 'Wachtwoordzin voldoet nog niet',
              res.empty
                ? (isN1 ? 'Klik eerst op 3 losse woorden.' : 'Bouw of typ eerst een sterke wachtwoordzin.')
                : res.reason,
              'NCSC wachtwoordrichtlijn'
            );
            return;
          }

          if (Array.isArray(task.reuseAccounts) && task.reuseAccounts.length) {
            for (var r = 0; r < task.reuseAccounts.length; r++) {
              if (!st.reuseSecured[task.reuseAccounts[r].id]) {
                recordError(
                  idx,
                  'Nog hergebruikte wachtwoorden!',
                  'Maak eerst alle 3 accounts uniek in de wachtwoordmanager tegen credential stuffing.',
                  'Credential stuffing voorkomen'
                );
                return;
              }
            }
          }

          if (Array.isArray(task.policyToggles) && task.policyToggles.length) {
            for (var p = 0; p < task.policyToggles.length; p++) {
              var pol = task.policyToggles[p];
              if (Boolean(st.policyState[pol.id]) !== Boolean(pol.required)) {
                recordError(
                  idx,
                  'Enterprise wachtwoordbeleid onjuist',
                  pol.whyWrong,
                  'NCSC FS-2015-02'
                );
                return;
              }
            }
          }

          completeTask(idx);
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       STATION 2 (N1-N3): SVG 2FA Authenticator & Scam Defense
       ---------------------------------------------------------------------- */
    function renderMfaDefense(task, idx) {
      var st = state.stations[task.id];
      var phoneInner =
        buildMfaPhoneSvg(task, st) +
        '<div class="w2-phone-note">' +
          esc(st.phase === 'pair'
            ? (isN1 ? 'Kies 2 verschillende soorten sleutels.' : 'Koppel 2 verschillende categorieën: weet / hebt / bent.')
            : (st.phase === 'confirm'
              ? (isN1 ? 'Klik de juiste 6 cijfers om te koppelen.' : 'Bevestig de 6-cijferige code van je authenticator.')
              : (st.phase === 'prompts' && task.prompts[st.promptIdx]
                ? task.prompts[st.promptIdx].message
                : 'Alle inlogverzoeken afgehandeld!'))) +
        '</div>';

      var phoneHtml = window.ROCvASVG && window.ROCvASVG.wrapSmartphoneFrame
        ? window.ROCvASVG.wrapSmartphoneFrame({
            carrier: 'KPN 5G',
            time: '14:22',
            battery: '86%',
            appTitle: 'ROCvA Authenticator',
            appSubtitle: task.phoneSubtitle || '2FA Beveiliging',
            appColor: '#1B1918',
            screenLabel: 'Simulatie smartphone met 2FA authenticator',
            contentHtml: phoneInner
          })
        : phoneInner;

      var rightHtml = '';
      if (st.phase === 'pair') {
        var factorCards = task.factors.map(function (fac) {
          var pressed = st.selectedFactors.indexOf(fac.id) !== -1;
          return (
            '<button type="button" class="option-tile w2-factor-tile" data-w2-factor-tile="' + esc(fac.id) + '" data-category="' + esc(fac.category) + '" aria-pressed="' + (pressed ? 'true' : 'false') + '">' +
              '<span class="w2-factor-tile__cat">' + esc('Iets wat je ' + fac.category) + '</span>' +
              '<span>' + esc(fac.label) + '</span>' +
            '</button>'
          );
        }).join('');
        rightHtml =
          '<div class="panel-card">' +
            '<h3>' + (isN1 ? 'Stap A: Kies 2 soorten sleutels' : 'Fase 1: Koppel 2 verschillende authenticatiefactoren') + '</h3>' +
            '<p class="form-hint">' + (isN1 ? 'Kies 2 tegels uit verschillende groepen.' : 'Twee keer "weet" is géén echte 2FA. Kies twee verschillende categorieën.') + '</p>' +
            '<div class="w2-factor-grid" style="margin-top: 10px;">' + factorCards + '</div>' +
            '<div class="btn-group" style="margin-top: 12px;">' +
              '<button type="button" class="btn btn-primary" data-w2-pair-factors>' + svgIcon('lock', 18) + '<span>' + (isN1 ? 'Koppel 2FA' : 'Koppel 2FA-factoren') + '</span></button>' +
            '</div>' +
          '</div>';
      } else if (st.phase === 'confirm') {
        var code = String(task.pairingCode || '482917');
        var codeChoices = ['391402', code, '804215'];
        var codeBtns = codeChoices.map(function (c) {
          var disp = c.replace(/^(\d{3})(\d{3})$/, '$1 $2');
          return '<button type="button" class="btn btn-secondary" data-w2-pair-code="' + esc(c) + '">' + esc(disp) + '</button>';
        }).join('');
        rightHtml =
          '<div class="panel-card">' +
            '<h3>' + (isN1 ? 'Stap B: Bevestig de code' : 'Bevestig 6-cijferige koppelcode') + '</h3>' +
            '<p>' + (isN1 ? 'Kijk op het telefoonscherm. Klik op dezelfde 6 cijfers.' : 'Selecteer de exacte 6-cijferige TOTP-code die op je telefoonscherm staat.') + '</p>' +
            '<div class="btn-group" style="margin-top: 10px;">' + codeBtns + '</div>' +
          '</div>';
      } else if (st.phase === 'prompts') {
        var pr = task.prompts[st.promptIdx];
        var inspMap = st.inspected[pr.id] || {};
        var inspBtns = (pr.inspectItems || []).map(function (item) {
          var opened = Boolean(inspMap[item.key]);
          return (
            '<button type="button" class="inspectable-target' + (opened ? ' is-inspected' : '') + '" data-w2-inspect-mfa="' + esc(item.key) + '" aria-pressed="' + (opened ? 'true' : 'false') + '">' +
              svgIcon('search', 16) +
              '<span>' + esc(item.label) + '</span>' +
            '</button>'
          );
        }).join('');

        var revealedClues = '';
        for (var ci = 0; ci < (pr.inspectItems || []).length; ci++) {
          var it = pr.inspectItems[ci];
          if (inspMap[it.key]) {
            revealedClues += '<div class="w2-inspect-card"><strong>' + esc(it.label) + ':</strong> ' + esc(it.detail) + '</div>';
          }
        }

        rightHtml =
          '<div class="w2-prompt-card">' +
            '<h3>' + esc((isN1 ? 'Melding ' : 'Inkomend verzoek ') + (st.promptIdx + 1) + ' van ' + task.prompts.length + ': ' + pr.app) + '</h3>' +
            (pr.urgentBanner ? '<div class="w2-prompt-alert">' + svgIcon('alert', 16) + '<span>' + esc(pr.urgentBanner) + '</span></div>' : '') +
            '<p>' + esc(pr.message) + '</p>' +
            '<div>' +
              '<p class="w2-section-label">' + (isN1 ? 'Check eerst de gegevens:' : 'Inspecteer eerst de details (klik om te openen):') + '</p>' +
              '<div class="btn-group">' + inspBtns + '</div>' +
            '</div>' +
            (revealedClues ? '<div class="w2-inspect-results">' + revealedClues + '</div>' : '') +
            '<div>' +
              '<p class="w2-section-label">' + (isN1 ? 'Wat doe je?' : 'Kies jouw actie:') + '</p>' +
              '<div class="btn-group">' +
                '<button type="button" class="btn btn-success" data-w2-mfa-action="approve">' + svgIcon('check', 16) + '<span>Goedkeuren</span></button>' +
                '<button type="button" class="btn btn-danger" data-w2-mfa-action="block">' + svgIcon('shield', 16) + '<span>' + (isN1 ? 'Weigeren' : 'Weigeren &amp; blokkeren') + '</span></button>' +
                '<button type="button" class="btn btn-dark" data-w2-mfa-action="hangup">' + svgIcon('phone', 16) + '<span>' + (isN1 ? 'Ophangen &amp; geen code geven' : 'Ophangen &amp; nooit code delen') + '</span></button>' +
              '</div>' +
            '</div>' +
          '</div>';
      } else if (st.phase === 'upgrade') {
        var upgBtns = (task.upgradeOptions || []).map(function (opt) {
          var on = Boolean(st.upgradeSelected[opt.id]);
          return (
            '<button type="button" class="option-tile w2-policy-btn" data-w2-passkey-toggle="' + esc(opt.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
              '<span>' + esc(opt.label) + '</span>' +
              '<span class="w2-switch-pill">' + (on ? 'ACTIEF ✓' : 'AANZETTEN') + '</span>' +
            '</button>'
          );
        }).join('');
        rightHtml =
          '<div class="panel-card">' +
            '<h3>MFA-Fatigue structureel stoppen (Passkey &amp; ICT)</h3>' +
            '<p>Je hebt de push-bombing geweigerd. Activeer beide vervolgmaatregelen om herhaling te voorkomen:</p>' +
            '<div class="w2-hardening-list" style="margin-top: 10px;">' + upgBtns + '</div>' +
            '<div class="btn-group" style="margin-top: 12px;">' +
              '<button type="button" class="btn btn-primary" data-w2-verify-mfa-upgrade>' + svgIcon('shield', 18) + '<span>2FA-verdediging afronden</span></button>' +
            '</div>' +
          '</div>';
      } else {
        rightHtml =
          '<div class="panel-card">' +
            '<h3>' + esc(task.successTitle) + '</h3>' +
            '<p>' + esc(task.successExplanation) + '</p>' +
          '</div>';
      }

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          '<div class="scene-workspace">' +
            '<div class="scene-stage">' + phoneHtml + '</div>' +
            '<div class="scene-panel">' + rightHtml + '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      // Wire Phase 1 factor tiles
      var facBtns = root.querySelectorAll('[data-w2-factor-tile]');
      for (var fi = 0; fi < facBtns.length; fi++) {
        facBtns[fi].addEventListener('click', function () {
          var fid = this.getAttribute('data-w2-factor-tile');
          var pos = st.selectedFactors.indexOf(fid);
          if (pos !== -1) {
            st.selectedFactors.splice(pos, 1);
          } else {
            if (st.selectedFactors.length >= 2) st.selectedFactors.shift();
            st.selectedFactors.push(fid);
          }
          core.SoundFX.play('click');
          renderStation();
        });
      }

      var pairBtn = root.querySelector('[data-w2-pair-factors]');
      if (pairBtn) {
        pairBtn.addEventListener('click', function () {
          if (st.selectedFactors.length < 2) {
            recordError(
              idx,
              isN1 ? 'Kies 2 sleutels' : 'Selecteer eerst 2 factoren',
              isN1 ? 'Kies twee verschillende soorten sleutels voor 2FA.' : 'Kies twee factoren uit verschillende categorieën (weet, hebt of bent).'
            );
            return;
          }
          var cats = [];
          for (var s = 0; s < st.selectedFactors.length; s++) {
            for (var f = 0; f < task.factors.length; f++) {
              if (task.factors[f].id === st.selectedFactors[s]) cats.push(task.factors[f].category);
            }
          }
          if (cats[0] === cats[1]) {
            recordError(
              idx,
              isN1 ? 'Dat is geen echte 2FA' : 'Zelfde categorie gekozen (' + cats[0] + ' + ' + cats[1] + ')',
              isN1
                ? 'Kies twee verschillende groepen. Niet twee keer iets wat je weet.'
                : 'Dat zijn allebei factoren die je ' + cats[0].toUpperCase() + '. Echte 2FA combineert twee verschillende soorten factoren!',
              'DTC 2FA-factsheet'
            );
            return;
          }
          st.phase = 'confirm';
          core.SoundFX.play('success');
          core.HUD.setFeedback(
            'info',
            isN1 ? 'Goede keuze! Bevestig de code.' : 'Factoren gekoppeld — bevestig TOTP-code',
            isN1 ? 'Klik nu op dezelfde 6 cijfers als op de telefoon.' : 'Kies de 6-cijferige code die je authenticator-app toont.'
          );
          renderStation();
        });
      }

      var codeBtns = root.querySelectorAll('[data-w2-pair-code]');
      for (var ci2 = 0; ci2 < codeBtns.length; ci2++) {
        codeBtns[ci2].addEventListener('click', function () {
          var chosen = this.getAttribute('data-w2-pair-code');
          if (chosen !== String(task.pairingCode || '482917')) {
            recordError(
              idx,
              isN1 ? 'Verkeerde code gekozen' : 'Code komt niet overeen',
              isN1 ? 'Kijk op het scherm links. Klik op dezelfde 6 cijfers.' : 'Controleer de 6-cijferige code op het smartphonescherm links.'
            );
            return;
          }
          st.phase = 'prompts';
          st.promptIdx = 0;
          core.SoundFX.play('ring');
          core.HUD.setFeedback(
            'info',
            isN1 ? '2FA staat aan! Let op de melding.' : '2FA actief — inkomende melding!',
            isN1 ? 'Check eerst de gegevens. Kies daarna wat je doet.' : 'Inspecteer eerst de details voordat je goedkeurt of weigert.'
          );
          renderStation();
        });
      }

      var inspBtns = root.querySelectorAll('[data-w2-inspect-mfa]');
      for (var ii = 0; ii < inspBtns.length; ii++) {
        inspBtns[ii].addEventListener('click', function () {
          var prCur = task.prompts[st.promptIdx];
          var k = this.getAttribute('data-w2-inspect-mfa');
          if (!st.inspected[prCur.id]) st.inspected[prCur.id] = {};
          st.inspected[prCur.id][k] = true;
          core.SoundFX.play('inspect');
          renderStation();
        });
      }

      var actBtns = root.querySelectorAll('[data-w2-mfa-action]');
      for (var ai = 0; ai < actBtns.length; ai++) {
        actBtns[ai].addEventListener('click', function (ev) {
          if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
            return;
          }
          if (ev.detail <= 1) {
            state.lastAutoAdvanceTs = 0;
          }
          var prCur = task.prompts[st.promptIdx];
          var action = this.getAttribute('data-w2-mfa-action');
          var inspKeys = Object.keys(st.inspected[prCur.id] || {});
          if (inspKeys.length === 0) {
            recordError(
              idx,
              isN1 ? 'Eerst checken!' : 'Eerst inspecteren, dan beslissen!',
              isN1 ? 'Klik eerst op een Check-knop. Kijk wie er inlogt.' : 'Inspecteer eerst minstens één detail (locatie/apparaat/afzender) voordat je reageert.',
              'Basisregel 1: Eerst checken, dan klikken'
            );
            return;
          }
          if (action !== prCur.correctAction) {
            recordError(idx, isN1 ? 'Onveilige keuze' : 'Verkeerde reactie op 2FA-verzoek', prCur.wrongFeedback, 'Basisregel 5');
            return;
          }
          core.SoundFX.play('success');
          core.HUD.setFeedback('success', isN1 ? 'Goed gedaan!' : 'Juiste 2FA-beslissing', prCur.okFeedback, 'Basisregel 5');
          if (st.promptIdx < task.prompts.length - 1) {
            st.promptIdx += 1;
            state.lastAutoAdvanceTs = Date.now();
            renderStation();
          } else if (Array.isArray(task.upgradeOptions) && task.upgradeOptions.length) {
            st.phase = 'upgrade';
            state.lastAutoAdvanceTs = Date.now();
            renderStation();
          } else {
            st.phase = 'done';
            completeTask(idx);
          }
        });
      }

      var upgBtns = root.querySelectorAll('[data-w2-passkey-toggle]');
      for (var ui2 = 0; ui2 < upgBtns.length; ui2++) {
        upgBtns[ui2].addEventListener('click', function (ev) {
          if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
            return;
          }
          if (ev.detail <= 1) {
            state.lastAutoAdvanceTs = 0;
          }
          var oid = this.getAttribute('data-w2-passkey-toggle');
          st.upgradeSelected[oid] = !st.upgradeSelected[oid];
          core.SoundFX.play('click');
          renderStation();
        });
      }

      var verUpgBtn = root.querySelector('[data-w2-verify-mfa-upgrade]');
      if (verUpgBtn) {
        verUpgBtn.addEventListener('click', function (ev) {
          if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
            return;
          }
          if (ev.detail <= 1) {
            state.lastAutoAdvanceTs = 0;
          }
          for (var u = 0; u < (task.upgradeOptions || []).length; u++) {
            if (!st.upgradeSelected[task.upgradeOptions[u].id]) {
              recordError(
                idx,
                'Vervolgmaatregel ontbreekt',
                'Activeer zowel de overstap naar Passkey/Number-Matching als het melden bij ICT en roteren van je wachtwoord.',
                'MFA-Fatigue verdediging'
              );
              return;
            }
          }
          st.phase = 'done';
          completeTask(idx);
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       STATION 2 (N4): Enterprise RDP & M365 Hardening
       ---------------------------------------------------------------------- */
    function renderEnterpriseHardening(task, idx) {
      var st = state.stations[task.id];
      var swCards = task.switches.map(function (s) {
        var on = Boolean(st.switches[s.id]);
        return (
          '<button type="button" class="option-tile w2-hardening-card" data-w2-hardening-toggle="' + esc(s.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
            '<span class="w2-hardening-card__body">' +
              '<span class="w2-hardening-card__title">' + esc(s.title) + '</span>' +
              '<span class="w2-hardening-card__detail">' + esc(s.detail + ' (' + s.incidentRef + ')') + '</span>' +
            '</span>' +
            '<span class="w2-switch-pill">' + (on ? 'AAN' : 'UIT') + '</span>' +
          '</button>'
        );
      }).join('');

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          '<div class="scene-workspace">' +
            '<div class="scene-stage"><div class="scene-frame" style="padding: 10px;">' + buildEnterpriseTopologySvg(task, st) + '</div></div>' +
            '<div class="scene-panel">' +
              '<div class="panel-card">' +
                '<p class="w2-section-label">Hardening-schakelaars (zet noodzakelijke beveiliging AAN, laat valkuilen UIT):</p>' +
                '<div class="w2-hardening-list">' + swCards + '</div>' +
                '<div class="btn-group" style="margin-top: 12px;">' +
                  '<button type="button" class="btn btn-primary" data-w2-verify-hardening>' + svgIcon('shield', 18) + '<span>Controleer hardening-configuratie</span></button>' +
                '</div>' +
              '</div>' +
            '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      var btns = root.querySelectorAll('[data-w2-hardening-toggle]');
      for (var i = 0; i < btns.length; i++) {
        btns[i].addEventListener('click', function () {
          var sid = this.getAttribute('data-w2-hardening-toggle');
          st.switches[sid] = !st.switches[sid];
          core.SoundFX.play('click');
          renderStation();
        });
      }

      var verBtn = root.querySelector('[data-w2-verify-hardening]');
      if (verBtn) {
        verBtn.addEventListener('click', function () {
          for (var s = 0; s < task.switches.length; s++) {
            var sw = task.switches[s];
            var cur = Boolean(st.switches[sw.id]);
            if (cur !== Boolean(sw.requiredOn)) {
              recordError(idx, 'Hardening nog niet veilig', sw.feedbackIfWrong, sw.incidentRef);
              return;
            }
          }
          completeTask(idx);
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       STATION 3 (N1-N2): Interactive SVG School / Stage-PC Hygiene
       ---------------------------------------------------------------------- */
    function renderPcHygiene(task, idx) {
      var st = state.stations[task.id];
      var selectedHazard = task.hazards[0];
      for (var i = 0; i < task.hazards.length; i++) {
        if (task.hazards[i].id === st.selectedId) {
          selectedHazard = task.hazards[i];
          break;
        }
      }

      var listBtns = task.hazards.map(function (hz, hIdx) {
        var done = Boolean(st.fixed[hz.id]);
        var active = selectedHazard.id === hz.id;
        return (
          '<button type="button" class="option-tile w2-hazard-tab" data-w2-pc-select="' + esc(hz.id) + '" data-fixed="' + (done ? 'true' : 'false') + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
            '<span>' + esc((hIdx + 1) + '. ' + hz.label) + '</span>' +
            '<span class="w2-switch-pill">' + (done ? 'VEILIG ✓' : 'OPEN') + '</span>' +
          '</button>'
        );
      }).join('');

      var isSelDone = Boolean(st.fixed[selectedHazard.id]);
      var actionBox = isSelDone
        ? '<div class="w2-hazard-action-box"><strong>' + esc(selectedHazard.label) + ' — veilig opgelost!</strong><p>' + esc(selectedHazard.safeFeedback) + '</p></div>'
        : '<div class="w2-hazard-action-box">' +
            '<h3>' + esc(selectedHazard.statusTitle) + '</h3>' +
            '<div class="btn-group">' +
              '<button type="button" class="btn btn-success" data-w2-pc-action="safe">' + svgIcon('check', 16) + '<span>' + esc(selectedHazard.safeActionLabel) + '</span></button>' +
              '<button type="button" class="btn btn-secondary" data-w2-pc-action="trap">' + svgIcon('warning', 16) + '<span>' + esc(selectedHazard.trapActionLabel) + '</span></button>' +
            '</div>' +
          '</div>';

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          '<div class="scene-workspace">' +
            '<div class="scene-stage"><div class="scene-frame" style="padding: 8px;">' + buildPcHygieneSvg(task, st) + '</div></div>' +
            '<div class="scene-panel">' +
              '<div class="panel-card">' +
                '<p class="w2-section-label">' + (isN1 ? 'Kies een punt op het scherm:' : 'Gevonden risico\'s op het werkstation:') + '</p>' +
                '<div class="w2-hazard-list">' + listBtns + '</div>' +
              '</div>' +
              actionBox +
            '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      function selectHazard(hid) {
        st.selectedId = hid;
        core.SoundFX.play('inspect');
        renderStation();
      }

      var svgSpots = root.querySelectorAll('[data-pc-hotspot]');
      for (var si = 0; si < svgSpots.length; si++) {
        svgSpots[si].addEventListener('click', function () {
          selectHazard(this.getAttribute('data-pc-hotspot'));
        });
        svgSpots[si].addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' || ev.key === ' ') {
            ev.preventDefault();
            selectHazard(this.getAttribute('data-pc-hotspot'));
          }
        });
      }

      var tabBtns = root.querySelectorAll('[data-w2-pc-select]');
      for (var ti = 0; ti < tabBtns.length; ti++) {
        tabBtns[ti].addEventListener('click', function () {
          selectHazard(this.getAttribute('data-w2-pc-select'));
        });
      }

      var actBtns = root.querySelectorAll('[data-w2-pc-action]');
      for (var ai = 0; ai < actBtns.length; ai++) {
        actBtns[ai].addEventListener('click', function (ev) {
          if (ev.detail > 1 && state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
            return;
          }
          if (ev.detail <= 1) {
            state.lastAutoAdvanceTs = 0;
          }
          var choice = this.getAttribute('data-w2-pc-action');
          if (choice === 'trap') {
            recordError(idx, isN1 ? 'Niet veilig!' : 'Onveilige school-pc gewoonte', selectedHazard.trapFeedback, 'HALT School-PC regel');
            return;
          }
          st.fixed[selectedHazard.id] = true;
          core.SoundFX.play('success');
          core.HUD.setFeedback('success', isN1 ? 'Goed opgelost!' : 'Risico opgelost', selectedHazard.safeFeedback, 'HALT School-PC regel');

          // Advance focus to next unfixed hazard if any
          var allDone = true;
          for (var j = 0; j < task.hazards.length; j++) {
            if (!st.fixed[task.hazards[j].id]) {
              st.selectedId = task.hazards[j].id;
              allDone = false;
              break;
            }
          }
          if (allDone) {
            completeTask(idx);
          } else {
            state.lastAutoAdvanceTs = Date.now();
            renderStation();
          }
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       STATION 3 (N3): Hijacked Account Cleanup Desk
       ---------------------------------------------------------------------- */
    function renderAccountCleanup(task, idx) {
      var st = state.stations[task.id];

      var breachHtml = st.breachScanned
        ? '<div class="w2-inspect-results">' +
            task.breaches.map(function (b) {
              return '<div class="w2-inspect-card"><strong>' + esc(b.source) + ' (' + esc(b.year) + '):</strong> ' + esc(b.exposed) + '</div>';
            }).join('') +
          '</div>'
        : '<button type="button" class="btn btn-info" data-w2-breach-scan>' + svgIcon('search', 16) + '<span>Scan ' + esc(task.accountEmail) + ' op Checkjehack.nl</span></button>';

      var sessionsHtml = task.sessions.map(function (s) {
        var revoked = Boolean(st.revokedSessions[s.id]);
        return (
          '<div class="w2-cleanup-row" data-state="' + (revoked ? 'removed' : 'active') + '">' +
            '<div class="w2-cleanup-row__text">' +
              '<strong>' + esc(s.device) + ' — ' + esc(s.location) + '</strong>' +
              '<span class="w2-cleanup-row__sub">IP: ' + esc(s.ip) + ' • ' + esc(s.time) + (revoked ? ' • INGETROKKEN ✓' : '') + '</span>' +
            '</div>' +
            '<button type="button" class="btn ' + (revoked ? 'btn-success' : 'btn-danger') + '" data-w2-session-toggle="' + esc(s.id) + '" aria-pressed="' + (revoked ? 'true' : 'false') + '">' +
              esc(revoked ? 'Ingetrokken ✓' : 'Sessie intrekken') +
            '</button>' +
          '</div>'
        );
      }).join('');

      var rulesHtml = task.rules.map(function (r) {
        var deleted = Boolean(st.deletedRules[r.id]);
        return (
          '<div class="w2-cleanup-row" data-state="' + (deleted ? 'removed' : 'active') + '">' +
            '<div class="w2-cleanup-row__text">' +
              '<strong>' + esc(r.label) + '</strong>' +
              '<span class="w2-cleanup-row__sub">Doel: ' + esc(r.target) + (deleted ? ' • VERWIJDERD ✓' : '') + '</span>' +
            '</div>' +
            '<button type="button" class="btn ' + (deleted ? 'btn-success' : 'btn-danger') + '" data-w2-rule-toggle="' + esc(r.id) + '" aria-pressed="' + (deleted ? 'true' : 'false') + '">' +
              esc(deleted ? 'Verwijderd ✓' : 'Regel verwijderen') +
            '</button>' +
          '</div>'
        );
      }).join('');

      var consoleBody =
        '<div class="w2-cleanup-screen">' +
          '<div class="w2-cleanup-group">' +
            '<p class="w2-section-label">1. Datalek-check via Checkjehack.nl</p>' +
            breachHtml +
          '</div>' +
          '<div class="w2-cleanup-group">' +
            '<p class="w2-section-label">2. Actieve sessies (trek alleen onbekende sessies in!)</p>' +
            sessionsHtml +
          '</div>' +
          '<div class="w2-cleanup-group">' +
            '<p class="w2-section-label">3. Inbox doorstuurregels (verwijder alleen kwaadaardige doorstuurregels!)</p>' +
            rulesHtml +
          '</div>' +
          '<div class="w2-cleanup-group">' +
            '<p class="w2-section-label">4. Herstel-e-mailadres &amp; 5. Wachtwoord + 2FA</p>' +
            '<div class="w2-cleanup-row" data-state="' + (st.recoveryRemoved ? 'removed' : 'active') + '">' +
              '<div class="w2-cleanup-row__text">' +
                '<strong>' + esc(st.recoveryRemoved ? 'Onbekend hersteladres verwijderd ✓' : task.rogueRecovery.email) + '</strong>' +
                '<span class="w2-cleanup-row__sub">' + esc(task.rogueRecovery.addedAt) + '</span>' +
              '</div>' +
              '<button type="button" class="btn ' + (st.recoveryRemoved ? 'btn-success' : 'btn-danger') + '" data-w2-recovery-remove aria-pressed="' + (st.recoveryRemoved ? 'true' : 'false') + '">' +
                esc(st.recoveryRemoved ? 'Gewist ✓' : 'Herstelmail wissen') +
              '</button>' +
            '</div>' +
            '<div class="w2-cleanup-row" data-state="' + (st.credsRotated ? 'removed' : 'active') + '">' +
              '<div class="w2-cleanup-row__text">' +
                '<strong>' + esc(st.credsRotated ? 'Nieuwe ≥30t wachtwoordzin + 2FA actief ✓' : 'Wachtwoord nog gecompromitteerd / 2FA uit') + '</strong>' +
                '<span class="w2-cleanup-row__sub">Stap 4: roteer wachtwoord overal waar hergebruikt &amp; activeer 2FA</span>' +
              '</div>' +
              '<button type="button" class="btn ' + (st.credsRotated ? 'btn-success' : 'btn-primary') + '" data-w2-rotate-creds aria-pressed="' + (st.credsRotated ? 'true' : 'false') + '">' +
                svgIcon('lock', 16) +
                '<span>' + (st.credsRotated ? 'Geroteerd + 2FA ✓' : 'Wachtwoord roteren + 2FA') + '</span>' +
              '</button>' +
            '</div>' +
          '</div>' +
        '</div>';

      var laptopHtml = window.ROCvASVG && window.ROCvASVG.wrapLaptopFrame
        ? window.ROCvASVG.wrapLaptopFrame({
            mode: 'browser',
            title: 'Account-Beveiliging & Herstel',
            url: 'https://account.westpoort-stage.nl/beveiliging',
            isHttps: true,
            screenLabel: 'BPV accountbeveiligingsconsole op laptopscherm',
            contentHtml: consoleBody
          })
        : consoleBody;

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          buildAccountHealthSvg(task, st) +
          '<div class="scene-workspace">' +
            '<div class="scene-stage">' + laptopHtml + '</div>' +
            '<div class="scene-panel">' +
              '<div class="panel-card">' +
                '<h3>Herstel-checklist (Stap 4)</h3>' +
                '<ul class="explanation-list">' +
                  '<li>Voer <code>checkjehack.nl</code>-scan uit op datalekken.</li>' +
                  '<li>Trek de 2 buitenlandse sessies in (laat Amsterdam staan).</li>' +
                  '<li>Verwijder de geheime doorstuurregel naar <code>dropmail.example</code> (laat map BPV staan).</li>' +
                  '<li>Wis het vreemde herstel-e-mailadres.</li>' +
                  '<li>Roteer je wachtwoordzin (≥30t) en activeer 2FA.</li>' +
                '</ul>' +
                '<div class="btn-group" style="margin-top: 14px;">' +
                  '<button type="button" class="btn btn-primary" data-w2-verify-cleanup>' + svgIcon('shield', 18) + '<span>Herstel controleren &amp; afronden</span></button>' +
                '</div>' +
              '</div>' +
            '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      var scanBtn = root.querySelector('[data-w2-breach-scan]');
      if (scanBtn) {
        scanBtn.addEventListener('click', function () {
          st.breachScanned = true;
          core.SoundFX.play('inspect');
          core.HUD.setFeedback('warning', 'Checkjehack.nl: 2 datalekken gevonden!', 'Je e-mailadres stond in 2 oude lekken. Criminelen gebruikten credential stuffing op je BPV-account.', 'Checkjehack.nl');
          renderStation();
        });
      }

      var sessBtns = root.querySelectorAll('[data-w2-session-toggle]');
      for (var s = 0; s < sessBtns.length; s++) {
        sessBtns[s].addEventListener('click', function () {
          var sid = this.getAttribute('data-w2-session-toggle');
          var obj = null;
          for (var j = 0; j < task.sessions.length; j++) {
            if (task.sessions[j].id === sid) obj = task.sessions[j];
          }
          if (!obj) return;
          if (!obj.rogue) {
            recordError(idx, 'Eigen sessie niet intrekken!', obj.feedbackRevoke);
            return;
          }
          st.revokedSessions[sid] = true;
          core.SoundFX.play('success');
          core.HUD.setFeedback('info', 'Vreemde sessie verbroken', obj.feedbackRevoke);
          renderStation();
        });
      }

      var ruleBtns = root.querySelectorAll('[data-w2-rule-toggle]');
      for (var r = 0; r < ruleBtns.length; r++) {
        ruleBtns[r].addEventListener('click', function () {
          var rid = this.getAttribute('data-w2-rule-toggle');
          var obj = null;
          for (var j = 0; j < task.rules.length; j++) {
            if (task.rules[j].id === rid) obj = task.rules[j];
          }
          if (!obj) return;
          if (!obj.rogue) {
            recordError(idx, 'Legitiem BPV-filter laten staan!', obj.feedbackDelete);
            return;
          }
          st.deletedRules[rid] = true;
          core.SoundFX.play('success');
          core.HUD.setFeedback('info', 'Doorstuurregel verwijderd', obj.feedbackDelete);
          renderStation();
        });
      }

      var recBtn = root.querySelector('[data-w2-recovery-remove]');
      if (recBtn) {
        recBtn.addEventListener('click', function () {
          st.recoveryRemoved = true;
          core.SoundFX.play('success');
          core.HUD.setFeedback('info', 'Vreemd hersteladres gewist', 'De aanvaller kan nu geen wachtwoordreset meer aanvragen.');
          renderStation();
        });
      }

      var rotBtn = root.querySelector('[data-w2-rotate-creds]');
      if (rotBtn) {
        rotBtn.addEventListener('click', function () {
          st.credsRotated = true;
          core.SoundFX.play('success');
          core.HUD.setFeedback('info', 'Wachtwoord geroteerd & 2FA actief', 'Nieuwe unieke wachtwoordzin (≥30 tekens) en 2FA-authenticator zijn geactiveerd.');
          renderStation();
        });
      }

      var verBtn = root.querySelector('[data-w2-verify-cleanup]');
      if (verBtn) {
        verBtn.addEventListener('click', function () {
          if (!st.breachScanned) {
            recordError(idx, 'Datalek-scan ontbreekt', 'Voer eerst de Checkjehack.nl-scan uit om de bron van het lek vast te stellen.', 'Checkjehack.nl');
            return;
          }
          for (var i = 0; i < task.sessions.length; i++) {
            if (task.sessions[i].rogue && !st.revokedSessions[task.sessions[i].id]) {
              recordError(idx, 'Vreemde sessie nog actief!', task.sessions[i].feedbackKeep, 'Incidentplan Stap 4');
              return;
            }
          }
          for (var k = 0; k < task.rules.length; k++) {
            if (task.rules[k].rogue && !st.deletedRules[task.rules[k].id]) {
              recordError(idx, 'Geheime doorstuurregel nog actief!', task.rules[k].feedbackKeep, 'Incidentplan Stap 4');
              return;
            }
          }
          if (!st.recoveryRemoved) {
            recordError(idx, 'Vreemd herstel-e-mailadres staat er nog!', 'Verwijder recovery-admin88@temp-box.example zodat de aanvaller niet terug kan komen.');
            return;
          }
          if (!st.credsRotated) {
            recordError(idx, 'Wachtwoord nog niet geroteerd', 'Activeer een nieuwe unieke wachtwoordzin én 2FA om het account definitief te sluiten.');
            return;
          }
          completeTask(idx);
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       STATION 3 (N4): Least-Privilege RBAC Permission Matrix (GGD 2021)
       ---------------------------------------------------------------------- */
    function renderRbacAudit(task, idx) {
      var st = state.stations[task.id];

      var ths = task.columns.map(function (c) {
        return '<th scope="col">' + esc(c.shortLabel) + '</th>';
      }).join('');

      var rows = task.roles.map(function (role) {
        var cells = task.columns.map(function (col) {
          var on = Boolean(st.matrix[role.id][col.id]);
          return (
            '<td>' +
              '<button type="button" class="option-tile w2-rbac-cell" data-w2-rbac-cell="' + esc(role.id + ':' + col.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + esc(role.name + ' — ' + col.label + ': ' + (on ? 'AAN' : 'UIT')) + '">' +
                (on ? 'AAN' : 'UIT') +
              '</button>' +
            '</td>'
          );
        }).join('');
        return (
          '<tr>' +
            '<th scope="row"><span class="w2-rbac-role-name">' + esc(role.name) + '</span><span class="w2-rbac-role-duty">' + esc(role.duty) + '</span></th>' +
            cells +
          '</tr>'
        );
      }).join('');

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          buildRbacRiskSvg(task, st) +
          '<div class="scene-workspace scene-workspace--full">' +
            '<div class="w2-rbac-table-wrap">' +
              '<table class="w2-rbac-table">' +
                '<thead><tr><th scope="col">Rol &amp; functietaak</th>' + ths + '</tr></thead>' +
                '<tbody>' + rows + '</tbody>' +
              '</table>' +
            '</div>' +
            '<div class="btn-group">' +
              '<button type="button" class="btn btn-primary" data-w2-verify-rbac>' + svgIcon('shield', 18) + '<span>RBAC-audit valideren (Least Privilege)</span></button>' +
            '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      var cells = root.querySelectorAll('[data-w2-rbac-cell]');
      for (var i = 0; i < cells.length; i++) {
        cells[i].addEventListener('click', function () {
          var pair = (this.getAttribute('data-w2-rbac-cell') || '').split(':');
          if (pair.length === 2 && st.matrix[pair[0]]) {
            st.matrix[pair[0]][pair[1]] = !st.matrix[pair[0]][pair[1]];
            core.SoundFX.play('click');
            renderStation();
          }
        });
      }

      var verBtn = root.querySelector('[data-w2-verify-rbac]');
      if (verBtn) {
        verBtn.addEventListener('click', function () {
          for (var r = 0; r < task.roles.length; r++) {
            var role = task.roles[r];
            for (var c = 0; c < task.columns.length; c++) {
              var col = task.columns[c];
              var cur = Boolean(st.matrix[role.id][col.id]);
              var tgt = Boolean(role.target[col.id]);
              if (cur && !tgt) {
                recordError(
                  idx,
                  'Te brede toegang bij ' + role.name,
                  role.name + ' heeft nog toegang tot "' + col.label + '". Snoei overbodige BSN-/exportrechten weg (les GGD CoronIT 2021).',
                  'GGD CoronIT (2021) — Least Privilege'
                );
                return;
              }
              if (!cur && tgt) {
                recordError(
                  idx,
                  'Noodzakelijke taakrechten geblokkeerd bij ' + role.name,
                  role.name + ' heeft "' + col.label + '" juist wél nodig voor de functie (' + role.duty + '). Least privilege betekent minimale, niet nul rechten!',
                  'RBAC Least Privilege'
                );
                return;
              }
            }
          }
          completeTask(idx);
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       STATION 4 (ALL 4 LEVELS): Interactive SVG KopieID-Werkbank
       ---------------------------------------------------------------------- */
    function mountKopieIdSvg(hostEl, task, st, focusFieldKey) {
      if (!hostEl || !window.ROCvASVG || typeof window.ROCvASVG.buildDutchIdCardSVG !== 'function') return;

      var withoutMrz = [];
      var keys = Object.keys(st.redacted);
      for (var i = 0; i < keys.length; i++) {
        if (st.redacted[keys[i]] && keys[i] !== 'mrz') {
          withoutMrz.push(keys[i]);
        }
      }
      var liveWm = buildWatermarkText(st.purpose, st.date);

      hostEl.innerHTML = window.ROCvASVG.buildDutchIdCardSVG({
        holderName: task.card.holderName,
        firstNames: task.card.firstNames,
        birthDate: task.card.birthDate,
        nationality: task.card.nationality,
        docNumber: task.card.docNumber,
        bsn: task.card.bsn,
        validUntil: task.card.validUntil,
        redactedFields: withoutMrz,
        watermarkText: liveWm,
        interactive: false
      });

      var svg = hostEl.querySelector('svg');
      if (!svg) return;
      svg.setAttribute('role', 'group');
      svg.setAttribute('aria-label', 'Interactieve Nederlandse identiteitskaart (SPECIMEN)');

      // Strip static data-id-field so only our 5 generous interactive hotspots carry [data-id-field]
      var staticFields = svg.querySelectorAll('[data-id-field]');
      for (var sf = 0; sf < staticFields.length; sf++) {
        var origKey = staticFields[sf].getAttribute('data-id-field');
        staticFields[sf].removeAttribute('data-id-field');
        staticFields[sf].setAttribute('data-id-visual', origKey || '');
      }

      // Find watermark layer so MRZ mask sits underneath watermark
      var wmGroup = svg.querySelector('g[opacity="0.28"]');

      if (st.redacted.mrz) {
        var mrzMask = createSvgEl('g', { 'data-mrz-redacted': 'true' });
        mrzMask.appendChild(createSvgEl('rect', {
          x: 24,
          y: 290,
          width: 492,
          height: 28,
          rx: 4,
          fill: '#1B1918'
        }));
        var mrzTxt = createSvgEl('text', {
          x: 270,
          y: 308,
          'text-anchor': 'middle',
          fill: '#FFFFFF',
          'font-family': 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace',
          'font-size': 11,
          'font-weight': 700,
          'letter-spacing': '0.08em'
        });
        mrzTxt.textContent = 'AFGESCHERMD';
        mrzMask.appendChild(mrzTxt);
        if (wmGroup) {
          svg.insertBefore(mrzMask, wmGroup);
        } else {
          svg.appendChild(mrzMask);
        }
      }

      // Append 5 generous, non-overlapping interactive hotspots (>=48 SVG units tall -> >=56px on desktop & iPad!)
      for (var h = 0; h < KOPIEID_HOTSPOTS.length; h++) {
        var hs = KOPIEID_HOTSPOTS[h];
        var isRedacted = Boolean(st.redacted[hs.key]);
        var g = createSvgEl('g', {
          'class': 'svg-hotspot w2-id-hotspot',
          'data-id-field': hs.key,
          role: 'button',
          tabindex: '0',
          'aria-pressed': isRedacted ? 'true' : 'false',
          'aria-label': hs.label + (isRedacted ? ' (afgeschermd)' : ' (zichtbaar — klik om af te schermen)')
        });
        var hitRect = createSvgEl('rect', {
          'class': 'w2-id-hit',
          x: hs.x,
          y: hs.y,
          width: hs.w,
          height: hs.h,
          rx: 6,
          fill: 'transparent',
          stroke: isRedacted ? '#15803D' : '#C8102E',
          'stroke-width': isRedacted ? '2' : '1.4',
          'stroke-dasharray': isRedacted ? '' : '5 3',
          'pointer-events': 'all'
        });
        g.appendChild(hitRect);
        svg.appendChild(g);
      }

      if (focusFieldKey) {
        var toFocus = svg.querySelector('[data-id-field="' + focusFieldKey + '"]');
        if (toFocus && typeof toFocus.focus === 'function') {
          toFocus.focus();
        }
      }
    }

    function renderKopieId(task, idx) {
      var st = state.stations[task.id];
      var liveWm = buildWatermarkText(st.purpose, st.date);

      var chipDefs = [
        { key: 'bsn', label: 'BSN afschermen' },
        { key: 'docNumber', label: 'Documentnummer' },
        { key: 'mrz', label: 'MRZ-strook onderaan' },
        { key: 'photo', label: 'Pasfoto' },
        { key: 'holderName', label: 'Naam (nodig voor controle!)' }
      ];
      var chipsHtml = chipDefs.map(function (ch) {
        var pressed = Boolean(st.redacted[ch.key]);
        return (
          '<button type="button" class="chip" data-w2-id-toggle="' + esc(ch.key) + '" aria-pressed="' + (pressed ? 'true' : 'false') + '">' +
            svgIcon(pressed ? 'check' : 'idcard', 16) +
            '<span>' + esc(ch.label + (pressed ? ' ✓' : '')) + '</span>' +
          '</button>'
        );
      }).join('');

      var presetsHtml = '';
      if (Array.isArray(task.watermarkPresets) && task.watermarkPresets.length) {
        presetsHtml =
          '<div class="btn-group" style="margin-bottom: 10px;">' +
            task.watermarkPresets.map(function (wp, wi) {
              var sel = st.selectedPreset === wi;
              return (
                '<button type="button" class="chip" data-w2-wm-preset="' + wi + '" aria-pressed="' + (sel ? 'true' : 'false') + '">' +
                  esc(wp.label) +
                '</button>'
              );
            }).join('') +
          '</div>';
      }

      var extraHtml = '';
      if (task.extraCheck) {
        if (task.extraCheck.kind === 'id_loan') {
          extraHtml =
            '<div class="w2-extra-check">' +
              '<p class="w2-extra-check__title">' + esc(task.extraCheck.title) + '</p>' +
              '<p style="margin:0; font-size: var(--text-sm);">' + esc(task.extraCheck.message) + '</p>' +
              '<div class="btn-group">' +
                '<button type="button" class="btn ' + (st.idLoanDecision === 'refuse' ? 'btn-success' : 'btn-secondary') + '" data-w2-idloan="refuse" aria-pressed="' + (st.idLoanDecision === 'refuse' ? 'true' : 'false') + '">' + svgIcon('shield', 16) + '<span>' + esc(task.extraCheck.refuseLabel) + '</span></button>' +
                '<button type="button" class="btn btn-secondary" data-w2-idloan="lend" aria-pressed="' + (st.idLoanDecision === 'lend' ? 'true' : 'false') + '">' + esc(task.extraCheck.lendLabel) + '</button>' +
              '</div>' +
            '</div>';
        } else if (task.extraCheck.kind === 'report_route') {
          extraHtml =
            '<div class="w2-extra-check">' +
              '<p class="w2-extra-check__title">' + esc(task.extraCheck.title) + '</p>' +
              '<div class="w2-hardening-list">' +
                task.extraCheck.options.map(function (opt) {
                  var on = Boolean(st.reportSelected[opt.id]);
                  return (
                    '<button type="button" class="option-tile w2-policy-btn" data-w2-report-chip="' + esc(opt.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
                      '<span>' + esc(opt.label) + '</span>' +
                      '<span class="w2-switch-pill">' + (on ? 'GEKOZEN' : 'KIES') + '</span>' +
                    '</button>'
                  );
                }).join('') +
              '</div>' +
            '</div>';
        } else if (task.extraCheck.kind === 'avg_compliance') {
          extraHtml =
            '<div class="w2-extra-check">' +
              '<p class="w2-extra-check__title">' + esc(task.extraCheck.title) + '</p>' +
              '<div class="w2-hardening-list">' +
                task.extraCheck.options.map(function (opt) {
                  var on = Boolean(st.avgSelected[opt.id]);
                  return (
                    '<button type="button" class="option-tile w2-policy-btn" data-w2-avg-chip="' + esc(opt.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
                      '<span>' + esc(opt.label) + '</span>' +
                      '<span class="w2-switch-pill">' + (on ? 'AAN' : 'UIT') + '</span>' +
                    '</button>'
                  );
                }).join('') +
              '</div>' +
            '</div>';
        }
      }

      var redactedCount = Object.keys(st.redacted).filter(function (k) { return st.redacted[k]; }).length;

      root.innerHTML =
        renderRoadmapHtml() +
        '<div class="w2-station-card">' +
          renderStationHeaderHtml(task, idx) +
          '<div class="w2-kopieid-workspace">' +
            '<div class="scene-stage">' +
              '<div class="scene-frame w2-idcard-stage">' +
                '<div class="w2-idcard-host" data-w2-idcard-host></div>' +
                '<div class="w2-id-status-row">' +
                  '<span data-w2-id-count>Afgeschermde velden: <strong>' + redactedCount + '</strong></span>' +
                  '<span data-w2-wm-preview>Watermerk: <strong>' + esc(liveWm || (isN1 ? 'Nog geen watermerk' : 'Nog niet geplaatst')) + '</strong></span>' +
                '</div>' +
              '</div>' +
            '</div>' +
            '<div class="scene-panel">' +
              '<div class="panel-card">' +
                '<p style="margin:0 0 10px; font-size: var(--text-sm);">' + esc(task.scenarioContext) + '</p>' +
                '<p class="w2-section-label">' + (isN1 ? '1. Klik op de kaart of op de knoppen:' : '1. Scherm gevoelige velden af (klik direct op de ID-kaart of hieronder):') + '</p>' +
                '<div class="btn-group">' + chipsHtml + '</div>' +
              '</div>' +
              '<div class="panel-card">' +
                '<p class="w2-section-label">' + (isN1 ? '2. Zet een watermerk met doel en datum' : '2. Watermerk stempelen (doel + datum over de kopie)') + '</p>' +
                presetsHtml +
                '<div class="w2-wm-inputs">' +
                  '<div class="form-field">' +
                    '<label class="form-label" for="w2-wm-purpose">' + (isN1 ? 'Voor wie / Doel' : 'Doel / Ontvanger') + '</label>' +
                    '<input id="w2-wm-purpose" type="text" class="input" data-w2-wm-purpose value="' + esc(st.purpose) + '" placeholder="' + esc(task.watermarkExample || 'Kopie Sportschool') + '">' +
                  '</div>' +
                  '<div class="form-field">' +
                    '<label class="form-label" for="w2-wm-date">Datum</label>' +
                    '<input id="w2-wm-date" type="text" class="input" data-w2-wm-date value="' + esc(st.date) + '" placeholder="' + esc(task.defaultDate || '02-12-2026') + '">' +
                  '</div>' +
                '</div>' +
                '<div class="btn-group" style="margin-top: 10px;">' +
                  '<button type="button" class="btn btn-secondary" data-w2-stamp-wm>' + svgIcon('idcard', 16) + '<span>' + (isN1 ? 'Zet watermerk op kaart' : 'Stempel watermerk op ID-kopie') + '</span></button>' +
                '</div>' +
              '</div>' +
              extraHtml +
              '<div class="btn-group">' +
                '<button type="button" class="btn btn-primary" data-w2-verify-kopieid>' + svgIcon('check', 18) + '<span>' + (isN1 ? 'Controleer veilige KopieID' : 'Veilige KopieID controleren &amp; afronden') + '</span></button>' +
              '</div>' +
            '</div>' +
          '</div>' +
          renderFooterHtml(idx) +
        '</div>';

      var idHost = root.querySelector('[data-w2-idcard-host]');
      mountKopieIdSvg(idHost, task, st, null);

      function updateStatusIndicators() {
        var cnt = Object.keys(st.redacted).filter(function (k) { return st.redacted[k]; }).length;
        var wmNow = buildWatermarkText(st.purpose, st.date);
        var elCnt = root.querySelector('[data-w2-id-count]');
        var elWm = root.querySelector('[data-w2-wm-preview]');
        if (elCnt) elCnt.innerHTML = 'Afgeschermde velden: <strong>' + cnt + '</strong>';
        if (elWm) elWm.innerHTML = 'Watermerk: <strong>' + esc(wmNow || (isN1 ? 'Nog geen watermerk' : 'Nog niet geplaatst')) + '</strong>';
        var chips = root.querySelectorAll('[data-w2-id-toggle]');
        for (var c = 0; c < chips.length; c++) {
          var key = chips[c].getAttribute('data-w2-id-toggle');
          var on = Boolean(st.redacted[key]);
          chips[c].setAttribute('aria-pressed', on ? 'true' : 'false');
          var baseLabel = key === 'bsn' ? 'BSN afschermen'
            : (key === 'docNumber' ? 'Documentnummer'
            : (key === 'mrz' ? 'MRZ-strook onderaan'
            : (key === 'photo' ? 'Pasfoto' : 'Naam (nodig voor controle!)')));
          chips[c].innerHTML = svgIcon(on ? 'check' : 'idcard', 16) + '<span>' + esc(baseLabel + (on ? ' ✓' : '')) + '</span>';
        }
      }

      function toggleField(fieldKey, fromKeyboard) {
        if (!fieldKey) return;
        st.redacted[fieldKey] = !st.redacted[fieldKey];
        core.SoundFX.play('click');
        mountKopieIdSvg(idHost, task, st, fromKeyboard ? fieldKey : null);
        updateStatusIndicators();
      }

      if (idHost) {
        idHost.addEventListener('click', function (ev) {
          var target = ev.target && ev.target.closest ? ev.target.closest('[data-id-field]') : null;
          if (!target) return;
          toggleField(target.getAttribute('data-id-field'), false);
        });
        idHost.addEventListener('keydown', function (ev) {
          if (ev.key !== 'Enter' && ev.key !== ' ') return;
          var target = ev.target && ev.target.closest ? ev.target.closest('[data-id-field]') : null;
          if (!target) return;
          ev.preventDefault();
          toggleField(target.getAttribute('data-id-field'), true);
        });
      }

      var chipBtns = root.querySelectorAll('[data-w2-id-toggle]');
      for (var ci = 0; ci < chipBtns.length; ci++) {
        chipBtns[ci].addEventListener('click', function () {
          toggleField(this.getAttribute('data-w2-id-toggle'), false);
        });
      }

      var purposeInput = root.querySelector('[data-w2-wm-purpose]');
      var dateInput = root.querySelector('[data-w2-wm-date]');

      function syncWatermarkLive() {
        st.purpose = purposeInput ? purposeInput.value : '';
        st.date = dateInput ? dateInput.value : '';
        st.selectedPreset = -1;
        var wmPresetReset = root.querySelectorAll('[data-w2-wm-preset]');
        for (var wr = 0; wr < wmPresetReset.length; wr++) {
          wmPresetReset[wr].setAttribute('aria-pressed', 'false');
        }
        mountKopieIdSvg(idHost, task, st, null);
        updateStatusIndicators();
      }

      if (purposeInput) purposeInput.addEventListener('input', syncWatermarkLive);
      if (dateInput) dateInput.addEventListener('input', syncWatermarkLive);

      var wmPresetBtns = root.querySelectorAll('[data-w2-wm-preset]');
      for (var wp = 0; wp < wmPresetBtns.length; wp++) {
        wmPresetBtns[wp].addEventListener('click', function () {
          var pi = parseInt(this.getAttribute('data-w2-wm-preset'), 10);
          var preset = task.watermarkPresets[pi];
          if (!preset) return;
          st.selectedPreset = pi;
          st.purpose = preset.purpose;
          st.date = preset.date;
          core.SoundFX.play(preset.safe ? 'success' : 'alert');
          if (!preset.safe) {
            core.HUD.setFeedback('warning', 'Onvolledig watermerk', 'Zet altijd het doel én de datum op de kopie.');
          } else {
            core.HUD.setFeedback('info', 'Watermerk op kaart gezet!', 'Nu ziet iedereen waarvoor deze kopie is.');
          }
          renderStation();
        });
      }

      var stampBtn = root.querySelector('[data-w2-stamp-wm]');
      if (stampBtn) {
        stampBtn.addEventListener('click', function () {
          var defaulted = false;
          if (purposeInput && !purposeInput.value.trim()) {
            st.purpose = task.watermarkExample || 'Kopie Sportschool';
            purposeInput.value = st.purpose;
            defaulted = true;
          } else if (purposeInput) {
            st.purpose = purposeInput.value.trim();
          }
          if (dateInput && !dateInput.value.trim()) {
            st.date = task.defaultDate || '02-12-2026';
            dateInput.value = st.date;
            defaulted = true;
          } else if (dateInput) {
            st.date = dateInput.value.trim();
          }
          if (defaulted) {
            st.selectedPreset = -1;
            var wmBtnsReset = root.querySelectorAll('[data-w2-wm-preset]');
            for (var wr2 = 0; wr2 < wmBtnsReset.length; wr2++) {
              wmBtnsReset[wr2].setAttribute('aria-pressed', 'false');
            }
          }
          core.SoundFX.play('inspect');
          mountKopieIdSvg(idHost, task, st, null);
          updateStatusIndicators();
          core.HUD.setFeedback(
            'info',
            isN1 ? 'Watermerk staat op je kaart!' : 'Watermerk gestempeld op ID-kopie',
            isN1 ? 'Controleer nu ook de zwarte vakjes.' : 'Het diagonale watermerk met doel en datum is op de kopie geplaatst.'
          );
        });
      }

      var loanBtns = root.querySelectorAll('[data-w2-idloan]');
      for (var li = 0; li < loanBtns.length; li++) {
        loanBtns[li].addEventListener('click', function () {
          var dec = this.getAttribute('data-w2-idloan');
          if (dec === 'lend') {
            st.idLoanDecision = 'lend';
            recordError(idx, 'Nooit je ID uitlenen!', task.extraCheck.wrongFeedback, 'HALT & RPS');
            renderStation();
            return;
          }
          st.idLoanDecision = 'refuse';
          core.SoundFX.play('success');
          core.HUD.setFeedback('success', 'ID-uitlenen geweigerd!', task.extraCheck.okFeedback, 'HALT & RPS');
          renderStation();
        });
      }

      var repBtns = root.querySelectorAll('[data-w2-report-chip]');
      for (var ri = 0; ri < repBtns.length; ri++) {
        repBtns[ri].addEventListener('click', function () {
          var oid = this.getAttribute('data-w2-report-chip');
          st.reportSelected[oid] = !st.reportSelected[oid];
          core.SoundFX.play('click');
          renderStation();
        });
      }

      var avgBtns = root.querySelectorAll('[data-w2-avg-chip]');
      for (var av = 0; av < avgBtns.length; av++) {
        avgBtns[av].addEventListener('click', function () {
          var oid = this.getAttribute('data-w2-avg-chip');
          st.avgSelected[oid] = !st.avgSelected[oid];
          core.SoundFX.play('click');
          renderStation();
        });
      }

      var verifyBtn = root.querySelector('[data-w2-verify-kopieid]');
      if (verifyBtn) {
        verifyBtn.addEventListener('click', function () {
          var req = task.requiredRedact || ['bsn', 'docNumber', 'mrz'];
          var fieldNames = {
            bsn: 'BSN',
            docNumber: 'documentnummer',
            mrz: 'MRZ-strook onderaan',
            photo: 'pasfoto',
            holderName: 'naam'
          };
          var missing = [];
          for (var r = 0; r < req.length; r++) {
            if (!st.redacted[req[r]]) missing.push(fieldNames[req[r]] || req[r]);
          }
          if (missing.length) {
            recordError(
              idx,
              isN1 ? 'Scherm eerst alles af' : 'Gevoelige gegevens nog zichtbaar!',
              isN1
                ? 'Maak nog zwart: ' + missing.join(', ') + '.'
                : 'Scherm op de ID-kaart eerst nog af: ' + missing.join(', ') + '.',
              'KopieID-app (Rijksoverheid)'
            );
            return;
          }

          var keep = task.mustKeepVisible || ['holderName'];
          for (var k = 0; k < keep.length; k++) {
            if (st.redacted[keep[k]]) {
              recordError(
                idx,
                isN1 ? 'Laat je naam zichtbaar' : 'Benodigde naam per ongeluk afgeschermd',
                isN1
                  ? 'De ontvanger moet jouw naam kunnen zien. Klik op Naam.'
                  : 'Laat je naam zichtbaar zodat de ontvanger de controle kan uitvoeren.',
                'KopieID dataminimalisatie'
              );
              return;
            }
          }

          var cleanPurpose = String(st.purpose || '').trim();
          var cleanDate = String(st.date || '').trim();
          if (cleanPurpose.length < 3 || cleanDate.length < 4 || cleanPurpose.toLowerCase() === 'mijn id') {
            recordError(
              idx,
              isN1 ? 'Watermerk ontbreekt nog' : 'Volledig watermerk (doel + datum) vereist',
              isN1
                ? 'Kies of typ een doel én datum voor het watermerk.'
                : 'Vul zowel het doel (voor wie de kopie is) als de datum in en stempel het watermerk op de kopie.',
              'KopieID watermerk'
            );
            return;
          }

          if (task.extraCheck) {
            if (task.extraCheck.kind === 'id_loan' && st.idLoanDecision !== 'refuse') {
              recordError(
                idx,
                'Reageer nog op de DM van je klasgenoot',
                'Weiger altijd het verzoek om je echte ID-kaart uit te lenen (HALT / RPS-risico).',
                'HALT & RPS'
              );
              return;
            }
            if (task.extraCheck.kind === 'report_route') {
              for (var ro = 0; ro < task.extraCheck.options.length; ro++) {
                var opt = task.extraCheck.options[ro];
                if (Boolean(st.reportSelected[opt.id]) !== Boolean(opt.required)) {
                  recordError(
                    idx,
                    'Meldroute bij identiteitsfraude onjuist',
                    'Kies precies de 2 officiële Nederlandse instanties: CMI (088-900 1000) én Politie (0900-8844).',
                    'CMI & Politie'
                  );
                  return;
                }
              }
            }
            if (task.extraCheck.kind === 'avg_compliance') {
              for (var ao = 0; ao < task.extraCheck.options.length; ao++) {
                var aopt = task.extraCheck.options[ao];
                if (Boolean(st.avgSelected[aopt.id]) !== Boolean(aopt.required)) {
                  recordError(
                    idx,
                    'AVG-protocol nog onjuist ingesteld',
                    'Activeer AVG dataminimalisatie én de 72-uursmeldplicht bij de AP, en laat onbeperkte 10-jaarsopslag UIT.',
                    'AVG & Autoriteit Persoonsgegevens (72u)'
                  );
                  return;
                }
              }
            }
          }

          completeTask(idx);
        });
      }

      wireCommonControls(idx);
    }

    /* ----------------------------------------------------------------------
       Main Render Dispatcher
       ---------------------------------------------------------------------- */
    function renderStation() {
      cancelCrackAnim();
      var idx = state.currentIdx;
      var task = tasks[idx];
      if (!task) return;

      if (task.type === 'password_lab') {
        renderPasswordLab(task, idx);
      } else if (task.type === 'mfa_defense') {
        renderMfaDefense(task, idx);
      } else if (task.type === 'enterprise_hardening') {
        renderEnterpriseHardening(task, idx);
      } else if (task.type === 'pc_hygiene') {
        renderPcHygiene(task, idx);
      } else if (task.type === 'account_cleanup') {
        renderAccountCleanup(task, idx);
      } else if (task.type === 'rbac_audit') {
        renderRbacAudit(task, idx);
      } else if (task.type === 'kopieid') {
        renderKopieId(task, idx);
      }
    }

    // Initial boot render
    core.HUD.setProgress(0, tasks.length);
    core.HUD.setScore(0);
    renderStation();
    setInitialFeedback();
  };
})();
