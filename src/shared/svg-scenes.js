/* ==========================================================================
   ROC van Amsterdam — MBO College Westpoort Vector & Canvas Toolkit
   Zero-CDN, XML-Safe SVG Builders, Tactile Device Frames & Celebration Canvas
   Dual-runtime (Browser window.ROCvASVG + Node CommonJS module.exports)
   ========================================================================== */

(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCvASVG = api;
  } else if (root && typeof root === 'object') {
    root.ROCvASVG = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (root) {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var FONT_SANS = 'system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif';
  var FONT_MONO = 'ui-monospace, SFMono-Regular, Cascadia Code, Menlo, Monaco, Consolas, Liberation Mono, monospace';

  var ICON_NAMES = Object.freeze([
    'shield',
    'check',
    'warning',
    'danger',
    'info',
    'lock',
    'unlock',
    'phone',
    'mail',
    'qr',
    'network',
    'wifi',
    'speaker',
    'mute',
    'print',
    'download',
    'copy',
    'reset',
    'eye',
    'search',
    'idcard',
    'alert'
  ]);

  var ICON_PATHS = {
    shield: '<path d="M12 2.5L4.5 5.5v5.8c0 4.7 3.2 8.9 7.5 10.2 4.3-1.3 7.5-5.5 7.5-10.2V5.5L12 2.5z"/><path d="M9.2 12.2l2 2 3.8-4.2"/>',
    check: '<circle cx="12" cy="12" r="9.5"/><path d="M8.2 12.3l2.6 2.6 5.2-5.4"/>',
    warning: '<path d="M10.3 3.8L2.4 18a1.9 1.9 0 0 0 1.7 2.8h15.8a1.9 1.9 0 0 0 1.7-2.8L13.7 3.8a1.9 1.9 0 0 0-3.4 0z"/><line x1="12" y1="9.2" x2="12" y2="13.8"/><circle cx="12" cy="17" r="0.9" fill="currentColor" stroke="none"/>',
    danger: '<polygon points="7.8,2.5 16.2,2.5 21.5,7.8 21.5,16.2 16.2,21.5 7.8,21.5 2.5,16.2 2.5,7.8"/><line x1="9" y1="9" x2="15" y2="15"/><line x1="15" y1="9" x2="9" y2="15"/>',
    info: '<circle cx="12" cy="12" r="9.5"/><line x1="12" y1="11" x2="12" y2="16.2"/><circle cx="12" cy="7.8" r="0.9" fill="currentColor" stroke="none"/>',
    lock: '<rect x="4.5" y="10.5" width="15" height="10.5" rx="2.2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
    unlock: '<rect x="4.5" y="10.5" width="15" height="10.5" rx="2.2"/><path d="M8 10.5V7.5a4 4 0 0 1 7.4-2.1"/>',
    phone: '<rect x="6" y="2.5" width="12" height="19" rx="2.4"/><line x1="10" y1="5.5" x2="14" y2="5.5"/><circle cx="12" cy="18.2" r="0.8" fill="currentColor" stroke="none"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5L12 13l8.5-6.5"/>',
    qr: '<rect x="3.5" y="3.5" width="6.5" height="6.5" rx="1"/><rect x="14" y="3.5" width="6.5" height="6.5" rx="1"/><rect x="3.5" y="14" width="6.5" height="6.5" rx="1"/><rect x="14" y="14" width="2.5" height="2.5" fill="currentColor" stroke="none"/><rect x="18" y="14" width="2.5" height="2.5" fill="currentColor" stroke="none"/><rect x="14" y="18" width="6.5" height="2.5" fill="currentColor" stroke="none"/>',
    network: '<rect x="9" y="3" width="6" height="4.5" rx="1"/><rect x="3" y="16.5" width="6" height="4.5" rx="1"/><rect x="15" y="16.5" width="6" height="4.5" rx="1"/><path d="M12 7.5V12M6 16.5V12h12v4.5"/>',
    wifi: '<path d="M3 9.2a13 13 0 0 1 18 0"/><path d="M6.2 12.6a8.6 8.6 0 0 1 11.6 0"/><path d="M9.5 16a4.2 4.2 0 0 1 5 0"/><circle cx="12" cy="19.2" r="1.1" fill="currentColor" stroke="none"/>',
    speaker: '<polygon points="4,9.5 8.5,9.5 13.5,5.5 13.5,18.5 8.5,14.5 4,14.5"/><path d="M16.5 8.8a4.8 4.8 0 0 1 0 6.4"/><path d="M19.2 6.2a8.4 8.4 0 0 1 0 11.6"/>',
    mute: '<polygon points="4,9.5 8.5,9.5 13.5,5.5 13.5,18.5 8.5,14.5 4,14.5"/><line x1="16.5" y1="9" x2="21.5" y2="15"/><line x1="21.5" y1="9" x2="16.5" y2="15"/>',
    print: '<path d="M7 8V3.5h10V8"/><rect x="3.5" y="8" width="17" height="8.5" rx="2"/><rect x="7" y="13.5" width="10" height="7"/>',
    download: '<path d="M12 3.5v11.5"/><path d="M7.5 11.2L12 15.6l4.5-4.4"/><path d="M4 18.5v1.5h16v-1.5"/>',
    copy: '<rect x="9" y="8.5" width="11" height="12.5" rx="1.8"/><path d="M15 8.5V5.3A1.8 1.8 0 0 0 13.2 3.5H5.8A1.8 1.8 0 0 0 4 5.3v10.4A1.8 1.8 0 0 0 5.8 17.5H9"/>',
    reset: '<path d="M4.2 12a7.8 7.8 0 1 0 2.3-5.5L4.2 8.8"/><polyline points="4.2,4.2 4.2,8.8 8.8,8.8"/>',
    eye: '<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
    search: '<circle cx="10.8" cy="10.8" r="6.8"/><line x1="16" y1="16" x2="21" y2="21"/>',
    idcard: '<rect x="2.5" y="4.5" width="19" height="15" rx="2"/><circle cx="8" cy="10.5" r="2"/><path d="M5.2 16c.6-1.6 1.7-2.4 2.8-2.4s2.2.8 2.8 2.4"/><line x1="13.5" y1="9.5" x2="18.8" y2="9.5"/><line x1="13.5" y1="13" x2="18.8" y2="13"/><line x1="13.5" y1="16.2" x2="16.8" y2="16.2"/>',
    alert: '<path d="M18 15.5V10a6 6 0 1 0-12 0v5.5L4 17.8v.7h16v-.7l-2-2.3z"/><path d="M9.8 19.8a2.3 2.3 0 0 0 4.4 0"/>'
  };

  var svgIdCounter = 0;
  var activeCelebrations = typeof WeakMap === 'function' ? new WeakMap() : null;
  var cachedCanvasSize = typeof WeakMap === 'function' ? new WeakMap() : null;

  function nextSvgId(prefix) {
    svgIdCounter += 1;
    return prefix + '-' + svgIdCounter;
  }

  function positiveFinite(value, fallback) {
    return typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : fallback;
  }

  function stripControlChars(str) {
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
        continue; // strip unpaired high surrogate
      }
      if (code >= 0xdc00 && code <= 0xdfff) {
        continue; // strip unpaired low surrogate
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

  function escapeXML(value) {
    if (value === null || typeof value === 'undefined') {
      return '';
    }
    var clean = stripControlChars(String(value));
    return clean
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&apos;');
  }

  function truncateText(value, maxLen) {
    var limit = typeof maxLen === 'number' && Number.isFinite(maxLen) && maxLen > 1 ? Math.floor(maxLen) : 60;
    if (value === null || typeof value === 'undefined') {
      return '';
    }
    var cleaned = stripControlChars(String(value)).replace(/\s+/g, ' ').trim();
    if (cleaned.length <= limit) {
      return cleaned;
    }
    return cleaned.slice(0, limit - 1).trimEnd() + '…';
  }

  function cleanWithFallback(value, fallback, maxLen) {
    var cleaned = truncateText(value, maxLen);
    if (cleaned) {
      return cleaned;
    }
    return truncateText(fallback, maxLen);
  }

  function estimateTextWidthPx(str, fontSize, isBold, isMono) {
    var s = String(str || '');
    if (!s) {
      return 0;
    }
    if (isMono) {
      return s.length * fontSize * 0.68;
    }
    var boldMul = isBold ? 1.08 : 1.0;
    var total = 0;
    for (var i = 0; i < s.length; i++) {
      var ch = s.charAt(i);
      if (ch === 'W' || ch === 'M') {
        total += 0.98;
      } else if (ch >= 'A' && ch <= 'Z') {
        total += 0.74;
      } else if (ch === 'w' || ch === 'm') {
        total += 0.82;
      } else if (ch === 'i' || ch === 'l' || ch === 'I' || ch === '1' || ch === ' ' || ch === '.' || ch === ',' || ch === ':' || ch === '!' || ch === '|' || ch === "'") {
        total += 0.34;
      } else {
        total += 0.58;
      }
    }
    return total * fontSize * boldMul;
  }

  function sanitizeColor(color, fallback) {
    if (typeof color === 'string' && /^#[0-9A-Fa-f]{3,8}$/.test(color.trim())) {
      return color.trim();
    }
    return fallback;
  }

  function wrapLines(text, maxCharsPerLine, maxLines) {
    var limit = typeof maxCharsPerLine === 'number' && Number.isFinite(maxCharsPerLine) && maxCharsPerLine > 1 ? Math.floor(maxCharsPerLine) : 48;
    var lineCap = typeof maxLines === 'number' && Number.isFinite(maxLines) && maxLines >= 1 ? Math.floor(maxLines) : 2;
    var cleaned = stripControlChars(String(text || '')).replace(/\s+/g, ' ').trim();
    if (!cleaned) {
      return [''];
    }
    var words = cleaned.split(' ');
    var lines = [];
    var current = '';
    for (var i = 0; i < words.length; i++) {
      var word = words[i];
      if (!word) continue;
      if (!current) {
        current = word;
      } else if ((current + ' ' + word).length <= limit) {
        current += ' ' + word;
      } else {
        lines.push(truncateText(current, limit));
        current = word;
        if (lines.length === lineCap - 1) {
          if (i < words.length - 1) {
            current = current + ' ' + words.slice(i + 1).join(' ');
          }
          break;
        }
      }
    }
    if (current && lines.length < lineCap) {
      lines.push(truncateText(current, limit));
    }
    for (var j = 0; j < lines.length; j++) {
      if (lines[j].length > limit) {
        lines[j] = truncateText(lines[j], limit);
      }
    }
    return lines.length ? lines : [''];
  }

  function formatDutchDate(dateObj) {
    var d = dateObj instanceof Date && !isNaN(dateObj.getTime()) ? dateObj : new Date();
    var months = [
      'januari', 'februari', 'maart', 'april', 'mei', 'juni',
      'juli', 'augustus', 'september', 'oktober', 'november', 'december'
    ];
    return d.getDate() + ' ' + months[d.getMonth()] + ' ' + d.getFullYear();
  }

  function icon(name, opts) {
    var o = opts || {};
    var key = typeof name === 'string' && Object.prototype.hasOwnProperty.call(ICON_PATHS, name) ? name : 'info';
    var size = positiveFinite(o.size, 20);
    var classAttr = o.className ? ' class="' + escapeXML(o.className) + '"' : '';
    var a11yAttr = o.label
      ? ' role="img" aria-label="' + escapeXML(o.label) + '"'
      : ' aria-hidden="true" focusable="false"';
    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 24 24" width="' + size + '" height="' + size + '"' +
      classAttr + a11yAttr +
      ' fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
      ICON_PATHS[key] +
      '</svg>'
    );
  }

  function getStatusIcon(kind, opts) {
    var map = {
      success: 'check',
      warning: 'warning',
      danger: 'danger',
      error: 'danger',
      info: 'info',
      neutral: 'info'
    };
    var lower = String(kind || '').toLowerCase();
    var mapped = Object.prototype.hasOwnProperty.call(map, lower) ? map[lower] : 'info';
    return icon(mapped, opts);
  }

  function buildRocvaCrest(opts) {
    var o = opts || {};
    var variant = o.variant === 'mark' ? 'mark' : 'lockup';
    var theme = o.theme === 'dark' ? 'dark' : 'light';
    var classAttr = o.className ? ' class="' + escapeXML(o.className) + '"' : '';
    var a11yAttr = o.decorative
      ? ' aria-hidden="true" focusable="false"'
      : ' role="img" aria-label="ROC van Amsterdam — MBO College Westpoort"';

    var shieldMarkup =
      '<g>' +
      '<path d="M32 4L8 12.8V30.4C8 44.6 18.2 55.8 32 60C45.8 55.8 56 44.6 56 30.4V12.8L32 4Z" fill="#ED1A3B"/>' +
      '<path d="M32 9.2L13.2 16V30.1C13.2 41.3 21.1 50.3 32 54.1C42.9 50.3 50.8 41.3 50.8 30.1V16L32 9.2Z" fill="#C8102E"/>' +
      '<path d="M18.5 22L23.4 40.5H27.8L32 27.6L36.2 40.5H40.6L45.5 22H40.8L38.1 33.4L34.3 22H29.7L25.9 33.4L23.2 22H18.5Z" fill="#FFFFFF"/>' +
      '<rect x="20" y="44.2" width="24" height="3.2" rx="1.6" fill="#FFFFFF" opacity="0.92"/>' +
      '</g>';

    if (variant === 'mark') {
      var mw = positiveFinite(o.width, 44);
      var mh = positiveFinite(o.height, 44);
      return (
        '<svg xmlns="' + SVG_NS + '" viewBox="0 0 64 64" width="' + mw + '" height="' + mh + '"' +
        classAttr + a11yAttr + '>' +
        shieldMarkup +
        '</svg>'
      );
    }

    var primaryColor = theme === 'dark' ? '#FFFFFF' : '#1B1918';
    var secondaryColor = theme === 'dark' ? '#C9D1DA' : '#4A5A6B';
    var dividerColor = theme === 'dark' ? '#4A5A6B' : '#DCE2EA';
    var lw = positiveFinite(o.width, 280);
    var lh = positiveFinite(o.height, 56);

    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 280 56" width="' + lw + '" height="' + lh + '"' +
      classAttr + a11yAttr + '>' +
      '<g transform="translate(2, 2) scale(0.8125)">' + shieldMarkup + '</g>' +
      '<line x1="62" y1="10" x2="62" y2="46" stroke="' + dividerColor + '" stroke-width="1.5"/>' +
      '<text x="74" y="25" fill="' + primaryColor + '" font-family="' + FONT_SANS + '" font-size="15.5" font-weight="700" letter-spacing="0.01em">ROC van Amsterdam</text>' +
      '<text x="74" y="43" fill="' + secondaryColor + '" font-family="' + FONT_SANS + '" font-size="12.5" font-weight="600">MBO College Westpoort</text>' +
      '</svg>'
    );
  }

  function buildCertificateSVG(data, opts) {
    var d = data || {};
    var o = opts || {};

    var rawName = cleanWithFallback(d.studentName, 'Student MBO', 56);
    var safeName = escapeXML(rawName);
    var nameFontSize = rawName.length <= 24 ? 34 : (rawName.length <= 34 ? 28 : (rawName.length <= 44 ? 24 : 20));
    var nameFitAttr = estimateTextWidthPx(rawName, nameFontSize, true, false) > 790
      ? ' textLength="790" lengthAdjust="spacingAndGlyphs"'
      : '';

    var rawClass = truncateText(d.studentClass || '', 28);
    var safeClass = escapeXML(rawClass);
    var levelNum = typeof d.level === 'number' && Number.isInteger(d.level) && d.level >= 1 && d.level <= 4 ? d.level : 1;
    var defaultLevelNames = {
      1: 'MBO Niveau 1 (Entree)',
      2: 'MBO Niveau 2 (Basisberoeps)',
      3: 'MBO Niveau 3 (Vakopleiding)',
      4: 'MBO Niveau 4 (Middenkader)'
    };
    var rawLevelName = cleanWithFallback(d.levelName, defaultLevelNames[levelNum], 44);
    var safeLevelName = escapeXML(rawLevelName);
    var col1FontSize = rawLevelName.length <= 28 ? 15 : 13.5;
    var col1FitAttr = estimateTextWidthPx(rawLevelName, col1FontSize, true, false) > 380
      ? ' textLength="380" lengthAdjust="spacingAndGlyphs"'
      : '';

    var weekNum = typeof d.week === 'number' && Number.isInteger(d.week) && d.week >= 1 && d.week <= 5 ? d.week : 1;
    var rawWeekTitle = cleanWithFallback(d.weekTitle, 'Week ' + weekNum + ' — Cyber Awareness MBO', 68);
    var safeWeekTitle = escapeXML(rawWeekTitle);
    var weekFitAttr = estimateTextWidthPx(rawWeekTitle, 15, true, false) > 920
      ? ' textLength="920" lengthAdjust="spacingAndGlyphs"'
      : '';

    var rawGameTitle = cleanWithFallback(d.gameTitle, 'Cyber Awareness Praktijkgame', 120);
    var gameTitleLines = wrapLines(rawGameTitle, 48, 2);

    var scoreNum = typeof d.score === 'number' && Number.isFinite(d.score)
      ? Math.max(0, Math.min(100, Math.round(d.score)))
      : 80;
    var rawCode = cleanWithFallback(d.verifyCode || d.code, 'ROCVA-N' + levelNum + '-W' + weekNum + '-' + scoreNum + '-0000', 40);
    var safeCode = escapeXML(rawCode);
    var codeFitAttr = estimateTextWidthPx(rawCode, 22, true, true) > 610
      ? ' textLength="610" lengthAdjust="spacingAndGlyphs"'
      : '';

    var rawDate = cleanWithFallback(d.issuedDate || d.dateStr, formatDutchDate(new Date()), 32);
    var safeDate = escapeXML(rawDate);
    var col3FontSize = rawDate.length <= 18 ? 15 : 13;
    var col3FitAttr = estimateTextWidthPx(rawDate, col3FontSize, true, false) > 208
      ? ' textLength="208" lengthAdjust="spacingAndGlyphs"'
      : '';

    var gridId = nextSvgId('rocva-cert-grid');
    var accentId = nextSvgId('rocva-cert-accent');
    var nameClipId = nextSvgId('rocva-cert-name-clip');
    var col1ClipId = nextSvgId('rocva-cert-col1-clip');
    var col2ClipId = nextSvgId('rocva-cert-col2-clip');
    var col3ClipId = nextSvgId('rocva-cert-col3-clip');
    var codeClipId = nextSvgId('rocva-cert-code-clip');

    var gameTitleSvg = '';
    if (gameTitleLines.length === 1) {
      var gtFit = estimateTextWidthPx(gameTitleLines[0], 22, true, false) > 920
        ? ' textLength="920" lengthAdjust="spacingAndGlyphs"'
        : '';
      gameTitleSvg = '<text x="560" y="454" text-anchor="middle" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="22" font-weight="700"' + gtFit + '>' + escapeXML(gameTitleLines[0]) + '</text>';
    } else {
      var gtFit0 = estimateTextWidthPx(gameTitleLines[0], 20, true, false) > 920
        ? ' textLength="920" lengthAdjust="spacingAndGlyphs"'
        : '';
      var gtFit1 = estimateTextWidthPx(gameTitleLines[1], 20, true, false) > 920
        ? ' textLength="920" lengthAdjust="spacingAndGlyphs"'
        : '';
      gameTitleSvg =
        '<text x="560" y="442" text-anchor="middle" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="20" font-weight="700">' +
        '<tspan x="560" dy="0"' + gtFit0 + '>' + escapeXML(gameTitleLines[0]) + '</tspan>' +
        '<tspan x="560" dy="26"' + gtFit1 + '>' + escapeXML(gameTitleLines[1]) + '</tspan>' +
        '</text>';
    }

    var col2Label = rawClass ? 'KLAS / GROEP' : 'MODULE';
    var col2RawValue = rawClass || ('Week ' + weekNum + ' van 5');
    var col2SafeValue = rawClass ? safeClass : escapeXML(col2RawValue);
    var col2FontSize = col2RawValue.length <= 18 ? 15 : 12.5;
    var col2FitAttr = estimateTextWidthPx(col2RawValue, col2FontSize, true, false) > 268
      ? ' textLength="268" lengthAdjust="spacingAndGlyphs"'
      : '';

    var classBlock =
      '<g clip-path="url(#' + col2ClipId + ')">' +
      '<text x="516" y="544" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="700" letter-spacing="0.06em">' + col2Label + '</text>' +
      '<text x="516" y="566" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="' + col2FontSize + '" font-weight="700"' + col2FitAttr + '>' + col2SafeValue + '</text>' +
      '</g>';

    var svg =
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 1120 794" width="1120" height="794" role="img" aria-label="ROCvA Westpoort Certificaat Cyber Awareness voor ' + safeName + '">' +
      '<defs>' +
      '<pattern id="' + gridId + '" width="32" height="32" patternUnits="userSpaceOnUse">' +
      '<path d="M 32 0 L 0 0 0 32" fill="none" stroke="#DCE2EA" stroke-width="0.6" opacity="0.55"/>' +
      '</pattern>' +
      '<linearGradient id="' + accentId + '" x1="0%" y1="0%" x2="100%" y2="0%">' +
      '<stop offset="0%" stop-color="#ED1A3B"/>' +
      '<stop offset="68%" stop-color="#C8102E"/>' +
      '<stop offset="100%" stop-color="#1B1918"/>' +
      '</linearGradient>' +
      '<clipPath id="' + nameClipId + '"><rect x="148" y="294" width="824" height="72"/></clipPath>' +
      '<clipPath id="' + col1ClipId + '"><rect x="92" y="520" width="396" height="70"/></clipPath>' +
      '<clipPath id="' + col2ClipId + '"><rect x="512" y="520" width="280" height="70"/></clipPath>' +
      '<clipPath id="' + col3ClipId + '"><rect x="816" y="520" width="220" height="70"/></clipPath>' +
      '<clipPath id="' + codeClipId + '"><rect x="92" y="612" width="636" height="70"/></clipPath>' +
      '</defs>' +
      '<!-- Paper Background -->' +
      '<rect x="0" y="0" width="1120" height="794" fill="#FFFFFF"/>' +
      '<rect x="28" y="28" width="1064" height="738" fill="url(#' + gridId + ')" opacity="0.45"/>' +
      '<!-- Outer Institutional Frames -->' +
      '<rect x="24" y="24" width="1072" height="746" rx="10" fill="none" stroke="#1B1918" stroke-width="3"/>' +
      '<rect x="36" y="36" width="1048" height="722" rx="6" fill="none" stroke="#8A6116" stroke-width="1.4"/>' +
      '<rect x="24" y="24" width="1072" height="16" rx="4" fill="url(#' + accentId + ')"/>' +
      '<!-- Subtle Background Shield Watermark -->' +
      '<g transform="translate(432, 224) scale(4)" opacity="0.045">' +
      '<path d="M32 4L8 12.8V30.4C8 44.6 18.2 55.8 32 60C45.8 55.8 56 44.6 56 30.4V12.8L32 4Z" fill="#1B1918"/>' +
      '</g>' +
      '<!-- Header Band -->' +
      '<g transform="translate(76, 68)">' +
      '<g transform="scale(0.92)">' +
      '<path d="M32 4L8 12.8V30.4C8 44.6 18.2 55.8 32 60C45.8 55.8 56 44.6 56 30.4V12.8L32 4Z" fill="#ED1A3B"/>' +
      '<path d="M32 9.2L13.2 16V30.1C13.2 41.3 21.1 50.3 32 54.1C42.9 50.3 50.8 41.3 50.8 30.1V16L32 9.2Z" fill="#C8102E"/>' +
      '<path d="M18.5 22L23.4 40.5H27.8L32 27.6L36.2 40.5H40.6L45.5 22H40.8L38.1 33.4L34.3 22H29.7L25.9 33.4L23.2 22H18.5Z" fill="#FFFFFF"/>' +
      '<rect x="20" y="44.2" width="24" height="3.2" rx="1.6" fill="#FFFFFF" opacity="0.92"/>' +
      '</g>' +
      '<text x="72" y="26" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="20" font-weight="700">ROC van Amsterdam</text>' +
      '<text x="72" y="48" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="15" font-weight="600">MBO College Westpoort</text>' +
      '</g>' +
      '<!-- Verified Pass Medallion (Top Right) -->' +
      '<g transform="translate(888, 66)">' +
      '<rect x="0" y="0" width="156" height="62" rx="8" fill="#F0FDF4" stroke="#15803D" stroke-width="2"/>' +
      '<text x="78" y="25" text-anchor="middle" fill="#116631" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="700" letter-spacing="0.08em">BEHAALDE SCORE</text>' +
      '<text x="78" y="50" text-anchor="middle" fill="#116631" font-family="' + FONT_SANS + '" font-size="25" font-weight="800">' + scoreNum + '%</text>' +
      '</g>' +
      '<line x1="76" y1="148" x2="1044" y2="148" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<!-- Certificate Title -->' +
      '<text x="560" y="194" text-anchor="middle" fill="#C8102E" font-family="' + FONT_SANS + '" font-size="14" font-weight="700" letter-spacing="0.18em">CERTIFICAAT VAN DEELNAME &amp; PRAKTIJKRESULTAAT</text>' +
      '<text x="560" y="236" text-anchor="middle" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="34" font-weight="800">Cyber Awareness MBO</text>' +
      '<text x="560" y="274" text-anchor="middle" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="16">Hiermee wordt bevestigd dat</text>' +
      '<!-- Student Name Plate -->' +
      '<rect x="136" y="294" width="848" height="72" rx="8" fill="#F4F5F7" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<g clip-path="url(#' + nameClipId + ')">' +
      '<text x="560" y="340" text-anchor="middle" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="' + nameFontSize + '" font-weight="800"' + nameFitAttr + '>' + safeName + '</text>' +
      '</g>' +
      '<text x="560" y="396" text-anchor="middle" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="15.5">de interactieve praktijkgame met goed gevolg (&#8805;80%) heeft afgerond:</text>' +
      '<!-- Game & Week Details -->' +
      gameTitleSvg +
      '<text x="560" y="492" text-anchor="middle" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="15" font-weight="600"' + weekFitAttr + '>' + safeWeekTitle + '</text>' +
      '<!-- Metadata Strip -->' +
      '<rect x="76" y="518" width="968" height="74" rx="8" fill="#F4F5F7" stroke="#DCE2EA" stroke-width="1.2"/>' +
      '<g clip-path="url(#' + col1ClipId + ')">' +
      '<text x="96" y="544" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="700" letter-spacing="0.06em">MBO NIVEAU</text>' +
      '<text x="96" y="566" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="' + col1FontSize + '" font-weight="700"' + col1FitAttr + '>' + safeLevelName + '</text>' +
      '</g>' +
      '<line x1="496" y1="530" x2="496" y2="580" stroke="#DCE2EA" stroke-width="1.2"/>' +
      classBlock +
      '<line x1="800" y1="530" x2="800" y2="580" stroke="#DCE2EA" stroke-width="1.2"/>' +
      '<g clip-path="url(#' + col3ClipId + ')">' +
      '<text x="820" y="544" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="700" letter-spacing="0.06em">UITGEREIKT OP</text>' +
      '<text x="820" y="566" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="' + col3FontSize + '" font-weight="700"' + col3FitAttr + '>' + safeDate + '</text>' +
      '</g>' +
      '<!-- Verification Code & Seal Row -->' +
      '<rect x="76" y="610" width="660" height="74" rx="8" fill="#1B1918"/>' +
      '<g clip-path="url(#' + codeClipId + ')">' +
      '<text x="100" y="635" fill="#C9D1DA" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="700" letter-spacing="0.1em">VERIFICATIECODE VOOR CANVAS SPEEDGRADER</text>' +
      '<text x="100" y="666" fill="#FFFFFF" font-family="' + FONT_MONO + '" font-size="22" font-weight="700" letter-spacing="0.06em"' + codeFitAttr + '>' + safeCode + '</text>' +
      '</g>' +
      '<!-- Brass Seal Emblem -->' +
      '<g transform="translate(888, 646)">' +
      '<circle cx="0" cy="0" r="36" fill="#FEF1F3" stroke="#8A6116" stroke-width="2.5"/>' +
      '<circle cx="0" cy="0" r="28" fill="none" stroke="#8A6116" stroke-width="1" stroke-dasharray="3 2"/>' +
      '<path d="M-10 1L-3 8L12 -8" fill="none" stroke="#15803D" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>' +
      '</g>' +
      '<text x="940" y="641" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="13.5" font-weight="700">Gevalideerd</text>' +
      '<text x="940" y="660" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="12">Westpoort ICT</text>' +
      '<!-- Footer Frameworks Alignment -->' +
      '<line x1="76" y1="704" x2="1044" y2="704" stroke="#DCE2EA" stroke-width="1"/>' +
      '<text x="76" y="728" fill="#596775" font-family="' + FONT_SANS + '" font-size="11.5">Herkennen • Voorkomen • Handelen &amp; Melden | MBO Raad 3.1 (4.1/4.2) • DigComp 3.0 Area 4 • SBB K0022/K0023 • Burgerschap</text>' +
      '<text x="1044" y="728" text-anchor="end" fill="#596775" font-family="' + FONT_SANS + '" font-size="11.5">MBO College Westpoort</text>' +
      '</svg>';

    if (o.xmlProlog === true) {
      return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg;
    }
    return svg;
  }

  function wrapSmartphoneFrame(opts) {
    var o = opts || {};
    var carrier = escapeXML(cleanWithFallback(o.carrier, 'KPN 5G', 24));
    var time = escapeXML(cleanWithFallback(o.time, '14:22', 12));
    var battery = escapeXML(cleanWithFallback(o.battery, '84%', 10));
    var rawAppTitle = truncateText(o.appTitle || '', 48);
    var appTitle = escapeXML(rawAppTitle);
    var appSubtitle = escapeXML(truncateText(o.appSubtitle || '', 64));
    var appColor = sanitizeColor(o.appColor, '#1B1918');
    var screenLabel = escapeXML(cleanWithFallback(o.screenLabel, 'Simulatie smartphone', 80));
    var contentHtml = typeof o.contentHtml === 'string' ? o.contentHtml : '';
    var footerHtml = typeof o.footerHtml === 'string' ? o.footerHtml : '';

    var notchSvg =
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 120 12" width="120" height="12" aria-hidden="true" focusable="false">' +
      '<rect x="34" y="3" width="44" height="6" rx="3" fill="#4A5A6B"/>' +
      '<circle cx="90" cy="6" r="3.5" fill="#2B3440" stroke="#596775" stroke-width="1"/>' +
      '</svg>';

    var batterySvg =
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 26 12" width="22" height="11" aria-hidden="true" focusable="false">' +
      '<rect x="1" y="1" width="21" height="10" rx="2" fill="none" stroke="#FFFFFF" stroke-width="1.4"/>' +
      '<rect x="3" y="3" width="15" height="6" rx="1" fill="#6EE7B7"/>' +
      '<rect x="23" y="4" width="2" height="4" rx="0.6" fill="#FFFFFF"/>' +
      '</svg>';

    var appHeaderHtml = rawAppTitle
      ? '<div class="device-phone__appbar" style="background-color:' + appColor + '">' +
        '<span class="device-phone__apptitle">' + appTitle + '</span>' +
        (appSubtitle ? '<span class="device-phone__appsubtitle">' + appSubtitle + '</span>' : '') +
        '</div>'
      : '';

    var footerBlock = footerHtml
      ? '<div class="device-phone__footer">' + footerHtml + '</div>'
      : '';

    return (
      '<div class="device-phone" role="region" aria-label="' + screenLabel + '">' +
      '<div class="device-phone__notch">' + notchSvg + '</div>' +
      '<div class="device-phone__body">' +
      '<div class="device-statusbar">' +
      '<span>' + time + '</span>' +
      '<span class="device-statusbar__icons"><span>' + carrier + '</span>' + icon('wifi', { size: 13 }) + '<span>' + battery + '</span>' + batterySvg + '</span>' +
      '</div>' +
      appHeaderHtml +
      '<div class="device-screen">' + contentHtml + '</div>' +
      footerBlock +
      '</div>' +
      '<div class="device-phone__homepill" aria-hidden="true"></div>' +
      '</div>'
    );
  }

  function wrapLaptopFrame(opts) {
    var o = opts || {};
    var mode = o.mode === 'email' || o.mode === 'terminal' ? o.mode : 'browser';
    var rawTitle = truncateText(o.title || '', 64);
    var title = escapeXML(rawTitle || 'Werkplek-browser');
    var rawUrl = truncateText(o.url || '', 120);
    var url = escapeXML(rawUrl);
    var isHttps = o.isHttps !== false;
    var showWarn = Boolean(o.showSecurityWarning);
    var toolbarHtml = typeof o.toolbarHtml === 'string' ? o.toolbarHtml : '';
    var contentHtml = typeof o.contentHtml === 'string' ? o.contentHtml : '';
    var screenLabel = escapeXML(cleanWithFallback(o.screenLabel, 'Simulatie laptopscherm', 80));

    var cameraSvg =
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 24 8" width="24" height="8" aria-hidden="true" focusable="false">' +
      '<circle cx="12" cy="4" r="3" fill="#2B3440" stroke="#596775" stroke-width="1"/>' +
      '<circle cx="12" cy="4" r="1" fill="#6EE7B7"/>' +
      '</svg>';

    var statusIcon = showWarn
      ? icon('warning', { size: 15, label: 'Beveiligingswaarschuwing' })
      : (isHttps ? icon('lock', { size: 15, label: 'HTTPS verbinding' }) : icon('unlock', { size: 15, label: 'Onversleutelde verbinding' }));

    var addressBlock = url
      ? '<div class="device-addressbar' + (showWarn ? ' device-addressbar--warn' : '') + '" data-device-url="' + url + '">' +
        statusIcon + '<span>' + url + '</span></div>'
      : '<span class="device-laptop__title">' + title + '</span>';

    var baseSvg =
      '<svg class="device-laptop__base" xmlns="' + SVG_NS + '" viewBox="0 0 640 22" width="640" height="22" aria-hidden="true" focusable="false">' +
      '<path d="M12 0H628L640 14C640 18.4 634 22 624 22H16C6 22 0 18.4 0 14L12 0Z" fill="#B8C3D1"/>' +
      '<rect x="260" y="2" width="120" height="5" rx="2.5" fill="#768394"/>' +
      '<line x1="12" y1="1" x2="628" y2="1" stroke="#4A5A6B" stroke-width="1.5"/>' +
      '</svg>';

    return (
      '<div class="device-laptop device-laptop--' + mode + '" role="region" aria-label="' + screenLabel + '">' +
      '<div class="device-laptop__lid">' +
      '<div class="device-laptop__camera">' + cameraSvg + '</div>' +
      '<div class="device-laptop__window">' +
      '<div class="device-laptop__chrome">' +
      '<span class="device-laptop__dots" aria-hidden="true">' +
      '<span class="device-laptop__dot" style="background:#B91C1C"></span>' +
      '<span class="device-laptop__dot" style="background:#B45309"></span>' +
      '<span class="device-laptop__dot" style="background:#15803D"></span>' +
      '</span>' +
      addressBlock +
      (url && rawTitle ? '<span class="device-laptop__title">' + title + '</span>' : '') +
      '</div>' +
      (toolbarHtml ? '<div class="device-laptop__toolbar">' + toolbarHtml + '</div>' : '') +
      '<div class="device-laptop__screen">' + contentHtml + '</div>' +
      '</div>' +
      '</div>' +
      baseSvg +
      '</div>'
    );
  }

  function buildDutchIdCardSVG(opts) {
    var o = opts || {};
    var rawHolderName = cleanWithFallback(o.holderName, 'DE VRIES', 32);
    var rawFirstNames = cleanWithFallback(o.firstNames, 'Sanne Marie', 32);
    var rawBirthDate = cleanWithFallback(o.birthDate, '14 MRT 2007', 24);
    var rawNationality = cleanWithFallback(o.nationality, 'Nederlandse', 24);
    var rawDocNumber = cleanWithFallback(o.docNumber, 'SPECI2026', 20);
    var rawBsn = cleanWithFallback(o.bsn, '9999 00 123', 20);
    var rawValidUntil = cleanWithFallback(o.validUntil, '14 MRT 2036', 24);
    var redactedList = Array.isArray(o.redactedFields) ? o.redactedFields : [];
    var redactedSet = Object.create(null);
    for (var i = 0; i < redactedList.length; i++) {
      redactedSet[String(redactedList[i])] = true;
    }
    var watermark = escapeXML(truncateText(o.watermarkText || '', 44));
    var interactive = Boolean(o.interactive);

    var bgId = nextSvgId('rocva-id-bg');
    var guillocheId = nextSvgId('rocva-id-guilloche');

    function fieldAttrs(key, label) {
      if (!interactive) {
        return ' data-id-field="' + key + '"';
      }
      var pressed = redactedSet[key] ? 'true' : 'false';
      return (
        ' class="svg-hotspot" data-id-field="' + key + '" tabindex="0" role="button"' +
        ' aria-pressed="' + pressed + '" aria-label="' + escapeXML(label) + (redactedSet[key] ? ' (afgeschermd)' : ' (zichtbaar — klik om af te schermen)') + '"'
      );
    }

    function renderRedactedBox(x, y, w, h, textY) {
      return (
        '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="4" fill="#1B1918"/>' +
        '<text x="' + (x + w / 2) + '" y="' + textY + '" text-anchor="middle" fill="#FFFFFF" font-family="' + FONT_MONO + '" font-size="11" font-weight="700" letter-spacing="0.08em">AFGESCHERMD</text>'
      );
    }

    var photoContent = redactedSet.photo
      ? renderRedactedBox(28, 92, 134, 168, 180)
      : '<rect x="28" y="92" width="134" height="168" rx="6" fill="#DCE2EA" stroke="#768394" stroke-width="1.5"/>' +
        '<circle cx="95" cy="144" r="27" fill="#596775"/>' +
        '<path d="M52 238C55 204 72 188 95 188C118 188 135 204 138 238Z" fill="#596775"/>' +
        '<text x="95" y="253" text-anchor="middle" fill="#2B3440" font-family="' + FONT_SANS + '" font-size="10" font-weight="700" letter-spacing="0.06em">PASFOTO</text>';

    var fields = [
      { key: 'holderName', label: 'Naam / Surname', rawValue: rawHolderName, value: escapeXML(rawHolderName), x: 184, y: 98, w: 190, h: 36, fontSize: 12, isMono: false },
      { key: 'firstNames', label: 'Voornamen / Given names', rawValue: rawFirstNames, value: escapeXML(rawFirstNames), x: 184, y: 142, w: 190, h: 36, fontSize: 12, isMono: false },
      { key: 'nationality', label: 'Nationaliteit', rawValue: rawNationality, value: escapeXML(rawNationality), x: 184, y: 186, w: 150, h: 36, fontSize: 11.5, isMono: false },
      { key: 'birthDate', label: 'Geboortedatum', rawValue: rawBirthDate, value: escapeXML(rawBirthDate), x: 344, y: 186, w: 168, h: 36, fontSize: 11.5, isMono: false },
      { key: 'docNumber', label: 'Documentnummer', rawValue: rawDocNumber, value: escapeXML(rawDocNumber), x: 384, y: 98, w: 128, h: 36, fontSize: 11.5, isMono: true },
      { key: 'validUntil', label: 'Geldig tot', rawValue: rawValidUntil, value: escapeXML(rawValidUntil), x: 384, y: 142, w: 128, h: 36, fontSize: 11.5, isMono: false },
      { key: 'bsn', label: 'Persoonsnummer / BSN', rawValue: rawBsn, value: escapeXML(rawBsn), x: 184, y: 234, w: 328, h: 42, fontSize: 14.5, isMono: true }
    ];

    var fieldClipsSvg = '';
    var fieldsSvg = '';
    for (var f = 0; f < fields.length; f++) {
      var fld = fields[f];
      var isBsn = fld.key === 'bsn';
      var isRedacted = Boolean(redactedSet[fld.key]);
      fieldsSvg += '<g' + fieldAttrs(fld.key, fld.label) + '>';
      fieldsSvg += '<rect x="' + fld.x + '" y="' + fld.y + '" width="' + fld.w + '" height="' + fld.h + '" rx="4" fill="' + (isBsn ? '#FEF1F3' : '#FFFFFF') + '" stroke="' + (isBsn ? '#C8102E' : '#B8C3D1') + '" stroke-width="' + (isBsn ? '1.5' : '1') + '" opacity="0.92"/>';
      if (isRedacted) {
        fieldsSvg += renderRedactedBox(fld.x, fld.y, fld.w, fld.h, fld.y + Math.round(fld.h / 2) + 4);
      } else {
        var fldClipId = nextSvgId('rocva-id-fld');
        fieldClipsSvg += '<clipPath id="' + fldClipId + '"><rect x="' + (fld.x + 4) + '" y="' + (fld.y + 1) + '" width="' + (fld.w - 8) + '" height="' + (fld.h - 2) + '"/></clipPath>';
        var maxValW = fld.w - 16;
        var valFitAttr = estimateTextWidthPx(fld.rawValue, fld.fontSize, true, fld.isMono) > maxValW
          ? ' textLength="' + maxValW + '" lengthAdjust="spacingAndGlyphs"'
          : '';
        var lblUpper = fld.label.toUpperCase();
        var lblFitAttr = estimateTextWidthPx(lblUpper, 9, true, false) > maxValW
          ? ' textLength="' + maxValW + '" lengthAdjust="spacingAndGlyphs"'
          : '';
        fieldsSvg += '<g clip-path="url(#' + fldClipId + ')">';
        fieldsSvg += '<text x="' + (fld.x + 8) + '" y="' + (fld.y + 12.5) + '" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="9" font-weight="700"' + lblFitAttr + '>' + escapeXML(lblUpper) + '</text>';
        fieldsSvg += '<text x="' + (fld.x + 8) + '" y="' + (fld.y + (isBsn ? 32 : 29)) + '" fill="' + (isBsn ? '#C8102E' : '#1B1918') + '" font-family="' + (fld.isMono ? FONT_MONO : FONT_SANS) + '" font-size="' + fld.fontSize + '" font-weight="700"' + valFitAttr + '>' + fld.value + '</text>';
        fieldsSvg += '</g>';
      }
      fieldsSvg += '</g>';
    }

    var watermarkSvg = watermark
      ? '<g opacity="0.28" pointer-events="none">' +
        '<g transform="rotate(-24 270 170)">' +
        '<text x="270" y="106" text-anchor="middle" fill="#C8102E" font-family="' + FONT_SANS + '" font-size="22" font-weight="800">' + watermark + '</text>' +
        '<text x="270" y="176" text-anchor="middle" fill="#C8102E" font-family="' + FONT_SANS + '" font-size="22" font-weight="800">' + watermark + '</text>' +
        '<text x="270" y="246" text-anchor="middle" fill="#C8102E" font-family="' + FONT_SANS + '" font-size="22" font-weight="800">' + watermark + '</text>' +
        '</g>' +
        '</g>'
      : '';

    return (
      '<svg class="scene-svg" xmlns="' + SVG_NS + '" viewBox="0 0 540 340" width="540" height="340" role="' + (interactive ? 'group' : 'img') + '" aria-label="Specimen Nederlandse identiteitskaart (oefendocument)">' +
      '<defs>' +
      '<linearGradient id="' + bgId + '" x1="0%" y1="0%" x2="100%" y2="100%">' +
      '<stop offset="0%" stop-color="#F8FAFC"/>' +
      '<stop offset="55%" stop-color="#EFF6FF"/>' +
      '<stop offset="100%" stop-color="#FEF1F3"/>' +
      '</linearGradient>' +
      '<pattern id="' + guillocheId + '" width="40" height="20" patternUnits="userSpaceOnUse">' +
      '<path d="M0 10 Q10 2 20 10 T40 10" fill="none" stroke="#93C5FD" stroke-width="0.9" opacity="0.55"/>' +
      '<path d="M0 16 Q10 8 20 16 T40 16" fill="none" stroke="#F5B8C2" stroke-width="0.8" opacity="0.5"/>' +
      '</pattern>' +
      fieldClipsSvg +
      '</defs>' +
      '<rect x="6" y="6" width="528" height="328" rx="18" fill="url(#' + bgId + ')" stroke="#768394" stroke-width="2"/>' +
      '<rect x="12" y="12" width="516" height="316" rx="14" fill="url(#' + guillocheId + ')"/>' +
      '<!-- Header Strip -->' +
      '<rect x="24" y="22" width="44" height="36" rx="6" fill="#1D4ED8"/>' +
      '<text x="46" y="47" text-anchor="middle" fill="#FFFFFF" font-family="' + FONT_SANS + '" font-size="16" font-weight="800">NL</text>' +
      '<text x="78" y="37" fill="#1B1918" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="800" letter-spacing="0.02em">KONINKRIJK DER NEDERLANDEN</text>' +
      '<text x="78" y="54" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="11" font-weight="600">NEDERLANDSE IDENTITEITSKAART</text>' +
      '<rect x="336" y="24" width="180" height="26" rx="4" fill="#1B1918"/>' +
      '<text x="426" y="41" text-anchor="middle" fill="#FFFFFF" font-family="' + FONT_MONO + '" font-size="9.5" font-weight="700" letter-spacing="0.04em">SPECIMEN — OEFENDOCUMENT</text>' +
      '<line x1="24" y1="72" x2="516" y2="72" stroke="#B8C3D1" stroke-width="1.2"/>' +
      '<!-- Portrait Zone -->' +
      '<g' + fieldAttrs('photo', 'Pasfoto') + '>' + photoContent + '</g>' +
      '<!-- Data Fields -->' +
      fieldsSvg +
      '<!-- MRZ Footer Specimen Line -->' +
      '<rect x="24" y="290" width="492" height="28" rx="4" fill="#EAECEF" stroke="#DCE2EA" stroke-width="1"/>' +
      '<text x="36" y="308" fill="#4A5A6B" font-family="' + FONT_MONO + '" font-size="11.5" letter-spacing="0.05em">I&lt;NLDSPECI2026&lt;&lt;OEFEN&lt;&lt;ROCVA&lt;&lt;WESTPOORT&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;</text>' +
      watermarkSvg +
      '</svg>'
    );
  }

  function buildWorkplaceFrameSVG(opts) {
    var o = opts || {};
    var scene = o.scene === 'office' || o.scene === 'train' || o.scene === 'shop' ? o.scene : 'desk';
    var hotspots = Array.isArray(o.hotspots) ? o.hotspots : [];

    var sceneLabels = {
      desk: 'Werkplek bureau met laptop, telefoon en toegangspas',
      office: 'Kantooromgeving met router, werkstations en netwerkaansluiting',
      train: 'Treincoupé met openbare wifi en laptop op klaptafel',
      shop: 'Winkelbalie met kassa, pinautomaat, QR-bord en netwerkkabel'
    };

    var sceneBody = '';
    if (scene === 'desk') {
      sceneBody =
        '<!-- Daylight Desk Scene -->' +
        '<rect x="0" y="0" width="800" height="310" fill="#EAECEF"/>' +
        '<rect x="0" y="310" width="800" height="150" fill="#DCE2EA"/>' +
        '<rect x="64" y="42" width="210" height="150" rx="6" fill="#FFFFFF" stroke="#B8C3D1" stroke-width="2"/>' +
        '<line x1="64" y1="116" x2="274" y2="116" stroke="#B8C3D1" stroke-width="2"/>' +
        '<line x1="169" y1="42" x2="169" y2="192" stroke="#B8C3D1" stroke-width="2"/>' +
        '<!-- Bulletin Board -->' +
        '<rect x="330" y="48" width="220" height="126" rx="6" fill="#FFFFFF" stroke="#768394" stroke-width="2"/>' +
        '<rect x="348" y="66" width="82" height="52" rx="3" fill="#FEF3C7" stroke="#B45309" stroke-width="1.2"/>' +
        '<text x="389" y="88" text-anchor="middle" fill="#92400E" font-family="' + FONT_MONO + '" font-size="10" font-weight="700">NOTITIE</text>' +
        '<text x="389" y="104" text-anchor="middle" fill="#92400E" font-family="' + FONT_MONO + '" font-size="9.5">Wachtw...</text>' +
        '<rect x="446" y="66" width="86" height="86" rx="3" fill="#FEF1F3" stroke="#C8102E" stroke-width="1.2"/>' +
        '<text x="489" y="96" text-anchor="middle" fill="#C8102E" font-family="' + FONT_SANS + '" font-size="10.5" font-weight="700">MELDING</text>' +
        '<text x="489" y="114" text-anchor="middle" fill="#2B3440" font-family="' + FONT_SANS + '" font-size="9.5">ICT-Helpdesk</text>' +
        '<!-- Desk Top -->' +
        '<rect x="40" y="250" width="720" height="184" rx="10" fill="#FFFFFF" stroke="#768394" stroke-width="2"/>' +
        '<!-- Laptop -->' +
        '<rect x="240" y="140" width="260" height="156" rx="8" fill="#1B1918"/>' +
        '<rect x="252" y="152" width="236" height="132" rx="4" fill="#F4F5F7"/>' +
        '<rect x="264" y="164" width="212" height="22" rx="3" fill="#DCE2EA"/>' +
        '<rect x="264" y="196" width="132" height="14" rx="2" fill="#B8C3D1"/>' +
        '<rect x="264" y="218" width="186" height="12" rx="2" fill="#DCE2EA"/>' +
        '<path d="M220 296H520L538 318H202L220 296Z" fill="#B8C3D1" stroke="#768394" stroke-width="1.5"/>' +
        '<!-- Smartphone on Desk -->' +
        '<rect x="574" y="274" width="66" height="114" rx="10" fill="#1B1918"/>' +
        '<rect x="580" y="284" width="54" height="92" rx="4" fill="#EFF6FF"/>' +
        '<!-- USB Stick & Badge -->' +
        '<rect x="110" y="330" width="54" height="22" rx="4" fill="#C8102E"/>' +
        '<rect x="164" y="335" width="18" height="12" rx="1" fill="#B8C3D1"/>' +
        '<text x="137" y="345" text-anchor="middle" fill="#FFFFFF" font-family="' + FONT_MONO + '" font-size="9.5" font-weight="700">USB</text>';
    } else if (scene === 'office') {
      sceneBody =
        '<!-- Architectural Office Floorplan -->' +
        '<rect x="0" y="0" width="800" height="460" fill="#F4F5F7"/>' +
        '<rect x="28" y="28" width="744" height="404" rx="10" fill="#FFFFFF" stroke="#768394" stroke-width="2.5"/>' +
        '<!-- Room Partitions -->' +
        '<line x1="290" y1="28" x2="290" y2="270" stroke="#B8C3D1" stroke-width="3"/>' +
        '<line x1="530" y1="28" x2="530" y2="270" stroke="#B8C3D1" stroke-width="3"/>' +
        '<line x1="28" y1="270" x2="772" y2="270" stroke="#B8C3D1" stroke-width="3"/>' +
        '<!-- Zone Labels -->' +
        '<text x="48" y="56" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="12" font-weight="700">RECEPTIE &amp; WERKPLEK</text>' +
        '<text x="310" y="56" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="12" font-weight="700">SERVER &amp; ROUTER</text>' +
        '<text x="550" y="56" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="12" font-weight="700">PRINTER &amp; ARCHIEF</text>' +
        '<text x="48" y="298" fill="#4A5A6B" font-family="' + FONT_SANS + '" font-size="12" font-weight="700">TEAMZONE &amp; BYOD-TAFEL</text>' +
        '<!-- Workstation Desk -->' +
        '<rect x="64" y="96" width="180" height="96" rx="8" fill="#EAECEF" stroke="#768394" stroke-width="1.5"/>' +
        '<rect x="108" y="114" width="92" height="54" rx="4" fill="#1B1918"/>' +
        '<rect x="114" y="120" width="80" height="42" rx="2" fill="#DBEAFE"/>' +
        '<!-- Router & Switch Rack -->' +
        '<rect x="336" y="88" width="148" height="136" rx="8" fill="#1B1918"/>' +
        '<rect x="352" y="108" width="116" height="28" rx="3" fill="#2B3440"/>' +
        '<circle cx="368" cy="122" r="4" fill="#6EE7B7"/>' +
        '<circle cx="384" cy="122" r="4" fill="#FCD34D"/>' +
        '<rect x="352" y="148" width="116" height="28" rx="3" fill="#2B3440"/>' +
        '<circle cx="368" cy="162" r="4" fill="#6EE7B7"/>' +
        '<text x="410" y="206" text-anchor="middle" fill="#C9D1DA" font-family="' + FONT_MONO + '" font-size="10.5">PATCHKAST / WIFI</text>' +
        '<!-- Office Printer -->' +
        '<rect x="576" y="106" width="144" height="100" rx="8" fill="#EAECEF" stroke="#768394" stroke-width="1.5"/>' +
        '<rect x="602" y="88" width="92" height="24" rx="3" fill="#FFFFFF" stroke="#768394" stroke-width="1.2"/>' +
        '<text x="648" y="160" text-anchor="middle" fill="#2B3440" font-family="' + FONT_SANS + '" font-size="11.5" font-weight="700">PRINTER</text>' +
        '<!-- Team BYOD Table -->' +
        '<rect x="120" y="324" width="560" height="82" rx="12" fill="#EAECEF" stroke="#768394" stroke-width="1.5"/>' +
        '<rect x="180" y="344" width="96" height="42" rx="4" fill="#FFFFFF" stroke="#4A5A6B" stroke-width="1.5"/>' +
        '<rect x="352" y="344" width="96" height="42" rx="4" fill="#FFFFFF" stroke="#4A5A6B" stroke-width="1.5"/>' +
        '<rect x="524" y="344" width="96" height="42" rx="4" fill="#FFFFFF" stroke="#4A5A6B" stroke-width="1.5"/>';
    } else if (scene === 'train') {
      var trainWindowClipId = nextSvgId('rocva-train-window');
      sceneBody =
        '<defs>' +
        '<clipPath id="' + trainWindowClipId + '"><rect x="44" y="34" width="712" height="216" rx="18"/></clipPath>' +
        '</defs>' +
        '<!-- Dutch Train Interior Scene -->' +
        '<rect x="0" y="0" width="800" height="460" fill="#EAECEF"/>' +
        '<!-- Large Train Window -->' +
        '<rect x="44" y="34" width="712" height="216" rx="18" fill="#DBEAFE"/>' +
        '<path d="M44 196 L190 156 L350 184 L520 144 L756 186 L756 250 L44 250 Z" fill="#B8C3D1" opacity="0.65" clip-path="url(#' + trainWindowClipId + ')"/>' +
        '<rect x="44" y="34" width="712" height="216" rx="18" fill="none" stroke="#4A5A6B" stroke-width="4"/>' +
        '<!-- Wi-Fi Sign Above Window -->' +
        '<rect x="294" y="52" width="212" height="36" rx="6" fill="#1B1918"/>' +
        '<text x="400" y="75" text-anchor="middle" fill="#FCD34D" font-family="' + FONT_MONO + '" font-size="12" font-weight="700">WIFI: Free_NS_WiFi</text>' +
        '<!-- Seats & Folding Table -->' +
        '<rect x="44" y="274" width="180" height="162" rx="14" fill="#1D4ED8" opacity="0.88"/>' +
        '<rect x="576" y="274" width="180" height="162" rx="14" fill="#1D4ED8" opacity="0.88"/>' +
        '<rect x="242" y="316" width="316" height="120" rx="10" fill="#FFFFFF" stroke="#768394" stroke-width="2"/>' +
        '<!-- Open Laptop on Train Table -->' +
        '<rect x="308" y="232" width="184" height="106" rx="6" fill="#1B1918"/>' +
        '<rect x="318" y="242" width="164" height="86" rx="3" fill="#F4F5F7"/>' +
        '<rect x="294" y="338" width="212" height="18" rx="4" fill="#B8C3D1"/>' +
        '<!-- Shoulder Surfer Silhouette -->' +
        '<circle cx="656" cy="212" r="24" fill="#4A5A6B"/>' +
        '<path d="M618 274C622 246 636 236 656 236C676 236 690 246 694 274Z" fill="#4A5A6B"/>';
    } else {
      sceneBody =
        '<!-- Retail Shop Counter & Kassa Scene -->' +
        '<rect x="0" y="0" width="800" height="296" fill="#F4F5F7"/>' +
        '<rect x="0" y="296" width="800" height="164" fill="#EAECEF"/>' +
        '<!-- Shop Back Wall & Shelves -->' +
        '<rect x="44" y="34" width="712" height="58" rx="6" fill="#1B1918"/>' +
        '<rect x="44" y="34" width="712" height="8" rx="2" fill="#ED1A3B"/>' +
        '<text x="400" y="72" text-anchor="middle" fill="#FFFFFF" font-family="' + FONT_SANS + '" font-size="18" font-weight="700">WINKELBALIE &amp; KASSASYSTEEM</text>' +
        '<!-- Counter Top -->' +
        '<rect x="44" y="264" width="712" height="156" rx="10" fill="#FFFFFF" stroke="#768394" stroke-width="2"/>' +
        '<!-- Kassa 1 -->' +
        '<rect x="110" y="148" width="168" height="114" rx="8" fill="#1B1918"/>' +
        '<rect x="122" y="160" width="144" height="90" rx="4" fill="#FEE2E2"/>' +
        '<text x="194" y="198" text-anchor="middle" fill="#991B1B" font-family="' + FONT_MONO + '" font-size="12" font-weight="700">KASSA 1</text>' +
        '<text x="194" y="218" text-anchor="middle" fill="#991B1B" font-family="' + FONT_SANS + '" font-size="10.5">Netwerk actief</text>' +
        '<rect x="178" y="262" width="32" height="24" fill="#4A5A6B"/>' +
        '<!-- Network Cable -->' +
        '<path d="M194 286 C194 334, 340 344, 396 344" fill="none" stroke="#1D4ED8" stroke-width="5" stroke-linecap="round"/>' +
        '<!-- Kassa 2 -->' +
        '<rect x="356" y="148" width="168" height="114" rx="8" fill="#1B1918"/>' +
        '<rect x="368" y="160" width="144" height="90" rx="4" fill="#DCFCE7"/>' +
        '<text x="440" y="198" text-anchor="middle" fill="#116631" font-family="' + FONT_MONO + '" font-size="12" font-weight="700">KASSA 2</text>' +
        '<text x="440" y="218" text-anchor="middle" fill="#116631" font-family="' + FONT_SANS + '" font-size="10.5">Standby</text>' +
        '<rect x="424" y="262" width="32" height="24" fill="#4A5A6B"/>' +
        '<!-- QR Display & PIN Terminal -->' +
        '<rect x="590" y="170" width="112" height="116" rx="8" fill="#FFFFFF" stroke="#768394" stroke-width="2"/>' +
        '<rect x="614" y="188" width="64" height="64" rx="4" fill="#1B1918"/>' +
        '<rect x="622" y="196" width="18" height="18" fill="#FFFFFF"/>' +
        '<rect x="652" y="196" width="18" height="18" fill="#FFFFFF"/>' +
        '<rect x="622" y="226" width="18" height="18" fill="#FFFFFF"/>' +
        '<text x="646" y="274" text-anchor="middle" fill="#2B3440" font-family="' + FONT_SANS + '" font-size="10.5" font-weight="700">QR-BALIE</text>';
    }

    var statusStyles = {
      idle: { fill: '#FFFFFF', stroke: '#1D4ED8', dot: '#1D4ED8' },
      safe: { fill: '#DCFCE7', stroke: '#15803D', dot: '#15803D' },
      fixed: { fill: '#DCFCE7', stroke: '#15803D', dot: '#15803D' },
      risk: { fill: '#FEE2E2', stroke: '#B91C1C', dot: '#B91C1C' }
    };

    var hotspotsSvg = '';
    for (var h = 0; h < hotspots.length; h++) {
      var hs = hotspots[h] || {};
      var hx = typeof hs.x === 'number' && isFinite(hs.x) ? hs.x : 120;
      var hy = typeof hs.y === 'number' && isFinite(hs.y) ? hs.y : 120;
      var hId = escapeXML(cleanWithFallback(hs.id, 'hotspot-' + (h + 1), 40));
      var hLabel = escapeXML(cleanWithFallback(hs.label, 'Controlepunt ' + (h + 1), 80));
      var hStatus = Object.prototype.hasOwnProperty.call(statusStyles, hs.status) ? hs.status : 'idle';
      var st = statusStyles[hStatus];

      hotspotsSvg +=
        '<g class="svg-hotspot" data-hotspot-id="' + hId + '" data-hotspot-status="' + hStatus + '" tabindex="0" role="button" aria-label="' + hLabel + '">' +
        '<circle cx="' + hx + '" cy="' + hy + '" r="24" fill="transparent"/>' +
        '<circle cx="' + hx + '" cy="' + hy + '" r="17" fill="' + st.fill + '" stroke="' + st.stroke + '" stroke-width="3"/>' +
        '<circle cx="' + hx + '" cy="' + hy + '" r="6" fill="' + st.dot + '"/>' +
        '</g>';
    }

    var rootRole = hotspots.length > 0 ? 'group' : 'img';
    return (
      '<svg class="scene-svg" xmlns="' + SVG_NS + '" viewBox="0 0 800 460" width="800" height="460" role="' + rootRole + '" aria-label="' + escapeXML(sceneLabels[scene]) + '">' +
      sceneBody +
      hotspotsSvg +
      '</svg>'
    );
  }

  function playShieldCelebration(canvasEl, opts) {
    var noop = { stop: function () {} };
    if (!canvasEl || typeof canvasEl.getContext !== 'function') {
      return noop;
    }

    // Cancel any previously active celebration loop on this canvas element
    if (activeCelebrations && activeCelebrations.has(canvasEl)) {
      var prevCtrl = activeCelebrations.get(canvasEl);
      if (prevCtrl && typeof prevCtrl.stop === 'function') {
        prevCtrl.stop();
      }
      activeCelebrations.delete(canvasEl);
    }

    var ctx = null;
    try {
      ctx = canvasEl.getContext('2d');
    } catch (_e) {
      return noop;
    }
    if (!ctx) {
      return noop;
    }

    var o = opts || {};
    var cssWidth;
    var cssHeight;

    var cached = cachedCanvasSize && cachedCanvasSize.has(canvasEl) ? cachedCanvasSize.get(canvasEl) : null;
    if (cached) {
      cssWidth = cached.width;
      cssHeight = cached.height;
    } else {
      var hasGetAttr = typeof canvasEl.getAttribute === 'function';
      var rawAttrW = hasGetAttr ? canvasEl.getAttribute('width') : null;
      var rawAttrH = hasGetAttr ? canvasEl.getAttribute('height') : null;
      var hasExplicitAttrW = rawAttrW !== null && rawAttrW !== '';
      var hasExplicitAttrH = rawAttrH !== null && rawAttrH !== '';
      var parsedAttrW = hasExplicitAttrW ? Number(rawAttrW) : NaN;
      var parsedAttrH = hasExplicitAttrH ? Number(rawAttrH) : NaN;

      // Respect explicit 0x0 or non-positive canvases cleanly without resizing or scheduling RAF
      if (
        (hasExplicitAttrW && (!Number.isFinite(parsedAttrW) || parsedAttrW <= 0)) ||
        (hasExplicitAttrH && (!Number.isFinite(parsedAttrH) || parsedAttrH <= 0)) ||
        (typeof canvasEl.width === 'number' && canvasEl.width <= 0) ||
        (typeof canvasEl.height === 'number' && canvasEl.height <= 0)
      ) {
        return noop;
      }

      cssWidth = hasExplicitAttrW
        ? parsedAttrW
        : (positiveFinite(canvasEl.clientWidth, 0) || positiveFinite(canvasEl.width, 560));
      cssHeight = hasExplicitAttrH
        ? parsedAttrH
        : (positiveFinite(canvasEl.clientHeight, 0) || positiveFinite(canvasEl.height, 120));

      if (cachedCanvasSize) {
        cachedCanvasSize.set(canvasEl, { width: cssWidth, height: cssHeight });
      }
    }

    if (!Number.isFinite(cssWidth) || cssWidth <= 0 || !Number.isFinite(cssHeight) || cssHeight <= 0) {
      return noop;
    }

    var dpr = Math.min(2, (root && typeof root.devicePixelRatio === 'number' && root.devicePixelRatio > 0) ? root.devicePixelRatio : 1);

    canvasEl.width = Math.round(cssWidth * dpr);
    canvasEl.height = Math.round(cssHeight * dpr);
    if (typeof ctx.setTransform === 'function') {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    var prefersReduced = Boolean(o.reducedMotion);
    if (!prefersReduced && root && typeof root.matchMedia === 'function') {
      try {
        prefersReduced = root.matchMedia('(prefers-reduced-motion: reduce)').matches;
      } catch (_m) {
        prefersReduced = false;
      }
    }

    var colors = ['#ED1A3B', '#C8102E', '#15803D', '#8A6116', '#1B1918'];
    var cx = cssWidth / 2;
    var cy = cssHeight / 2;

    function drawShieldBadge(scale) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(scale, scale);

      // Subtle architectural backdrop ribbon
      ctx.fillStyle = '#FEF1F3';
      ctx.strokeStyle = '#DCE2EA';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect ? ctx.roundRect(-165, -36, 330, 72, 12) : ctx.rect(-165, -36, 330, 72);
      ctx.fill();
      ctx.stroke();

      // Side brass lines
      ctx.strokeStyle = '#8A6116';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(-142, 0);
      ctx.lineTo(-56, 0);
      ctx.moveTo(56, 0);
      ctx.lineTo(142, 0);
      ctx.stroke();

      // ROCvA Geometric Shield
      ctx.fillStyle = '#ED1A3B';
      ctx.beginPath();
      ctx.moveTo(0, -34);
      ctx.lineTo(28, -23);
      ctx.lineTo(28, -1);
      ctx.bezierCurveTo(28, 17, 15, 29, 0, 35);
      ctx.bezierCurveTo(-15, 29, -28, 17, -28, -1);
      ctx.lineTo(-28, -23);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = '#C8102E';
      ctx.beginPath();
      ctx.moveTo(0, -27);
      ctx.lineTo(22, -18);
      ctx.lineTo(22, -1);
      ctx.bezierCurveTo(22, 13, 12, 23, 0, 28);
      ctx.bezierCurveTo(-12, 23, -22, 13, -22, -1);
      ctx.lineTo(-22, -18);
      ctx.closePath();
      ctx.fill();

      // Crisp Checkmark inside Shield
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 4.2;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(-11, 1);
      ctx.lineTo(-3, 10);
      ctx.lineTo(13, -9);
      ctx.stroke();

      ctx.restore();
    }

    function drawStaticAccentFacets() {
      var pts = [
        [-130, -18, 6, 0], [-102, 20, 5, 2], [-76, -22, 4.5, 3],
        [76, -22, 4.5, 3], [102, 20, 5, 2], [130, -18, 6, 0],
        [-148, 14, 4, 4], [148, 14, 4, 4]
      ];
      for (var i = 0; i < pts.length; i++) {
        var p = pts[i];
        ctx.save();
        ctx.translate(cx + p[0], cy + p[1]);
        ctx.rotate(0.78);
        ctx.fillStyle = colors[p[3]];
        ctx.fillRect(-p[2] / 2, -p[2] / 2, p[2], p[2]);
        ctx.restore();
      }
    }

    function renderStatic() {
      ctx.clearRect(0, 0, cssWidth, cssHeight);
      drawShieldBadge(1);
      drawStaticAccentFacets();
    }

    if (prefersReduced || typeof root.requestAnimationFrame !== 'function') {
      renderStatic();
      return noop;
    }

    var facets = [];
    for (var f = 0; f < 28; f++) {
      var angle = (Math.PI * 2 * f) / 28;
      var spreadX = 65 + (f % 5) * 28;
      var spreadY = 22 + (f % 3) * 14;
      facets.push({
        dx: Math.cos(angle) * spreadX,
        dy: Math.sin(angle) * spreadY,
        size: 4 + (f % 4) * 1.4,
        rot: angle,
        color: colors[f % colors.length]
      });
    }

    var durationMs = 1800;
    var startTs = null;
    var rafId = null;
    var stopped = false;

    function frame(ts) {
      if (stopped) return;
      if (startTs === null) startTs = ts;
      var elapsed = ts - startTs;
      var progress = Math.min(1, elapsed / durationMs);
      var eased = 1 - Math.pow(1 - progress, 3);

      ctx.clearRect(0, 0, cssWidth, cssHeight);

      var shieldScale = 0.72 + 0.28 * Math.min(1, progress * 2.2);
      drawShieldBadge(shieldScale);

      var alpha = progress < 0.75 ? 1 : Math.max(0, (1 - progress) / 0.25);
      for (var i = 0; i < facets.length; i++) {
        var fc = facets[i];
        var px = cx + fc.dx * eased;
        var py = cy + fc.dy * eased - Math.sin(progress * Math.PI) * 10;
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.translate(px, py);
        ctx.rotate(fc.rot + progress * 2.4);
        ctx.fillStyle = fc.color;
        ctx.fillRect(-fc.size / 2, -fc.size / 2, fc.size, fc.size);
        ctx.restore();
      }

      if (progress < 1) {
        rafId = root.requestAnimationFrame(frame);
      } else {
        rafId = null;
        if (activeCelebrations && activeCelebrations.get(canvasEl) === controller) {
          activeCelebrations.delete(canvasEl);
        }
        renderStatic();
      }
    }

    var controller = {
      stop: function () {
        stopped = true;
        if (rafId !== null && typeof root.cancelAnimationFrame === 'function') {
          root.cancelAnimationFrame(rafId);
          rafId = null;
        }
        if (activeCelebrations && activeCelebrations.get(canvasEl) === controller) {
          activeCelebrations.delete(canvasEl);
        }
      }
    };

    if (activeCelebrations) {
      activeCelebrations.set(canvasEl, controller);
    }
    rafId = root.requestAnimationFrame(frame);

    return controller;
  }

  return {
    escapeXML: escapeXML,
    truncateText: truncateText,
    ICON_NAMES: ICON_NAMES,
    buildRocvaCrest: buildRocvaCrest,
    getRocvaLogoSVG: buildRocvaCrest,
    icon: icon,
    getStatusIcon: getStatusIcon,
    buildCertificateSVG: buildCertificateSVG,
    wrapSmartphoneFrame: wrapSmartphoneFrame,
    wrapLaptopFrame: wrapLaptopFrame,
    buildDutchIdCardSVG: buildDutchIdCardSVG,
    buildWorkplaceFrameSVG: buildWorkplaceFrameSVG,
    playShieldCelebration: playShieldCelebration,
    animateShieldCelebration: playShieldCelebration
  };
});
