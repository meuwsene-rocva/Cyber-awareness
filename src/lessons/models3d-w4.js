/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   3D Instructiemodel Week 4: 3D Kantoor-/Stage-Netwerktopologie & Ransomware-Isolatiemodel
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

  /* 1. Dual Split Floorplates + Genuine Open 0.42-Unit Physical Air Gap (x in (0.99, 1.41) empty!) */
  p.push({ type: 'box', partId: 'w4_main_floor', pos: [-0.60, 0.05, 0.0], size: [3.18, 0.10, 2.28], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w4_main_floor', pos: [-0.60, 0.05, 1.152], size: [3.18, 0.072, 0.024], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w4_main_floor', pos: [-0.62, 0.106, 0.0], size: [2.96, 0.012, 2.04], color: '#F4F5F7' });

  /* Air-gap boundary markers on the two separated floor edges (never bridging x in (0.99, 1.41)) */
  p.push({ type: 'box', partId: 'w4_airgap_markers', pos: [0.96, 0.118, 0.0], size: [0.052, 0.036, 1.56], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w4_airgap_markers', pos: [1.44, 0.118, 0.03], size: [0.052, 0.036, 1.24], color: '#0D8A52' });

  /* Isolated Air-Gapped Backup Island (x in [1.41, 2.29]) */
  p.push({ type: 'box', partId: 'w4_airgap_island', pos: [1.85, 0.05, 0.03], size: [0.88, 0.10, 1.44], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w4_airgap_island', pos: [1.85, 0.05, 0.762], size: [0.88, 0.072, 0.024], color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w4_airgap_island', pos: [1.85, 0.106, 0.03], size: [0.74, 0.012, 1.24], color: '#DCE2EA' });

  /* 2. Rogue Free_NS_WiFi Antenna vs Publicroam / VPN Shielded Tunnel (x in [-2.06, -1.32]) */
  var pulseRogue = { mode: 'pulse', speed: 2.3, amp: 0.26 };
  p.push({ type: 'cylinder', partId: 'w4_rogue_wifi', pos: [-1.72, 0.165, -0.44], radiusTop: 0.16, radiusBottom: 0.20, height: 0.11, segments: 10, color: '#2B3440' });
  p.push({ type: 'cylinder', partId: 'w4_rogue_wifi', pos: [-1.72, 0.57, -0.44], radiusTop: 0.042, radiusBottom: 0.056, height: 0.70, segments: 8, color: '#1B1918' });
  p.push({ type: 'cylinder', partId: 'w4_rogue_wifi', pos: [-1.72, 1.03, -0.44], radiusTop: 0.0, radiusBottom: 0.11, height: 0.22, segments: 8, color: '#ED1A3B', emissive: 0.22 });
  p.push({ type: 'ring', partId: 'w4_rogue_wifi', pos: [-1.72, 0.88, -0.44], innerRadius: 0.15, outerRadius: 0.21, height: 0.044, segments: 8, color: '#B91C1C', emissive: 0.20, animated: pulseRogue });
  p.push({ type: 'ring', partId: 'w4_rogue_wifi', pos: [-1.72, 0.72, -0.44], innerRadius: 0.23, outerRadius: 0.29, height: 0.040, segments: 8, color: '#ED1A3B', emissive: 0.18, animated: pulseRogue });

  /* Shielded Publicroam / VPN Tunnel (3 hoops + encrypted conduit tube) */
  p.push({ type: 'box', partId: 'w4_vpn_tunnel', pos: [-1.66, 0.142, 0.44], size: [0.68, 0.064, 0.36], color: '#2B3440' });
  p.push({ type: 'ring', partId: 'w4_vpn_tunnel', pos: [-1.92, 0.38, 0.44], rot: [0, 0, 90], innerRadius: 0.15, outerRadius: 0.21, height: 0.048, segments: 8, color: '#0D8A52' });
  p.push({ type: 'ring', partId: 'w4_vpn_tunnel', pos: [-1.66, 0.38, 0.44], rot: [0, 0, 90], innerRadius: 0.15, outerRadius: 0.21, height: 0.048, segments: 8, color: '#1D4ED8' });
  p.push({ type: 'ring', partId: 'w4_vpn_tunnel', pos: [-1.40, 0.38, 0.44], rot: [0, 0, 90], innerRadius: 0.15, outerRadius: 0.21, height: 0.048, segments: 8, color: '#0D8A52' });
  p.push({
    type: 'tube',
    partId: 'w4_vpn_tunnel',
    points: [
      [-2.02, 0.38, 0.44],
      [-1.66, 0.38, 0.44],
      [-1.30, 0.38, 0.44]
    ],
    radius: 0.056,
    radialSegments: 6,
    color: '#1D4ED8',
    emissive: 0.14
  });

  /* 3. Router/Firewall Box + Patch/Status Indicators ([-0.78, y, -0.62]) */
  p.push({ type: 'box', partId: 'w4_router_box', pos: [-0.78, 0.235, -0.62], size: [0.72, 0.24, 0.46], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w4_router_box', pos: [-0.78, 0.235, -0.382], size: [0.64, 0.18, 0.020], color: '#1B1918' });
  p.push({ type: 'cylinder', partId: 'w4_router_box', pos: [-1.02, 0.54, -0.76], radiusTop: 0.022, radiusBottom: 0.028, height: 0.38, segments: 8, color: '#4A5A6B' });
  p.push({ type: 'cylinder', partId: 'w4_router_box', pos: [-0.54, 0.54, -0.76], radiusTop: 0.022, radiusBottom: 0.028, height: 0.38, segments: 8, color: '#4A5A6B' });

  p.push({ type: 'box', partId: 'w4_router_leds', pos: [-1.00, 0.24, -0.366], size: [0.068, 0.056, 0.018], color: '#0D8A52', emissive: 0.28 });
  p.push({ type: 'box', partId: 'w4_router_leds', pos: [-0.88, 0.24, -0.366], size: [0.068, 0.056, 0.018], color: '#1D4ED8', emissive: 0.28 });
  p.push({ type: 'box', partId: 'w4_router_leds', pos: [-0.76, 0.24, -0.366], size: [0.068, 0.056, 0.018], color: '#B45309', emissive: 0.24 });
  p.push({ type: 'box', partId: 'w4_router_leds', pos: [-0.56, 0.235, -0.366], size: [0.22, 0.084, 0.018], color: '#4A5A6B' });
  p.push({ type: 'prism', partId: 'w4_router_leds', pos: [-0.78, 0.44, -0.60], size: [0.24, 0.17, 0.14], color: '#0D8A52' });

  /* 4. BYOD Workstation + Privacy Filter + Found USB Stick (x in [-0.74, 0.22], z in [0.36, 0.96]) */
  p.push({ type: 'box', partId: 'w4_byod_desk', pos: [-0.34, 0.148, 0.64], size: [0.76, 0.072, 0.54], color: '#DCE2EA' });
  p.push({ type: 'box', partId: 'w4_byod_desk', pos: [-0.34, 0.210, 0.68], size: [0.56, 0.048, 0.38], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w4_byod_desk', pos: [-0.34, 0.41, 0.48], rot: [-16, 0, 0], size: [0.56, 0.36, 0.036], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w4_byod_desk', pos: [-0.34, 0.41, 0.504], rot: [-16, 0, 0], size: [0.48, 0.29, 0.012], color: '#FFFFFF' });
  /* Twin side privacy-filter fins (#1D4ED8) */
  p.push({ type: 'box', partId: 'w4_byod_desk', pos: [-0.625, 0.41, 0.53], rot: [-16, 0, 0], size: [0.024, 0.34, 0.14], color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w4_byod_desk', pos: [-0.055, 0.41, 0.53], rot: [-16, 0, 0], size: [0.024, 0.34, 0.14], color: '#1D4ED8' });

  /* Stray found USB stick + hazard prism */
  p.push({ type: 'box', partId: 'w4_usb_stick', pos: [0.16, 0.142, 0.78], rot: [0, -28, 0], size: [0.16, 0.048, 0.078], color: '#B45309' });
  p.push({ type: 'box', partId: 'w4_usb_stick', pos: [0.25, 0.142, 0.73], rot: [0, -28, 0], size: [0.072, 0.036, 0.056], color: '#DCE2EA' });
  p.push({ type: 'prism', partId: 'w4_usb_stick', pos: [0.16, 0.24, 0.78], rot: [0, -28, 0], size: [0.12, 0.12, 0.048], color: '#ED1A3B', emissive: 0.20 });

  /* 5. Infected Kassa + Pulsing Ransomware Rings + Pullable Ethernet Cable (center [0.46, y, -0.18]) */
  var pulseRansom = { mode: 'pulse', speed: 2.5, amp: 0.28 };
  p.push({ type: 'box', partId: 'w4_kassa_terminal', pos: [0.46, 0.20, -0.18], size: [0.54, 0.16, 0.44], color: '#2B3440' });
  p.push({ type: 'box', partId: 'w4_kassa_terminal', pos: [0.46, 0.46, -0.26], rot: [-24, 0, 0], size: [0.52, 0.38, 0.052], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w4_kassa_terminal', pos: [0.46, 0.47, -0.228], rot: [-24, 0, 0], size: [0.44, 0.30, 0.014], color: '#B91C1C', emissive: 0.24 });
  p.push({ type: 'box', partId: 'w4_kassa_terminal', pos: [0.46, 0.47, -0.214], rot: [-24, 0, 0], size: [0.16, 0.14, 0.014], color: '#FFFFFF' });
  p.push({ type: 'box', partId: 'w4_kassa_terminal', pos: [0.46, 0.56, -0.175], rot: [-24, 0, 0], size: [0.10, 0.07, 0.014], color: '#ED1A3B', emissive: 0.24 });

  /* 2 concentric pulsing floor spread rings (outer r <= 0.46 -> max x = 0.92 < 0.99 air gap!) */
  p.push({ type: 'ring', partId: 'w4_ransom_rings', pos: [0.46, 0.132, -0.18], innerRadius: 0.31, outerRadius: 0.37, height: 0.036, segments: 10, color: '#ED1A3B', emissive: 0.22, animated: pulseRansom });
  p.push({ type: 'ring', partId: 'w4_ransom_rings', pos: [0.46, 0.128, -0.18], innerRadius: 0.40, outerRadius: 0.45, height: 0.030, segments: 10, color: '#B91C1C', emissive: 0.18, animated: pulseRansom });

  /* Pullable red Ethernet cable connecting kassa to router + amber/white pull-plug grip */
  p.push({
    type: 'tube',
    partId: 'w4_pull_cable',
    points: [
      [0.20, 0.22, -0.28],
      [0.02, 0.30, -0.44],
      [-0.20, 0.26, -0.54],
      [-0.42, 0.24, -0.58]
    ],
    radius: 0.032,
    radialSegments: 6,
    color: '#ED1A3B',
    emissive: 0.18
  });
  p.push({ type: 'box', partId: 'w4_pull_cable', pos: [-0.04, 0.33, -0.46], rot: [0, 22, 0], size: [0.14, 0.10, 0.10], color: '#B45309' });
  p.push({ type: 'box', partId: 'w4_pull_cable', pos: [-0.04, 0.39, -0.46], rot: [0, 22, 0], size: [0.09, 0.04, 0.09], color: '#FFFFFF' });

  /* 6. Air-Gapped 3-2-1 Offline Backup Vault on Isolated Island (x in [1.50, 2.20]) */
  p.push({ type: 'box', partId: 'w4_backup_vault', pos: [1.85, 0.50, 0.03], size: [0.54, 0.76, 0.52], color: '#1B1918' });
  p.push({ type: 'box', partId: 'w4_backup_vault', pos: [1.54, 0.50, 0.03], size: [0.064, 0.78, 0.56], color: '#0D8A52' });
  p.push({ type: 'box', partId: 'w4_backup_vault', pos: [2.16, 0.50, 0.03], size: [0.064, 0.78, 0.56], color: '#0D8A52' });
  /* 3 stacked 3-2-1 backup trays on front face */
  p.push({ type: 'box', partId: 'w4_backup_vault', pos: [1.85, 0.72, 0.30], size: [0.42, 0.14, 0.036], color: '#1D4ED8' });
  p.push({ type: 'box', partId: 'w4_backup_vault', pos: [1.85, 0.50, 0.30], size: [0.42, 0.14, 0.036], color: '#4A5A6B' });
  p.push({ type: 'box', partId: 'w4_backup_vault', pos: [1.85, 0.28, 0.30], size: [0.42, 0.14, 0.036], color: '#0D8A52' });
  p.push({ type: 'prism', partId: 'w4_backup_vault', pos: [1.85, 1.00, 0.03], size: [0.34, 0.22, 0.22], color: '#0D8A52' });

  var defaultCamera = {
    yaw: -4,
    pitch: -24,
    zoom: 1.0,
    distance: 7.3,
    fov: 38,
    target: [0.03, 0.57, 0.0]
  };

  var scene = {
    id: 'w4',
    week: 4,
    slug: 'ransomware-netwerk',
    title: '3D Kantoor-/Stage-Netwerktopologie & Ransomware-Isolatiemodel',
    subtitle: 'Kies Publicroam/VPN, patch routers, ontwijk gevonden USB\'s, trek de kabel uit besmette kassa\'s en bescherm je 3-2-1 air-gap back-up.',
    themeRule: 'Twijfel je? Doe het niet.',
    defaultCamera: defaultCamera,
    camera: defaultCamera,
    legend: [
      { color: '#ED1A3B', symbol: '!', label: 'Ransomware / open wifi' },
      { color: '#0D8A52', symbol: '✓', label: 'Air-gap / 3-2-1 / patch' },
      { color: '#1D4ED8', symbol: 'i', label: 'VPN / privacyfilter' },
      { color: '#B45309', symbol: '▲', label: 'USB / trek kabel los' }
    ],
    primitives: p,
    hotspots: [
      {
        id: 'h1',
        step: 1,
        anchor: [-1.764, 1.272, -0.150],
        camera: { yaw: -48, pitch: -24, zoom: 1.20 },
        partIds: ['w4_rogue_wifi', 'w4_vpn_tunnel'],
        label: 'Publieke Wi-Fi vs Publicroam / VPN',
        pillar: 'Voorkomen',
        shortSummary: 'Vermijd open gast-wifi (Free_NS_WiFi) en kies voor versleuteld Publicroam, eigen hotspot of VPN.',
        ariaLabel: 'Stap 1: Onveilige open wifi-antenne naast versleutelde Publicroam en VPN-tunnel'
      },
      {
        id: 'h2',
        step: 2,
        anchor: [-0.804, 0.972, -0.624],
        camera: { yaw: -22, pitch: -26, zoom: 1.25 },
        partIds: ['w4_router_box', 'w4_router_leds'],
        label: 'Router, IoT & Patch-Poort',
        pillar: 'Voorkomen',
        shortSummary: 'Installeer updates op laptop, telefoon, router en slimme apparaten en schakel SMBv1 uit (WannaCry).',
        ariaLabel: 'Stap 2: Router en firewall-unit met update- en patch-indicatoren'
      },
      {
        id: 'h3',
        step: 3,
        anchor: [-0.204, 0.708, 0.648],
        camera: { yaw: 5, pitch: -20, zoom: 1.30 },
        partIds: ['w4_byod_desk', 'w4_usb_stick'],
        label: 'Gevonden USB & BYOD-Werkplek',
        pillar: 'Herkennen',
        shortSummary: 'Steek nooit een gevonden USB-stick in, gebruik een privacyfilter en volg BYOD- en clean-desk-regels.',
        ariaLabel: 'Stap 3: BYOD-werkplek met privacyfilter en losse gevonden USB-stick'
      },
      {
        id: 'h4',
        step: 4,
        anchor: [0.516, 0.936, -0.204],
        camera: { yaw: 28, pitch: -24, zoom: 1.35 },
        partIds: ['w4_kassa_terminal', 'w4_ransom_rings', 'w4_pull_cable'],
        label: 'Besmette Kassa & Isolatie-Kabel',
        pillar: 'Handelen',
        shortSummary: 'Bij ransomware (MediaMarkt/TU/e): trek netwerkkabel en wifi los, maak een bewijsfoto, herstart niet en betaal niet.',
        ariaLabel: 'Stap 4: Besmette kassa met pulserende ransomware-ringen en uitkoppelbare rode netwerkkabel'
      },
      {
        id: 'h5',
        step: 5,
        anchor: [1.848, 1.248, 0.030],
        camera: { yaw: 52, pitch: -22, zoom: 1.30 },
        partIds: ['w4_backup_vault', 'w4_airgap_island', 'w4_airgap_markers'],
        label: '3-2-1 Offline Back-upkluis',
        pillar: 'Voorkomen',
        shortSummary: 'Herstel vanaf een fysiek gescheiden 3-2-1 offline back-up, check nomoreransom.org en toets AVG 72u AP.',
        ariaLabel: 'Stap 5: Fysiek gescheiden 3-2-1 offline back-upkluis achter een zichtbare luchtspleet'
      }
    ]
  };

  return scene;
});
