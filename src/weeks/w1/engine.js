/* ==========================================================================
   Week 1 Engine: Phishing, Smishing, Quishing & Social Engineering (N1–N4)
   ROC van Amsterdam (Alle mbo-colleges) — Practical Investigation Workbench
   Registers window.initWeekGame(cfg, core). Zero CDN, zero MCQ radios,
   zero hover-only clues, >=44px touch targets, full keyboard accessibility.
   ========================================================================== */
(function (global) {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var w1SvgId = 0;

  function nextSvgId(prefix) {
    w1SvgId += 1;
    return (prefix || 'w1svg') + '-' + w1SvgId;
  }

  function fallbackEscape(val) {
    return String(val === undefined || val === null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function getSvgLib(core) {
    return global.ROCvASVG || (core && core.SVGScenes) || null;
  }

  function esc(val, core) {
    var lib = getSvgLib(core);
    if (lib && typeof lib.escapeXML === 'function') {
      return lib.escapeXML(val);
    }
    return fallbackEscape(val);
  }

  function uiIcon(name, size, core, label) {
    var lib = getSvgLib(core);
    if (lib && typeof lib.icon === 'function') {
      var opts = { size: size || 18 };
      if (label) {
        opts.label = label;
      }
      return lib.icon(name, opts);
    }
    return '';
  }

  function channelBadgeInfo(channel) {
    if (channel === 'sms') {
      return { icon: 'phone', label: 'SMS / WhatsApp' };
    }
    if (channel === 'qr-scanner') {
      return { icon: 'qr', label: 'QR-Scanner (Quishing)' };
    }
    if (channel === 'desk-scene') {
      return { icon: 'shield', label: 'Werkvloer-Inspectie' };
    }
    return { icon: 'mail', label: 'E-mail Inbox' };
  }

  function verdictLabel(verdict, isN1) {
    if (verdict === 'danger') {
      return { cls: 'danger', icon: 'danger', text: isN1 ? 'Gevaarlijk' : 'Rode vlag / Gevaarlijk' };
    }
    if (verdict === 'warn') {
      return { cls: 'warn', icon: 'warning', text: isN1 ? 'Opvallend' : 'Opvallend spoor' };
    }
    if (verdict === 'ok') {
      return { cls: 'ok', icon: 'check', text: isN1 ? 'Klopt' : 'Geverifieerd / Klopt' };
    }
    return { cls: 'info', icon: 'info', text: 'Spoor' };
  }

  /* ------------------------------------------------------------------------
     Rich Custom Inline SVG Scene Renderers
     All emit >= 18 visible rendered primitives outside <defs>, >= 280x140px,
     zero <style>, zero <foreignObject>, and NO role="button" on small SVG nodes.
     ------------------------------------------------------------------------ */

  function buildEmailSceneSVG(task, cState, core) {
    var sd = task.sceneData || {};
    var vType = sd.visualType || 'gov-mail';
    var hotspots = task.hotspots || [];
    var gradId = nextSvgId('w1-mail-bg');
    var inspectedCount = 0;
    var i;
    for (i = 0; i < hotspots.length; i += 1) {
      if (cState.inspected[hotspots[i].id]) {
        inspectedCount += 1;
      }
    }

    var accent = '#ED1A3B';
    var badgeTitle = 'INKOMEND BERICHT';
    var iconArt = '';

    if (vType === 'gov-mail') {
      accent = '#1D4ED8';
      badgeTitle = 'OVERHEID / DIGID-CHECK';
      iconArt =
        '<rect x="26" y="28" width="96" height="68" rx="8" fill="#FFFFFF" stroke="#1D4ED8" stroke-width="2"/>' +
        '<path d="M26 36 L74 68 L122 36" fill="none" stroke="#1D4ED8" stroke-width="2.5"/>' +
        '<line x1="26" y1="88" x2="58" y2="62" stroke="#93C5FD" stroke-width="1.8"/>' +
        '<line x1="122" y1="88" x2="90" y2="62" stroke="#93C5FD" stroke-width="1.8"/>' +
        '<circle cx="118" cy="30" r="14" fill="#B91C1C"/>' +
        '<rect x="116" y="22" width="4" height="9" rx="1.5" fill="#FFFFFF"/>' +
        '<circle cx="118" cy="36" r="2.2" fill="#FFFFFF"/>' +
        '<rect x="26" y="106" width="96" height="20" rx="10" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.2"/>' +
        '<text x="74" y="120" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#1E40AF">AFZENDER-CHECK</text>';
    } else if (vType === 'school-mail') {
      accent = '#15803D';
      badgeTitle = 'SCHOOL / STAGE INBOX';
      iconArt =
        '<rect x="26" y="26" width="96" height="72" rx="8" fill="#FFFFFF" stroke="#15803D" stroke-width="2"/>' +
        '<rect x="26" y="26" width="96" height="22" rx="8" fill="#1B1918"/>' +
        '<rect x="26" y="40" width="96" height="8" fill="#ED1A3B"/>' +
        '<rect x="38" y="58" width="28" height="28" rx="4" fill="#DCFCE7" stroke="#15803D" stroke-width="1.5"/>' +
        '<path d="M44 72 L50 78 L60 66" fill="none" stroke="#15803D" stroke-width="2.5" stroke-linecap="round"/>' +
        '<line x1="74" y1="64" x2="112" y2="64" stroke="#4A5A6B" stroke-width="2.5" stroke-linecap="round"/>' +
        '<line x1="74" y1="74" x2="106" y2="74" stroke="#768394" stroke-width="2" stroke-linecap="round"/>' +
        '<line x1="74" y1="84" x2="98" y2="84" stroke="#768394" stroke-width="2" stroke-linecap="round"/>' +
        '<rect x="26" y="106" width="96" height="20" rx="10" fill="#DCFCE7" stroke="#15803D" stroke-width="1.2"/>' +
        '<text x="74" y="120" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#116631">ROCVA / STAGE</text>';
    } else if (vType === 'invoice') {
      accent = '#B45309';
      badgeTitle = 'FACTUUR & BIJLAGE-CHECK';
      iconArt =
        '<rect x="32" y="22" width="84" height="78" rx="6" fill="#FFFFFF" stroke="#4A5A6B" stroke-width="2"/>' +
        '<rect x="32" y="22" width="84" height="18" rx="6" fill="#FEF3C7"/>' +
        '<text x="42" y="35" font-family="monospace" font-size="11" font-weight="700" fill="#92400E">€ FACTUUR</text>' +
        '<line x1="42" y1="50" x2="104" y2="50" stroke="#768394" stroke-width="2"/>' +
        '<line x1="42" y1="60" x2="96" y2="60" stroke="#B8C3D1" stroke-width="2"/>' +
        '<line x1="42" y1="70" x2="102" y2="70" stroke="#B8C3D1" stroke-width="2"/>' +
        '<rect x="42" y="80" width="60" height="12" rx="3" fill="#FEE2E2" stroke="#B91C1C" stroke-width="1.2"/>' +
        '<circle cx="112" cy="86" r="14" fill="#B45309"/>' +
        '<path d="M107 86 L112 80 L117 86 L112 92 Z" fill="#FFFFFF"/>' +
        '<rect x="26" y="106" width="96" height="20" rx="10" fill="#FEF3C7" stroke="#B45309" stroke-width="1.2"/>' +
        '<text x="74" y="120" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#92400E">IBAN / MACRO</text>';
    } else if (vType === 'm365') {
      accent = '#ED1A3B';
      badgeTitle = 'ACCOUNT & DOMEIN-ANALYSE';
      iconArt =
        '<rect x="24" y="26" width="100" height="72" rx="8" fill="#1B1918" stroke="#4A5A6B" stroke-width="2"/>' +
        '<rect x="34" y="36" width="36" height="22" rx="3" fill="#2B3440" stroke="#93C5FD" stroke-width="1.4"/>' +
        '<rect x="78" y="36" width="36" height="22" rx="3" fill="#2B3440" stroke="#FCD34D" stroke-width="1.4"/>' +
        '<line x1="70" y1="47" x2="78" y2="47" stroke="#FF6B81" stroke-width="2.2"/>' +
        '<rect x="34" y="66" width="80" height="22" rx="4" fill="#292624" stroke="#6EE7B7" stroke-width="1.3"/>' +
        '<circle cx="46" cy="77" r="4.5" fill="#FF6B81"/>' +
        '<line x1="56" y1="77" x2="104" y2="77" stroke="#C9D1DA" stroke-width="2" stroke-linecap="round"/>' +
        '<rect x="26" y="106" width="96" height="20" rx="10" fill="#FEF1F3" stroke="#ED1A3B" stroke-width="1.2"/>' +
        '<text x="74" y="120" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#C8102E">SSO / AI-CHECK</text>';
    } else {
      accent = '#15803D';
      badgeTitle = 'INTERNE SECURITY-CHECK';
      iconArt =
        '<rect x="26" y="24" width="96" height="74" rx="8" fill="#FFFFFF" stroke="#15803D" stroke-width="2"/>' +
        '<path d="M74 34 L98 44 V62 C98 76 87 86 74 91 C61 86 50 76 50 62 V44 Z" fill="#DCFCE7" stroke="#15803D" stroke-width="2"/>' +
        '<path d="M64 62 L71 69 L85 55" fill="none" stroke="#15803D" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<circle cx="40" cy="40" r="4" fill="#15803D"/>' +
        '<circle cx="108" cy="40" r="4" fill="#15803D"/>' +
        '<rect x="26" y="106" width="96" height="20" rx="10" fill="#DCFCE7" stroke="#15803D" stroke-width="1.2"/>' +
        '<text x="74" y="120" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#116631">VERIFICATIE</text>';
    }

    var traceBoxes = '';
    var slotWidth = hotspots.length > 0 ? Math.floor(412 / hotspots.length) : 130;
    var isCompact = hotspots.length >= 4;
    var maxChars = isCompact ? 13 : (hotspots.length === 3 ? 17 : 22);
    var lblFontSize = isCompact ? '9' : '10';
    var statusFontSize = isCompact ? '9.5' : '10';
    for (i = 0; i < hotspots.length; i += 1) {
      var hs = hotspots[i];
      var isInsp = Boolean(cState.inspected[hs.id]);
      var isAct = cState.activeHotspotId === hs.id;
      var bx = 156 + i * slotWidth;
      var bw = slotWidth - 8;
      var fillCol = isAct ? '#FEF1F3' : (isInsp ? '#FFFBEB' : '#FFFFFF');
      var strokeCol = isAct ? '#ED1A3B' : (isInsp ? '#B45309' : '#B8C3D1');
      var dotCol = isInsp ? (hs.verdict === 'ok' ? '#15803D' : '#B91C1C') : '#1D4ED8';
      var rawLbl = hs.label || '';
      if (isCompact && rawLbl.length > maxChars) {
        rawLbl = rawLbl.replace(/^(?:Inspecteer|Controleer|Open|Check)\s+/i, '');
        if (rawLbl.length > 0) {
          rawLbl = rawLbl.charAt(0).toUpperCase() + rawLbl.slice(1);
        }
      }
      var shortLbl = rawLbl.length > maxChars ? rawLbl.slice(0, maxChars - 1).trim() + '…' : rawLbl;
      var textX = bx + (isCompact ? 7 : 10);
      var dotX = bx + (isCompact ? 14 : 16);
      var statusX = bx + (isCompact ? 25 : 29);
      traceBoxes +=
        '<g class="w1-svg-region" data-svg-target="' + esc(hs.id, core) + '">' +
        '<rect x="' + bx + '" y="68" width="' + bw + '" height="58" rx="8" fill="' + fillCol + '" stroke="' + strokeCol + '" stroke-width="' + (isAct ? '2.4' : '1.5') + '"/>' +
        '<circle cx="' + dotX + '" cy="86" r="7" fill="' + dotCol + '"/>' +
        '<text x="' + dotX + '" y="90" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="800" fill="#FFFFFF">' + (i + 1) + '</text>' +
        '<text x="' + statusX + '" y="90" font-family="sans-serif" font-size="' + statusFontSize + '" font-weight="700" fill="#1B1918">' + esc(isInsp ? 'Gecheckt' : 'Check nu', core) + '</text>' +
        '<text x="' + textX + '" y="112" font-family="sans-serif" font-size="' + lblFontSize + '" fill="#4A5A6B">' + esc(shortLbl, core) + '</text>' +
        '</g>';
    }

    var progressPct = hotspots.length > 0 ? Math.round((inspectedCount / hotspots.length) * 404) : 0;

    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 600 148" class="scene-svg w1-channel-svg" role="img" aria-label="Visuele e-mail forensiek monitor: ' + esc(task.title, core) + '">' +
      '<defs>' +
      '<linearGradient id="' + gradId + '" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0%" stop-color="#F8FAFC"/>' +
      '<stop offset="100%" stop-color="#EEF2F6"/>' +
      '</linearGradient>' +
      '</defs>' +
      '<rect x="0" y="0" width="600" height="148" fill="url(#' + gradId + ')"/>' +
      '<rect x="0" y="0" width="600" height="6" fill="' + accent + '"/>' +
      iconArt +
      '<rect x="148" y="18" width="434" height="118" rx="10" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<text x="160" y="37" font-family="sans-serif" font-size="11" font-weight="800" fill="#1B1918">' + esc(badgeTitle, core) + '</text>' +
      '<text x="570" y="37" text-anchor="end" font-family="monospace" font-size="11" font-weight="700" fill="#4A5A6B">' + inspectedCount + '/' + hotspots.length + ' sporen</text>' +
      '<rect x="156" y="46" width="404" height="10" rx="5" fill="#EAECEF"/>' +
      '<rect x="156" y="46" width="' + progressPct + '" height="10" rx="5" fill="' + (inspectedCount === hotspots.length ? '#15803D' : '#1D4ED8') + '"/>' +
      traceBoxes +
      '</svg>'
    );
  }

  function buildSmsSceneSVG(task, cState, core) {
    var sd = task.sceneData || {};
    var vType = sd.visualType || 'package-sms';
    var hotspots = task.hotspots || [];
    var gradId = nextSvgId('w1-sms-bg');
    var inspectedCount = 0;
    var i;
    for (i = 0; i < hotspots.length; i += 1) {
      if (cState.inspected[hotspots[i].id]) {
        inspectedCount += 1;
      }
    }

    var art = '';
    if (vType === 'bank-whatsapp') {
      art =
        '<rect x="18" y="22" width="144" height="86" rx="10" fill="#1B1918" stroke="#4A5A6B" stroke-width="1.8"/>' +
        '<rect x="18" y="36" width="144" height="14" fill="#ED1A3B"/>' +
        '<rect x="30" y="58" width="26" height="19" rx="3" fill="#FCD34D" stroke="#92400E" stroke-width="1.2"/>' +
        '<line x1="36" y1="58" x2="36" y2="77" stroke="#92400E" stroke-width="1"/>' +
        '<line x1="48" y1="58" x2="48" y2="77" stroke="#92400E" stroke-width="1"/>' +
        '<line x1="30" y1="67" x2="56" y2="67" stroke="#92400E" stroke-width="1"/>' +
        '<line x1="68" y1="66" x2="144" y2="66" stroke="#C9D1DA" stroke-width="3" stroke-linecap="round"/>' +
        '<line x1="68" y1="78" x2="122" y2="78" stroke="#768394" stroke-width="2.5" stroke-linecap="round"/>' +
        '<rect x="30" y="88" width="62" height="10" rx="3" fill="#2B3440"/>' +
        '<circle cx="156" cy="28" r="14" fill="#B91C1C"/>' +
        '<rect x="154" y="20" width="4" height="9" rx="1.5" fill="#FFFFFF"/>' +
        '<circle cx="156" cy="34" r="2.2" fill="#FFFFFF"/>' +
        '<path d="M214 26 L246 38 V62 C246 80 232 94 214 102 C196 94 182 80 182 62 V38 Z" fill="#FEF1F3" stroke="#C8102E" stroke-width="2.2"/>' +
        '<rect x="204" y="58" width="20" height="18" rx="3" fill="#C8102E"/>' +
        '<path d="M208 58 V51 A6 6 0 0 1 220 51 V58" fill="none" stroke="#C8102E" stroke-width="2.5"/>' +
        '<circle cx="214" cy="67" r="2.5" fill="#FFFFFF"/>' +
        '<rect x="260" y="28" width="66" height="76" rx="8" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.5"/>' +
        '<circle cx="293" cy="52" r="13" fill="#115E59"/>' +
        '<text x="293" y="56" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="#FFFFFF">06?</text>' +
        '<text x="293" y="80" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="700" fill="#1B1918">BANK-CHECK</text>' +
        '<text x="293" y="94" text-anchor="middle" font-family="monospace" font-size="9" font-weight="700" fill="#B91C1C">' + inspectedCount + '/' + hotspots.length + ' OK</text>';
    } else {
      var vanColor = vType === 'dhl-sms' ? '#F59E0B' : '#ED1A3B';
      var stripeColor = vType === 'dhl-sms' ? '#B91C1C' : '#FFFFFF';
      art =
        '<line x1="16" y1="106" x2="324" y2="106" stroke="#B8C3D1" stroke-width="2"/>' +
        '<rect x="24" y="34" width="112" height="58" rx="6" fill="' + vanColor + '" stroke="#1B1918" stroke-width="2"/>' +
        '<rect x="24" y="58" width="112" height="10" fill="' + stripeColor + '"/>' +
        '<path d="M136 48 H168 L182 68 V92 H136 Z" fill="#FFFFFF" stroke="#1B1918" stroke-width="2"/>' +
        '<path d="M142 54 H164 L173 68 H142 Z" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.5"/>' +
        '<circle cx="54" cy="96" r="11" fill="#1B1918"/>' +
        '<circle cx="54" cy="96" r="4.5" fill="#DCE2EA"/>' +
        '<circle cx="158" cy="96" r="11" fill="#1B1918"/>' +
        '<circle cx="158" cy="96" r="4.5" fill="#DCE2EA"/>' +
        '<rect x="206" y="42" width="58" height="52" rx="5" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>' +
        '<line x1="206" y1="58" x2="264" y2="58" stroke="#B45309" stroke-width="1.8"/>' +
        '<line x1="235" y1="42" x2="235" y2="58" stroke="#B45309" stroke-width="2"/>' +
        '<rect x="216" y="68" width="38" height="16" rx="2" fill="#FFFFFF" stroke="#92400E" stroke-width="1"/>' +
        '<line x1="221" y1="72" x2="221" y2="80" stroke="#1B1918" stroke-width="2"/>' +
        '<line x1="226" y1="72" x2="226" y2="80" stroke="#1B1918" stroke-width="1.2"/>' +
        '<line x1="231" y1="72" x2="231" y2="80" stroke="#1B1918" stroke-width="2.4"/>' +
        '<line x1="238" y1="72" x2="238" y2="80" stroke="#1B1918" stroke-width="1.4"/>' +
        '<line x1="244" y1="72" x2="244" y2="80" stroke="#1B1918" stroke-width="2"/>' +
        '<circle cx="298" cy="48" r="18" fill="#FEE2E2" stroke="#B91C1C" stroke-width="2"/>' +
        '<line x1="298" y1="48" x2="298" y2="38" stroke="#B91C1C" stroke-width="2.2" stroke-linecap="round"/>' +
        '<line x1="298" y1="48" x2="306" y2="52" stroke="#B91C1C" stroke-width="2.2" stroke-linecap="round"/>' +
        '<rect x="274" y="74" width="50" height="22" rx="6" fill="#1B1918"/>' +
        '<text x="299" y="89" text-anchor="middle" font-family="monospace" font-size="10" font-weight="700" fill="#FFFFFF">' + inspectedCount + '/' + hotspots.length + '</text>';
    }

    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 340 144" class="scene-svg w1-channel-svg" role="img" aria-label="Illustratie mobiel bericht: ' + esc(task.title, core) + '">' +
      '<defs>' +
      '<linearGradient id="' + gradId + '" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF"/>' +
      '<stop offset="100%" stop-color="#EEF2F6"/>' +
      '</linearGradient>' +
      '</defs>' +
      '<rect x="0" y="0" width="340" height="144" fill="url(#' + gradId + ')"/>' +
      '<rect x="0" y="0" width="340" height="5" fill="#ED1A3B"/>' +
      art +
      '<rect x="16" y="114" width="308" height="22" rx="11" fill="#1B1918"/>' +
      '<text x="170" y="129" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#FFFFFF">TIK OP AFZENDER EN LINK OM TE CHECKEN (' + inspectedCount + '/' + hotspots.length + ')</text>' +
      '</svg>'
    );
  }

  function buildQrMatrixPrimitives(ox, oy, size) {
    var cell = Math.floor(size / 9);
    var out = '';
    out += '<rect x="' + ox + '" y="' + oy + '" width="' + (cell * 3) + '" height="' + (cell * 3) + '" fill="#1B1918"/>';
    out += '<rect x="' + (ox + Math.floor(cell * 0.5)) + '" y="' + (oy + Math.floor(cell * 0.5)) + '" width="' + (cell * 2) + '" height="' + (cell * 2) + '" fill="#FFFFFF"/>';
    out += '<rect x="' + (ox + cell) + '" y="' + (oy + cell) + '" width="' + cell + '" height="' + cell + '" fill="#1B1918"/>';

    out += '<rect x="' + (ox + cell * 6) + '" y="' + oy + '" width="' + (cell * 3) + '" height="' + (cell * 3) + '" fill="#1B1918"/>';
    out += '<rect x="' + (ox + cell * 6.5) + '" y="' + (oy + Math.floor(cell * 0.5)) + '" width="' + (cell * 2) + '" height="' + (cell * 2) + '" fill="#FFFFFF"/>';
    out += '<rect x="' + (ox + cell * 7) + '" y="' + (oy + cell) + '" width="' + cell + '" height="' + cell + '" fill="#1B1918"/>';

    out += '<rect x="' + ox + '" y="' + (oy + cell * 6) + '" width="' + (cell * 3) + '" height="' + (cell * 3) + '" fill="#1B1918"/>';
    out += '<rect x="' + (ox + Math.floor(cell * 0.5)) + '" y="' + (oy + cell * 6.5) + '" width="' + (cell * 2) + '" height="' + (cell * 2) + '" fill="#FFFFFF"/>';
    out += '<rect x="' + (ox + cell) + '" y="' + (oy + cell * 7) + '" width="' + cell + '" height="' + cell + '" fill="#1B1918"/>';

    var dots = [
      [4, 1], [4, 3], [3, 4], [5, 4], [7, 4],
      [4, 5], [6, 5], [8, 5], [5, 6], [7, 6],
      [4, 7], [6, 7], [8, 7], [5, 8], [7, 8]
    ];
    var d;
    for (d = 0; d < dots.length; d += 1) {
      out += '<rect x="' + (ox + dots[d][0] * cell) + '" y="' + (oy + dots[d][1] * cell) + '" width="' + cell + '" height="' + cell + '" fill="#1B1918"/>';
    }
    return out;
  }

  function buildQrScannerSVG(task, cState, core) {
    var sd = task.sceneData || {};
    var vType = sd.visualType || 'parking-meter';
    var hasSticker = Boolean(sd.hasTamperSticker);
    var hasSignContext = Boolean(findHotspot(task, 'sign-context'));
    var hasStickerEdge = Boolean(findHotspot(task, 'sticker-edge'));
    var hasQrScan = Boolean(findHotspot(task, 'qr-scan'));
    var edgeActive = cState.activeHotspotId === 'sticker-edge' || Boolean(cState.inspected['sticker-edge']);
    var scanActive = cState.activeHotspotId === 'qr-scan' || Boolean(cState.inspected['qr-scan']);
    var signActive = cState.activeHotspotId === 'sign-context' || Boolean(cState.inspected['sign-context']);
    var signGroupOpen = hasSignContext ? '<g class="w1-svg-region" data-svg-target="sign-context">' : '<g>';
    var qrGroupOpen = hasQrScan ? '<g class="w1-svg-region" data-svg-target="qr-scan">' : '<g>';
    var bgId = nextSvgId('w1-qr-bg');
    var sceneArt = '';

    if (vType === 'parking-meter') {
      sceneArt =
        '<rect x="190" y="34" width="260" height="296" rx="16" fill="#2B3440" stroke="#1B1918" stroke-width="3"/>' +
        '<rect x="206" y="48" width="228" height="46" rx="8" fill="#1D4ED8"/>' +
        '<rect x="218" y="56" width="30" height="30" rx="5" fill="#FFFFFF"/>' +
        '<text x="233" y="78" text-anchor="middle" font-family="sans-serif" font-size="22" font-weight="900" fill="#1D4ED8">P</text>' +
        '<text x="260" y="70" font-family="sans-serif" font-size="13" font-weight="800" fill="#FFFFFF">PARKEERAUTOMAAT</text>' +
        '<text x="260" y="86" font-family="monospace" font-size="11" fill="#DBEAFE">€ 2,40 / uur • PIN / APP</text>' +
        signGroupOpen +
        '<rect x="206" y="104" width="110" height="52" rx="6" fill="#0F172A" stroke="' + (signActive ? '#FCD34D' : '#64748B') + '" stroke-width="2"/>' +
        '<text x="216" y="124" font-family="monospace" font-size="10" fill="#6EE7B7">BETAAL VIA PIN</text>' +
        '<text x="216" y="142" font-family="monospace" font-size="10" fill="#93C5FD">OF OFFICIËLE APP</text>' +
        '</g>' +
        '<rect x="328" y="104" width="106" height="52" rx="6" fill="#4A5A6B"/>' +
        '<rect x="340" y="114" width="82" height="10" rx="3" fill="#1B1918"/>' +
        '<rect x="348" y="132" width="66" height="16" rx="4" fill="#CBD5E1"/>' +
        '<rect x="208" y="170" width="224" height="142" rx="8" fill="#E2E8F0" stroke="#94A3B8" stroke-width="1.5"/>';
    } else if (vType === 'stage-poster') {
      sceneArt =
        '<rect x="148" y="34" width="344" height="296" rx="10" fill="#D6C7B2" stroke="#785A3A" stroke-width="4"/>' +
        '<rect x="174" y="48" width="292" height="268" rx="4" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>' +
        '<rect x="174" y="48" width="292" height="44" fill="#1B1918"/>' +
        '<rect x="174" y="88" width="292" height="5" fill="#ED1A3B"/>' +
        '<circle cx="192" cy="60" r="5" fill="#ED1A3B"/>' +
        '<circle cx="448" cy="60" r="5" fill="#ED1A3B"/>' +
        signGroupOpen +
        '<text x="320" y="74" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="800" fill="#FFFFFF">' + esc(sd.posterTitle || 'ICT MEDEDELING', core) + '</text>' +
        '<rect x="190" y="106" width="260" height="48" rx="6" fill="' + (signActive ? '#FFFBEB' : '#F4F5F7') + '" stroke="' + (signActive ? '#B45309' : '#DCE2EA') + '" stroke-width="1.5"/>' +
        '<text x="320" y="126" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="700" fill="#1B1918">Mededelingenbord kantine</text>' +
        '<text x="320" y="143" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#4A5A6B">Verplicht vóór vrijdag: 2FA opnieuw koppelen</text>' +
        '</g>';
    } else {
      sceneArt =
        '<rect x="140" y="30" width="360" height="304" rx="8" fill="#4A5A6B"/>' +
        '<rect x="166" y="42" width="308" height="280" rx="3" fill="#FFFFFF" stroke="#B8C3D1" stroke-width="2"/>' +
        '<rect x="166" y="42" width="308" height="46" fill="#1E3A8A"/>' +
        signGroupOpen +
        '<text x="186" y="64" font-family="sans-serif" font-size="14" font-weight="800" fill="#FFFFFF">KvK / UBO-REGISTER</text>' +
        '<text x="186" y="80" font-family="sans-serif" font-size="10" fill="#DBEAFE">Verplichte jaarlijkse verificatie (24 uur)</text>' +
        '<rect x="378" y="52" width="82" height="26" rx="4" fill="#FEE2E2" stroke="' + (signActive ? '#ED1A3B' : '#B91C1C') + '" stroke-width="1.5"/>' +
        '<text x="419" y="69" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="800" fill="#991B1B">BOETE €2.500</text>' +
        '</g>' +
        '<line x1="186" y1="108" x2="454" y2="108" stroke="#4A5A6B" stroke-width="2"/>' +
        '<line x1="186" y1="122" x2="430" y2="122" stroke="#94A3B8" stroke-width="2"/>' +
        '<line x1="186" y1="136" x2="444" y2="136" stroke="#94A3B8" stroke-width="2"/>' +
        '<line x1="186" y1="150" x2="360" y2="150" stroke="#94A3B8" stroke-width="2"/>';
    }

    var qrBlock = '';
    if (hasSticker) {
      qrBlock =
        '<g transform="rotate(-3 320 240)">' +
        '<rect x="248" y="176" width="146" height="128" rx="6" fill="#94A3B8" opacity="0.45"/>' +
        '<rect x="242" y="170" width="146" height="128" rx="6" fill="#FFFFFF" stroke="' + (edgeActive ? '#ED1A3B' : '#B45309') + '" stroke-width="' + (edgeActive ? '3' : '2') + '" stroke-dasharray="' + (edgeActive ? 'none' : '5 3') + '"/>' +
        '<polygon points="366,170 388,170 388,192" fill="#E2E8F0"/>' +
        '<polygon points="366,170 366,192 388,192" fill="#F59E0B"/>' +
        qrGroupOpen +
        '<rect x="262" y="176" width="106" height="118" fill="transparent"/>' +
        buildQrMatrixPrimitives(270, 180, 90) +
        '<text x="315" y="288" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="#1B1918">' + esc(sd.qrDisplayText || 'SCAN HIER', core) + '</text>' +
        '</g>' +
        '</g>';
    } else {
      qrBlock =
        '<rect x="246" y="172" width="148" height="126" rx="4" fill="#F8FAFC" stroke="' + (edgeActive ? '#ED1A3B' : '#94A3B8') + '" stroke-width="' + (edgeActive ? '2.5' : '1.5') + '"/>' +
        qrGroupOpen +
        '<rect x="266" y="178" width="108" height="116" fill="transparent"/>' +
        buildQrMatrixPrimitives(275, 182, 90) +
        '<text x="320" y="288" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="#1B1918">' + esc(sd.qrDisplayText || 'SCAN QR', core) + '</text>' +
        '</g>';
    }

    var edgeCallout = '';
    if (hasStickerEdge) {
      var edgeTagLabel = hasSticker ? 'CHECK STICKERRAND' : 'CHECK DRUKWERK';
      var edgeTagFill = edgeActive ? '#FEF1F3' : '#FFFBEB';
      var edgeTagStroke = edgeActive ? '#ED1A3B' : '#B45309';
      var edgeTagText = edgeActive ? '#991B1B' : '#92400E';
      edgeCallout =
        '<g class="w1-svg-region" data-svg-target="sticker-edge">' +
        '<line x1="394" y1="234" x2="430" y2="234" stroke="' + edgeTagStroke + '" stroke-width="2" stroke-dasharray="4 2"/>' +
        '<circle cx="394" cy="234" r="4.5" fill="' + edgeTagStroke + '"/>' +
        '<rect x="430" y="216" width="178" height="36" rx="8" fill="' + edgeTagFill + '" stroke="' + edgeTagStroke + '" stroke-width="' + (edgeActive ? '2.5' : '2') + '"/>' +
        '<text x="519" y="238" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="' + edgeTagText + '">' + edgeTagLabel + '</text>' +
        '</g>';
    }

    var scanOverlay = '';
    if (scanActive) {
      var shortUrl = (sd.decodedUrl || '').length > 44 ? sd.decodedUrl.slice(0, 43) + '…' : (sd.decodedUrl || '');
      scanOverlay =
        '<line x1="226" y1="228" x2="414" y2="228" stroke="#ED1A3B" stroke-width="3"/>' +
        '<rect x="130" y="314" width="380" height="32" rx="8" fill="#1B1918" stroke="#ED1A3B" stroke-width="2"/>' +
        '<text x="320" y="334" text-anchor="middle" font-family="monospace" font-size="11" font-weight="700" fill="#FCA5A5">PREVIEW: ' + esc(shortUrl, core) + '</text>';
    }

    var edgeHighlight = '';
    if (edgeActive) {
      edgeHighlight =
        '<circle cx="378" cy="182" r="24" fill="none" stroke="#ED1A3B" stroke-width="3" stroke-dasharray="6 3"/>' +
        '<rect x="418" y="164" width="198" height="38" rx="6" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>' +
        '<text x="428" y="180" font-family="sans-serif" font-size="10" font-weight="800" fill="#92400E">' + (hasSticker ? 'LOSSE STICKERRAND!' : 'GEEN LOSSE STICKER') + '</text>' +
        '<text x="428" y="194" font-family="sans-serif" font-size="9.5" fill="#92400E">' + (hasSticker ? 'Scheef over origineel geplakt' : 'Professioneel nep-drukwerk') + '</text>';
    }

    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 640 360" class="scene-svg" role="img" aria-label="Camera QR-scanner scène: ' + esc(task.title, core) + '">' +
      '<defs>' +
      '<linearGradient id="' + bgId + '" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0%" stop-color="#1E293B"/>' +
      '<stop offset="100%" stop-color="#0F172A"/>' +
      '</linearGradient>' +
      '</defs>' +
      '<rect x="0" y="0" width="640" height="360" fill="url(#' + bgId + ')"/>' +
      sceneArt +
      qrBlock +
      '<path d="M222 192 V164 H250" fill="none" stroke="#ED1A3B" stroke-width="4" stroke-linecap="round"/>' +
      '<path d="M418 192 V164 H390" fill="none" stroke="#ED1A3B" stroke-width="4" stroke-linecap="round"/>' +
      '<path d="M222 278 V306 H250" fill="none" stroke="#ED1A3B" stroke-width="4" stroke-linecap="round"/>' +
      '<path d="M418 278 V306 H390" fill="none" stroke="#ED1A3B" stroke-width="4" stroke-linecap="round"/>' +
      '<rect x="14" y="12" width="218" height="24" rx="12" fill="#1B1918" stroke="#596775" stroke-width="1"/>' +
      '<circle cx="28" cy="24" r="4.5" fill="#ED1A3B"/>' +
      '<text x="40" y="28" font-family="monospace" font-size="10.5" font-weight="700" fill="#FFFFFF">CAMERA QR-VOORVERTONING</text>' +
      edgeCallout +
      edgeHighlight +
      scanOverlay +
      '</svg>'
    );
  }

  function buildDeskSceneSVG(task, cState, core) {
    var sd = task.sceneData || {};
    var isCoaching = sd.sceneType === 'colleague-coaching';
    var bgId = nextSvgId('w1-desk-bg');

    function pinColor(id) {
      if (cState.activeHotspotId === id) {
        return '#ED1A3B';
      }
      if (cState.inspected[id]) {
        return '#B45309';
      }
      return '#1D4ED8';
    }

    function pinStroke(id) {
      if (cState.activeHotspotId === id) {
        return '#ED1A3B';
      }
      if (cState.inspected[id]) {
        return '#B45309';
      }
      return '#94A3B8';
    }

    if (isCoaching) {
      var s1 = 'colleague-screen';
      var s2 = 'shame-reaction';
      var s3 = 'meldcultuur-poster';
      var s4 = 'ict-protocol';
      return (
        '<svg xmlns="' + SVG_NS + '" viewBox="0 0 800 390" class="scene-svg" role="img" aria-label="Werkplek scène collega coachen en meldcultuur">' +
        '<defs>' +
        '<linearGradient id="' + bgId + '" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F8FAFC"/>' +
        '<stop offset="100%" stop-color="#E2E8F0"/>' +
        '</linearGradient>' +
        '</defs>' +
        '<rect x="0" y="0" width="800" height="390" fill="url(#' + bgId + ')"/>' +
        '<rect x="0" y="268" width="800" height="122" fill="#CBD5E1"/>' +
        '<rect x="28" y="256" width="744" height="22" rx="4" fill="#94A3B8" stroke="#475569" stroke-width="2"/>' +
        /* 3: Wall poster Meldcultuur */
        '<g class="w1-svg-region" data-svg-target="' + s3 + '">' +
        '<rect x="46" y="34" width="214" height="148" rx="8" fill="#FFFFFF" stroke="' + pinStroke(s3) + '" stroke-width="2.5"/>' +
        '<rect x="46" y="34" width="214" height="32" rx="8" fill="#1B1918"/>' +
        '<rect x="46" y="61" width="214" height="5" fill="#ED1A3B"/>' +
        '<text x="153" y="55" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">MELDCULTUUR</text>' +
        '<path d="M153 78 L178 88 V106 C178 120 166 130 153 135 C140 130 128 120 128 106 V88 Z" fill="#DCFCE7" stroke="#15803D" stroke-width="2"/>' +
        '<text x="153" y="112" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="900" fill="#116631">1 / 5</text>' +
        '<text x="153" y="156" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="700" fill="#1B1918">Schaamte maakt plaats</text>' +
        '<text x="153" y="170" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#4A5A6B">voor snel melden!</text>' +
        '<circle cx="246" cy="48" r="14" fill="' + pinColor(s3) + '"/>' +
        '<text x="246" y="53" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">3</text>' +
        '</g>' +
        /* 1: Colleague laptop screen showing fake M365 */
        '<g class="w1-svg-region" data-svg-target="' + s1 + '">' +
        '<rect x="292" y="106" width="234" height="148" rx="10" fill="#1B1918" stroke="' + pinStroke(s1) + '" stroke-width="3"/>' +
        '<rect x="304" y="118" width="210" height="122" rx="4" fill="#FFFFFF"/>' +
        '<rect x="304" y="118" width="210" height="22" fill="#FEE2E2"/>' +
        '<text x="314" y="133" font-family="monospace" font-size="9.5" font-weight="700" fill="#991B1B">login-office-rocva.xyz</text>' +
        '<text x="409" y="160" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="#1B1918">M365 Inlog — Verzonden!</text>' +
        '<rect x="330" y="170" width="158" height="18" rx="3" fill="#F4F5F7" stroke="#B8C3D1" stroke-width="1"/>' +
        '<text x="338" y="182" font-family="monospace" font-size="9.5" fill="#4A5A6B">stagiair@rocva-stage...</text>' +
        '<rect x="330" y="194" width="158" height="18" rx="3" fill="#FEF1F3" stroke="#ED1A3B" stroke-width="1.2"/>' +
        '<text x="338" y="206" font-family="monospace" font-size="10" fill="#C8102E">••••••••••••••</text>' +
        '<rect x="366" y="218" width="86" height="16" rx="4" fill="#B91C1C"/>' +
        '<text x="409" y="229" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="700" fill="#FFFFFF">GELEKT!</text>' +
        '<rect x="272" y="254" width="274" height="10" rx="4" fill="#475569"/>' +
        '<circle cx="514" cy="118" r="14" fill="' + pinColor(s1) + '"/>' +
        '<text x="514" y="123" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">1</text>' +
        '</g>' +
        /* 2: Colleague & shame speech bubble */
        '<g class="w1-svg-region" data-svg-target="' + s2 + '">' +
        '<rect x="548" y="34" width="218" height="92" rx="12" fill="#FFFBEB" stroke="' + pinStroke(s2) + '" stroke-width="2.5"/>' +
        '<polygon points="592,126 608,126 594,144" fill="#FFFBEB" stroke="' + pinStroke(s2) + '" stroke-width="2"/>' +
        '<text x="564" y="60" font-family="sans-serif" font-size="11.5" font-weight="800" fill="#92400E">Collega (geschrokken):</text>' +
        '<text x="564" y="80" font-family="sans-serif" font-size="11" fill="#1B1918">"Ik klikte en vulde mijn</text>' +
        '<text x="564" y="96" font-family="sans-serif" font-size="11" fill="#1B1918">wachtwoord in... Zeg niets</text>' +
        '<text x="564" y="112" font-family="sans-serif" font-size="11" font-weight="700" fill="#B91C1C">tegen ICT alsjeblieft!"</text>' +
        '<circle cx="642" cy="176" r="24" fill="#475569"/>' +
        '<path d="M598 256 C598 218 686 218 686 256 Z" fill="#334155"/>' +
        '<circle cx="752" cy="48" r="14" fill="' + pinColor(s2) + '"/>' +
        '<text x="752" y="53" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">2</text>' +
        '</g>' +
        /* 4: ICT Protocol Desk Card */
        '<g class="w1-svg-region" data-svg-target="' + s4 + '">' +
        '<rect x="46" y="294" width="350" height="76" rx="8" fill="#1B1918" stroke="' + pinStroke(s4) + '" stroke-width="2.5"/>' +
        '<rect x="46" y="294" width="10" height="76" rx="4" fill="#15803D"/>' +
        '<text x="70" y="318" font-family="sans-serif" font-size="12" font-weight="800" fill="#6EE7B7">ICT INCIDENT-DESK PROTOCOL</text>' +
        '<text x="70" y="338" font-family="monospace" font-size="10" fill="#FFFFFF">1. Wachtwoord direct wijzigen</text>' +
        '<text x="70" y="355" font-family="monospace" font-size="9.5" fill="#C9D1DA">2. Sessies stoppen • 3. 2FA • 4. Samen melden</text>' +
        '<circle cx="382" cy="308" r="14" fill="' + pinColor(s4) + '"/>' +
        '<text x="382" y="313" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">4</text>' +
        '</g>' +
        '<rect x="406" y="302" width="360" height="60" rx="8" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.5"/>' +
        '<text x="424" y="326" font-family="sans-serif" font-size="12" font-weight="800" fill="#1B1918">OPDRACHT: INSPECTEER ALLE 4 PUNTEN</text>' +
        '<text x="424" y="346" font-family="sans-serif" font-size="11" fill="#4A5A6B">Klik op de knoppen onder de scène of op de genummerde plekken.</text>' +
        '</svg>'
      );
    }

    var r1 = 'tailgating';
    var r2 = 'usb-drop';
    var r3 = 'unlocked-screen';
    var r4 = 'ict-phone';
    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 800 390" class="scene-svg" role="img" aria-label="Receptie en personeelsingang social engineering scène">' +
      '<defs>' +
      '<linearGradient id="' + bgId + '" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="#F8FAFC"/>' +
      '<stop offset="100%" stop-color="#E2E8F0"/>' +
      '</linearGradient>' +
      '</defs>' +
      '<rect x="0" y="0" width="800" height="390" fill="url(#' + bgId + ')"/>' +
      '<rect x="0" y="280" width="800" height="110" fill="#CBD5E1"/>' +
      /* 1: Security glass door + tailgater */
      '<g class="w1-svg-region" data-svg-target="' + r1 + '">' +
      '<rect x="30" y="28" width="186" height="252" rx="6" fill="#DBEAFE" stroke="' + pinStroke(r1) + '" stroke-width="3"/>' +
      '<rect x="44" y="42" width="158" height="224" fill="#EFF6FF" stroke="#93C5FD" stroke-width="2"/>' +
      '<rect x="224" y="138" width="24" height="44" rx="4" fill="#1B1918"/>' +
      '<circle cx="236" cy="150" r="5" fill="#ED1A3B"/>' +
      '<rect x="230" y="162" width="12" height="12" rx="2" fill="#475569"/>' +
      '<circle cx="122" cy="108" r="22" fill="#334155"/>' +
      '<path d="M84 210 C84 146 160 146 160 210 V256 H84 Z" fill="#475569"/>' +
      '<rect x="132" y="198" width="44" height="30" rx="4" fill="#B45309" stroke="#1B1918" stroke-width="1.5"/>' +
      '<rect x="46" y="46" width="154" height="34" rx="6" fill="#FEE2E2" stroke="#B91C1C" stroke-width="1.5"/>' +
      '<text x="123" y="61" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="800" fill="#991B1B">GEEN BEZOEKERSPAS</text>' +
      '<text x="123" y="74" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#991B1B">"Laat me snel binnen!"</text>' +
      '<circle cx="204" cy="42" r="14" fill="' + pinColor(r1) + '"/>' +
      '<text x="204" y="47" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">1</text>' +
      '</g>' +
      /* Reception counter */
      '<rect x="274" y="218" width="496" height="72" rx="6" fill="#FFFFFF" stroke="#475569" stroke-width="2.5"/>' +
      '<rect x="274" y="218" width="496" height="14" fill="#1B1918"/>' +
      '<rect x="274" y="232" width="496" height="5" fill="#ED1A3B"/>' +
      /* 3: Unlocked PC monitor */
      '<g class="w1-svg-region" data-svg-target="' + r3 + '">' +
      '<rect x="304" y="92" width="204" height="114" rx="8" fill="#1B1918" stroke="' + pinStroke(r3) + '" stroke-width="3"/>' +
      '<rect x="314" y="102" width="184" height="90" rx="3" fill="#FFFFFF"/>' +
      '<rect x="314" y="102" width="184" height="20" fill="#FEF3C7"/>' +
      '<text x="322" y="116" font-family="sans-serif" font-size="9.5" font-weight="800" fill="#92400E">KLANTGEGEVENS (OPEN!)</text>' +
      '<line x1="324" y1="134" x2="482" y2="134" stroke="#4A5A6B" stroke-width="2"/>' +
      '<line x1="324" y1="148" x2="466" y2="148" stroke="#94A3B8" stroke-width="2"/>' +
      '<line x1="324" y1="162" x2="474" y2="162" stroke="#94A3B8" stroke-width="2"/>' +
      '<line x1="324" y1="176" x2="442" y2="176" stroke="#94A3B8" stroke-width="2"/>' +
      '<rect x="392" y="206" width="28" height="12" fill="#475569"/>' +
      '<circle cx="496" cy="102" r="14" fill="' + pinColor(r3) + '"/>' +
      '<text x="496" y="107" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">3</text>' +
      '</g>' +
      /* 2: Found red USB stick on reception desk */
      '<g class="w1-svg-region" data-svg-target="' + r2 + '">' +
      '<rect x="526" y="172" width="126" height="44" rx="8" fill="#FEF1F3" stroke="' + pinStroke(r2) + '" stroke-width="2"/>' +
      '<rect x="542" y="186" width="46" height="18" rx="4" fill="#ED1A3B" stroke="#1B1918" stroke-width="1.5"/>' +
      '<rect x="588" y="189" width="16" height="12" fill="#CBD5E1" stroke="#475569" stroke-width="1.2"/>' +
      '<text x="565" y="198" text-anchor="middle" font-family="monospace" font-size="8.5" font-weight="800" fill="#FFFFFF">USB</text>' +
      '<text x="534" y="182" font-family="sans-serif" font-size="9" font-weight="800" fill="#991B1B">Salarissen_2026</text>' +
      '<circle cx="640" cy="182" r="14" fill="' + pinColor(r2) + '"/>' +
      '<text x="640" y="187" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">2</text>' +
      '</g>' +
      /* 4: Wall ICT phone list */
      '<g class="w1-svg-region" data-svg-target="' + r4 + '">' +
      '<rect x="566" y="34" width="204" height="114" rx="8" fill="#FFFFFF" stroke="' + pinStroke(r4) + '" stroke-width="2.5"/>' +
      '<rect x="566" y="34" width="204" height="28" rx="8" fill="#15803D"/>' +
      '<text x="668" y="52" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="#FFFFFF">INTERNE ICT-LIJST</text>' +
      '<text x="580" y="80" font-family="monospace" font-size="10" font-weight="700" fill="#1B1918">ICT-Desk: toestel 404</text>' +
      '<text x="580" y="98" font-family="sans-serif" font-size="10" fill="#4A5A6B">Planning vandaag:</text>' +
      '<text x="580" y="116" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#15803D">GEEN externe monteur</text>' +
      '<text x="580" y="134" font-family="sans-serif" font-size="9.5" fill="#4A5A6B">Altijd bellen bij twijfel!</text>' +
      '<circle cx="756" cy="48" r="14" fill="' + pinColor(r4) + '"/>' +
      '<text x="756" y="53" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">4</text>' +
      '</g>' +
      '<rect x="30" y="310" width="740" height="58" rx="8" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.5"/>' +
      '<text x="50" y="334" font-family="sans-serif" font-size="12" font-weight="800" fill="#1B1918">RECEPTIE-SCÈNE: INSPECTEER ALLE 4 PUNTEN</text>' +
      '<text x="50" y="354" font-family="sans-serif" font-size="11" fill="#4A5A6B">Klik op de knoppen onder de tekening of direct op de genummerde plekken in de ruimte.</text>' +
      '</svg>'
    );
  }

  /* ------------------------------------------------------------------------
     Channel Stage Renderers (Email, SMS, QR-Scanner, Desk-Scene)
     ------------------------------------------------------------------------ */

  function renderHotspotButtonsStrip(task, cState, core, stripTitle) {
    var hotspots = task.hotspots || [];
    var html = '<div class="w1-hotspot-strip">';
    html += '<p class="w1-hotspot-strip__label">' + esc(stripTitle, core) + '</p>';
    html += '<div class="w1-hotspot-grid">';
    var i;
    for (i = 0; i < hotspots.length; i += 1) {
      var hs = hotspots[i];
      var isInsp = Boolean(cState.inspected[hs.id]);
      var isAct = cState.activeHotspotId === hs.id;
      var cls = 'inspectable-target w1-hotspot-btn' + (isInsp ? ' is-inspected' : '') + (isAct ? ' is-active' : '');
      html +=
        '<button type="button" class="' + cls + '" data-hotspot="' + esc(hs.id, core) + '" data-inspect="' + esc(hs.id, core) + '" aria-expanded="' + (isAct ? 'true' : 'false') + '">' +
        '<span class="w1-pin-num" aria-hidden="true">' + (isInsp ? '✓' : String(i + 1)) + '</span>' +
        '<span>' + esc(hs.label, core) + '</span>' +
        '</button>';
    }
    html += '</div></div>';
    return html;
  }

  function findHotspot(task, id) {
    var hotspots = task.hotspots || [];
    var i;
    for (i = 0; i < hotspots.length; i += 1) {
      if (hotspots[i].id === id) {
        return hotspots[i];
      }
    }
    return null;
  }

  function renderEmailChannel(task, cState, core, isN1) {
    var sd = task.sceneData || {};
    var svgLib = getSvgLib(core);
    var bannerSvg = '<div class="w1-svg-banner">' + buildEmailSceneSVG(task, cState, core) + '</div>';

    var senderHs = findHotspot(task, 'sender');
    var linkHs = findHotspot(task, 'link');
    var attachHs = findHotspot(task, 'attachment');
    var headersHs = findHotspot(task, 'headers');
    var ledgerHs = findHotspot(task, 'ledger');
    var channelHs = findHotspot(task, 'channel');

    var senderBtnCls = 'inspectable-target w1-inspect-inline' +
      (senderHs && cState.inspected.sender ? ' is-inspected' : '') +
      (cState.activeHotspotId === 'sender' ? ' is-active' : '');

    var mailHtml = bannerSvg;
    mailHtml += '<div class="w1-mail-header">';
    mailHtml += '<h3 class="w1-mail-subject">' + esc(sd.subject || task.title, core) + '</h3>';
    mailHtml += '<div class="w1-mail-meta-row">';
    mailHtml += '<span class="w1-mail-meta-key">Van:</span>';
    if (senderHs) {
      mailHtml +=
        '<button type="button" class="' + senderBtnCls + '" data-inspect="sender" aria-expanded="' + (cState.activeHotspotId === 'sender' ? 'true' : 'false') + '">' +
        uiIcon('search', 16, core) +
        '<span>' + esc(sd.fromDisplay || '', core) + ' &lt;' + esc(sd.fromEmail || '', core) + '&gt;</span>' +
        '</button>';
    } else {
      mailHtml += '<span class="w1-mail-meta-val">' + esc(sd.fromDisplay || '', core) + ' &lt;' + esc(sd.fromEmail || '', core) + '&gt;</span>';
    }
    mailHtml += '</div>';

    if (sd.replyTo) {
      mailHtml += '<div class="w1-mail-meta-row"><span class="w1-mail-meta-key">Reply-To:</span><span class="w1-mail-meta-val">' + esc(sd.replyTo, core) + '</span></div>';
    }
    mailHtml += '<div class="w1-mail-meta-row"><span class="w1-mail-meta-key">Aan:</span><span class="w1-mail-meta-val">' + esc(sd.to || 'student@rocva.nl', core) + '</span> <span class="w1-mail-meta-key">Datum:</span><span class="w1-mail-meta-val">' + esc(sd.date || 'Vandaag', core) + '</span></div>';
    mailHtml += '</div>';

    mailHtml += '<div class="w1-mail-body">';
    var paras = sd.bodyParagraphs || [];
    var p;
    for (p = 0; p < paras.length; p += 1) {
      mailHtml += '<p>' + esc(paras[p], core) + '</p>';
    }

    mailHtml += '<div class="w1-mail-inspect-row">';
    if (linkHs) {
      var linkCls = 'inspectable-target w1-inspect-inline' +
        (cState.inspected.link ? ' is-inspected' : '') +
        (cState.activeHotspotId === 'link' ? ' is-active' : '');
      var linkText = sd.linkLabel ? (linkHs.label + ': ' + sd.linkLabel) : linkHs.label;
      mailHtml +=
        '<button type="button" class="' + linkCls + '" data-inspect="link" aria-expanded="' + (cState.activeHotspotId === 'link' ? 'true' : 'false') + '">' +
        uiIcon('eye', 16, core) +
        '<span>' + esc(linkText, core) + '</span>' +
        '</button>';
    }

    if (attachHs) {
      var att = sd.attachment || null;
      var attCls = 'w1-attachment-btn' +
        (cState.inspected.attachment ? ' is-inspected' : '') +
        (cState.activeHotspotId === 'attachment' ? ' is-active' : '');
      var attLabel = att ? (att.name + ' (' + att.size + ')') : attachHs.label;
      mailHtml +=
        '<button type="button" class="' + attCls + '" data-inspect="attachment" aria-expanded="' + (cState.activeHotspotId === 'attachment' ? 'true' : 'false') + '">' +
        uiIcon('alert', 16, core) +
        '<span>' + esc(attLabel, core) + '</span>' +
        '</button>';
    }

    if (channelHs) {
      var chCls = 'inspectable-target w1-inspect-inline' +
        (cState.inspected.channel ? ' is-inspected' : '') +
        (cState.activeHotspotId === 'channel' ? ' is-active' : '');
      mailHtml +=
        '<button type="button" class="' + chCls + '" data-inspect="channel" aria-expanded="' + (cState.activeHotspotId === 'channel' ? 'true' : 'false') + '">' +
        uiIcon('search', 16, core) +
        '<span>' + esc(channelHs.label, core) + '</span>' +
        '</button>';
    }

    if (headersHs) {
      var hdCls = 'inspectable-target w1-inspect-inline' +
        (cState.inspected.headers ? ' is-inspected' : '') +
        (cState.activeHotspotId === 'headers' ? ' is-active' : '');
      mailHtml +=
        '<button type="button" class="' + hdCls + '" data-inspect="headers" aria-expanded="' + (cState.activeHotspotId === 'headers' ? 'true' : 'false') + '">' +
        uiIcon('network', 16, core) +
        '<span>' + esc(headersHs.label, core) + '</span>' +
        '</button>';
    }

    if (ledgerHs) {
      var ldCls = 'inspectable-target w1-inspect-inline' +
        (cState.inspected.ledger ? ' is-inspected' : '') +
        (cState.activeHotspotId === 'ledger' ? ' is-active' : '');
      mailHtml +=
        '<button type="button" class="' + ldCls + '" data-inspect="ledger" aria-expanded="' + (cState.activeHotspotId === 'ledger' ? 'true' : 'false') + '">' +
        uiIcon('idcard', 16, core) +
        '<span>' + esc(ledgerHs.label, core) + '</span>' +
        '</button>';
    }
    mailHtml += '</div>';
    mailHtml += '</div>';

    if (svgLib && typeof svgLib.wrapLaptopFrame === 'function') {
      return svgLib.wrapLaptopFrame({
        mode: 'email',
        title: sd.title || 'E-mailclient',
        url: sd.url || 'https://mail.rocva.nl/inbox',
        isHttps: sd.isHttps !== false,
        showSecurityWarning: Boolean(sd.showSecurityWarning),
        screenLabel: isN1 ? 'Simulatie laptop met e-mail' : 'Simulatie e-mailclient voor forensische inspectie',
        contentHtml: mailHtml
      });
    }
    return '<div class="panel-card">' + mailHtml + '</div>';
  }

  function renderSmsChannel(task, cState, core, isN1) {
    var sd = task.sceneData || {};
    var svgLib = getSvgLib(core);
    var smsSvg = '<div class="w1-svg-banner">' + buildSmsSceneSVG(task, cState, core) + '</div>';

    var bodyHtml = '<div class="w1-phone-content">';
    bodyHtml += smsSvg;
    bodyHtml += '<div class="w1-chat-bubble">';
    var lines = sd.messageLines || [];
    var i;
    for (i = 0; i < lines.length; i += 1) {
      bodyHtml += '<p>' + esc(lines[i], core) + '</p>';
    }
    bodyHtml += '</div>';

    bodyHtml += '<div class="w1-phone-inspect-stack">';
    var hotspots = task.hotspots || [];
    for (i = 0; i < hotspots.length; i += 1) {
      var hs = hotspots[i];
      var isInsp = Boolean(cState.inspected[hs.id]);
      var isAct = cState.activeHotspotId === hs.id;
      var cls = 'inspectable-target' + (isInsp ? ' is-inspected' : '') + (isAct ? ' is-active' : '');
      var displayTxt = hs.label;
      if (hs.id === 'link' && sd.linkLabel) {
        displayTxt = hs.label + ': ' + sd.linkLabel;
      } else if (hs.id === 'sender' && sd.senderDisplay) {
        displayTxt = hs.label + ': ' + sd.senderDisplay;
      }
      bodyHtml +=
        '<button type="button" class="' + cls + '" data-inspect="' + esc(hs.id, core) + '" aria-expanded="' + (isAct ? 'true' : 'false') + '">' +
        '<span class="w1-pin-num" aria-hidden="true">' + (isInsp ? '✓' : String(i + 1)) + '</span>' +
        '<span>' + esc(displayTxt, core) + '</span>' +
        '</button>';
    }
    bodyHtml += '</div></div>';

    if (svgLib && typeof svgLib.wrapSmartphoneFrame === 'function') {
      return svgLib.wrapSmartphoneFrame({
        carrier: sd.carrier || 'KPN 5G',
        time: sd.time || '14:22',
        battery: '86%',
        appTitle: sd.appTitle || 'Berichten',
        appSubtitle: sd.appSubtitle || sd.senderDisplay || '',
        appColor: sd.appColor || '#1B1918',
        screenLabel: isN1 ? 'Simulatie smartphone met bericht' : 'Simulatie smartphone SMS en WhatsApp inspectie',
        contentHtml: bodyHtml
      });
    }
    return '<div class="panel-card">' + bodyHtml + '</div>';
  }

  function renderQrScannerChannel(task, cState, core, isN1) {
    var stripTitle = isN1 ? 'Tik om de QR-sticker te checken:' : 'Inspecteer de fysieke QR-scène (tik of klik):';
    return (
      '<div class="w1-scene-svg-wrap">' +
      buildQrScannerSVG(task, cState, core) +
      renderHotspotButtonsStrip(task, cState, core, stripTitle) +
      '</div>'
    );
  }

  function renderDeskSceneChannel(task, cState, core) {
    var stripTitle = 'Inspecteer alle 4 punten in de werkomgeving:';
    return (
      '<div class="w1-scene-svg-wrap">' +
      buildDeskSceneSVG(task, cState, core) +
      renderHotspotButtonsStrip(task, cState, core, stripTitle) +
      '</div>'
    );
  }

  /* ------------------------------------------------------------------------
     Right-Column Workbench Panels (Forensic Lens, DTC Bingo, Action Router)
     ------------------------------------------------------------------------ */

  function renderForensicLens(task, cState, core, isN1) {
    var hotspots = task.hotspots || [];
    var inspectedCount = 0;
    var i;
    for (i = 0; i < hotspots.length; i += 1) {
      if (cState.inspected[hotspots[i].id]) {
        inspectedCount += 1;
      }
    }
    var allDone = hotspots.length > 0 && inspectedCount >= hotspots.length;
    var activeHs = cState.activeHotspotId ? findHotspot(task, cState.activeHotspotId) : null;
    var sd = task.sceneData || {};

    var html = '<section class="panel-card" data-forensic-lens aria-live="polite" aria-label="Forensische loep">';
    html += '<h3 class="w1-panel-title">';
    html += '<span class="w1-panel-title__left">' + uiIcon('search', 18, core) + '<span>' + (isN1 ? 'Stap 1: Check-Loep' : 'Stap 1: Forensische Loep') + '</span></span>';
    html += '<span class="w1-step-tag' + (allDone ? ' w1-step-tag--done' : '') + '">' + inspectedCount + ' / ' + hotspots.length + (isN1 ? ' gecheckt' : ' sporen') + '</span>';
    html += '</h3>';

    if (!activeHs) {
      html += '<div class="w1-lens-empty"><p>' +
        esc(isN1 ? 'Tik links op de blauwe knoppen. Dan zie je echte gegevens.' : 'Klik links op een afzender, link, bijlage, QR-code of werkplekpunt om de echte sporen te inspecteren.', core) +
        '</p></div>';
    } else {
      var v = verdictLabel(activeHs.verdict, isN1);
      html += '<div class="w1-lens-body">';
      html += '<div class="w1-lens-header">';
      html += '<h4 class="w1-lens-heading">' + esc(activeHs.lensTitle || activeHs.label, core) + '</h4>';
      html += '<span class="w1-verdict-pill w1-verdict-pill--' + v.cls + '">' + uiIcon(v.icon, 14, core) + '<span>' + esc(v.text, core) + '</span></span>';
      html += '</div>';
      html += '<div class="w1-lens-value">' + esc(activeHs.realValue || '', core) + '</div>';
      html += '<p class="w1-lens-analysis">' + esc(activeHs.analysis || '', core) + '</p>';

      /* Simulated Checkjelinkje / check.veiliginternetten.nl URL checker */
      if (activeHs.checkTool) {
        var ct = activeHs.checkTool;
        var ctRan = Boolean(cState.checkToolRan[activeHs.id]);
        html += '<div class="w1-checktool-wrap">';
        html += '<button type="button" class="btn btn-info w1-checktool-btn" data-action-checktool="' + esc(activeHs.id, core) + '">';
        html += uiIcon('shield', 16, core);
        html += '<span>' + esc(isN1 ? 'Check link op Checkjelinkje' : 'Controleer op check.veiliginternetten.nl / Checkjelinkje', core) + '</span>';
        html += '</button>';
        if (ctRan) {
          var ctCls = ct.status === 'ok' ? 'ok' : (ct.status === 'warn' ? 'warn' : 'danger');
          html += '<div class="w1-checktool-result w1-checktool-result--' + ctCls + '" data-checktool-output="' + esc(activeHs.id, core) + '">';
          html += '<div class="w1-checktool-title">' + uiIcon(ct.status === 'ok' ? 'check' : 'danger', 16, core) + '<span>' + esc(ct.domain, core) + '</span></div>';
          html += '<div>' + esc(ct.verdictText, core) + '</div>';
          html += '</div>';
        }
        html += '</div>';
      }

      /* N4 Technical SMTP Headers Inspector */
      if (activeHs.id === 'headers' && Array.isArray(sd.smtpHeaders) && sd.smtpHeaders.length > 0) {
        html += '<pre class="code-block w1-smtp-block" data-smtp-inspector>';
        var h;
        for (h = 0; h < sd.smtpHeaders.length; h += 1) {
          var row = sd.smtpHeaders[h];
          var tokCls = row.status === 'ok' ? 'code-token-ok' : (row.status === 'warn' ? 'code-token-warn' : 'code-token-fail');
          var badge = row.status === 'ok' ? '[OK] ' : (row.status === 'warn' ? '[LET OP] ' : '[AFGEWEZEN] ');
          html += '<span class="w1-smtp-line"><span class="code-token-key">' + esc(row.key, core) + ':</span> <span class="' + tokCls + '">' + badge + esc(row.value, core) + '</span></span>';
        }
        html += '</pre>';
      }

      /* N4 Internal IBAN Ledger Comparator */
      if (activeHs.id === 'ledger' && sd.ledger) {
        var lg = sd.ledger;
        html += '<div class="w1-ledger-box" data-iban-ledger>';
        html += '<p class="w1-ledger-title">' + esc(lg.title || 'Interne Administratie', core) + '</p>';
        html += '<div class="w1-ledger-grid">';
        html += '<div class="w1-ledger-col w1-ledger-col--known">';
        html += '<span class="w1-ledger-label">Bekend in administratie</span>';
        html += '<span>' + esc(lg.knownVendor, core) + '</span>';
        html += '<span class="w1-ledger-mono">IBAN: ' + esc(lg.knownIban, core) + '</span>';
        html += '<span class="w1-ledger-mono">Tel: ' + esc(lg.knownPhone, core) + '</span>';
        html += '</div>';
        html += '<div class="w1-ledger-col w1-ledger-col--mismatch">';
        html += '<span class="w1-ledger-label">Ontvangen op factuur</span>';
        html += '<span>Gewijzigd verzoek!</span>';
        html += '<span class="w1-ledger-mono">IBAN: ' + esc(lg.invoiceIban, core) + '</span>';
        html += '<span class="w1-ledger-mono">Tel: ' + esc(lg.invoicePhone, core) + '</span>';
        html += '</div>';
        html += '</div></div>';
      }

      html += '</div>';
    }

    html += '</section>';
    return html;
  }

  function renderBingoPanel(task, cState, cfg, core, curriculum) {
    var isN1 = cfg.level === 1;
    var flags = task.flags || [];
    var selectedCount = 0;
    var i;
    for (i = 0; i < flags.length; i += 1) {
      if (cState.selectedFlags[flags[i].id]) {
        selectedCount += 1;
      }
    }

    var html = '<section class="panel-card" data-bingo-board aria-label="Signalen en rode vlaggen">';
    html += '<h3 class="w1-panel-title">';
    html += '<span class="w1-panel-title__left">' + uiIcon('alert', 18, core) + '<span>' + (isN1 ? 'Stap 2: Kies rode vlaggen' : 'Stap 2: DTC Phishing Bingo (Signalen)') + '</span></span>';
    html += '<span class="w1-step-tag' + (selectedCount > 0 ? ' w1-step-tag--done' : '') + '">' + selectedCount + ' gekozen</span>';
    html += '</h3>';

    html += '<p class="w1-bingo-help">' +
      esc(isN1 ? 'Tik alle rode vlaggen aan. Klopt alles? Kies Geen rode vlaggen.' : 'Selecteer alle rode vlaggen die echt in deze casus voorkomen. Is het bericht legitiem? Kies dan "Geen rode vlaggen".', core) +
      '</p>';

    if (cfg.level >= 2) {
      var aiWarn = (curriculum && curriculum.redFlagsAiWarning) ||
        'Let op (NCSC): door AI staan er steeds minder spelfouten in nepmails. Een foutloos bericht is niet automatisch veilig!';
      html += '<div class="w1-ai-callout">';
      html += '<span class="w1-ai-callout__icon" aria-hidden="true">' + uiIcon('info', 16, core) + '</span>';
      html += '<span>' + esc(aiWarn, core) + '</span>';
      html += '</div>';
    }

    html += '<div class="w1-flag-grid">';
    for (i = 0; i < flags.length; i += 1) {
      var fl = flags[i];
      var pressed = Boolean(cState.selectedFlags[fl.id]);
      var extraCls = '';
      var suffix = '';
      if (cState.completed) {
        if (fl.correct && pressed) {
          extraCls = ' w1-flag-chip--correct';
          suffix = ' ✓';
        } else if (fl.correct && !pressed) {
          extraCls = ' w1-flag-chip--missed';
          suffix = ' (gemist)';
        } else if (!fl.correct && pressed) {
          extraCls = ' w1-flag-chip--false';
          suffix = ' ✗';
        }
      }
      html +=
        '<button type="button" class="chip w1-flag-chip' + extraCls + '" data-flag-id="' + esc(fl.id, core) + '" aria-pressed="' + (pressed ? 'true' : 'false') + '"' + (cState.completed ? ' disabled' : '') + '>' +
        esc(fl.label + suffix, core) +
        '</button>';
    }
    html += '</div>';
    html += '</section>';
    return html;
  }

  function renderActionRouter(task, cState, cfg, core, curriculum, nextIncompleteIdx) {
    var isN1 = cfg.level === 1;
    var actions = task.actions || [];
    var html = '<section class="panel-card" data-action-router aria-label="Kies jouw veilige actie">';
    html += '<h3 class="w1-panel-title">';
    html += '<span class="w1-panel-title__left">' + uiIcon('shield', 18, core) + '<span>' + (isN1 ? 'Stap 3: Kies jouw actie' : 'Stap 3: Actie-Router (Wat doe je?)') + '</span></span>';
    html += '<span class="w1-step-tag' + (cState.completed ? ' w1-step-tag--done' : '') + '">' + (cState.completed ? (cState.earnedPoints + '/20 pt') : 'Kies actie') + '</span>';
    html += '</h3>';

    html += '<p class="w1-action-help">' +
      esc(isN1 ? 'Kies nu de veilige actie.' : 'Voer de juiste praktijkactie uit op basis van jouw inspectie en gekozen signalen.', core) +
      '</p>';

    html += '<div class="w1-action-list">';
    var i;
    for (i = 0; i < actions.length; i += 1) {
      var act = actions[i];
      var isWrongTried = cState.wrongActions.indexOf(act.id) !== -1;
      var isChosenCorrect = cState.completed && act.correct;
      var btnCls = 'btn w1-action-btn ';
      var statusTxt = '';
      var disabledAttr = '';

      if (isChosenCorrect) {
        btnCls += 'btn-secondary w1-action-btn--correct';
        statusTxt = '✓ Veilig';
        disabledAttr = ' disabled';
      } else if (isWrongTried) {
        btnCls += 'btn-secondary w1-action-btn--wrong';
        statusTxt = '✗ Onveilig';
        disabledAttr = ' disabled';
      } else if (cState.completed) {
        btnCls += 'btn-secondary';
        disabledAttr = ' disabled';
      } else {
        btnCls += 'btn-secondary';
      }

      html +=
        '<button type="button" class="' + btnCls + '" data-action="' + esc(act.id, core) + '"' + disabledAttr + '>' +
        uiIcon(act.icon || 'shield', 18, core) +
        '<span>' + esc(act.label, core) + '</span>' +
        (statusTxt ? '<span class="w1-action-status">' + esc(statusTxt, core) + '</span>' : '') +
        '</button>';
    }
    html += '</div>';

    if (cState.completed) {
      html += renderDebriefCard(task, cState, cfg, core, curriculum, nextIncompleteIdx);
    }

    html += '</section>';
    return html;
  }

  function renderDebriefCard(task, cState, cfg, core, curriculum, nextIncompleteIdx) {
    var isN1 = cfg.level === 1;
    var bd = cState.breakdown || { inspect: 0, flags: 0, action: 0, total: 0 };
    var totalTasks = (cfg.tasks || []).length;
    var hasAiDistractor = false;
    var aiDistractorPicked = false;
    var i;
    var flags = task.flags || [];
    for (i = 0; i < flags.length; i += 1) {
      if (flags[i].isAiDistractor) {
        hasAiDistractor = true;
        if (cState.selectedFlags[flags[i].id]) {
          aiDistractorPicked = true;
        }
      }
    }

    var incidentObj = null;
    if (task.debrief && task.debrief.incidentId && curriculum && typeof curriculum.getIncidentsByIds === 'function') {
      var list = curriculum.getIncidentsByIds([task.debrief.incidentId]);
      if (list && list.length > 0) {
        incidentObj = list[0];
      }
    }

    var html = '<div class="w1-debrief-card" data-case-debrief>';
    html += '<div class="w1-debrief-header">';
    html += '<h4 class="w1-debrief-title">' + uiIcon('check', 18, core) + '<span>' + (isN1 ? 'Casus klaar!' : 'Casus afgerond — Beoordeling') + '</span></h4>';
    html += '<ul class="w1-score-breakdown">';
    html += '<li class="w1-score-pill">' + (isN1 ? 'Check: ' : 'Inspectie: ') + bd.inspect + '/4</li>';
    html += '<li class="w1-score-pill">' + (isN1 ? 'Vlaggen: ' : 'Bingo: ') + bd.flags + '/6</li>';
    html += '<li class="w1-score-pill">Actie: ' + bd.action + '/10</li>';
    html += '<li class="w1-score-pill">Totaal: ' + bd.total + '/20</li>';
    html += '</ul>';
    html += '</div>';

    if (task.debrief && task.debrief.summary) {
      html += '<p class="w1-debrief-summary">' + esc(task.debrief.summary, core) + '</p>';
    }

    if (hasAiDistractor) {
      html += '<div class="w1-debrief-flags">';
      if (aiDistractorPicked) {
        html += '<strong>Let op AI-afleider:</strong> Je koos "Taalfouten", maar deze tekst bevatte door generatieve AI 0 spelfouten (NCSC-waarschuwing). Foutloos Nederlands is nooit een garantie dat een bericht echt is!';
      } else {
        html += '<strong>Goed opgelet (NCSC AI-les):</strong> Je trapte niet in de afleider "Taalfouten". Generatieve AI schrijft foutloze phishingmails; domein-, header- en procescontrole geven de doorslag.';
      }
      html += '</div>';
    }

    if (incidentObj) {
      var lessonText = cfg.level <= 2
        ? (incidentObj.lessonSimpleNl || incidentObj.impact || '')
        : (incidentObj.lessonDetailedNl || incidentObj.impact || '');
      if (isN1) {
        html += '<div class="w1-incident-mini">';
        html += '<p class="w1-incident-mini__head">Echt gebeurd: ' + esc(incidentObj.title, core) + '</p>';
        html += '<p>' + esc(lessonText, core) + '</p>';
        html += '</div>';
      } else {
        html += '<div class="w1-incident-mini">';
        html += '<p class="w1-incident-mini__head">Echt incident: ' + esc(incidentObj.title, core) + ' (' + esc(incidentObj.dateLabel || '', core) + ')</p>';
        html += '<p>' + esc(lessonText, core) + '</p>';
        html += '</div>';
      }
    }

    html += '<div class="w1-debrief-next">';
    if (typeof nextIncompleteIdx === 'number' && nextIncompleteIdx !== -1) {
      html += '<button type="button" class="btn btn-primary" data-btn-next-case="' + nextIncompleteIdx + '">' +
        '<span>' + (isN1 ? 'Volgende casus →' : 'Volgende casus (' + (nextIncompleteIdx + 1) + ' / ' + totalTasks + ') →') + '</span>' +
        '</button>';
    } else {
      html += '<button type="button" class="btn btn-primary" data-btn-scroll-cert>' +
        '<span>' + (isN1 ? 'Bekijk score & certificaat ↓' : 'Bekijk eindresultaat & certificaat ↓') + '</span>' +
        '</button>';
    }
    html += '</div>';

    html += '</div>';
    return html;
  }

  /* ------------------------------------------------------------------------
     Exact 5 x 20 = 100 pts Scoring Math
     ------------------------------------------------------------------------ */

  function computeCaseScore(task, cState) {
    var hotspots = task.hotspots || [];
    var reqTotal = 0;
    var reqDone = 0;
    var i;
    for (i = 0; i < hotspots.length; i += 1) {
      if (hotspots[i].required !== false) {
        reqTotal += 1;
        if (cState.inspected[hotspots[i].id]) {
          reqDone += 1;
        }
      }
    }
    var inspectPts = 0;
    if (reqTotal === 0 || reqDone >= reqTotal) {
      inspectPts = 4;
    } else if (reqDone >= 1) {
      inspectPts = 2;
    }

    var flags = task.flags || [];
    var hits = 0;
    var missed = 0;
    var falsePos = 0;
    for (i = 0; i < flags.length; i += 1) {
      var isSel = Boolean(cState.selectedFlags[flags[i].id]);
      if (flags[i].correct && isSel) {
        hits += 1;
      } else if (flags[i].correct && !isSel) {
        missed += 1;
      } else if (!flags[i].correct && isSel) {
        falsePos += 1;
      }
    }
    var flagPts = 0;
    if (missed === 0 && falsePos === 0 && hits > 0) {
      flagPts = 6;
    } else if (hits >= 1 && (missed + falsePos) === 1) {
      flagPts = 3;
    }

    var wrongCount = cState.wrongActions.length;
    var actionPts = 0;
    if (wrongCount === 0) {
      actionPts = 10;
    } else if (wrongCount === 1) {
      actionPts = 6;
    } else if (wrongCount === 2) {
      actionPts = 2;
    }

    return {
      inspect: inspectPts,
      flags: flagPts,
      action: actionPts,
      total: inspectPts + flagPts + actionPts
    };
  }

  /* ------------------------------------------------------------------------
     Main Initializer: window.initWeekGame(cfg, core)
     ------------------------------------------------------------------------ */

  function initWeekGame(cfg, core) {
    var root = document.querySelector('[data-game-root]');
    var certPanel = document.querySelector('[data-certificate-panel]');
    if (!root || !cfg || !Array.isArray(cfg.tasks) || cfg.tasks.length === 0) {
      return;
    }

    var curriculum = (core && core.CurriculumData) || global.ROCVA_CURRICULUM || null;
    var tasks = cfg.tasks;
    var scaffolding = cfg.scaffolding || {};
    var hintsEnabled = Boolean(scaffolding.hintsEnabled);
    var initialHints = typeof scaffolding.maxHints === 'number' ? scaffolding.maxHints : (hintsEnabled ? 2 : 0);
    var isN1 = cfg.level === 1;

    var state = null;

    function createFreshCaseStates() {
      var list = [];
      var i;
      for (i = 0; i < tasks.length; i += 1) {
        list.push({
          inspected: {},
          checkToolRan: {},
          activeHotspotId: null,
          selectedFlags: {},
          wrongActions: [],
          completed: false,
          earnedPoints: 0,
          breakdown: null,
          hintRevealed: false
        });
      }
      return list;
    }

    function createFreshState() {
      return {
        currentIndex: 0,
        cases: createFreshCaseStates(),
        hintsRemaining: initialHints,
        finished: false,
        lastCaseSwitchTs: 0
      };
    }

    function countCompleted() {
      var n = 0;
      var i;
      for (i = 0; i < state.cases.length; i += 1) {
        if (state.cases[i].completed) {
          n += 1;
        }
      }
      return n;
    }

    function sumPoints() {
      var total = 0;
      var i;
      for (i = 0; i < state.cases.length; i += 1) {
        total += state.cases[i].earnedPoints;
      }
      var maxPts = tasks.length * 20;
      if (maxPts <= 0) {
        return 0;
      }
      return Math.max(0, Math.min(100, Math.round((total / maxPts) * 100)));
    }

    function findNextIncompleteIndex(fromIndex) {
      var i;
      for (i = fromIndex + 1; i < tasks.length; i += 1) {
        if (!state.cases[i].completed) {
          return i;
        }
      }
      for (i = 0; i < fromIndex; i += 1) {
        if (!state.cases[i].completed) {
          return i;
        }
      }
      return -1;
    }

    function setInitialBanner() {
      if (!core || !core.HUD) {
        return;
      }
      if (isN1) {
        core.HUD.setFeedback(
          'info',
          'Start met casus 1',
          'Tik op de blauwe knoppen. Check eerst, kies dan je actie.',
          'Basisregel 1: Eerst checken, dan klikken.'
        );
      } else {
        core.HUD.setFeedback(
          'info',
          'Klaar voor onderzoek (Casus 1 van ' + tasks.length + ')',
          'Inspecteer eerst de sporen in het bericht of de scène, tag de juiste rode vlaggen en kies daarna je veilige actie.',
          'Basisregel 1: Eerst checken, dan klikken.'
        );
      }
    }

    function escAttr(val) {
      return String(val).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
    }

    function captureActiveFocusSelector() {
      var active = document.activeElement;
      if (!active || active === document.body || !root.contains(active)) {
        return null;
      }
      var attrs = ['data-flag-id', 'data-inspect', 'data-action-checktool', 'data-case-index', 'data-action'];
      var j;
      for (j = 0; j < attrs.length; j += 1) {
        var attrVal = active.getAttribute(attrs[j]);
        if (attrVal !== null) {
          return '[' + attrs[j] + '="' + escAttr(attrVal) + '"]';
        }
      }
      if (active.hasAttribute('data-btn-hint')) {
        return '[data-btn-hint]';
      }
      if (active.hasAttribute('data-btn-next-case')) {
        return '[data-btn-next-case]';
      }
      if (active.hasAttribute('data-btn-scroll-cert')) {
        return '[data-btn-scroll-cert]';
      }
      if (active.hasAttribute('data-hint-box')) {
        return '[data-hint-box]';
      }
      return null;
    }

    function render(preferredFocusSelector) {
      var focusSelector = preferredFocusSelector || captureActiveFocusSelector();
      var idx = state.currentIndex;
      var task = tasks[idx];
      var cState = state.cases[idx];
      var chInfo = channelBadgeInfo(task.channel);
      var nextIncompleteIdx = findNextIncompleteIndex(idx);

      var html = '<div class="w1-shell">';

      /* Top Case Stepper + Optional Hint Button */
      html += '<div class="w1-topbar">';
      html += '<ol class="w1-stepper" aria-label="Casussen week 1">';
      var i;
      for (i = 0; i < tasks.length; i += 1) {
        var tItem = tasks[i];
        var csItem = state.cases[i];
        var stAttr = csItem.completed ? 'done' : (i === idx ? 'active' : 'idle');
        html += '<li>';
        html += '<button type="button" class="w1-step-btn" data-case-index="' + i + '" data-step-state="' + stAttr + '" data-step-current="' + (i === idx ? 'true' : 'false') + '" aria-current="' + (i === idx ? 'step' : 'false') + '">';
        html += '<span class="w1-step-num" aria-hidden="true">' + (csItem.completed ? '✓' : String(i + 1)) + '</span>';
        html += '<span>' + esc(tItem.shortLabel || ('Casus ' + (i + 1)), core) + '</span>';
        html += '</button>';
        html += '</li>';
      }
      html += '</ol>';

      if (hintsEnabled && task.hint) {
        var unlimited = initialHints >= 50;
        var hintDisabled = (!cState.hintRevealed && !unlimited && state.hintsRemaining <= 0);
        var hintLabel = isN1
          ? 'Hint nodig?'
          : (unlimited ? 'Toon hint' : 'Hint (' + state.hintsRemaining + ' over)');
        html += '<div class="w1-topbar-actions">';
        html += '<button type="button" class="btn btn-info" data-btn-hint aria-expanded="' + (cState.hintRevealed ? 'true' : 'false') + '"' + (hintDisabled ? ' disabled' : '') + '>';
        html += uiIcon('info', 16, core);
        html += '<span>' + esc(hintLabel, core) + '</span>';
        html += '</button>';
        html += '</div>';
      }
      html += '</div>';

      if (hintsEnabled && task.hint && cState.hintRevealed) {
        html += '<div class="w1-hint-box" data-hint-box role="status" tabindex="-1">';
        html += '<span class="w1-hint-box__icon" aria-hidden="true">' + uiIcon('info', 18, core) + '</span>';
        html += '<p><strong>Hint:</strong> ' + esc(task.hint, core) + '</p>';
        html += '</div>';
      }

      /* Main 2-Column Practical Investigation Workspace */
      html += '<div class="scene-workspace">';

      /* Left Column: Mission Brief + Multi-Channel Interactive Scene */
      html += '<div class="scene-stage">';
      html += '<div class="w1-brief-card">';
      html += '<div class="w1-brief-meta">';
      html += '<span class="w1-channel-pill">' + uiIcon(chInfo.icon, 14, core) + '<span>' + esc(chInfo.label, core) + '</span></span>';
      html += '<span class="w1-case-counter">Casus ' + (idx + 1) + ' van ' + tasks.length + '</span>';
      html += '</div>';
      html += '<h2 class="w1-brief-title">' + esc(task.title, core) + '</h2>';
      html += '<p class="w1-brief-text">' + esc(task.brief, core) + '</p>';
      html += '</div>';

      if (task.channel === 'sms') {
        html += renderSmsChannel(task, cState, core, isN1);
      } else if (task.channel === 'qr-scanner') {
        html += renderQrScannerChannel(task, cState, core, isN1);
      } else if (task.channel === 'desk-scene') {
        html += renderDeskSceneChannel(task, cState, core);
      } else {
        html += renderEmailChannel(task, cState, core, isN1);
      }
      html += '</div>';

      /* Right Column: Forensic Magnifier, DTC Bingo & Action Router */
      html += '<div class="scene-panel">';
      html += renderForensicLens(task, cState, core, isN1);
      html += renderBingoPanel(task, cState, cfg, core, curriculum);
      html += renderActionRouter(task, cState, cfg, core, curriculum, nextIncompleteIdx);
      html += '</div>';

      html += '</div>'; /* .scene-workspace */
      html += '</div>'; /* .w1-shell */

      root.innerHTML = html;

      if (focusSelector) {
        var focusTarget = root.querySelector(focusSelector);
        if (!focusTarget || focusTarget.disabled) {
          focusTarget = root.querySelector('[data-hint-box], [data-inspect]:not(:disabled), [data-action]:not(:disabled), [data-case-index="' + idx + '"]');
        }
        if (focusTarget && typeof focusTarget.focus === 'function') {
          try {
            focusTarget.focus({ preventScroll: true });
          } catch (_focusErr) {
            focusTarget.focus();
          }
        }
      }
    }

    function handleInspect(hotspotId) {
      var task = tasks[state.currentIndex];
      var cState = state.cases[state.currentIndex];
      var hs = findHotspot(task, hotspotId);
      if (!hs) {
        return;
      }
      cState.inspected[hotspotId] = true;
      cState.activeHotspotId = hotspotId;
      if (core && core.SoundFX) {
        core.SoundFX.play('inspect');
      }
      if (core && core.HUD) {
        var fKind = hs.verdict === 'danger' ? 'warning' : (hs.verdict === 'ok' ? 'info' : 'info');
        core.HUD.setFeedback(
          fKind,
          hs.lensTitle || hs.label,
          hs.analysis || '',
          hs.verdict === 'danger' ? 'Basisregel 1: Eerst checken, dan klikken.' : ''
        );
      }
      render();
    }

    function handleCheckTool(hotspotId) {
      var task = tasks[state.currentIndex];
      var cState = state.cases[state.currentIndex];
      var hs = findHotspot(task, hotspotId);
      if (!hs || !hs.checkTool) {
        return;
      }
      cState.inspected[hotspotId] = true;
      cState.activeHotspotId = hotspotId;
      cState.checkToolRan[hotspotId] = true;
      if (core && core.SoundFX) {
        core.SoundFX.play(hs.checkTool.status === 'ok' ? 'inspect' : 'alert');
      }
      if (core && core.HUD) {
        core.HUD.setFeedback(
          hs.checkTool.status === 'ok' ? 'success' : 'warning',
          'URL-Check: ' + hs.checkTool.domain,
          hs.checkTool.verdictText,
          'Tool: check.veiliginternetten.nl / Checkjelinkje'
        );
      }
      render();
    }

    function handleToggleFlag(flagId) {
      var task = tasks[state.currentIndex];
      var cState = state.cases[state.currentIndex];
      if (cState.completed) {
        return;
      }
      var nextVal = !cState.selectedFlags[flagId];
      if (flagId === 'flag-none' && nextVal) {
        cState.selectedFlags = { 'flag-none': true };
      } else if (flagId !== 'flag-none' && nextVal) {
        delete cState.selectedFlags['flag-none'];
        cState.selectedFlags[flagId] = true;
      } else {
        delete cState.selectedFlags[flagId];
      }
      if (core && core.SoundFX) {
        core.SoundFX.play('click');
      }
      if (core && core.HUD) {
        var picked = Object.keys(cState.selectedFlags).length;
        core.HUD.setFeedback(
          'neutral',
          isN1 ? 'Vlag aangepast' : 'Signaal bijgewerkt',
          isN1
            ? ('Je koos nu ' + picked + (picked === 1 ? ' vlag.' : ' vlaggen.') + ' Kies daarna je actie.')
            : ('Je hebt nu ' + picked + ' signaal/signalen geselecteerd in de DTC Phishing Bingo.'),
          ''
        );
      }
      render();
    }

    function handleAction(actionId) {
      var task = tasks[state.currentIndex];
      var cState = state.cases[state.currentIndex];
      if (cState.completed) {
        return;
      }
      var act = null;
      var i;
      for (i = 0; i < (task.actions || []).length; i += 1) {
        if (task.actions[i].id === actionId) {
          act = task.actions[i];
          break;
        }
      }
      if (!act) {
        return;
      }

      if (!act.correct) {
        if (cState.wrongActions.indexOf(act.id) === -1) {
          cState.wrongActions.push(act.id);
        }
        if (core && core.HUD) {
          core.HUD.incrementErrors();
          core.HUD.setFeedback('danger', act.feedbackTitle || 'Niet veilig!', act.feedback || '', act.ruleRef || '');
        }
        if (core && core.SoundFX) {
          core.SoundFX.play('error');
        }
        render('[data-action]:not(:disabled)');
        return;
      }

      /* Correct action: grade all 3 steps and update HUD */
      var breakdown = computeCaseScore(task, cState);
      cState.completed = true;
      cState.earnedPoints = breakdown.total;
      cState.breakdown = breakdown;
      var nextIdx = findNextIncompleteIndex(state.currentIndex);

      var doneCount = countCompleted();
      var totalScore = sumPoints();

      if (core && core.HUD) {
        core.HUD.setProgress(doneCount, tasks.length);
        core.HUD.setScore(totalScore);
        core.HUD.setFeedback(
          'success',
          (act.feedbackTitle || 'Goed gedaan!') + ' (+' + breakdown.total + '/20 pt)',
          act.feedback || '',
          act.ruleRef || 'Basisregel 1: Eerst checken, dan klikken.'
        );
      }
      if (core && core.SoundFX) {
        core.SoundFX.play('success');
      }

      render(nextIdx !== -1 ? '[data-btn-next-case]' : '[data-btn-scroll-cert]');

      /* Automatically trigger Certificate panel when final case is completed */
      if (doneCount === tasks.length && !state.finished) {
        state.finished = true;
        if (certPanel && core && core.Certificate) {
          core.Certificate.show(certPanel, {
            level: cfg.level,
            week: cfg.week,
            gameTitle: cfg.gameTitle,
            weekTitle: cfg.weekTitle,
            levelName: cfg.levelName,
            score: totalScore,
            passThreshold: cfg.passThreshold || 80,
            onRetry: function () { resetGame(true); }
          });
        }
      }
    }

    function handleHint() {
      var task = tasks[state.currentIndex];
      var cState = state.cases[state.currentIndex];
      if (!hintsEnabled || !task.hint) {
        return;
      }
      var unlimited = initialHints >= 50;
      if (!cState.hintRevealed) {
        if (!unlimited && state.hintsRemaining <= 0) {
          return;
        }
        cState.hintRevealed = true;
        if (!unlimited) {
          state.hintsRemaining = Math.max(0, state.hintsRemaining - 1);
        }
      }
      if (core && core.SoundFX) {
        core.SoundFX.play('click');
      }
      if (core && core.HUD) {
        core.HUD.setFeedback('info', 'Hint', task.hint, '');
      }
      render((!unlimited && state.hintsRemaining <= 0) ? '[data-hint-box]' : null);
    }

    function switchToCase(newIndex) {
      if (newIndex < 0 || newIndex >= tasks.length) {
        return;
      }
      state.currentIndex = newIndex;
      state.lastCaseSwitchTs = Date.now();
      if (core && core.SoundFX) {
        core.SoundFX.play('click');
      }
      var t = tasks[newIndex];
      if (core && core.HUD) {
        core.HUD.setFeedback(
          'info',
          'Casus ' + (newIndex + 1) + ': ' + t.title,
          t.brief,
          ''
        );
      }
      render('[data-case-index="' + newIndex + '"]');
    }

    function resetGame(forceFocusFirstCase) {
      var focusWasInCert = (forceFocusFirstCase === true) || Boolean(certPanel && document.activeElement && certPanel.contains(document.activeElement));
      state = createFreshState();
      if (core && core.HUD) {
        core.HUD.setProgress(0, tasks.length);
        core.HUD.setScore(0);
        core.HUD.resetErrors();
      }
      if (certPanel) {
        if (core && core.Certificate && typeof core.Certificate.hide === 'function') {
          core.Certificate.hide(certPanel);
        }
        certPanel.hidden = true;
        certPanel.style.display = '';
      }
      render(focusWasInCert ? '[data-case-index="0"]' : null);
      setInitialBanner();
    }

    /* Delegated click handler on [data-game-root] (guarded against duplicate re-init listeners) */
    if (root.__w1ClickHandler) {
      root.removeEventListener('click', root.__w1ClickHandler);
    }
    var clickHandler = function (ev) {
      var target = ev.target;
      if (!target || typeof target.closest !== 'function') {
        return;
      }

      var isCaseSwitchDblBleed =
        ev.detail > 1 &&
        state.lastCaseSwitchTs > 0 &&
        (Date.now() - state.lastCaseSwitchTs) < 400;

      var checkBtn = target.closest('[data-action-checktool]');
      if (checkBtn) {
        if (isCaseSwitchDblBleed) {
          return;
        }
        if (ev.detail <= 1) {
          state.lastCaseSwitchTs = 0;
        }
        handleCheckTool(checkBtn.getAttribute('data-action-checktool'));
        return;
      }

      var inspectBtn = target.closest('[data-inspect]');
      if (inspectBtn) {
        if (isCaseSwitchDblBleed) {
          return;
        }
        if (ev.detail <= 1) {
          state.lastCaseSwitchTs = 0;
        }
        handleInspect(inspectBtn.getAttribute('data-inspect'));
        return;
      }

      var svgTarget = target.closest('[data-svg-target]');
      if (svgTarget) {
        if (isCaseSwitchDblBleed) {
          return;
        }
        if (ev.detail <= 1) {
          state.lastCaseSwitchTs = 0;
        }
        handleInspect(svgTarget.getAttribute('data-svg-target'));
        return;
      }

      var flagBtn = target.closest('[data-flag-id]');
      if (flagBtn && !flagBtn.disabled) {
        if (isCaseSwitchDblBleed) {
          return;
        }
        if (ev.detail <= 1) {
          state.lastCaseSwitchTs = 0;
        }
        handleToggleFlag(flagBtn.getAttribute('data-flag-id'));
        return;
      }

      var actBtn = target.closest('[data-action]');
      if (actBtn && !actBtn.disabled) {
        if (isCaseSwitchDblBleed) {
          return;
        }
        if (ev.detail <= 1) {
          state.lastCaseSwitchTs = 0;
        }
        handleAction(actBtn.getAttribute('data-action'));
        return;
      }

      var nextBtn = target.closest('[data-btn-next-case]');
      if (nextBtn) {
        var nextIdx = parseInt(nextBtn.getAttribute('data-btn-next-case'), 10);
        if (!isNaN(nextIdx)) {
          switchToCase(nextIdx);
        }
        return;
      }

      var scrollCertBtn = target.closest('[data-btn-scroll-cert]');
      if (scrollCertBtn && certPanel) {
        certPanel.scrollIntoView({ behavior: 'auto', block: 'start' });
        var certFocus = certPanel.querySelector('[data-student-name-input], [data-btn-retry], button:not(:disabled), input:not(:disabled)');
        if (certFocus && typeof certFocus.focus === 'function') {
          try {
            certFocus.focus({ preventScroll: true });
          } catch (_certFocusErr) {
            certFocus.focus();
          }
        }
        return;
      }

      var stepBtn = target.closest('[data-case-index]');
      if (stepBtn) {
        var idx = parseInt(stepBtn.getAttribute('data-case-index'), 10);
        if (!isNaN(idx)) {
          switchToCase(idx);
        }
        return;
      }

      var hintBtn = target.closest('[data-btn-hint]');
      if (hintBtn && !hintBtn.disabled) {
        handleHint();
      }
    };
    root.__w1ClickHandler = clickHandler;
    root.addEventListener('click', clickHandler);

    if (core && core.HUD && typeof core.HUD.onReset === 'function') {
      core.HUD.onReset(function () { resetGame(false); });
    }

    state = createFreshState();
    if (core && core.HUD) {
      core.HUD.setProgress(0, tasks.length);
      core.HUD.setScore(0);
      if (typeof core.HUD.resetErrors === 'function') {
        core.HUD.resetErrors();
      }
    }
    render();
    setInitialBanner();
  }

  global.initWeekGame = initWeekGame;
})(window);
