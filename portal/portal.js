/* ==========================================================================
   ROC van Amsterdam (Alle mbo-colleges) Portal & Teacher Hub Runtime
   Cyber Awareness MBO (Niveaus 1–4) | Features F13 & F14
   Classic Zero-CDN Script (HTTP, HTTPS, file://) — Zero Network Requests, Zero ES Modules
   ========================================================================== */
(function () {
  'use strict';

  var GITHUB_PAGES_BASE_URL = 'https://meuwsene-rocva.github.io/Cyber-awareness';
  var VALID_TABS = ['lessen', 'uitleg', 'gebeurtenissen', 'paspoort'];

  /* Per-level leerdoelen mirrored verbatim from src/weeks/w{1..5}/manifest.json
     so file:// offline delivery works completely offline with zero network calls. */
  var WEEK_LEVEL_LEERDOELEN = {
    'n1-w1': [
      'Herkennen: je ziet neppe sms\'jes, mails en QR-stickers.',
      'Voorkomen: je klikt niet zomaar op een link.',
      'Handelen: je vraagt hulp of belt zelf je bank.'
    ],
    'n2-w1': [
      'Herkennen: je ontmaskert phishingmails, pakket-smishing, valse facturen en QR-stickers op basis van concrete sporen.',
      'Voorkomen: je controleert domeinen en QR-doelen met check.veiliginternetten.nl / checkjelinkje.nl voordat je handelt.',
      'Handelen: je kiest de juiste route (veilig afhandelen, blokkeren, melden bij stagebegeleider, bank of Fraudehelpdesk).'
    ],
    'n3-w1': [
      'Herkennen: je ontmaskert AI-gepolijste phishing (nul spelfouten!), lookalike-domeinen, macro-bijlagen (.docm) en BPV-quishing.',
      'Voorkomen: je herkent en blokkeert fysieke social engineering (tailgating, USB-baiting, ontgrendeld scherm) aan de receptie.',
      'Handelen: je escaleert zonder schaamte bij ICT-helpdesk en verifieert verzoeken altijd via een onafhankelijk kanaal.'
    ],
    'n4-w1': [
      'Herkennen: je beoordeelt SMTP-authenticatie (SPF, DKIM, DMARC, Return-Path), B2B-quishing en CEO-fraude/spookfacturen.',
      'Voorkomen: je past het 4-ogenprincipe, interne IBAN-verificatie en uit-band terugbellen toe bij financiële en bestuurlijke druk.',
      'Handelen: je coacht een getroffen collega zonder schaamte (meldcultuur) en escaleert forensisch zuiver richting ICT/SOC.'
    ],
    'n1-w2': [
      'Herkennen: je ziet wanneer een wachtwoord te makkelijk is.',
      'Voorkomen: je maakt een sterke zin en zet 2FA aan.',
      'Handelen: je vergrendelt je schoolcomputer en beschermt je BSN.'
    ],
    'n2-w2': [
      'Herkennen: zwakke/hergebruikte wachtwoorden, 2FA-codescams en risico\'s van ID uitlenen herkennen.',
      'Voorkomen: een sterke wachtwoordzin (≥24 tekens) en unieke wachtwoorden in een wachtwoordmanager gebruiken en 2FA veilig koppelen.',
      'Handelen: je stage-pc opschonen, een veilige KopieID met BSN-afscherming en watermerk maken en weten wanneer je CMI of Politie meldt.'
    ],
    'n3-w2': [
      'Herkennen: korte complexiteit, bekende citaat-valkuilen, MFA push-bombing, vreemde actieve sessies en kwaadaardige e-maildoorstuurregels signaleren.',
      'Voorkomen: een ≥30-tekens wachtwoordzin bouwen, overstappen op Number-Matching/Passkeys (FIDO2) en pasfoto + BSN/docnr/MRZ afschermen via KopieID.',
      'Handelen: een gekaapt account systematisch herstellen (checkjehack.nl, sessies, doorstuurregels, herstelmail) en ID-misbruik melden bij CMI (088-900 1000) en Politie (0900-8844).'
    ],
    'n4-w2': [
      'Herkennen: structurele IAM-zwaktes zoals open RDP, zwak wachtwoordbeleid (Welkom2020), over-brede RBAC-exportrechten (GGD) en ontbrekende M365-hardening (Politie NL) identificeren.',
      'Voorkomen: NCSC-wachtwoordbeleid (≥30 tekens + kluis + FIDO2), VPN/jump-host RDP-hardening, GAL-beperking en minimale rechten (least privilege) inrichten.',
      'Handelen: AVG-dataminimalisatie via KopieID borgen en de wettelijke 72-uursmeldplicht bij de Autoriteit Persoonsgegevens (AP) plus CMI/Politie toepassen.'
    ],
    'n1-w3': [
      'Herkennen: Je ziet neppe appjes, nepshops en geldezel-trucs.',
      'Voorkomen: Je geeft nooit geld, codes of je pinpas.',
      'Handelen: Je belt eerst zelf terug. Je vraagt meteen hulp.'
    ],
    'n2-w3': [
      'Herkennen: Je doorziet bankhelpdeskfraude (AnyDesk/nepkoerier/victim coaching), hulpvraagfraude, nepwebshops, heling, geldezel-DM\'s en nepvacatures.',
      'Voorkomen: Je test keurmerken, gebruikt check.veiliginternetten.nl, politie.nl/checkdeverkoper en stopheling.nl, en spreekt een familie-codewoord af.',
      'Handelen: Je hangt direct op, belt zelf het opgeslagen nummer of je bank, belt 112 bij lopende fraude en meldt bij Fraudehelpdesk en Politie.'
    ],
    'n3-w3': [
      'Herkennen: Je spot AI-stemklonen via golfvorm-anomalieën, ontmaskert EBA address poisoning in midden-tekens en herkent crypto rug pulls, recovery scams en zakelijke BPV-fraude.',
      'Voorkomen: Je verifieert betalingen out-of-band, controleert AFM-registers, beschermt je herstelzin (seed phrase) en test keurmerken en zakelijke verkopers.',
      'Handelen: Je verbreekt verdachte gesprekken, waarschuwt je BPV-begeleider, wijst recovery scams af en kent de EBA-herstelstappen en Nederlandse meldpunten.'
    ],
    'n4-w3': [
      'Herkennen: Je analyseert forensisch een Arup-achtige CFO-deepfake videocall, multi-transactie address poisoning (hex & IBAN), .docm-macro\'s en recovery scams.',
      'Voorkomen: Je ontwerpt organisatorische betaalcontroles (4-ogenprincipe, out-of-band terugbelprotocol, verbod op externe AnyDesk/TeamViewer/LogMeIn en leveranciers-whitelisting).',
      'Handelen & Coachen (CS4.1.11, CS4.2.18): Je begeleidt een kwetsbare stagiair zonder schaamte (meldcultuur), legt HALT/EBA-gevolgen uit en routeert direct naar 112, bank, Politie, AFM en Fraudehelpdesk.'
    ],
    'n1-w4': [
      'Herkennen: je ziet nep-wifi, oude updates en een gevonden USB.',
      'Voorkomen: je kiest veilige wifi en sluit je scherm af.',
      'Handelen: trek de kabel los. Maak een foto en bel hulp.'
    ],
    'n2-w4': [
      'Herkennen: je herkent onveilige gast-wifi, achterstallige updates (kassa, router, deurbel) en een gevonden USB-stick op de winkelvloer.',
      'Voorkomen: je schakelt over op Publicroam/hotspot, vergrendelt schermen en stelt een offline 3-2-1 back-up in.',
      'Handelen: je koppelt een besmette kassa direct los, maakt een bewijsfoto, weigert losgeld, checkt nomoreransom.org en herstelt vanaf offline back-up.'
    ],
    'n3-w4': [
      'Herkennen: je signaleert BYOD-risico\'s (1-op-4 werkgevers), Evil Twin-wifi, wachtwoordnotities, USB-baiting en recovery scams.',
      'Voorkomen: je combineert Publicroam/hotspot met bedrijfs-VPN, privacyfilter, clean desk, IoT-updates en een offline 3-2-1 back-up.',
      'Handelen: je isoleert meerdere knooppunten tijdens een ransomware-uitbraak, schakelt over op TU/e out-of-band Signal/WhatsApp-communicatie en herstelt veilig via nomoreransom.org & 3-2-1 back-up.'
    ],
    'n4-w4': [
      'Herkennen: je auditeert SMBv1/MS17-010-risico\'s, verouderde ketencomponenten (DigiNotar/NotPetya), BYOD-gaten (1-op-4) en dubbele afpersing.',
      'Voorkomen: je richt MDM/BYOD-beleid, VPN+Publicroam, Clean Desk, USB-quarantaine en een air-gapped 3-2-1 kluis in.',
      'Handelen: je voert SOC VLAN-segmentatie uit onder actieve lateral movement, coacht collega\'s via TU/e out-of-band comms zonder schaamte en activeert tijdig de AVG 72-uurs AP-meldplicht.'
    ],
    'n1-w5': [
      'Herkennen: Je ziet wanneer een rekening of bericht nep is.',
      'Voorkomen: Je schermt je BSN en pasfoto af op een kopie.',
      'Handelen: Je zet de 8 hulpstappen in de juiste volgorde.',
      'Melden: Je kiest het juiste meldpunt. Je schaamt je nooit.'
    ],
    'n2-w5': [
      'Herkennen: Je spot spookfacturen (gewijzigd IBAN, vals domein, verkeerd telefoonnummer) en online fraude.',
      'Voorkomen: Je past AVG-dataminimalisatie toe op stageformulieren en herkent geldezel- en hackrisico\'s (HALT / ChangeYourGame).',
      'Handelen: Je voert het vaste 8-stappenplan in de juiste volgorde uit en koppelt incidenten aan de 13 officiële Nederlandse meldpunten.',
      'Welzijn: Je helpt een vriend bij sextortion zonder schaamte (\'Het is nooit jouw schuld\') via Helpwanted.nl, Politie Zeden, Meldknop.nl en Slachtofferhulp.'
    ],
    'n3-w5': [
      'Herkennen: Je ontmaskert foutloze AI-phishing, spookfacturen (Pathé/Bol.com) en signalen van accountovername op je stageplek.',
      'Voorkomen: Je minimaliseert persoonsgegevens in BPV-klantexports volgens de AVG en controleert facturen via het eigen crediteurenregister.',
      'Handelen: Je past het 8-stappenplan toe bij een BPV-incident, schoont een gekaapt account op (checkjehack.nl, sessies, doorstuurregels, 2FA) en routeert naar de 13 meldpunten.',
      'Welzijn: Je ondersteunt collega\'s en omstanders bij sextortion en phishing-fouten zonder schaamte (Helpwanted.nl, Zeden 0900-8844, Meldknop.nl, Slachtofferhulp 0900-0101).'
    ],
    'n4-w5': [
      'Herkennen: Je identificeert geavanceerde CEO-fraude (Pathé/Crelan), recovery scams, dubbele ransomware-afpersing (KNVB) en M365-accountovername (Politie NL).',
      'Voorkomen: Je handhaaft AVG-dataminimalisatie en NEN 7510-bescherming op bijzondere persoonsgegevens (Clinical Diagnostics / GGD) en past het 4-ogenprincipe toe.',
      'Handelen: Je coördineert het 8-stappenplan, routeert 6 complexe SOC-incidenten (incl. No More Ransom en AP binnen 72 uur) en beoordeelt de AVG 72-uursmeldplicht.',
      'Leiden & Welzijn: Je bouwt een veilige meldcultuur zonder schaamte, coacht collega\'s (incl. ChangeYourGame voor jong hacktalent) en vangt sextortion-meldingen zorgvuldig en vertrouwelijk op.'
    ]
  };

  var LEVEL_SHORT_SUBTITLES = {
    1: 'Entree · 1F · Hulp & voorlezen',
    2: 'Basisberoeps · 2F · MBO Raad A',
    3: 'Vakopleiding · 2F BPV · MBO Raad B',
    4: 'Middenkader · 3F · MBO Raad B–C'
  };

  var LEVEL_STUDY_FOCUS = {
    1: 'Niveau 1 (Entree / 1F): korte, duidelijke stappen in eenvoudig Nederlands. Gebruik de voorleesknop en de hulpknoppen in elke praktijkgame.',
    2: 'Niveau 2 (Basisberoeps / 2F): praktische digitale weerbaarheid voor privé, school en eerste stage (MBO Raad Niveau A, SBB K0022).',
    3: 'Niveau 3 (Vakopleiding / 2F–BPV): zelfstandig werken op stage en werkplek, inclusief foutloze AI-phishing, BYOD, KopieID en account-herstel (MBO Raad Niveau B).',
    4: 'Niveau 4 (Middenkader / 3F): diepgaande technische en juridische analyse (SMTP, IAM/RBAC, 4-ogenprincipe, SOC-isolatie, AVG 72-uursmeldplicht AP) en collega\'s coachen (MBO Raad Niveau B–C, SBB K0023).'
  };

  var PHASE_META = {
    'schade-stoppen': { label: 'Schade stoppen', cls: 'phase-pill--stop' },
    'melden': { label: 'Melden & Aangifte', cls: 'phase-pill--report' },
    'herstel': { label: 'Herstel & Praten', cls: 'phase-pill--recover' }
  };

  var REGION_LABELS = {
    NL: 'Nederland',
    EU: 'Europa',
    Wereldwijd: 'Wereldwijd'
  };

  var MELDPUNT_CAT_LABELS = {
    spoed: 'Spoed',
    opsporing: 'Politie & Opsporing',
    bank: 'Bank',
    melding: 'Melden & Advies',
    'check-tool': 'Check-tool',
    welzijn: 'Welzijn & Hulp',
    informatie: 'Informatie',
    preventie: 'Preventie',
    herstel: 'Herstel'
  };

  var BURGERSCHAP_LABELS = {
    'politiek-juridisch': 'Politiek-juridisch',
    economisch: 'Economisch',
    'sociaal-maatschappelijk': 'Sociaal-maatschappelijk',
    vitaal: 'Vitaal'
  };

  function getCurriculum() {
    return window.ROCVA_CURRICULUM || null;
  }

  function getCore() {
    return window.ROCvACyber || null;
  }

  function getSVG() {
    return window.ROCvASVG || null;
  }

  function esc(val) {
    var svg = getSVG();
    if (svg && typeof svg.escapeXML === 'function') {
      return svg.escapeXML(val);
    }
    return String(val === null || val === undefined ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function svgIcon(name, size) {
    var svg = getSVG();
    if (svg && typeof svg.icon === 'function') {
      return svg.icon(name, { size: size || 18 });
    }
    return '';
  }

  function svgStatusIcon(kind, size) {
    var svg = getSVG();
    if (svg && typeof svg.getStatusIcon === 'function') {
      return svg.getStatusIcon(kind, { size: size || 18 });
    }
    var s = size || 18;
    var path = kind === 'success'
      ? '<circle cx="12" cy="12" r="9.5"/><path d="M8.2 12.3l2.6 2.6 5.2-5.4"/>'
      : '<polygon points="7.8,2.5 16.2,2.5 21.5,7.8 21.5,16.2 16.2,21.5 7.8,21.5 2.5,16.2 2.5,7.8"/><line x1="9" y1="9" x2="15" y2="15"/><line x1="15" y1="9" x2="9" y2="15"/>';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="' + s + '" height="' + s + '" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + path + '</svg>';
  }

  function playSound(type) {
    var core = getCore();
    if (core && core.SoundFX && typeof core.SoundFX.play === 'function') {
      try {
        core.SoundFX.play(type);
      } catch (_err) {
        // Ignore audio errors on locked contexts
      }
    }
  }

  function formatDutchDate(isoStr) {
    if (!isoStr) {
      return '—';
    }
    var d = new Date(isoStr);
    if (isNaN(d.getTime())) {
      return '—';
    }
    var months = [
      'jan', 'feb', 'mrt', 'apr', 'mei', 'jun',
      'jul', 'aug', 'sep', 'okt', 'nov', 'dec'
    ];
    return d.getDate() + ' ' + months[d.getMonth()] + ' ' + d.getFullYear();
  }

  function formatTodayDutch() {
    return formatDutchDate(new Date().toISOString());
  }

  function parseValidLevel(val) {
    var s = String(val === null || val === undefined ? '' : val).trim();
    if (/^[1-4]$/.test(s)) {
      return parseInt(s, 10);
    }
    return null;
  }

  function extractCallableTel(phoneStr) {
    if (typeof phoneStr !== 'string') {
      return null;
    }
    var trimmed = phoneStr.trim();
    var m = trimmed.match(/^(\+?\d[\d\s\-]{1,18}\d|\d{3,})/);
    if (!m) {
      return null;
    }
    var digits = m[1].replace(/[\s\-]/g, '');
    return digits.length >= 3 ? digits : null;
  }

  function safeUrlSync(paramsToSet) {
    try {
      var proto = window.location && window.location.protocol;
      if (proto !== 'http:' && proto !== 'https:') {
        return;
      }
      if (!window.history || typeof window.history.replaceState !== 'function') {
        return;
      }
      var url = new URL(window.location.href);
      Object.keys(paramsToSet).forEach(function (k) {
        var v = paramsToSet[k];
        if (v === null || v === undefined || v === '') {
          url.searchParams.delete(k);
        } else {
          url.searchParams.set(k, String(v));
        }
      });
      window.history.replaceState(null, '', url.toString());
    } catch (_err) {
      // Ignore history errors in sandboxed/file origins
    }
  }

  /* ------------------------------------------------------------------------
     Custom ROCvA Editorial Inline SVG Illustrations (Zero Purple/Neon Clichés)
     ------------------------------------------------------------------------ */
  function buildHeroPathwaySVG(level, progress) {
    var games = (progress && progress.games) || {};
    var passedCount = 0;
    var nodesHtml = '';
    var connectorsHtml = '';
    var labels = ['W1', 'W2', 'W3', 'W4', 'W5'];
    var subLabels = ['Phishing', 'Accounts', 'Fraude', 'Netwerk', 'Examen'];
    var xs = [102, 160, 218, 276, 334];
    var cy = 74;
    var nodeR = 15.5;

    for (var i = 0; i < 5; i++) {
      var wk = i + 1;
      var rec = games['n' + level + '-w' + wk] || null;
      var isPassed = !!(rec && rec.passed);
      var isAttempted = !!(rec && !rec.passed);
      if (isPassed) {
        passedCount += 1;
      }
      if (i < 4) {
        var lineStroke = isPassed ? '#15803D' : '#B8C3D1';
        connectorsHtml +=
          '<line x1="' + (xs[i] + nodeR) + '" y1="' + cy + '" x2="' + (xs[i + 1] - nodeR) + '" y2="' + cy +
          '" stroke="' + lineStroke + '" stroke-width="3.2" stroke-linecap="round"/>';
      }
      var fill = isPassed ? '#15803D' : (isAttempted ? '#B45309' : '#FFFFFF');
      var stroke = isPassed ? '#116631' : (isAttempted ? '#92400E' : '#768394');
      var textColor = (isPassed || isAttempted) ? '#FFFFFF' : '#1B1918';
      var glyph = isPassed
        ? '<path d="M' + (xs[i] - 5.5) + ' ' + cy + 'L' + (xs[i] - 1.5) + ' ' + (cy + 4) + 'L' + (xs[i] + 5.5) + ' ' + (cy - 4.5) +
          '" fill="none" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        : '<text x="' + xs[i] + '" y="' + (cy + 3.8) + '" text-anchor="middle" fill="' + textColor +
          '" font-family="system-ui, sans-serif" font-size="10.5" font-weight="700">' + labels[i] + '</text>';

      nodesHtml +=
        '<g>' +
        '<circle cx="' + xs[i] + '" cy="' + cy + '" r="' + nodeR + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="2"/>' +
        glyph +
        '<text x="' + xs[i] + '" y="' + (cy + 30) + '" text-anchor="middle" fill="#4A5A6B" font-family="system-ui, sans-serif" font-size="9.5" font-weight="600">' +
        subLabels[i] + '</text>' +
        '</g>';
    }

    var badgeFill = passedCount === 5 ? '#15803D' : '#C8102E';
    return (
      '<svg class="hero-pathway-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 368 140" width="368" height="140" aria-hidden="true" focusable="false">' +
      '<rect x="1" y="1" width="366" height="138" rx="10" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.5"/>' +
      '<rect x="1" y="1" width="366" height="28" rx="10" fill="#1B1918"/>' +
      '<rect x="1" y="19" width="366" height="10" fill="#1B1918"/>' +
      '<rect x="1" y="1" width="366" height="4" fill="#ED1A3B"/>' +
      '<text x="14" y="20" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="10.5" font-weight="700">PRAKTIJKROUTE · NIVEAU ' + level + '</text>' +
      '<rect x="260" y="7" width="98" height="18" rx="9" fill="' + badgeFill + '"/>' +
      '<text x="309" y="19.2" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="9.2" font-weight="700">' + passedCount + ' / 5 GEHAALD</text>' +
      /* Left ROCvA cyber-awareness shield emblem */
      '<g transform="translate(10, 48) scale(0.85)">' +
      '<path d="M32 4L8 12.8V30.4C8 44.6 18.2 55.8 32 60C45.8 55.8 56 44.6 56 30.4V12.8L32 4Z" fill="#ED1A3B"/>' +
      '<path d="M32 9.2L13.2 16V30.1C13.2 41.3 21.1 50.3 32 54.1C42.9 50.3 50.8 41.3 50.8 30.1V16L32 9.2Z" fill="#C8102E"/>' +
      '<path d="M22 32.5L29 39.5L43 24.5" fill="none" stroke="#FFFFFF" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round"/>' +
      '</g>' +
      '<line x1="62" y1="74" x2="82" y2="74" stroke="#DCE2EA" stroke-width="2.5" stroke-dasharray="4 3"/>' +
      connectorsHtml +
      nodesHtml +
      '<text x="16" y="127" fill="#596775" font-family="system-ui, sans-serif" font-size="9.5" font-weight="600">Drempel certificaat: ≥ 80% per praktijkgame</text>' +
      '</svg>'
    );
  }

  function buildWeekIllustrationSVG(weekNum) {
    var frameOpen =
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 112" width="320" height="112" aria-hidden="true" focusable="false">' +
      '<rect x="1" y="1" width="318" height="110" rx="8" fill="#FFFFFF" stroke="#DCE2EA" stroke-width="1.2"/>';
    var frameClose = '</svg>';

    if (weekNum === 1) {
      /* W1: Laptop inbox + smartphone SMS + QR sticker + magnifier */
      return (
        frameOpen +
        '<rect x="14" y="16" width="132" height="78" rx="6" fill="#F4F5F7" stroke="#1B1918" stroke-width="2"/>' +
        '<rect x="14" y="16" width="132" height="16" rx="5" fill="#1B1918"/>' +
        '<circle cx="24" cy="24" r="3" fill="#ED1A3B"/>' +
        '<circle cx="34" cy="24" r="3" fill="#FCD34D"/>' +
        '<circle cx="44" cy="24" r="3" fill="#6EE7B7"/>' +
        '<rect x="24" y="40" width="84" height="8" rx="3" fill="#C8102E"/>' +
        '<rect x="24" y="54" width="110" height="6" rx="3" fill="#B8C3D1"/>' +
        '<rect x="24" y="65" width="94" height="6" rx="3" fill="#B8C3D1"/>' +
        '<rect x="24" y="76" width="58" height="12" rx="4" fill="#FEF1F3" stroke="#C8102E" stroke-width="1"/>' +
        '<text x="53" y="84.5" text-anchor="middle" fill="#C8102E" font-family="system-ui, sans-serif" font-size="7" font-weight="700">CHECK URL</text>' +
        /* Smartphone */
        '<rect x="160" y="12" width="62" height="88" rx="8" fill="#1B1918"/>' +
        '<rect x="165" y="20" width="52" height="70" rx="4" fill="#FFFFFF"/>' +
        '<rect x="170" y="26" width="42" height="16" rx="4" fill="#FEF3C7" stroke="#B45309" stroke-width="1"/>' +
        '<text x="191" y="36.8" text-anchor="middle" fill="#92400E" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">SMS</text>' +
        '<rect x="170" y="48" width="36" height="5" rx="2" fill="#B8C3D1"/>' +
        '<rect x="170" y="57" width="28" height="5" rx="2" fill="#B8C3D1"/>' +
        '<rect x="168" y="68" width="46" height="15" rx="3" fill="#FEE2E2"/>' +
        '<text x="191" y="78" text-anchor="middle" fill="#991B1B" font-family="system-ui, sans-serif" font-size="6.5" font-weight="700">NEP LINK</text>' +
        /* QR frame & Magnifier */
        '<rect x="236" y="18" width="66" height="66" rx="6" fill="#F4F5F7" stroke="#4A5A6B" stroke-width="1.5"/>' +
        '<rect x="244" y="26" width="16" height="16" fill="#1B1918"/>' +
        '<rect x="248" y="30" width="8" height="8" fill="#FFFFFF"/>' +
        '<rect x="278" y="26" width="16" height="16" fill="#1B1918"/>' +
        '<rect x="282" y="30" width="8" height="8" fill="#FFFFFF"/>' +
        '<rect x="244" y="60" width="16" height="16" fill="#1B1918"/>' +
        '<rect x="248" y="64" width="8" height="8" fill="#FFFFFF"/>' +
        '<rect x="266" y="48" width="10" height="10" fill="#1B1918"/>' +
        '<circle cx="282" cy="74" r="16" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="3"/>' +
        '<line x1="293" y1="86" x2="306" y2="99" stroke="#1D4ED8" stroke-width="4" stroke-linecap="round"/>' +
        '<path d="M276 74L280 78L289 69" fill="none" stroke="#15803D" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>' +
        frameClose
      );
    }

    if (weekNum === 2) {
      /* W2: Padlock shield + 2FA 6-digit badge + Dutch ID with BSN black bar */
      return (
        frameOpen +
        /* Shield + Padlock */
        '<path d="M46 14L16 25V51C16 71 28 87 46 95C64 87 76 71 76 51V25L46 14Z" fill="#FEF1F3" stroke="#C8102E" stroke-width="2.5"/>' +
        '<rect x="33" y="49" width="26" height="23" rx="4" fill="#1B1918"/>' +
        '<path d="M38 49V41C38 36 41.5 33 46 33C50.5 33 54 36 54 41V49" fill="none" stroke="#1B1918" stroke-width="3.2"/>' +
        '<circle cx="46" cy="60" r="3" fill="#ED1A3B"/>' +
        /* 2FA Authenticator badge */
        '<rect x="88" y="18" width="108" height="76" rx="8" fill="#F0FDF4" stroke="#15803D" stroke-width="2"/>' +
        '<text x="142" y="36" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">2FA AUTHENTICATOR</text>' +
        '<rect x="104" y="45" width="76" height="24" rx="5" fill="#1B1918"/>' +
        '<text x="142" y="61.5" text-anchor="middle" fill="#6EE7B7" font-family="monospace" font-size="13" font-weight="700">482 917</text>' +
        '<text x="142" y="84" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="8" font-weight="600">Weet · Hebt · Bent</text>' +
        /* KopieID card with BSN black bar */
        '<rect x="206" y="18" width="102" height="76" rx="7" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="2"/>' +
        '<rect x="206" y="18" width="102" height="17" rx="6" fill="#1D4ED8"/>' +
        '<rect x="206" y="29" width="102" height="6" fill="#1D4ED8"/>' +
        '<text x="257" y="29.5" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="8" font-weight="700">KOPIE ID-KAART</text>' +
        '<rect x="214" y="42" width="22" height="28" rx="3" fill="#B8C3D1"/>' +
        '<rect x="242" y="43" width="56" height="6" rx="2" fill="#4A5A6B"/>' +
        '<rect x="242" y="53" width="56" height="12" rx="2" fill="#1B1918"/>' +
        '<text x="270" y="61.5" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-size="6.8" font-weight="700">BSN WEG</text>' +
        '<text x="257" y="85" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="7.2" font-weight="700">WATERMERK + DATUM</text>' +
        frameClose
      );
    }

    if (weekNum === 3) {
      /* W3: Smartphone voice waveform + callback check + fake webshop tag */
      return (
        frameOpen +
        /* Smartphone call */
        '<rect x="14" y="12" width="80" height="88" rx="10" fill="#1B1918"/>' +
        '<rect x="19" y="20" width="70" height="72" rx="5" fill="#FFFFFF"/>' +
        '<text x="54" y="33.5" text-anchor="middle" fill="#991B1B" font-family="system-ui, sans-serif" font-size="6.8" font-weight="700">ONBEKEND NR</text>' +
        /* Audio waveform */
        '<rect x="28" y="49" width="4" height="14" rx="2" fill="#C8102E"/>' +
        '<rect x="36" y="42" width="4" height="28" rx="2" fill="#C8102E"/>' +
        '<rect x="44" y="46" width="4" height="20" rx="2" fill="#ED1A3B"/>' +
        '<rect x="52" y="39" width="4" height="34" rx="2" fill="#C8102E"/>' +
        '<rect x="60" y="45" width="4" height="22" rx="2" fill="#ED1A3B"/>' +
        '<rect x="68" y="48" width="4" height="16" rx="2" fill="#C8102E"/>' +
        '<rect x="76" y="51" width="4" height="10" rx="2" fill="#C8102E"/>' +
        '<rect x="26" y="75" width="56" height="12" rx="5" fill="#B91C1C"/>' +
        '<text x="54" y="83.5" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="7" font-weight="700">HANG OP</text>' +
        /* Verified callback card */
        '<rect x="104" y="16" width="102" height="80" rx="8" fill="#F0FDF4" stroke="#15803D" stroke-width="2"/>' +
        '<circle cx="155" cy="41" r="14" fill="#15803D"/>' +
        '<path d="M149 41L153 45L162 36" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<text x="155" y="69" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">ZELF TERUGBELLEN</text>' +
        '<text x="155" y="83" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="7.5" font-weight="600">+ Codewoord check</text>' +
        /* Webshop check card */
        '<rect x="216" y="16" width="92" height="80" rx="8" fill="#FFFBEB" stroke="#B45309" stroke-width="2"/>' +
        '<text x="262" y="33" text-anchor="middle" fill="#92400E" font-family="system-ui, sans-serif" font-size="8" font-weight="700">WEBSHOP &amp; AI</text>' +
        '<rect x="225" y="42" width="74" height="15" rx="4" fill="#FFFFFF" stroke="#B45309" stroke-width="1"/>' +
        '<text x="262" y="52.5" text-anchor="middle" fill="#1B1918" font-family="monospace" font-size="7.8" font-weight="700">0x7A…9F2E</text>' +
        '<text x="262" y="71" text-anchor="middle" fill="#92400E" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">Keurmerk testen</text>' +
        '<text x="262" y="84" text-anchor="middle" fill="#92400E" font-family="system-ui, sans-serif" font-size="7.2" font-weight="600">Check de Verkoper</text>' +
        frameClose
      );
    }

    if (weekNum === 4) {
      /* W4: Network nodes + unplugged cable + Publicroam Wi-Fi + 3-2-1 backup */
      return (
        frameOpen +
        /* Network isolation graph */
        '<line x1="62" y1="33" x2="106" y2="56" stroke="#B91C1C" stroke-width="2.5" stroke-dasharray="4 3"/>' +
        '<line x1="106" y1="56" x2="62" y2="80" stroke="#15803D" stroke-width="2.5"/>' +
        '<circle cx="42" cy="33" r="20" fill="#FEE2E2" stroke="#B91C1C" stroke-width="2"/>' +
        '<text x="42" y="35.6" text-anchor="middle" fill="#991B1B" font-family="system-ui, sans-serif" font-size="6.8" font-weight="800">BESMET</text>' +
        '<circle cx="42" cy="80" r="20" fill="#DCFCE7" stroke="#15803D" stroke-width="2"/>' +
        '<text x="42" y="82.6" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="6.8" font-weight="800">VEILIG</text>' +
        '<rect x="94" y="42" width="40" height="28" rx="5" fill="#1B1918"/>' +
        '<text x="114" y="59" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="8" font-weight="700">VLAN</text>' +
        '<line x1="74" y1="35" x2="86" y2="47" stroke="#B91C1C" stroke-width="2.5"/>' +
        '<line x1="86" y1="35" x2="74" y2="47" stroke="#B91C1C" stroke-width="2.5"/>' +
        /* Publicroam Wifi shield */
        '<rect x="146" y="16" width="80" height="80" rx="8" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="2"/>' +
        '<path d="M170 48C178 40 194 40 202 48" fill="none" stroke="#1D4ED8" stroke-width="2.6" stroke-linecap="round"/>' +
        '<path d="M176 56C181 51 191 51 196 56" fill="none" stroke="#1D4ED8" stroke-width="2.6" stroke-linecap="round"/>' +
        '<circle cx="186" cy="64" r="3" fill="#1D4ED8"/>' +
        '<text x="186" y="83" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">PUBLICROAM</text>' +
        '<text x="186" y="31" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">VPN + WIFI</text>' +
        /* 3-2-1 Backup vault */
        '<rect x="236" y="16" width="72" height="80" rx="8" fill="#F0FDF4" stroke="#15803D" stroke-width="2"/>' +
        '<rect x="243" y="28" width="58" height="12" rx="3" fill="#15803D"/>' +
        '<rect x="243" y="44" width="58" height="12" rx="3" fill="#15803D"/>' +
        '<rect x="243" y="60" width="58" height="13" rx="3" fill="#1B1918"/>' +
        '<text x="272" y="69.2" text-anchor="middle" fill="#6EE7B7" font-family="monospace" font-size="7.2" font-weight="700">3-2-1 OFF</text>' +
        '<text x="272" y="88" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">BACK-UP</text>' +
        frameClose
      );
    }

    /* W5: Cyber Response Desk + 8 steps + 13 meldpunten + ROCvA >=80% seal */
    return (
      frameOpen +
      /* 8-step board */
      '<rect x="12" y="14" width="102" height="84" rx="7" fill="#F4F5F7" stroke="#1B1918" stroke-width="2"/>' +
      '<rect x="12" y="14" width="102" height="18" rx="6" fill="#1B1918"/>' +
      '<rect x="12" y="26" width="102" height="6" fill="#1B1918"/>' +
      '<text x="63" y="26.5" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="8" font-weight="700">8-STAPPENPLAN</text>' +
      '<rect x="18" y="39" width="42" height="14" rx="3" fill="#FEE2E2"/>' +
      '<text x="39" y="48.3" text-anchor="middle" fill="#991B1B" font-family="system-ui, sans-serif" font-size="6.2" font-weight="700">1–4 STOP</text>' +
      '<rect x="66" y="39" width="42" height="14" rx="3" fill="#DBEAFE"/>' +
      '<text x="87" y="48.3" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="6.2" font-weight="700">5–7 MELD</text>' +
      '<rect x="18" y="59" width="90" height="15" rx="3" fill="#DCFCE7"/>' +
      '<text x="63" y="69" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="6.4" font-weight="700">8 HERSTEL &amp; PRATEN</text>' +
      '<text x="63" y="89" text-anchor="middle" fill="#4A5A6B" font-family="system-ui, sans-serif" font-size="7.5" font-weight="600">Response Desk</text>' +
      /* 13 Meldpunten hub */
      '<rect x="122" y="14" width="102" height="84" rx="7" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="2"/>' +
      '<text x="173" y="30" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="8" font-weight="700">13 MELDPUNTEN</text>' +
      '<rect x="129" y="38" width="40" height="18" rx="4" fill="#B91C1C"/>' +
      '<text x="149" y="50.5" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="9" font-weight="800">112</text>' +
      '<rect x="177" y="38" width="40" height="18" rx="4" fill="#1D4ED8"/>' +
      '<text x="197" y="50" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="7.5" font-weight="700">ZEDEN</text>' +
      '<rect x="129" y="63" width="88" height="26" rx="4" fill="#FFFFFF" stroke="#1D4ED8" stroke-width="1"/>' +
      '<text x="173" y="73.5" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="7.2" font-weight="700">Helpwanted.nl</text>' +
      '<text x="173" y="84" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="7" font-weight="700">CMI · AP (72u)</text>' +
      /* ROCvA Certificate seal */
      '<rect x="232" y="14" width="76" height="84" rx="7" fill="#FEF1F3" stroke="#C8102E" stroke-width="2"/>' +
      '<circle cx="270" cy="46" r="24" fill="#C8102E"/>' +
      '<circle cx="270" cy="46" r="19.5" fill="none" stroke="#FFFFFF" stroke-width="1.4" stroke-dasharray="3 2"/>' +
      '<text x="270" y="49.5" text-anchor="middle" fill="#FFFFFF" font-family="system-ui, sans-serif" font-size="9.2" font-weight="800">≥80%</text>' +
      '<text x="270" y="86" text-anchor="middle" fill="#C8102E" font-family="system-ui, sans-serif" font-size="8" font-weight="800">CERTIFICAAT</text>' +
      frameClose
    );
  }

  /* ========================================================================
     STUDENT PORTAL CONTROLLER (index.html — body[data-portal-page="student"])
     ======================================================================== */
  function initStudentPortal() {
    var C = getCurriculum();
    var core = getCore();
    if (!C || !core) {
      return;
    }

    if (core.EmbedMode && typeof core.EmbedMode.apply === 'function') {
      core.EmbedMode.apply();
    }
    if (core.SoundFX && typeof core.SoundFX.init === 'function') {
      core.SoundFX.init();
    }

    var muteBtn = document.querySelector('[data-btn-mute]');
    if (muteBtn && core.SoundFX) {
      muteBtn.addEventListener('click', function () {
        core.SoundFX.toggleMute();
      });
    }

    var state = {
      level: 2,
      tab: 'lessen',
      meldpuntFilter: 'all',
      incidentWeekFilter: 'all',
      incidentCatFilter: 'all',
      readingAloud: false
    };

    var liveStatusEl = document.getElementById('portal-live-status');
    function announce(msg) {
      if (!liveStatusEl) {
        return;
      }
      liveStatusEl.textContent = '';
      window.setTimeout(function () {
        liveStatusEl.textContent = msg;
      }, 20);
    }

    function readProgressSafe() {
      try {
        return core.SafeStorage.loadProgress();
      } catch (_err) {
        return { version: 1, games: {}, prefs: {}, summary: { completedCount: 0, totalGames: 20, byLevel: {} } };
      }
    }

    function resolveInitialLevel() {
      try {
        var sp = new URLSearchParams(window.location.search || '');
        var fromUrl = parseValidLevel(sp.get('level') || sp.get('niveau'));
        if (fromUrl) {
          return fromUrl;
        }
      } catch (_err) {
        // ignore URLSearchParams error
      }
      try {
        var fromKv = parseValidLevel(core.SafeStorage.get('portal_selected_level', null));
        if (fromKv) {
          return fromKv;
        }
      } catch (_err2) {
        // ignore
      }
      var prog = readProgressSafe();
      var fromPrefs = parseValidLevel(prog && prog.prefs && prog.prefs.selectedLevel);
      if (fromPrefs) {
        return fromPrefs;
      }
      return 2;
    }

    function resolveInitialTab() {
      try {
        var sp = new URLSearchParams(window.location.search || '');
        var t = (sp.get('tab') || '').trim().toLowerCase();
        if (VALID_TABS.indexOf(t) !== -1) {
          return t;
        }
      } catch (_err) {
        // ignore
      }
      var h = (window.location.hash || '').replace(/^#/, '').trim().toLowerCase();
      if (VALID_TABS.indexOf(h) !== -1) {
        return h;
      }
      return 'lessen';
    }

    function getValidGameRecord(games, gameId) {
      if (!games || typeof games !== 'object' || Array.isArray(games)) {
        return null;
      }
      var rec = games[gameId];
      if (!rec || typeof rec !== 'object' || Array.isArray(rec)) {
        return null;
      }
      return rec;
    }

    function getSafeRecordScore(rec) {
      if (!rec || typeof rec !== 'object' || Array.isArray(rec)) {
        return null;
      }
      if (typeof rec.bestScore === 'number' && isFinite(rec.bestScore)) {
        return Math.max(0, Math.min(100, Math.round(rec.bestScore)));
      }
      if (typeof rec.score === 'number' && isFinite(rec.score)) {
        return Math.max(0, Math.min(100, Math.round(rec.score)));
      }
      if (typeof rec.lastScore === 'number' && isFinite(rec.lastScore)) {
        return Math.max(0, Math.min(100, Math.round(rec.lastScore)));
      }
      return null;
    }

    function resolvePassportProfile(progress) {
      var portalProfile = null;
      try {
        portalProfile = core.SafeStorage.get('portal_passport_profile', null);
      } catch (_err) {
        portalProfile = null;
      }
      var prefs = (progress && progress.prefs && typeof progress.prefs === 'object' && !Array.isArray(progress.prefs))
        ? progress.prefs
        : {};
      var games = (progress && progress.games && typeof progress.games === 'object' && !Array.isArray(progress.games))
        ? progress.games
        : {};
      var latestGameTs = 0;
      var fallbackName = '';
      var fallbackClass = '';

      Object.keys(games).forEach(function (gid) {
        var rec = games[gid];
        if (rec && typeof rec === 'object' && !Array.isArray(rec) && typeof rec.studentName === 'string' && rec.studentName.trim()) {
          var ts = typeof rec.completedAt === 'string' && rec.completedAt ? Date.parse(rec.completedAt) : 0;
          if (!isNaN(ts) && ts >= latestGameTs) {
            latestGameTs = ts;
            fallbackName = rec.studentName;
            if (typeof rec.studentClass === 'string' && rec.studentClass.trim()) {
              fallbackClass = rec.studentClass;
            }
          }
        }
      });

      var rawPrefName = typeof prefs.studentName === 'string' ? prefs.studentName : '';
      var rawPrefClass = typeof prefs.studentClass === 'string' ? prefs.studentClass : '';
      var prefName = (rawPrefName || fallbackName || '').trim();
      var prefClass = (rawPrefClass || fallbackClass || '').trim();

      var portalName = (portalProfile && typeof portalProfile === 'object' && typeof portalProfile.studentName === 'string')
        ? portalProfile.studentName.trim()
        : '';
      var portalClass = (portalProfile && typeof portalProfile === 'object' && typeof portalProfile.studentClass === 'string')
        ? portalProfile.studentClass.trim()
        : '';
      var portalTs = (portalProfile && typeof portalProfile === 'object' && typeof portalProfile.updatedAt === 'string' && portalProfile.updatedAt)
        ? Date.parse(portalProfile.updatedAt)
        : 0;
      var portalIsFresh = !latestGameTs || isNaN(portalTs) || portalTs >= latestGameTs;

      if (portalProfile && typeof portalProfile === 'object' && portalIsFresh && (portalName !== '' || portalClass !== '')) {
        return {
          studentName: portalName || prefName,
          studentClass: portalClass || prefClass
        };
      }
      return {
        studentName: prefName || portalName,
        studentClass: prefClass || portalClass
      };
    }

    /* ----------------------------------------------------------------------
       SpeechSynthesis Read-Aloud Helper (Niveau 1 Entree)
       ---------------------------------------------------------------------- */
    function setReadAloudUi(isSpeaking, statusMsg) {
      state.readingAloud = isSpeaking;
      var btns = document.querySelectorAll('[data-portal-read-aloud]');
      for (var i = 0; i < btns.length; i++) {
        btns[i].setAttribute('aria-pressed', isSpeaking ? 'true' : 'false');
        btns[i].innerHTML =
          svgIcon(isSpeaking ? 'mute' : 'speaker', 18) +
          '<span>' + (isSpeaking ? 'Stop voorlezen' : 'Lees voor') + '</span>';
      }
      var statusNodes = document.querySelectorAll('[data-read-aloud-status]');
      for (var j = 0; j < statusNodes.length; j++) {
        statusNodes[j].textContent = statusMsg || '';
      }
    }

    function stopReadAloud() {
      try {
        if (window.speechSynthesis && typeof window.speechSynthesis.cancel === 'function') {
          window.speechSynthesis.cancel();
        }
      } catch (_err) {
        // ignore
      }
      setReadAloudUi(false, '');
    }

    function buildReadAloudText() {
      var activePanel = document.getElementById('panel-' + state.tab);
      if (state.tab === 'lessen') {
        return 'Welkom bij Cyber Awareness MBO Niveau 1 Entree. Je ziet vijf lesweken met praktische games. Kies een week en klik op Start praktijkgame. Je haalt je certificaat vanaf tachtig procent.';
      }
      if (state.tab === 'uitleg') {
        return 'Uitleg en meldpunten voor Niveau 1. Onthoud de drie stappen: Herkennen, Voorkomen en Handelen. Bel bij spoed direct 112. Bij sextortion of afpersing: het is nooit jouw schuld. Vraag hulp bij Helpwanted punt nl, Meldknop punt nl of Slachtofferhulp.';
      }
      if (state.tab === 'gebeurtenissen') {
        return 'Echte gebeurtenissen. Hier lees je eenentwintig echte cyberincidenten uit Nederland en de wereld. Kies een week of thema om voorbeelden te bekijken.';
      }
      if (activePanel) {
        return 'Voortgangspaspoort. Vul je naam in en klik op Printen of Opslaan als PDF om jouw overzicht in te leveren bij je docent.';
      }
      return 'Cyber Awareness MBO Niveau 1 Entree.';
    }

    function toggleReadAloud() {
      if (state.readingAloud) {
        stopReadAloud();
        return;
      }
      if (!('speechSynthesis' in window) || typeof window.SpeechSynthesisUtterance !== 'function') {
        setReadAloudUi(false, 'Voorlezen wordt niet ondersteund in deze browser.');
        return;
      }
      try {
        window.speechSynthesis.cancel();
        var utt = new window.SpeechSynthesisUtterance(buildReadAloudText());
        utt.lang = 'nl-NL';
        utt.rate = 0.95;
        var voices = typeof window.speechSynthesis.getVoices === 'function' ? window.speechSynthesis.getVoices() : [];
        for (var i = 0; i < voices.length; i++) {
          if (voices[i] && /^nl/i.test(voices[i].lang || '')) {
            utt.voice = voices[i];
            break;
          }
        }
        utt.onend = function () {
          setReadAloudUi(false, '');
        };
        utt.onerror = function () {
          setReadAloudUi(false, '');
        };
        setReadAloudUi(true, 'Bezig met voorlezen...');
        window.speechSynthesis.speak(utt);
      } catch (_err) {
        setReadAloudUi(false, 'Voorlezen wordt niet ondersteund in deze browser.');
      }
    }

    window.addEventListener('pagehide', stopReadAloud);

    /* ----------------------------------------------------------------------
       Render Hero & Level Bar
       ---------------------------------------------------------------------- */
    function renderHeroAndLevelBar(progress) {
      var lvlMeta = C.getLevel(state.level);
      document.body.setAttribute('data-mbo-level', String(state.level));

      var leadEl = document.querySelector('[data-hero-level-summary]');
      if (leadEl && lvlMeta) {
        leadEl.textContent = lvlMeta.name + ' (' + lvlMeta.nlqf + ' / ' + lvlMeta.taalniveau + '): ' + lvlMeta.summaryNl;
      }

      var chipsEl = document.querySelector('[data-hero-framework-chips]');
      if (chipsEl && lvlMeta) {
        chipsEl.innerHTML =
          '<span class="portal-chip-tag portal-chip-tag--red">' + esc(lvlMeta.nlqf + ' · ' + lvlMeta.taalniveau) + '</span>' +
          '<span class="portal-chip-tag">' + esc(lvlMeta.mboRaad) + '</span>' +
          '<span class="portal-chip-tag">' + esc(lvlMeta.digComp) + '</span>' +
          '<span class="portal-chip-tag portal-chip-tag--info">' + esc(lvlMeta.sbb) + '</span>';
      }

      var pathwayHost = document.querySelector('[data-hero-pathway]');
      if (pathwayHost) {
        pathwayHost.innerHTML = buildHeroPathwaySVG(state.level, progress);
      }

      var passedCount = 0;
      var games = (progress && progress.games) || {};
      for (var w = 1; w <= 5; w++) {
        var rec = games['n' + state.level + '-w' + w];
        if (rec && rec.passed) {
          passedCount += 1;
        }
      }
      var pct = Math.round((passedCount / 5) * 100);
      var summaryEl = document.querySelector('[data-portal-progress-summary]');
      if (summaryEl) {
        summaryEl.textContent = passedCount + ' van 5 weken gehaald (Niveau ' + state.level + ' · ' + pct + '%)';
      }

      var levelBtns = document.querySelectorAll('[data-level-select]');
      for (var i = 0; i < levelBtns.length; i++) {
        var btn = levelBtns[i];
        var btnLevel = parseValidLevel(btn.getAttribute('data-level-select'));
        var isActive = btnLevel === state.level;
        btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
        btn.classList.toggle('is-active', isActive);
        var checkSlot = btn.querySelector('[data-level-check]');
        if (checkSlot) {
          checkSlot.innerHTML = isActive
            ? svgIcon('check', 16) + '<span>Gekozen</span>'
            : '';
        }
        var metaSlot = btn.querySelector('[data-level-meta]');
        if (metaSlot && LEVEL_SHORT_SUBTITLES[btnLevel]) {
          metaSlot.textContent = LEVEL_SHORT_SUBTITLES[btnLevel];
        }
      }

      var n1Bar = document.querySelector('[data-n1-support-bar]');
      if (n1Bar) {
        if (state.level === 1) {
          n1Bar.removeAttribute('hidden');
        } else {
          n1Bar.setAttribute('hidden', '');
          stopReadAloud();
        }
      }
    }

    /* ----------------------------------------------------------------------
       Tab 1: 5-Weekse Praktijkroute (lessen)
       ---------------------------------------------------------------------- */
    function renderLessenTab(progress) {
      var panel = document.getElementById('panel-lessen');
      if (!panel) {
        return;
      }
      var lvlMeta = C.getLevel(state.level);
      var games = (progress && progress.games) || {};
      var lessonsMap = (progress && progress.lessons && typeof progress.lessons === 'object' && !Array.isArray(progress.lessons))
        ? progress.lessons
        : {};
      var cardsHtml = '';

      for (var i = 0; i < C.weeks.length; i++) {
        var wk = C.weeks[i];
        var game = C.getGameMeta(state.level, wk.week);
        if (!game) {
          continue;
        }
        var rec = getValidGameRecord(games, game.id);
        var safeScore = getSafeRecordScore(rec);
        var isPassed = Boolean(rec && rec.passed && safeScore !== null && safeScore >= 80);
        var statusClass = 'status-pill--open';
        var statusIcon = svgStatusIcon('info', 15);
        var statusText = 'Nog te spelen';
        if (isPassed) {
          statusClass = 'status-pill--passed';
          statusIcon = svgStatusIcon('success', 15);
          statusText = 'Gehaald · ' + safeScore + '%';
        } else if (rec && safeScore !== null) {
          statusClass = 'status-pill--attempted';
          statusIcon = svgStatusIcon('warning', 15);
          statusText = 'Bezig · Beste: ' + safeScore + '%';
        }

        var lessonRec = Object.prototype.hasOwnProperty.call(lessonsMap, game.id) &&
          lessonsMap[game.id] && typeof lessonsMap[game.id] === 'object' && !Array.isArray(lessonsMap[game.id])
          ? lessonsMap[game.id]
          : null;
        var donePhases = [];
        if (lessonRec && Array.isArray(lessonRec.completedPhases)) {
          for (var dp = 0; dp < lessonRec.completedPhases.length; dp++) {
            var pVal = parseInt(lessonRec.completedPhases[dp], 10);
            if (pVal >= 1 && pVal <= 5 && donePhases.indexOf(pVal) === -1) {
              donePhases.push(pVal);
            }
          }
        }
        if (isPassed && donePhases.indexOf(4) === -1) {
          donePhases.push(4);
        }
        var doneCount = donePhases.length;
        var lessonBadgeCls = doneCount >= 5 ? 'lesson-progress-badge lesson-progress-badge--done' : 'lesson-progress-badge';
        var lessonBadgeText = doneCount >= 5
          ? 'Les afgerond · 5/5 fasen'
          : ('Les: ' + doneCount + '/5 fasen');
        var lessonHref = 'lessons/' + game.id + '-les.html';

        var leerdoelen = WEEK_LEVEL_LEERDOELEN[game.id] || [];
        var leerdoelenHtml = leerdoelen.map(function (item) {
          return '<li>' + esc(item) + '</li>';
        }).join('');

        var weekIncidents = C.getIncidentsForWeek(wk.week);
        var digCompStr = (game.digComp || []).slice(0, 3).join(', ') + ((game.digComp && game.digComp.length > 3) ? ' +' + (game.digComp.length - 3) : '');
        var launchLabel = isPassed
          ? 'Speel opnieuw (Niveau ' + state.level + ')'
          : 'Start praktijkgame (Niveau ' + state.level + ')';

        var safeCode = (isPassed && rec && typeof rec.code === 'string') ? rec.code.trim() : '';
        var codeStripHtml = safeCode
          ? '<div class="week-card__code-strip">' +
              '<span>' + svgStatusIcon('success', 15) + ' Certificaatcode:</span>' +
              '<code>' + esc(safeCode) + '</code>' +
            '</div>'
          : '';

        cardsHtml +=
          '<article class="week-card" data-week-card="' + wk.week + '">' +
            '<div class="week-card__top">' +
              '<span class="week-card__badge">Week ' + wk.week + ' van 5</span>' +
              '<div class="week-card__badges-row">' +
                '<span class="' + lessonBadgeCls + '" data-lesson-progress-badge="' + wk.week + '">' + esc(lessonBadgeText) + '</span>' +
                '<span class="status-pill ' + statusClass + '" data-week-status="' + wk.week + '">' +
                  statusIcon + '<span>' + esc(statusText) + '</span>' +
                '</span>' +
              '</div>' +
            '</div>' +
            '<div class="week-card__visual">' + buildWeekIllustrationSVG(wk.week) + '</div>' +
            '<div class="week-card__title-group">' +
              '<span class="week-card__week-label">' + esc(wk.shortTitle) + '</span>' +
              '<h3 class="week-card__game-title">' + esc(game.gameTitle) + '</h3>' +
            '</div>' +
            '<div class="week-card__rule">' + svgIcon('shield', 15) + '<span>Basisregel: ' + esc(wk.themeRule) + '</span></div>' +
            '<p class="week-card__summary">' + esc(state.level === 1 ? (wk.summarySimpleNl + ' ' + game.shortSummary) : game.shortSummary) + '</p>' +
            '<ul class="week-card__leerdoelen" aria-label="Leerdoelen week ' + wk.week + '">' + leerdoelenHtml + '</ul>' +
            '<div class="week-card__meta-tags">' +
              '<span class="portal-chip-tag">' + esc(lvlMeta.nlqf) + '</span>' +
              '<span class="portal-chip-tag">MBO Raad: ' + esc(game.mboRaad) + '</span>' +
              '<span class="portal-chip-tag">DigComp: ' + esc(digCompStr) + '</span>' +
              '<span class="portal-chip-tag">~' + esc(game.estimatedMinutes) + ' min · ≥80%</span>' +
            '</div>' +
            codeStripHtml +
            '<div class="week-card__actions">' +
              '<a class="btn btn-dark week-card__launch-lesson" data-launch-lesson="' + esc(game.id) + '" href="' + esc(lessonHref) + '">' +
                svgIcon('book', 18) + '<span>Open Complete Les: 3D, Video &amp; Casus</span>' +
              '</a>' +
              '<a class="btn btn-primary week-card__launch" data-launch-game="' + esc(game.id) + '" href="' + esc(game.path) + '">' +
                svgIcon('shield', 18) + '<span>' + esc(launchLabel) + '</span>' +
              '</a>' +
              '<button type="button" class="btn btn-secondary" data-jump-week-incidents="' + wk.week + '">' +
                svgIcon('alert', 17) + '<span>Echte gebeurtenissen (' + weekIncidents.length + ')</span>' +
              '</button>' +
            '</div>' +
          '</article>';
      }

      panel.innerHTML =
        '<div class="portal-section-heading">' +
          '<h2>5-Weekse Praktijkroute — ' + esc(lvlMeta.name) + '</h2>' +
          '<p class="portal-section-lead">' +
            esc(state.level === 1
              ? 'Volg de 5 weken één voor één. In elke week speel je een echte praktijkgame. Vanaf 80% krijg je jouw ROCvA-certificaat.'
              : 'Elke lesweek bestaat uit een interactieve praktijkgame op ' + lvlMeta.name + ' (' + lvlMeta.nlqf + '). Behaal minimaal 80% voor het printbare ROCvA Certificaat en jouw verificatiecode voor Canvas.') +
          '</p>' +
        '</div>' +
        '<div class="weeks-grid">' + cardsHtml + '</div>';

      var jumpBtns = panel.querySelectorAll('[data-jump-week-incidents]');
      for (var j = 0; j < jumpBtns.length; j++) {
        jumpBtns[j].addEventListener('click', function (ev) {
          var wkStr = ev.currentTarget.getAttribute('data-jump-week-incidents');
          playSound('click');
          state.incidentWeekFilter = wkStr || 'all';
          state.incidentCatFilter = 'all';
          renderGebeurtenissenTab();
          setActiveTab('gebeurtenissen', { focus: false, silent: false });
          var panelEl = document.getElementById('panel-gebeurtenissen');
          if (panelEl && typeof panelEl.scrollIntoView === 'function') {
            panelEl.scrollIntoView({ behavior: 'auto', block: 'start' });
          }
        });
      }
    }

    /* ----------------------------------------------------------------------
       Tab 2: Uitleg, 6 Basisregels, 9 Red Flags, 8-Stappenplan, 13 Meldpunten + 6 Tools & Welzijn
       ---------------------------------------------------------------------- */
    function matchesMeldpuntFilter(item, filterKey) {
      if (filterKey === 'all') {
        return true;
      }
      var cat = item.category || '';
      if (filterKey === 'spoed') {
        return cat === 'spoed' || cat === 'opsporing' || cat === 'bank';
      }
      if (filterKey === 'check-tool') {
        return cat === 'check-tool';
      }
      if (filterKey === 'melding') {
        return cat === 'melding' || cat === 'informatie';
      }
      if (filterKey === 'welzijn') {
        return cat === 'welzijn';
      }
      if (filterKey === 'preventie') {
        return cat === 'preventie' || cat === 'herstel';
      }
      return true;
    }

    function renderMeldpuntCard(m) {
      var extraCls = m.category === 'spoed'
        ? ' meldpunt-card--spoed'
        : (m.category === 'welzijn' ? ' meldpunt-card--welzijn' : '');
      var catLabel = MELDPUNT_CAT_LABELS[m.category] || m.category;
      var contactsHtml = '';

      if (m.phone) {
        var telDigits = extractCallableTel(m.phone);
        if (telDigits) {
          contactsHtml +=
            '<a class="meldpunt-phone-link" href="tel:' + esc(telDigits) + '">' +
              svgIcon('phone', 16) + '<span>Bel ' + esc(m.phone) + '</span>' +
            '</a>';
        } else {
          contactsHtml += '<span class="meldpunt-phone-note">' + esc(m.phone) + '</span>';
        }
      }
      if (m.url) {
        contactsHtml +=
          '<a class="meldpunt-link" href="' + esc(m.url) + '" target="_blank" rel="noopener noreferrer">' +
            svgIcon('info', 16) + '<span>' + esc(m.domain || m.url) + '</span>' +
          '</a>';
      }

      return (
        '<article class="meldpunt-card' + extraCls + '" data-meldpunt-id="' + esc(m.id) + '">' +
          '<span class="meldpunt-card__cat">' + esc(catLabel) + '</span>' +
          '<h4>' + esc(m.name) + '</h4>' +
          '<p>' + esc(m.situatie) + '</p>' +
          '<div class="meldpunt-card__contacts">' + contactsHtml + '</div>' +
        '</article>'
      );
    }

    function renderUitlegTab() {
      var panel = document.getElementById('panel-uitleg');
      if (!panel) {
        return;
      }
      var lvlMeta = C.getLevel(state.level);
      var isN1 = state.level === 1;

      /* 3 Pijlers */
      var pillarIcons = { herkennen: 'search', voorkomen: 'shield', handelen: 'phone' };
      var pillarsHtml = C.meta.pillars.map(function (p, idx) {
        return (
          '<article class="pillar-card">' +
            '<div class="pillar-card__head">' +
              '<span class="pillar-num">' + (idx + 1) + '</span>' +
              svgIcon(pillarIcons[p.id] || 'shield', 18) +
              '<h3>' + esc(p.label) + '</h3>' +
            '</div>' +
            '<p>' + esc(p.summary) + '</p>' +
          '</article>'
        );
      }).join('');

      /* 6 Basisregels */
      var basisregelsHtml = C.basisregels.map(function (r) {
        var detail = isN1
          ? '<p><strong>' + esc(r.simpleNl) + '</strong></p><p class="form-hint">' + esc(r.explanation) + '</p>'
          : '<p>' + esc(r.explanation) + '</p>';
        return (
          '<article class="rule-card" data-basisregel="' + esc(r.id) + '">' +
            '<div class="rule-card__head">' +
              '<span class="rule-num">' + r.number + '</span>' +
              '<h3>' + esc(r.rule) + '</h3>' +
            '</div>' +
            detail +
          '</article>'
        );
      }).join('');

      /* 9 Red Flags */
      var redFlagsHtml = C.redFlags.map(function (rf) {
        var desc = isN1
          ? '<p><strong>' + esc(rf.simpleNl) + '</strong></p><p class="form-hint">' + esc(rf.description) + '</p>'
          : '<p>' + esc(rf.description) + '</p>';
        return (
          '<article class="redflag-card" data-red-flag="' + esc(rf.id) + '">' +
            '<span class="redflag-card__num">Signaal ' + rf.number + ' van 9</span>' +
            '<h3 class="card-h4-size">' + esc(rf.label) + '</h3>' +
            desc +
          '</article>'
        );
      }).join('');

      /* 12 DTC Phishing Bingo */
      var bingoHtml = C.dtcPhishingBingo.map(function (b) {
        return (
          '<div class="bingo-tile">' +
            '<span class="bingo-tile__num">Signaal ' + b.number + '</span>' +
            '<strong>' + esc(b.label) + '</strong>' +
            '<p class="form-hint">' + esc(b.note) + '</p>' +
          '</div>'
        );
      }).join('');

      /* 8-Stappenplan */
      var stepsHtml = C.incidentSteps.map(function (st) {
        var pm = PHASE_META[st.phase] || { label: st.phase, cls: 'phase-pill--report' };
        var body = isN1
          ? '<p><strong>' + esc(st.simpleNl) + '</strong></p><p class="form-hint">' + esc(st.action) + '</p>'
          : '<p>' + esc(st.action) + '</p>';
        return (
          '<li class="step-card" data-incident-step="' + st.step + '">' +
            '<div class="step-card__head">' +
              '<div class="step-card__title-wrap">' +
                '<span class="rule-num">' + st.step + '</span>' +
                '<h3 class="card-h4-size">' + esc(st.title) + '</h3>' +
              '</div>' +
              '<span class="phase-pill ' + pm.cls + '">' + esc(pm.label) + '</span>' +
            '</div>' +
            body +
          '</li>'
        );
      }).join('');

      /* 13 Meldpunten + 6 Supporting Tools (filtered) */
      var mpFilters = [
        { key: 'all', label: 'Alle (19)' },
        { key: 'spoed', label: 'Spoed, Politie & Bank' },
        { key: 'check-tool', label: 'Check-tools' },
        { key: 'melding', label: 'Fraude, ID & AVG' },
        { key: 'welzijn', label: 'Welzijn & Hulp' },
        { key: 'preventie', label: 'Preventie & Herstel' }
      ];
      var mpFilterButtons = mpFilters.map(function (f) {
        var active = state.meldpuntFilter === f.key;
        return (
          '<button type="button" class="chip" data-meldpunt-filter="' + f.key + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
            esc(f.label) +
          '</button>'
        );
      }).join('');

      var filteredMain = C.meldpunten.filter(function (m) {
        return matchesMeldpuntFilter(m, state.meldpuntFilter);
      });
      var filteredTools = C.supportingTools.filter(function (m) {
        return matchesMeldpuntFilter(m, state.meldpuntFilter);
      });

      var mainMeldpuntenSection = filteredMain.length
        ? '<div><h3>Officiële Nederlandse meldpunten &amp; check-tools (' + filteredMain.length + ' van 13)</h3>' +
          '<div class="meldpunten-grid" style="margin-top:12px;">' + filteredMain.map(renderMeldpuntCard).join('') + '</div></div>'
        : '';

      var toolsMeldpuntenSection = filteredTools.length
        ? '<div><h3>Ondersteunende Nederlandse tools &amp; meldplichten (' + filteredTools.length + ' van 6)</h3>' +
          '<div class="meldpunten-grid" style="margin-top:12px;">' + filteredTools.map(renderMeldpuntCard).join('') + '</div></div>'
        : '';

      /* Trauma-informed Sextortion & Welzijn */
      var care = C.careGuidelines;
      var sextortionHelplines = (care.sextortion.helplineIds || []).map(function (hid) {
        var mp = C.getMeldpunt(hid);
        if (!mp) {
          return '';
        }
        var telDigits = mp.phone ? extractCallableTel(mp.phone) : null;
        return (
          '<div class="care-helpline-card">' +
            '<strong>' + esc(mp.name) + '</strong>' +
            '<p class="form-hint">' + esc(mp.situatie) + '</p>' +
            '<div class="btn-group">' +
              (telDigits ? '<a class="meldpunt-phone-link" href="tel:' + esc(telDigits) + '">' + svgIcon('phone', 15) + '<span>' + esc(mp.phone) + '</span></a>' : '') +
              (mp.url ? '<a class="meldpunt-link" href="' + esc(mp.url) + '" target="_blank" rel="noopener noreferrer">' + svgIcon('info', 15) + '<span>' + esc(mp.domain) + '</span></a>' : '') +
            '</div>' +
          '</div>'
        );
      }).join('');

      /* Legal Facts (HALT & AVG) */
      var lf = C.legalFacts;
      var legalHtml =
        '<article class="legal-card">' +
          '<h3 class="card-h4-size">' + esc(lf.hacken.offense) + '</h3>' +
          '<p>Maximaal <strong>' + esc(lf.hacken.maxPrison) + '</strong> of boete tot <strong>' + esc(lf.hacken.maxFine) + '</strong>. ' + esc(lf.hacken.collateral) + '.</p>' +
          '<p class="form-hint">Positief alternatief: <strong>' + esc(lf.hacken.positiveAlternative.name) + '</strong> (' + esc(lf.hacken.positiveAlternative.domain) + ').</p>' +
        '</article>' +
        '<article class="legal-card">' +
          '<h3 class="card-h4-size">' + esc(lf.geldezels.offense) + '</h3>' +
          '<p>Ook bij <strong>€0 op je rekening</strong> is je pas, pincode of crypto-wallet uitlenen strafbaar als witwassen:</p>' +
          '<ul>' + lf.geldezels.consequences.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' +
        '</article>' +
        '<article class="legal-card">' +
          '<h3 class="card-h4-size">' + esc(lf.identiteitsfraude.offense) + '</h3>' +
          '<ul>' + lf.identiteitsfraude.consequences.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' +
        '</article>' +
        '<article class="legal-card">' +
          '<h3 class="card-h4-size">AVG Datalek (72 uur AP), Heling &amp; Spookfacturen</h3>' +
          '<p><strong>' + esc(lf.avgDatalek.authority) + ':</strong> ' + esc(lf.avgDatalek.trigger) + '</p>' +
          '<p><strong>Heling:</strong> ' + esc(lf.heling.offense) + ' (check via <code>' + esc(lf.heling.checkTool) + '</code>).</p>' +
          '<p><strong>Spookfactuur:</strong> ' + esc(lf.spookfactuur.note) + '</p>' +
        '</article>';

      var n1ReadBtn = isN1
        ? '<button type="button" class="btn btn-info" data-portal-read-aloud aria-pressed="' + (state.readingAloud ? 'true' : 'false') + '">' +
            svgIcon(state.readingAloud ? 'mute' : 'speaker', 18) +
            '<span>' + (state.readingAloud ? 'Stop voorlezen' : 'Lees uitleg voor') + '</span>' +
          '</button>'
        : '';

      panel.innerHTML =
        '<div class="level-adapt-banner" data-uitleg-level="' + state.level + '">' +
          '<div class="level-adapt-banner__top">' +
            '<div>' +
              '<h2>Uitleg, Basisregels &amp; Meldpunten — ' + esc(lvlMeta.name) + '</h2>' +
              '<p class="portal-section-lead">' + esc(LEVEL_STUDY_FOCUS[state.level]) + '</p>' +
            '</div>' +
            n1ReadBtn +
          '</div>' +
          '<div class="portal-hero__chips">' +
            '<span class="portal-chip-tag">Taalniveau: ' + esc(lvlMeta.taalniveau) + '</span>' +
            '<span class="portal-chip-tag">' + esc(lvlMeta.autonomyNl) + '</span>' +
          '</div>' +
        '</div>' +

        '<section class="portal-card" aria-labelledby="uitleg-pijlers-h">' +
          '<h2 id="uitleg-pijlers-h">De 3 Pijlers: Herkennen → Voorkomen → Handelen &amp; Melden</h2>' +
          '<div class="pillars-grid">' + pillarsHtml + '</div>' +
        '</section>' +

        '<section class="portal-card" aria-labelledby="uitleg-basisregels-h">' +
          '<h2 id="uitleg-basisregels-h">De 6 Gouden Basisregels</h2>' +
          '<div class="basisregels-grid">' + basisregelsHtml + '</div>' +
        '</section>' +

        '<section class="portal-card" aria-labelledby="uitleg-redflags-h">' +
          '<h2 id="uitleg-redflags-h">De 9 Universele Red Flags (en waarom AI-phishing foutloos is)</h2>' +
          '<div class="ncsc-warning-box" role="note">' +
            svgStatusIcon('warning', 22) +
            '<div>' +
              '<strong>Belangrijke NCSC-waarschuwing over AI-phishing:</strong> ' +
              esc(C.redFlagsAiWarning) +
              ' AI-gepolijste phishing heeft vaak nul spelfouten — een perfect geschreven Nederlandse mail, sms of WhatsApp kan dus nog steeds 100% nep zijn.' +
            '</div>' +
          '</div>' +
          '<div class="redflags-grid">' + redFlagsHtml + '</div>' +
          '<details class="portal-details">' +
            '<summary>DTC Phishing Bingo — Bekijk alle 12 herkenningssignalen</summary>' +
            '<div class="portal-details__body"><div class="bingo-grid">' + bingoHtml + '</div></div>' +
          '</details>' +
        '</section>' +

        '<section class="portal-card" aria-labelledby="uitleg-stappen-h">' +
          '<h2 id="uitleg-stappen-h">Het Vaste 8-Stappenplan bij Cyberincidenten</h2>' +
          '<div class="steps-principle">' + esc(C.incidentPrinciple) + '</div>' +
          '<div class="phase-legend">' +
            '<span class="phase-pill phase-pill--stop">Stap 1–4: Schade stoppen</span>' +
            '<span class="phase-pill phase-pill--report">Stap 5–7: Melden &amp; Aangifte</span>' +
            '<span class="phase-pill phase-pill--recover">Stap 8: Herstel &amp; Praten</span>' +
          '</div>' +
          '<ol class="steps-list">' + stepsHtml + '</ol>' +
        '</section>' +

        '<section class="portal-card" aria-labelledby="uitleg-meldpunten-h">' +
          '<h2 id="uitleg-meldpunten-h">Alle 13 Officiële Nederlandse Meldpunten &amp; 6 Ondersteunende Tools</h2>' +
          '<p class="portal-section-lead">Gebruik uitsluitend officiële Nederlandse instanties en check-tools. Zoek het nummer van je eigen bank altijd zelf op.</p>' +
          '<div class="filter-bar" role="group" aria-label="Filter meldpunten op categorie">' + mpFilterButtons + '</div>' +
          mainMeldpuntenSection +
          toolsMeldpuntenSection +
        '</section>' +

        '<section class="care-box" aria-labelledby="uitleg-welzijn-h" data-sextortion-care>' +
          '<h2 id="uitleg-welzijn-h">Sextortion, Deepnudes &amp; Online Welzijn (Zonder Schaamte)</h2>' +
          '<p class="care-box__reassurance">Het is nooit jouw schuld. ' + esc(care.sextortion.coreMessage) + '</p>' +
          '<p>Schaam je niet: hulp vragen is sterk. Word jij of een vriend(in) afgeperst met echte of met AI gemaakte beelden?</p>' +
          '<ol class="imscc-steps-list">' +
            '<li><strong>Stop met reageren:</strong> betaal nooit en stuur geen nieuwe foto\'s of video\'s.</li>' +
            '<li><strong>Bewaar bewijs:</strong> maak screenshots van chats en profielen zonder beelden door te sturen.</li>' +
            '<li><strong>Schakel direct vertrouwelijke hulp in:</strong> neem contact op met Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl of Slachtofferhulp (0900-0101).</li>' +
            '<li><strong>Praat met iemand die je vertrouwt:</strong> een ouder, mentor, docent of vertrouwenspersoon op school.</li>' +
          '</ol>' +
          '<div class="care-helplines-grid">' + sextortionHelplines + '</div>' +
          '<div class="meldcultuur-box">' +
            '<strong>Open meldcultuur op school en stage:</strong> ' +
            esc(care.meldcultuur.coreMessage) + ' ' + esc(care.meldcultuur.actionGuidance) +
          '</div>' +
        '</section>' +

        '<section class="portal-card" aria-labelledby="uitleg-juridisch-h">' +
          '<h2 id="uitleg-juridisch-h">Juridische Basiskennis (HALT, Strafrecht &amp; AVG)</h2>' +
          '<div class="legal-grid">' + legalHtml + '</div>' +
        '</section>';

      /* Wire meldpunt filter chips */
      var chips = panel.querySelectorAll('[data-meldpunt-filter]');
      for (var k = 0; k < chips.length; k++) {
        chips[k].addEventListener('click', function (ev) {
          playSound('click');
          state.meldpuntFilter = ev.currentTarget.getAttribute('data-meldpunt-filter') || 'all';
          renderUitlegTab();
          announce('Meldpunten gefilterd.');
        });
      }

      /* Wire N1 read-aloud button inside uitleg */
      var readBtn = panel.querySelector('[data-portal-read-aloud]');
      if (readBtn) {
        readBtn.addEventListener('click', toggleReadAloud);
      }
    }

    /* ----------------------------------------------------------------------
       Tab 3: Echte Gebeurtenissen (8 Stats + Filters + All 21 Incidents)
       ---------------------------------------------------------------------- */
    function matchesIncidentCat(inc, catKey) {
      if (catKey === 'all') {
        return true;
      }
      var cat = String(inc.category || '');
      if (catKey === 'phishing') {
        return /phishing|ceo-fraude|spearphishing/i.test(cat);
      }
      if (catKey === 'ransomware') {
        return /ransomware|cyberaanval|certificaten|incident-response/i.test(cat);
      }
      if (catKey === 'datalek') {
        return /datalek|wachtwoorden|accountovername/i.test(cat);
      }
      if (catKey === 'ai') {
        return /ai-deepfake/i.test(cat);
      }
      return true;
    }

    function renderGebeurtenissenTab() {
      var panel = document.getElementById('panel-gebeurtenissen');
      if (!panel) {
        return;
      }

      var statsHtml = C.stats.map(function (st) {
        return (
          '<article class="stat-tile">' +
            '<span class="stat-tile__metric">' + esc(st.metric) + '</span>' +
            '<span class="stat-tile__label">' + esc(st.label) + '</span>' +
            '<p class="stat-tile__detail">' + esc(st.detail) + '</p>' +
            '<span class="stat-tile__source">Bron: ' + esc(st.source) + '</span>' +
          '</article>'
        );
      }).join('');

      var weekFilters = [
        { key: 'all', label: 'Alle weken (21)' },
        { key: '1', label: 'Week 1' },
        { key: '2', label: 'Week 2' },
        { key: '3', label: 'Week 3' },
        { key: '4', label: 'Week 4' },
        { key: '5', label: 'Week 5' }
      ];
      var catFilters = [
        { key: 'all', label: 'Alle thema\'s' },
        { key: 'phishing', label: 'Phishing & CEO-fraude' },
        { key: 'ransomware', label: 'Ransomware & Keten' },
        { key: 'datalek', label: 'Datalekken & Accounts' },
        { key: 'ai', label: 'AI & Deepfakes' }
      ];

      var weekFilterHtml = weekFilters.map(function (wf) {
        var active = state.incidentWeekFilter === wf.key;
        return (
          '<button type="button" class="chip" data-incident-week-filter="' + wf.key + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
            esc(wf.label) +
          '</button>'
        );
      }).join('');

      var catFilterHtml = catFilters.map(function (cf) {
        var active = state.incidentCatFilter === cf.key;
        return (
          '<button type="button" class="chip" data-incident-cat-filter="' + cf.key + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
            esc(cf.label) +
          '</button>'
        );
      }).join('');

      /* Never mutate frozen C.incidents — filter onto fresh array */
      var filtered = C.incidents.filter(function (inc) {
        var weekOk = state.incidentWeekFilter === 'all' ||
          (inc.weeks && inc.weeks.indexOf(parseInt(state.incidentWeekFilter, 10)) !== -1);
        var catOk = matchesIncidentCat(inc, state.incidentCatFilter);
        return weekOk && catOk;
      });

      var hasActiveFilter = state.incidentWeekFilter !== 'all' || state.incidentCatFilter !== 'all';

      var cardsHtml = filtered.length
        ? '<div class="incidents-grid">' + filtered.map(function (inc) {
            var dateStr = inc.dateLabel || (inc.year !== null && inc.year !== undefined ? String(inc.year) : 'Doorlopend');
            var regionStr = REGION_LABELS[inc.region] || inc.region || 'Nederland';
            var primaryWeek = (inc.weeks && inc.weeks.length > 0) ? inc.weeks[0] : 1;
            var gameMeta = C.getGameMeta(state.level, primaryWeek);
            var levelMatches = inc.levels && inc.levels.indexOf(state.level) !== -1;
            var lessonText = state.level <= 2 ? inc.lessonSimpleNl : inc.lessonDetailedNl;
            var weekTags = (inc.weeks || []).map(function (w) {
              return '<span class="portal-chip-tag">Week ' + w + '</span>';
            }).join('');

            return (
              '<article class="incident-card" data-incident-card="' + esc(inc.id) + '">' +
                '<div class="incident-card__badges">' +
                  '<span class="portal-chip-tag portal-chip-tag--red">' + esc(dateStr) + '</span>' +
                  '<span class="portal-chip-tag">' + esc(regionStr) + '</span>' +
                  weekTags +
                  (levelMatches ? '<span class="portal-chip-tag portal-chip-tag--info">Past bij Niveau ' + state.level + '</span>' : '') +
                '</div>' +
                '<h3>' + esc(inc.title) + '</h3>' +
                '<div class="incident-card__facts">' +
                  '<p><strong>Wat gebeurde er?</strong> ' + esc(inc.mechanism) + '</p>' +
                  '<p><strong>Impact:</strong> ' + esc(inc.impact) + '</p>' +
                '</div>' +
                '<div class="incident-card__lesson">' +
                  '<strong>Wat leer je hiervan (Niveau ' + state.level + ')?</strong> ' + esc(lessonText) +
                '</div>' +
                '<p class="incident-card__sources">Bronnen: ' + esc((inc.sources || []).join(' · ')) + '</p>' +
                (gameMeta
                  ? '<div class="incident-card__footer">' +
                      '<a class="btn btn-secondary" data-incident-game-link="' + esc(gameMeta.id) + '" href="' + esc(gameMeta.path) + '">' +
                        svgIcon('shield', 16) +
                        '<span>Oefen in Week ' + primaryWeek + ' game (Niveau ' + state.level + ')</span>' +
                      '</a>' +
                    '</div>'
                  : '') +
              '</article>'
            );
          }).join('') + '</div>'
        : '<div class="empty-filter-state">' +
            '<p><strong>Geen incidenten gevonden voor deze filtercombinatie.</strong></p>' +
            '<button type="button" class="btn btn-primary" data-incident-reset-filter>Toon alle 21 echte gebeurtenissen</button>' +
          '</div>';

      panel.innerHTML =
        '<div class="portal-section-heading">' +
          '<h2>Echte Gebeurtenissen — 21 Geverifieerde Cyberincidenten (2011–2026)</h2>' +
          '<p class="portal-section-lead">Geen verzonnen verhalen, maar echte incidenten uit Nederland, Europa en de wereld — gekoppeld aan elke lesweek en jouw MBO-niveau.</p>' +
        '</div>' +
        '<div class="stats-strip" aria-label="Geverifieerde Nederlandse en Europese cijfers">' + statsHtml + '</div>' +
        '<div class="incidents-toolbar">' +
          '<div class="filter-group">' +
            '<span class="filter-group__label">Filter op lesweek</span>' +
            '<div class="filter-bar" role="group" aria-label="Filter incidenten op lesweek">' + weekFilterHtml + '</div>' +
          '</div>' +
          '<div class="filter-group">' +
            '<span class="filter-group__label">Filter op thema</span>' +
            '<div class="filter-bar" role="group" aria-label="Filter incidenten op thema">' + catFilterHtml + '</div>' +
          '</div>' +
          '<div class="incidents-count-row">' +
            '<span class="incidents-count" data-incidents-count>' + filtered.length + ' van ' + C.incidents.length + ' echte gebeurtenissen</span>' +
            (hasActiveFilter
              ? '<button type="button" class="btn btn-secondary" data-incident-reset-filter>Filters wissen</button>'
              : '') +
          '</div>' +
        '</div>' +
        cardsHtml;

      var wBtns = panel.querySelectorAll('[data-incident-week-filter]');
      for (var i = 0; i < wBtns.length; i++) {
        wBtns[i].addEventListener('click', function (ev) {
          playSound('click');
          state.incidentWeekFilter = ev.currentTarget.getAttribute('data-incident-week-filter') || 'all';
          renderGebeurtenissenTab();
          announce('Incidenten gefilterd op week.');
        });
      }

      var cBtns = panel.querySelectorAll('[data-incident-cat-filter]');
      for (var j = 0; j < cBtns.length; j++) {
        cBtns[j].addEventListener('click', function (ev) {
          playSound('click');
          state.incidentCatFilter = ev.currentTarget.getAttribute('data-incident-cat-filter') || 'all';
          renderGebeurtenissenTab();
          announce('Incidenten gefilterd op thema.');
        });
      }

      var rBtns = panel.querySelectorAll('[data-incident-reset-filter]');
      for (var r = 0; r < rBtns.length; r++) {
        rBtns[r].addEventListener('click', function () {
          playSound('click');
          state.incidentWeekFilter = 'all';
          state.incidentCatFilter = 'all';
          renderGebeurtenissenTab();
          announce('Alle 21 echte gebeurtenissen worden getoond.');
        });
      }
    }

    /* ----------------------------------------------------------------------
       Tab 4: Voortgangspaspoort (Live SafeStorage + Printable A4 Sheet)
       ---------------------------------------------------------------------- */
    function renderPaspoortTab(progress, preserveInputFocus) {
      var panel = document.getElementById('panel-paspoort');
      if (!panel) {
        return;
      }
      var lvlMeta = C.getLevel(state.level);
      var games = (progress && progress.games) || {};
      var profile = resolvePassportProfile(progress);

      /* If user is actively typing inside passport inputs, preserve current values */
      var existingNameEl = panel.querySelector('[data-passport-name]');
      var existingClassEl = panel.querySelector('[data-passport-class]');
      var activeEl = document.activeElement;
      if (preserveInputFocus && existingNameEl && existingClassEl && (activeEl === existingNameEl || activeEl === existingClassEl)) {
        updatePassportSheetOnly(progress, existingNameEl.value.trim(), existingClassEl.value.trim());
        return;
      }

      var svg = getSVG();
      var crestLockup = (svg && typeof svg.buildRocvaCrest === 'function')
        ? svg.buildRocvaCrest({ variant: 'lockup', theme: 'light', width: 240, height: 48 })
        : '';

      panel.innerHTML =
        '<div class="portal-section-heading no-print">' +
          '<h2>Printbaar Voortgangspaspoort — ' + esc(lvlMeta.name) + '</h2>' +
          '<p class="portal-section-lead">Vul je naam in en sla jouw complete 5-wekenoverzicht met verificatiecodes op als PDF of print voor je docent.</p>' +
        '</div>' +
        '<div class="passport-controls no-print">' +
          '<div class="passport-form-grid">' +
            '<div class="form-field">' +
              '<label class="form-label" for="passport-student-name">Volledige naam student</label>' +
              '<input id="passport-student-name" class="input" type="text" data-passport-name autocomplete="name" placeholder="Bijv. Sanne de Vries">' +
            '</div>' +
            '<div class="form-field">' +
              '<label class="form-label" for="passport-student-class">Klas / groep (optioneel)</label>' +
              '<input id="passport-student-class" class="input" type="text" data-passport-class autocomplete="off" placeholder="Bijv. MBO2-A">' +
            '</div>' +
            '<div class="passport-print-col">' +
              '<button type="button" class="btn btn-primary" data-print-passport>' +
                svgIcon('print', 18) + '<span>Printen / Opslaan als PDF</span>' +
              '</button>' +
            '</div>' +
          '</div>' +
          '<p class="form-hint">Je voortgang wordt automatisch lokaal bijgehouden in deze browser (opslagkey <code>rocva_cyber_v1</code>). Verificatiecodes worden gegenereerd in elke praktijkgame vanaf 80%.</p>' +
        '</div>' +
        '<article class="passport-sheet" data-passport-sheet>' +
          '<div class="passport-sheet__header">' +
            '<div class="passport-sheet__brand">' +
              crestLockup +
              '<h3>Voortgangspaspoort — Cyber Awareness MBO</h3>' +
            '</div>' +
            '<div class="passport-sheet__meta-date">Uitdraai: <span data-passport-date>' + esc(formatTodayDutch()) + '</span></div>' +
          '</div>' +
          '<div class="passport-summary-grid">' +
            '<div class="passport-meta-cell">' +
              '<span class="passport-meta-cell__label">Student</span>' +
              '<span class="passport-meta-cell__value" data-passport-display-name></span>' +
            '</div>' +
            '<div class="passport-meta-cell">' +
              '<span class="passport-meta-cell__label">Klas / groep</span>' +
              '<span class="passport-meta-cell__value" data-passport-display-class></span>' +
            '</div>' +
            '<div class="passport-meta-cell">' +
              '<span class="passport-meta-cell__label">MBO-niveau</span>' +
              '<span class="passport-meta-cell__value" data-passport-display-level></span>' +
            '</div>' +
            '<div class="passport-meta-cell">' +
              '<span class="passport-meta-cell__label">Totaalvoortgang</span>' +
              '<span class="passport-meta-cell__value" data-passport-display-total></span>' +
            '</div>' +
          '</div>' +
          '<div class="passport-meter-wrap">' +
            '<div class="passport-meter-track" role="progressbar" aria-label="Voortgang 5-weekse module" aria-valuemin="0" aria-valuemax="5" aria-valuenow="0" data-passport-progress-bar>' +
              '<div class="passport-meter-fill" data-passport-meter-fill style="width: 0%;"></div>' +
            '</div>' +
          '</div>' +
          '<table class="passport-table">' +
            '<caption>Overzicht per lesweek voor ' + esc(lvlMeta.name) + ' (' + esc(lvlMeta.nlqf) + ')</caption>' +
            '<thead>' +
              '<tr>' +
                '<th scope="col">Week</th>' +
                '<th scope="col">Praktijkgame</th>' +
                '<th scope="col">Status</th>' +
                '<th scope="col">Score</th>' +
                '<th scope="col">Verificatiecode</th>' +
                '<th scope="col">Datum</th>' +
              '</tr>' +
            '</thead>' +
            '<tbody data-passport-tbody></tbody>' +
          '</table>' +
          '<div class="passport-footnote">' +
            '<p data-passport-cross-level></p>' +
            '<p>Verificatiecodes zijn direct te controleren door docenten via <strong>docent.html</strong> (Verificatiecode-Checker). Kaders: MBO Raad 3.1 (4.1/4.2) · DigComp 3.0 Area 4 · SBB K0022/K0023 · Burgerschap (instellingsexamen 2027).</p>' +
          '</div>' +
        '</article>';

      var nameInput = panel.querySelector('[data-passport-name]');
      var classInput = panel.querySelector('[data-passport-class]');
      if (nameInput) {
        nameInput.value = profile.studentName;
      }
      if (classInput) {
        classInput.value = profile.studentClass;
      }

      updatePassportSheetOnly(progress, profile.studentName, profile.studentClass);

      function onProfileChange() {
        var nm = nameInput ? nameInput.value.trim() : '';
        var cl = classInput ? classInput.value.trim() : '';
        try {
          core.SafeStorage.set('portal_passport_profile', {
            studentName: nm,
            studentClass: cl,
            updatedAt: new Date().toISOString()
          });
        } catch (_err) {
          // SafeStorage in-memory fallback handles errors cleanly
        }
        updatePassportSheetOnly(readProgressSafe(), nm, cl);
      }

      if (nameInput) {
        nameInput.addEventListener('input', onProfileChange);
      }
      if (classInput) {
        classInput.addEventListener('input', onProfileChange);
      }

      var printBtn = panel.querySelector('[data-print-passport]');
      if (printBtn) {
        printBtn.addEventListener('click', function () {
          playSound('click');
          if (state.tab !== 'paspoort') {
            setActiveTab('paspoort', { focus: false, silent: true });
          }
          try {
            window.print();
          } catch (_err) {
            // ignore print errors in headless environments
          }
        });
      }
    }

    function updatePassportSheetOnly(progress, studentName, studentClass) {
      var panel = document.getElementById('panel-paspoort');
      if (!panel) {
        return;
      }
      var lvlMeta = C.getLevel(state.level);
      var games = (progress && progress.games) || {};
      var passedCount = 0;

      var dispName = panel.querySelector('[data-passport-display-name]');
      var dispClass = panel.querySelector('[data-passport-display-class]');
      var dispLevel = panel.querySelector('[data-passport-display-level]');
      var dispTotal = panel.querySelector('[data-passport-display-total]');
      var barEl = panel.querySelector('[data-passport-progress-bar]');
      var fillEl = panel.querySelector('[data-passport-meter-fill]');
      var tbody = panel.querySelector('[data-passport-tbody]');
      var crossEl = panel.querySelector('[data-passport-cross-level]');

      if (dispName) {
        dispName.textContent = studentName || 'Nog niet ingevuld';
      }
      if (dispClass) {
        dispClass.textContent = studentClass || '—';
      }
      if (dispLevel && lvlMeta) {
        dispLevel.textContent = lvlMeta.name + ' (' + lvlMeta.taalniveau + ')';
      }

      if (tbody) {
        tbody.textContent = '';
        for (var i = 0; i < C.weeks.length; i++) {
          var wk = C.weeks[i];
          var game = C.getGameMeta(state.level, wk.week);
          if (!game) {
            continue;
          }
          var rec = getValidGameRecord(games, game.id);
          var safeScore = getSafeRecordScore(rec);
          var isPassed = Boolean(rec && rec.passed && safeScore !== null && safeScore >= 80);
          if (isPassed) {
            passedCount += 1;
          }

          var tr = document.createElement('tr');
          tr.setAttribute('data-passport-row', String(wk.week));

          var tdWeek = document.createElement('td');
          tdWeek.setAttribute('data-col-label', 'Week');
          var strongWk = document.createElement('strong');
          strongWk.textContent = 'Week ' + wk.week;
          tdWeek.appendChild(strongWk);
          tr.appendChild(tdWeek);

          var tdGame = document.createElement('td');
          tdGame.setAttribute('data-col-label', 'Praktijkgame');
          tdGame.textContent = game.gameTitle;
          tr.appendChild(tdGame);

          var tdStatus = document.createElement('td');
          tdStatus.setAttribute('data-col-label', 'Status');
          var pill = document.createElement('span');
          if (isPassed) {
            pill.className = 'status-pill status-pill--passed';
            pill.innerHTML = svgStatusIcon('success', 14);
            var sTxt1 = document.createElement('span');
            sTxt1.textContent = 'Gehaald ≥80%';
            pill.appendChild(sTxt1);
          } else if (rec && safeScore !== null) {
            pill.className = 'status-pill status-pill--attempted';
            pill.innerHTML = svgStatusIcon('warning', 14);
            var sTxt2 = document.createElement('span');
            sTxt2.textContent = 'Bezig (<80%)';
            pill.appendChild(sTxt2);
          } else {
            pill.className = 'status-pill status-pill--open';
            pill.innerHTML = svgStatusIcon('info', 14);
            var sTxt3 = document.createElement('span');
            sTxt3.textContent = 'Nog open';
            pill.appendChild(sTxt3);
          }
          tdStatus.appendChild(pill);
          tr.appendChild(tdStatus);

          var tdScore = document.createElement('td');
          tdScore.setAttribute('data-col-label', 'Score');
          tdScore.textContent = safeScore !== null ? (String(safeScore) + '%') : '—';
          tr.appendChild(tdScore);

          var tdCode = document.createElement('td');
          tdCode.setAttribute('data-col-label', 'Verificatiecode');
          var safeCode = (isPassed && rec && typeof rec.code === 'string') ? rec.code.trim() : '';
          if (safeCode) {
            var codeEl = document.createElement('code');
            codeEl.textContent = safeCode;
            tdCode.appendChild(codeEl);
          } else {
            tdCode.textContent = '—';
          }
          tr.appendChild(tdCode);

          var tdDate = document.createElement('td');
          tdDate.setAttribute('data-col-label', 'Datum');
          tdDate.textContent = (rec && typeof rec.completedAt === 'string' && rec.completedAt)
            ? formatDutchDate(rec.completedAt)
            : '—';
          tr.appendChild(tdDate);

          tbody.appendChild(tr);
        }
      }

      var pct = Math.round((passedCount / 5) * 100);
      if (dispTotal) {
        dispTotal.textContent = passedCount + ' / 5 weken (' + pct + '%)';
      }
      if (barEl) {
        barEl.setAttribute('aria-valuenow', String(passedCount));
      }
      if (fillEl) {
        fillEl.style.width = pct + '%';
        fillEl.classList.toggle('is-complete', passedCount === 5);
      }

      var totalAll = (progress && progress.summary && progress.summary.completedCount) || 0;
      if (crossEl) {
        crossEl.textContent = totalAll > 0
          ? 'Totaal behaald over alle 4 MBO-niveaus samen: ' + totalAll + ' van 20 praktijkgames.'
          : 'Nog geen praktijkgames afgerond op dit apparaat. Start Week 1 in de 5-Weekse Route.';
      }
    }

    /* ----------------------------------------------------------------------
       Tab Switching & WAI-ARIA APG Keyboard Navigation
       ---------------------------------------------------------------------- */
    function setActiveTab(tabId, opts) {
      var o = opts || {};
      if (VALID_TABS.indexOf(tabId) === -1) {
        tabId = 'lessen';
      }
      state.tab = tabId;
      document.body.setAttribute('data-active-tab', tabId);

      var tabBtns = document.querySelectorAll('[role="tab"][data-tab]');
      for (var i = 0; i < tabBtns.length; i++) {
        var btn = tabBtns[i];
        var id = btn.getAttribute('data-tab');
        var isSel = id === tabId;
        btn.setAttribute('aria-selected', isSel ? 'true' : 'false');
        btn.setAttribute('tabindex', isSel ? '0' : '-1');
        var panel = document.getElementById('panel-' + id);
        if (panel) {
          if (isSel) {
            panel.removeAttribute('hidden');
          } else {
            panel.setAttribute('hidden', '');
          }
        }
        if (isSel && o.focus) {
          btn.focus();
        }
      }

      if (!o.silent) {
        stopReadAloud();
        safeUrlSync({ level: state.level, tab: state.tab });
        announce('Tabblad ' + tabId + ' geopend.');
      }
    }

    function setActiveLevel(newLevel, opts) {
      var o = opts || {};
      var parsed = parseValidLevel(newLevel);
      if (!parsed) {
        return;
      }
      state.level = parsed;
      try {
        core.SafeStorage.set('portal_selected_level', parsed);
      } catch (_err) {
        // ignore
      }
      var progress = readProgressSafe();
      renderHeroAndLevelBar(progress);
      renderLessenTab(progress);
      renderUitlegTab();
      renderGebeurtenissenTab();
      renderPaspoortTab(progress, false);

      if (!o.silent) {
        stopReadAloud();
        safeUrlSync({ level: state.level, tab: state.tab });
        var lvlMeta = C.getLevel(state.level);
        announce('MBO-niveau gewijzigd naar ' + (lvlMeta ? lvlMeta.name : ('Niveau ' + state.level)) + '.');
      }
    }

    function refreshProgressViews() {
      var progress = readProgressSafe();
      renderHeroAndLevelBar(progress);
      renderLessenTab(progress);
      renderPaspoortTab(progress, true);
    }

    /* Wire level selector buttons */
    var levelBtns = document.querySelectorAll('[data-level-select]');
    for (var l = 0; l < levelBtns.length; l++) {
      levelBtns[l].addEventListener('click', function (ev) {
        playSound('click');
        var lv = ev.currentTarget.getAttribute('data-level-select');
        setActiveLevel(lv, { silent: false });
      });
    }

    /* Wire N1 support bar read-aloud button */
    var topReadBtn = document.querySelector('[data-n1-support-bar] [data-portal-read-aloud]');
    if (topReadBtn) {
      topReadBtn.addEventListener('click', toggleReadAloud);
    }

    /* Wire WAI-ARIA APG Tabs */
    var tablist = document.querySelector('[role="tablist"]');
    var tabNodes = tablist ? Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"][data-tab]')) : [];
    tabNodes.forEach(function (tabEl, idx) {
      tabEl.addEventListener('click', function () {
        playSound('click');
        setActiveTab(tabEl.getAttribute('data-tab'), { focus: false, silent: false });
      });

      tabEl.addEventListener('keydown', function (ev) {
        var nextIdx = null;
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') {
          nextIdx = (idx + 1) % tabNodes.length;
        } else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') {
          nextIdx = (idx - 1 + tabNodes.length) % tabNodes.length;
        } else if (ev.key === 'Home') {
          nextIdx = 0;
        } else if (ev.key === 'End') {
          nextIdx = tabNodes.length - 1;
        } else if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          playSound('click');
          setActiveTab(tabEl.getAttribute('data-tab'), { focus: true, silent: false });
          return;
        }
        if (nextIdx !== null) {
          ev.preventDefault();
          playSound('click');
          var targetTab = tabNodes[nextIdx];
          setActiveTab(targetTab.getAttribute('data-tab'), { focus: true, silent: false });
        }
      });
    });

    /* Live cross-tab & return-from-game synchronization */
    window.addEventListener('storage', function (ev) {
      if (!ev || !ev.key || ev.key === core.STORAGE_KEY) {
        refreshProgressViews();
      }
    });
    window.addEventListener('focus', refreshProgressViews);
    window.addEventListener('pageshow', refreshProgressViews);
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') {
        refreshProgressViews();
      }
    });

    /* Initial Boot: resolve level + tab and pre-render ALL 4 panels immediately */
    state.level = resolveInitialLevel();
    state.tab = resolveInitialTab();
    setActiveLevel(state.level, { silent: true });
    setActiveTab(state.tab, { focus: false, silent: true });
  }

  /* ========================================================================
     TEACHER HUB CONTROLLER (docent.html — body[data-portal-page="docent"])
     ======================================================================== */
  function initDocentHub() {
    var C = getCurriculum();
    var core = getCore();
    if (!C || !core) {
      return;
    }

    if (core.EmbedMode && typeof core.EmbedMode.apply === 'function') {
      core.EmbedMode.apply();
    }

    /* ----------------------------------------------------------------------
       1. SpeedGrader Verificatiecode-Checker (100% XSS-Proof via .textContent)
       ---------------------------------------------------------------------- */
    var verifyForm = document.querySelector('[data-verify-form]');
    var codeInput = document.querySelector('[data-verify-code-input]');
    var nameInput = document.querySelector('[data-verify-name-input]');
    var resultEl = document.querySelector('[data-verify-result]');
    var resetBtn = document.querySelector('[data-verify-reset]');

    function renderVerifyResult(res, rawName) {
      if (!resultEl) {
        return;
      }
      resultEl.textContent = '';
      resultEl.classList.remove('verify-result--valid', 'verify-result--invalid');
      resultEl.setAttribute('data-verify-status', res.valid ? 'valid' : 'invalid');
      resultEl.classList.add(res.valid ? 'verify-result--valid' : 'verify-result--invalid');

      var header = document.createElement('div');
      header.className = 'verify-result__header';
      var iconWrap = document.createElement('span');
      iconWrap.innerHTML = svgStatusIcon(res.valid ? 'success' : 'danger', 22);
      var titleSpan = document.createElement('span');
      titleSpan.textContent = res.valid ? 'Geldige verificatiecode' : 'Ongeldige verificatiecode';
      header.appendChild(iconWrap);
      header.appendChild(titleSpan);
      resultEl.appendChild(header);

      if (res.valid) {
        var lvlMeta = C.getLevel(res.level);
        var gameMeta = C.getGameMeta(res.level, res.week);
        var dl = document.createElement('dl');
        dl.className = 'verify-result__dl';

        var rows = [
          ['Verificatiecode', res.code],
          ['Studentnaam (genormaliseerd)', String(rawName || '').trim() + ' (' + res.normalizedName + ')'],
          ['MBO-niveau', lvlMeta ? ('Niveau ' + res.level + ' — ' + lvlMeta.name) : ('Niveau ' + res.level)],
          ['Lesweek & praktijkgame', gameMeta ? ('Week ' + res.week + ' — ' + gameMeta.gameTitle) : ('Week ' + res.week)],
          ['Behaalde score', String(res.score) + '% (geslaagd, drempel ≥ 80%)']
        ];

        rows.forEach(function (pair) {
          var item = document.createElement('div');
          item.className = 'verify-result__dl-item';
          var dt = document.createElement('dt');
          dt.textContent = pair[0];
          var dd = document.createElement('dd');
          dd.textContent = pair[1];
          item.appendChild(dt);
          item.appendChild(dd);
          dl.appendChild(item);
        });

        resultEl.appendChild(dl);
      } else {
        var reasonP = document.createElement('p');
        reasonP.textContent = res.reason || 'Verificatiecode kon niet worden bevestigd.';
        resultEl.appendChild(reasonP);

        var tipP = document.createElement('p');
        tipP.className = 'form-hint';
        tipP.textContent = 'Tip: controleer of de studentnaam exact overeenkomt met de naam op het certificaat (hoofdletters en dubbele spaties worden automatisch genegeerd).';
        resultEl.appendChild(tipP);
      }
    }

    if (verifyForm && codeInput && nameInput && resultEl) {
      verifyForm.addEventListener('submit', function (ev) {
        ev.preventDefault();
        var rawCode = codeInput.value || '';
        var rawName = nameInput.value || '';
        var res = core.VerifyCode.verify(rawCode, rawName);
        renderVerifyResult(res, rawName);
      });
    }

    if (resetBtn && codeInput && nameInput && resultEl) {
      resetBtn.addEventListener('click', function () {
        codeInput.value = '';
        nameInput.value = '';
        resultEl.textContent = '';
        resultEl.removeAttribute('data-verify-status');
        resultEl.classList.remove('verify-result--valid', 'verify-result--invalid');
        var idleP = document.createElement('p');
        idleP.textContent = 'Vul een verificatiecode en studentnaam in en klik op Controleer verificatiecode.';
        resultEl.appendChild(idleP);
        codeInput.focus();
      });
    }

    /* ----------------------------------------------------------------------
       2. Canvas <iframe> Embed-Code Generator (Dual Mode: Game default | Lesson)
       ---------------------------------------------------------------------- */
    var embedTargetEl = document.querySelector('[data-embed-target]');
    var embedLevelEl = document.querySelector('[data-embed-level]');
    var embedWeekEl = document.querySelector('[data-embed-week]');
    var embedCodeEl = document.querySelector('[data-embed-code]');
    var embedCopyBtn = document.querySelector('[data-embed-copy-btn]');
    var embedCopyStatus = document.querySelector('[data-embed-copy-status]');
    var embedOpenLink = document.querySelector('[data-embed-open-link]');
    var embedSummaryEl = document.querySelector('[data-embed-game-summary]');

    function buildCanvasIframeSnippet(level, week, targetMode) {
      var mode = targetMode === 'lesson' ? 'lesson' : 'game';
      var game = C.getGameMeta(level, week);
      if (!game) {
        return '';
      }
      var relPath = mode === 'lesson'
        ? ('lessons/n' + level + '-w' + week + '-les.html')
        : game.path;
      var srcUrl = GITHUB_PAGES_BASE_URL + '/' + relPath + '?embed=true';
      var cleanGameTitle = String(game.gameTitle || '').trim().replace(
        new RegExp('\\s*\\((?:MBO\\s+)?Niveau\\s+' + level + '\\)\\s*$'),
        ''
      );
      var titlePrefix = mode === 'lesson'
        ? 'ROCvA Cyber Awareness — Complete Les Week '
        : 'ROCvA Cyber Awareness — Week ';
      var safeTitle = esc(titlePrefix + week + ': ' + cleanGameTitle + ' (MBO Niveau ' + level + ')');
      var iframeH = mode === 'lesson' ? '860' : '780';
      return (
        '<iframe src="' + srcUrl + '" title="' + safeTitle +
        '" width="100%" height="' + iframeH + '" style="width: 100%; height: ' + iframeH + 'px; border: 1px solid #DCE2EA; border-radius: 8px; background: #F4F5F7;"' +
        ' allow="fullscreen" allowfullscreen="allowfullscreen" loading="lazy"></iframe>'
      );
    }

    function updateEmbedGenerator() {
      if (!embedLevelEl || !embedWeekEl || !embedCodeEl) {
        return;
      }
      var mode = (embedTargetEl && embedTargetEl.value === 'lesson') ? 'lesson' : 'game';
      var lvl = parseValidLevel(embedLevelEl.value) || 1;
      var wk = parseInt(embedWeekEl.value, 10);
      if (!(wk >= 1 && wk <= 5)) {
        wk = 1;
      }
      var game = C.getGameMeta(lvl, wk);
      if (!game) {
        return;
      }
      var relPath = mode === 'lesson'
        ? ('lessons/n' + lvl + '-w' + wk + '-les.html')
        : game.path;
      var snippet = buildCanvasIframeSnippet(lvl, wk, mode);
      /* Dual-write BOTH .textContent and .value so text_content() & input_value() match */
      embedCodeEl.textContent = snippet;
      embedCodeEl.value = snippet;

      if (embedOpenLink) {
        embedOpenLink.setAttribute('href', relPath);
        embedOpenLink.textContent = mode === 'lesson'
          ? 'Open lokale complete les in nieuw tabblad'
          : 'Open lokale game in nieuw tabblad';
      }

      if (embedSummaryEl) {
        var targetUrl = GITHUB_PAGES_BASE_URL + '/' + relPath + '?embed=true';
        embedSummaryEl.textContent = '';

        var line1 = document.createElement('div');
        var strongTitle = document.createElement('strong');
        strongTitle.textContent = (mode === 'lesson' ? 'Geselecteerde complete les' : 'Geselecteerde praktijkgame') +
          ' (Niveau ' + lvl + ' · Week ' + wk + '): ';
        line1.appendChild(strongTitle);
        line1.appendChild(document.createTextNode(
          mode === 'lesson'
            ? ('5-fasen les (3D-model, uitlegvideo, casus & praktijkgame) — ' + game.gameTitle)
            : (game.gameTitle + ' (~' + game.estimatedMinutes + ' min · MBO Raad ' + game.mboRaad + ')')
        ));
        embedSummaryEl.appendChild(line1);

        var line2 = document.createElement('div');
        line2.appendChild(document.createTextNode('Embed-URL: '));
        var urlCode = document.createElement('code');
        urlCode.textContent = targetUrl;
        line2.appendChild(urlCode);
        embedSummaryEl.appendChild(line2);

        var line3 = document.createElement('div');
        line3.className = 'form-hint';
        line3.textContent = 'DigComp 3.0: ' + (game.digComp || []).join(', ') + ' · Certificaatdrempel: ≥' + game.passThreshold + '%';
        embedSummaryEl.appendChild(line3);
      }

      if (embedCopyStatus) {
        embedCopyStatus.textContent = '';
      }
    }

    if (embedLevelEl && embedWeekEl) {
      if (embedTargetEl) {
        embedTargetEl.addEventListener('change', updateEmbedGenerator);
        embedTargetEl.addEventListener('input', updateEmbedGenerator);
      }
      embedLevelEl.addEventListener('change', updateEmbedGenerator);
      embedLevelEl.addEventListener('input', updateEmbedGenerator);
      embedWeekEl.addEventListener('change', updateEmbedGenerator);
      embedWeekEl.addEventListener('input', updateEmbedGenerator);
      updateEmbedGenerator();
    }

    function copyTextWithFallback(text, onDone) {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(text).then(
          function () { onDone(true); },
          function () { fallbackCopy(text, onDone); }
        );
      } else {
        fallbackCopy(text, onDone);
      }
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
        onDone(!!ok);
      } catch (_err) {
        onDone(false);
      }
    }

    if (embedCopyBtn && embedCodeEl) {
      embedCopyBtn.addEventListener('click', function () {
        var snippet = embedCodeEl.value || embedCodeEl.textContent || '';
        copyTextWithFallback(snippet, function (copied) {
          if (embedCopyStatus) {
            embedCopyStatus.textContent = copied
              ? 'Embed-code gekopieerd naar klembord! Plak in Canvas via </> HTML-editor.'
              : 'Code geselecteerd — druk op Ctrl+C (of Cmd+C) om te kopiëren.';
          }
          if (!copied && typeof embedCodeEl.select === 'function') {
            embedCodeEl.focus();
            embedCodeEl.select();
          }
        });
      });
    }

    /* ----------------------------------------------------------------------
       3. Hydrate DigComp 3.0 17-Statement Reference, N1–N4 Table & 4×5 Matrix
       ---------------------------------------------------------------------- */
    var digCompHost = document.querySelector('[data-digcomp-statements-list]');
    if (digCompHost && C.frameworks && C.frameworks.digComp && C.frameworks.digComp.statements) {
      var stMap = C.frameworks.digComp.statements;
      var codes = Object.keys(stMap);
      digCompHost.innerHTML = codes.map(function (code) {
        var st = stMap[code];
        return (
          '<li class="digcomp-item">' +
            '<div class="digcomp-item__head">' +
              '<strong>' + esc(st.code) + '</strong>' +
              (st.aiTag ? '<span class="digcomp-ai-badge">[AI-E]</span>' : '') +
              '<span class="portal-chip-tag">Week ' + esc((st.weeks || []).join(', ')) + '</span>' +
            '</div>' +
            '<span>' + esc(st.summary) + '</span>' +
          '</li>'
        );
      }).join('');
    }

    var levelTableBody = document.querySelector('[data-docent-levels-tbody]');
    if (levelTableBody) {
      levelTableBody.innerHTML = C.getLevels().map(function (lv) {
        var sc = lv.scaffolding || {};
        var scParts = [];
        if (sc.maxSentenceWords) {
          scParts.push('Max. ' + sc.maxSentenceWords + ' woorden/zin');
        }
        if (sc.readAloud) {
          scParts.push('Voorleesknop (speechSynthesis)');
        }
        scParts.push(sc.hintsEnabled ? ('Hints (' + (sc.maxHints >= 99 ? 'onbeperkt' : 'max. ' + sc.maxHints) + ')') : 'Zelfstandig zonder hints');
        if (sc.timePressure) {
          scParts.push('Tijdsdruk / crisismodus');
        }
        return (
          '<tr>' +
            '<th scope="row">' + esc(lv.name) + '<br><span class="matrix-cell__meta">' + esc(lv.nlqf + ' · ' + lv.eqf) + '</span></th>' +
            '<td>' + esc(lv.taalniveau) + '</td>' +
            '<td>' + esc(lv.mboRaad) + '</td>' +
            '<td>' + esc(lv.digComp) + '</td>' +
            '<td>' + esc(lv.sbb) + '</td>' +
            '<td>' + esc(scParts.join(' · ')) + '</td>' +
          '</tr>'
        );
      }).join('');
    }

    var matrixBody = document.querySelector('[data-docent-matrix-tbody]');
    if (matrixBody) {
      matrixBody.innerHTML = C.weeks.map(function (wk) {
        var burgLabels = (wk.burgerschapDimensions || []).map(function (d) {
          return BURGERSCHAP_LABELS[d] || d;
        }).join(', ');

        var levelCells = [1, 2, 3, 4].map(function (lv) {
          var gm = C.getGameMeta(lv, wk.week);
          if (!gm) {
            return '<td>—</td>';
          }
          return (
            '<td>' +
              '<div class="matrix-cell">' +
                '<span class="matrix-cell__title">' + esc(gm.gameTitle) + '</span>' +
                '<span class="matrix-cell__meta">MBO Raad: ' + esc(gm.mboRaad) + ' · ~' + esc(gm.estimatedMinutes) + ' min</span>' +
                '<span class="matrix-cell__meta">DigComp: ' + esc((gm.digComp || []).join(', ')) + '</span>' +
                '<div class="matrix-cell__actions">' +
                  '<a class="matrix-game-link" href="' + esc(gm.path) + '">Open game</a>' +
                  '<button type="button" class="matrix-embed-btn" data-matrix-select-embed="' + esc(gm.id) + '" data-select-level="' + lv + '" data-select-week="' + wk.week + '">Embed</button>' +
                '</div>' +
              '</div>' +
            '</td>'
          );
        }).join('');

        return (
          '<tr>' +
            '<th scope="row">' +
              '<strong>Week ' + wk.week + ': ' + esc(wk.shortTitle) + '</strong><br>' +
              '<span class="matrix-cell__meta">Regel: ' + esc(wk.themeRule) + '</span><br>' +
              '<span class="matrix-cell__meta">MBO Raad: ' + esc(wk.mboRaadFocus) + '</span><br>' +
              '<span class="matrix-cell__meta">Burgerschap: ' + esc(burgLabels) + '</span>' +
            '</th>' +
            levelCells +
          '</tr>'
        );
      }).join('');

      var matrixEmbedBtns = matrixBody.querySelectorAll('[data-matrix-select-embed]');
      for (var m = 0; m < matrixEmbedBtns.length; m++) {
        matrixEmbedBtns[m].addEventListener('click', function (ev) {
          var btn = ev.currentTarget;
          var lv = btn.getAttribute('data-select-level');
          var wk = btn.getAttribute('data-select-week');
          if (embedLevelEl && embedWeekEl && lv && wk) {
            embedLevelEl.value = lv;
            embedWeekEl.value = wk;
            updateEmbedGenerator();
            var embedSec = document.getElementById('embed-generator');
            if (embedSec && typeof embedSec.scrollIntoView === 'function') {
              embedSec.scrollIntoView({ behavior: 'auto', block: 'start' });
            }
            if (embedCodeEl) {
              embedCodeEl.focus();
            }
          }
        });
      }
    }

    /* ----------------------------------------------------------------------
       6. Docentenlesplannen & Casus-Antwoordsleutels (#lesplannen)
       ---------------------------------------------------------------------- */
    var planLevelEl = document.querySelector('[data-plan-level]');
    var planWeekEl = document.querySelector('[data-plan-week]');
    var planViewEl = document.querySelector('[data-teacher-plan-view]');
    var printPlanBtn = document.querySelector('[data-print-lesson-plan]');
    var L = window.ROCVA_LESSONS || null;

    function renderTeacherPlan() {
      if (!planViewEl || !planLevelEl || !planWeekEl) {
        return;
      }
      var lvl = parseValidLevel(planLevelEl.value) || 2;
      var wk = parseInt(planWeekEl.value, 10);
      if (!(wk >= 1 && wk <= 5)) {
        wk = 1;
      }
      var wkData = L && L.weeks ? L.weeks[String(wk)] : null;
      var lvData = wkData && wkData.levels ? wkData.levels[String(lvl)] : null;
      var gameMeta = C.getGameMeta(lvl, wk);
      if (!wkData || !lvData) {
        planViewEl.innerHTML = '<article class="teacher-plan-card"><h3>Lesplan Week ' + wk + ' (Niveau ' + lvl + ')</h3><p>Lesplandata niet geladen.</p></article>';
        return;
      }
      var tp = lvData.teacherPlan || {};
      var dossier = lvData.caseDossier || {};
      var phaseRows = (tp.phaseGuide || []).map(function (pg) {
        return (
          '<tr>' +
            '<th scope="row">Fase ' + esc(pg.phase) + '</th>' +
            '<td>' + esc(pg.minutes) + ' min</td>' +
            '<td><strong>' + esc(pg.werkvorm) + '</strong></td>' +
            '<td>' + esc(pg.guidance) + '</td>' +
          '</tr>'
        );
      }).join('');

      var matItems = (tp.materials || []).map(function (it) { return '<li>' + esc(it) + '</li>'; }).join('');
      var diffItems = (tp.differentiationTips || []).map(function (it) { return '<li>' + esc(it) + '</li>'; }).join('');
      var discItems = (tp.discussionQuestions || []).map(function (it) { return '<li>' + esc(it) + '</li>'; }).join('');
      var ansItems = (tp.caseAnswerKey || []).map(function (it) { return '<li>' + esc(it) + '</li>'; }).join('');

      planViewEl.innerHTML =
        '<article class="teacher-plan-card">' +
          '<h3>Docentenlesplan — Week ' + wk + ': ' + esc(wkData.shortTitle) + ' (MBO Niveau ' + lvl + ' · ~' + esc(lvData.totalMinutes || 50) + ' min)</h3>' +
          '<p><strong>Basisregel:</strong> ' + esc(wkData.themeRule) + ' · <strong>3D-model:</strong> ' + esc(wkData.model3dTitle) + ' · <strong>Video:</strong> ' + esc(wkData.videoTitle) + '</p>' +
          '<p><strong>BPV-context:</strong> ' + esc(lvData.bpvContext) + '</p>' +
          '<div class="embed-actions no-print" style="margin-top:10px;">' +
            '<a class="btn btn-dark" href="lessons/n' + lvl + '-w' + wk + '-les.html">Open Complete Les (N' + lvl + ' W' + wk + ')</a>' +
            (gameMeta ? '<a class="btn btn-secondary" href="' + esc(gameMeta.path) + '">Open Praktijkgame (N' + lvl + ' W' + wk + ')</a>' : '') +
          '</div>' +
        '</article>' +
        '<div class="table-scroll-wrap">' +
          '<table class="docent-table">' +
            '<caption>5-Fasen Lesopbouw &amp; Werkvormen (Week ' + wk + ' · Niveau ' + lvl + ')</caption>' +
            '<thead><tr><th scope="col">Fase</th><th scope="col">Tijd</th><th scope="col">Werkvorm</th><th scope="col">Docentinstructie &amp; Begeleiding</th></tr></thead>' +
            '<tbody>' + phaseRows + '</tbody>' +
          '</table>' +
        '</div>' +
        '<div class="dual-delivery-grid">' +
          '<article class="teacher-plan-card">' +
            '<h3>Benodigde Materialen &amp; Differentiatietips</h3>' +
            '<ul>' + matItems + '</ul>' +
            '<h4 style="margin-top:12px;">Differentiatie &amp; Ondersteuning</h4>' +
            '<ul>' + diffItems + '</ul>' +
          '</article>' +
          '<article class="teacher-plan-card">' +
            '<h3>Klassikale Bespreekvragen &amp; Zorgnotitie</h3>' +
            '<ol>' + discItems + '</ol>' +
            (tp.careNote ? '<p style="margin-top:10px;"><strong>Zorgnotitie:</strong> ' + esc(tp.careNote) + '</p>' : '') +
          '</article>' +
        '</div>' +
        '<article class="teacher-plan-card">' +
          '<h3>Casus-Antwoordsleutel: ' + esc(dossier.title || '') + '</h3>' +
          '<p>' + esc(dossier.scenarioNl || '') + '</p>' +
          '<ol style="margin-top:10px;">' + ansItems + '</ol>' +
        '</article>';
    }

    if (planLevelEl && planWeekEl && planViewEl) {
      planLevelEl.addEventListener('change', renderTeacherPlan);
      planLevelEl.addEventListener('input', renderTeacherPlan);
      planWeekEl.addEventListener('change', renderTeacherPlan);
      planWeekEl.addEventListener('input', renderTeacherPlan);
      renderTeacherPlan();
    }

    if (printPlanBtn) {
      printPlanBtn.addEventListener('click', function () {
        if (typeof window.print === 'function') {
          window.print();
        }
      });
    }
  }

  /* ========================================================================
     Bootstrap by body[data-portal-page]
     ======================================================================== */
  function bootstrap() {
    var page = document.body && document.body.getAttribute('data-portal-page');
    if (page === 'student') {
      initStudentPortal();
    } else if (page === 'docent') {
      initDocentHub();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap);
  } else {
    bootstrap();
  }
})();
