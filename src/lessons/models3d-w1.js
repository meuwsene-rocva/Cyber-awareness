/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   3D Instructiemodel Week 1: 3D Phishing & Social-Engineering Werkplek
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

  /* Helper: position child primitive in local frame of a tilted assembly (Ry * Rx) */
  function localToWorld(origin, rxDeg, ryDeg, lx, ly, lz) {
    var rx = rxDeg * DEG;
    var ry = ryDeg * DEG;
    var cx = Math.cos(rx), sx = Math.sin(rx);
    var cy = Math.cos(ry), sy = Math.sin(ry);
    var y1 = ly * cx - lz * sx;
    var z1 = ly * sx + lz * cx;
    var x2 = lx * cy + z1 * sy;
    var z2 = -lx * sy + z1 * cy;
    return [
      Number((origin[0] + x2).toFixed(4)),
      Number((origin[1] + y1).toFixed(4)),
      Number((origin[2] + z2).toFixed(4))
    ];
  }

  var p = [];

  /* 1. Studio Desk (w1_desk) — sits cleanly on y = 0..0.264 */
  p.push({ type: 'box', partId: 'w1_desk', pos: [0.0, 0.216, 0.0], size: [4.32, 0.096, 2.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w1_desk', pos: [0.0, 0.216, 1.152], size: [4.32, 0.072, 0.024], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w1_desk', pos: [-0.22, 0.270, -0.04], size: [2.06, 0.012, 1.44], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w1_desk', pos: [-1.98, 0.084, -0.96], size: [0.14, 0.168, 0.14], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_desk', pos: [1.98, 0.084, -0.96], size: [0.14, 0.168, 0.14], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_desk', pos: [-1.98, 0.084, 0.96], size: [0.14, 0.168, 0.14], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_desk', pos: [1.98, 0.084, 0.96], size: [0.14, 0.168, 0.14], color: '#2B3440' });

  /* 2. Hinged 3D Laptop + Mail UI + Link Loupe (x in [-0.96, 0.30], z in [-0.78, 0.34]) */
  p.push({ type: 'box', partId: 'w1_laptop_base', pos: [-0.33, 0.306, -0.08], size: [1.26, 0.060, 0.84], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_laptop_base', pos: [-0.33, 0.340, -0.14], size: [1.10, 0.012, 0.44], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_laptop_base', pos: [-0.33, 0.350, -0.27], size: [1.02, 0.014, 0.08], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w1_laptop_base', pos: [-0.33, 0.350, -0.14], size: [1.02, 0.014, 0.08], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w1_laptop_base', pos: [-0.33, 0.350, -0.01], size: [1.02, 0.014, 0.08], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w1_laptop_base', pos: [-0.33, 0.341, 0.19], size: [0.34, 0.010, 0.18], color: '#4A5A6B' });
  p.push({ type: 'cylinder', partId: 'w1_laptop_base', pos: [-0.33, 0.362, -0.49], rot: [0, 0, 90], radiusTop: 0.030, radiusBottom: 0.030, height: 0.90, segments: 10, color: '#1B1918' });

  var lidPivot = [-0.33, 0.362, -0.49];
  var lidRot = [-18, 0, 0];
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, 0, 0.42, 0), rot: lidRot, size: [1.26, 0.80, 0.044], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, 0, 0.42, 0.025), rot: lidRot, size: [1.14, 0.68, 0.012], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, 0, 0.69, 0.034), rot: lidRot, size: [1.10, 0.10, 0.012], color: '#C8102E' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, -0.37, 0.36, 0.034), rot: lidRot, size: [0.32, 0.50, 0.012], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, -0.37, 0.52, 0.042), rot: lidRot, size: [0.24, 0.044, 0.010], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, -0.37, 0.40, 0.042), rot: lidRot, size: [0.24, 0.044, 0.010], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, -0.37, 0.28, 0.042), rot: lidRot, size: [0.24, 0.044, 0.010], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, 0.16, 0.55, 0.036), rot: lidRot, size: [0.66, 0.046, 0.010], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, 0.16, 0.45, 0.036), rot: lidRot, size: [0.66, 0.038, 0.010], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w1_laptop_screen', pos: localToWorld(lidPivot, -18, 0, 0.16, 0.36, 0.036), rot: lidRot, size: [0.58, 0.038, 0.010], color: '#DCE2EA' });

  /* Phishing CTA link button & green inspection loupe */
  p.push({ type: 'box', partId: 'w1_mail_link', pos: localToWorld(lidPivot, -18, 0, 0.12, 0.22, 0.040), rot: lidRot, size: [0.46, 0.096, 0.018], color: '#ED1A3B', emissive: 0.22 });
  p.push({ type: 'ring', partId: 'w1_link_loupe', pos: localToWorld(lidPivot, -18, 0, 0.24, 0.26, 0.115), rot: [72, 0, 0], innerRadius: 0.095, outerRadius: 0.132, height: 0.030, segments: 12, color: '#0D8A52' });
  p.push({ type: 'cylinder', partId: 'w1_link_loupe', pos: localToWorld(lidPivot, -18, 0, 0.36, 0.14, 0.120), rot: [-18, 0, -40], radiusTop: 0.020, radiusBottom: 0.024, height: 0.20, segments: 8, color: '#2B3440' });

  /* 3. Pop-out 3D SMTP Header Slab (w1_smtp_slab) above laptop lid */
  var floatSmtp = { mode: 'float', speed: 1.5, amp: 0.028 };
  p.push({ type: 'cylinder', partId: 'w1_smtp_slab', pos: [-0.55, 1.15, -0.66], radiusTop: 0.022, radiusBottom: 0.022, height: 0.18, segments: 8, color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w1_smtp_slab', pos: [-0.55, 1.37, -0.64], size: [0.96, 0.33, 0.052], color: '#1B1918', animated: floatSmtp });
  p.push({ type: 'box', partId: 'w1_smtp_slab', pos: [-0.55, 1.53, -0.625], size: [0.96, 0.036, 0.022], color: '#ED1A3B', animated: floatSmtp });
  p.push({ type: 'box', partId: 'w1_smtp_slab', pos: [-0.88, 1.37, -0.605], size: [0.16, 0.18, 0.022], color: '#FFFFFF', animated: floatSmtp });
  p.push({ type: 'box', partId: 'w1_smtp_slab', pos: [-0.43, 1.44, -0.605], size: [0.60, 0.052, 0.022], color: '#B91C1C', emissive: 0.18, animated: floatSmtp });
  p.push({ type: 'box', partId: 'w1_smtp_slab', pos: [-0.47, 1.36, -0.605], size: [0.52, 0.052, 0.022], color: '#B45309', emissive: 0.16, animated: floatSmtp });
  p.push({ type: 'box', partId: 'w1_smtp_slab', pos: [-0.51, 1.28, -0.605], size: [0.44, 0.052, 0.022], color: '#ED1A3B', emissive: 0.20, animated: floatSmtp });

  /* 4. Angled 3D Smartphone on Stand + SMS Bubbles (x in [0.52, 1.08], z in [0.22, 0.72]) */
  p.push({ type: 'prism', shape: 'ramp', partId: 'w1_phone_stand', pos: [0.81, 0.374, 0.44], rot: [0, -104, 0], size: [0.30, 0.22, 0.34], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w1_phone_stand', pos: [0.78, 0.294, 0.62], rot: [0, -14, 0], size: [0.44, 0.060, 0.080], color: '#2B3440' });

  var phOrigin = [0.80, 0.69, 0.45];
  var phRot = [-20, -14, 0];
  p.push({ type: 'box', partId: 'w1_phone_body', pos: phOrigin, rot: phRot, size: [0.43, 0.78, 0.048], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_phone_body', pos: localToWorld(phOrigin, -20, -14, 0, 0, 0.028), rot: phRot, size: [0.37, 0.68, 0.012], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w1_phone_body', pos: localToWorld(phOrigin, -20, -14, 0, 0.30, 0.036), rot: phRot, size: [0.35, 0.056, 0.010], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_sms_bubbles', pos: localToWorld(phOrigin, -20, -14, -0.03, 0.16, 0.048), rot: phRot, size: [0.27, 0.10, 0.020], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w1_sms_bubbles', pos: localToWorld(phOrigin, -20, -14, -0.02, 0.01, 0.054), rot: phRot, size: [0.29, 0.12, 0.024], color: '#ED1A3B', emissive: 0.22 });
  p.push({ type: 'box', partId: 'w1_sms_bubbles', pos: localToWorld(phOrigin, -20, -14, 0.04, -0.15, 0.048), rot: phRot, size: [0.25, 0.10, 0.020], color: '#0D8A52' });
  p.push({ type: 'prism', partId: 'w1_sms_bubbles', pos: localToWorld(phOrigin, -20, -14, 0.17, 0.36, 0.050), rot: phRot, size: [0.14, 0.13, 0.044], color: '#B45309' });

  /* 5. Parking/Balie Pillar + Skewed Overlapping Red QR-Sticker (x in [1.34, 1.90], z in [-0.30, 0.28]) */
  p.push({ type: 'cylinder', partId: 'w1_qr_pillar', pos: [1.61, 0.314, -0.02], radiusTop: 0.25, radiusBottom: 0.28, height: 0.10, segments: 12, color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_qr_pillar', pos: [1.61, 0.834, -0.02], size: [0.41, 0.94, 0.31], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w1_qr_pillar', pos: [1.61, 1.334, -0.02], size: [0.45, 0.072, 0.35], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_qr_pillar', pos: [1.61, 0.92, 0.144], size: [0.32, 0.32, 0.018], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w1_qr_pillar', pos: [1.52, 1.00, 0.156], size: [0.07, 0.07, 0.010], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_qr_pillar', pos: [1.70, 1.00, 0.156], size: [0.07, 0.07, 0.010], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_qr_pillar', pos: [1.52, 0.83, 0.156], size: [0.07, 0.07, 0.010], color: '#1B1918' });

  /* Deliberately skewed +9 deg Z / +6 deg Y overlapping red QR-sticker */
  var pulseQr = { mode: 'pulse', speed: 2.2, amp: 0.24 };
  var qrRot = [0, 6, 9];
  p.push({ type: 'box', partId: 'w1_qr_sticker', pos: [1.63, 0.90, 0.172], rot: qrRot, size: [0.33, 0.33, 0.018], color: '#ED1A3B', emissive: 0.16, animated: pulseQr });
  p.push({ type: 'box', partId: 'w1_qr_sticker', pos: [1.63, 0.90, 0.184], rot: qrRot, size: [0.25, 0.25, 0.014], color: '#FFFFFF', animated: pulseQr });
  p.push({ type: 'box', partId: 'w1_qr_sticker', pos: [1.56, 0.96, 0.194], rot: qrRot, size: [0.065, 0.065, 0.012], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w1_qr_sticker', pos: [1.70, 0.84, 0.194], rot: qrRot, size: [0.065, 0.065, 0.012], color: '#C8102E' });
  p.push({ type: 'box', partId: 'w1_qr_sticker', pos: [1.63, 0.90, 0.194], rot: qrRot, size: [0.065, 0.065, 0.012], color: '#1B1918' });
  p.push({ type: 'prism', partId: 'w1_qr_sticker', pos: [1.78, 1.04, 0.205], rot: [0, 22, -32], size: [0.09, 0.09, 0.026], color: '#C8102E', animated: pulseQr });

  /* 6. Floating .docm Macro Badge & Stagebalie Badge/Tablet (x in [-1.92, -1.10], z in [0.04, 0.68]) */
  var floatDoc = { mode: 'float', speed: 1.6, amp: 0.032 };
  p.push({ type: 'box', partId: 'w1_docm_badge', pos: [-1.52, 1.07, 0.22], rot: [0, 14, 0], size: [0.38, 0.46, 0.042], color: '#FFFFFF', animated: floatDoc });
  p.push({ type: 'prism', partId: 'w1_docm_badge', pos: [-1.37, 1.26, 0.20], rot: [0, 14, -45], size: [0.11, 0.10, 0.046], color: '#DCE2EA', animated: floatDoc });
  p.push({ type: 'box', partId: 'w1_docm_badge', pos: [-1.51, 0.96, 0.246], rot: [0, 14, 0], size: [0.34, 0.11, 0.016], color: '#B91C1C', emissive: 0.22, animated: floatDoc });
  p.push({ type: 'box', partId: 'w1_docm_badge', pos: [-1.51, 1.11, 0.246], rot: [0, 14, 0], size: [0.30, 0.056, 0.014], color: '#B45309', animated: floatDoc });
  p.push({ type: 'box', partId: 'w1_docm_badge', pos: [-1.51, 1.20, 0.246], rot: [0, 14, 0], size: [0.24, 0.042, 0.014], color: '#4A5A6B', animated: floatDoc });

  /* Visitor badge & unlocked stagebalie tablet */
  var bdgOrigin = [-1.72, 0.445, 0.45];
  var bdgRot = [-16, 18, 0];
  p.push({ type: 'box', partId: 'w1_stage_balie', pos: bdgOrigin, rot: bdgRot, size: [0.27, 0.35, 0.024], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w1_stage_balie', pos: localToWorld(bdgOrigin, -16, 18, 0, 0.125, 0.016), rot: bdgRot, size: [0.25, 0.072, 0.012], color: '#ED1A3B' });
  p.push({ type: 'box', partId: 'w1_stage_balie', pos: localToWorld(bdgOrigin, -16, 18, -0.05, -0.02, 0.016), rot: bdgRot, size: [0.10, 0.11, 0.012], color: '#1D4ED8' });
  p.push({ type: 'cylinder', partId: 'w1_stage_balie', pos: [-1.73, 0.64, 0.40], radiusTop: 0.024, radiusBottom: 0.024, height: 0.06, segments: 8, color: '#2B3440' });

  var tabOrigin = [-1.31, 0.42, 0.48];
  var tabRot = [-24, 12, 0];
  p.push({ type: 'box', partId: 'w1_stage_balie', pos: tabOrigin, rot: tabRot, size: [0.38, 0.27, 0.032], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w1_stage_balie', pos: localToWorld(tabOrigin, -24, 12, 0, 0, 0.020), rot: tabRot, size: [0.33, 0.22, 0.010], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w1_stage_balie', pos: localToWorld(tabOrigin, -24, 12, 0, 0.055, 0.027), rot: tabRot, size: [0.28, 0.060, 0.010], color: '#B45309' });

  var defaultCamera = {
    yaw: -4,
    pitch: -22,
    zoom: 1.0,
    distance: 7.0,
    fov: 38,
    target: [0.0, 0.72, 0.0]
  };

  var scene = {
    id: 'w1',
    week: 1,
    slug: 'phishing',
    title: '3D Phishing & Social-Engineering Werkplek',
    subtitle: 'Inspecteer afzender, link, smishing-sms, QR-sticker en stagebalie — eerst checken, dan klikken.',
    themeRule: 'Eerst checken, dan klikken.',
    defaultCamera: defaultCamera,
    camera: defaultCamera,
    legend: [
      { color: '#ED1A3B', symbol: '!', label: 'Risico / rode vlag' },
      { color: '#0D8A52', symbol: '✓', label: 'Veilige maatregel' },
      { color: '#1D4ED8', symbol: 'i', label: 'Controle / melding' },
      { color: '#B45309', symbol: '▲', label: 'Let op / waarschuwing' }
    ],
    primitives: p,
    hotspots: [
      {
        id: 'h1',
        step: 1,
        anchor: [-0.552, 1.596, -0.576],
        camera: { yaw: -28, pitch: -18, zoom: 1.25 },
        partIds: ['w1_smtp_slab', 'w1_laptop_screen'],
        label: 'Afzender & Domein (@)',
        pillar: 'Herkennen',
        shortSummary: 'Controleer altijd het echte domein achter @ en SMTP-headers (SPF/DKIM/DMARC).',
        ariaLabel: 'Stap 1: Afzender en domein inspecteren op het uitklapbare e-mailheaderpaneel'
      },
      {
        id: 'h2',
        step: 2,
        anchor: [-0.090, 0.804, -0.408],
        camera: { yaw: -10, pitch: -22, zoom: 1.35 },
        partIds: ['w1_mail_link', 'w1_link_loupe', 'w1_laptop_screen', 'w1_laptop_base'],
        label: 'Link-Inspectie & AI-tekst',
        pillar: 'Herkennen',
        shortSummary: 'Inspecteer de echte bestemming via check.veiliginternetten.nl; foutloos AI-Nederlands is geen garantie.',
        ariaLabel: 'Stap 2: Link-inspectie en AI-phishing waarschuwing op het laptopscherm'
      },
      {
        id: 'h3',
        step: 3,
        anchor: [0.804, 1.164, 0.432],
        camera: { yaw: 25, pitch: -15, zoom: 1.30 },
        partIds: ['w1_phone_body', 'w1_sms_bubbles', 'w1_phone_stand'],
        label: 'Smartphone Smishing',
        pillar: 'Voorkomen',
        shortSummary: 'Herken pakket- en Belastingdienst-smishing op je telefoon; open altijd zelf de officiële app.',
        ariaLabel: 'Stap 3: Smartphone smishing en valse betaallinks op het telefoonscherm'
      },
      {
        id: 'h4',
        step: 4,
        anchor: [1.620, 1.416, 0.084],
        camera: { yaw: 48, pitch: -16, zoom: 1.35 },
        partIds: ['w1_qr_sticker', 'w1_qr_pillar'],
        label: 'Fysieke QR-Sticker (Quishing)',
        pillar: 'Herkennen',
        shortSummary: 'Controleer of een rode QR-sticker over de echte code is geplakt en check altijd de URL vóór openen.',
        ariaLabel: 'Stap 4: Overgeplakte fysieke QR-sticker op de parkeer- en baliepaal'
      },
      {
        id: 'h5',
        step: 5,
        anchor: [-1.512, 1.380, 0.264],
        camera: { yaw: -52, pitch: -20, zoom: 1.20 },
        partIds: ['w1_docm_badge', 'w1_stage_balie'],
        label: 'Bijlage & Balie-Social-Engineering',
        pillar: 'Handelen',
        shortSummary: 'Weiger onverwachte .docm-macrobijlagen, vergrendel je baliescherm en meld zonder schaamte.',
        ariaLabel: 'Stap 5: Gevaarlijke macrobijlage en fysieke social engineering bij de stagebalie'
      }
    ]
  };

  return scene;
});
