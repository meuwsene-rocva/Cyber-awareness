/* ============================================================================
   Week 5: Cyber Response Desk, Welzijn & Praktijkexamen (N1-N4)
   Interactive multi-station exam engine with inline SVG scenes, live HiDPI
   <canvas> 2D telemetry, 8-stappenplan sequencer, 13-meldpunten router
   (incl. trauma-informed sextortion care), AVG redaction workbench,
   spookfactuur IBAN audit, BPV escalation, meldcultuur coaching, and
   AVG 72-uur AP datalek-triage.
   ============================================================================ */
(function () {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var w5SvgUid = 0;

  function w5SvgId(prefix) {
    w5SvgUid += 1;
    return 'w5-' + prefix + '-' + w5SvgUid;
  }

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

  function icon(name, size) {
    if (window.ROCvASVG && typeof window.ROCvASVG.icon === 'function') {
      return window.ROCvASVG.icon(name, { size: size || 18 });
    }
    return '';
  }

  function statusIcon(kind, size) {
    if (window.ROCvASVG && typeof window.ROCvASVG.getStatusIcon === 'function') {
      return window.ROCvASVG.getStatusIcon(kind, { size: size || 18 });
    }
    return '';
  }

  function prefersReducedMotion() {
    try {
      return Boolean(
        window.matchMedia &&
          window.matchMedia('(prefers-reduced-motion: reduce)').matches
      );
    } catch (_e) {
      return false;
    }
  }

  function computeUnitScore(weight, wrongAttempts) {
    if (wrongAttempts <= 0) return weight;
    if (wrongAttempts === 1) return weight * 0.65;
    if (wrongAttempts === 2) return weight * 0.35;
    return weight * 0.2;
  }

  function arraysMatchAsSets(selectedArr, expectedArr) {
    if (selectedArr.length !== expectedArr.length) return false;
    var map = Object.create(null);
    for (var i = 0; i < expectedArr.length; i++) {
      map[expectedArr[i]] = true;
    }
    for (var j = 0; j < selectedArr.length; j++) {
      if (!map[selectedArr[j]]) return false;
    }
    return true;
  }

  function formatIbanChunks(ibanText) {
    var parts = String(ibanText || '').trim().split(/\s+/);
    var html = '<span class="w5-iban-group">';
    for (var i = 0; i < parts.length; i++) {
      html += '<span class="w5-iban-chunk">' + esc(parts[i]) + '</span>';
    }
    html += '</span>';
    return html;
  }

  /* --------------------------------------------------------------------------
     Custom Inline SVG Artwork Builders (ROC van Amsterdam Palette)
     -------------------------------------------------------------------------- */
  function buildStepIconSVG(stepId) {
    var inner = '';
    if (stepId === 'step-1-stop') {
      inner =
        '<polygon points="8,2 16,2 22,8 22,16 16,22 8,22 2,16 2,8" fill="#FEF1F3" stroke="#C8102E" stroke-width="1.8"/>' +
        '<line x1="8" y1="12" x2="16" y2="12" stroke="#C8102E" stroke-width="2.2" stroke-linecap="round"/>';
    } else if (stepId === 'step-2-bewijs') {
      inner =
        '<rect x="3" y="6" width="18" height="13" rx="2.5" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="1.7"/>' +
        '<circle cx="12" cy="12.5" r="3.2" fill="none" stroke="#1D4ED8" stroke-width="1.7"/>' +
        '<path d="M8 6L9.5 3.5H14.5L16 6" fill="none" stroke="#1D4ED8" stroke-width="1.5"/>';
    } else if (stepId === 'step-3-bank') {
      inner =
        '<polygon points="12,3 21,8 3,8" fill="#EAECEF" stroke="#1B1918" stroke-width="1.6"/>' +
        '<line x1="6" y1="8" x2="6" y2="17" stroke="#1B1918" stroke-width="1.8"/>' +
        '<line x1="12" y1="8" x2="12" y2="17" stroke="#1B1918" stroke-width="1.8"/>' +
        '<line x1="18" y1="8" x2="18" y2="17" stroke="#1B1918" stroke-width="1.8"/>' +
        '<line x1="3" y1="19.5" x2="21" y2="19.5" stroke="#1B1918" stroke-width="2"/>';
    } else if (stepId === 'step-4-accounts') {
      inner =
        '<path d="M12 2.5L19.5 5.5V11.5C19.5 16 16.3 19.6 12 21.5C7.7 19.6 4.5 16 4.5 11.5V5.5Z" fill="#FEF1F3" stroke="#C8102E" stroke-width="1.7"/>' +
        '<rect x="9" y="11" width="6" height="5" rx="1" fill="#C8102E"/>' +
        '<path d="M10 11V9.5A2 2 0 0 1 14 9.5V11" fill="none" stroke="#C8102E" stroke-width="1.6"/>';
    } else if (stepId === 'step-5-fraudehelpdesk') {
      inner =
        '<path d="M4 10H8L16 5.5V18.5L8 14H4Z" fill="#FEF3C7" stroke="#B45309" stroke-width="1.7" stroke-linejoin="round"/>' +
        '<path d="M18.5 9C19.8 10.5 19.8 13.5 18.5 15" fill="none" stroke="#B45309" stroke-width="1.7" stroke-linecap="round"/>';
    } else if (stepId === 'step-6-politie') {
      inner =
        '<path d="M12 2.5L19.5 5.5V12C19.5 16.4 16.3 19.8 12 21.5C7.7 19.8 4.5 16.4 4.5 12V5.5Z" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.7"/>' +
        '<polygon points="12,7 13.4,10.2 16.8,10.5 14.2,12.7 15,16 12,14.2 9,16 9.8,12.7 7.2,10.5 10.6,10.2" fill="#1D4ED8"/>';
    } else if (stepId === 'step-7-extra-meldingen') {
      inner =
        '<circle cx="12" cy="5.5" r="2.8" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.6"/>' +
        '<circle cx="5.5" cy="17.5" r="2.8" fill="#DCFCE7" stroke="#15803D" stroke-width="1.6"/>' +
        '<circle cx="18.5" cy="17.5" r="2.8" fill="#FEF3C7" stroke="#B45309" stroke-width="1.6"/>' +
        '<line x1="10.6" y1="8" x2="6.9" y2="15" stroke="#4A5A6B" stroke-width="1.5"/>' +
        '<line x1="13.4" y1="8" x2="17.1" y2="15" stroke="#4A5A6B" stroke-width="1.5"/>';
    } else {
      inner =
        '<path d="M4 5.5H20V15.5H10.5L6 19.5V15.5H4Z" fill="#DCFCE7" stroke="#15803D" stroke-width="1.7" stroke-linejoin="round"/>' +
        '<line x1="8" y1="9.5" x2="16" y2="9.5" stroke="#15803D" stroke-width="1.7" stroke-linecap="round"/>' +
        '<line x1="8" y1="12.5" x2="13.5" y2="12.5" stroke="#15803D" stroke-width="1.7" stroke-linecap="round"/>';
    }
    return (
      '<svg xmlns="' + SVG_NS + '" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">' +
      inner +
      '</svg>'
    );
  }

  function buildAgencyBadgeSVG(agencyId) {
    var bg = '#EAECEF';
    var fg = '#1B1918';
    var shape = '';
    if (agencyId === 'noodnummer-112') {
      bg = '#FEE2E2';
      fg = '#B91C1C';
      shape =
        '<rect x="13.5" y="7" width="5" height="18" rx="1.2" fill="' + fg + '"/>' +
        '<rect x="7" y="13.5" width="18" height="5" rx="1.2" fill="' + fg + '"/>';
    } else if (agencyId === 'eigen-bank') {
      bg = '#EAECEF';
      fg = '#1B1918';
      shape =
        '<polygon points="16,6 25,11 7,11" fill="' + fg + '"/>' +
        '<rect x="9" y="13" width="2.4" height="8" fill="' + fg + '"/>' +
        '<rect x="14.8" y="13" width="2.4" height="8" fill="' + fg + '"/>' +
        '<rect x="20.6" y="13" width="2.4" height="8" fill="' + fg + '"/>' +
        '<rect x="7" y="22.5" width="18" height="2.4" rx="1" fill="' + fg + '"/>';
    } else if (agencyId === 'fraudehelpdesk') {
      bg = '#FEF3C7';
      fg = '#B45309';
      shape =
        '<polygon points="16,6.5 26,24 6,24" fill="none" stroke="' + fg + '" stroke-width="2.2" stroke-linejoin="round"/>' +
        '<line x1="16" y1="12.5" x2="16" y2="18.2" stroke="' + fg + '" stroke-width="2.3" stroke-linecap="round"/>' +
        '<circle cx="16" cy="21.3" r="1.4" fill="' + fg + '"/>';
    } else if (agencyId === 'politie') {
      bg = '#DBEAFE';
      fg = '#1D4ED8';
      shape =
        '<path d="M16 5.5L24.5 9V16C24.5 21.2 20.8 25 16 26.8C11.2 25 7.5 21.2 7.5 16V9Z" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<polygon points="16,10.5 17.5,14 21.2,14.3 18.4,16.8 19.3,20.4 16,18.4 12.7,20.4 13.6,16.8 10.8,14.3 14.5,14" fill="' + fg + '"/>';
    } else if (agencyId === 'cmi') {
      bg = '#DBEAFE';
      fg = '#1E40AF';
      shape =
        '<rect x="6" y="9" width="20" height="14" rx="2.5" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<circle cx="11.5" cy="15.5" r="2.3" fill="' + fg + '"/>' +
        '<line x1="16" y1="13.5" x2="23" y2="13.5" stroke="' + fg + '" stroke-width="2" stroke-linecap="round"/>' +
        '<line x1="16" y1="17.5" x2="21.5" y2="17.5" stroke="' + fg + '" stroke-width="2" stroke-linecap="round"/>';
    } else if (agencyId === 'helpwanted') {
      bg = '#EFF6FF';
      fg = '#1D4ED8';
      shape =
        '<path d="M16 5.5L24.5 9V16C24.5 21 20.8 24.8 16 26.5C11.2 24.8 7.5 21 7.5 16V9Z" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<path d="M16 20.5C16 20.5 11.2 17.4 11.2 14.2C11.2 12.6 12.5 11.5 14 11.5C15 11.5 15.6 12 16 12.8C16.4 12 17 11.5 18 11.5C19.5 11.5 20.8 12.6 20.8 14.2C20.8 17.4 16 20.5 16 20.5Z" fill="' + fg + '"/>';
    } else if (agencyId === 'meldknop') {
      bg = '#DBEAFE';
      fg = '#1D4ED8';
      shape =
        '<circle cx="16" cy="16" r="9.5" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<path d="M12.5 16H19.5M16.5 12.5L20 16L16.5 19.5" fill="none" stroke="' + fg + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>';
    } else if (agencyId === 'slachtofferhulp') {
      bg = '#DCFCE7';
      fg = '#15803D';
      shape =
        '<path d="M7.5 19.5C9.5 15.5 12.5 14 16 14C19.5 14 22.5 15.5 24.5 19.5" fill="none" stroke="' + fg + '" stroke-width="2.2" stroke-linecap="round"/>' +
        '<circle cx="12.5" cy="10.5" r="2.6" fill="' + fg + '"/>' +
        '<circle cx="19.5" cy="10.5" r="2.6" fill="' + fg + '"/>' +
        '<path d="M10.5 23.5H21.5" stroke="' + fg + '" stroke-width="2" stroke-linecap="round"/>';
    } else if (agencyId === 'changeyourgame') {
      bg = '#DCFCE7';
      fg = '#15803D';
      shape =
        '<polyline points="11.5,11 7.5,16 11.5,21" fill="none" stroke="' + fg + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<polyline points="20.5,11 24.5,16 20.5,21" fill="none" stroke="' + fg + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<line x1="17.5" y1="9.5" x2="14.5" y2="22.5" stroke="' + fg + '" stroke-width="2" stroke-linecap="round"/>';
    } else if (agencyId === 'autoriteit-persoonsgegevens') {
      bg = '#FEF1F3';
      fg = '#C8102E';
      shape =
        '<circle cx="16" cy="16" r="9.5" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<polyline points="16,10.5 16,16.5 20.5,18.5" fill="none" stroke="' + fg + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>';
    } else if (agencyId === 'nomoreransom') {
      bg = '#DCFCE7';
      fg = '#15803D';
      shape =
        '<rect x="9" y="15" width="14" height="10" rx="2" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<path d="M12 15V11.5A4 4 0 0 1 19.6 10" fill="none" stroke="' + fg + '" stroke-width="2" stroke-linecap="round"/>' +
        '<circle cx="16" cy="20" r="1.6" fill="' + fg + '"/>';
    } else {
      bg = '#F4F5F7';
      fg = '#2B3440';
      shape =
        '<circle cx="14.5" cy="14.5" r="6.5" fill="none" stroke="' + fg + '" stroke-width="2"/>' +
        '<line x1="19.5" y1="19.5" x2="24.5" y2="24.5" stroke="' + fg + '" stroke-width="2.3" stroke-linecap="round"/>' +
        '<polyline points="11.8,14.6 13.8,16.6 17.5,12.8" fill="none" stroke="#15803D" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>';
    }
    return (
      '<svg class="w5-agency-badge" xmlns="' + SVG_NS + '" viewBox="0 0 32 32" width="32" height="32" aria-hidden="true" focusable="false">' +
      '<rect x="1" y="1" width="30" height="30" rx="8" fill="' + bg + '" stroke="' + fg + '" stroke-width="1.2" opacity="0.95"/>' +
      shape +
      '</svg>'
    );
  }

  function buildCrisisDeskHeaderSVG(stationSummaries, levelNum, doneCount, totalCount) {
    var gradId = w5SvgId('desk-wall');
    var s1Done = stationSummaries.length > 0 && stationSummaries[0].done;
    var s2Done = stationSummaries.length > 1 && stationSummaries[1].done;
    var s3Done = stationSummaries.length > 2 && stationSummaries[2].done;

    var stepBlocks = '';
    for (var i = 0; i < 8; i++) {
      var bx = 226 + (i % 4) * 27;
      var by = i < 4 ? 46 : 69;
      var fill = s1Done ? '#15803D' : (i < 4 ? '#FEF1F3' : '#DBEAFE');
      var stroke = s1Done ? '#116631' : (i < 4 ? '#C8102E' : '#1D4ED8');
      var textCol = s1Done ? '#FFFFFF' : '#1B1918';
      stepBlocks +=
        '<rect x="' + bx + '" y="' + by + '" width="22" height="17" rx="3" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1"/>' +
        '<text x="' + (bx + 11) + '" y="' + (by + 12) + '" text-anchor="middle" fill="' + textCol + '" font-family="system-ui,sans-serif" font-size="9" font-weight="700">' + (i + 1) + '</text>';
    }

    var ledCount = stationSummaries.length;
    var ledSpan = ledCount > 0 ? Math.min(78, Math.floor(340 / ledCount)) : 78;
    var ledsSvg = '';
    for (var j = 0; j < ledCount; j++) {
      var st = stationSummaries[j];
      var lx = 26 + j * ledSpan;
      var dotFill = st.done ? '#15803D' : (st.active ? '#ED1A3B' : '#768394');
      var halo = st.active && !st.done
        ? '<circle cx="' + (lx + 9) + '" cy="137" r="7.5" fill="#F5B8C2"/>'
        : '';
      ledsSvg +=
        '<rect x="' + lx + '" y="126" width="' + (ledSpan - 6) + '" height="22" rx="11" fill="#F4F5F7" stroke="#DCE2EA" stroke-width="1"/>' +
        halo +
        '<circle cx="' + (lx + 9) + '" cy="137" r="4.2" fill="' + dotFill + '"/>' +
        '<text x="' + (lx + 18) + '" y="140.5" fill="#1B1918" font-family="system-ui,sans-serif" font-size="8.5" font-weight="700">ST ' + (j + 1) + '</text>';
    }

    var q1Fill = s2Done ? '#DCFCE7' : '#FEE2E2';
    var q1Col = s2Done ? '#116631' : '#B91C1C';
    var q1Lbl = s2Done ? 'OPGELOST' : 'SPOED 112';
    var q2Fill = s2Done ? '#DCFCE7' : '#DBEAFE';
    var q2Col = s2Done ? '#116631' : '#1E40AF';
    var q2Lbl = s2Done ? 'GEROUTEERD' : 'ZORGROUTE';
    var q3Fill = s3Done ? '#DCFCE7' : '#FEF3C7';
    var q3Col = s3Done ? '#116631' : '#92400E';
    var q3Lbl = s3Done ? 'AVG OK' : 'AVG CHECK';

    var aria =
      'ROC van Amsterdam Cyber Response Desk Niveau ' +
      levelNum +
      ': ' +
      doneCount +
      ' van ' +
      totalCount +
      ' stations afgerond';

    return (
      '<svg class="w5-desk-svg" xmlns="' + SVG_NS + '" viewBox="0 0 420 156" width="420" height="156" role="img" aria-label="' + esc(aria) + '">' +
      '<defs>' +
      '<linearGradient id="' + gradId + '" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="#F8FAFC"/>' +
      '<stop offset="100%" stop-color="#EAECEF"/>' +
      '</linearGradient>' +
      '</defs>' +
      '<rect x="0" y="0" width="420" height="118" fill="url(#' + gradId + ')"/>' +
      '<rect x="0" y="118" width="420" height="38" fill="#FFFFFF"/>' +
      '<line x1="0" y1="118" x2="420" y2="118" stroke="#B8C3D1" stroke-width="2"/>' +
      /* Left Monitor */
      '<rect x="20" y="14" width="180" height="92" rx="6" fill="#1B1918"/>' +
      '<rect x="26" y="20" width="168" height="78" rx="3" fill="#FFFFFF"/>' +
      '<rect x="26" y="20" width="168" height="15" fill="#1B1918"/>' +
      '<rect x="26" y="20" width="4" height="15" fill="#ED1A3B"/>' +
      '<text x="35" y="30.5" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="8.5" font-weight="700">MELDKAMER NL • N' + esc(levelNum) + '</text>' +
      '<rect x="33" y="41" width="154" height="14" rx="3" fill="#F4F5F7"/>' +
      '<text x="38" y="51" fill="#2B3440" font-family="system-ui,sans-serif" font-size="8" font-weight="600">Ticket #1 • 13 Meldpunten</text>' +
      '<rect x="134" y="43" width="50" height="10" rx="5" fill="' + q1Fill + '"/>' +
      '<text x="159" y="50.5" text-anchor="middle" fill="' + q1Col + '" font-family="system-ui,sans-serif" font-size="6.8" font-weight="800">' + q1Lbl + '</text>' +
      '<rect x="33" y="59" width="154" height="14" rx="3" fill="#F4F5F7"/>' +
      '<text x="38" y="69" fill="#2B3440" font-family="system-ui,sans-serif" font-size="8" font-weight="600">Welzijn • Helpwanted</text>' +
      '<rect x="134" y="61" width="50" height="10" rx="5" fill="' + q2Fill + '"/>' +
      '<text x="159" y="68.5" text-anchor="middle" fill="' + q2Col + '" font-family="system-ui,sans-serif" font-size="6.8" font-weight="800">' + q2Lbl + '</text>' +
      '<rect x="33" y="77" width="154" height="14" rx="3" fill="#F4F5F7"/>' +
      '<text x="38" y="87" fill="#2B3440" font-family="system-ui,sans-serif" font-size="8" font-weight="600">AVG &amp; Factuur Audit</text>' +
      '<rect x="134" y="79" width="50" height="10" rx="5" fill="' + q3Fill + '"/>' +
      '<text x="159" y="86.5" text-anchor="middle" fill="' + q3Col + '" font-family="system-ui,sans-serif" font-size="6.8" font-weight="800">' + q3Lbl + '</text>' +
      '<rect x="98" y="106" width="24" height="9" fill="#2B3440"/>' +
      '<rect x="82" y="114" width="56" height="4" rx="2" fill="#4A5A6B"/>' +
      /* Right Monitor */
      '<rect x="212" y="14" width="134" height="92" rx="6" fill="#1B1918"/>' +
      '<rect x="218" y="20" width="122" height="78" rx="3" fill="#FFFFFF"/>' +
      '<rect x="218" y="20" width="122" height="15" fill="#2B3440"/>' +
      '<text x="225" y="30.5" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="8.2" font-weight="700">8-STAPPENPLAN</text>' +
      stepBlocks +
      '<rect x="267" y="106" width="24" height="9" fill="#2B3440"/>' +
      '<rect x="251" y="114" width="56" height="4" rx="2" fill="#4A5A6B"/>' +
      /* Operator Headset on Stand */
      '<path d="M366 64C366 49 398 49 398 64" fill="none" stroke="#2B3440" stroke-width="3.2" stroke-linecap="round"/>' +
      '<rect x="360" y="61" width="9" height="18" rx="4" fill="#1B1918"/>' +
      '<rect x="395" y="61" width="9" height="18" rx="4" fill="#1B1918"/>' +
      '<circle cx="364.5" cy="70" r="2.2" fill="#ED1A3B"/>' +
      '<circle cx="399.5" cy="70" r="2.2" fill="#ED1A3B"/>' +
      '<path d="M366 77C368 86 376 88 383 87" fill="none" stroke="#4A5A6B" stroke-width="2" stroke-linecap="round"/>' +
      '<line x1="382" y1="53" x2="382" y2="114" stroke="#4A5A6B" stroke-width="2.5"/>' +
      '<rect x="364" y="113" width="36" height="5" rx="2.5" fill="#2B3440"/>' +
      /* Station Status LEDs */
      ledsSvg +
      '</svg>'
    );
  }

  function buildTicketMastheadSVG(ticket) {
    var isCare = ticket.tone === 'care';
    var isUrgent = ticket.tone === 'urgent';
    var bg = isCare ? '#EFF6FF' : '#1B1918';
    var border = isCare ? '#1D4ED8' : (isUrgent ? '#ED1A3B' : '#2B3440');
    var titleFill = isCare ? '#1E40AF' : '#FFFFFF';
    var subFill = isCare ? '#2B3440' : '#C9D1DA';
    var pillBg = isCare ? '#1D4ED8' : (isUrgent ? '#C8102E' : '#2B3440');
    var pillStroke = isCare ? '#1E40AF' : (isUrgent ? '#FF6B81' : '#596775');
    return (
      '<svg class="w5-ticket-masthead" xmlns="' + SVG_NS + '" viewBox="0 0 460 56" width="460" height="56" role="img" aria-label="Ticket ' + esc(ticket.code) + ': ' + esc(ticket.statusLabel) + '">' +
      '<rect x="1" y="1" width="458" height="54" rx="8" fill="' + bg + '" stroke="' + border + '" stroke-width="2"/>' +
      '<rect x="1" y="1" width="7" height="54" rx="3" fill="' + border + '"/>' +
      '<text x="20" y="23" fill="' + titleFill + '" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11.5" font-weight="700">TICKET #' + esc(ticket.code) + '</text>' +
      '<text x="20" y="41" fill="' + subFill + '" font-family="system-ui,sans-serif" font-size="12" font-weight="600">' + esc(ticket.category) + '</text>' +
      '<rect x="310" y="14" width="136" height="28" rx="14" fill="' + pillBg + '" stroke="' + pillStroke + '" stroke-width="1"/>' +
      '<text x="378" y="32" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="10.5" font-weight="800">' + esc(ticket.statusLabel) + '</text>' +
      '</svg>'
    );
  }

  function buildDocHeaderSVG(docMeta, redactedCount, totalCount) {
    return (
      '<svg class="w5-doc-header-svg" xmlns="' + SVG_NS + '" viewBox="0 0 600 54" width="600" height="54" role="img" aria-label="AVG document ' + esc(docMeta.docId) + ': ' + redactedCount + ' van ' + totalCount + ' velden afgeschermd">' +
      '<rect x="1" y="1" width="598" height="52" rx="6" fill="#1B1918"/>' +
      '<rect x="1" y="1" width="6" height="52" fill="#ED1A3B"/>' +
      '<text x="18" y="22" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="13" font-weight="800">' + esc(docMeta.title) + '</text>' +
      '<text x="18" y="40" fill="#C9D1DA" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10.5" font-weight="600">DOSSIER: ' + esc(docMeta.docId) + ' • ' + esc(docMeta.contextBadge || 'AVG') + '</text>' +
      '<rect x="432" y="12" width="154" height="30" rx="15" fill="#292624" stroke="#768394" stroke-width="1"/>' +
      '<text x="509" y="31" text-anchor="middle" fill="#FFFFFF" font-family="system-ui,sans-serif" font-size="11" font-weight="700">' + redactedCount + ' / ' + totalCount + ' afgeschermd</text>' +
      '</svg>'
    );
  }

  function buildInvoiceHeaderSVG(invoice, stampState) {
    var stampBg = '#FFFBEB';
    var stampCol = '#B45309';
    var stampText = 'TE CONTROLEREN';
    if (stampState === 'blocked') {
      stampBg = '#FEE2E2';
      stampCol = '#B91C1C';
      stampText = 'GEBLOKKEERD — NEP';
    } else if (stampState === 'inspected') {
      stampBg = '#FEF3C7';
      stampCol = '#92400E';
      stampText = 'VERDACHT GEMELD';
    }
    return (
      '<svg class="w5-invoice-header-svg" xmlns="' + SVG_NS + '" viewBox="0 0 540 76" width="540" height="76" role="img" aria-label="Factuur ' + esc(invoice.invoiceNo) + ', status ' + esc(stampText) + '">' +
      '<rect x="1" y="1" width="538" height="74" rx="6" fill="#F8FAFC" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<rect x="1" y="1" width="538" height="6" fill="#1B1918"/>' +
      '<text x="18" y="30" fill="#1B1918" font-family="system-ui,sans-serif" font-size="15" font-weight="800">' + esc(invoice.vendor) + '</text>' +
      '<text x="18" y="49" fill="#4A5A6B" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11" font-weight="700">' + esc(invoice.invoiceNo) + '  •  Datum: ' + esc(invoice.date) + '</text>' +
      '<text x="18" y="66" fill="#C8102E" font-family="system-ui,sans-serif" font-size="12.5" font-weight="800">Totaalbedrag: ' + esc(invoice.amount) + '</text>' +
      '<g transform="rotate(-6 440 42)">' +
      '<rect x="352" y="21" width="174" height="40" rx="5" fill="' + stampBg + '" stroke="' + stampCol + '" stroke-width="2.2"/>' +
      '<rect x="356" y="25" width="166" height="32" rx="3" fill="none" stroke="' + stampCol + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      '<text x="439" y="45" text-anchor="middle" fill="' + stampCol + '" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11" font-weight="800">' + esc(stampText) + '</text>' +
      '</g>' +
      '</svg>'
    );
  }

  function buildApDeadlineGaugeSVG(hoursElapsed, activeToggleCount, isSolved, expectsAp) {
    var arcLen = 389.56;
    var ratio = Math.max(0.08, Math.min(1, hoursElapsed / 72));
    var dashOffset = (arcLen * (1 - ratio)).toFixed(1);
    var isApAlert = activeToggleCount >= 2;
    var strokeColor = isSolved
      ? '#15803D'
      : (isApAlert ? '#B91C1C' : (activeToggleCount === 1 ? '#B45309' : '#1D4ED8'));
    var statusText = isSolved
      ? (expectsAp ? 'AP-MELDING BEVESTIGD' : 'INTERN REGISTER OK')
      : (isApAlert ? 'AP-MELDING (<72U)' : (activeToggleCount === 1 ? 'TOETS RISICO' : 'INTERN LOGGEN'));
    var pillBg = isSolved
      ? '#DCFCE7'
      : (isApAlert ? '#FEE2E2' : (activeToggleCount === 1 ? '#FEF3C7' : '#DBEAFE'));
    var pillFg = isSolved
      ? '#116631'
      : (isApAlert ? '#991B1B' : (activeToggleCount === 1 ? '#92400E' : '#1E40AF'));

    return (
      '<svg class="w5-ap-gauge-svg" xmlns="' + SVG_NS + '" viewBox="0 0 320 176" width="320" height="176" role="img" aria-label="AVG 72-uur AP deadline meter: ' + hoursElapsed + ' uur verstreken, status ' + esc(statusText) + '">' +
      '<path d="M 36 144 A 124 124 0 0 1 284 144" fill="none" stroke="#EAECEF" stroke-width="18" stroke-linecap="round"/>' +
      '<path d="M 36 144 A 124 124 0 0 1 284 144" fill="none" stroke="' + strokeColor + '" stroke-width="18" stroke-linecap="round" stroke-dasharray="' + arcLen + '" stroke-dashoffset="' + dashOffset + '"/>' +
      '<text x="26" y="166" fill="#4A5A6B" font-family="ui-monospace,monospace" font-size="11" font-weight="700">0u</text>' +
      '<text x="86" y="42" fill="#4A5A6B" font-family="ui-monospace,monospace" font-size="11" font-weight="700">24u</text>' +
      '<text x="216" y="42" fill="#4A5A6B" font-family="ui-monospace,monospace" font-size="11" font-weight="700">48u</text>' +
      '<text x="272" y="166" fill="#C8102E" font-family="ui-monospace,monospace" font-size="11" font-weight="800">72u AP</text>' +
      '<text x="160" y="102" text-anchor="middle" fill="#1B1918" font-family="system-ui,sans-serif" font-size="24" font-weight="800">' + esc(hoursElapsed) + 'u / 72u</text>' +
      '<rect x="74" y="114" width="172" height="26" rx="13" fill="' + pillBg + '" stroke="' + pillFg + '" stroke-width="1"/>' +
      '<text x="160" y="131" text-anchor="middle" fill="' + pillFg + '" font-family="system-ui,sans-serif" font-size="10.5" font-weight="800">' + esc(statusText) + '</text>' +
      '</svg>'
    );
  }

  /* --------------------------------------------------------------------------
     Live HiDPI <canvas> 2D Crisis Readiness & Incident Telemetry Monitor
     -------------------------------------------------------------------------- */
  function createTelemetryMonitor(canvasEl) {
    var LOGICAL_W = 460;
    var LOGICAL_H = 156;
    var rafId = null;
    var destroyed = false;
    var currentScore = 0;
    var targetScore = 0;
    var pulseStrength = 0;
    var pulsePhase = 0;
    var pulseTone = 'init';
    var stationsSnapshot = [];

    function getCtx() {
      if (!canvasEl || typeof canvasEl.getContext !== 'function') return null;
      var dpr = Math.min(2, window.devicePixelRatio || 1);
      var targetW = Math.round(LOGICAL_W * dpr);
      var targetH = Math.round(LOGICAL_H * dpr);
      if (canvasEl.width !== targetW || canvasEl.height !== targetH) {
        canvasEl.width = targetW;
        canvasEl.height = targetH;
      }
      var ctx = canvasEl.getContext('2d');
      if (ctx && typeof ctx.setTransform === 'function') {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
      return ctx;
    }

    function drawFrame() {
      var ctx = getCtx();
      if (!ctx) return;

      /* Card background & subtle editorial grid */
      ctx.clearRect(0, 0, LOGICAL_W, LOGICAL_H);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

      ctx.strokeStyle = '#F0F2F5';
      ctx.lineWidth = 1;
      for (var gx = 160; gx < LOGICAL_W; gx += 36) {
        ctx.beginPath();
        ctx.moveTo(gx, 8);
        ctx.lineTo(gx, 108);
        ctx.stroke();
      }

      /* Left Zone: 270-degree Containment Arc */
      var cx = 78;
      var cy = 80;
      var r = 48;
      var startAngle = Math.PI * 0.75;
      var sweep = Math.PI * 1.5;

      ctx.beginPath();
      ctx.arc(cx, cy, r, startAngle, startAngle + sweep, false);
      ctx.strokeStyle = '#EAECEF';
      ctx.lineWidth = 11;
      ctx.lineCap = 'round';
      ctx.stroke();

      var pct = Math.max(0, Math.min(100, currentScore));
      var arcColor = pct >= 80 ? '#15803D' : (pct >= 50 ? '#B45309' : '#B91C1C');
      if (pct > 0) {
        ctx.beginPath();
        ctx.arc(cx, cy, r, startAngle, startAngle + sweep * (pct / 100), false);
        ctx.strokeStyle = arcColor;
        ctx.lineWidth = 11;
        ctx.lineCap = 'round';
        ctx.stroke();
      }

      /* Fixed 80% Exam Pass Tick Mark in ROCvA Red */
      var passAngle = startAngle + sweep * 0.8;
      var tx1 = cx + Math.cos(passAngle) * (r - 9);
      var ty1 = cy + Math.sin(passAngle) * (r - 9);
      var tx2 = cx + Math.cos(passAngle) * (r + 9);
      var ty2 = cy + Math.sin(passAngle) * (r + 9);
      ctx.beginPath();
      ctx.moveTo(tx1, ty1);
      ctx.lineTo(tx2, ty2);
      ctx.strokeStyle = '#ED1A3B';
      ctx.lineWidth = 2.6;
      ctx.lineCap = 'round';
      ctx.stroke();

      /* Center Readout */
      ctx.fillStyle = '#1B1918';
      ctx.font = '800 22px system-ui, -apple-system, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(Math.round(pct) + '%', cx, cy - 4);

      ctx.fillStyle = pct >= 80 ? '#116631' : '#4A5A6B';
      ctx.font = '700 9.5px system-ui, -apple-system, sans-serif';
      ctx.fillText(pct >= 80 ? 'GESLAAGD' : 'DOEL >=80%', cx, cy + 16);

      /* Top-Right Zone: Per-Station Progress Bars */
      var count = stationsSnapshot.length || 1;
      var pitch = count <= 4 ? 22 : (count === 5 ? 18 : 15.5);
      var y0 = count <= 4 ? 18 : (count === 5 ? 14 : 11);
      var barH = count <= 4 ? 8 : 6.5;

      for (var i = 0; i < stationsSnapshot.length; i++) {
        var st = stationsSnapshot[i];
        var ry = y0 + i * pitch;
        ctx.fillStyle = '#2B3440';
        ctx.font = (count >= 6 ? '700 10px' : '700 11px') + ' system-ui, -apple-system, sans-serif';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        ctx.fillText(st.label, 162, ry + barH / 2);

        var trackX = 290;
        var trackW = 112;
        ctx.fillStyle = '#EAECEF';
        ctx.fillRect(trackX, ry, trackW, barH);

        var stRatio = st.total > 0 ? Math.max(0, Math.min(1, st.doneUnits / st.total)) : 0;
        if (stRatio > 0) {
          ctx.fillStyle = st.done ? '#15803D' : '#1D4ED8';
          ctx.fillRect(trackX, ry, Math.round(trackW * stRatio), barH);
        }

        ctx.fillStyle = st.done ? '#116631' : '#1B1918';
        ctx.font = '700 10.5px ui-monospace, Consolas, monospace';
        ctx.textAlign = 'right';
        ctx.fillText(st.doneUnits + '/' + st.total, 444, ry + barH / 2);
      }

      /* Bottom-Right Zone: Telemetry Pulse Waveform */
      var wx = 162;
      var wy = 114;
      var ww = 282;
      var wh = 32;
      ctx.fillStyle = '#F4F5F7';
      ctx.strokeStyle = '#DCE2EA';
      ctx.lineWidth = 1;
      ctx.fillRect(wx, wy, ww, wh);
      ctx.strokeRect(wx, wy, ww, wh);

      var midY = wy + wh / 2;
      ctx.beginPath();
      ctx.moveTo(wx + 4, midY);
      ctx.lineTo(wx + ww - 4, midY);
      ctx.strokeStyle = '#DCE2EA';
      ctx.lineWidth = 1;
      ctx.stroke();

      var waveColor = '#C8102E';
      if (pct >= 80 || pulseTone === 'success') waveColor = '#15803D';
      else if (pulseTone === 'care' || pulseTone === 'inspect') waveColor = '#1D4ED8';
      else if (pulseTone === 'error') waveColor = '#B45309';

      ctx.beginPath();
      var amp = 3.5 + pulseStrength * 7.5;
      for (var px = 0; px <= ww - 12; px += 4) {
        var norm = px / (ww - 12);
        var env = Math.sin(norm * Math.PI);
        var waveY;
        if (pulseTone === 'error') {
          waveY = midY - Math.sin(norm * 20 + pulsePhase) * amp * env;
        } else {
          var spike = Math.exp(-Math.pow((norm - 0.5) * 6, 2)) * (amp * 1.15);
          waveY = midY - Math.sin(norm * 14 + pulsePhase) * (amp * 0.45) * env - spike * Math.cos(pulsePhase * 0.6);
        }
        if (px === 0) ctx.moveTo(wx + 6 + px, waveY);
        else ctx.lineTo(wx + 6 + px, waveY);
      }
      ctx.strokeStyle = waveColor;
      ctx.lineWidth = 1.9;
      ctx.stroke();
    }

    function stopRaf() {
      if (rafId !== null && typeof window.cancelAnimationFrame === 'function') {
        window.cancelAnimationFrame(rafId);
      }
      rafId = null;
    }

    function update(snapshot, eventKind) {
      if (destroyed) return;
      targetScore = snapshot.scorePct || 0;
      stationsSnapshot = snapshot.stations || [];
      pulseTone = eventKind || 'init';

      if (prefersReducedMotion() || typeof window.requestAnimationFrame !== 'function') {
        stopRaf();
        currentScore = targetScore;
        pulseStrength = 0.25;
        pulsePhase = 0.6;
        drawFrame();
        return;
      }

      stopRaf();
      var startScore = currentScore;
      var startTs = null;
      var duration = 620;
      pulseStrength = eventKind === 'init' ? 0.25 : 1.0;

      function step(ts) {
        if (destroyed) return;
        if (prefersReducedMotion()) {
          currentScore = targetScore;
          pulseStrength = 0.25;
          drawFrame();
          rafId = null;
          return;
        }
        if (startTs === null) startTs = ts;
        var t = Math.min(1, (ts - startTs) / duration);
        var eased = 1 - Math.pow(1 - t, 3);
        currentScore = startScore + (targetScore - startScore) * eased;
        pulseStrength = Math.max(0.22, 1 - t * 0.78);
        pulsePhase += 0.24;
        drawFrame();
        if (t < 1) {
          rafId = window.requestAnimationFrame(step);
        } else {
          rafId = null;
        }
      }
      rafId = window.requestAnimationFrame(step);
    }

    function destroy() {
      destroyed = true;
      stopRaf();
    }

    return {
      update: update,
      destroy: destroy
    };
  }

  /* --------------------------------------------------------------------------
     Explanation Drawer Week 5 Reference Pack (Idempotent Append)
     -------------------------------------------------------------------------- */
  function appendWeek5ReferencePack(cfg, curriculum) {
    var drawer = document.querySelector('[data-explanation-drawer]');
    if (!drawer || !curriculum || drawer.querySelector('[data-w5-ref-pack]')) {
      return;
    }

    var isN1 = cfg.level === 1;
    var steps = Array.isArray(curriculum.incidentSteps) ? curriculum.incidentSteps : [];
    var meldpunten = Array.isArray(curriculum.meldpunten) ? curriculum.meldpunten : [];
    var tools = Array.isArray(curriculum.supportingTools) ? curriculum.supportingTools : [];
    var care = curriculum.careGuidelines || {};

    var stepsHtml = '';
    for (var i = 0; i < steps.length; i++) {
      var st = steps[i];
      var desc = isN1 && st.simpleNl ? st.simpleNl : st.action;
      var phaseLabel = st.phase === 'schade-stoppen'
        ? 'Schade stoppen'
        : (st.phase === 'melden' ? 'Melden' : 'Herstel');
      stepsHtml +=
        '<li class="w5-ref-step">' +
        '<strong>' + esc(st.step) + '. ' + esc(st.title) + ' (' + esc(phaseLabel) + ')</strong>' +
        '<span>' + esc(desc) + '</span>' +
        '</li>';
    }

    var agenciesHtml = '';
    var combined = meldpunten.concat(tools);
    for (var j = 0; j < combined.length; j++) {
      var ag = combined[j];
      var contactBits = '';
      if (ag.phone) contactBits += '<code>' + esc(ag.phone) + '</code>';
      if (ag.domain) contactBits += '<code>' + esc(ag.domain) + '</code>';
      agenciesHtml +=
        '<div class="w5-ref-agency">' +
        '<strong>' + esc(ag.name) + '</strong>' +
        (contactBits ? '<div>' + contactBits + '</div>' : '') +
        '<div>' + esc(ag.situatie || ag.description || '') + '</div>' +
        '</div>';
    }

    var sextortionMsg =
      (care.sextortion && care.sextortion.coreMessage) ||
      'Niemand mag jou afpersen met echte of met AI gemaakte beelden (deepnudes).';
    sextortionMsg = sextortionMsg.replace(/^Het is (?:niet|nooit) jouw schuld\.\s*/i, '');
    var meldcultuurMsg =
      (care.meldcultuur && care.meldcultuur.coreMessage) ||
      'Schaam je niet: oplichting overkomt heel veel mensen. Op school en stage maakt schaamte plaats voor een open meldcultuur.';

    var section = document.createElement('section');
    section.className = 'w5-ref-pack';
    section.setAttribute('data-w5-ref-pack', 'true');
    section.innerHTML =
      '<div class="w5-ref-section">' +
      '  <h3>Het Vaste 8-Stappenplan bij Cyberincidenten</h3>' +
      '  <p><strong>' + esc(curriculum.incidentPrinciple || 'Volgorde is belangrijk: eerst de schade stoppen, daarna melden.') + '</strong></p>' +
      '  <ol class="w5-ref-steps">' + stepsHtml + '</ol>' +
      '</div>' +
      '<div class="w5-ref-section">' +
      '  <h3>Alle 13 Officiële Nederlandse Meldpunten &amp; 6 Ondersteunende Tools</h3>' +
      '  <div class="w5-ref-grid">' + agenciesHtml + '</div>' +
      '</div>' +
      '<div class="w5-ref-care">' +
      '  <h3>Zorgwijzer Sextortion, Deepnudes &amp; Veilige Meldcultuur</h3>' +
      '  <p><strong>Het is nooit jouw schuld.</strong> ' + esc(sextortionMsg) + '</p>' +
      '  <ul>' +
      '    <li><strong>Nooit betalen:</strong> betalen stopt een afperser vrijwel nooit.</li>' +
      '    <li><strong>Geen extra beelden sturen:</strong> breek direct het contact af.</li>' +
      '    <li><strong>Bewijs bewaren:</strong> maak screenshots van chats en profielen (zonder intieme beelden door te sturen).</li>' +
      '    <li><strong>Direct vertrouwelijke hulp:</strong> <code>Helpwanted.nl</code>, <code>Politie (afdeling Zeden) 0900-8844</code>, <code>Meldknop.nl</code> en <code>Slachtofferhulp Nederland 0900-0101</code>.</li>' +
      '  </ul>' +
      '  <p><strong>Meldcultuur:</strong> ' + esc(meldcultuurMsg) + '</p>' +
      '</div>';

    drawer.appendChild(section);
  }

  /* --------------------------------------------------------------------------
     Agency Metadata Resolver (strictly from ROCVA_CURRICULUM)
     -------------------------------------------------------------------------- */
  /* Concise 1F Dutch agency roles (<=12 words) for MBO Niveau 1 (Entree) */
  var N1_SIMPLE_ROLES = {
    'noodnummer-112': 'Direct bellen bij spoed of lopende oplichting.',
    'eigen-bank': 'Pas blokkeren en betalingen stoppen via eigen bank.',
    'fraudehelpdesk': 'Advies en melding van fraude vanaf 16 jaar.',
    'politie': 'Aangifte doen bij de politie voor onderzoek.',
    'cmi': 'Hulp bij misbruik van je ID of BSN.',
    'helpwanted': 'Veilige hulp bij afpersing met beelden of deepnudes.',
    'meldknop': 'Hulpwijzer van de politie voor jongeren online.',
    'slachtofferhulp': 'Praten en gratis hulp na oplichting of afpersing.',
    'changeyourgame': 'Veilig leren hacken met uitdagingen van de politie.'
  };

  function resolveAgency(curriculum, id, level) {
    if (curriculum && typeof curriculum.getMeldpunt === 'function') {
      var found = curriculum.getMeldpunt(id);
      if (found) {
        var group = 'tools';
        if (id === 'noodnummer-112' || id === 'eigen-bank' || id === 'fraudehelpdesk' || id === 'politie') {
          group = 'spoed';
        } else if (id === 'helpwanted' || id === 'meldknop' || id === 'slachtofferhulp' || id === 'changeyourgame') {
          group = 'welzijn';
        }
        var shortContact = [];
        if (found.phone) shortContact.push(found.phone);
        if (found.domain) shortContact.push(found.domain);
        var roleText = (level === 1 && N1_SIMPLE_ROLES[id])
          ? N1_SIMPLE_ROLES[id]
          : (found.situatie || '');
        return {
          id: found.id,
          name: id === 'changeyourgame' ? 'HALT & ChangeYourGame' : found.name,
          contact: shortContact.join(' • '),
          role: roleText,
          group: group
        };
      }
    }
    return {
      id: id,
      name: id,
      contact: '',
      role: (level === 1 && N1_SIMPLE_ROLES[id]) ? N1_SIMPLE_ROLES[id] : '',
      group: 'tools'
    };
  }

  function resolveStep(curriculum, id) {
    var list = (curriculum && curriculum.incidentSteps) || [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].id === id) return list[i];
    }
    return { step: 0, id: id, phase: 'melden', title: id, action: '', simpleNl: '' };
  }

  /* --------------------------------------------------------------------------
     Main Week 5 Engine Entry Point: window.initWeekGame(cfg, core)
     -------------------------------------------------------------------------- */
  window.initWeekGame = function initWeekGame(cfg, core) {
    var root = document.querySelector('[data-game-root]');
    var certPanel = document.querySelector('[data-certificate-panel]');
    var curriculum = window.ROCVA_CURRICULUM || (core && core.CurriculumData) || null;
    if (!root || !cfg || !core) return;

    var tasks = Array.isArray(cfg.tasks) ? cfg.tasks : [];
    var scaffolding = cfg.scaffolding || {};
    var hintsEnabled = Boolean(scaffolding.hintsEnabled);
    var maxHints = typeof scaffolding.maxHints === 'number' ? scaffolding.maxHints : 0;

    appendWeek5ReferencePack(cfg, curriculum);

    var state = null;
    var telemetryMonitor = null;

    function createInitialState() {
      var stById = Object.create(null);
      for (var i = 0; i < tasks.length; i++) {
        var t = tasks[i];
        if (t.type === 'sequencer') {
          var chunks = t.chunks || [];
          var firstChunk = chunks[0] || { expectedIds: [], shuffleOrder: [] };
          stById[t.id] = {
            done: false,
            activeChunkIdx: 0,
            completedChunks: [],
            slots: new Array(firstChunk.expectedIds.length).fill(null),
            lockedSlots: {},
            wrongSlots: {},
            bankOrder: firstChunk.shuffleOrder.slice(),
            wrongByChunk: chunks.map(function () { return 0; }),
            earnedByChunk: chunks.map(function () { return 0; }),
            hintedStepId: null
          };
        } else if (t.type === 'router') {
          var tickets = t.tickets || [];
          var ticketStates = tickets.map(function () {
            return {
              solved: false,
              selectedAgencies: [],
              selectedActions: [],
              inspectedClues: {},
              wrongAttempts: 0,
              earned: 0
            };
          });
          stById[t.id] = {
            done: false,
            activeTicketIdx: 0,
            activeFilter: 'all',
            tickets: ticketStates
          };
        } else if (t.type === 'redaction') {
          stById[t.id] = {
            done: false,
            redacted: {},
            watermarkApplied: false,
            fieldEval: {},
            wrongAttempts: 0,
            earned: 0
          };
        } else if (t.type === 'invoice') {
          stById[t.id] = {
            done: false,
            flagged: {},
            fieldEval: {},
            inspectDone: false,
            verifyDone: false,
            chosenVerifyId: null,
            wrongInspect: 0,
            wrongVerify: 0,
            earnedInspect: 0,
            earnedVerify: 0
          };
        } else if (t.type === 'bpv-escalation') {
          stById[t.id] = {
            done: false,
            colleagueSelected: {},
            colleagueDone: false,
            wrongColleague: 0,
            earnedColleague: 0,
            cleanupSelected: {},
            cleanupDone: false,
            wrongCleanup: 0,
            earnedCleanup: 0
          };
        } else if (t.type === 'coaching') {
          var cases = t.cases || [];
          stById[t.id] = {
            done: false,
            activeCaseIdx: 0,
            cases: cases.map(function () {
              return {
                solved: false,
                selected: {},
                wrongAttempts: 0,
                earned: 0
              };
            })
          };
        } else if (t.type === 'ap-triage') {
          var dossiers = t.dossiers || [];
          stById[t.id] = {
            done: false,
            activeDossierIdx: 0,
            dossiers: dossiers.map(function () {
              return {
                solved: false,
                toggles: { personalData: false, sensitiveData: false, rightsRisk: false },
                selectedDecision: null,
                selectedChain: null,
                wrongAttempts: 0,
                earned: 0
              };
            })
          };
        }
      }
      return {
        activeStationIdx: 0,
        hintsLeft: maxHints,
        examFinalized: false,
        byId: stById
      };
    }

    function computeProgressSummary() {
      var totalEarned = 0;
      var completedStations = 0;
      var summaries = [];

      for (var i = 0; i < tasks.length; i++) {
        var t = tasks[i];
        var st = state.byId[t.id];
        var doneUnits = 0;
        var totalUnits = 1;

        if (t.type === 'sequencer') {
          totalUnits = (t.chunks || []).length;
          doneUnits = st.completedChunks.length;
          for (var c = 0; c < st.earnedByChunk.length; c++) {
            totalEarned += st.earnedByChunk[c];
          }
        } else if (t.type === 'router') {
          totalUnits = st.tickets.length;
          for (var k = 0; k < st.tickets.length; k++) {
            if (st.tickets[k].solved) doneUnits += 1;
            totalEarned += st.tickets[k].earned;
          }
        } else if (t.type === 'redaction') {
          totalUnits = 1;
          doneUnits = st.done ? 1 : 0;
          totalEarned += st.earned;
        } else if (t.type === 'invoice') {
          totalUnits = 2;
          doneUnits = (st.inspectDone ? 1 : 0) + (st.verifyDone ? 1 : 0);
          totalEarned += st.earnedInspect + st.earnedVerify;
        } else if (t.type === 'bpv-escalation') {
          totalUnits = 2;
          doneUnits = (st.colleagueDone ? 1 : 0) + (st.cleanupDone ? 1 : 0);
          totalEarned += st.earnedColleague + st.earnedCleanup;
        } else if (t.type === 'coaching') {
          totalUnits = st.cases.length;
          for (var m = 0; m < st.cases.length; m++) {
            if (st.cases[m].solved) doneUnits += 1;
            totalEarned += st.cases[m].earned;
          }
        } else if (t.type === 'ap-triage') {
          totalUnits = st.dossiers.length;
          for (var d = 0; d < st.dossiers.length; d++) {
            if (st.dossiers[d].solved) doneUnits += 1;
            totalEarned += st.dossiers[d].earned;
          }
        }

        if (st.done) completedStations += 1;
        summaries.push({
          id: t.id,
          label: t.shortLabel || ('Station ' + (i + 1)),
          done: Boolean(st.done),
          active: i === state.activeStationIdx,
          doneUnits: doneUnits,
          total: totalUnits
        });
      }

      var scorePct = Math.min(100, Math.round(totalEarned));
      return {
        scorePct: scorePct,
        completedStations: completedStations,
        totalStations: tasks.length,
        stations: summaries
      };
    }

    function syncHudAndCommandBar(eventKind) {
      var snap = computeProgressSummary();
      core.HUD.setProgress(snap.completedStations, snap.totalStations);
      core.HUD.setScore(snap.scorePct);

      var deskSvgHost = root.querySelector('[data-w5-desk-svg]');
      if (deskSvgHost) {
        deskSvgHost.innerHTML = buildCrisisDeskHeaderSVG(
          snap.stations,
          cfg.level,
          snap.completedStations,
          snap.totalStations
        );
      }

      var badgeEl = root.querySelector('[data-w5-readiness-label]');
      if (badgeEl) {
        if (snap.completedStations === snap.totalStations) {
          badgeEl.textContent = snap.scorePct >= (cfg.passThreshold || 80)
            ? 'Examen gehaald (' + snap.scorePct + '%)'
            : 'Score ' + snap.scorePct + '% (<80%)';
          badgeEl.setAttribute('data-status', snap.scorePct >= (cfg.passThreshold || 80) ? 'passing' : 'active');
        } else if (eventKind === 'care') {
          badgeEl.textContent = 'Veilige hulproute';
          badgeEl.setAttribute('data-status', 'care');
        } else {
          badgeEl.textContent = snap.completedStations + ' / ' + snap.totalStations + ' klaar';
          badgeEl.setAttribute('data-status', 'active');
        }
      }

      if (telemetryMonitor) {
        telemetryMonitor.update(snap, eventKind);
      }

      /* Trigger Certificate panel once all stations are finished */
      if (snap.completedStations === snap.totalStations && !state.examFinalized) {
        state.examFinalized = true;
        var passed = snap.scorePct >= (cfg.passThreshold || 80);
        if (passed) {
          core.HUD.setFeedback(
            'success',
            'Praktijkexamen afgerond (' + snap.scorePct + '%)!',
            cfg.level === 1
              ? 'Je hebt alle stations afgerond. Vul hieronder je naam in voor je certificaat.'
              : 'Alle praktijkstations zijn voltooid met ' + snap.scorePct + '% (≥80%). Vul hieronder je naam in voor je ROC van Amsterdam Certificaat en verificatiecode.',
            cfg.themeRule
          );
        } else {
          core.HUD.setFeedback(
            'warning',
            'Examen afgerond — ' + snap.scorePct + '% (minimaal 80% nodig)',
            cfg.level === 1
              ? 'Je had een paar foutjes. Probeer het nog een keer voor 80%.'
              : 'Je eindscore is ' + snap.scorePct + '%. Voor het ROCvA Certificaat is minimaal 80% nodig. Klik hieronder op Opnieuw proberen.',
            cfg.themeRule
          );
        }
        if (certPanel) {
          core.Certificate.show(certPanel, {
            level: cfg.level,
            week: 5,
            gameTitle: cfg.gameTitle,
            weekTitle: cfg.weekTitle,
            levelName: cfg.levelName,
            score: snap.scorePct,
            passThreshold: cfg.passThreshold || 80,
            onRetry: resetGame
          });
        }
      }
    }

    function renderStationNav() {
      var navHost = root.querySelector('[data-w5-station-nav]');
      if (!navHost) return;
      var html = '';
      for (var i = 0; i < tasks.length; i++) {
        var t = tasks[i];
        var st = state.byId[t.id];
        var isActive = i === state.activeStationIdx;
        var cls = 'w5-station-tab' + (st.done ? ' is-done' : '');
        html +=
          '<button type="button" class="' + cls + '" data-w5-station-tab="' + i + '"' +
          (isActive ? ' aria-current="step"' : '') + '>' +
          '<span>' + esc(t.shortLabel || ('Station ' + (i + 1))) + '</span>' +
          '<span class="w5-station-tab__status">' +
          (st.done ? icon('check', 15) + ' Klaar' : (isActive ? 'Actief' : 'Open')) +
          '</span>' +
          '</button>';
      }
      navHost.innerHTML = html;
    }

    function nextStationButtonHtml(stationIdx) {
      if (stationIdx < tasks.length - 1) {
        return (
          '<button type="button" class="btn btn-primary" data-w5-next-station="' + (stationIdx + 1) + '">' +
          'Volgende station →' +
          '</button>'
        );
      }
      return (
        '<button type="button" class="btn btn-success" data-w5-jump-cert="true">' +
        'Bekijk examenresultaat' +
        '</button>'
      );
    }

    /* ------------------------------------------------------------------------
       Station 1 Renderer: 8-Stappenplan Sequencer
       ------------------------------------------------------------------------ */
    function renderSequencer(task, st, stationIdx) {
      var chunks = task.chunks || [];
      var chunkIdx = Math.min(st.activeChunkIdx, chunks.length - 1);
      var chunk = chunks[chunkIdx];
      var expectedIds = chunk.expectedIds;

      var summaryHtml = '';
      if (st.completedChunks.length > 0 && task.guidedChunks && chunkIdx === 1) {
        var prevChunk = chunks[0];
        var itemsHtml = '';
        for (var p = 0; p < prevChunk.expectedIds.length; p++) {
          var prevStep = resolveStep(curriculum, prevChunk.expectedIds[p]);
          itemsHtml +=
            '<li class="w5-chunk-summary__item">' +
            icon('check', 15) +
            '<span>' + esc(prevStep.step) + '. ' + esc(prevStep.title) + '</span>' +
            '</li>';
        }
        summaryHtml =
          '<div class="w5-chunk-summary">' +
          '<div class="w5-chunk-summary__title">' + icon('check', 17) + ' Afgerond: ' + esc(prevChunk.title) + '</div>' +
          '<ol class="w5-chunk-summary__list">' + itemsHtml + '</ol>' +
          '</div>';
      }

      /* Build timeline slots */
      var placedSet = Object.create(null);
      var slotsHtml = '';
      var offset = chunkIdx === 1 && task.guidedChunks ? 4 : 0;

      for (var i = 0; i < expectedIds.length; i++) {
        var globalNum = offset + i + 1;
        if (globalNum === 1) {
          slotsHtml += '<li class="w5-phase-divider w5-phase-divider--stop" role="presentation">Fase 1: Schade stoppen (stap 1–4)</li>';
        } else if (globalNum === 5) {
          slotsHtml += '<li class="w5-phase-divider w5-phase-divider--melden" role="presentation">Fase 2: Melden (stap 5–7)</li>';
        } else if (globalNum === 8) {
          slotsHtml += '<li class="w5-phase-divider w5-phase-divider--herstel" role="presentation">Fase 3: Herstel &amp; praten (stap 8)</li>';
        }

        var stepId = st.slots[i];
        if (!stepId) {
          slotsHtml +=
            '<li>' +
            '<button type="button" class="w5-slot-empty" data-w5-slot-empty="' + i + '">' +
            '<span class="w5-slot-num">' + globalNum + '</span>' +
            '<span>Plek ' + globalNum + ' — klik op een stap rechts om hier te plaatsen</span>' +
            '</button>' +
            '</li>';
        } else {
          placedSet[stepId] = true;
          var stepObj = resolveStep(curriculum, stepId);
          var descText = task.useSimpleText ? stepObj.simpleNl : stepObj.action;
          var isLocked = Boolean(st.lockedSlots[i]) || st.done;
          var isWrong = Boolean(st.wrongSlots[i]);
          var rowCls = 'w5-slot-filled' + (isLocked ? ' is-locked' : (isWrong ? ' is-wrong' : ''));
          var hasUnlockedAbove = false;
          for (var ua = i - 1; ua >= 0; ua--) {
            if (!st.lockedSlots[ua]) {
              hasUnlockedAbove = true;
              break;
            }
          }
          var hasUnlockedBelow = false;
          for (var ub = i + 1; ub < expectedIds.length; ub++) {
            if (!st.lockedSlots[ub]) {
              hasUnlockedBelow = true;
              break;
            }
          }
          var controlsHtml = isLocked
            ? '<span class="w5-toggle-pill" style="background:var(--color-success);color:#FFFFFF;border-color:var(--color-success)">' + icon('check', 14) + ' Juist</span>'
            : '<div class="w5-slot-controls">' +
              '<button type="button" class="w5-seq-btn" data-w5-move-up="' + i + '"' + (!hasUnlockedAbove ? ' disabled' : '') + ' aria-label="Verplaats ' + esc(stepObj.title) + ' omhoog">↑</button>' +
              '<button type="button" class="w5-seq-btn" data-w5-move-down="' + i + '"' + (!hasUnlockedBelow ? ' disabled' : '') + ' aria-label="Verplaats ' + esc(stepObj.title) + ' omlaag">↓</button>' +
              '<button type="button" class="w5-seq-btn w5-seq-btn--remove" data-w5-remove-slot="' + i + '" aria-label="Verwijder ' + esc(stepObj.title) + ' van plek ' + globalNum + '">×</button>' +
              '</div>';

          slotsHtml +=
            '<li class="' + rowCls + '">' +
            '  <div class="w5-slot-main">' +
            '    <span class="w5-slot-num">' + globalNum + '</span>' +
            '    <span class="w5-step-icon">' + buildStepIconSVG(stepId) + '</span>' +
            '    <div class="w5-slot-copy">' +
            '      <span class="w5-slot-title">' + esc(stepObj.title) + '</span>' +
            '      <span class="w5-slot-desc">' + esc(descText) + '</span>' +
            '    </div>' +
            '  </div>' +
            controlsHtml +
            '</li>';
        }
      }

      /* Build remaining bank */
      var bankCardsHtml = '';
      var remaining = 0;
      for (var b = 0; b < st.bankOrder.length; b++) {
        var bId = st.bankOrder[b];
        if (placedSet[bId]) continue;
        remaining += 1;
        var bStep = resolveStep(curriculum, bId);
        var bDesc = task.useSimpleText ? bStep.simpleNl : bStep.action;
        var hintCls = st.hintedStepId === bId ? ' is-hinted' : '';
        bankCardsHtml +=
          '<button type="button" class="w5-bank-card' + hintCls + '" data-w5-bank-step="' + esc(bId) + '">' +
          '  <span class="w5-bank-card__left">' +
          '    <span class="w5-step-icon">' + buildStepIconSVG(bId) + '</span>' +
          '    <span class="w5-slot-copy">' +
          '      <span class="w5-slot-title">' + esc(bStep.title) + '</span>' +
          '      <span class="w5-slot-desc">' + esc(bDesc) + '</span>' +
          '    </span>' +
          '  </span>' +
          '  <span class="w5-place-tag">+ Plaats</span>' +
          '</button>';
      }
      if (remaining === 0) {
        bankCardsHtml =
          '<div class="w5-bank-empty">' +
          icon('check', 18) + ' Alle stappen staan op het bord. Klik op Controleer volgorde.' +
          '</div>';
      }

      var hintBtnHtml = hintsEnabled && !st.done
        ? '<button type="button" class="btn btn-ghost" data-w5-seq-hint="true"' + (state.hintsLeft <= 0 ? ' disabled' : '') + '>' +
          'Hint' + (maxHints < 50 ? ' (' + state.hintsLeft + ' over)' : '') +
          '</button>'
        : '';

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>Alle 8 stappen staan in de exacte volgorde!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-count-pill">' + esc(chunk.title) + '</span>' +
        '</div>' +
        '<div class="w5-story-banner">' +
        '  <span class="w5-story-banner__icon">' + icon('alert', 20) + '</span>' +
        '  <p>' + esc(task.story) + '</p>' +
        '</div>' +
        '<div class="w5-principle-bar">' +
        icon('info', 18) + ' <span>' + esc((curriculum && curriculum.incidentPrinciple) || 'Volgorde is belangrijk: eerst de schade stoppen, daarna melden.') + '</span>' +
        '</div>' +
        summaryHtml +
        '<div class="w5-sequencer">' +
        '  <div>' +
        '    <div class="w5-seq-col-head"><h3>Incident-Tijdlijn</h3><span class="w5-count-pill">' + (expectedIds.length - remaining) + ' / ' + expectedIds.length + ' geplaatst</span></div>' +
        '    <ol class="w5-timeline">' + slotsHtml + '</ol>' +
        '  </div>' +
        '  <div class="w5-step-bank">' +
        '    <div class="w5-seq-col-head"><h3>Stappenbank</h3><span class="w5-count-pill">' + remaining + ' over</span></div>' +
        bankCardsHtml +
        '    <div class="w5-action-bar">' +
        (!st.done
          ? '<button type="button" class="btn btn-primary" data-w5-seq-check="true">Controleer volgorde</button>' +
            '<button type="button" class="btn btn-secondary" data-w5-seq-clear="true">Leeg bord</button>' +
            hintBtnHtml
          : '') +
        '    </div>' +
        '  </div>' +
        '</div>' +
        doneBanner
      );
    }

    /* ------------------------------------------------------------------------
       Station 2 Renderer: Live 13-Meldpunten Incident Router
       ------------------------------------------------------------------------ */
    function renderRouter(task, st, stationIdx) {
      var tickets = task.tickets || [];
      var tIdx = Math.min(st.activeTicketIdx, tickets.length - 1);
      var ticket = tickets[tIdx];
      var tState = st.tickets[tIdx];

      var tabsHtml = '';
      var solvedCount = 0;
      for (var i = 0; i < tickets.length; i++) {
        var isSolved = st.tickets[i].solved;
        if (isSolved) solvedCount += 1;
        var cls = 'w5-ticket-tab' + (isSolved ? ' is-solved' : '');
        tabsHtml +=
          '<button type="button" class="' + cls + '" data-w5-ticket-tab="' + i + '"' +
          (i === tIdx ? ' aria-current="true"' : '') + '>' +
          (isSolved ? icon('check', 14) : '') +
          '<span>Ticket ' + (i + 1) + '</span>' +
          '</button>';
      }

      /* Clues (tap-to-inspect, zero hover-only) */
      var cluesBtnsHtml = '';
      var cluesDetailsHtml = '';
      var clues = ticket.clues || [];
      for (var c = 0; c < clues.length; c++) {
        var clue = clues[c];
        var inspected = Boolean(tState.inspectedClues[clue.id]);
        cluesBtnsHtml +=
          '<button type="button" class="w5-clue-btn" data-w5-clue-id="' + esc(clue.id) + '" aria-pressed="' + (inspected ? 'true' : 'false') + '">' +
          icon('search', 15) + '<span>' + esc(clue.label) + '</span>' +
          '</button>';
        if (inspected) {
          cluesDetailsHtml +=
            '<div class="w5-clue-detail"><strong>' + esc(clue.label) + ':</strong> ' + esc(clue.detail) + '</div>';
        }
      }

      var innerMessage =
        '<div class="w5-ticket-message-card">' +
        '  <div class="w5-ticket-meta"><span>Afzender: <strong>' + esc(ticket.sender) + '</strong></span></div>' +
        '  <p style="margin:0">' + esc(ticket.message) + '</p>' +
        '</div>';

      var framedMessage = innerMessage;
      if (ticket.channel === 'phone' && window.ROCvASVG && typeof window.ROCvASVG.wrapSmartphoneFrame === 'function') {
        framedMessage = window.ROCvASVG.wrapSmartphoneFrame({
          appTitle: ticket.appTitle || 'Bericht',
          appSubtitle: ticket.appSubtitle || '',
          appColor: ticket.tone === 'care' ? '#1D4ED8' : (ticket.tone === 'urgent' ? '#C8102E' : '#1B1918'),
          screenLabel: 'Binnenkomend incident ' + ticket.code,
          contentHtml: innerMessage
        });
      } else if (ticket.channel === 'laptop' && window.ROCvASVG && typeof window.ROCvASVG.wrapLaptopFrame === 'function') {
        framedMessage = window.ROCvASVG.wrapLaptopFrame({
          mode: 'email',
          title: ticket.appTitle || 'Werkplek',
          url: ticket.appSubtitle || '',
          isHttps: true,
          screenLabel: 'Binnenkomend incident ' + ticket.code,
          contentHtml: innerMessage
        });
      }

      var reassuranceHtml = ticket.tone === 'care'
        ? '<div class="w5-care-callout">' +
          icon('shield', 20) +
          '<span>' + esc(ticket.reassurance || 'Het is nooit jouw schuld. Er is altijd veilige, vertrouwelijke hulp.') + '</span>' +
          '</div>'
        : '';

      /* Agency filter row for N2-N4 (large pools) */
      var pool = task.agencyPool || [];
      var filterHtml = '';
      if (pool.length > 10) {
        var filters = [
          { id: 'all', label: 'Alle (' + pool.length + ')' },
          { id: 'spoed', label: 'Spoed & Politie' },
          { id: 'welzijn', label: 'Welzijn & Hulp' },
          { id: 'tools', label: 'Check-tools & ID' }
        ];
        filterHtml = '<div class="w5-filter-row">';
        for (var f = 0; f < filters.length; f++) {
          var fl = filters[f];
          filterHtml +=
            '<button type="button" class="w5-filter-btn" data-w5-agency-filter="' + fl.id + '" aria-pressed="' + (st.activeFilter === fl.id ? 'true' : 'false') + '">' +
            esc(fl.label) +
            '</button>';
        }
        filterHtml += '</div>';
      }

      /* Agency switchboard cards */
      var agenciesHtml = '';
      for (var a = 0; a < pool.length; a++) {
        var ag = resolveAgency(curriculum, pool[a], cfg.level);
        if (pool.length > 10 && st.activeFilter !== 'all' && ag.group !== st.activeFilter) {
          continue;
        }
        var isSel = tState.selectedAgencies.indexOf(ag.id) !== -1;
        var cardCls = 'w5-agency-card' + (tState.solved && isSel ? ' is-verified-ok' : '');
        agenciesHtml +=
          '<button type="button" class="' + cardCls + '" data-w5-agency="' + esc(ag.id) + '" aria-pressed="' + (isSel ? 'true' : 'false') + '"' + (tState.solved ? ' disabled' : '') + '>' +
          buildAgencyBadgeSVG(ag.id) +
          '<span class="w5-agency-copy">' +
          '  <span class="w5-agency-name">' + esc(ag.name) + '</span>' +
          (ag.contact ? '<span class="w5-agency-contact">' + esc(ag.contact) + '</span>' : '') +
          '  <span class="w5-agency-role">' + esc(ag.role) + '</span>' +
          (isSel
            ? '<span class="w5-agency-state">' + icon('check', 13) + (tState.solved ? ' Juist gerouteerd' : ' Geselecteerd') + '</span>'
            : '') +
          '</span>' +
          '</button>';
      }

      /* Direct protective action buttons */
      var actionsHtml = '';
      var actions = ticket.actions || [];
      for (var x = 0; x < actions.length; x++) {
        var act = actions[x];
        var actSel = tState.selectedActions.indexOf(act.id) !== -1;
        var actCls = 'w5-action-toggle';
        if (tState.solved && act.correct) actCls += ' is-correct';
        actionsHtml +=
          '<button type="button" class="' + actCls + '" data-w5-ticket-action="' + esc(act.id) + '" aria-pressed="' + (actSel ? 'true' : 'false') + '"' + (tState.solved ? ' disabled' : '') + '>' +
          '<span>' + esc(act.label) + '</span>' +
          '<span class="w5-toggle-pill">' + (actSel ? icon('check', 13) + ' Aan' : 'Kies') + '</span>' +
          '</button>';
      }

      var hintBtn = hintsEnabled && !tState.solved && ticket.hint
        ? '<button type="button" class="btn btn-ghost" data-w5-ticket-hint="true"' + (state.hintsLeft <= 0 ? ' disabled' : '') + '>' +
          'Hint' + (maxHints < 50 ? ' (' + state.hintsLeft + ' over)' : '') +
          '</button>'
        : '';

      var nextTicketBtn = tState.solved && tIdx < tickets.length - 1
        ? '<button type="button" class="btn btn-primary" data-w5-next-ticket="' + (tIdx + 1) + '">Volgende ticket →</button>'
        : '';

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>Alle ' + tickets.length + ' incident-tickets zijn juist gerouteerd!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-count-pill">' + solvedCount + ' / ' + tickets.length + ' tickets opgelost</span>' +
        '</div>' +
        '<div class="w5-ticket-strip">' +
        '  <div class="w5-ticket-tabs" role="navigation" aria-label="Incident tickets">' + tabsHtml + '</div>' +
        '  <span class="w5-count-pill">Ticket ' + (tIdx + 1) + ' van ' + tickets.length + '</span>' +
        '</div>' +
        '<div class="w5-router">' +
        '  <div class="w5-ticket-monitor" data-ticket-tone="' + esc(ticket.tone || 'standard') + '">' +
        buildTicketMastheadSVG(ticket) +
        framedMessage +
        reassuranceHtml +
        '    <div class="w5-clues-box">' +
        '      <div class="w5-clues-row">' + cluesBtnsHtml + '</div>' +
        cluesDetailsHtml +
        '    </div>' +
        '  </div>' +
        '  <div class="w5-agency-panel">' +
        '    <div>' +
        '      <h3 class="w5-subpanel-title">Stap 1: Kies meldpunt(en) op het schakelbord</h3>' +
        '      <p class="w5-subpanel-hint">' + esc(ticket.agencyPrompt) + ' (Geselecteerd: ' + tState.selectedAgencies.length + ' van ' + ticket.requiredAgencies.length + ')</p>' +
        '    </div>' +
        filterHtml +
        '    <div class="w5-agency-grid">' + agenciesHtml + '</div>' +
        '    <div class="w5-actions-panel">' +
        '      <h3 class="w5-subpanel-title">Stap 2: Directe veilige actie</h3>' +
        '      <p class="w5-subpanel-hint">' + esc(ticket.actionPrompt) + '</p>' +
        actionsHtml +
        '    </div>' +
        '    <div class="w5-action-bar">' +
        (!tState.solved
          ? '<button type="button" class="btn btn-primary" data-w5-route-submit="true">Verzend melding / Routeer ticket</button>' +
            '<button type="button" class="btn btn-secondary" data-w5-route-clear="true">Wis selectie</button>' +
            hintBtn
          : nextTicketBtn) +
        '    </div>' +
        '  </div>' +
        '</div>' +
        doneBanner
      );
    }

    /* ------------------------------------------------------------------------
       Station 3A Renderer: AVG Data-Minimization Redaction Workbench
       ------------------------------------------------------------------------ */
    function renderRedaction(task, st, stationIdx) {
      var fields = task.fields || [];
      var redactedList = [];
      for (var i = 0; i < fields.length; i++) {
        if (st.redacted[fields[i].id]) redactedList.push(fields[i].id);
      }

      var fieldsHtml = '';
      for (var j = 0; j < fields.length; j++) {
        var f = fields[j];
        var isRed = Boolean(st.redacted[f.id]);
        var ev = st.fieldEval[f.id];
        var cls = 'w5-redact-field' + (ev === 'ok' ? ' is-field-ok' : (ev === 'err' ? ' is-field-error' : ''));
        var valHtml = isRed
          ? '<span class="w5-redaction-bar">' + icon('lock', 14) + ' AFGESCHERMD — AVG</span>'
          : '<span class="w5-redact-field__value">' + esc(f.value) + '</span>';
        var pillHtml = isRed
          ? '<span class="w5-redact-status">' + icon('lock', 14) + ' Afgeschermd</span>'
          : '<span class="w5-redact-status">' + icon('eye', 14) + ' Zichtbaar</span>';

        fieldsHtml +=
          '<button type="button" class="' + cls + '" data-w5-redact-field="' + esc(f.id) + '" aria-pressed="' + (isRed ? 'true' : 'false') + '"' + (st.done ? ' disabled' : '') + '>' +
          '  <span class="w5-redact-field__meta">' +
          '    <span class="w5-redact-field__label">' + esc(f.label) + '</span>' +
          valHtml +
          '  </span>' +
          pillHtml +
          '</button>';
      }

      var watermarkBtnHtml = task.watermarkRequired
        ? '<button type="button" class="w5-watermark-btn" data-w5-watermark="true" aria-pressed="' + (st.watermarkApplied ? 'true' : 'false') + '"' + (st.done ? ' disabled' : '') + '>' +
          '<span>' + icon('idcard', 18) + ' ' + esc(task.watermarkBtnLabel || 'Zet KopieID watermerk op kaart') + '</span>' +
          '<span class="w5-toggle-pill">' + (st.watermarkApplied ? icon('check', 13) + ' Watermerk aan' : 'Zet aan') + '</span>' +
          '</button>'
        : '';

      var bodyHtml = '';
      if (task.mode === 'idcard' && window.ROCvASVG && typeof window.ROCvASVG.buildDutchIdCardSVG === 'function') {
        var idData = task.idCardData || {};
        /* CRITICAL: interactive: false prevents sub-44px SVG <g role="button"> tap targets! */
        var cardSvg = window.ROCvASVG.buildDutchIdCardSVG({
          holderName: idData.holderName,
          firstNames: idData.firstNames,
          birthDate: idData.birthDate,
          nationality: idData.nationality,
          docNumber: idData.docNumber,
          validUntil: idData.validUntil,
          bsn: idData.bsn,
          redactedFields: redactedList,
          watermarkText: st.watermarkApplied ? (task.watermarkText || 'KOPIE VOOR STAGEPAS') : '',
          interactive: false
        });
        bodyHtml =
          '<div class="w5-avg-split">' +
          '  <div class="w5-id-preview">' +
          cardSvg +
          watermarkBtnHtml +
          '  </div>' +
          '  <div class="w5-doc-sheet">' +
          buildDocHeaderSVG(task.docMeta, redactedList.length, fields.length) +
          '    <div class="w5-redact-list">' + fieldsHtml + '</div>' +
          '  </div>' +
          '</div>';
      } else {
        var sheetHtml =
          '<div class="w5-doc-sheet">' +
          buildDocHeaderSVG(task.docMeta, redactedList.length, fields.length) +
          '  <div class="w5-redact-list">' + fieldsHtml + '</div>' +
          '</div>';
        if (task.mode === 'laptop-export' && window.ROCvASVG && typeof window.ROCvASVG.wrapLaptopFrame === 'function') {
          bodyHtml = window.ROCvASVG.wrapLaptopFrame({
            mode: 'browser',
            title: task.docMeta.title,
            url: task.docMeta.url || 'https://intern.rocva.local/avg-export',
            isHttps: true,
            screenLabel: 'AVG export werkbank',
            contentHtml: sheetHtml
          });
        } else {
          bodyHtml = sheetHtml;
        }
      }

      var hintBtn = hintsEnabled && !st.done && task.hint
        ? '<button type="button" class="btn btn-ghost" data-w5-redact-hint="true"' + (state.hintsLeft <= 0 ? ' disabled' : '') + '>' +
          'Hint' + (maxHints < 50 ? ' (' + state.hintsLeft + ' over)' : '') +
          '</button>'
        : '';

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>AVG-afscherming goedgekeurd!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-count-pill">' + redactedList.length + ' afgeschermd</span>' +
        '</div>' +
        '<div class="w5-purpose-strip">' +
        icon('shield', 18) + ' <span>' + esc(task.docMeta.purpose) + '</span>' +
        '</div>' +
        bodyHtml +
        '<div class="w5-action-bar">' +
        (!st.done
          ? '<button type="button" class="btn btn-primary" data-w5-redact-check="true">Controleer afscherming</button>' +
            '<button type="button" class="btn btn-secondary" data-w5-redact-reset="true">Herstel velden</button>' +
            hintBtn
          : '') +
        '</div>' +
        doneBanner
      );
    }

    /* ------------------------------------------------------------------------
       Station 3B Renderer: Spookfactuur IBAN & Master Ledger Verification
       ------------------------------------------------------------------------ */
    function renderInvoice(task, st, stationIdx) {
      var inv = task.invoice;
      var stampState = st.verifyDone ? 'blocked' : (st.inspectDone ? 'inspected' : 'pending');

      var invFieldsHtml = '';
      var tamperedTotal = 0;
      var flaggedCount = 0;
      for (var i = 0; i < inv.fields.length; i++) {
        var f = inv.fields[i];
        if (f.tampered) tamperedTotal += 1;
        var isFlagged = Boolean(st.flagged[f.id]);
        if (isFlagged) flaggedCount += 1;
        var ev = st.fieldEval[f.id];
        var cls = 'w5-invoice-hotspot' + (ev === 'ok' ? ' is-tamper-ok' : (ev === 'err' ? ' is-tamper-miss' : ''));
        var valMarkup = f.isIban
          ? formatIbanChunks(f.value)
          : '<span class="w5-invoice-field-value">' + esc(f.value) + '</span>';
        var pillText = ev === 'ok'
          ? icon('check', 14) + ' Gevonden'
          : (isFlagged ? icon('warning', 14) + ' Verdacht' : icon('search', 14) + ' Controleer');

        invFieldsHtml +=
          '<button type="button" class="' + cls + '" data-inspectable="true" data-w5-invoice-field="' + esc(f.id) + '" aria-pressed="' + (isFlagged ? 'true' : 'false') + '"' + (st.inspectDone ? ' disabled' : '') + '>' +
          '  <span class="w5-invoice-field-copy">' +
          '    <span class="w5-invoice-field-label">' + esc(f.label) + '</span>' +
          valMarkup +
          '  </span>' +
          '  <span class="w5-flag-pill">' + pillText + '</span>' +
          '</button>';
      }

      var ledgerRowsHtml = '';
      var lRows = (task.ledger && task.ledger.rows) || [];
      for (var r = 0; r < lRows.length; r++) {
        var row = lRows[r];
        ledgerRowsHtml +=
          '<div class="w5-ledger-row">' +
          '  <span class="w5-ledger-label">' + esc(row.label) + '</span>' +
          (row.isIban
            ? formatIbanChunks(row.value)
            : '<span class="w5-ledger-value">' + esc(row.value) + '</span>') +
          '</div>';
      }

      var ledgerContent = '<div class="w5-ledger-rows">' + ledgerRowsHtml + '</div>';
      var ledgerFramed = window.ROCvASVG && typeof window.ROCvASVG.wrapLaptopFrame === 'function'
        ? window.ROCvASVG.wrapLaptopFrame({
            mode: 'browser',
            title: task.ledger.title,
            url: task.ledger.url || 'https://intern.administratie.local/crediteuren',
            isHttps: true,
            screenLabel: 'Geverifieerd Crediteurenregister',
            contentHtml: ledgerContent
          })
        : '<div class="panel-card"><h3>' + esc(task.ledger.title) + '</h3>' + ledgerContent + '</div>';

      var verifyHtml = '';
      if (st.inspectDone) {
        var vBtns = '';
        for (var v = 0; v < task.verifyActions.length; v++) {
          var va = task.verifyActions[v];
          var isChosen = st.chosenVerifyId === va.id;
          var vCls = 'w5-decision-card';
          if (st.verifyDone && va.correct) vCls += ' is-ok';
          else if (isChosen && !va.correct) vCls += ' is-err';
          vBtns +=
            '<button type="button" class="' + vCls + '" data-w5-verify-action="' + esc(va.id) + '" aria-pressed="' + (isChosen ? 'true' : 'false') + '"' + (st.verifyDone ? ' disabled' : '') + '>' +
            '<span>' + esc(va.label) + '</span>' +
            '<span class="w5-toggle-pill">' + (st.verifyDone && va.correct ? icon('check', 13) + ' Veilig' : 'Voer uit') + '</span>' +
            '</button>';
        }
        verifyHtml =
          '<div class="w5-invoice-verify">' +
          '  <h3 class="w5-subpanel-title">Stap 2: Voer de veilige verificatieactie uit</h3>' +
          '  <p class="w5-subpanel-hint" style="margin:4px 0 12px">' + esc(task.verifyPrompt) + '</p>' +
          '  <div class="w5-stack">' + vBtns + '</div>' +
          '</div>';
      }

      var hintBtn = hintsEnabled && !st.inspectDone && task.hint
        ? '<button type="button" class="btn btn-ghost" data-w5-invoice-hint="true"' + (state.hintsLeft <= 0 ? ' disabled' : '') + '>' +
          'Hint' + (maxHints < 50 ? ' (' + state.hintsLeft + ' over)' : '') +
          '</button>'
        : '';

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>Spookfactuur geblokkeerd en veilig geverifieerd!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-anchor-chip">' + icon('shield', 14) + ' ' + esc(task.incidentAnchor) + '</span>' +
        '</div>' +
        '<div class="w5-invoice-grid">' +
        '  <div class="w5-invoice-card">' +
        buildInvoiceHeaderSVG(inv, stampState) +
        (inv.noteBadge ? '<div class="w5-invoice-note">' + icon('warning', 15) + ' ' + esc(inv.noteBadge) + '</div>' : '') +
        '    <div class="w5-invoice-hotspots">' + invFieldsHtml + '</div>' +
        (!st.inspectDone
          ? '<div class="w5-action-bar">' +
            '<button type="button" class="btn btn-primary" data-w5-invoice-check="true">Controleer verdachte velden (' + flaggedCount + ' / ' + tamperedTotal + ')</button>' +
            hintBtn +
            '</div>'
          : '') +
        '  </div>' +
        '  <div>' + ledgerFramed + '</div>' +
        '</div>' +
        verifyHtml +
        doneBanner
      );
    }

    /* ------------------------------------------------------------------------
       Station 4 (N3): BPV Collega-Steun & Account-Opschoonpaneel
       ------------------------------------------------------------------------ */
    function renderBpvEscalation(task, st, stationIdx) {
      var cCase = task.colleagueCase;
      var cOptsHtml = '';
      for (var i = 0; i < cCase.options.length; i++) {
        var opt = cCase.options[i];
        var sel = Boolean(st.colleagueSelected[opt.id]);
        var cls = 'w5-coaching-card' + (st.colleagueDone && opt.correct ? ' is-ok' : '');
        cOptsHtml +=
          '<button type="button" class="' + cls + '" data-w5-bpv-colleague="' + esc(opt.id) + '" aria-pressed="' + (sel ? 'true' : 'false') + '"' + (st.colleagueDone ? ' disabled' : '') + '>' +
          '<span>' + esc(opt.label) + '</span>' +
          '<span class="w5-toggle-pill">' + (sel ? icon('check', 13) + ' Gekozen' : 'Kies') + '</span>' +
          '</button>';
      }

      var panel = task.cleanupPanel;
      var clOptsHtml = '';
      for (var j = 0; j < panel.actions.length; j++) {
        var act = panel.actions[j];
        var actSel = Boolean(st.cleanupSelected[act.id]);
        var aCls = 'w5-action-toggle' + (st.cleanupDone && act.correct ? ' is-correct' : '');
        clOptsHtml +=
          '<button type="button" class="' + aCls + '" data-w5-bpv-cleanup="' + esc(act.id) + '" aria-pressed="' + (actSel ? 'true' : 'false') + '"' + (st.cleanupDone ? ' disabled' : '') + '>' +
          '<span><strong>[' + esc(act.badge) + ']</strong> ' + esc(act.label) + '</span>' +
          '<span class="w5-toggle-pill">' + (actSel ? icon('check', 13) + ' Actief' : 'Uit') + '</span>' +
          '</button>';
      }

      var cleanupInner =
        '<p class="w5-subpanel-hint" style="margin:0 0 10px">' + esc(panel.prompt) + '</p>' +
        '<div class="w5-stack">' + clOptsHtml + '</div>' +
        (!st.cleanupDone
          ? '<div class="w5-action-bar"><button type="button" class="btn btn-primary" data-w5-bpv-check-cleanup="true">Voer account-opschoning uit</button></div>'
          : '');

      var cleanupFramed = window.ROCvASVG && typeof window.ROCvASVG.wrapLaptopFrame === 'function'
        ? window.ROCvASVG.wrapLaptopFrame({
            mode: 'terminal',
            title: panel.title,
            url: panel.url,
            isHttps: true,
            screenLabel: 'BPV Account Opschoonpaneel',
            contentHtml: cleanupInner
          })
        : '<div class="w5-section-card"><h3>' + esc(panel.title) + '</h3>' + cleanupInner + '</div>';

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>BPV Collega-steun én Account-opschoning voltooid!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-count-pill">' + ((st.colleagueDone ? 1 : 0) + (st.cleanupDone ? 1 : 0)) + ' / 2 delen klaar</span>' +
        '</div>' +
        '<div class="w5-section-card">' +
        '  <h3 class="w5-subpanel-title" style="margin-bottom:8px">' + esc(cCase.title) + '</h3>' +
        '  <div class="w5-quote-card">' +
        '    <div class="w5-quote-card__speaker">BPV-collega in gesprek</div>' +
        '    <blockquote>' + esc(cCase.scenario) + '</blockquote>' +
        '  </div>' +
        '  <p class="w5-subpanel-hint" style="margin-bottom:10px">' + esc(cCase.prompt) + '</p>' +
        '  <div class="w5-stack">' + cOptsHtml + '</div>' +
        (!st.colleagueDone
          ? '<div class="w5-action-bar"><button type="button" class="btn btn-primary" data-w5-bpv-check-colleague="true">Bevestig collega-reactie</button></div>'
          : '') +
        '</div>' +
        '<div class="w5-section-card">' +
        '  <h3 class="w5-subpanel-title" style="margin-bottom:10px">' + esc(panel.title) + '</h3>' +
        cleanupFramed +
        '</div>' +
        doneBanner
      );
    }

    /* ------------------------------------------------------------------------
       Station 4A (N4): Collega Meldcultuur & Hacktalent Coaching
       ------------------------------------------------------------------------ */
    function renderCoaching(task, st, stationIdx) {
      var cases = task.cases || [];
      var cIdx = Math.min(st.activeCaseIdx, cases.length - 1);
      var cObj = cases[cIdx];
      var cState = st.cases[cIdx];

      var tabsHtml = '';
      var solvedCount = 0;
      for (var i = 0; i < cases.length; i++) {
        if (st.cases[i].solved) solvedCount += 1;
        tabsHtml +=
          '<button type="button" class="w5-ticket-tab' + (st.cases[i].solved ? ' is-solved' : '') + '" data-w5-coach-tab="' + i + '"' + (i === cIdx ? ' aria-current="true"' : '') + '>' +
          (st.cases[i].solved ? icon('check', 14) : '') +
          '<span>Casus ' + (i + 1) + '</span>' +
          '</button>';
      }

      var requiredCount = 0;
      var selectedCount = 0;
      var optsHtml = '';
      for (var o = 0; o < cObj.options.length; o++) {
        var opt = cObj.options[o];
        if (opt.correct) requiredCount += 1;
        var sel = Boolean(cState.selected[opt.id]);
        if (sel) selectedCount += 1;
        var cls = 'w5-coaching-card' + (cState.solved && opt.correct ? ' is-ok' : '');
        optsHtml +=
          '<button type="button" class="' + cls + '" data-w5-coach-opt="' + esc(opt.id) + '" aria-pressed="' + (sel ? 'true' : 'false') + '"' + (cState.solved ? ' disabled' : '') + '>' +
          '<span>' + esc(opt.label) + '</span>' +
          '<span class="w5-toggle-pill">' + (sel ? icon('check', 13) + ' Gekozen' : 'Kies') + '</span>' +
          '</button>';
      }

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>Beide meldcultuur-coachingcasussen afgerond!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-count-pill">' + solvedCount + ' / ' + cases.length + ' casussen klaar</span>' +
        '</div>' +
        '<div class="w5-ticket-strip">' +
        '  <div class="w5-ticket-tabs">' + tabsHtml + '</div>' +
        '  <span class="w5-count-pill">Meldcultuur: ' + selectedCount + ' / ' + requiredCount + ' geselecteerd</span>' +
        '</div>' +
        '<div class="w5-quote-card">' +
        '  <div class="w5-quote-card__speaker">' + esc(cObj.speaker) + ' — ' + esc(cObj.title) + '</div>' +
        '  <blockquote>"' + esc(cObj.quote) + '"</blockquote>' +
        '</div>' +
        '<div class="w5-meter-row">' +
        '  <span>' + icon('shield', 18) + ' Open Meldcultuur-Aanpak</span>' +
        '  <span>' + esc(cObj.prompt) + '</span>' +
        '</div>' +
        '<div class="w5-stack">' + optsHtml + '</div>' +
        '<div class="w5-action-bar">' +
        (!cState.solved
          ? '<button type="button" class="btn btn-primary" data-w5-coach-check="true">Verstuur coaching-aanpak</button>'
          : (cIdx < cases.length - 1
              ? '<button type="button" class="btn btn-primary" data-w5-next-coach="' + (cIdx + 1) + '">Volgende casus →</button>'
              : '')) +
        '</div>' +
        doneBanner
      );
    }

    /* ------------------------------------------------------------------------
       Station 4B (N4): AVG 72-uur AP Datalek-Triage
       ------------------------------------------------------------------------ */
    function renderApTriage(task, st, stationIdx) {
      var dossiers = task.dossiers || [];
      var dIdx = Math.min(st.activeDossierIdx, dossiers.length - 1);
      var dos = dossiers[dIdx];
      var dState = st.dossiers[dIdx];

      var tabsHtml = '';
      var solvedCount = 0;
      for (var i = 0; i < dossiers.length; i++) {
        if (st.dossiers[i].solved) solvedCount += 1;
        tabsHtml +=
          '<button type="button" class="w5-ticket-tab' + (st.dossiers[i].solved ? ' is-solved' : '') + '" data-w5-ap-tab="' + i + '"' + (i === dIdx ? ' aria-current="true"' : '') + '>' +
          (st.dossiers[i].solved ? icon('check', 14) : '') +
          '<span>' + esc(dossiers[i].code) + '</span>' +
          '</button>';
      }

      var toggleDefs = [
        { key: 'personalData', label: 'Persoonsgegevens geraakt? (gelekt, ingezien of versleuteld)' },
        { key: 'sensitiveData', label: 'Gevoelige of bijzondere gegevens? (BSN, medisch, privécontact)' },
        { key: 'rightsRisk', label: 'Risico voor rechten & vrijheden van betrokkenen?' }
      ];
      var activeToggleCount = 0;
      var togglesHtml = '';
      for (var t = 0; t < toggleDefs.length; t++) {
        var td = toggleDefs[t];
        var val = Boolean(dState.toggles[td.key]);
        if (val) activeToggleCount += 1;
        togglesHtml +=
          '<button type="button" class="w5-triage-toggle" data-w5-ap-toggle="' + td.key + '" aria-pressed="' + (val ? 'true' : 'false') + '"' + (dState.solved ? ' disabled' : '') + '>' +
          '<span>' + esc(td.label) + '</span>' +
          '<span class="w5-triage-pill">' + (val ? icon('warning', 13) + ' JA' : 'NEE') + '</span>' +
          '</button>';
      }

      var expectsAp = Boolean(dos.expectedToggles && dos.expectedToggles.personalData);

      var decisionsHtml = '';
      for (var dec = 0; dec < dos.decisions.length; dec++) {
        var dc = dos.decisions[dec];
        var isSel = dState.selectedDecision === dc.id;
        var dCls = 'w5-decision-card' + (dState.solved && dc.correct ? ' is-ok' : '');
        decisionsHtml +=
          '<button type="button" class="' + dCls + '" data-w5-ap-decision="' + esc(dc.id) + '" aria-pressed="' + (isSel ? 'true' : 'false') + '"' + (dState.solved ? ' disabled' : '') + '>' +
          '<span>' + esc(dc.label) + '</span>' +
          '<span class="w5-toggle-pill">' + (isSel ? icon('check', 13) + ' Gekozen' : 'Kies') + '</span>' +
          '</button>';
      }

      var chainsHtml = '';
      for (var ch = 0; ch < dos.chainActions.length; ch++) {
        var ca = dos.chainActions[ch];
        var cSel = dState.selectedChain === ca.id;
        var cCls = 'w5-decision-card' + (dState.solved && ca.correct ? ' is-ok' : '');
        chainsHtml +=
          '<button type="button" class="' + cCls + '" data-w5-ap-chain="' + esc(ca.id) + '" aria-pressed="' + (cSel ? 'true' : 'false') + '"' + (dState.solved ? ' disabled' : '') + '>' +
          '<span>' + esc(ca.label) + '</span>' +
          '<span class="w5-toggle-pill">' + (cSel ? icon('check', 13) + ' Gekozen' : 'Kies') + '</span>' +
          '</button>';
      }

      var doneBanner = st.done
        ? '<div class="w5-done-banner">' +
          '  <div class="w5-done-banner__text">' + icon('check', 20) + ' <span>Alle 4 AVG 72-uur AP-dossiers deskundig beoordeeld!</span></div>' +
          nextStationButtonHtml(stationIdx) +
          '</div>'
        : '';

      return (
        '<div class="w5-station-header">' +
        '  <div>' +
        '    <h2 class="w5-station-heading">' + esc(task.title) + '</h2>' +
        '    <p class="w5-station-instruction">' + esc(task.instruction) + '</p>' +
        '  </div>' +
        '  <span class="w5-count-pill">' + solvedCount + ' / ' + dossiers.length + ' dossiers klaar</span>' +
        '</div>' +
        '<div class="w5-ticket-strip">' +
        '  <div class="w5-ticket-tabs">' + tabsHtml + '</div>' +
        '  <span class="w5-anchor-chip">' + esc(dos.incidentTitle) + '</span>' +
        '</div>' +
        '<div class="w5-story-banner">' +
        '  <span class="w5-story-banner__icon">' + icon('alert', 20) + '</span>' +
        '  <p><strong>' + esc(dos.code) + ' — ' + esc(dos.incidentTitle) + ':</strong> ' + esc(dos.summary) + '</p>' +
        '</div>' +
        '<div class="w5-soc-grid">' +
        '  <div class="w5-gauge-card">' +
        buildApDeadlineGaugeSVG(dos.hoursElapsed, activeToggleCount, dState.solved, expectsAp) +
        '    <div class="w5-stack" style="width:100%">' +
        '      <h3 class="w5-subpanel-title">Stap 1: AVG-Risicotoets</h3>' +
        togglesHtml +
        '    </div>' +
        '  </div>' +
        '  <div class="w5-stack">' +
        '    <div class="w5-section-card">' +
        '      <h3 class="w5-subpanel-title" style="margin-bottom:8px">Stap 2: AP 72-uur &amp; Betrokkenen-besluit</h3>' +
        '      <div class="w5-stack">' + decisionsHtml + '</div>' +
        '    </div>' +
        '    <div class="w5-section-card">' +
        '      <h3 class="w5-subpanel-title" style="margin-bottom:8px">Stap 3: Keten- &amp; Crisisactie</h3>' +
        '      <div class="w5-stack">' + chainsHtml + '</div>' +
        '    </div>' +
        '    <div class="w5-action-bar">' +
        (!dState.solved
          ? '<button type="button" class="btn btn-primary" data-w5-ap-check="true">Bevestig AP-beoordeling</button>'
          : (dIdx < dossiers.length - 1
              ? '<button type="button" class="btn btn-primary" data-w5-next-ap="' + (dIdx + 1) + '">Volgende dossier →</button>'
              : '')) +
        '    </div>' +
        '  </div>' +
        '</div>' +
        doneBanner
      );
    }

    function renderActiveStation() {
      var body = root.querySelector('[data-w5-station-body]');
      if (!body || tasks.length === 0) return;
      var idx = Math.min(state.activeStationIdx, tasks.length - 1);
      var task = tasks[idx];
      var st = state.byId[task.id];

      if (task.type === 'sequencer') {
        body.innerHTML = renderSequencer(task, st, idx);
      } else if (task.type === 'router') {
        body.innerHTML = renderRouter(task, st, idx);
      } else if (task.type === 'redaction') {
        body.innerHTML = renderRedaction(task, st, idx);
      } else if (task.type === 'invoice') {
        body.innerHTML = renderInvoice(task, st, idx);
      } else if (task.type === 'bpv-escalation') {
        body.innerHTML = renderBpvEscalation(task, st, idx);
      } else if (task.type === 'coaching') {
        body.innerHTML = renderCoaching(task, st, idx);
      } else if (task.type === 'ap-triage') {
        body.innerHTML = renderApTriage(task, st, idx);
      }
    }

    function attrSel(attr, val) {
      var safeVal = String(val == null ? '' : val).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
      return '[' + attr + '="' + safeVal + '"]';
    }

    function restoreFocus(focusSelectors) {
      if (!focusSelectors) return;
      var list = Array.isArray(focusSelectors) ? focusSelectors : [focusSelectors];
      for (var i = 0; i < list.length; i++) {
        var sel = list[i];
        if (!sel || typeof sel !== 'string') continue;
        var nodes = null;
        try {
          nodes = root.querySelectorAll(sel);
        } catch (_err) {
          nodes = null;
        }
        if (!nodes) continue;
        for (var j = 0; j < nodes.length; j++) {
          var el = nodes[j];
          if (el && !el.disabled && typeof el.focus === 'function') {
            try {
              el.focus({ preventScroll: true });
            } catch (_fErr) {
              el.focus();
            }
            return;
          }
        }
      }
    }

    function renderAll(eventKind, focusSelectors) {
      renderStationNav();
      renderActiveStation();
      syncHudAndCommandBar(eventKind || 'init');
      if (focusSelectors) {
        restoreFocus(focusSelectors);
      }
    }

    function destroyTelemetry() {
      if (root.__w5Telemetry && typeof root.__w5Telemetry.destroy === 'function') {
        root.__w5Telemetry.destroy();
      } else if (telemetryMonitor && typeof telemetryMonitor.destroy === 'function') {
        telemetryMonitor.destroy();
      }
      root.__w5Telemetry = null;
      telemetryMonitor = null;
    }

    function mountShell() {
      destroyTelemetry();
      root.innerHTML =
        '<div class="w5-desk" data-w5-desk="true">' +
        '  <section class="w5-command-bar" aria-label="Cyber Response Desk overzicht">' +
        '    <div class="w5-command-scene">' +
        '      <div class="w5-command-head">' +
        '        <span class="w5-command-title">ROC van Amsterdam Meldkamer</span>' +
        '        <span class="w5-telemetry-badge">Niveau ' + esc(cfg.level) + ' • Week 5</span>' +
        '      </div>' +
        '      <div data-w5-desk-svg="true"></div>' +
        '    </div>' +
        '    <div class="w5-command-telemetry">' +
        '      <div class="w5-telemetry-head">' +
        '        <span class="w5-telemetry-title">Live Crisis-Telemetrie</span>' +
        '        <span class="w5-telemetry-badge" data-w5-readiness-label="true">Standby</span>' +
        '      </div>' +
        '      <canvas class="w5-telemetry-canvas scene-canvas" data-w5-telemetry-canvas="true" width="460" height="156" role="img" aria-label="Live crisis-gereedheid en voortgang per station"></canvas>' +
        '    </div>' +
        '  </section>' +
        '  <nav class="w5-station-nav" data-w5-station-nav="true" aria-label="Praktijkexamen stations"></nav>' +
        '  <div class="w5-station-body" data-w5-station-body="true"></div>' +
        '</div>';

      var canvasEl = root.querySelector('[data-w5-telemetry-canvas]');
      telemetryMonitor = createTelemetryMonitor(canvasEl);
      root.__w5Telemetry = telemetryMonitor;
    }

    /* ------------------------------------------------------------------------
       Unified Delegated Interaction Handler (Zero duplicate listeners!)
       ------------------------------------------------------------------------ */
    function handleRootClick(ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest('button') : null;
      if (!btn || btn.disabled) return;

      /* Station Tabs & Next Station */
      if (btn.hasAttribute('data-w5-station-tab')) {
        var nextIdx = parseInt(btn.getAttribute('data-w5-station-tab'), 10);
        if (!isNaN(nextIdx) && nextIdx >= 0 && nextIdx < tasks.length) {
          state.activeStationIdx = nextIdx;
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-station-tab', nextIdx)]);
        }
        return;
      }
      if (btn.hasAttribute('data-w5-next-station')) {
        var targetIdx = parseInt(btn.getAttribute('data-w5-next-station'), 10);
        if (!isNaN(targetIdx) && targetIdx >= 0 && targetIdx < tasks.length) {
          state.activeStationIdx = targetIdx;
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-station-tab', targetIdx)]);
        }
        return;
      }
      if (btn.hasAttribute('data-w5-jump-cert')) {
        core.SoundFX.play('click');
        if (certPanel && typeof certPanel.scrollIntoView === 'function') {
          certPanel.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' });
        }
        if (certPanel) {
          var certFocus = certPanel.querySelector('[data-student-name-input], [data-btn-retry], button, input');
          if (certFocus && !certFocus.disabled && typeof certFocus.focus === 'function') {
            try {
              certFocus.focus({ preventScroll: true });
            } catch (_cfErr) {
              certFocus.focus();
            }
          }
        }
        return;
      }

      var task = tasks[state.activeStationIdx];
      if (!task) return;
      var st = state.byId[task.id];

      /* ----- Station 1: Sequencer ----- */
      if (task.type === 'sequencer') {
        var chunk = task.chunks[Math.min(st.activeChunkIdx, task.chunks.length - 1)];
        if (btn.hasAttribute('data-w5-bank-step')) {
          var stepId = btn.getAttribute('data-w5-bank-step');
          var emptyIdx = st.slots.indexOf(null);
          if (emptyIdx !== -1) {
            st.slots[emptyIdx] = stepId;
            st.wrongSlots[emptyIdx] = false;
            st.hintedStepId = null;
            core.SoundFX.play('click');
            renderAll('inspect', ['[data-w5-bank-step]', '[data-w5-seq-check]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-slot-empty')) {
          core.SoundFX.play('inspect');
          core.HUD.setFeedback(
            'info',
            'Kies een stap uit de bank',
            cfg.level === 1
              ? 'Klik rechts op een stap. Hij komt dan op de lege plek.'
              : 'Klik rechts op een stap in de Stappenbank om deze op de eerstvolgende open plek te plaatsen.'
          );
          return;
        }
        if (btn.hasAttribute('data-w5-move-up')) {
          var uIdx = parseInt(btn.getAttribute('data-w5-move-up'), 10);
          if (!isNaN(uIdx) && uIdx > 0 && !st.lockedSlots[uIdx]) {
            var targetU = -1;
            for (var ui = uIdx - 1; ui >= 0; ui--) {
              if (!st.lockedSlots[ui]) {
                targetU = ui;
                break;
              }
            }
            if (targetU !== -1) {
              var tmpU = st.slots[targetU];
              st.slots[targetU] = st.slots[uIdx];
              st.slots[uIdx] = tmpU;
              delete st.wrongSlots[targetU];
              delete st.wrongSlots[uIdx];
              core.SoundFX.play('click');
              renderAll('inspect', [
                attrSel('data-w5-move-up', targetU),
                attrSel('data-w5-move-down', targetU),
                attrSel('data-w5-remove-slot', targetU)
              ]);
            }
          }
          return;
        }
        if (btn.hasAttribute('data-w5-move-down')) {
          var dIdx = parseInt(btn.getAttribute('data-w5-move-down'), 10);
          if (!isNaN(dIdx) && dIdx >= 0 && dIdx < st.slots.length - 1 && !st.lockedSlots[dIdx]) {
            var targetD = -1;
            for (var di = dIdx + 1; di < st.slots.length; di++) {
              if (!st.lockedSlots[di]) {
                targetD = di;
                break;
              }
            }
            if (targetD !== -1) {
              var tmpD = st.slots[targetD];
              st.slots[targetD] = st.slots[dIdx];
              st.slots[dIdx] = tmpD;
              delete st.wrongSlots[targetD];
              delete st.wrongSlots[dIdx];
              core.SoundFX.play('click');
              renderAll('inspect', [
                attrSel('data-w5-move-down', targetD),
                attrSel('data-w5-move-up', targetD),
                attrSel('data-w5-remove-slot', targetD)
              ]);
            }
          }
          return;
        }
        if (btn.hasAttribute('data-w5-remove-slot')) {
          var rIdx = parseInt(btn.getAttribute('data-w5-remove-slot'), 10);
          if (!st.lockedSlots[rIdx]) {
            st.slots[rIdx] = null;
            st.wrongSlots[rIdx] = false;
            core.SoundFX.play('click');
            renderAll('inspect', ['[data-w5-bank-step]', '[data-w5-slot-empty]', '[data-w5-slot-target]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-seq-clear')) {
          for (var ci = 0; ci < st.slots.length; ci++) {
            if (!st.lockedSlots[ci]) st.slots[ci] = null;
          }
          st.wrongSlots = {};
          core.SoundFX.play('click');
          renderAll('inspect', ['[data-w5-bank-step]', '[data-w5-seq-check]']);
          return;
        }
        if (btn.hasAttribute('data-w5-seq-hint')) {
          if (hintsEnabled && state.hintsLeft > 0) {
            var targetSlot = -1;
            for (var hi = 0; hi < chunk.expectedIds.length; hi++) {
              if (st.slots[hi] !== chunk.expectedIds[hi]) {
                targetSlot = hi;
                break;
              }
            }
            if (targetSlot !== -1) {
              var neededId = chunk.expectedIds[targetSlot];
              var neededStep = resolveStep(curriculum, neededId);
              state.hintsLeft -= 1;
              st.hintedStepId = neededId;
              core.SoundFX.play('inspect');
              core.HUD.setFeedback(
                'info',
                'Hint voor stap ' + neededStep.step,
                cfg.level === 1
                  ? 'Op plek ' + neededStep.step + ' hoort: ' + neededStep.title + '.'
                  : 'Op plek ' + neededStep.step + ' hoort "' + neededStep.title + '" (' + neededStep.simpleNl + ').'
              );
              renderAll('inspect', [attrSel('data-w5-bank-step', neededId), '[data-w5-seq-hint]', '[data-w5-seq-check]']);
            }
          }
          return;
        }
        if (btn.hasAttribute('data-w5-seq-check')) {
          if (st.slots.indexOf(null) !== -1) {
            core.SoundFX.play('error');
            core.HUD.setFeedback(
              'warning',
              'Nog niet alle plekken gevuld',
              cfg.level === 1
                ? 'Zet eerst alle stappen op het bord. Klik daarna op Controleer.'
                : 'Plaats eerst alle actiekaarten in de tijdlijn voordat je controleert.'
            );
            return;
          }
          var allMatch = true;
          st.wrongSlots = {};
          for (var si = 0; si < chunk.expectedIds.length; si++) {
            if (st.slots[si] === chunk.expectedIds[si]) {
              st.lockedSlots[si] = true;
            } else {
              allMatch = false;
              st.wrongSlots[si] = true;
            }
          }
          if (allMatch) {
            var wChunk = (task.chunkWeights && task.chunkWeights[st.activeChunkIdx]) || 20;
            st.earnedByChunk[st.activeChunkIdx] = computeUnitScore(wChunk, st.wrongByChunk[st.activeChunkIdx]);
            st.completedChunks.push(chunk.id);
            core.SoundFX.play('success');
            if (st.activeChunkIdx < task.chunks.length - 1) {
              st.activeChunkIdx += 1;
              var nextChunk = task.chunks[st.activeChunkIdx];
              st.slots = new Array(nextChunk.expectedIds.length).fill(null);
              st.lockedSlots = {};
              st.wrongSlots = {};
              st.bankOrder = nextChunk.shuffleOrder.slice();
              st.hintedStepId = null;
              core.HUD.setFeedback('success', 'Deel 1 goed!', chunk.successText, task.ruleRef);
            } else {
              st.done = true;
              core.HUD.setFeedback('success', 'Station 1 voltooid!', chunk.successText, task.ruleRef);
            }
            renderAll('success', ['[data-w5-bank-step]', '[data-w5-next-station]', '[data-w5-jump-cert]']);
          } else {
            st.wrongByChunk[st.activeChunkIdx] += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback(
              'error',
              'Volgorde nog niet helemaal juist',
              cfg.level === 1
                ? 'De groene vakken staan goed. Verplaats de rode vakken met de pijlen.'
                : 'De groene vakken staan vergrendeld op de juiste plek. Gebruik ↑ / ↓ om de rood gemarkeerde stappen goed te zetten (eerst schade stoppen, dan melden!).',
              task.ruleRef
            );
            renderAll('error', ['[data-w5-move-up]', '[data-w5-move-down]', '[data-w5-remove-slot]', '[data-w5-seq-check]']);
          }
          return;
        }
      }

      /* ----- Station 2: 13-Meldpunten Router ----- */
      if (task.type === 'router') {
        var ticket = task.tickets[st.activeTicketIdx];
        var tState = st.tickets[st.activeTicketIdx];

        if (
          btn.hasAttribute('data-w5-ticket-tab') ||
          btn.hasAttribute('data-w5-next-ticket') ||
          btn.hasAttribute('data-w5-prev-ticket')
        ) {
          var newTIdx = parseInt(
            btn.getAttribute('data-w5-ticket-tab') ||
            btn.getAttribute('data-w5-next-ticket') ||
            btn.getAttribute('data-w5-prev-ticket'),
            10
          );
          if (!isNaN(newTIdx) && newTIdx >= 0 && newTIdx < task.tickets.length) {
            st.activeTicketIdx = newTIdx;
            st.activeFilter = 'all';
            core.SoundFX.play('click');
            var toneEvt = task.tickets[newTIdx].tone === 'care' ? 'care' : 'inspect';
            renderAll(toneEvt, [attrSel('data-w5-ticket-tab', newTIdx)]);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-clue-id')) {
          var clueId = btn.getAttribute('data-w5-clue-id');
          tState.inspectedClues[clueId] = !tState.inspectedClues[clueId];
          core.SoundFX.play('inspect');
          renderAll(ticket.tone === 'care' ? 'care' : 'inspect', [attrSel('data-w5-clue-id', clueId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-agency-filter')) {
          var filterVal = btn.getAttribute('data-w5-agency-filter');
          st.activeFilter = filterVal;
          core.SoundFX.play('click');
          renderAll(ticket.tone === 'care' ? 'care' : 'inspect', [attrSel('data-w5-agency-filter', filterVal)]);
          return;
        }
        if (btn.hasAttribute('data-w5-agency')) {
          var agId = btn.getAttribute('data-w5-agency');
          var pos = tState.selectedAgencies.indexOf(agId);
          if (pos === -1) tState.selectedAgencies.push(agId);
          else tState.selectedAgencies.splice(pos, 1);
          core.SoundFX.play('click');
          renderAll(ticket.tone === 'care' ? 'care' : 'inspect', [attrSel('data-w5-agency', agId), '[data-w5-route-submit]']);
          return;
        }
        if (btn.hasAttribute('data-w5-ticket-action')) {
          var actId = btn.getAttribute('data-w5-ticket-action');
          if (ticket.actionMode === 'single') {
            tState.selectedActions = [actId];
          } else {
            var aPos = tState.selectedActions.indexOf(actId);
            if (aPos === -1) tState.selectedActions.push(actId);
            else tState.selectedActions.splice(aPos, 1);
          }
          core.SoundFX.play('click');
          renderAll(ticket.tone === 'care' ? 'care' : 'inspect', [attrSel('data-w5-ticket-action', actId), '[data-w5-route-submit]']);
          return;
        }
        if (btn.hasAttribute('data-w5-route-clear')) {
          tState.selectedAgencies = [];
          tState.selectedActions = [];
          core.SoundFX.play('click');
          renderAll('inspect', ['[data-w5-route-clear]', '[data-w5-agency]']);
          return;
        }
        if (btn.hasAttribute('data-w5-ticket-hint')) {
          if (hintsEnabled && state.hintsLeft > 0 && ticket.hint) {
            state.hintsLeft -= 1;
            core.SoundFX.play('inspect');
            core.HUD.setFeedback('info', 'Hint bij ' + ticket.code, ticket.hint);
            renderAll('inspect', ['[data-w5-ticket-hint]', '[data-w5-agency]', '[data-w5-route-submit]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-route-submit')) {
          var reqActions = [];
          var wrongReason = '';
          for (var ai = 0; ai < ticket.actions.length; ai++) {
            var actObj = ticket.actions[ai];
            if (actObj.correct) reqActions.push(actObj.id);
            else if (tState.selectedActions.indexOf(actObj.id) !== -1 && !wrongReason) {
              wrongReason = actObj.wrongReason || '';
            }
          }

          var agenciesOk = arraysMatchAsSets(tState.selectedAgencies, ticket.requiredAgencies);
          var actionsOk = arraysMatchAsSets(tState.selectedActions, reqActions);

          if (agenciesOk && actionsOk) {
            tState.solved = true;
            tState.earned = computeUnitScore(task.unitWeight, tState.wrongAttempts);
            var allSolved = st.tickets.every(function (x) { return x.solved; });
            if (allSolved) st.done = true;
            core.SoundFX.play('success');
            core.HUD.setFeedback(
              'success',
              'Ticket ' + ticket.code + ' juist gerouteerd!',
              ticket.feedbackSuccess,
              ticket.feedbackRule
            );
            renderAll('success', ['[data-w5-next-ticket]', '[data-w5-next-station]', '[data-w5-jump-cert]', attrSel('data-w5-ticket-tab', st.activeTicketIdx)]);
          } else {
            tState.wrongAttempts += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            var diagMsg = '';
            if (!agenciesOk && !actionsOk) {
              diagMsg = wrongReason || (cfg.level === 1
                ? 'Controleer jouw meldpunten én de veilige actie.'
                : 'Controleer zowel de gekozen meldpunten (' + ticket.agencyPrompt + ') als de directe veilige actie.');
            } else if (!agenciesOk) {
              diagMsg = cfg.level === 1
                ? 'De actie klopt. Kijk nog even naar de juiste meldpunten.'
                : 'De directe actie klopt, maar de gekozen meldpunten nog niet precies (' + ticket.agencyPrompt + ').';
            } else {
              diagMsg = wrongReason || (cfg.level === 1
                ? 'De meldpunten kloppen. Kies nu nog de veilige actie.'
                : 'De meldpunten kloppen! Pas alleen nog de directe veilige actie aan (' + ticket.actionPrompt + ').');
            }
            core.HUD.setFeedback('error', 'Nog niet helemaal juist', diagMsg, ticket.feedbackRule);
            renderAll('error', ['[data-w5-route-submit]', '[data-w5-agency]']);
          }
          return;
        }
      }

      /* ----- Station 3A: AVG Redaction ----- */
      if (task.type === 'redaction') {
        if (btn.hasAttribute('data-w5-redact-field')) {
          var fId = btn.getAttribute('data-w5-redact-field');
          st.redacted[fId] = !st.redacted[fId];
          delete st.fieldEval[fId];
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-redact-field', fId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-watermark')) {
          st.watermarkApplied = !st.watermarkApplied;
          core.SoundFX.play('click');
          renderAll('inspect', ['[data-w5-watermark]']);
          return;
        }
        if (btn.hasAttribute('data-w5-redact-reset')) {
          st.redacted = {};
          st.fieldEval = {};
          st.watermarkApplied = false;
          core.SoundFX.play('click');
          renderAll('inspect', ['[data-w5-redact-reset]', '[data-w5-redact-field]']);
          return;
        }
        if (btn.hasAttribute('data-w5-redact-hint')) {
          if (hintsEnabled && state.hintsLeft > 0 && task.hint) {
            state.hintsLeft -= 1;
            core.SoundFX.play('inspect');
            core.HUD.setFeedback('info', 'Hint AVG-afscherming', task.hint);
            renderAll('inspect', ['[data-w5-redact-hint]', '[data-w5-redact-field]', '[data-w5-redact-check]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-redact-check')) {
          var allOk = true;
          var firstIssue = '';
          st.fieldEval = {};
          for (var ri = 0; ri < task.fields.length; ri++) {
            var rf = task.fields[ri];
            var isRedacted = Boolean(st.redacted[rf.id]);
            if (isRedacted === rf.mustRedact) {
              st.fieldEval[rf.id] = 'ok';
            } else {
              allOk = false;
              st.fieldEval[rf.id] = 'err';
              if (!firstIssue) firstIssue = rf.label + ': ' + rf.reason;
            }
          }
          if (task.watermarkRequired && !st.watermarkApplied) {
            allOk = false;
            if (!firstIssue) {
              firstIssue = 'Zet ook het KopieID-watermerk op de ID-kaart!';
            }
          }
          if (allOk) {
            st.done = true;
            st.earned = computeUnitScore(task.weight, st.wrongAttempts);
            core.SoundFX.play('success');
            core.HUD.setFeedback('success', 'AVG-afscherming goedgekeurd!', task.feedbackSuccess, task.feedbackRule);
            renderAll('success', ['[data-w5-next-station]', '[data-w5-jump-cert]', attrSel('data-w5-station-tab', state.activeStationIdx)]);
          } else {
            st.wrongAttempts += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback('error', 'Controleer de afscherming', firstIssue, task.feedbackRule);
            renderAll('error', ['[data-w5-redact-check]', '[data-w5-redact-field]']);
          }
          return;
        }
      }

      /* ----- Station 3B: Spookfactuur IBAN Audit ----- */
      if (task.type === 'invoice') {
        if (btn.hasAttribute('data-w5-invoice-field')) {
          var invId = btn.getAttribute('data-w5-invoice-field');
          st.flagged[invId] = !st.flagged[invId];
          delete st.fieldEval[invId];
          core.SoundFX.play('inspect');
          renderAll('inspect', [attrSel('data-w5-invoice-field', invId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-invoice-hint')) {
          if (hintsEnabled && state.hintsLeft > 0 && task.hint) {
            state.hintsLeft -= 1;
            core.SoundFX.play('inspect');
            core.HUD.setFeedback('info', 'Hint Spookfactuur', task.hint);
            renderAll('inspect', ['[data-w5-invoice-hint]', '[data-w5-invoice-field]', '[data-w5-invoice-check]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-invoice-check')) {
          var invOk = true;
          var invIssue = '';
          st.fieldEval = {};
          for (var ii = 0; ii < task.invoice.fields.length; ii++) {
            var inf = task.invoice.fields[ii];
            var fl = Boolean(st.flagged[inf.id]);
            if (fl === inf.tampered) {
              if (inf.tampered) st.fieldEval[inf.id] = 'ok';
            } else {
              invOk = false;
              st.fieldEval[inf.id] = 'err';
              if (!invIssue) invIssue = inf.label + ': ' + inf.reason;
            }
          }
          if (invOk) {
            st.inspectDone = true;
            st.earnedInspect = computeUnitScore(task.weightInspect, st.wrongInspect);
            core.SoundFX.play('success');
            core.HUD.setFeedback(
              'success',
              'Alle verdachte factuurvelden gevonden!',
              cfg.level === 1
                ? 'Goed gezien! Kies nu hieronder de veilige vervolgactie.'
                : 'Alle manipulaties zijn ontmaskerd. Kies nu hieronder (Stap 2) de veilige verificatieactie.',
              task.feedbackRule
            );
            renderAll('success', ['[data-w5-verify-action]']);
          } else {
            st.wrongInspect += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback('error', 'Vergelijk nauwkeurig met het register', invIssue, task.feedbackRule);
            renderAll('error', ['[data-w5-invoice-check]', '[data-w5-invoice-field]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-verify-action')) {
          var vaId = btn.getAttribute('data-w5-verify-action');
          st.chosenVerifyId = vaId;
          var chosen = null;
          for (var vi = 0; vi < task.verifyActions.length; vi++) {
            if (task.verifyActions[vi].id === vaId) chosen = task.verifyActions[vi];
          }
          if (!chosen) return;
          if (chosen.correct) {
            st.verifyDone = true;
            st.done = true;
            st.earnedVerify = computeUnitScore(task.weightVerify, st.wrongVerify);
            core.SoundFX.play('success');
            core.HUD.setFeedback('success', 'Spookfactuur veilig geblokkeerd!', chosen.feedback, task.feedbackRule);
            renderAll('success', ['[data-w5-next-station]', '[data-w5-jump-cert]', attrSel('data-w5-station-tab', state.activeStationIdx)]);
          } else {
            st.wrongVerify += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback('error', 'Onveilige actie!', chosen.feedback, task.feedbackRule);
            renderAll('error', [attrSel('data-w5-verify-action', vaId)]);
          }
          return;
        }
      }

      /* ----- Station 4 (N3): BPV Escalation ----- */
      if (task.type === 'bpv-escalation') {
        if (btn.hasAttribute('data-w5-bpv-colleague')) {
          var cid = btn.getAttribute('data-w5-bpv-colleague');
          st.colleagueSelected[cid] = !st.colleagueSelected[cid];
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-bpv-colleague', cid)]);
          return;
        }
        if (btn.hasAttribute('data-w5-bpv-check-colleague')) {
          var cOk = true;
          var cMsg = '';
          for (var ci2 = 0; ci2 < task.colleagueCase.options.length; ci2++) {
            var co = task.colleagueCase.options[ci2];
            var cs = Boolean(st.colleagueSelected[co.id]);
            if (cs !== co.correct) {
              cOk = false;
              if (cs && !co.correct && co.wrongReason && !cMsg) cMsg = co.wrongReason;
            }
          }
          if (cOk) {
            st.colleagueDone = true;
            st.earnedColleague = computeUnitScore(task.weightColleague, st.wrongColleague);
            if (st.colleagueDone && st.cleanupDone) st.done = true;
            core.SoundFX.play('success');
            core.HUD.setFeedback('success', 'Deel 4A opgelost!', task.colleagueCase.feedbackSuccess, task.feedbackRule);
            renderAll('success', ['[data-w5-bpv-cleanup]', '[data-w5-next-station]', '[data-w5-jump-cert]', attrSel('data-w5-station-tab', state.activeStationIdx)]);
          } else {
            st.wrongColleague += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback(
              'error',
              'Controleer je collega-reactie',
              cMsg || 'Selecteer exact de 2 constructieve reacties die steun bieden én direct ICT/begeleider inschakelen.',
              task.feedbackRule
            );
            renderAll('error', ['[data-w5-bpv-check-colleague]', '[data-w5-bpv-colleague]']);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-bpv-cleanup')) {
          var clId = btn.getAttribute('data-w5-bpv-cleanup');
          st.cleanupSelected[clId] = !st.cleanupSelected[clId];
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-bpv-cleanup', clId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-bpv-check-cleanup')) {
          var clOk = true;
          var clMsg = '';
          for (var cli = 0; cli < task.cleanupPanel.actions.length; cli++) {
            var ca2 = task.cleanupPanel.actions[cli];
            var cas = Boolean(st.cleanupSelected[ca2.id]);
            if (cas !== ca2.correct) {
              clOk = false;
              if (cas && !ca2.correct && ca2.wrongReason && !clMsg) clMsg = ca2.wrongReason;
            }
          }
          if (clOk) {
            st.cleanupDone = true;
            st.earnedCleanup = computeUnitScore(task.weightCleanup, st.wrongCleanup);
            if (st.colleagueDone && st.cleanupDone) st.done = true;
            core.SoundFX.play('success');
            core.HUD.setFeedback('success', 'Account opgeschoond!', task.cleanupPanel.feedbackSuccess, task.feedbackRule);
            renderAll('success', ['[data-w5-next-station]', '[data-w5-jump-cert]', '[data-w5-bpv-colleague]', attrSel('data-w5-station-tab', state.activeStationIdx)]);
          } else {
            st.wrongCleanup += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback(
              'error',
              'Opschoonacties nog niet compleet',
              clMsg || 'Activeer alle 5 vereiste herstelacties (checkjehack.nl, doorstuurregel, sessie, wachtwoordzin+2FA, ICT-melding) en bewaar het bewijs!',
              task.feedbackRule
            );
            renderAll('error', ['[data-w5-bpv-check-cleanup]', '[data-w5-bpv-cleanup]']);
          }
          return;
        }
      }

      /* ----- Station 4A (N4): Collega Meldcultuur Coaching ----- */
      if (task.type === 'coaching') {
        var cCaseObj = task.cases[st.activeCaseIdx];
        var cSt = st.cases[st.activeCaseIdx];

        if (btn.hasAttribute('data-w5-coach-tab') || btn.hasAttribute('data-w5-next-coach')) {
          var newCIdx = parseInt(
            btn.getAttribute('data-w5-coach-tab') || btn.getAttribute('data-w5-next-coach'),
            10
          );
          if (!isNaN(newCIdx) && newCIdx >= 0 && newCIdx < task.cases.length) {
            st.activeCaseIdx = newCIdx;
            core.SoundFX.play('click');
            renderAll('inspect', [attrSel('data-w5-coach-tab', newCIdx)]);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-coach-opt')) {
          var coId = btn.getAttribute('data-w5-coach-opt');
          cSt.selected[coId] = !cSt.selected[coId];
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-coach-opt', coId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-coach-check')) {
          var coachOk = true;
          var coachErr = '';
          for (var m = 0; m < cCaseObj.options.length; m++) {
            var mOpt = cCaseObj.options[m];
            var mSel = Boolean(cSt.selected[mOpt.id]);
            if (mSel !== mOpt.correct) {
              coachOk = false;
              if (mSel && !mOpt.correct && mOpt.wrongReason && !coachErr) coachErr = mOpt.wrongReason;
            }
          }
          if (coachOk) {
            cSt.solved = true;
            cSt.earned = computeUnitScore(task.unitWeight, cSt.wrongAttempts);
            if (st.cases.every(function (x) { return x.solved; })) {
              st.done = true;
            }
            core.SoundFX.play('success');
            core.HUD.setFeedback('success', 'Coaching-aanpak goedgekeurd!', cCaseObj.feedbackSuccess, task.feedbackRule);
            renderAll('success', ['[data-w5-next-coach]', '[data-w5-next-station]', '[data-w5-jump-cert]', attrSel('data-w5-coach-tab', st.activeCaseIdx)]);
          } else {
            cSt.wrongAttempts += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            core.HUD.setFeedback(
              'error',
              'Coaching-aanpak nog niet compleet',
              coachErr || cCaseObj.prompt,
              task.feedbackRule
            );
            renderAll('error', ['[data-w5-coach-check]', '[data-w5-coach-opt]']);
          }
          return;
        }
      }

      /* ----- Station 4B (N4): AVG 72-uur AP Triage ----- */
      if (task.type === 'ap-triage') {
        var dos = task.dossiers[st.activeDossierIdx];
        var dSt = st.dossiers[st.activeDossierIdx];

        if (btn.hasAttribute('data-w5-ap-tab') || btn.hasAttribute('data-w5-next-ap')) {
          var newDIdx = parseInt(
            btn.getAttribute('data-w5-ap-tab') || btn.getAttribute('data-w5-next-ap'),
            10
          );
          if (!isNaN(newDIdx) && newDIdx >= 0 && newDIdx < task.dossiers.length) {
            st.activeDossierIdx = newDIdx;
            core.SoundFX.play('click');
            renderAll('inspect', [attrSel('data-w5-ap-tab', newDIdx)]);
          }
          return;
        }
        if (btn.hasAttribute('data-w5-ap-toggle')) {
          var tKey = btn.getAttribute('data-w5-ap-toggle');
          dSt.toggles[tKey] = !dSt.toggles[tKey];
          core.SoundFX.play('inspect');
          renderAll('inspect', [attrSel('data-w5-ap-toggle', tKey)]);
          return;
        }
        if (btn.hasAttribute('data-w5-ap-decision')) {
          var decId = btn.getAttribute('data-w5-ap-decision');
          dSt.selectedDecision = decId;
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-ap-decision', decId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-ap-chain')) {
          var chId = btn.getAttribute('data-w5-ap-chain');
          dSt.selectedChain = chId;
          core.SoundFX.play('click');
          renderAll('inspect', [attrSel('data-w5-ap-chain', chId)]);
          return;
        }
        if (btn.hasAttribute('data-w5-ap-check')) {
          var togglesOk =
            Boolean(dSt.toggles.personalData) === Boolean(dos.expectedToggles.personalData) &&
            Boolean(dSt.toggles.sensitiveData) === Boolean(dos.expectedToggles.sensitiveData) &&
            Boolean(dSt.toggles.rightsRisk) === Boolean(dos.expectedToggles.rightsRisk);

          var chosenDec = null;
          for (var di2 = 0; di2 < dos.decisions.length; di2++) {
            if (dos.decisions[di2].id === dSt.selectedDecision) chosenDec = dos.decisions[di2];
          }
          var chosenCh = null;
          for (var chi = 0; chi < dos.chainActions.length; chi++) {
            if (dos.chainActions[chi].id === dSt.selectedChain) chosenCh = dos.chainActions[chi];
          }

          var decOk = Boolean(chosenDec && chosenDec.correct);
          var chainOk = Boolean(chosenCh && chosenCh.correct);

          if (togglesOk && decOk && chainOk) {
            dSt.solved = true;
            dSt.earned = computeUnitScore(task.unitWeight, dSt.wrongAttempts);
            if (st.dossiers.every(function (x) { return x.solved; })) {
              st.done = true;
            }
            core.SoundFX.play('success');
            core.HUD.setFeedback('success', 'Dossier ' + dos.code + ' goedgekeurd!', dos.feedbackSuccess, task.feedbackRule);
            renderAll('success', ['[data-w5-next-ap]', '[data-w5-next-station]', '[data-w5-jump-cert]', attrSel('data-w5-ap-tab', st.activeDossierIdx)]);
          } else {
            dSt.wrongAttempts += 1;
            core.HUD.incrementErrors();
            core.SoundFX.play('error');
            var apErr = '';
            if (!togglesOk) {
              apErr = 'Controleer eerst de 3 AVG-risicoschakelaars bij Stap 1 (zijn er daadwerkelijk persoonsgegevens gelekt of geraakt?).';
            } else if (!decOk) {
              apErr = (chosenDec && chosenDec.wrongReason) || 'Kies het juiste AP 72-uur en betrokkenen-besluit bij Stap 2.';
            } else {
              apErr = (chosenCh && chosenCh.wrongReason) || 'Kies de juiste keten- of crisisactie bij Stap 3.';
            }
            core.HUD.setFeedback('error', 'Beoordeling ' + dos.code + ' aanpassen', apErr, task.feedbackRule);
            renderAll('error', ['[data-w5-ap-check]', '[data-w5-ap-toggle]']);
          }
          return;
        }
      }
    }

    function resetGame() {
      if (certPanel) {
        core.Certificate.hide(certPanel);
      }
      core.HUD.resetErrors();
      core.HUD.setScore(0);
      core.HUD.setProgress(0, tasks.length);
      state = createInitialState();
      mountShell();
      renderAll('init');
      core.HUD.setFeedback(
        'info',
        'Praktijkexamen gestart',
        cfg.level === 1
          ? 'Begin bij Station 1. Zet eerst stap 1 tot 4 op volgorde.'
          : 'Werk alle ' + tasks.length + ' stations op de Cyber Response Desk door. Behaal minimaal 80% voor je ROC van Amsterdam Certificaat.',
        cfg.themeRule
      );
    }

    /* Wire single delegated listener & telemetry handle safely (idempotent even on re-init) */
    destroyTelemetry();
    if (typeof root.__w5ClickHandler === 'function') {
      root.removeEventListener('click', root.__w5ClickHandler);
    }
    root.__w5ClickHandler = handleRootClick;
    root.addEventListener('click', handleRootClick);

    core.HUD.onReset(resetGame);
    resetGame();
  };
})();
