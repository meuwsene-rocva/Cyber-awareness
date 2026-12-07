/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   3D Instructiemodel Week 2: 3D Accountkluis, 2FA-Toren & KopieID-Lagenmodel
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

  var DEG = Math.PI / 180;

  function rotYToWorld(origin, ryDeg, lx, ly, lz) {
    var r = ryDeg * DEG;
    var c = Math.cos(r), s = Math.sin(r);
    return [
      Number((origin[0] + lx * c + lz * s).toFixed(4)),
      Number((origin[1] + ly).toFixed(4)),
      Number((origin[2] - lx * s + lz * c).toFixed(4))
    ];
  }

  var p = [];

  /* 1. Studio Plinth (w2_plinth) — sits on y = 0..0.10 */
  p.push({ type: 'box', partId: 'w2_plinth', pos: [0.0, 0.05, 0.0], size: [4.44, 0.10, 2.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w2_plinth', pos: [0.0, 0.05, 1.152], size: [4.44, 0.072, 0.024], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w2_plinth', pos: [-1.54, 0.106, 0.14], size: [1.02, 0.012, 1.44], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w2_plinth', pos: [0.02, 0.106, -0.02], size: [1.84, 0.012, 1.92], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w2_plinth', pos: [1.60, 0.106, 0.02], size: [1.04, 0.012, 1.72], color: '#F4F5F7' });

  /* 2. Password Entropy Columns (x in [-1.96, -1.18], z in [-0.15, 0.45]) */
  p.push({ type: 'box', partId: 'w2_entropy_base', pos: [-1.56, 0.152, 0.15], size: [0.80, 0.080, 0.54], color: '#2B3440' });
  /* Weak short fractured column: Welkom2020 */
  p.push({ type: 'box', partId: 'w2_col_weak', pos: [-1.74, 0.367, 0.15], size: [0.25, 0.35, 0.25], color: '#B91C1C', emissive: 0.18 });
  p.push({ type: 'prism', partId: 'w2_col_weak', pos: [-1.74, 0.612, 0.15], size: [0.22, 0.14, 0.16], color: '#ED1A3B', emissive: 0.20 });
  /* Strong tall 30-char passphrase column segmented by 3 word collars + green crown */
  p.push({ type: 'box', partId: 'w2_col_strong', pos: [-1.38, 0.842, 0.15], size: [0.25, 1.30, 0.25], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w2_col_strong', pos: [-1.38, 0.52, 0.15], size: [0.28, 0.042, 0.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w2_col_strong', pos: [-1.38, 0.84, 0.15], size: [0.28, 0.042, 0.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w2_col_strong', pos: [-1.38, 1.16, 0.15], size: [0.28, 0.042, 0.28], color: '#FFFFFF' });
  p.push({ type: 'prism', partId: 'w2_col_strong', pos: [-1.38, 1.56, 0.15], size: [0.24, 0.14, 0.22], color: '#0D8A52' });

  /* 3. 3D Account Vault + 3 Concentric 2FA Rings (center [0.03, y, -0.36], outer r <= 0.58) */
  p.push({ type: 'cylinder', partId: 'w2_vault_core', pos: [0.03, 0.582, -0.36], radiusTop: 0.36, radiusBottom: 0.36, height: 0.94, segments: 12, color: '#1B1918' });
  p.push({ type: 'box', partId: 'w2_vault_core', pos: [0.03, 0.58, -0.005], size: [0.34, 0.52, 0.06], color: '#4A5A6B' });
  p.push({ type: 'ring', partId: 'w2_vault_core', pos: [0.03, 0.58, 0.038], rot: [90, 0, 0], innerRadius: 0.085, outerRadius: 0.135, height: 0.034, segments: 10, color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w2_vault_core', pos: [0.03, 0.58, 0.046], size: [0.20, 0.030, 0.026], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w2_vault_core', pos: [0.03, 0.58, 0.046], size: [0.030, 0.20, 0.026], color: '#2B3440' });
  p.push({ type: 'cylinder', partId: 'w2_vault_core', pos: [0.03, 1.12, -0.36], radiusTop: 0.14, radiusBottom: 0.16, height: 0.14, segments: 10, color: '#0D8A52', emissive: 0.16 });

  /* 3 Concentric 2FA Rings: Weet (#1D4ED8), Hebt (#0D8A52), Bent (#B45309) */
  p.push({ type: 'ring', partId: 'w2_ring_weet', pos: [0.03, 0.29, -0.36], innerRadius: 0.44, outerRadius: 0.56, height: 0.072, segments: 12, color: '#1D4ED8' });
  p.push({ type: 'ring', partId: 'w2_ring_hebt', pos: [0.03, 0.60, -0.36], innerRadius: 0.44, outerRadius: 0.56, height: 0.072, segments: 12, color: '#0D8A52' });
  p.push({ type: 'ring', partId: 'w2_ring_bent', pos: [0.03, 0.90, -0.36], innerRadius: 0.44, outerRadius: 0.56, height: 0.072, segments: 12, color: '#B45309' });

  /* 4. 2FA Authenticator Phone + Red Scam-Shield (x in [0.54, 1.14], z in [0.34, 0.82]) */
  var apOrigin = [0.76, 0.48, 0.58];
  var apRot = [0, -14, 0];
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: [0.76, 0.135, 0.58], rot: apRot, size: [0.42, 0.046, 0.18], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: apOrigin, rot: apRot, size: [0.38, 0.70, 0.050], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: rotYToWorld(apOrigin, -14, 0, 0, 0.028), rot: apRot, size: [0.32, 0.60, 0.012], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: rotYToWorld(apOrigin, -14, 0, 0.22, 0.036), rot: apRot, size: [0.30, 0.09, 0.010], color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: rotYToWorld(apOrigin, -14, -0.07, 0.04, 0.038), rot: apRot, size: [0.11, 0.11, 0.012], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: rotYToWorld(apOrigin, -14, 0.07, 0.04, 0.038), rot: apRot, size: [0.11, 0.11, 0.012], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w2_auth_phone', pos: rotYToWorld(apOrigin, -14, 0, -0.14, 0.038), rot: apRot, size: [0.24, 0.056, 0.012], color: '#0D8A52' });

  var pulseShield = { mode: 'pulse', speed: 2.2, amp: 0.24 };
  var shOrigin = [1.03, 0.44, 0.64];
  var shRot = [0, -28, 0];
  p.push({ type: 'box', partId: 'w2_scam_shield', pos: shOrigin, rot: shRot, size: [0.26, 0.44, 0.042], color: '#C8102E', emissive: 0.16, animated: pulseShield });
  p.push({ type: 'box', partId: 'w2_scam_shield', pos: rotYToWorld(shOrigin, -28, 0, 0.02, 0.026), rot: shRot, size: [0.18, 0.056, 0.014], color: '#FFFFFF' });
  p.push({ type: 'prism', partId: 'w2_scam_shield', pos: rotYToWorld(shOrigin, -28, 0.02, 0.28, 0.02), rot: [0, -28, -28], size: [0.13, 0.12, 0.044], color: '#ED1A3B', emissive: 0.20, animated: pulseShield });

  /* 5. Locked School-PC Monitor + 3D Padlock (x in [-1.14, -0.42], z in [0.32, 0.84]) */
  p.push({ type: 'box', partId: 'w2_school_pc', pos: [-0.79, 0.134, 0.50], size: [0.36, 0.044, 0.22], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w2_school_pc', pos: [-0.79, 0.26, 0.48], size: [0.10, 0.22, 0.08], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w2_school_pc', pos: [-0.79, 0.56, 0.48], size: [0.72, 0.48, 0.050], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w2_school_pc', pos: [-0.79, 0.56, 0.51], size: [0.64, 0.40, 0.012], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w2_school_pc', pos: [-0.79, 0.134, 0.74], size: [0.60, 0.036, 0.18], color: '#4A5A6B' });

  /* Prominent 3D green padlock + curved tube U-shackle in front of monitor */
  p.push({ type: 'box', partId: 'w2_pc_padlock', pos: [-0.79, 0.52, 0.56], size: [0.22, 0.20, 0.064], color: '#0D8A52', emissive: 0.12 });
  p.push({ type: 'box', partId: 'w2_pc_padlock', pos: [-0.79, 0.51, 0.596], size: [0.044, 0.084, 0.016], color: '#FFFFFF' });
  p.push({
    type: 'tube',
    partId: 'w2_pc_padlock',
    points: [
      [-0.86, 0.61, 0.56],
      [-0.86, 0.72, 0.56],
      [-0.79, 0.76, 0.56],
      [-0.72, 0.72, 0.56],
      [-0.72, 0.61, 0.56]
    ],
    radius: 0.024,
    radialSegments: 6,
    color: '#2B3440'
  });

  /* 6. Exploded 3-Layer Dutch KopieID Card (center [1.62, 0.62, -0.05], rot Y = -22 deg) */
  var idCenter = [1.62, 0.62, -0.05];
  var idYaw = -22;
  var idRot = [0, idYaw, 0];
  var floatId = { mode: 'float', speed: 1.4, amp: 0.025 };

  /* Stand pedestal + 2 alignment guide rods linking all 3 layers */
  p.push({ type: 'box', partId: 'w2_id_guides', pos: [1.62, 0.138, -0.05], rot: idRot, size: [0.66, 0.052, 0.52], color: '#2B3440' });
  p.push({ type: 'cylinder', partId: 'w2_id_guides', pos: rotYToWorld(idCenter, idYaw, -0.26, -0.14, 0), rot: [90, idYaw, 0], radiusTop: 0.016, radiusBottom: 0.016, height: 0.46, segments: 6, color: '#DCE2EA' });
  p.push({ type: 'cylinder', partId: 'w2_id_guides', pos: rotYToWorld(idCenter, idYaw, 0.26, -0.14, 0), rot: [90, idYaw, 0], radiusTop: 0.016, radiusBottom: 0.016, height: 0.46, segments: 6, color: '#DCE2EA' });

  /* Layer 1 (rear, lz = -0.21): Base Dutch ID Card */
  p.push({ type: 'box', partId: 'w2_id_base', pos: rotYToWorld(idCenter, idYaw, 0, 0, -0.21), rot: idRot, size: [0.64, 0.42, 0.028], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w2_id_base', pos: rotYToWorld(idCenter, idYaw, 0, 0.16, -0.192), rot: idRot, size: [0.60, 0.068, 0.012], color: '#ED1A3B' });
  p.push({ type: 'box', partId: 'w2_id_base', pos: rotYToWorld(idCenter, idYaw, -0.18, -0.01, -0.192), rot: idRot, size: [0.16, 0.20, 0.012], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w2_id_base', pos: rotYToWorld(idCenter, idYaw, 0, -0.16, -0.192), rot: idRot, size: [0.56, 0.052, 0.012], color: '#2B3440' });

  /* Layer 2 (middle, lz = 0.00): BSN & Photo Redaction Frame */
  p.push({ type: 'box', partId: 'w2_id_bsn_mask', pos: rotYToWorld(idCenter, idYaw, 0, 0.19, 0.0), rot: idRot, size: [0.64, 0.036, 0.022], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w2_id_bsn_mask', pos: rotYToWorld(idCenter, idYaw, 0, -0.19, 0.0), rot: idRot, size: [0.64, 0.036, 0.022], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w2_id_bsn_mask', pos: rotYToWorld(idCenter, idYaw, 0.09, -0.06, 0.0), rot: idRot, size: [0.34, 0.096, 0.028], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w2_id_bsn_mask', pos: rotYToWorld(idCenter, idYaw, -0.18, -0.01, 0.0), rot: idRot, size: [0.17, 0.21, 0.026], color: '#C8102E' });

  /* Layer 3 (front, lz = +0.21): KopieID Diagonal Watermark & Date/Purpose Stamp */
  p.push({ type: 'box', partId: 'w2_id_watermark', pos: rotYToWorld(idCenter, idYaw, 0, 0.0, 0.21), rot: [0, idYaw, 22], size: [0.58, 0.088, 0.022], color: '#0D8A52', emissive: 0.14, animated: floatId });
  p.push({ type: 'box', partId: 'w2_id_watermark', pos: rotYToWorld(idCenter, idYaw, 0.10, 0.12, 0.22), rot: idRot, size: [0.28, 0.072, 0.022], color: '#1D4ED8', animated: floatId });
  p.push({ type: 'box', partId: 'w2_id_watermark', pos: rotYToWorld(idCenter, idYaw, -0.10, -0.12, 0.215), rot: idRot, size: [0.24, 0.056, 0.018], color: '#FFFFFF', animated: floatId });

  var defaultCamera = {
    yaw: 4,
    pitch: -21,
    zoom: 1.0,
    distance: 7.1,
    fov: 38,
    target: [0.0, 0.63, 0.0]
  };

  var scene = {
    id: 'w2',
    week: 2,
    slug: 'accounts',
    title: '3D Accountkluis, 2FA-Toren & KopieID-Lagenmodel',
    subtitle: 'Vergelijk wachtwoordlengte, bouw de 2FA-kluis, beveilig de school-pc en schuif de KopieID-lagen over je BSN.',
    themeRule: 'Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.',
    defaultCamera: defaultCamera,
    camera: defaultCamera,
    legend: [
      { color: '#ED1A3B', symbol: '!', label: 'Risico / zwak wachtwoord' },
      { color: '#0D8A52', symbol: '✓', label: 'Sterke beveiliging' },
      { color: '#1D4ED8', symbol: 'i', label: 'Factor / stempel' },
      { color: '#B45309', symbol: '▲', label: 'Biometrie / let op' }
    ],
    primitives: p,
    hotspots: [
      {
        id: 'h1',
        step: 1,
        anchor: [-1.560, 1.596, 0.150],
        camera: { yaw: -42, pitch: -18, zoom: 1.20 },
        partIds: ['w2_col_weak', 'w2_col_strong', 'w2_entropy_base'],
        label: 'Wachtwoord-Entropiezuilen',
        pillar: 'Voorkomen',
        shortSummary: 'Lengte wint: Welkom2020 (Hof van Twente) breekt direct, een unieke 30-tekens zin + kluis houdt stand.',
        ariaLabel: 'Stap 1: Vergelijking korte rode wachtwoordzuil versus lange groene wachtwoordzin'
      },
      {
        id: 'h2',
        step: 2,
        anchor: [0.030, 1.332, -0.360],
        camera: { yaw: 0, pitch: -22, zoom: 1.25 },
        partIds: ['w2_vault_core', 'w2_ring_weet', 'w2_ring_hebt', 'w2_ring_bent'],
        label: '2FA-Toren (Weet / Hebt / Bent)',
        pillar: 'Voorkomen',
        shortSummary: 'Combineer minimaal twee verschillende factoren (weet + hebt of bent) als extra slot op je accountkluis.',
        ariaLabel: 'Stap 2: Accountkluis met drie concentrische tweefactor-beveiligingsringen'
      },
      {
        id: 'h3',
        step: 3,
        anchor: [0.828, 0.972, 0.576],
        camera: { yaw: 22, pitch: -16, zoom: 1.35 },
        partIds: ['w2_auth_phone', 'w2_scam_shield'],
        label: '2FA-Scam & Sessie-Slot',
        pillar: 'Handelen',
        shortSummary: 'Deel nooit een 2FA-inlogcode, blokkeer onbekende sessies/doorstuurregels en check Checkjehack.nl.',
        ariaLabel: 'Stap 3: Authenticator-telefoon met rood schild tegen 2FA-code oplichting'
      },
      {
        id: 'h4',
        step: 4,
        anchor: [-0.792, 0.996, 0.492],
        camera: { yaw: -18, pitch: -14, zoom: 1.25 },
        partIds: ['w2_school_pc', 'w2_pc_padlock'],
        label: 'School-/Stage-PC Hygiëne',
        pillar: 'Voorkomen',
        shortSummary: 'Sla nooit wachtwoorden op in een gedeelde browser, log volledig uit en vergrendel met Win+L.',
        ariaLabel: 'Stap 4: Vergrendelde school- en stagecomputer met groen hangslot'
      },
      {
        id: 'h5',
        step: 5,
        anchor: [1.656, 1.104, 0.024],
        camera: { yaw: 46, pitch: -20, zoom: 1.40 },
        partIds: ['w2_id_base', 'w2_id_bsn_mask', 'w2_id_watermark', 'w2_id_guides'],
        label: '3D KopieID-Lagenmodel',
        pillar: 'Voorkomen',
        shortSummary: 'Scherm BSN en pasfoto af en voeg een KopieID-watermerk met datum en doel toe; meld misbruik bij CMI (088-900 1000).',
        ariaLabel: 'Stap 5: Nederlandse ID-kaart in drie uit elkaar geschoven KopieID-beveiligingslagen'
      }
    ]
  };

  return scene;
});
