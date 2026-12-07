/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   3D Instructiemodel Week 3: 3D Fraude-, AI-Deepfake & Betaalketen-Model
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

  /* 1. Payment-Chain Base (w3_base) — sits cleanly on y = 0..0.10 */
  p.push({ type: 'box', partId: 'w3_base', pos: [0.0, 0.05, 0.0], size: [4.56, 0.10, 2.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w3_base', pos: [0.0, 0.05, 1.152], size: [4.56, 0.072, 0.024], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w3_base', pos: [-1.42, 0.106, 0.12], size: [1.34, 0.012, 1.88], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w3_base', pos: [0.16, 0.106, 0.24], size: [0.92, 0.012, 1.16], color: '#F4F5F7' });
  p.push({ type: 'box', partId: 'w3_base', pos: [1.46, 0.106, -0.02], size: [1.42, 0.012, 1.92], color: '#F4F5F7' });

  /* 2. AI Voice-Clone Phone + 7 Waveform Bars + Green Callback Arc (x in [-2.02, -0.82], z in [0.12, 0.72]) */
  var phOrigin = [-1.78, 0.48, 0.44];
  var phRot = [0, 18, 0];
  p.push({ type: 'box', partId: 'w3_ai_phone', pos: [-1.78, 0.132, 0.44], rot: phRot, size: [0.40, 0.044, 0.16], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w3_ai_phone', pos: phOrigin, rot: phRot, size: [0.36, 0.68, 0.050], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w3_ai_phone', pos: rotYToWorld(phOrigin, 18, 0, 0, 0.028), rot: phRot, size: [0.30, 0.58, 0.012], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w3_ai_phone', pos: rotYToWorld(phOrigin, 18, 0, 0.16, 0.036), rot: phRot, size: [0.26, 0.12, 0.014], color: '#ED1A3B', emissive: 0.22 });
  p.push({ type: 'box', partId: 'w3_ai_phone', pos: rotYToWorld(phOrigin, 18, 0, -0.14, 0.036), rot: phRot, size: [0.22, 0.09, 0.014], color: '#0D8A52' });

  /* 7 Staggered 3D AI voice-waveform equalizer bars */
  var waveHeights = [0.20, 0.34, 0.50, 0.64, 0.48, 0.32, 0.22];
  var waveColors = ['#C8102E', '#ED1A3B', '#B45309', '#ED1A3B', '#B45309', '#C8102E', '#ED1A3B'];
  for (var wi = 0; wi < waveHeights.length; wi++) {
    var wh = waveHeights[wi];
    var wx = -1.52 + wi * 0.072;
    p.push({
      type: 'box',
      partId: 'w3_waveform_bars',
      pos: [Number(wx.toFixed(3)), Number((0.115 + wh * 0.5).toFixed(3)), 0.42],
      size: [0.044, wh, 0.064],
      color: waveColors[wi],
      emissive: 0.14,
      animated: { mode: 'bob', speed: 2.6, amp: 0.038, phase: wi * 0.7 }
    });
  }

  /* Overhead curved 5-point safe callback tube + arrowhead to saved trusted contact */
  p.push({
    type: 'tube',
    partId: 'w3_callback_arc',
    points: [
      [-1.76, 0.85, 0.43],
      [-1.58, 1.12, 0.39],
      [-1.36, 1.22, 0.36],
      [-1.14, 1.10, 0.35],
      [-0.96, 0.82, 0.35]
    ],
    radius: 0.028,
    radialSegments: 6,
    color: '#0D8A52'
  });
  p.push({ type: 'prism', partId: 'w3_callback_arc', pos: [-0.96, 0.76, 0.35], rot: [0, 12, 180], size: [0.13, 0.13, 0.08], color: '#0D8A52' });

  /* Saved trusted-contact card */
  var tcOrigin = [-0.96, 0.40, 0.36];
  var tcRot = [0, 12, 0];
  p.push({ type: 'box', partId: 'w3_trusted_contact', pos: tcOrigin, rot: tcRot, size: [0.28, 0.56, 0.044], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w3_trusted_contact', pos: rotYToWorld(tcOrigin, 12, 0, 0.17, 0.026), rot: tcRot, size: [0.22, 0.11, 0.014], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w3_trusted_contact', pos: rotYToWorld(tcOrigin, 12, 0, -0.02, 0.026), rot: tcRot, size: [0.22, 0.072, 0.014], color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w3_trusted_contact', pos: rotYToWorld(tcOrigin, 12, 0, -0.15, 0.026), rot: tcRot, size: [0.18, 0.052, 0.014], color: '#DCE2EA' });

  /* 3. Remote-Access Firewall Wall Blocking Red AnyDesk Pipe (x in [-1.06, -0.34], z in [-0.86, -0.14]) */
  p.push({ type: 'box', partId: 'w3_firewall_wall', pos: [-0.49, 0.52, -0.50], size: [0.14, 0.82, 0.70], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w3_firewall_wall', pos: [-0.41, 0.52, -0.50], size: [0.028, 0.68, 0.56], color: '#0D8A52' });
  p.push({ type: 'prism', partId: 'w3_firewall_wall', pos: [-0.49, 1.00, -0.50], rot: [0, 90, 0], size: [0.34, 0.16, 0.16], color: '#0D8A52' });

  p.push({
    type: 'tube',
    partId: 'w3_anydesk_pipe',
    points: [
      [-1.04, 0.48, -0.50],
      [-0.82, 0.48, -0.50],
      [-0.59, 0.48, -0.50]
    ],
    radius: 0.056,
    radialSegments: 6,
    color: '#B91C1C',
    emissive: 0.16
  });
  p.push({ type: 'ring', partId: 'w3_anydesk_pipe', pos: [-0.575, 0.48, -0.50], rot: [0, 0, 90], innerRadius: 0.11, outerRadius: 0.17, height: 0.036, segments: 10, color: '#ED1A3B', emissive: 0.22 });
  p.push({ type: 'box', partId: 'w3_anydesk_pipe', pos: [-0.585, 0.76, -0.50], size: [0.048, 0.16, 0.26], color: '#C8102E', emissive: 0.18 });

  /* 4. Rotatable 4-Sided Webshop Verification Cube on Pedestal (center [0.17, y, 0.29]) */
  p.push({ type: 'cylinder', partId: 'w3_cube_pedestal', pos: [0.17, 0.155, 0.29], radiusTop: 0.26, radiusBottom: 0.30, height: 0.09, segments: 10, color: '#2B3440' });
  p.push({ type: 'cylinder', partId: 'w3_cube_pedestal', pos: [0.17, 0.295, 0.29], radiusTop: 0.09, radiusBottom: 0.11, height: 0.19, segments: 8, color: '#4A5A6B' });

  var cbOrigin = [0.17, 0.62, 0.29];
  var cbYaw = 20;
  var cbRot = [0, cbYaw, 0];
  p.push({ type: 'box', partId: 'w3_webshop_cube', pos: cbOrigin, rot: cbRot, size: [0.47, 0.47, 0.47], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w3_webshop_cube', pos: [0.17, 0.87, 0.29], rot: cbRot, size: [0.49, 0.044, 0.49], color: '#2B3440' });
  /* 4 color-coded verification faces: URL (#1D4ED8), Keurmerk (#0D8A52), Checkdeverkoper (#B45309), Stopheling (#C8102E) */
  p.push({ type: 'box', partId: 'w3_webshop_cube', pos: rotYToWorld(cbOrigin, cbYaw, 0, 0, 0.244), rot: cbRot, size: [0.34, 0.30, 0.020], color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w3_webshop_cube', pos: rotYToWorld(cbOrigin, cbYaw, 0.244, 0, 0), rot: cbRot, size: [0.020, 0.30, 0.34], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w3_webshop_cube', pos: rotYToWorld(cbOrigin, cbYaw, 0, 0, -0.244), rot: cbRot, size: [0.34, 0.30, 0.020], color: '#B45309' });
  p.push({ type: 'box', partId: 'w3_webshop_cube', pos: rotYToWorld(cbOrigin, cbYaw, -0.244, 0, 0), rot: cbRot, size: [0.020, 0.30, 0.34], color: '#C8102E' });

  /* 5. Geldezel Warning Diversion Ramp + Stop Barrier (x in [0.70, 1.38], z in [0.34, 0.88]) */
  p.push({ type: 'prism', shape: 'ramp', partId: 'w3_mule_ramp', pos: [0.95, 0.215, 0.60], size: [0.46, 0.21, 0.34], color: '#B45309' });
  p.push({ type: 'box', partId: 'w3_mule_ramp', pos: [1.02, 0.335, 0.60], rot: [0, 0, 24], size: [0.24, 0.032, 0.18], color: '#B91C1C' });
  p.push({ type: 'box', partId: 'w3_mule_ramp', pos: [1.03, 0.355, 0.60], rot: [0, 0, 24], size: [0.06, 0.012, 0.06], color: '#FFFFFF' });

  p.push({ type: 'cylinder', partId: 'w3_mule_barrier', pos: [1.26, 0.365, 0.42], radiusTop: 0.034, radiusBottom: 0.042, height: 0.52, segments: 6, color: '#1B1918' });
  p.push({ type: 'cylinder', partId: 'w3_mule_barrier', pos: [1.26, 0.365, 0.78], radiusTop: 0.034, radiusBottom: 0.042, height: 0.52, segments: 6, color: '#1B1918' });
  p.push({ type: 'box', partId: 'w3_mule_barrier', pos: [1.26, 0.52, 0.48], size: [0.056, 0.072, 0.13], color: '#ED1A3B', emissive: 0.16 });
  p.push({ type: 'box', partId: 'w3_mule_barrier', pos: [1.26, 0.52, 0.60], size: [0.056, 0.072, 0.11], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w3_mule_barrier', pos: [1.26, 0.52, 0.72], size: [0.056, 0.072, 0.13], color: '#ED1A3B', emissive: 0.16 });
  p.push({ type: 'prism', partId: 'w3_mule_barrier', pos: [1.26, 0.67, 0.60], rot: [0, 90, 0], size: [0.20, 0.18, 0.06], color: '#B45309' });

  /* 6. Payment-Flow Y-Bridge: Red Poison/Deepfake Branch vs Green 4-Eyes Gate (x in [0.84, 2.16], z in [-0.94, 0.02]) */
  p.push({ type: 'cylinder', partId: 'w3_pay_bridge', pos: [1.04, 0.215, -0.44], radiusTop: 0.07, radiusBottom: 0.09, height: 0.21, segments: 6, color: '#2B3440' });
  p.push({ type: 'box', partId: 'w3_pay_bridge', pos: [1.06, 0.34, -0.44], size: [0.44, 0.068, 0.28], color: '#4A5A6B' });

  /* Red Poison / Deepfake CFO Branch (blocked) */
  p.push({ type: 'box', partId: 'w3_pay_red_branch', pos: [1.54, 0.34, -0.68], rot: [0, 24, 0], size: [0.64, 0.068, 0.22], color: '#B91C1C', emissive: 0.14 });
  p.push({ type: 'box', partId: 'w3_pay_red_branch', pos: [1.86, 0.52, -0.82], rot: [0, 24, 0], size: [0.072, 0.34, 0.28], color: '#ED1A3B', emissive: 0.20 });
  p.push({ type: 'box', partId: 'w3_pay_red_branch', pos: [1.56, 0.42, -0.69], rot: [0, 24, 0], size: [0.18, 0.072, 0.16], color: '#B45309' });

  /* Green 4-Eyes Verification Gate + Twin Blue Eye Sensor Rings + Safe Terminal */
  p.push({ type: 'box', partId: 'w3_pay_green_gate', pos: [1.56, 0.36, -0.22], rot: [0, -18, 0], size: [0.72, 0.072, 0.26], color: '#0D8A52' });
  var gateOrigin = [1.58, 0.68, -0.22];
  var gateYaw = -18;
  var gateRot = [0, gateYaw, 0];
  p.push({ type: 'box', partId: 'w3_pay_green_gate', pos: rotYToWorld(gateOrigin, gateYaw, 0, -0.02, -0.15), rot: gateRot, size: [0.088, 0.60, 0.088], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w3_pay_green_gate', pos: rotYToWorld(gateOrigin, gateYaw, 0, -0.02, 0.15), rot: gateRot, size: [0.088, 0.60, 0.088], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w3_pay_green_gate', pos: rotYToWorld(gateOrigin, gateYaw, 0, 0.31, 0), rot: gateRot, size: [0.11, 0.096, 0.44], color: '#0D8A52' });
  /* 2 side-by-side blue 4-Eyes verification sensor rings */
  p.push({ type: 'ring', partId: 'w3_pay_green_gate', pos: rotYToWorld(gateOrigin, gateYaw, 0, 0.46, -0.10), rot: [0, gateYaw, 90], innerRadius: 0.048, outerRadius: 0.084, height: 0.036, segments: 10, color: '#1D4ED8' });
  p.push({ type: 'ring', partId: 'w3_pay_green_gate', pos: rotYToWorld(gateOrigin, gateYaw, 0, 0.46, 0.10), rot: [0, gateYaw, 90], innerRadius: 0.048, outerRadius: 0.084, height: 0.036, segments: 10, color: '#1D4ED8' });
  /* Safe verified vault terminal */
  p.push({ type: 'box', partId: 'w3_pay_green_gate', pos: [1.98, 0.42, -0.12], rot: gateRot, size: [0.28, 0.32, 0.28], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w3_pay_green_gate', pos: [1.98, 0.59, -0.12], rot: gateRot, size: [0.22, 0.048, 0.22], color: '#FFFFFF' });

  var defaultCamera = {
    yaw: 4,
    pitch: -22,
    zoom: 1.0,
    distance: 7.2,
    fov: 38,
    target: [0.0, 0.60, 0.0]
  };

  var scene = {
    id: 'w3',
    week: 3,
    slug: 'fraude-ai',
    title: '3D Fraude-, AI-Deepfake & Betaalketen-Model',
    subtitle: 'Herken AI-stemklonen, blokkeer AnyDesk, draai de webshop-kubus, ontwijk geldezel-omleidingen en sluit de 4-ogenpoort.',
    themeRule: 'Niet gebeld = geen geld.',
    defaultCamera: defaultCamera,
    camera: defaultCamera,
    legend: [
      { color: '#ED1A3B', symbol: '!', label: 'Fraude / AI-stemkloon' },
      { color: '#0D8A52', symbol: '✓', label: 'Terugbel- & 4-ogenroute' },
      { color: '#1D4ED8', symbol: 'i', label: 'Verificatie / 4-ogen' },
      { color: '#B45309', symbol: '▲', label: 'Geldezel / adrescheck' }
    ],
    primitives: p,
    hotspots: [
      {
        id: 'h1',
        step: 1,
        anchor: [-1.356, 1.356, 0.228],
        camera: { yaw: -40, pitch: -18, zoom: 1.30 },
        partIds: ['w3_ai_phone', 'w3_waveform_bars', 'w3_callback_arc', 'w3_trusted_contact'],
        label: 'AI-Stemkloon & Hulpvraag-Keten',
        pillar: 'Herkennen',
        shortSummary: 'Niet gebeld = geen geld: hang op bij nieuw nummer of AI-stem en bel zelf het oude nummer met codewoord.',
        ariaLabel: 'Stap 1: Smartphone met AI-stemkloon golfvorm en groene terugbelboog'
      },
      {
        id: 'h2',
        step: 2,
        anchor: [-0.528, 1.152, -0.468],
        camera: { yaw: -15, pitch: -20, zoom: 1.30 },
        partIds: ['w3_firewall_wall', 'w3_anydesk_pipe'],
        label: 'Bankhelpdesk & Remote-Access Blokkade',
        pillar: 'Voorkomen',
        shortSummary: 'Hang op, klik weg, bel je bank: installeer nooit AnyDesk of TeamViewer op verzoek van een beller.',
        ariaLabel: 'Stap 2: Firewall-muur die een rode AnyDesk toegangsleiding blokkeert'
      },
      {
        id: 'h3',
        step: 3,
        anchor: [0.168, 0.984, 0.288],
        camera: { yaw: 12, pitch: -22, zoom: 1.35 },
        partIds: ['w3_webshop_cube', 'w3_cube_pedestal'],
        label: '3D Webshop-Verificatiekubus',
        pillar: 'Herkennen',
        shortSummary: 'Check vier kanten vóór betaling: URL, klikbaar keurmerk, politie.nl/checkdeverkoper en stopheling.nl.',
        ariaLabel: 'Stap 3: Draaibare vierzijdige webshop-verificatiekubus op sokkel'
      },
      {
        id: 'h4',
        step: 4,
        anchor: [1.020, 0.816, 0.600],
        camera: { yaw: 35, pitch: -18, zoom: 1.25 },
        partIds: ['w3_mule_ramp', 'w3_mule_barrier'],
        label: 'Geldezel- & Nepbaan-Omleiding',
        pillar: 'Voorkomen',
        shortSummary: 'Leen nooit je pinpas of rekening uit (ook bij €0 saldo): witwassen kost je een strafblad en VOG.',
        ariaLabel: 'Stap 4: Geldezel waarschuwingshelling met rood-witte stopslagboom'
      },
      {
        id: 'h5',
        step: 5,
        anchor: [1.572, 1.296, -0.168],
        camera: { yaw: 52, pitch: -20, zoom: 1.30 },
        partIds: ['w3_pay_bridge', 'w3_pay_red_branch', 'w3_pay_green_gate'],
        label: '4-Ogen-Verificatiebrug (Arup / Crypto)',
        pillar: 'Handelen',
        shortSummary: 'Blokkeer deepfake CFO-opdrachten en address poisoning via het 4-ogenprincipe en AFM-registercheck.',
        ariaLabel: 'Stap 5: Betaalstroombrug met rode deepfake-tak en groene vier-ogen-verificatiepoort'
      }
    ]
  };

  return scene;
});
