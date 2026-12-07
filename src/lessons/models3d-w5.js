/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   3D Instructiemodel Week 5: 3D Cyber Response Command Desk & 8-Stappenplan-Podium
   Zero-CDN Procedural 3D Scene Blueprint | Dual-runtime (Browser + Node)
   ========================================================================== */
(function (root, factory) {
  'use strict';
  var scene = factory();
  if (typeof module === 'object' && module && module.exports) {
    module.exports = scene;
  }
  var target = typeof window !== 'undefined' ? window : (root && typeof root === 'object' ? root : null);
  if (target) {
    target.ROCVA_3D_MODELS = target.ROCVA_3D_MODELS || {};
    target.ROCVA_3D_MODELS[scene.id] = scene;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  var p = [];

  /* 1. Command Desk Floorplate (w5_desk_floor) — sits cleanly on y = 0..0.10 */
  p.push({ type: 'box', partId: 'w5_desk_floor', pos: [0.0, 0.05, 0.0], size: [4.56, 0.10, 2.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w5_desk_floor', pos: [0.0, 0.05, 1.155], size: [4.56, 0.078, 0.030], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w5_desk_floor', pos: [0.0, 0.106, 0.0], size: [4.28, 0.012, 2.04], color: '#F4F5F7' });

  /* 2. Zone A: Steps 1-4 Schade Stoppen (4 ascending curved blocks in #C8102E/#ED1A3B + #FFFFFF caps) */
  var zoneA = [
    { x: -1.88, z: 0.34, h: 0.23, col: '#C8102E' },
    { x: -1.56, z: 0.15, h: 0.33, col: '#C8102E' },
    { x: -1.24, z: -0.04, h: 0.44, col: '#ED1A3B' },
    { x: -0.92, z: -0.23, h: 0.55, col: '#ED1A3B' }
  ];
  for (var ai = 0; ai < zoneA.length; ai++) {
    var sa = zoneA[ai];
    p.push({ type: 'box', partId: 'w5_zone_a_steps', pos: [sa.x, Number((0.112 + sa.h * 0.5).toFixed(3)), sa.z], size: [0.28, sa.h, 0.28], color: sa.col });
    p.push({ type: 'box', partId: 'w5_zone_a_steps', pos: [sa.x, Number((0.112 + sa.h + 0.020).toFixed(3)), sa.z], size: [0.24, 0.040, 0.24], color: '#FFFFFF' });
  }
  p.push({ type: 'box', partId: 'w5_zone_a_steps', pos: [-1.40, 0.130, 0.46], rot: [0, 30, 0], size: [1.14, 0.036, 0.068], color: '#C8102E' });

  /* 3. Zone B: Steps 5-7 Melden & Aangifte (3 ascending #1D4ED8 blocks + #FFFFFF caps) */
  var zoneB = [
    { x: -0.54, z: -0.38, h: 0.66 },
    { x: -0.23, z: -0.38, h: 0.77 },
    { x: 0.08, z: -0.38, h: 0.88 }
  ];
  for (var bi = 0; bi < zoneB.length; bi++) {
    var sb = zoneB[bi];
    p.push({ type: 'box', partId: 'w5_zone_b_steps', pos: [sb.x, Number((0.112 + sb.h * 0.5).toFixed(3)), sb.z], size: [0.26, sb.h, 0.36], color: '#1D4ED8' });
    p.push({ type: 'box', partId: 'w5_zone_b_steps', pos: [sb.x, Number((0.112 + sb.h + 0.020).toFixed(3)), sb.z], size: [0.22, 0.040, 0.30], color: '#FFFFFF' });
  }
  p.push({ type: 'box', partId: 'w5_zone_b_steps', pos: [-0.23, 0.130, -0.11], size: [0.90, 0.036, 0.068], color: '#1D4ED8' });

  /* 4. Zone C: Step 8 Praten & Meldcultuur (hero #0D8A52 pillar + dialogue ring + twin speech bubbles) */
  p.push({ type: 'box', partId: 'w5_zone_c_step8', pos: [0.40, 0.472, 0.53], size: [0.40, 0.72, 0.40], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w5_zone_c_step8', pos: [0.40, 0.854, 0.53], size: [0.34, 0.044, 0.34], color: '#FFFFFF' });
  p.push({ type: 'ring', partId: 'w5_zone_c_step8', pos: [0.40, 1.05, 0.53], rot: [90, 0, 0], innerRadius: 0.13, outerRadius: 0.18, height: 0.044, segments: 12, color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w5_zone_c_step8', pos: [0.34, 1.08, 0.545], size: [0.13, 0.088, 0.034], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w5_zone_c_step8', pos: [0.46, 1.01, 0.545], size: [0.13, 0.080, 0.034], color: '#DCE2EA' });

  /* 5. 4-Tier Dutch Meldpunten Routing Tower ([1.10, y, -0.44]) */
  p.push({ type: 'cylinder', partId: 'w5_tower_spine', pos: [1.10, 0.165, -0.44], radiusTop: 0.36, radiusBottom: 0.42, height: 0.11, segments: 12, color: '#2B3440' });
  p.push({ type: 'cylinder', partId: 'w5_tower_spine', pos: [1.10, 0.74, -0.44], radiusTop: 0.12, radiusBottom: 0.14, height: 1.06, segments: 12, color: '#1B1918' });
  p.push({ type: 'cylinder', partId: 'w5_tower_spine', pos: [1.10, 1.38, -0.44], radiusTop: 0.13, radiusBottom: 0.16, height: 0.16, segments: 10, color: '#0D8A52', emissive: 0.18 });

  /* 4 tapered color-coded tiers separated by #FFFFFF collars */
  var tiers = [
    { y: 0.32, w: 0.72, h: 0.17, col: '#C8102E' }, /* Tier 1: 112 & Bank */
    { y: 0.58, w: 0.60, h: 0.17, col: '#1D4ED8' }, /* Tier 2: Politie / Fraudehelpdesk */
    { y: 0.84, w: 0.48, h: 0.17, col: '#0D8A52' }, /* Tier 3: Helpwanted / Meldknop / Slachtofferhulp */
    { y: 1.10, w: 0.36, h: 0.17, col: '#B45309' }  /* Tier 4: CMI / AP 72u / ChangeYourGame */
  ];
  for (var ti = 0; ti < tiers.length; ti++) {
    var tr = tiers[ti];
    p.push({ type: 'box', partId: 'w5_tower_tiers', pos: [1.10, tr.y, -0.44], size: [tr.w, tr.h, tr.w], color: tr.col });
    p.push({ type: 'box', partId: 'w5_tower_tiers', pos: [1.10, Number((tr.y + tr.h * 0.5 + 0.022).toFixed(3)), -0.44], size: [Number((tr.w - 0.05).toFixed(3)), 0.044, Number((tr.w - 0.05).toFixed(3))], color: '#FFFFFF' });
  }

  /* 6. Welzijn, AVG & Spookfactuur Verification Counter ([1.64, y, 0.46]) */
  p.push({ type: 'box', partId: 'w5_care_counter', pos: [1.64, 0.28, 0.46], size: [0.80, 0.34, 0.58], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w5_care_counter', pos: [1.64, 0.135, 0.46], size: [0.82, 0.050, 0.60], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w5_care_counter', pos: [1.64, 0.465, 0.46], size: [0.82, 0.040, 0.60], color: '#0D8A52' });

  /* Upright trauma-informed Care Shield ("Het is niet jouw schuld") */
  p.push({ type: 'box', partId: 'w5_care_shield', pos: [1.44, 0.68, 0.44], rot: [0, -14, 0], size: [0.28, 0.34, 0.050], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w5_care_shield', pos: [1.43, 0.68, 0.47], rot: [0, -14, 0], size: [0.16, 0.056, 0.018], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w5_care_shield', pos: [1.43, 0.68, 0.47], rot: [0, -14, 0], size: [0.056, 0.18, 0.018], color: '#FFFFFF' });
  p.push({ type: 'prism', partId: 'w5_care_shield', pos: [1.44, 0.91, 0.44], rot: [0, -14, 0], size: [0.24, 0.13, 0.056], color: '#0D8A52' });

  /* Tilted AVG 72u & Spookfactuur IBAN-check audit tablet */
  p.push({ type: 'box', partId: 'w5_invoice_check', pos: [1.82, 0.64, 0.48], rot: [-20, -16, 0], size: [0.34, 0.30, 0.040], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w5_invoice_check', pos: [1.81, 0.65, 0.505], rot: [-20, -16, 0], size: [0.28, 0.24, 0.012], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w5_invoice_check', pos: [1.81, 0.70, 0.520], rot: [-20, -16, 0], size: [0.22, 0.056, 0.014], color: '#B45309' });
  p.push({ type: 'box', partId: 'w5_invoice_check', pos: [1.81, 0.60, 0.502], rot: [-20, -16, 0], size: [0.22, 0.056, 0.014], color: '#1D4ED8' });

  var defaultCamera = {
    yaw: 2,
    pitch: -23,
    zoom: 1.0,
    distance: 7.3,
    fov: 38,
    target: [0.0, 0.63, 0.0]
  };

  var scene = {
    id: 'w5',
    week: 5,
    slug: 'crisis-examen',
    title: '3D Cyber Response Command Desk & 8-Stappenplan-Podium',
    subtitle: 'Volg eerst stap 1–4 (schade stoppen), dan 5–7 (melden) en 8 (praten zonder schaamte), routeer naar de 13 meldpunten en check welzijn/AVG.',
    themeRule: 'Eerst schade stoppen, daarna melden — en schaam je nooit.',
    defaultCamera: defaultCamera,
    camera: defaultCamera,
    legend: [
      { color: '#C8102E', symbol: '!', label: 'Zone A: Schade stoppen (1–4)' },
      { color: '#1D4ED8', symbol: 'i', label: 'Zone B: Melden & AVG (5–7)' },
      { color: '#0D8A52', symbol: '✓', label: 'Zone C: Praten & welzijn (8)' },
      { color: '#B45309', symbol: '▲', label: 'Spookfactuur / CMI / AP' }
    ],
    primitives: p,
    hotspots: [
      {
        id: 'h1',
        step: 1,
        anchor: [-1.428, 0.828, 0.096],
        camera: { yaw: -42, pitch: -22, zoom: 1.25 },
        partIds: ['w5_zone_a_steps'],
        label: 'Zone A: Schade Stoppen (Stap 1–4)',
        pillar: 'Handelen',
        shortSummary: 'Eerst schade stoppen: (1) Stop/112, (2) Bewijs bewaren, (3) Eigen bank bellen, (4) Accounts beveiligen.',
        ariaLabel: 'Stap 1: Zone A van het achttredige podium voor schade stoppen, stappen 1 tot en met 4'
      },
      {
        id: 'h2',
        step: 2,
        anchor: [-0.252, 1.188, -0.384],
        camera: { yaw: -14, pitch: -24, zoom: 1.25 },
        partIds: ['w5_zone_b_steps'],
        label: 'Zone B: Melden & Aangifte (Stap 5–7)',
        pillar: 'Handelen',
        shortSummary: 'Daarna melden: (5) Fraudehelpdesk (088-786 73 72), (6) Politie aangifte (0900-8844), (7) Extra meldingen.',
        ariaLabel: 'Stap 2: Zone B van het podium voor melden en aangifte, stappen 5 tot en met 7'
      },
      {
        id: 'h3',
        step: 3,
        anchor: [0.396, 1.032, 0.552],
        camera: { yaw: 12, pitch: -20, zoom: 1.30 },
        partIds: ['w5_zone_c_step8'],
        label: 'Zone C: Praten & Meldcultuur (Stap 8)',
        pillar: 'Handelen',
        shortSummary: 'Schaam je niet: praat met je mentor, ouders of vertrouwenspersoon en bouw een veilige meldcultuur.',
        ariaLabel: 'Stap 3: Zone C van het podium voor praten zonder schaamte en open meldcultuur, stap 8'
      },
      {
        id: 'h4',
        step: 4,
        anchor: [1.104, 1.512, -0.444],
        camera: { yaw: 38, pitch: -24, zoom: 1.30 },
        partIds: ['w5_tower_spine', 'w5_tower_tiers'],
        label: '3D Meldpunten-Routeringstoren',
        pillar: 'Handelen',
        shortSummary: 'Routeer naar alle 13 Nederlandse meldpunten: 112/Bank, Politie/Fraudehelpdesk, Helpwanted/Meldknop/Slachtofferhulp en CMI/AP.',
        ariaLabel: 'Stap 4: Vierverdiepingen meldpunten-routeringstoren voor de dertien Nederlandse meldpunten'
      },
      {
        id: 'h5',
        step: 5,
        anchor: [1.644, 0.996, 0.456],
        camera: { yaw: 54, pitch: -18, zoom: 1.25 },
        partIds: ['w5_care_counter', 'w5_care_shield', 'w5_invoice_check'],
        label: 'Welzijn, AVG & Spookfactuur-Balie',
        pillar: 'Voorkomen',
        shortSummary: 'Het is niet jouw schuld en betaal nooit: zoek zonder schaamte hulp via Helpwanted.nl, Politie Zeden (0900-8844) of Slachtofferhulp (0900-0101), en check AVG/spookfactuur-IBAN.',
        ariaLabel: 'Stap 5: Welzijn-, AVG- en spookfactuur-controlebalie met veilige hulproute zonder schaamte'
      }
    ]
  };

  return scene;
});
