/* ==========================================================================
   ROC van Amsterdam (Alle mbo-colleges) Hybrid Motion-Video Studio Player
   Cyber Awareness MBO (Niveaus 1-4) | Zero-CDN, Accessible, Dual-Runtime
   Pure ES5 UMD (window.ROCvAVideoStudio + Node CommonJS module.exports)
   ========================================================================== */

(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCvAVideoStudio = api;
  } else if (root && typeof root === 'object') {
    root.ROCvAVideoStudio = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (root) {
  'use strict';

  var CANVAS_W = 960;
  var CANVAS_H = 540;
  var VALID_RATES = [0.75, 1, 1.25, 1.5];
  var SAFE_MEDIA_RE = /^(?:\.\.\/)?media\/w[1-5]-uitleg\.(?:mp4|webm|vtt)$/;
  var _idCounter = 0;

  var PALETTE = {
    red: '#ED1A3B',
    redDark: '#C8102E',
    redSoft: '#FEF1F3',
    anthracite: '#1B1918',
    ink: '#2B3440',
    slate: '#4A5A6B',
    muted: '#596775',
    bg: '#F4F5F7',
    surface: '#FFFFFF',
    border: '#DCE2EA',
    success: '#15803D',
    successBg: '#DCFCE7',
    warning: '#B45309',
    warningBg: '#FEF3C7',
    danger: '#B91C1C',
    dangerBg: '#FEE2E2',
    info: '#1D4ED8',
    infoBg: '#DBEAFE'
  };

  function nextUid(prefix) {
    _idCounter += 1;
    return String(prefix || 'vs') + '-' + _idCounter;
  }

  function clamp(val, lo, hi) {
    var n = Number(val);
    if (!Number.isFinite(n)) { return lo; }
    if (n < lo) { return lo; }
    if (n > hi) { return hi; }
    return n;
  }

  function isSafeMediaPath(p) {
    return typeof p === 'string' && SAFE_MEDIA_RE.test(p);
  }

  function isHttpProtocol() {
    if (typeof window === 'undefined' || !window.location) { return false; }
    var proto = String(window.location.protocol || '').toLowerCase();
    return proto === 'http:' || proto === 'https:';
  }

  function prefersReducedMotion() {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') { return false; }
    try {
      return Boolean(window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    } catch (_e) {
      return false;
    }
  }

  function formatTime(sec) {
    var s = Math.max(0, Math.floor(Number(sec) || 0));
    var mins = Math.floor(s / 60);
    var rem = s % 60;
    return mins + ':' + (rem < 10 ? '0' : '') + rem;
  }

  function resolveLessonWeek(weekNum) {
    var data = (typeof window !== 'undefined' && window.ROCVA_LESSONS)
      ? window.ROCVA_LESSONS
      : (root && root.ROCVA_LESSONS ? root.ROCVA_LESSONS : null);
    if (data && data.weeks && Object.prototype.hasOwnProperty.call(data.weeks, String(weekNum))) {
      return data.weeks[String(weekNum)];
    }
    return null;
  }

  function buildSceneTimeline(week, level, storyboardOpt, narrationClipsOpt) {
    var wkObj = resolveLessonWeek(week);
    var rawScenes = Array.isArray(storyboardOpt) && storyboardOpt.length
      ? storyboardOpt
      : (wkObj && Array.isArray(wkObj.videoScenes) ? wkObj.videoScenes : []);
    var lvlObj = (wkObj && wkObj.levels && Object.prototype.hasOwnProperty.call(wkObj.levels, String(level)))
      ? wkObj.levels[String(level)]
      : null;
    var rawNarr = Array.isArray(narrationClipsOpt) && narrationClipsOpt.length
      ? narrationClipsOpt
      : (lvlObj && Array.isArray(lvlObj.videoNarration) ? lvlObj.videoNarration : []);

    var scenes = [];
    var cursor = 0;
    var count = Math.max(rawScenes.length, rawNarr.length, 4);
    var i;

    for (i = 0; i < count; i++) {
      var sc = rawScenes[i] || {};
      var nr = rawNarr[i] || {};
      var dur = Number(sc.durationSec) > 1 ? Number(sc.durationSec) : 20;
      var clipId = nr.clipId || ('n' + level + '-w' + week + '-video-s' + (i + 1));
      var title = sc.title || ('Scène ' + (i + 1));
      var keyPoint = sc.keyPoint || '';
      var text = nr.text || keyPoint || title;
      var caps = Array.isArray(nr.captions) && nr.captions.length
        ? nr.captions
        : [{ start: 0, end: dur, text: text }];

      scenes.push({
        index: i,
        sceneNumber: i + 1,
        id: sc.id || ('w' + week + '-scene-' + (i + 1)),
        visualType: sc.visualType || ('w' + week + '-' + ['hook', 'incident', 'inspect', 'action'][i % 4]),
        title: title,
        keyPoint: keyPoint,
        clipId: clipId,
        text: text,
        captions: caps,
        durationSec: dur,
        startSec: cursor,
        endSec: cursor + dur
      });
      cursor += dur;
    }

    return {
      scenes: scenes,
      totalSec: cursor > 0 ? cursor : 80,
      videoTitle: (wkObj && wkObj.videoTitle) || ('Week ' + week + ' — Uitlegvideo'),
      themeRule: (wkObj && wkObj.themeRule) || 'Eerst checken, dan klikken.'
    };
  }

  function findSceneAt(scenes, timeSec) {
    if (!scenes.length) { return null; }
    var i;
    for (i = 0; i < scenes.length; i++) {
      if (timeSec < scenes[i].endSec || i === scenes.length - 1) {
        return scenes[i];
      }
    }
    return scenes[0];
  }

  function findCaptionForScene(scene, localSec) {
    if (!scene) { return ''; }
    var caps = scene.captions || [];
    var i;
    for (i = 0; i < caps.length; i++) {
      if (localSec >= Number(caps[i].start || 0) && (localSec < Number(caps[i].end || scene.durationSec) || i === caps.length - 1)) {
        return String(caps[i].text || scene.text || scene.title);
      }
    }
    return String(caps.length ? caps[0].text : (scene.text || scene.title));
  }

  /* ------------------------------------------------------------------------
     Canvas2D Drawing Primitives (ROC van Amsterdam Motion-Graphics Studio)
     ------------------------------------------------------------------------ */

  function drawRoundedRect(ctx, x, y, w, h, r, fill, stroke, lineWidth) {
    var rad = Math.min(r || 0, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lineWidth || 2;
      ctx.stroke();
    }
  }

  function wrapCanvasText(ctx, text, x, y, maxW, lineH, maxLines) {
    var words = String(text || '').split(/\s+/);
    var line = '';
    var lines = [];
    var i;
    for (i = 0; i < words.length; i++) {
      var test = line ? (line + ' ' + words[i]) : words[i];
      if (ctx.measureText(test).width > maxW && line) {
        lines.push(line);
        line = words[i];
        if (maxLines && lines.length >= maxLines) { break; }
      } else {
        line = test;
      }
    }
    if (line && (!maxLines || lines.length < maxLines)) {
      lines.push(line);
    }
    for (i = 0; i < lines.length; i++) {
      ctx.fillText(lines[i], x, y + i * lineH);
    }
    return lines.length;
  }

  function drawSceneVisual(ctx, week, sceneIdx, phase, pulse, scene, themeRule) {
    var vx = 40;
    var vy = 104;
    var vw = 530;
    var vh = 354;
    var animShift = Math.sin(phase * Math.PI * 2) * 14;
    var scanX = vx + 26 + ((phase * 440) % 440);

    /* Visual stage card */
    drawRoundedRect(ctx, vx, vy, vw, vh, 14, PALETTE.surface, PALETTE.border, 2);

    /* Distinct week-specific domain illustrations + animated cues */
    if (week === 1) {
      /* Week 1: Phishing, Smishing & Quishing */
      if (sceneIdx === 0 || sceneIdx === 2) {
        /* Inbox / Email Header Forensic Frame */
        drawRoundedRect(ctx, vx + 24, vy + 24, 482, 236, 10, PALETTE.bg, PALETTE.anthracite, 2.5);
        drawRoundedRect(ctx, vx + 24, vy + 24, 482, 36, 8, PALETTE.anthracite, null);
        ctx.fillStyle = PALETTE.red;
        ctx.beginPath(); ctx.arc(vx + 46, vy + 42, 6, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#FCD34D';
        ctx.beginPath(); ctx.arc(vx + 66, vy + 42, 6, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#6EE7B7';
        ctx.beginPath(); ctx.arc(vx + 86, vy + 42, 6, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = PALETTE.surface;
        ctx.font = '700 14px system-ui, sans-serif';
        ctx.fillText(sceneIdx === 0 ? 'INKOMENDE MAIL — CONTROLEER AFZENDER' : 'FORENSISCHE LINK- & HEADERCHECK', vx + 108, vy + 47);

        drawRoundedRect(ctx, vx + 44, vy + 76, 442, 40, 8, PALETTE.dangerBg, PALETTE.danger, 2);
        ctx.fillStyle = PALETTE.danger;
        ctx.font = '700 15px ui-monospace, monospace';
        ctx.fillText('Van: service@pakket-spoed-check.xyz', vx + 58, vy + 101);

        drawRoundedRect(ctx, vx + 44, vy + 130, 442, 46, 8, PALETTE.surface, PALETTE.border, 1.5);
        ctx.fillStyle = PALETTE.ink;
        ctx.font = '600 14px system-ui, sans-serif';
        ctx.fillText('Link-doel: https://login-check-nl.top/verifieer', vx + 58, vy + 158);

        /* Animated scanning loupe ring */
        var lx = vx + 130 + (phase * 280) % 280;
        ctx.strokeStyle = PALETTE.red;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.arc(lx, vy + 124, 28 + pulse * 5, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(lx + 20, vy + 144); ctx.lineTo(lx + 38, vy + 162); ctx.stroke();

        drawRoundedRect(ctx, vx + 44, vy + 194, 240, 44, 8, PALETTE.redDark, null);
        ctx.fillStyle = PALETTE.surface;
        ctx.font = '700 14px system-ui, sans-serif';
        ctx.fillText('SPOED + NEP-DOMEIN', vx + 64, vy + 221);
      } else if (sceneIdx === 1) {
        /* Smartphone Smishing & QR Quishing */
        drawRoundedRect(ctx, vx + 42, vy + 22, 186, 310, 22, PALETTE.anthracite, null);
        drawRoundedRect(ctx, vx + 54, vy + 46, 162, 260, 12, PALETTE.surface, null);
        drawRoundedRect(ctx, vx + 66, vy + 66, 138, 68, 10, PALETTE.warningBg, PALETTE.warning, 2);
        ctx.fillStyle = PALETTE.anthracite;
        ctx.font = '700 13px system-ui, sans-serif';
        ctx.fillText('SMS: Pakket vast!', vx + 76, vy + 92);
        ctx.fillText('Betaal EUR 1,99', vx + 76, vy + 114);
        drawRoundedRect(ctx, vx + 66, vy + 150, 138, 42, 8, PALETTE.dangerBg, PALETTE.danger, 2);
        ctx.fillStyle = PALETTE.danger;
        ctx.font = '700 12px ui-monospace, monospace';
        ctx.fillText('dhl-track.top/pay', vx + 74, vy + 175);

        /* QR sticker meter on right */
        drawRoundedRect(ctx, vx + 266, vy + 46, 222, 262, 14, PALETTE.bg, PALETTE.slate, 2.5);
        ctx.fillStyle = PALETTE.anthracite;
        ctx.font = '700 15px system-ui, sans-serif';
        ctx.fillText('QR-QUISHING CHECK', vx + 294, vy + 78);
        drawRoundedRect(ctx, vx + 318, vy + 98, 118, 118, 8, PALETTE.surface, PALETTE.red, 3);
        var qi, qj;
        for (qi = 0; qi < 5; qi++) {
          for (qj = 0; qj < 5; qj++) {
            if ((qi + qj) % 2 === 0 || (qi < 2 && qj < 2)) {
              ctx.fillStyle = PALETTE.anthracite;
              ctx.fillRect(vx + 330 + qi * 19, vy + 110 + qj * 19, 14, 14);
            }
          }
        }
        /* Animated red scan bar across QR */
        var scanY = vy + 106 + ((phase * 102) % 102);
        ctx.fillStyle = PALETTE.red;
        ctx.fillRect(vx + 322, scanY, 110, 4);
        drawRoundedRect(ctx, vx + 294, vy + 236, 166, 48, 8, PALETTE.dangerBg, PALETTE.danger, 2);
        ctx.fillStyle = PALETTE.danger;
        ctx.font = '700 13px system-ui, sans-serif';
        ctx.fillText('Opgeplakte sticker?', vx + 314, vy + 265);
      } else {
        /* Safe Action Checklist */
        var steps1 = ['1. Niet klikken op de link', '2. Open zelf de officiele app', '3. Blokkeer & meld bij school/ICT', '4. Toch geklikt? Bel bank & meld!'];
        for (var s1 = 0; s1 < steps1.length; s1++) {
          var active1 = Math.floor(phase * 4) === s1;
          drawRoundedRect(ctx, vx + 34, vy + 32 + s1 * 74, 462, 58, 10, active1 ? PALETTE.successBg : PALETTE.bg, active1 ? PALETTE.success : PALETTE.border, active1 ? 3 : 1.5);
          ctx.fillStyle = active1 ? PALETTE.success : PALETTE.ink;
          ctx.font = '700 17px system-ui, sans-serif';
          ctx.fillText(steps1[s1], vx + 54, vy + 68 + s1 * 74);
        }
      }
    } else if (week === 2) {
      /* Week 2: Accounts, Wachtwoorden, 2FA & KopieID */
      if (sceneIdx === 0 || sceneIdx === 1) {
        /* Password Crack-Time Race & 2FA Vault */
        ctx.fillStyle = PALETTE.anthracite;
        ctx.font = '700 17px system-ui, sans-serif';
        ctx.fillText('WACHTWOORD-KRACHT & 2FA-SCHILD', vx + 28, vy + 40);
        var weakW = Math.min(430, 80 + phase * 350);
        drawRoundedRect(ctx, vx + 28, vy + 68, 470, 56, 8, PALETTE.dangerBg, PALETTE.danger, 2);
        drawRoundedRect(ctx, vx + 34, vy + 94, weakW, 20, 6, PALETTE.danger, null);
        ctx.fillStyle = PALETTE.danger;
        ctx.font = '700 14px ui-monospace, monospace';
        ctx.fillText('Welkom123 -> Gekraakt in seconden!', vx + 40, vy + 88);

        var strongW = Math.min(430, 40 + phase * 80);
        drawRoundedRect(ctx, vx + 28, vy + 142, 470, 56, 8, PALETTE.successBg, PALETTE.success, 2);
        drawRoundedRect(ctx, vx + 34, vy + 168, strongW, 20, 6, PALETTE.success, null);
        ctx.fillStyle = PALETTE.success;
        ctx.font = '700 14px ui-monospace, monospace';
        ctx.fillText('Fiets!Kanaal#Tram42 -> Eeuwen + 2FA', vx + 40, vy + 162);

        /* Rolling 2FA code box */
        drawRoundedRect(ctx, vx + 28, vy + 220, 470, 104, 12, PALETTE.anthracite, PALETTE.red, 3);
        ctx.fillStyle = '#C9D1DA';
        ctx.font = '700 13px system-ui, sans-serif';
        ctx.fillText('AUTHENTICATOR-APP (2FA) — DEEL CODE NOOIT', vx + 48, vy + 252);
        var codeNum = String(100000 + Math.floor(phase * 899999) % 899999);
        ctx.fillStyle = '#6EE7B7';
        ctx.font = '800 34px ui-monospace, monospace';
        ctx.fillText(codeNum.slice(0, 3) + ' ' + codeNum.slice(3), vx + 48, vy + 300);
      } else {
        /* KopieID BSN Redaction Card */
        drawRoundedRect(ctx, vx + 46, vy + 34, 438, 280, 14, PALETTE.bg, PALETTE.anthracite, 3);
        drawRoundedRect(ctx, vx + 46, vy + 34, 438, 48, 12, PALETTE.info, null);
        ctx.fillStyle = PALETTE.surface;
        ctx.font = '700 16px system-ui, sans-serif';
        ctx.fillText('KOPIEID-APP — BESCHERM JE BSN & PASFOTO', vx + 68, vy + 64);

        /* Redacted Photo + BSN stripes animated */
        drawRoundedRect(ctx, vx + 70, vy + 104, 110, 134, 8, PALETTE.anthracite, PALETTE.red, 3);
        ctx.fillStyle = PALETTE.surface;
        ctx.font = '700 14px system-ui, sans-serif';
        ctx.fillText('AFGESCHERMD', vx + 74, vy + 176);

        drawRoundedRect(ctx, vx + 204, vy + 114, 250, 34, 6, PALETTE.surface, PALETTE.border, 1.5);
        ctx.fillStyle = PALETTE.ink;
        ctx.font = '700 14px system-ui, sans-serif';
        ctx.fillText('Naam: S. de Vries', vx + 216, vy + 136);

        drawRoundedRect(ctx, vx + 204, vy + 162, 250, 36, 6, PALETTE.anthracite, PALETTE.red, 2.5);
        ctx.fillStyle = '#FCA5A5';
        ctx.font = '700 14px ui-monospace, monospace';
        ctx.fillText('BSN: [DOORSTREEPT]', vx + 218, vy + 185);

        /* Diagonal Watermark Strip */
        drawRoundedRect(ctx, vx + 70, vy + 254, 384, 38, 8, PALETTE.redSoft, PALETTE.redDark, 2);
        ctx.fillStyle = PALETTE.redDark;
        ctx.font = '700 14px system-ui, sans-serif';
        ctx.fillText('WATERMERK: Kopie Stage — ' + formatTime(phase * 30), vx + 88 + animShift * 0.4, vy + 278);
      }
    } else if (week === 3) {
      /* Week 3: Online Fraude, Geldezels, Crypto & AI-Deepfakes */
      ctx.fillStyle = PALETTE.anthracite;
      ctx.font = '700 17px system-ui, sans-serif';
      ctx.fillText(sceneIdx < 2 ? 'AI-STEMKLOON & GELDEZEL-ALARM' : 'WEBSHOP-CHECK & 4-OGEN CONTROLE', vx + 28, vy + 40);

      /* Animated Audio Waveform Analyzer */
      drawRoundedRect(ctx, vx + 28, vy + 60, 474, 128, 12, PALETTE.anthracite, PALETTE.red, 2.5);
      ctx.fillStyle = '#FCA5A5';
      ctx.font = '700 13px ui-monospace, monospace';
      ctx.fillText('AI VOICE-CLONE DETECTIE — BEL ZELF TERUG OP OUD NUMMER', vx + 46, vy + 88);
      for (var wb = 0; wb < 26; wb++) {
        var barH = 14 + Math.abs(Math.sin(phase * 12 + wb * 0.65)) * 56;
        ctx.fillStyle = wb % 3 === 0 ? PALETTE.red : '#6EE7B7';
        ctx.fillRect(vx + 46 + wb * 17, vy + 140 - barH * 0.5, 10, barH);
      }

      /* Bottom verification cards */
      drawRoundedRect(ctx, vx + 28, vy + 206, 228, 126, 10, PALETTE.warningBg, PALETTE.warning, 2);
      ctx.fillStyle = PALETTE.anthracite;
      ctx.font = '700 15px system-ui, sans-serif';
      ctx.fillText('Geldezel = Strafbaar', vx + 44, vy + 238);
      ctx.font = '600 13px system-ui, sans-serif';
      wrapCanvasText(ctx, 'Leen NOOIT je bankpas of pincode uit voor snel geld.', vx + 44, vy + 266, 196, 20, 3);

      drawRoundedRect(ctx, vx + 274, vy + 206, 228, 126, 10, PALETTE.successBg, PALETTE.success, 2);
      ctx.fillStyle = PALETTE.success;
      ctx.font = '700 15px system-ui, sans-serif';
      ctx.fillText('Check Verkoper & Bel', vx + 290, vy + 238);
      ctx.fillStyle = PALETTE.ink;
      ctx.font = '600 13px system-ui, sans-serif';
      wrapCanvasText(ctx, 'Politie.nl/check, KvK en altijd zelf terugbellen.', vx + 290, vy + 266, 196, 20, 3);
    } else if (week === 4) {
      /* Week 4: Ransomware, Updates, Netwerken & 3-2-1 Back-up */
      ctx.fillStyle = PALETTE.anthracite;
      ctx.font = '700 17px system-ui, sans-serif';
      ctx.fillText('NETWERK-ISOLATIE & 3-2-1 OFFLINE BACK-UP', vx + 28, vy + 40);

      /* Network topology nodes */
      var n1x = vx + 94, n1y = vy + 148;
      var n2x = vx + 266, n2y = vy + 148;
      var n3x = vx + 436, n3y = vy + 148;

      /* Link 1-2 infected pulse; Link 2-3 AIR GAP! */
      ctx.strokeStyle = PALETTE.danger;
      ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(n1x + 44, n1y); ctx.lineTo(n2x - 44, n2y); ctx.stroke();

      /* Animated danger packet */
      var pktX = n1x + 48 + ((phase * 120) % 76);
      ctx.fillStyle = PALETTE.red;
      ctx.beginPath(); ctx.arc(pktX, n1y, 8 + pulse * 3, 0, Math.PI * 2); ctx.fill();

      /* Air-gap dashed barrier between Node 2 and Backup Node 3 */
      ctx.setLineDash([8, 6]);
      ctx.strokeStyle = PALETTE.success;
      ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(vx + 350, vy + 74); ctx.lineTo(vx + 350, vy + 224); ctx.stroke();
      ctx.setLineDash([]);

      drawRoundedRect(ctx, n1x - 54, n1y - 44, 108, 88, 12, PALETTE.dangerBg, PALETTE.danger, 3);
      ctx.fillStyle = PALETTE.danger;
      ctx.font = '700 13px system-ui, sans-serif';
      ctx.fillText('BESMET', n1x - 28, n1y - 6);
      ctx.fillText('STEKKER UIT', n1x - 42, n1y + 18);

      drawRoundedRect(ctx, n2x - 54, n2y - 44, 108, 88, 12, PALETTE.warningBg, PALETTE.warning, 3);
      ctx.fillStyle = PALETTE.anthracite;
      ctx.font = '700 13px system-ui, sans-serif';
      ctx.fillText('WIFI / VPN', n2x - 36, n2y - 6);
      ctx.fillText('PUBLICROAM', n2x - 44, n2y + 18);

      drawRoundedRect(ctx, n3x - 54, n3y - 44, 108, 88, 12, PALETTE.successBg, PALETTE.success, 3);
      ctx.fillStyle = PALETTE.success;
      ctx.font = '700 13px system-ui, sans-serif';
      ctx.fillText('3-2-1 KLUIS', n3x - 40, n3y - 6);
      ctx.fillText('OFFLINE', n3x - 28, n3y + 18);

      drawRoundedRect(ctx, vx + 28, vy + 244, 474, 86, 10, PALETTE.anthracite, null);
      ctx.fillStyle = PALETTE.surface;
      ctx.font = '700 15px system-ui, sans-serif';
      ctx.fillText('Ransomware-actie: Niet betalen • Niet herstarten • Wel melden', vx + 46, vy + 280);
      ctx.fillStyle = '#6EE7B7';
      ctx.font = '600 13px ui-monospace, monospace';
      ctx.fillText('nomoreransom.org • Politie 0900-8844 • AP 72 uur', vx + 46, vy + 308);
    } else {
      /* Week 5: Cyber Response Desk, 8-Stappenplan, 13 Meldpunten & Welzijn */
      ctx.fillStyle = PALETTE.anthracite;
      ctx.font = '700 17px system-ui, sans-serif';
      ctx.fillText('CYBER RESPONSE DESK — 8 STAPPEN & HULP ZONDER SCHAAMTE', vx + 24, vy + 40);

      /* 8-step illuminated stairs */
      for (var st = 0; st < 8; st++) {
        var bx = vx + 26 + st * 58;
        var bh = 36 + st * 14;
        var by = vy + 206 - bh;
        var isLit = Math.floor(phase * 8) === st;
        drawRoundedRect(ctx, bx, by, 50, bh, 6, isLit ? PALETTE.red : PALETTE.infoBg, isLit ? PALETTE.redDark : PALETTE.info, 2);
        ctx.fillStyle = isLit ? PALETTE.surface : PALETTE.anthracite;
        ctx.font = '800 16px system-ui, sans-serif';
        ctx.fillText(String(st + 1), bx + 20, by + 26);
      }

      /* Safe help banner */
      drawRoundedRect(ctx, vx + 26, vy + 226, 478, 104, 12, PALETTE.infoBg, PALETTE.info, 2.5);
      ctx.fillStyle = PALETTE.info;
      ctx.font = '800 16px system-ui, sans-serif';
      ctx.fillText('Sextortion of afpersing? Het is nooit jouw schuld.', vx + 44, vy + 258);
      ctx.fillStyle = PALETTE.ink;
      ctx.font = '600 14px system-ui, sans-serif';
      ctx.fillText('Helpwanted: 020-2615275 • Politie: 0900-8844 • 112 bij spoed', vx + 44, vy + 286);
      ctx.fillText('Fraudehelpdesk: 088-786 73 72 • AP-datalek: binnen 72 uur', vx + 44, vy + 310);
    }

    /* Animated subtle playhead indicator dot along bottom of visual panel */
    ctx.fillStyle = PALETTE.red;
    ctx.fillRect(vx + 16, vy + vh - 10, Math.max(18, (vw - 32) * clamp(phase, 0, 1)), 5);
    /* Suppress unused lint for scanX / themeRule */
    if (scanX < 0 && !themeRule) { return; }
  }

  function renderStudioFrame(ctx, state) {
    if (!ctx) { return; }
    var scene = state.scenes[state.activeSceneIdx] || state.scenes[0];
    var localSec = scene ? clamp(state.currentTimeSec - scene.startSec, 0, scene.durationSec) : 0;
    var phase = scene && scene.durationSec > 0 ? clamp(localSec / scene.durationSec, 0, 1) : 0;
    var pulse = state.reducedMotion ? 0.5 : (0.5 + 0.5 * Math.sin(state.animTick * 4.5));

    /* Background */
    ctx.fillStyle = PALETTE.bg;
    ctx.fillRect(0, 0, CANVAS_W, CANVAS_H);

    /* Top ROC van Amsterdam institutional bar */
    ctx.fillStyle = PALETTE.anthracite;
    ctx.fillRect(0, 0, CANVAS_W, 78);
    ctx.fillStyle = PALETTE.red;
    ctx.fillRect(0, 0, CANVAS_W, 7);

    /* Crisp official ROC van Amsterdam 2-square mark in video header */
    drawRoundedRect(ctx, 26, 18, 96, 44, 3, PALETTE.surface, PALETTE.border, 1);
    drawRoundedRect(ctx, 122, 18, 96, 44, 3, PALETTE.red, null);
    ctx.save();
    ctx.textAlign = 'center';
    ctx.fillStyle = PALETTE.redDark;
    ctx.font = '800 12px system-ui, sans-serif';
    ctx.fillText('roc van', 74, 36);
    ctx.fillText('amsterdam', 74, 52);
    ctx.fillStyle = PALETTE.surface;
    ctx.font = '700 11px system-ui, sans-serif';
    ctx.fillText('podium voor', 170, 36);
    ctx.fillText('talent', 170, 52);
    ctx.restore();

    ctx.fillStyle = PALETTE.surface;
    ctx.font = '700 19px system-ui, sans-serif';
    ctx.fillText('Week ' + state.week + ' • Niveau ' + state.level + ' — ' + state.videoTitle.slice(0, 42), 234, 40);
    ctx.fillStyle = '#C9D1DA';
    ctx.font = '600 13px system-ui, sans-serif';
    ctx.fillText('ROC van Amsterdam · Alle mbo-colleges | Scène ' + (state.activeSceneIdx + 1) + ' van ' + state.scenes.length, 234, 61);

    /* Left animated visual storyboard */
    drawSceneVisual(ctx, state.week, state.activeSceneIdx, phase, pulse, scene, state.themeRule);

    /* Right editorial callout card */
    var rx = 594;
    var ry = 104;
    var rw = 326;
    var rh = 354;
    drawRoundedRect(ctx, rx, ry, rw, rh, 14, PALETTE.surface, PALETTE.border, 2);
    drawRoundedRect(ctx, rx, ry, rw, 10, 6, PALETTE.red, null);

    drawRoundedRect(ctx, rx + 20, ry + 26, 134, 28, 14, PALETTE.redSoft, PALETTE.redDark, 1.5);
    ctx.fillStyle = PALETTE.redDark;
    ctx.font = '700 13px system-ui, sans-serif';
    ctx.fillText('SCÈNE ' + (state.activeSceneIdx + 1) + ' VAN ' + state.scenes.length, rx + 36, ry + 45);

    ctx.fillStyle = PALETTE.anthracite;
    ctx.font = '800 22px system-ui, sans-serif';
    var titleLines = wrapCanvasText(ctx, scene ? scene.title : '', rx + 20, ry + 86, rw - 40, 28, 3);

    ctx.fillStyle = PALETTE.ink;
    ctx.font = '500 16px system-ui, sans-serif';
    wrapCanvasText(ctx, scene ? (scene.keyPoint || scene.text) : '', rx + 20, ry + 96 + titleLines * 28, rw - 40, 24, 5);

    /* Basisregel footer pill inside right card */
    drawRoundedRect(ctx, rx + 20, ry + rh - 82, rw - 40, 64, 10, PALETTE.anthracite, null);
    ctx.fillStyle = '#FF6B81';
    ctx.font = '700 11px system-ui, sans-serif';
    ctx.fillText('BASISREGEL', rx + 34, ry + rh - 58);
    ctx.fillStyle = PALETTE.surface;
    ctx.font = '700 14px system-ui, sans-serif';
    wrapCanvasText(ctx, state.themeRule, rx + 34, ry + rh - 36, rw - 68, 18, 2);

    /* Bottom studio timeline bar */
    ctx.fillStyle = PALETTE.anthracite;
    ctx.fillRect(0, 482, CANVAS_W, 58);
    var totalProgress = state.totalSec > 0 ? clamp(state.currentTimeSec / state.totalSec, 0, 1) : 0;
    drawRoundedRect(ctx, 40, 502, 740, 14, 7, '#3A3633', null);
    drawRoundedRect(ctx, 40, 502, Math.max(14, 740 * totalProgress), 14, 7, PALETTE.red, null);

    /* Scene markers */
    var si;
    for (si = 1; si < state.scenes.length; si++) {
      var mx = 40 + (state.scenes[si].startSec / state.totalSec) * 740;
      ctx.fillStyle = PALETTE.surface;
      ctx.fillRect(mx - 1, 499, 2, 20);
    }

    ctx.fillStyle = PALETTE.surface;
    ctx.font = '700 15px ui-monospace, monospace';
    ctx.fillText(formatTime(state.currentTimeSec) + ' / ' + formatTime(state.totalSec), 800, 514);
  }

  /* ------------------------------------------------------------------------
     Public Mount API
     ------------------------------------------------------------------------ */

  function mount(containerEl, opts) {
    if (!containerEl) {
      throw new TypeError('ROCvAVideoStudio.mount requires a DOM container element.');
    }
    var o = opts || {};
    var week = clamp(o.week || 1, 1, 5);
    var level = clamp(o.level || 2, 1, 4);
    var built = buildSceneTimeline(week, level, o.storyboard, o.narrationClips);
    var narrationEngine = o.narrationEngine || (typeof window !== 'undefined' && window.ROCvANarration ? window.ROCvANarration : null);
    var mediaPaths = (o.mediaPaths && typeof o.mediaPaths === 'object') ? o.mediaPaths : null;
    var doc = containerEl.ownerDocument || (typeof document !== 'undefined' ? document : null);
    if (!doc) {
      throw new Error('ROCvAVideoStudio.mount requires a DOM document.');
    }

    var uid = nextUid('rocva-vs');
    var transcriptId = uid + '-transcript';

    var state = {
      week: week,
      level: level,
      videoTitle: o.videoTitle || built.videoTitle,
      themeRule: o.themeRule || built.themeRule,
      scenes: built.scenes,
      totalSec: built.totalSec,
      activeSceneIdx: 0,
      currentTimeSec: 0,
      playing: false,
      speed: 1,
      captionsVisible: true,
      transcriptOpen: false,
      nativeVideoOpen: false,
      reducedMotion: prefersReducedMotion(),
      animTick: 0,
      rafId: null,
      timerId: null,
      lastTs: 0,
      destroyed: false
    };

    containerEl.setAttribute('data-video-player', 'true');
    containerEl.classList.add('vs-root');
    containerEl.innerHTML = '';

    /* Header row with honest voice-source badge */
    var header = doc.createElement('div');
    header.className = 'vs-header';

    var headingWrap = doc.createElement('div');
    headingWrap.className = 'vs-heading-wrap';
    var headingTitle = doc.createElement('strong');
    headingTitle.className = 'vs-title';
    headingTitle.textContent = 'Uitlegvideo: ' + state.videoTitle;
    var sceneIndicator = doc.createElement('span');
    sceneIndicator.className = 'vs-scene-indicator';
    sceneIndicator.setAttribute('data-video-scene-label', 'true');
    headingWrap.appendChild(headingTitle);
    headingWrap.appendChild(sceneIndicator);

    var badgeEl = doc.createElement('span');
    badgeEl.className = 'vs-voice-badge';
    badgeEl.setAttribute('data-voice-source-badge', 'true');
    badgeEl.setAttribute('aria-live', 'polite');

    header.appendChild(headingWrap);
    header.appendChild(badgeEl);
    containerEl.appendChild(header);

    /* Stage container */
    var stageWrap = doc.createElement('div');
    stageWrap.className = 'vs-stage';

    var canvas = doc.createElement('canvas');
    canvas.className = 'vs-canvas';
    canvas.setAttribute('data-video-canvas', 'true');
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', 'Geanimeerde uitlegvideo voor Week ' + week + ' Niveau ' + level);
    canvas.width = CANVAS_W;
    canvas.height = CANVAS_H;
    canvas.style.width = '100%';
    canvas.style.height = 'auto';
    canvas.style.aspectRatio = '16 / 9';
    canvas.style.display = 'block';
    stageWrap.appendChild(canvas);

    /* Native MP4/WebM host (created lazily ONLY on explicit user toggle over HTTP/HTTPS) */
    var nativeWrap = doc.createElement('div');
    nativeWrap.className = 'vs-native-wrap';
    nativeWrap.hidden = true;
    stageWrap.appendChild(nativeWrap);

    containerEl.appendChild(stageWrap);

    /* Live JS-driven Dutch subtitles */
    var captionEl = doc.createElement('div');
    captionEl.className = 'vs-captions';
    captionEl.setAttribute('data-video-captions', 'true');
    captionEl.setAttribute('aria-live', 'polite');
    containerEl.appendChild(captionEl);

    /* Scrubber bar (>=44px height) */
    var scrubWrap = doc.createElement('div');
    scrubWrap.className = 'vs-scrubber-row';

    var scrubber = doc.createElement('input');
    scrubber.type = 'range';
    scrubber.className = 'vs-scrubber';
    scrubber.setAttribute('data-video-scrubber', 'true');
    scrubber.setAttribute('aria-label', 'Tijdlijn uitlegvideo');
    scrubber.min = '0';
    scrubber.max = String(state.totalSec);
    scrubber.step = '0.1';
    scrubber.value = '0';
    scrubber.style.minHeight = '44px';
    scrubber.style.minWidth = '120px';
    scrubber.style.width = '100%';

    var timeDisplay = doc.createElement('span');
    timeDisplay.className = 'vs-time';
    timeDisplay.setAttribute('data-video-time', 'true');
    timeDisplay.textContent = '0:00 / ' + formatTime(state.totalSec);

    scrubWrap.appendChild(scrubber);
    scrubWrap.appendChild(timeDisplay);
    containerEl.appendChild(scrubWrap);

    /* Controls bar (every control >= 44x44px, zero [title]) */
    var controls = doc.createElement('div');
    controls.className = 'vs-controls';

    function makeBtn(attrName, labelText, extraClass) {
      var b = doc.createElement('button');
      b.type = 'button';
      b.className = 'btn vs-btn' + (extraClass ? (' ' + extraClass) : '');
      b.setAttribute(attrName, 'true');
      b.style.minHeight = '44px';
      b.style.minWidth = '44px';
      b.textContent = labelText;
      return b;
    }

    var playBtn = makeBtn('data-video-play', 'Afspelen', 'btn-primary');
    playBtn.setAttribute('aria-pressed', 'false');

    var prevBtn = makeBtn('data-video-prev', 'Vorige scène', 'btn-secondary');
    var nextBtn = makeBtn('data-video-next', 'Volgende scène', 'btn-secondary');

    var speedSelect = doc.createElement('select');
    speedSelect.className = 'input vs-speed';
    speedSelect.setAttribute('data-video-speed', 'true');
    speedSelect.setAttribute('aria-label', 'Afspeelsnelheid');
    speedSelect.style.minHeight = '44px';
    speedSelect.style.minWidth = '78px';
    speedSelect.style.width = 'auto';
    var ri;
    for (ri = 0; ri < VALID_RATES.length; ri++) {
      var opt = doc.createElement('option');
      opt.value = String(VALID_RATES[ri]);
      opt.textContent = VALID_RATES[ri] + 'x';
      if (VALID_RATES[ri] === 1) { opt.selected = true; }
      speedSelect.appendChild(opt);
    }

    var capToggleBtn = makeBtn('data-video-captions-toggle', 'Ondertiteling aan', 'btn-secondary');
    capToggleBtn.setAttribute('aria-pressed', 'true');

    var transcriptBtn = makeBtn('data-video-transcript-toggle', 'Transcript', 'btn-secondary');
    transcriptBtn.setAttribute('aria-expanded', 'false');
    transcriptBtn.setAttribute('aria-controls', transcriptId);

    controls.appendChild(playBtn);
    controls.appendChild(prevBtn);
    controls.appendChild(nextBtn);
    controls.appendChild(speedSelect);
    controls.appendChild(capToggleBtn);
    controls.appendChild(transcriptBtn);

    /* Optional HTTP/HTTPS native video toggle + download (NEVER in file:// or static HTML!) */
    var safeMp4 = (mediaPaths && isSafeMediaPath(mediaPaths.mp4)) ? mediaPaths.mp4 : null;
    var safeWebm = (mediaPaths && isSafeMediaPath(mediaPaths.webm)) ? mediaPaths.webm : null;
    var safeVtt = (mediaPaths && isSafeMediaPath(mediaPaths.vtt)) ? mediaPaths.vtt : null;
    var nativeToggleBtn = null;
    var nativeVideoEl = null;

    if (isHttpProtocol() && (safeMp4 || safeWebm)) {
      nativeToggleBtn = makeBtn('data-video-native-toggle', 'MP4-video', 'btn-secondary');
      nativeToggleBtn.setAttribute('aria-pressed', 'false');
      controls.appendChild(nativeToggleBtn);
    }

    containerEl.appendChild(controls);

    /* Collapsible full Dutch transcript (hidden by default for N1 readability & clean layout) */
    var transcriptEl = doc.createElement('div');
    transcriptEl.id = transcriptId;
    transcriptEl.className = 'vs-transcript';
    transcriptEl.setAttribute('data-video-transcript', 'true');
    transcriptEl.hidden = true;
    var ti;
    for (ti = 0; ti < state.scenes.length; ti++) {
      var scItem = state.scenes[ti];
      var block = doc.createElement('div');
      block.className = 'vs-transcript-item';
      var stHeading = doc.createElement('strong');
      stHeading.textContent = 'Scène ' + scItem.sceneNumber + ' (' + formatTime(scItem.startSec) + '): ' + scItem.title;
      var stBody = doc.createElement('div');
      stBody.textContent = scItem.text;
      block.appendChild(stHeading);
      block.appendChild(stBody);
      transcriptEl.appendChild(block);
    }
    containerEl.appendChild(transcriptEl);

    var ctx = null;
    try {
      ctx = canvas.getContext('2d');
    } catch (_eCtx) {
      ctx = null;
    }

    function applyHonestBadge(clipId, overrideInfo) {
      if (overrideInfo && overrideInfo.source) {
        badgeEl.setAttribute('data-voice-source', overrideInfo.source);
        badgeEl.textContent = overrideInfo.label || overrideInfo.source;
        return;
      }
      if (narrationEngine && typeof narrationEngine.applyBadge === 'function') {
        narrationEngine.applyBadge(badgeEl, clipId);
        return;
      }
      var hasSpeech = (typeof window !== 'undefined' &&
        'speechSynthesis' in window &&
        window.speechSynthesis &&
        typeof window.speechSynthesis.speak === 'function');
      if (hasSpeech) {
        badgeEl.setAttribute('data-voice-source', 'speech-synthesis');
        badgeEl.textContent = 'Browserstem (nl-NL)';
      } else {
        badgeEl.setAttribute('data-voice-source', 'captions-only');
        badgeEl.textContent = 'Ondertiteling actief';
      }
    }

    function syncUI() {
      var scene = state.scenes[state.activeSceneIdx] || state.scenes[0];
      var localSec = scene ? clamp(state.currentTimeSec - scene.startSec, 0, scene.durationSec) : 0;
      var capText = findCaptionForScene(scene, localSec);
      sceneIndicator.textContent = 'Scène ' + (state.activeSceneIdx + 1) + ' / ' + state.scenes.length + ' — ' + (scene ? scene.title : '');
      captionEl.textContent = capText;
      captionEl.hidden = !state.captionsVisible;
      capToggleBtn.setAttribute('aria-pressed', state.captionsVisible ? 'true' : 'false');
      capToggleBtn.textContent = state.captionsVisible ? 'Ondertiteling aan' : 'Ondertiteling uit';
      scrubber.value = String(Math.round(state.currentTimeSec * 10) / 10);
      timeDisplay.textContent = formatTime(state.currentTimeSec) + ' / ' + formatTime(state.totalSec);
      playBtn.setAttribute('aria-pressed', state.playing ? 'true' : 'false');
      playBtn.textContent = state.playing ? 'Pauzeer' : 'Afspelen';
      transcriptBtn.setAttribute('aria-expanded', state.transcriptOpen ? 'true' : 'false');
      transcriptEl.hidden = !state.transcriptOpen;
      renderStudioFrame(ctx, state);
    }

    function stopTimers() {
      if (state.rafId !== null && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(state.rafId);
      }
      state.rafId = null;
      if (state.timerId !== null) {
        clearInterval(state.timerId);
      }
      state.timerId = null;
    }

    function triggerNarrationForScene(scene) {
      if (!scene) { return; }
      applyHonestBadge(scene.clipId);
      if (narrationEngine && typeof narrationEngine.play === 'function') {
        if (typeof narrationEngine.setRate === 'function') {
          narrationEngine.setRate(state.speed);
        }
        try {
          narrationEngine.play(scene.clipId, {
            onSourceChange: function (info) {
              if (!state.destroyed) { applyHonestBadge(scene.clipId, info); }
            },
            onError: function () {
              if (!state.destroyed) { applyHonestBadge(scene.clipId); }
            }
          });
        } catch (_eNarr) {
          applyHonestBadge(scene.clipId);
        }
      }
    }

    function advanceClock(dtSec) {
      if (state.destroyed || !state.playing) { return; }
      var prevIdx = state.activeSceneIdx;
      state.currentTimeSec += dtSec * state.speed;
      state.animTick += dtSec * state.speed;
      if (state.currentTimeSec >= state.totalSec) {
        state.currentTimeSec = state.totalSec;
        pause();
        return;
      }
      var sc = findSceneAt(state.scenes, state.currentTimeSec);
      if (sc && sc.index !== prevIdx) {
        state.activeSceneIdx = sc.index;
        triggerNarrationForScene(sc);
      }
      syncUI();
    }

    function rafLoop(ts) {
      if (state.destroyed || !state.playing) { return; }
      var dt = state.lastTs ? Math.min(0.25, Math.max(0.016, (ts - state.lastTs) * 0.001)) : 0.033;
      state.lastTs = ts;
      advanceClock(dt);
      if (state.playing && !state.destroyed) {
        state.rafId = requestAnimationFrame(rafLoop);
      }
    }

    function play() {
      if (state.destroyed) { return; }
      if (state.currentTimeSec >= state.totalSec - 0.05) {
        state.currentTimeSec = 0;
        state.activeSceneIdx = 0;
      }
      state.playing = true;
      state.lastTs = 0;
      var sc = state.scenes[state.activeSceneIdx] || state.scenes[0];
      triggerNarrationForScene(sc);
      syncUI();
      stopTimers();
      if (state.reducedMotion) {
        /* Reduced-motion: clean 250ms discrete step timer, zero rAF loop */
        state.timerId = setInterval(function () {
          advanceClock(0.25);
        }, 250);
      } else if (typeof requestAnimationFrame === 'function') {
        state.rafId = requestAnimationFrame(rafLoop);
      } else {
        state.timerId = setInterval(function () {
          advanceClock(0.1);
        }, 100);
      }
    }

    function pause() {
      state.playing = false;
      stopTimers();
      if (narrationEngine && typeof narrationEngine.pause === 'function') {
        try { narrationEngine.pause(); } catch (_eP) {}
      }
      syncUI();
    }

    function togglePlay() {
      if (state.playing) { pause(); } else { play(); }
    }

    function seekTo(sec) {
      if (state.destroyed) { return; }
      state.currentTimeSec = clamp(sec, 0, state.totalSec);
      var sc = findSceneAt(state.scenes, state.currentTimeSec);
      state.activeSceneIdx = sc ? sc.index : 0;
      state.animTick += 0.35;
      if (narrationEngine && typeof narrationEngine.stop === 'function') {
        try { narrationEngine.stop(); } catch (_eS) {}
      }
      if (state.playing) {
        triggerNarrationForScene(sc);
      } else if (sc) {
        applyHonestBadge(sc.clipId);
      }
      syncUI();
    }

    function goToScene(idx) {
      if (state.destroyed || !state.scenes.length) { return; }
      var wrapped = ((Math.round(idx) % state.scenes.length) + state.scenes.length) % state.scenes.length;
      var sc = state.scenes[wrapped];
      state.activeSceneIdx = wrapped;
      state.currentTimeSec = sc.startSec;
      state.animTick += 0.5;
      if (narrationEngine && typeof narrationEngine.stop === 'function') {
        try { narrationEngine.stop(); } catch (_eG) {}
      }
      if (state.playing) {
        triggerNarrationForScene(sc);
      } else {
        applyHonestBadge(sc.clipId);
      }
      syncUI();
    }

    function setSpeed(rate) {
      var r = clamp(rate, 0.75, 1.5);
      state.speed = r;
      speedSelect.value = String(r);
      if (narrationEngine && typeof narrationEngine.setRate === 'function') {
        try { narrationEngine.setRate(r); } catch (_eR) {}
      }
      if (nativeVideoEl) {
        try { nativeVideoEl.playbackRate = r; } catch (_eVR) {}
      }
      syncUI();
    }

    function setCaptionsVisible(visible) {
      state.captionsVisible = Boolean(visible);
      syncUI();
    }

    function toggleNativeVideo() {
      if (!nativeToggleBtn) { return; }
      state.nativeVideoOpen = !state.nativeVideoOpen;
      nativeToggleBtn.setAttribute('aria-pressed', state.nativeVideoOpen ? 'true' : 'false');
      nativeToggleBtn.textContent = state.nativeVideoOpen ? 'Interactieve Studio' : 'MP4-video';
      if (state.nativeVideoOpen) {
        pause();
        if (!nativeVideoEl) {
          nativeVideoEl = doc.createElement('video');
          nativeVideoEl.controls = true;
          nativeVideoEl.playsInline = true;
          nativeVideoEl.preload = 'metadata';
          nativeVideoEl.width = 854;
          nativeVideoEl.height = 480;
          nativeVideoEl.className = 'vs-native-video';
          if (safeMp4) {
            var srcMp4 = doc.createElement('source');
            srcMp4.src = safeMp4;
            srcMp4.type = 'video/mp4';
            nativeVideoEl.appendChild(srcMp4);
          }
          if (safeWebm) {
            var srcWebm = doc.createElement('source');
            srcWebm.src = safeWebm;
            srcWebm.type = 'video/webm';
            nativeVideoEl.appendChild(srcWebm);
          }
          if (safeVtt) {
            var trk = doc.createElement('track');
            trk.kind = 'subtitles';
            trk.srclang = 'nl';
            trk.label = 'Nederlands';
            trk.src = safeVtt;
            trk.default = true;
            nativeVideoEl.appendChild(trk);
          }
          nativeWrap.appendChild(nativeVideoEl);
        }
        canvas.hidden = true;
        nativeWrap.hidden = false;
      } else {
        if (nativeVideoEl) {
          try { nativeVideoEl.pause(); } catch (_eNP) {}
        }
        nativeWrap.hidden = true;
        canvas.hidden = false;
        syncUI();
      }
    }

    /* Bind DOM listeners */
    playBtn.addEventListener('click', togglePlay);
    prevBtn.addEventListener('click', function () { goToScene(state.activeSceneIdx - 1); });
    nextBtn.addEventListener('click', function () { goToScene(state.activeSceneIdx + 1); });
    scrubber.addEventListener('input', function () { seekTo(parseFloat(scrubber.value)); });
    scrubber.addEventListener('change', function () { seekTo(parseFloat(scrubber.value)); });
    speedSelect.addEventListener('change', function () { setSpeed(parseFloat(speedSelect.value)); });
    capToggleBtn.addEventListener('click', function () { setCaptionsVisible(!state.captionsVisible); });
    transcriptBtn.addEventListener('click', function () {
      state.transcriptOpen = !state.transcriptOpen;
      syncUI();
    });
    if (nativeToggleBtn) {
      nativeToggleBtn.addEventListener('click', toggleNativeVideo);
    }

    /* Initial synchronous render (no play(), zero audio/network probes!) */
    applyHonestBadge(state.scenes[0] ? state.scenes[0].clipId : ('n' + level + '-w' + week + '-video-s1'));
    syncUI();

    return {
      play: play,
      pause: pause,
      togglePlay: togglePlay,
      seekTo: seekTo,
      goToScene: goToScene,
      setSpeed: setSpeed,
      setCaptionsVisible: setCaptionsVisible,
      getState: function () {
        return {
          week: state.week,
          level: state.level,
          activeSceneIndex: state.activeSceneIdx,
          sceneCount: state.scenes.length,
          currentTimeSec: state.currentTimeSec,
          totalSec: state.totalSec,
          playing: state.playing,
          speed: state.speed,
          captionsVisible: state.captionsVisible,
          transcriptOpen: state.transcriptOpen,
          voiceSource: badgeEl.getAttribute('data-voice-source') || 'captions-only'
        };
      },
      destroy: function () {
        state.destroyed = true;
        stopTimers();
        if (narrationEngine && typeof narrationEngine.stop === 'function') {
          try { narrationEngine.stop(); } catch (_eD) {}
        }
        if (nativeVideoEl) {
          try { nativeVideoEl.pause(); } catch (_eDV) {}
        }
      }
    };
  }

  return {
    version: '1.0.0',
    CANVAS_W: CANVAS_W,
    CANVAS_H: CANVAS_H,
    VALID_RATES: VALID_RATES,
    isSafeMediaPath: isSafeMediaPath,
    mount: mount
  };
});
