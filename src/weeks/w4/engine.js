/* ==========================================================================
   Week 4 Interactive Simulation Engine: Ransomware, Updates, Netwerken & BYOD
   MBO College Westpoort (ROC van Amsterdam) — Niveaus 1–4
   Phase A: Interactive SVG Floorplan Scan + 6 Hands-On Workbenches
   Phase B: Live HiDPI <canvas> 2D Ransomware Propagation Crisis & Protocol
   ========================================================================== */

(function () {
  'use strict';

  var LOGICAL_W = 720;
  var LOGICAL_H = 400;
  var NODE_W = 128;
  var NODE_H = 64;

  var activeCleanup = null;

  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function cssAttrVal(val) {
    return String(val == null ? '' : val)
      .replace(/\\/g, '\\\\')
      .replace(/"/g, '\\"');
  }

  function detectReducedMotion() {
    try {
      return Boolean(
        window.matchMedia &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches
      );
    } catch (_err) {
      return false;
    }
  }

  function pointToSegmentDistance(px, py, x1, y1, x2, y2) {
    var dx = x2 - x1;
    var dy = y2 - y1;
    var lenSq = dx * dx + dy * dy;
    if (lenSq === 0) {
      return Math.hypot(px - x1, py - y1);
    }
    var t = ((px - x1) * dx + (py - y1) * dy) / lenSq;
    t = Math.max(0, Math.min(1, t));
    var projX = x1 + t * dx;
    var projY = y1 + t * dy;
    return Math.hypot(px - projX, py - projY);
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    var radius = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.lineTo(x + w - radius, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + radius);
    ctx.lineTo(x + w, y + h - radius);
    ctx.quadraticCurveTo(x + w, y + h, x + w - radius, y + h);
    ctx.lineTo(x + radius, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - radius);
    ctx.lineTo(x, y + radius);
    ctx.quadraticCurveTo(x, y, x + radius, y);
    ctx.closePath();
  }

  function initWeekGame(cfg, core) {
    if (typeof activeCleanup === 'function') {
      activeCleanup();
      activeCleanup = null;
    }

    var stageEl = document.querySelector('[data-game-root]');
    var certPanelEl = document.querySelector('[data-certificate-panel]');
    if (!stageEl || !cfg || !core) {
      return;
    }

    var isN1 = cfg.level === 1;
    var scaffolding = cfg.scaffolding || {};
    var allTasks = Array.isArray(cfg.tasks) ? cfg.tasks : [];
    var phaseATasks = allTasks.filter(function (t) { return t && t.phase === 'A'; });
    var phaseBTasks = allTasks.filter(function (t) { return t && t.phase === 'B'; });
    var containmentTask = phaseBTasks.find(function (t) { return t.kind === 'containment'; }) || null;
    var crisisStations = phaseBTasks.filter(function (t) { return t.kind !== 'containment'; });

    var taskById = {};
    allTasks.forEach(function (t) {
      taskById[t.id] = t;
    });

    var runtime = {
      timers: new Set(),
      intervals: new Set(),
      rafId: null,
      lastFrameTs: 0,
      pulsePhase: 0,
      canvasEl: null,
      resizeHandler: null
    };

    function stopSpreadLoop() {
      if (runtime.rafId !== null) {
        window.cancelAnimationFrame(runtime.rafId);
        runtime.rafId = null;
      }
      runtime.lastFrameTs = 0;
    }

    function stopAllLoops() {
      stopSpreadLoop();
      runtime.timers.forEach(function (id) {
        window.clearTimeout(id);
      });
      runtime.timers.clear();
      runtime.intervals.forEach(function (id) {
        window.clearInterval(id);
      });
      runtime.intervals.clear();
    }

    function iconHtml(name, size) {
      if (core.SVGScenes && typeof core.SVGScenes.icon === 'function') {
        return core.SVGScenes.icon(name, { size: size || 18 });
      }
      return '';
    }

    function buildInitialPhaseAState() {
      var map = {};
      phaseATasks.forEach(function (t) {
        if (t.workbench === 'wifi_panel') {
          map[t.id] = {
            rogueOff: false,
            selectedOption: 'free',
            vpnOn: false,
            hintVisible: false
          };
        } else if (t.workbench === 'patch_panel') {
          var patched = {};
          (t.devices || []).forEach(function (d) {
            patched[d.id] = false;
          });
          map[t.id] = {
            patched: patched,
            smbDisabled: false,
            hintVisible: false
          };
        } else if (t.workbench === 'usb_tray') {
          map[t.id] = {
            inQuarantine: false,
            handedIn: false,
            hintVisible: false
          };
        } else if (t.workbench === 'screen_privacy_panel') {
          map[t.id] = {
            screenLocked: false,
            noSavePw: false,
            cleanDesk: false,
            privacyPct: 0,
            hintVisible: false
          };
        } else if (t.workbench === 'byod_policy_panel') {
          map[t.id] = {
            workProfile: false,
            autoUpdates: false,
            remoteWipe: false,
            privateCloudSync: true,
            hintVisible: false
          };
        } else if (t.workbench === 'backup_321_panel') {
          map[t.id] = {
            threeCopies: false,
            twoMedia: false,
            oneOffline: false,
            firmwarePatched: false,
            hintVisible: false
          };
        } else {
          map[t.id] = { hintVisible: false };
        }
      });
      return map;
    }

    function buildInitialPhaseBState() {
      var nodes = (containmentTask && Array.isArray(containmentTask.nodes) ? containmentTask.nodes : []).map(function (n) {
        return {
          id: n.id,
          label: n.label,
          sublabel: n.sublabel || '',
          x: n.x,
          y: n.y,
          initialStatus: n.status,
          everInfected: n.status === 'infected',
          status: n.status,
          riskProgress: 0
        };
      });
      var links = (containmentTask && Array.isArray(containmentTask.links) ? containmentTask.links : []).map(function (l) {
        return {
          id: l.id,
          from: l.from,
          to: l.to,
          label: l.label || (l.from + ' ↔ ' + l.to),
          isVlanTrunk: Boolean(l.isVlanTrunk),
          cut: false,
          progress: 0
        };
      });
      return {
        nodes: nodes,
        links: links,
        stepMode: detectReducedMotion(),
        outbreakContained: false,
        userContainmentActions: 0,
        compromisedCleanNodes: 0,
        tickCount: 0,
        hintVisible: false,
        stationHints: {},
        crisisToggles: {
          signal_channel: false,
          non_shaming_coach: false,
          nmr_checked: false,
          seal_verified: false,
          ap_personal_data: false,
          ap_wait_week: false,
          ap_clock_72h: false
        },
        evidenceCaptured: false,
        nmrChecked: false,
        ransomRefused: false,
        oobSent: false,
        apSubmitted: false,
        backupRestored: false
      };
    }

    var state = {
      activePhase: 'A',
      selectedHotspotId: phaseATasks.length > 0 ? phaseATasks[0].id : null,
      completedTasks: new Set(),
      errorCount: 0,
      hintsUsed: 0,
      gameFinished: false,
      lastAutoAdvanceTs: 0,
      phaseA: buildInitialPhaseAState(),
      phaseB: buildInitialPhaseBState()
    };

    function computeScore() {
      var total = allTasks.length;
      if (!total || state.completedTasks.size === 0) {
        return 0;
      }
      var base = (state.completedTasks.size / total) * 100;
      var penalty = (state.errorCount * 5) + (state.phaseB.compromisedCleanNodes * 8);
      return Math.max(0, Math.min(100, Math.round(base - penalty)));
    }

    function syncHUD() {
      core.HUD.setProgress(state.completedTasks.size, allTasks.length);
      core.HUD.setScore(computeScore());
    }

    function recordError(title, explanation, ruleRef) {
      state.errorCount += 1;
      core.HUD.incrementErrors();
      core.SoundFX.play('error');
      core.HUD.setScore(computeScore());
      core.HUD.setFeedback('error', title, explanation, ruleRef || cfg.themeRule);
    }

    function checkGameCompletion() {
      if (state.gameFinished) {
        return;
      }
      if (state.completedTasks.size === allTasks.length && allTasks.length > 0) {
        state.gameFinished = true;
        stopAllLoops();
        var finalScore = computeScore();
        core.HUD.setProgress(allTasks.length, allTasks.length);
        core.HUD.setScore(finalScore);
        if (finalScore >= (cfg.passThreshold || 80)) {
          core.HUD.setFeedback(
            'success',
            isN1 ? 'Opdracht gehaald!' : 'Week 4 praktijkgame afgerond!',
            isN1
              ? 'Je score is ' + finalScore + '%. Vul je naam in voor je certificaat.'
              : 'Uitstekend! Je behaalde ' + finalScore + '% en kunt nu je ROCvA Certificaat en verificatiecode genereren.',
            'ROCvA Certificaat (≥80%)'
          );
        } else {
          core.HUD.setFeedback(
            'warning',
            isN1 ? 'Bijna gehaald!' : 'Net onder de 80%-grens',
            isN1
              ? 'Je score is ' + finalScore + '%. Probeer nog een keer voor 80%.'
              : 'Je eindscore is ' + finalScore + '%. Voor het ROCvA Certificaat heb je minimaal 80% nodig. Klik op Opnieuw proberen.',
            'Drempel: minimaal 80%'
          );
        }
        if (certPanelEl) {
          core.Certificate.show(certPanelEl, {
            level: cfg.level,
            week: cfg.week,
            gameTitle: cfg.gameTitle,
            weekTitle: cfg.weekTitle,
            levelName: cfg.levelName,
            score: finalScore,
            passThreshold: cfg.passThreshold || 80,
            onRetry: resetGame
          });
        }
      }
    }

    function completeTask(taskId, successTitle, successText, ruleRef) {
      var newlyCompleted = !state.completedTasks.has(taskId);
      var autoAdvancedTo = null;
      state.completedTasks.add(taskId);
      core.SoundFX.play('success');
      syncHUD();
      core.HUD.setFeedback('success', successTitle, successText, ruleRef || cfg.themeRule);

      if (newlyCompleted && state.activePhase === 'A') {
        var nextUnfixed = phaseATasks.find(function (t) {
          return !state.completedTasks.has(t.id);
        });
        if (nextUnfixed) {
          state.selectedHotspotId = nextUnfixed.id;
          state.lastAutoAdvanceTs = Date.now();
          autoAdvancedTo = nextUnfixed.id;
        }
      }

      checkGameCompletion();
      return autoAdvancedTo;
    }

    function getNodeById(id) {
      for (var i = 0; i < state.phaseB.nodes.length; i++) {
        if (state.phaseB.nodes[i].id === id) {
          return state.phaseB.nodes[i];
        }
      }
      return null;
    }

    function getLinkById(id) {
      for (var i = 0; i < state.phaseB.links.length; i++) {
        if (state.phaseB.links[i].id === id) {
          return state.phaseB.links[i];
        }
      }
      return null;
    }

    function getActiveThreatLinks() {
      var active = [];
      state.phaseB.links.forEach(function (link) {
        if (link.cut) {
          return;
        }
        var a = getNodeById(link.from);
        var b = getNodeById(link.to);
        if (!a || !b) {
          return;
        }
        var aInf = a.status === 'infected';
        var bInf = b.status === 'infected';
        var aVuln = a.status === 'clean' || a.status === 'at_risk';
        var bVuln = b.status === 'clean' || b.status === 'at_risk';
        if (aInf && bVuln) {
          active.push({ link: link, source: a, target: b });
        } else if (bInf && aVuln) {
          active.push({ link: link, source: b, target: a });
        }
      });
      return active;
    }

    function refreshRiskStates() {
      state.phaseB.nodes.forEach(function (n) {
        if (n.status === 'at_risk') {
          n.status = 'clean';
        }
        n.riskProgress = 0;
      });
      var threats = getActiveThreatLinks();
      threats.forEach(function (item) {
        if (item.target.status === 'clean' || item.target.status === 'at_risk') {
          item.target.status = 'at_risk';
          if (item.link.progress > item.target.riskProgress) {
            item.target.riskProgress = item.link.progress;
          }
        }
      });
      return threats;
    }

    function evaluateContainment() {
      var threats = refreshRiskStates();
      if (state.phaseB.outbreakContained || !containmentTask) {
        return false;
      }

      if (threats.length === 0) {
        stopSpreadLoop();
        var vlanRequirementMet = true;
        if (containmentTask.requireVlanTrunkCut) {
          vlanRequirementMet = state.phaseB.links.some(function (l) {
            return l.isVlanTrunk && l.cut;
          });
        }
        if (state.phaseB.userContainmentActions > 0 && vlanRequirementMet) {
          state.phaseB.outbreakContained = true;
          completeTask(
            containmentTask.id,
            containmentTask.successTitle,
            containmentTask.successText,
            containmentTask.ruleRef
          );
          render();
          return true;
        }
        if (state.phaseB.userContainmentActions > 0 && !vlanRequirementMet) {
          core.HUD.setFeedback(
            'info',
            'Endpoint geïsoleerd — sluit nu een VLAN-trunk!',
            'Voor SOC-segmentatie moet minstens één blauwe VLAN-trunk firewall-gate op de kaart of knoppenbalk dicht.',
            'SOC VLAN-Segmentatie'
          );
        }
      }
      return false;
    }

    function advancePropagation(deltaFraction) {
      if (state.phaseB.outbreakContained || state.gameFinished) {
        return;
      }
      var threats = getActiveThreatLinks();
      if (threats.length === 0) {
        var alreadyContainedRender = evaluateContainment();
        stopSpreadLoop();
        if (!alreadyContainedRender) {
          renderPhaseBControlsAndBadge();
          drawNetworkCanvas();
        }
        return;
      }
      var newlyInfected = [];
      var newlyCompromisedClean = 0;
      threats.forEach(function (item) {
        item.link.progress = Math.min(1, item.link.progress + deltaFraction);
        if (item.link.progress >= 1 && item.target.status !== 'infected') {
          if (!item.target.everInfected) {
            newlyCompromisedClean += 1;
          }
          item.target.everInfected = true;
          item.target.status = 'infected';
          item.target.riskProgress = 1;
          item.link.progress = 1;
          newlyInfected.push(item.target);
        }
      });

      if (newlyInfected.length > 0) {
        if (newlyCompromisedClean > 0) {
          state.phaseB.compromisedCleanNodes += newlyCompromisedClean;
        }
        core.SoundFX.play('alert');
        core.HUD.setScore(computeScore());
        var names = newlyInfected.map(function (n) { return n.label; }).join(', ');
        core.HUD.setFeedback(
          'warning',
          isN1 ? 'Virus verspreidt zich!' : 'Ransomware verspreidt zich naar ' + names + '!',
          isN1
            ? names + ' is nu ook besmet! Trek snel een kabel los.'
            : names + ' is besmet geraakt (-8% per apparaat). Isoleer besmette nodes of verbreek kabels/VLAN-trunks!',
          'Alert Online Stap 3: Snel isoleren'
        );
        refreshRiskStates();
        if (getActiveThreatLinks().length === 0) {
          var didFullRender = evaluateContainment();
          stopSpreadLoop();
          if (didFullRender) {
            return;
          }
        }
        renderPhaseBControlsAndBadge();
      } else {
        refreshRiskStates();
      }

      drawNetworkCanvas();
    }

    function startSpreadLoopIfNeeded() {
      stopSpreadLoop();
      if (
        state.activePhase !== 'B' ||
        state.phaseB.stepMode ||
        state.phaseB.outbreakContained ||
        state.gameFinished
      ) {
        return;
      }
      if (getActiveThreatLinks().length === 0) {
        return;
      }
      var spreadMs = (containmentTask && containmentTask.spreadMs) || 4000;
      function tick(ts) {
        if (
          state.activePhase !== 'B' ||
          state.phaseB.stepMode ||
          state.phaseB.outbreakContained ||
          state.gameFinished
        ) {
          runtime.rafId = null;
          return;
        }
        if (!runtime.lastFrameTs) {
          runtime.lastFrameTs = ts;
        }
        var dt = Math.min(100, Math.max(0, ts - runtime.lastFrameTs));
        runtime.lastFrameTs = ts;
        runtime.pulsePhase = (runtime.pulsePhase + dt / 900) % 1;

        advancePropagation(dt / spreadMs);

        if (
          state.activePhase === 'B' &&
          !state.phaseB.stepMode &&
          !state.phaseB.outbreakContained &&
          !state.gameFinished &&
          getActiveThreatLinks().length > 0
        ) {
          runtime.rafId = window.requestAnimationFrame(tick);
        } else {
          runtime.rafId = null;
        }
      }
      runtime.rafId = window.requestAnimationFrame(tick);
    }

    function handleNodeToggle(nodeId) {
      var node = getNodeById(nodeId);
      if (!node || state.gameFinished) {
        return;
      }
      if (node.status === 'offline_vault') {
        core.SoundFX.play('inspect');
        core.HUD.setFeedback(
          'info',
          isN1 ? 'Back-up is al veilig.' : 'Offline 3-2-1 kluis is al losgekoppeld',
          isN1
            ? 'Deze back-up staat offline. Het virus kan er niet bij.'
            : 'Deze air-gapped back-upkluis staat fysiek los van het netwerk zodat ransomware hem niet kan versleutelen.',
          '3-2-1 Offline Back-up'
        );
        return;
      }
      if (node.status === 'restored') {
        core.SoundFX.play('click');
        return;
      }

      if (node.status === 'isolated') {
        if (state.phaseB.outbreakContained) {
          core.SoundFX.play('inspect');
          core.HUD.setFeedback(
            'info',
            isN1 ? 'Apparaat blijft los.' : 'Apparaat blijft veilig geïsoleerd',
            isN1
              ? 'Laat het apparaat los tot de back-up terugstaat.'
              : 'Houd besmette apparaten geïsoleerd totdat opschonen en herstel vanaf de offline back-up klaar zijn.'
          );
          return;
        }
        node.status = node.everInfected ? 'infected' : 'clean';
        core.SoundFX.play('click');
      } else {
        var wasInfected = node.status === 'infected';
        node.status = 'isolated';
        node.riskProgress = 0;
        state.phaseB.userContainmentActions += 1;
        // Sever non-VLAN patch cords directly attached to this isolated endpoint
        state.phaseB.links.forEach(function (l) {
          if ((l.from === node.id || l.to === node.id) && !l.isVlanTrunk) {
            l.cut = true;
            l.progress = 0;
          }
        });
        core.SoundFX.play(wasInfected ? 'success' : 'inspect');
        if (!wasInfected) {
          core.HUD.setFeedback(
            'info',
            isN1 ? node.label + ' is los.' : node.label + ' preventief geïsoleerd',
            isN1
              ? 'Dit apparaat is nu los van het netwerk.'
              : 'Net als bij TU Eindhoven (2025) kun je schone systemen preventief loskoppelen. Vergeet besmette nodes niet!',
            'Preventieve isolatie'
          );
        }
      }

      var didFullRender = evaluateContainment();
      if (!didFullRender) {
        renderPhaseBControlsAndBadge();
        drawNetworkCanvas();
        startSpreadLoopIfNeeded();
      }
    }

    function handleLinkToggle(linkId) {
      var link = getLinkById(linkId);
      if (!link || state.gameFinished) {
        return;
      }
      if (link.cut && state.phaseB.outbreakContained) {
        core.SoundFX.play('inspect');
        return;
      }
      link.cut = !link.cut;
      link.progress = 0;
      if (link.cut) {
        state.phaseB.userContainmentActions += 1;
        core.SoundFX.play('success');
        core.HUD.setFeedback(
          'info',
          link.isVlanTrunk
            ? 'VLAN-trunk afgesloten!'
            : (isN1 ? 'Kabel losgetrokken!' : 'Netwerkkabel verbroken'),
          link.isVlanTrunk
            ? 'Inter-VLAN verkeer over ' + link.label + ' is geblokkeerd.'
            : (isN1
              ? 'De kabel is los. Het virus kan hier niet meer langs.'
              : 'Verbinding ' + link.label + ' is fysiek verbroken om verspreiding te stoppen.'),
          link.isVlanTrunk ? 'SOC VLAN-Segmentatie' : 'Alert Online Stap 3'
        );
      } else {
        core.SoundFX.play('click');
      }

      var didFullRender = evaluateContainment();
      if (!didFullRender) {
        renderPhaseBControlsAndBadge();
        drawNetworkCanvas();
        startSpreadLoopIfNeeded();
      }
    }

    /* ======================================================================
       HiDPI HTML5 <canvas> 2D Renderer (ROCvA Institutional Palette)
       ====================================================================== */
    function drawNetworkCanvas() {
      var canvas = runtime.canvasEl || stageEl.querySelector('canvas[data-w4-network-canvas]');
      if (!canvas || typeof canvas.getContext !== 'function') {
        return;
      }
      runtime.canvasEl = canvas;

      var dpr = Math.min(2, window.devicePixelRatio || 1);
      var targetW = Math.round(LOGICAL_W * dpr);
      var targetH = Math.round(LOGICAL_H * dpr);
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }

      var ctx = canvas.getContext('2d');
      if (!ctx) {
        return;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      // 1. Anthracite institutional board backdrop + crisp 32px technical grid
      ctx.fillStyle = '#1B1918';
      ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

      ctx.strokeStyle = 'rgba(220, 226, 234, 0.08)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (var gx = 32; gx < LOGICAL_W; gx += 32) {
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, LOGICAL_H);
      }
      for (var gy = 32; gy < LOGICAL_H; gy += 32) {
        ctx.moveTo(0, gy);
        ctx.lineTo(LOGICAL_W, gy);
      }
      ctx.stroke();

      // 2. Network / VLAN Zones
      var zones = (containmentTask && Array.isArray(containmentTask.zones)) ? containmentTask.zones : [];
      zones.forEach(function (z) {
        ctx.save();
        drawRoundedRect(ctx, z.x, z.y, z.w, z.h, 8);
        ctx.fillStyle = 'rgba(41, 38, 36, 0.72)';
        ctx.fill();
        var zoneAccent = z.accent || '#C9D1DA';
        var zoneTextColor = zoneAccent.toUpperCase() === '#768394' ? '#C9D1DA' : zoneAccent;
        ctx.setLineDash([6, 4]);
        ctx.strokeStyle = zoneAccent;
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = zoneTextColor;
        ctx.font = '700 10.5px system-ui, -apple-system, sans-serif';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'top';
        ctx.fillText(z.label, z.x + 10, z.y + 8);
        ctx.restore();
      });

      // 3. Links / Cables / VLAN Trunks
      var activeMap = {};
      getActiveThreatLinks().forEach(function (item) {
        activeMap[item.link.id] = item;
      });

      state.phaseB.links.forEach(function (link) {
        var a = getNodeById(link.from);
        var b = getNodeById(link.to);
        if (!a || !b) {
          return;
        }
        var midX = (a.x + b.x) / 2;
        var midY = (a.y + b.y) / 2;
        var threat = activeMap[link.id] || null;

        ctx.save();
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        if (link.cut) {
          ctx.setLineDash([6, 6]);
          ctx.strokeStyle = '#4A5A6B';
          ctx.lineWidth = 2.5;
        } else if (threat) {
          ctx.strokeStyle = '#ED1A3B';
          ctx.lineWidth = link.isVlanTrunk ? 5 : 4;
        } else if (link.isVlanTrunk) {
          ctx.strokeStyle = '#1D4ED8';
          ctx.lineWidth = 5;
        } else {
          ctx.strokeStyle = '#768394';
          ctx.lineWidth = 3;
        }
        ctx.stroke();
        ctx.setLineDash([]);

        // Midpoint interactive badge
        if (link.cut) {
          var cutTxt = link.isVlanTrunk ? 'VLAN DICHT' : 'LOS';
          var cutW = link.isVlanTrunk ? 76 : 38;
          drawRoundedRect(ctx, midX - cutW / 2, midY - 11, cutW, 22, 6);
          ctx.fillStyle = '#0F2D1E';
          ctx.fill();
          ctx.strokeStyle = '#0D8A52';
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.fillStyle = '#6EE7B7';
          ctx.font = '700 10px ui-monospace, monospace';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(cutTxt, midX, midY + 0.5);
        } else if (link.isVlanTrunk) {
          drawRoundedRect(ctx, midX - 38, midY - 11, 76, 22, 6);
          ctx.fillStyle = threat ? '#3B1218' : '#112240';
          ctx.fill();
          ctx.strokeStyle = threat ? '#ED1A3B' : '#93C5FD';
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.fillStyle = threat ? '#FCA5A5' : '#93C5FD';
          ctx.font = '700 9.5px ui-monospace, monospace';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('VLAN TRUNK', midX, midY + 0.5);
        } else {
          ctx.beginPath();
          ctx.arc(midX, midY, 6, 0, Math.PI * 2);
          ctx.fillStyle = threat ? '#3B1218' : '#292624';
          ctx.fill();
          ctx.strokeStyle = threat ? '#FCA5A5' : '#C9D1DA';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }

        // Malware propagation packet along active threat cable
        if (threat && !link.cut) {
          var t = Math.max(0.08, Math.min(0.92, link.progress));
          var px = threat.source.x + (threat.target.x - threat.source.x) * t;
          var py = threat.source.y + (threat.target.y - threat.source.y) * t;
          ctx.beginPath();
          ctx.arc(px, py, 9, 0, Math.PI * 2);
          ctx.fillStyle = '#ED1A3B';
          ctx.fill();
          ctx.beginPath();
          ctx.arc(px, py, 4.5, 0, Math.PI * 2);
          ctx.fillStyle = '#FCD34D';
          ctx.fill();
        }
        ctx.restore();
      });

      // 4. Network Nodes
      state.phaseB.nodes.forEach(function (n) {
        var left = n.x - NODE_W / 2;
        var top = n.y - NODE_H / 2;

        var fill = '#292624';
        var stroke = '#C9D1DA';
        var strokeW = 2;
        var badgeColor = '#FFFFFF';
        var statusText = 'ONLINE';

        if (n.status === 'infected') {
          fill = '#3B1218';
          stroke = '#ED1A3B';
          strokeW = 3;
          badgeColor = '#FCA5A5';
          statusText = 'BESMET';
        } else if (n.status === 'at_risk') {
          fill = '#36260A';
          stroke = '#FCD34D';
          strokeW = 2.5;
          badgeColor = '#FCD34D';
          statusText = 'RISICO';
        } else if (n.status === 'isolated') {
          fill = '#0F2D1E';
          stroke = '#0D8A52';
          strokeW = 2.5;
          badgeColor = '#6EE7B7';
          statusText = 'GEÏSOLEERD';
        } else if (n.status === 'restored') {
          fill = '#0F2D1E';
          stroke = '#6EE7B7';
          strokeW = 3;
          badgeColor = '#6EE7B7';
          statusText = 'HERSTELD ✓';
        } else if (n.status === 'offline_vault') {
          fill = '#112240';
          stroke = '#93C5FD';
          strokeW = 2.5;
          badgeColor = '#93C5FD';
          statusText = 'OFFLINE KLUIS';
        }

        ctx.save();

        // Outer alert halo for infected nodes (static in stepped/reduced-motion mode)
        if (n.status === 'infected') {
          var expand = state.phaseB.stepMode ? 4 : (3 + runtime.pulsePhase * 7);
          var alpha = state.phaseB.stepMode ? 0.85 : (0.9 - runtime.pulsePhase * 0.65);
          drawRoundedRect(
            ctx,
            left - expand,
            top - expand,
            NODE_W + expand * 2,
            NODE_H + expand * 2,
            10
          );
          ctx.strokeStyle = 'rgba(237, 26, 59, ' + alpha.toFixed(2) + ')';
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        drawRoundedRect(ctx, left, top, NODE_W, NODE_H, 8);
        ctx.fillStyle = fill;
        ctx.fill();
        ctx.strokeStyle = stroke;
        ctx.lineWidth = strokeW;
        ctx.stroke();

        // Status dot / glyph on top-left
        ctx.beginPath();
        ctx.arc(left + 14, top + 16, 4.5, 0, Math.PI * 2);
        ctx.fillStyle = badgeColor;
        ctx.fill();

        // Status label top-right
        ctx.fillStyle = badgeColor;
        ctx.font = '700 9.5px ui-monospace, monospace';
        ctx.textAlign = 'right';
        ctx.textBaseline = 'middle';
        ctx.fillText(statusText, left + NODE_W - 8, top + 16);

        // Node primary name
        ctx.fillStyle = '#FFFFFF';
        ctx.font = '700 11px system-ui, -apple-system, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(n.label, n.x, top + 36, NODE_W - 14);

        // Node sublabel
        ctx.fillStyle = '#C9D1DA';
        ctx.font = '500 9.5px system-ui, -apple-system, sans-serif';
        ctx.fillText(n.sublabel || '', n.x, top + 51, NODE_W - 14);

        // Risk bar for at_risk nodes
        if (n.status === 'at_risk' && n.riskProgress > 0) {
          ctx.fillStyle = 'rgba(252, 211, 77, 0.24)';
          ctx.fillRect(left + 8, top + NODE_H - 7, NODE_W - 16, 4);
          ctx.fillStyle = '#FCD34D';
          ctx.fillRect(left + 8, top + NODE_H - 7, (NODE_W - 16) * Math.min(1, n.riskProgress), 4);
        }

        ctx.restore();
      });

      // 5. Compact corner telemetry bar
      ctx.save();
      var modeLabel = state.phaseB.outbreakContained
        ? 'STATUS: UITBRAAK GESTOPT'
        : (state.phaseB.stepMode ? 'STAP-MODUS (TIK: ' + state.phaseB.tickCount + ')' : 'LIVE NETWERK-MONITOR');
      ctx.fillStyle = state.phaseB.outbreakContained ? '#6EE7B7' : '#C9D1DA';
      ctx.font = '700 10.5px ui-monospace, monospace';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'top';
      ctx.fillText(modeLabel, LOGICAL_W - 14, 10);
      ctx.restore();
    }

    function handleCanvasClick(ev) {
      var canvas = runtime.canvasEl;
      if (!canvas || state.gameFinished) {
        return;
      }
      var rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) {
        return;
      }
      var lx = ((ev.clientX - rect.left) / rect.width) * LOGICAL_W;
      var ly = ((ev.clientY - rect.top) / rect.height) * LOGICAL_H;
      var scale = rect.width / LOGICAL_W;
      var pad = Math.max(0, (22 / Math.max(0.35, scale)) - (NODE_H / 2));

      // 1. Check nodes first
      for (var i = 0; i < state.phaseB.nodes.length; i++) {
        var n = state.phaseB.nodes[i];
        if (Math.abs(lx - n.x) <= (NODE_W / 2 + pad) && Math.abs(ly - n.y) <= (NODE_H / 2 + pad)) {
          handleNodeToggle(n.id);
          return;
        }
      }

      // 2. Check cables / VLAN trunks
      var linkTol = Math.max(20, 22 / Math.max(0.35, scale));
      var bestLink = null;
      var bestDist = Infinity;
      for (var j = 0; j < state.phaseB.links.length; j++) {
        var l = state.phaseB.links[j];
        var a = getNodeById(l.from);
        var b = getNodeById(l.to);
        if (!a || !b) {
          continue;
        }
        var d = pointToSegmentDistance(lx, ly, a.x, a.y, b.x, b.y);
        if (d <= linkTol && d < bestDist) {
          bestDist = d;
          bestLink = l;
        }
      }
      if (bestLink) {
        handleLinkToggle(bestLink.id);
      }
    }

    /* ======================================================================
       Phase A Workbench Mini-SVG Helpers & Rendering
       ====================================================================== */
    function buildSwitchRowHtml(toggleKey, label, sublabel, checked, isDanger, attrName, isDisabled) {
      var dataAttr = attrName || 'data-wb-toggle';
      var dangerAttr = isDanger ? ' data-switch-danger="true"' : '';
      var disabledAttr = isDisabled ? ' disabled' : '';
      return (
        '<button type="button" role="switch" class="w4-switch-row" ' +
        dataAttr + '="' + esc(toggleKey) + '" aria-checked="' + (checked ? 'true' : 'false') + '"' + dangerAttr + disabledAttr + '>' +
        '<span class="w4-switch-row__label">' +
        '<span>' + esc(label) + '</span>' +
        (sublabel ? '<span class="w4-switch-row__sub">' + esc(sublabel) + '</span>' : '') +
        '</span>' +
        '<span class="w4-switch-pill" aria-hidden="true">' + (checked ? 'AAN' : 'UIT') + '</span>' +
        '</button>'
      );
    }

    function buildMiniScreenSvg(locked, privacyPct, cleanDeskDone, requireCleanDesk) {
      var veilOpacity = (Math.max(0, Math.min(100, privacyPct)) / 100 * 0.88).toFixed(2);
      var noteSvg = requireCleanDesk && !cleanDeskDone
        ? '<rect x="242" y="24" width="66" height="44" rx="3" fill="#FEF3C7" stroke="#B45309" stroke-width="1.5"/>' +
          '<text x="275" y="42" text-anchor="middle" fill="#92400E" font-family="monospace" font-size="8" font-weight="700">NOTITIE</text>' +
          '<text x="275" y="56" text-anchor="middle" fill="#92400E" font-family="monospace" font-size="7.5">Welk0m!</text>'
        : '';
      var pillBg = privacyPct >= 75 ? '#0F2D1E' : '#FEE2E2';
      var pillFg = privacyPct >= 75 ? '#6EE7B7' : '#991B1B';
      var lockOverlay = locked
        ? '<rect x="18" y="16" width="212" height="106" rx="4" fill="#0F2D1E" opacity="0.92"/>' +
          '<text x="124" y="64" text-anchor="middle" fill="#6EE7B7" font-family="system-ui, sans-serif" font-size="13" font-weight="700">VERGRENDELD (Win+L)</text>' +
          '<text x="124" y="84" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-size="10">Privacyfilter: ' + privacyPct + '%</text>'
        : '<rect x="18" y="16" width="212" height="106" rx="4" fill="#1B1918" opacity="' + veilOpacity + '"/>' +
          '<rect x="24" y="98" width="200" height="20" rx="5" fill="' + pillBg + '"/>' +
          '<text x="124" y="111.5" text-anchor="middle" fill="' + pillFg + '" font-family="monospace" font-size="9.5" font-weight="700">Zichtbaar van zijkant: ' + (100 - privacyPct) + '%</text>';

      return (
        '<svg viewBox="0 0 320 144" width="320" height="144" role="img" aria-label="Voorbeeld schermvergrendeling en privacyfilter">' +
        '<rect x="8" y="6" width="232" height="126" rx="8" fill="#1B1918"/>' +
        '<rect x="18" y="16" width="212" height="106" rx="4" fill="#FFFFFF"/>' +
        '<rect x="28" y="28" width="120" height="12" rx="2" fill="#DCE2EA"/>' +
        '<rect x="28" y="48" width="176" height="10" rx="2" fill="#FEE2E2"/>' +
        '<rect x="28" y="66" width="150" height="10" rx="2" fill="#EAECEF"/>' +
        '<rect x="28" y="84" width="130" height="10" rx="2" fill="#EAECEF"/>' +
        lockOverlay +
        noteSvg +
        '</svg>'
      );
    }

    function buildMiniUsbSvg(usbLabel, inQuarantine, handedIn) {
      var usbX = inQuarantine ? 186 : 36;
      var statusBadge = handedIn
        ? '<text x="234" y="102" text-anchor="middle" fill="#116631" font-family="system-ui, sans-serif" font-size="10.5" font-weight="700">AFGEGEVEN BIJ ICT ✓</text>'
        : (inQuarantine
          ? '<text x="234" y="102" text-anchor="middle" fill="#1E40AF" font-family="system-ui, sans-serif" font-size="10.5" font-weight="700">IN QUARANTAINE</text>'
          : '<text x="74" y="102" text-anchor="middle" fill="#991B1B" font-family="system-ui, sans-serif" font-size="10.5" font-weight="700">ONBEKENDE USB</text>');
      return (
        '<svg viewBox="0 0 320 116" width="320" height="116" role="img" aria-label="Gevonden USB-stick en quarantainebak">' +
        '<rect x="160" y="14" width="146" height="72" rx="8" fill="' + (handedIn ? '#DCFCE7' : '#EFF6FF') + '" stroke="' + (handedIn ? '#15803D' : '#1D4ED8') + '" stroke-width="2" stroke-dasharray="5 3"/>' +
        '<text x="233" y="32" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="10" font-weight="700">QUARANTAINE-BAK</text>' +
        '<rect x="' + usbX + '" y="46" width="76" height="28" rx="4" fill="#C8102E"/>' +
        '<rect x="' + (usbX + 76) + '" y="52" width="18" height="16" rx="2" fill="#B8C3D1"/>' +
        '<text x="' + (usbX + 38) + '" y="64" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-size="8.5" font-weight="700">' + esc((usbLabel || 'USB').slice(0, 11)) + '</text>' +
        statusBadge +
        '</svg>'
      );
    }

    function buildMiniBackupSvg(three, two, offline) {
      return (
        '<svg viewBox="0 0 320 116" width="320" height="116" role="img" aria-label="3-2-1 offline back-up schema">' +
        '<rect x="12" y="20" width="82" height="62" rx="6" fill="' + (three ? '#DCFCE7' : '#FEE2E2') + '" stroke="' + (three ? '#15803D' : '#B91C1C') + '" stroke-width="2"/>' +
        '<text x="53" y="46" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="11" font-weight="700">3 Kopieën</text>' +
        '<text x="53" y="64" text-anchor="middle" fill="#4A5A6B" font-family="monospace" font-size="9.5">' + (three ? 'OK ✓' : 'ONTBREEKT') + '</text>' +
        '<rect x="118" y="20" width="84" height="62" rx="6" fill="' + (two ? '#DCFCE7' : '#FEE2E2') + '" stroke="' + (two ? '#15803D' : '#B91C1C') + '" stroke-width="2"/>' +
        '<text x="160" y="46" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="11" font-weight="700">2 Media</text>' +
        '<text x="160" y="64" text-anchor="middle" fill="#4A5A6B" font-family="monospace" font-size="9.5">' + (two ? 'OK ✓' : '1 DRAGER') + '</text>' +
        '<line x1="202" y1="51" x2="226" y2="51" stroke="' + (offline ? '#15803D' : '#B91C1C') + '" stroke-width="3" ' + (offline ? 'stroke-dasharray="4 4"' : '') + '/>' +
        '<rect x="226" y="20" width="82" height="62" rx="6" fill="' + (offline ? '#DBEAFE' : '#FEE2E2') + '" stroke="' + (offline ? '#1D4ED8' : '#B91C1C') + '" stroke-width="2"/>' +
        '<text x="267" y="46" text-anchor="middle" fill="#1B1918" font-family="system-ui, sans-serif" font-size="11" font-weight="700">1 Offline</text>' +
        '<text x="267" y="64" text-anchor="middle" fill="' + (offline ? '#1E40AF' : '#991B1B') + '" font-family="monospace" font-size="9.5">' + (offline ? 'AIR-GAP ✓' : 'ONLINE!') + '</text>' +
        '<text x="160" y="102" text-anchor="middle" fill="#4A5A6B" font-family="system-ui, sans-serif" font-size="10">' +
        (offline ? 'Offline kopie is onbereikbaar voor ransomware' : 'Waarschuwing: online back-up wordt mee versleuteld') +
        '</text>' +
        '</svg>'
      );
    }

    function renderHintBlock(task, isVisible, isPhaseB, isDisabled) {
      if (!scaffolding.hintsEnabled || !scaffolding.maxHints || !task || !task.hint) {
        return '';
      }
      var remaining = Math.max(0, scaffolding.maxHints - state.hintsUsed);
      var btnAttr = isPhaseB ? 'data-btn-hint="phaseB"' : 'data-btn-hint="' + esc(task.id) + '"';
      var disabledAttr = isDisabled ? ' disabled' : '';
      var hintBtnLabel = isVisible
        ? (isN1 ? 'Verberg tip' : 'Verberg hint')
        : (isN1
          ? 'Tip nodig?'
          : 'Hint (' + (scaffolding.maxHints > 20 ? 'vrij' : remaining + ' over') + ')');
      return (
        '<div>' +
        '<button type="button" class="btn btn-info" ' + btnAttr + disabledAttr + '>' +
        iconHtml('info', 18) + '<span>' + esc(hintBtnLabel) + '</span>' +
        '</button>' +
        (isVisible ? '<div class="w4-hint-box" style="margin-top:8px;">' + esc(task.hint) + '</div>' : '') +
        '</div>'
      );
    }

    function renderPhaseAWorkbench(task) {
      if (!task) {
        return '';
      }
      var wbState = state.phaseA[task.id] || {};
      var isFixed = state.completedTasks.has(task.id);
      var isImmutable = isFixed || state.gameFinished;
      var wbDisabledAttr = isImmutable ? ' disabled' : '';
      var applyTaskAttr = ' data-wb-apply-task="' + esc(task.id) + '"';
      var statusPill = isFixed
        ? '<span class="w4-status-pill w4-status-pill--fixed">' + iconHtml('check', 14) + ' Veilig</span>'
        : '<span class="w4-status-pill w4-status-pill--risk">' + iconHtml('warning', 14) + ' Actie nodig</span>';

      var bodyHtml = '';

      if (task.workbench === 'wifi_panel') {
        var safeActive = wbState.rogueOff && wbState.selectedOption !== 'free' && (!task.requireVpn || wbState.vpnOn);
        var currentOpt = (task.options || []).find(function (o) { return o.id === wbState.selectedOption; });
        var currentName = wbState.rogueOff && wbState.selectedOption === 'free'
          ? 'Geen netwerk gekozen'
          : (currentOpt ? currentOpt.label : task.rogueSsid);

        bodyHtml =
          '<div class="w4-wifi-banner" data-wifi-safe="' + (safeActive ? 'true' : 'false') + '">' +
          '<span>' + iconHtml('wifi', 16) + ' ' + esc(currentName) + '</span>' +
          '<span class="w4-wifi-banner__state">' + (safeActive ? 'VERSLEUTELD ✓' : 'ONVERSLEUTELD') + '</span>' +
          '</div>' +
          '<div class="w4-switch-list">' +
          buildSwitchRowHtml(
            'rogue_off',
            'Verbreek ' + (task.rogueSsid || 'openbare wifi'),
            isN1 ? 'Zet open wifi uit.' : 'Voorkomt meeluisteren via onbeveiligd gastnetwerk.',
            wbState.rogueOff,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          (task.requireVpn
            ? buildSwitchRowHtml(
                'vpn_on',
                'Bedrijfs-VPN inschakelen',
                'Versleutelt al het stage- en werkverkeer (end-to-end).',
                wbState.vpnOn,
                false,
                'data-wb-toggle',
                isImmutable
              )
            : '') +
          '</div>' +
          '<div class="w4-wifi-list">' +
          (task.options || []).map(function (opt) {
            var pressed = wbState.selectedOption === opt.id && (!wbState.rogueOff || opt.safe);
            return (
              '<button type="button" class="w4-wifi-option" data-wb-action="select-wifi-' + esc(opt.id) + '" ' +
              'data-wifi-unsafe="' + (opt.safe ? 'false' : 'true') + '" aria-pressed="' + (pressed ? 'true' : 'false') + '"' + wbDisabledAttr + '>' +
              '<span>' + esc(opt.label) + '</span>' +
              '<span class="w4-status-pill ' + (opt.safe ? 'w4-status-pill--info' : 'w4-status-pill--risk') + '">' +
              (opt.safe ? 'Veilig' : 'Open') + '</span>' +
              '</button>'
            );
          }).join('') +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-wb-apply="true"' + applyTaskAttr + wbDisabledAttr + '>' +
          iconHtml('check', 18) + '<span>' + (isN1 ? 'Verbinding opslaan' : 'Verbinding bevestigen') + '</span>' +
          '</button>' +
          '</div>';
      } else if (task.workbench === 'patch_panel') {
        bodyHtml =
          '<div class="w4-patch-list">' +
          (task.devices || []).map(function (dev) {
            var done = Boolean(wbState.patched && wbState.patched[dev.id]);
            return (
              '<div class="w4-patch-row" data-patched="' + (done ? 'true' : 'false') + '">' +
              '<div class="w4-patch-row__top">' +
              '<div><strong>' + esc(dev.label) + '</strong><div class="w4-switch-row__sub">' + esc(dev.detail) + '</div></div>' +
              '<button type="button" class="btn ' + (done ? 'btn-success' : 'btn-primary') + '" data-wb-action="patch-' + esc(dev.id) + '"' + wbDisabledAttr + '>' +
              iconHtml(done ? 'check' : 'shield', 18) + '<span>' + (done ? 'Bijgewerkt ✓' : 'Installeer update') + '</span>' +
              '</button>' +
              '</div>' +
              '<div class="w4-patch-bar" aria-hidden="true"><div class="w4-patch-bar__fill"></div></div>' +
              '</div>'
            );
          }).join('') +
          '</div>' +
          (task.requireSmbDisable
            ? '<div class="w4-switch-list">' +
              buildSwitchRowHtml(
                'smb_off',
                'SMBv1 uitschakelen (MS17-010)',
                'Blokkeert het WannaCry / NotPetya worm-aanvalspad.',
                wbState.smbDisabled,
                false,
                'data-wb-toggle',
                isImmutable
              ) +
              '</div>'
            : '') +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-wb-apply="true"' + applyTaskAttr + wbDisabledAttr + '>' +
          iconHtml('check', 18) + '<span>' + (isN1 ? 'Updates opslaan' : 'Updates bevestigen') + '</span>' +
          '</button>' +
          '<button type="button" class="btn btn-secondary" data-wb-action="defer"' + wbDisabledAttr + '>' +
          iconHtml('warning', 18) + '<span>Later herinneren</span>' +
          '</button>' +
          '</div>';
      } else if (task.workbench === 'usb_tray') {
        bodyHtml =
          '<div class="w4-mini-visual">' +
          buildMiniUsbSvg(task.usbLabel, wbState.inQuarantine, wbState.handedIn) +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn ' + (wbState.inQuarantine ? 'btn-success' : 'btn-primary') + '" data-wb-action="quarantine"' + wbDisabledAttr + '>' +
          iconHtml('shield', 18) + '<span>' + (wbState.inQuarantine ? '1. In quarantaine ✓' : '1. Plaats in quarantaine-bak') + '</span>' +
          '</button>' +
          '<button type="button" class="btn ' + (wbState.handedIn ? 'btn-success' : 'btn-dark') + '" data-wb-action="hand-in"' + wbDisabledAttr + '>' +
          iconHtml('check', 18) + '<span>' + (isN1 ? '2. Geef af bij ICT' : '2. Afgeven bij balie / ICT-helpdesk') + '</span>' +
          '</button>' +
          '<button type="button" class="btn btn-danger" data-wb-action="plug-in"' + wbDisabledAttr + '>' +
          iconHtml('danger', 18) + '<span>' + (isN1 ? 'In laptop steken' : 'Even testen op pc') + '</span>' +
          '</button>' +
          '</div>';
      } else if (task.workbench === 'screen_privacy_panel') {
        bodyHtml =
          '<div class="w4-mini-visual">' +
          buildMiniScreenSvg(wbState.screenLocked, wbState.privacyPct, wbState.cleanDesk, task.requireCleanDesk) +
          '</div>' +
          '<div class="w4-switch-list">' +
          buildSwitchRowHtml(
            'screen_lock',
            'Scherm vergrendelen (Win+L)',
            isN1 ? 'Sluit je scherm af.' : 'Vergrendelt automatisch bij weglopen.',
            wbState.screenLocked,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          (task.requireNoSavePassword
            ? buildSwitchRowHtml(
                'no_save_pw',
                'Wachtwoord niet opslaan op gedeelde pc',
                isN1 ? 'Klik op Nee bij opslaan.' : 'HALT-regel voor school- en stagecomputers.',
                wbState.noSavePw,
                false,
                'data-wb-toggle',
                isImmutable
              )
            : '') +
          (task.requireCleanDesk
            ? buildSwitchRowHtml(
                'clean_desk',
                'Wachtwoordnotitie & printjes vernietigen',
                'Clean Desk: laat geen inloggegevens of klantdata achter.',
                wbState.cleanDesk,
                false,
                'data-wb-toggle',
                isImmutable
              )
            : '') +
          '</div>' +
          '<div class="w4-slider-block">' +
          '<div class="w4-slider-head">' +
          '<label for="w4-privacy-slider">Privacyfilter (screenprotector)</label>' +
          '<span>' + wbState.privacyPct + '%</span>' +
          '</div>' +
          '<input id="w4-privacy-slider" type="range" class="w4-range" min="0" max="100" step="25" value="' + wbState.privacyPct + '" data-wb-slider="privacy" aria-label="Sterkte privacyfilter in procenten"' + wbDisabledAttr + '>' +
          '<div class="w4-quick-steps">' +
          '<button type="button" class="btn btn-secondary" data-wb-action="privacy-0"' + wbDisabledAttr + '>0%</button>' +
          '<button type="button" class="btn btn-secondary" data-wb-action="privacy-50"' + wbDisabledAttr + '>50%</button>' +
          '<button type="button" class="btn btn-secondary" data-wb-action="privacy-100"' + wbDisabledAttr + '>100%</button>' +
          '</div>' +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-wb-apply="true"' + applyTaskAttr + wbDisabledAttr + '>' +
          iconHtml('lock', 18) + '<span>' + (isN1 ? 'Scherm opslaan' : 'Werkplek bevestigen') + '</span>' +
          '</button>' +
          '<button type="button" class="btn btn-secondary" data-wb-action="leave-open"' + wbDisabledAttr + '>' +
          iconHtml('unlock', 18) + '<span>Scherm open laten</span>' +
          '</button>' +
          '</div>';
      } else if (task.workbench === 'byod_policy_panel') {
        bodyHtml =
          '<div class="w4-callout-stat">' +
          '<strong>Alert Online BYOD:</strong> Slechts <strong>1 op de 4 werkgevers</strong> heeft een duidelijk BYOD-beleid. Zonder scheiding lekt een verloren telefoon in de trein direct klantdata.' +
          '</div>' +
          '<div class="w4-switch-list">' +
          buildSwitchRowHtml(
            'work_profile',
            'Werkprofiel scheiden van privé',
            'Houdt zakelijke apps en data in een beveiligde container.',
            wbState.workProfile,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          buildSwitchRowHtml(
            'auto_updates',
            'Automatische updates & sterke pincode',
            'Voorkomt dat een niet-bijgewerkt privétoestel ransomware binnenbrengt.',
            wbState.autoUpdates,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          buildSwitchRowHtml(
            'remote_wipe',
            'Remote wipe & 1-min schermvergrendeling',
            'Maakt wissen op afstand mogelijk bij verlies in de trein of op vakantie.',
            wbState.remoteWipe,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          buildSwitchRowHtml(
            'private_cloud_sync',
            'Klantdata naar privé-cloud synchroniseren',
            'RISICO: zet deze schakelaar UIT om datalekken te voorkomen!',
            wbState.privateCloudSync,
            true,
            'data-wb-toggle',
            isImmutable
          ) +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-wb-apply="true"' + applyTaskAttr + wbDisabledAttr + '>' +
          iconHtml('shield', 18) + '<span>BYOD-beleid toepassen</span>' +
          '</button>' +
          '</div>';
      } else if (task.workbench === 'backup_321_panel') {
        bodyHtml =
          '<div class="w4-mini-visual">' +
          buildMiniBackupSvg(wbState.threeCopies, wbState.twoMedia, wbState.oneOffline) +
          '</div>' +
          '<div class="w4-switch-list">' +
          buildSwitchRowHtml(
            'three_copies',
            '3 kopieën van belangrijke data',
            'Origineel plus twee volwaardige reservekopieën.',
            wbState.threeCopies,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          buildSwitchRowHtml(
            'two_media',
            '2 verschillende opslagmedia',
            'Bijvoorbeeld lokale server én aparte externe schijf/kluis.',
            wbState.twoMedia,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          buildSwitchRowHtml(
            'one_offline',
            '1 kopie fysiek offline loskoppelen (air-gap)',
            'Onbereikbaar voor ransomware (voorkomt Hof van Twente 2020).',
            wbState.oneOffline,
            false,
            'data-wb-toggle',
            isImmutable
          ) +
          (task.requireFirmwarePatch
            ? buildSwitchRowHtml(
                'firmware_patch',
                'Wifi-router & slimme deurbel updaten',
                'Dicht bekende IoT-lekken in het kantoornetwerk.',
                wbState.firmwarePatched,
                false,
                'data-wb-toggle',
                isImmutable
              )
            : '') +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-wb-apply="true"' + applyTaskAttr + wbDisabledAttr + '>' +
          iconHtml('lock', 18) + '<span>3-2-1 Back-up verzegelen</span>' +
          '</button>' +
          '<button type="button" class="btn btn-danger" data-wb-action="keep-online"' + wbDisabledAttr + '>' +
          iconHtml('warning', 18) + '<span>Altijd online laten hangen</span>' +
          '</button>' +
          '</div>';
      }

      return (
        '<div class="w4-workbench" data-w4-workbench="true" data-workbench-type="' + esc(task.workbench) + '" data-workbench-fixed="' + (isFixed ? 'true' : 'false') + '">' +
        '<div class="w4-wb-header">' +
        '<h3>' + esc(task.label) + '</h3>' +
        statusPill +
        '</div>' +
        '<p class="w4-wb-prompt">' + esc(task.prompt) + '</p>' +
        renderHintBlock(task, Boolean(wbState.hintVisible), false, isImmutable) +
        bodyHtml +
        '</div>'
      );
    }

    function renderPhaseA() {
      var sceneName = scaffolding.floorplanScene || 'office';
      var svgMarkup = core.SVGScenes && typeof core.SVGScenes.buildWorkplaceFrameSVG === 'function'
        ? core.SVGScenes.buildWorkplaceFrameSVG({ scene: sceneName, hotspots: [] })
        : '';

      var pinsHtml = phaseATasks.map(function (t, idx) {
        var fixed = state.completedTasks.has(t.id);
        var selected = state.selectedHotspotId === t.id;
        var leftPct = ((t.x / 800) * 100).toFixed(2);
        var topPct = ((t.y / 460) * 100).toFixed(2);
        var statusStr = fixed ? 'fixed' : 'risk';
        var ariaStatus = fixed ? 'Veilig opgelost' : 'Risico — actie nodig';
        return (
          '<button type="button" class="w4-hotspot-pin" ' +
          'style="left:' + leftPct + '%;top:' + topPct + '%;" ' +
          'data-hotspot="' + esc(t.id) + '" ' +
          'data-hotspot-id="' + esc(t.id) + '" ' +
          'data-hotspot-status="' + statusStr + '" ' +
          'aria-pressed="' + (selected ? 'true' : 'false') + '" ' +
          'aria-label="' + esc((idx + 1) + '. ' + t.label + ' — ' + ariaStatus) + '">' +
          (fixed ? iconHtml('check', 20) : '<span>' + (idx + 1) + '</span>') +
          '</button>'
        );
      }).join('');

      var stripHtml = phaseATasks.map(function (t, idx) {
        var fixed = state.completedTasks.has(t.id);
        var selected = state.selectedHotspotId === t.id;
        var statusStr = fixed ? 'fixed' : 'risk';
        return (
          '<button type="button" class="w4-strip-btn" ' +
          'data-hotspot-list-btn="' + esc(t.id) + '" ' +
          'data-hotspot-status="' + statusStr + '" ' +
          'aria-pressed="' + (selected ? 'true' : 'false') + '">' +
          '<span class="w4-strip-btn__main">' +
          '<span class="w4-strip-btn__num">' + (fixed ? '✓' : (idx + 1)) + '</span>' +
          '<span>' + esc(t.shortLabel || t.label) + '</span>' +
          '</span>' +
          '<span class="w4-status-pill ' + (fixed ? 'w4-status-pill--fixed' : 'w4-status-pill--risk') + '">' +
          (fixed ? 'Veilig' : 'Risico') +
          '</span>' +
          '</button>'
        );
      }).join('');

      var phaseADoneCount = phaseATasks.filter(function (t) { return state.completedTasks.has(t.id); }).length;
      var allPhaseADone = phaseADoneCount === phaseATasks.length && phaseATasks.length > 0;
      var phaseACompleteHtml = allPhaseADone
        ? '<div class="w4-phase-complete-banner">' +
          '<div class="w4-phase-complete-banner__text">' +
          '<strong>' + (isN1 ? 'Fase 1 is klaar!' : 'Alle controlepunten in Fase 1 zijn beveiligd!') + '</strong>' +
          '<span>' + (isN1 ? 'Start nu de live ransomware-oefening.' : 'Ga door naar Fase 2: Live Ransomware-Netwerk Crisis.') + '</span>' +
          '</div>' +
          '<button type="button" class="btn btn-primary" data-btn-start-phase-b="true">' +
          iconHtml('network', 18) + '<span>' + (isN1 ? 'Start Fase 2 →' : 'Start Fase 2: Live Ransomware-Crisis →') + '</span>' +
          '</button>' +
          '</div>'
        : '';

      var selectedTask = taskById[state.selectedHotspotId] || phaseATasks[0];

      return (
        '<div class="scene-workspace">' +
        '<div class="scene-stage">' +
        '<div class="w4-floorplan-card">' +
        '<div class="w4-card-head">' +
        '<h2>' + esc(scaffolding.phaseATitle || 'Fase 1: Interactieve Werkplek-Scan') + '</h2>' +
        '<span class="w4-status-pill ' + (allPhaseADone ? 'w4-status-pill--fixed' : 'w4-status-pill--info') + '">' +
        phaseADoneCount + ' / ' + phaseATasks.length + ' veilig' +
        '</span>' +
        '</div>' +
        '<p class="w4-card-subtitle">' +
        (isN1
          ? 'Klik op een nummer op de plaat. Maak alle punten veilig.'
          : 'Klik of tik op een controlepunt op de plattegrond (of in de knoppenbalk eronder) en voer de beveiligingsactie uit.') +
        '</p>' +
        '<div class="w4-floorplan-wrap" data-w4-floorplan="true">' +
        svgMarkup +
        '<div class="w4-pin-layer">' + pinsHtml + '</div>' +
        '</div>' +
        '<div class="w4-hotspot-strip" role="group" aria-label="Overzicht controlepunten werkplek">' +
        stripHtml +
        '</div>' +
        '</div>' +
        phaseACompleteHtml +
        '</div>' +
        '<div class="scene-panel">' +
        renderPhaseAWorkbench(selectedTask) +
        '</div>' +
        '</div>'
      );
    }

    /* ======================================================================
       Phase B — Crisis Desk Station Renderers & Synchronized Node/Link Controls
       ====================================================================== */
    function captureFocusSelector(containerEl) {
      var active = document.activeElement;
      if (!containerEl || !active || !containerEl.contains(active)) {
        return null;
      }
      var attrs = [
        'data-wb-toggle',
        'data-wb-action',
        'data-wb-slider',
        'data-hotspot-id',
        'data-hotspot-list-btn',
        'data-phase-tab',
        'data-btn-hint',
        'data-node-id',
        'data-link-id',
        'data-crisis-toggle'
      ];
      for (var i = 0; i < attrs.length; i++) {
        var attr = attrs[i];
        if (active.hasAttribute(attr)) {
          return {
            selector: '[' + attr + '="' + cssAttrVal(active.getAttribute(attr)) + '"]',
            kind: attr
          };
        }
      }
      if (active.hasAttribute('data-crisis-action')) {
        var act = active.getAttribute('data-crisis-action');
        var tid = active.getAttribute('data-task-id');
        var sel = '[data-crisis-action="' + cssAttrVal(act) + '"]' +
          (tid ? '[data-task-id="' + cssAttrVal(tid) + '"]' : '');
        return { selector: sel, kind: 'data-crisis-action' };
      }
      if (active.hasAttribute('data-wb-apply')) {
        return { selector: '[data-wb-apply]', kind: 'data-wb-apply' };
      }
      if (active.hasAttribute('data-btn-start-phase-b')) {
        return { selector: '[data-btn-start-phase-b]', kind: 'data-btn-start-phase-b' };
      }
      if (active.hasAttribute('data-btn-step-mode')) {
        return { selector: '[data-btn-step-mode]', kind: 'data-btn-step-mode' };
      }
      if (active.hasAttribute('data-btn-next-tick')) {
        return { selector: '[data-btn-next-tick]', kind: 'data-btn-next-tick' };
      }
      return null;
    }

    function focusElementSafe(el) {
      if (!el || el.disabled || typeof el.focus !== 'function') {
        return false;
      }
      try {
        el.focus({ preventScroll: true });
      } catch (_err) {
        el.focus();
      }
      return true;
    }

    function restoreFocusSelector(containerEl, focusInfo, preferredFallbackSelector) {
      if (!containerEl || !focusInfo) {
        return;
      }
      if (preferredFallbackSelector) {
        var preferred = containerEl.querySelector(preferredFallbackSelector);
        if (focusElementSafe(preferred)) {
          return;
        }
      }
      if (focusInfo.selector) {
        var exact = containerEl.querySelector(focusInfo.selector);
        if (focusElementSafe(exact)) {
          return;
        }
      }
      var fallbacks = [];
      if (focusInfo.kind === 'data-btn-start-phase-b') {
        fallbacks.push('[data-phase-tab="B"]', '[data-node-id]:not([disabled])');
      } else if (
        focusInfo.kind === 'data-wb-apply' ||
        focusInfo.kind === 'data-wb-action' ||
        focusInfo.kind === 'data-wb-toggle' ||
        focusInfo.kind === 'data-wb-slider'
      ) {
        if (state.activePhase === 'A') {
          if (state.selectedHotspotId && !state.completedTasks.has(state.selectedHotspotId)) {
            fallbacks.push(
              '[data-hotspot-list-btn="' + cssAttrVal(state.selectedHotspotId) + '"]',
              '[data-w4-workbench] button:not([disabled]), [data-w4-workbench] input:not([disabled])'
            );
          }
          fallbacks.push(
            '[data-btn-start-phase-b]:not([disabled])',
            '[data-hotspot-list-btn="' + cssAttrVal(state.selectedHotspotId) + '"]',
            '[data-phase-tab="A"]'
          );
        } else {
          fallbacks.push('[data-phase-tab="B"]');
        }
      } else if (focusInfo.kind === 'data-crisis-action' || focusInfo.kind === 'data-crisis-toggle') {
        fallbacks.push(
          '[data-crisis-station][data-crisis-status="ready"] button:not([disabled])',
          '[data-phase-tab="B"]'
        );
      } else if (focusInfo.kind === 'data-btn-next-tick') {
        fallbacks.push(
          '[data-crisis-station][data-crisis-status="ready"] button:not([disabled])',
          '[data-btn-step-mode]:not([disabled])',
          '[data-phase-tab="B"]'
        );
      } else {
        fallbacks.push('[data-phase-tab="' + cssAttrVal(state.activePhase) + '"]');
      }

      for (var i = 0; i < fallbacks.length; i++) {
        var candidate = containerEl.querySelector(fallbacks[i]);
        if (focusElementSafe(candidate)) {
          return;
        }
      }
    }

    function buildNodeAndLinkControlsHtml() {
      var finishedDisabledAttr = state.gameFinished ? ' disabled' : '';
      var nodesHtml = state.phaseB.nodes.map(function (n) {
        var statusLabel = n.status === 'infected'
          ? 'BESMET — klik om te isoleren'
          : (n.status === 'at_risk'
            ? 'RISICO — kabel verbreken'
            : (n.status === 'isolated'
              ? 'GEÏSOLEERD ✓'
              : (n.status === 'restored'
                ? 'HERSTELD ✓'
                : (n.status === 'offline_vault' ? 'OFFLINE KLUIS' : 'ONLINE'))));
        var pressed = n.status === 'isolated' || n.status === 'restored';
        return (
          '<button type="button" class="w4-net-btn" ' +
          'data-node="' + esc(n.id) + '" ' +
          'data-node-id="' + esc(n.id) + '" ' +
          'data-node-status="' + esc(n.status) + '" ' +
          'aria-pressed="' + (pressed ? 'true' : 'false') + '"' + finishedDisabledAttr + '>' +
          '<span>' + esc(n.label) + '</span>' +
          '<span class="w4-net-btn__state">' + esc(statusLabel) + '</span>' +
          '</button>'
        );
      }).join('');

      var linksHtml = state.phaseB.links.map(function (l) {
        var stateLabel = l.cut
          ? (l.isVlanTrunk ? 'VLAN DICHT ✓' : 'KABEL LOS ✓')
          : (l.isVlanTrunk ? 'VLAN TRUNK OPEN — sluit!' : 'Actieve kabel — trek los');
        return (
          '<button type="button" class="w4-net-btn" ' +
          'data-link-id="' + esc(l.id) + '" ' +
          'data-link-cut="' + (l.cut ? 'true' : 'false') + '" ' +
          'data-vlan-trunk="' + (l.isVlanTrunk ? 'true' : 'false') + '" ' +
          'aria-pressed="' + (l.cut ? 'true' : 'false') + '"' + finishedDisabledAttr + '>' +
          '<span>' + esc(l.label) + '</span>' +
          '<span class="w4-net-btn__state">' + esc(stateLabel) + '</span>' +
          '</button>'
        );
      }).join('');

      return (
        '<h3 class="w4-net-controls__heading">' +
        (isN1 ? 'Apparaten loskoppelen (toetsenbord & tik):' : 'Apparaten / Nodes (gesynchroniseerd met kaart):') +
        '</h3>' +
        '<div class="w4-control-grid">' + nodesHtml + '</div>' +
        '<h3 class="w4-net-controls__heading">' +
        (cfg.level === 4 ? 'Netwerkkabels & VLAN-Trunk Firewall-Gates:' : (isN1 ? 'Kabels lostrekken:' : 'Netwerkkabels verbreken:')) +
        '</h3>' +
        '<div class="w4-control-grid">' + linksHtml + '</div>'
      );
    }

    function renderPhaseBControlsAndBadge() {
      var controlsHost = stageEl.querySelector('[data-w4-net-controls]');
      if (controlsHost) {
        var prevControlsFocus = captureFocusSelector(controlsHost);
        controlsHost.innerHTML = buildNodeAndLinkControlsHtml();
        restoreFocusSelector(controlsHost, prevControlsFocus);
      }
      var badge = stageEl.querySelector('[data-w4-containment-status]');
      if (badge) {
        var contained = state.phaseB.outbreakContained;
        badge.setAttribute('data-contained', contained ? 'true' : 'false');
        badge.innerHTML = contained
          ? iconHtml('check', 16) + '<span>Uitbraak gestopt ✓</span>'
          : iconHtml('alert', 16) + '<span>Uitbraak actief!</span>';
      }
    }

    function renderCrisisStation(task) {
      var done = state.completedTasks.has(task.id);
      var status = done ? 'done' : (state.phaseB.outbreakContained ? 'ready' : 'locked');
      var isLockedOrDone = status === 'locked' || status === 'done' || state.gameFinished;
      var disabledAttr = isLockedOrDone ? ' disabled' : '';
      var pillHtml = status === 'done'
        ? '<span class="w4-status-pill w4-status-pill--fixed">' + iconHtml('check', 14) + ' Afgerond</span>'
        : (status === 'ready'
          ? '<span class="w4-status-pill w4-status-pill--risk">' + iconHtml('alert', 14) + ' Actie nodig</span>'
          : '<span class="w4-status-pill w4-status-pill--warn">' + iconHtml('lock', 14) + ' Eerst uitbraak stoppen</span>');

      var toggles = state.phaseB.crisisToggles;
      var body = '';

      if (task.kind === 'evidence_screenshot') {
        body =
          '<div class="w4-ransom-mock">' +
          '<span class="w4-ransom-mock__title">UW BESTANDEN ZIJN VERSLEUTELD (.locked)</span>' +
          '<span>Kenmerk: ' + esc(task.ransomId || 'HIVE-4092-NL') + '</span>' +
          '</div>' +
          (state.phaseB.evidenceCaptured
            ? '<div class="w4-evidence-saved">' + iconHtml('check', 16) + '<span>Bewijsfoto opgeslagen — ID: ' + esc(task.ransomId || 'HIVE-4092-NL') + '</span></div>'
            : '') +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-crisis-action="take-screenshot" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('eye', 18) + '<span>Bewijsfoto maken (Screenshot)</span>' +
          '</button>' +
          '<button type="button" class="btn btn-danger" data-crisis-action="reboot-pc" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('warning', 18) + '<span>Computer herstarten</span>' +
          '</button>' +
          '</div>';
      } else if (task.kind === 'refuse_ransom') {
        body =
          '<div class="w4-ransom-mock">' +
          '<span class="w4-ransom-mock__title">LOSGELDEIS: ' + esc(task.demandAmount || '2,5 BTC') + '</span>' +
          '<span>Betaal binnen 24 uur of uw bestanden blijven vergrendeld.</span>' +
          '</div>' +
          (state.phaseB.ransomRefused
            ? '<div class="w4-report-summary"><strong>Meldingsketen actief:</strong> ICT-helpdesk / school-ICT · Spoed: <code>112</code> · Politie: <code>0900-8844</code> · Fraudehelpdesk: <code>088-786 73 72</code></div>'
            : '') +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-crisis-action="refuse-ransom" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('shield', 18) + '<span>' + (isN1 ? 'Weiger losgeld & meld' : 'Weiger losgeld & meld bij ICT/Politie') + '</span>' +
          '</button>' +
          '<button type="button" class="btn btn-danger" data-crisis-action="pay-ransom" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('danger', 18) + '<span>Losgeld betalen</span>' +
          '</button>' +
          '</div>';
      } else if (task.kind === 'out_of_band_comms') {
        body =
          '<div class="w4-switch-list">' +
          buildSwitchRowHtml(
            'signal_channel',
            'Signal / WhatsApp Crisiskanaal (Out-of-Band)',
            'Les uit TU Eindhoven (jan 2025): veilig communiceren nu Mail/ELO uit staat.',
            toggles.signal_channel,
            false,
            'data-crisis-toggle',
            isLockedOrDone
          ) +
          (task.includeCoachingToggle
            ? buildSwitchRowHtml(
                'non_shaming_coach',
                'Coach stagiair zonder schaamte (meldcultuur)',
                'DigComp CS4.1.11: steun de melder zodat incidenten sneller boven water komen.',
                toggles.non_shaming_coach,
                false,
                'data-crisis-toggle',
                isLockedOrDone
              )
            : '') +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-crisis-action="send-oob" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('phone', 18) + '<span>Verstuur crisisupdate (Out-of-Band)</span>' +
          '</button>' +
          '<button type="button" class="btn btn-secondary" data-crisis-action="use-email" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('mail', 18) + '<span>Werk-e-mail (OFFLINE)</span>' +
          '</button>' +
          '<button type="button" class="btn btn-secondary" data-crisis-action="use-elo" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('warning', 18) + '<span>ELO / Canvas (OFFLINE)</span>' +
          '</button>' +
          '</div>';
      } else if (task.kind === 'no_more_ransom') {
        body =
          '<div class="w4-report-summary">' +
          '<strong>Crypto Sheriff (<code>nomoreransom.org</code>):</strong> Kenmerk <code>' + esc(task.ransomId || 'HIVE-4092-NL') + '</code> gereed voor gratis officiële Politie/Europol check.' +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-crisis-action="check-nmr" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('search', 18) + '<span>Check bij No More Ransom</span>' +
          '</button>' +
          (task.includeRecoveryScamTrap
            ? '<button type="button" class="btn btn-danger" data-crisis-action="pay-recovery-scam" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
              iconHtml('danger', 18) + '<span>Betaal commercieel herstelbureau</span>' +
              '</button>'
            : '') +
          '</div>';
      } else if (task.kind === 'avg_ap_72h') {
        body =
          '<div class="w4-switch-list">' +
          buildSwitchRowHtml(
            'ap_personal_data',
            'Persoonsgegevens geblokkeerd of mogelijk gelekt',
            'Ook blokkade (beschikbaarheidsinbreuk) is een AVG-datalek (vgl. Clinical Diagnostics 2025 / KNVB 2023).',
            toggles.ap_personal_data,
            false,
            'data-crisis-toggle',
            isLockedOrDone
          ) +
          buildSwitchRowHtml(
            'ap_wait_week',
            'Wacht eerst 1 week met melden bij de AP',
            'ILLEGAAL: de AVG verplicht melding zonder onredelijke vertraging (≤72 uur)!',
            toggles.ap_wait_week,
            true,
            'data-crisis-toggle',
            isLockedOrDone
          ) +
          buildSwitchRowHtml(
            'ap_clock_72h',
            'Activeer 72-uurs AP-klok & waarschuw FG',
            'Voorlopige melding bij autoriteitpersoonsgegevens.nl binnen 72 uur.',
            toggles.ap_clock_72h,
            false,
            'data-crisis-toggle',
            isLockedOrDone
          ) +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-primary" data-crisis-action="submit-ap" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('shield', 18) + '<span>Verstuur voorlopige AP-melding (≤72u)</span>' +
          '</button>' +
          '</div>';
      } else if (task.kind === 'offline_backup_restore') {
        body =
          '<div class="w4-switch-list">' +
          (task.includeNoMoreRansomCheck
            ? buildSwitchRowHtml(
                'nmr_checked',
                'Check nomoreransom.org voor gratis hulp',
                'Officiële site van Politie en Europol.',
                toggles.nmr_checked,
                false,
                'data-crisis-toggle',
                isLockedOrDone
              )
            : '') +
          buildSwitchRowHtml(
            'seal_verified',
            isN1 ? 'Check offline 3-2-1 back-up (schoon)' : 'Controleer 3-2-1 offline zegel (air-gap kluis schoon)',
            isN1 ? 'De offline schijf heeft geen virus.' : 'Bevestig dat het systeem opgeschoond en gepatched is vóór herstel.',
            toggles.seal_verified,
            false,
            'data-crisis-toggle',
            isLockedOrDone
          ) +
          '</div>' +
          '<div class="w4-action-bar">' +
          '<button type="button" class="btn btn-success" data-crisis-action="restore-backup" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
          iconHtml('check', 18) + '<span>' + (isN1 ? 'Herstel offline back-up' : 'Herstel schone systemen vanaf back-up') + '</span>' +
          '</button>' +
          (task.includeDirtyRestoreTrap
            ? '<button type="button" class="btn btn-danger" data-crisis-action="dirty-restore" data-task-id="' + esc(task.id) + '"' + disabledAttr + '>' +
              iconHtml('danger', 18) + '<span>Herstel over besmette schijf</span>' +
              '</button>'
            : '') +
          '</div>';
      }

      return (
        '<article class="w4-station" data-crisis-station="' + esc(task.kind) + '" data-crisis-task-id="' + esc(task.id) + '" data-crisis-status="' + status + '">' +
        '<div class="w4-station__head">' +
        '<h3 class="w4-station__title">' + esc(task.label) + '</h3>' +
        pillHtml +
        '</div>' +
        '<p class="w4-wb-prompt">' + esc(task.prompt) + '</p>' +
        body +
        '</article>'
      );
    }

    function renderPhaseB() {
      var contained = state.phaseB.outbreakContained;
      var stepMode = state.phaseB.stepMode;
      var showNextTick = stepMode && !contained && !state.gameFinished;
      var finishedDisabledAttr = state.gameFinished ? ' disabled' : '';

      return (
        '<div class="scene-workspace">' +
        '<div class="scene-stage">' +
        '<div class="w4-canvas-card">' +
        '<div class="w4-canvas-toolbar">' +
        '<span class="w4-containment-badge" data-w4-containment-status="true" data-contained="' + (contained ? 'true' : 'false') + '">' +
        (contained
          ? iconHtml('check', 16) + '<span>Uitbraak gestopt ✓</span>'
          : iconHtml('alert', 16) + '<span>Uitbraak actief!</span>') +
        '</span>' +
        '<div class="w4-canvas-tools">' +
        '<button type="button" class="w4-btn-dark-surface" data-btn-step-mode="true" aria-pressed="' + (stepMode ? 'true' : 'false') + '"' + finishedDisabledAttr + '>' +
        '<span>' + (stepMode ? 'Stap-modus: AAN' : 'Stap-modus: UIT') + '</span>' +
        '</button>' +
        (showNextTick
          ? '<button type="button" class="w4-btn-tick" data-btn-next-tick="true">' +
            '<span>Volgende stap (simulatie-tik)</span>' +
            '</button>'
          : '') +
        '</div>' +
        '</div>' +
        '<p class="w4-canvas-prompt">' + esc(containmentTask ? containmentTask.prompt : '') + '</p>' +
        renderHintBlock(containmentTask, Boolean(state.phaseB.hintVisible), true, contained || state.gameFinished) +
        '<div class="w4-canvas-frame">' +
        '<canvas data-w4-network-canvas="true" width="' + LOGICAL_W + '" height="' + LOGICAL_H + '" role="img" aria-label="Interactieve ransomware netwerktopologie"></canvas>' +
        '</div>' +
        '<div class="w4-legend" aria-label="Legenda netwerkstatus">' +
        '<span class="w4-legend__item"><span class="w4-legend__swatch" style="background:#ED1A3B;"></span>Besmet</span>' +
        '<span class="w4-legend__item"><span class="w4-legend__swatch" style="background:#FCD34D;"></span>Risico</span>' +
        '<span class="w4-legend__item"><span class="w4-legend__swatch" style="background:#C9D1DA;"></span>Online</span>' +
        '<span class="w4-legend__item"><span class="w4-legend__swatch" style="background:#0D8A52;"></span>Geïsoleerd / Hersteld</span>' +
        '<span class="w4-legend__item"><span class="w4-legend__swatch" style="background:#93C5FD;"></span>Offline 3-2-1 kluis / VLAN</span>' +
        '</div>' +
        '</div>' +
        '<div class="w4-net-controls" data-w4-net-controls="true">' +
        buildNodeAndLinkControlsHtml() +
        '</div>' +
        '</div>' +
        '<div class="scene-panel">' +
        '<div class="w4-crisis-desk">' +
        crisisStations.map(renderCrisisStation).join('') +
        '</div>' +
        '</div>' +
        '</div>'
      );
    }

    function render(preferredFocusSelector) {
      var prevFocus = captureFocusSelector(stageEl);
      var phaseADone = phaseATasks.filter(function (t) { return state.completedTasks.has(t.id); }).length;
      var phaseBDone = phaseBTasks.filter(function (t) { return state.completedTasks.has(t.id); }).length;
      var aComplete = phaseADone === phaseATasks.length && phaseATasks.length > 0;
      var bComplete = phaseBDone === phaseBTasks.length && phaseBTasks.length > 0;

      stageEl.innerHTML =
        '<div class="w4-app">' +
        '<div class="w4-phase-bar" role="tablist" aria-label="Fasen van Week 4 praktijkgame">' +
        '<button type="button" role="tab" class="w4-phase-tab' + (state.activePhase === 'A' ? ' is-active' : '') + (aComplete ? ' is-complete' : '') + '" ' +
        'data-phase-tab="A" aria-selected="' + (state.activePhase === 'A' ? 'true' : 'false') + '">' +
        '<span class="w4-phase-tab__title">' + iconHtml('shield', 18) + '<span>' + esc(scaffolding.phaseATitle || 'Fase 1: Werkplek-Scan') + '</span></span>' +
        '<span class="w4-phase-tab__count">' + phaseADone + ' / ' + phaseATasks.length + '</span>' +
        '</button>' +
        '<button type="button" role="tab" class="w4-phase-tab' + (state.activePhase === 'B' ? ' is-active' : '') + (bComplete ? ' is-complete' : '') + '" ' +
        'data-phase-tab="B" aria-selected="' + (state.activePhase === 'B' ? 'true' : 'false') + '">' +
        '<span class="w4-phase-tab__title">' + iconHtml('network', 18) + '<span>' + esc(scaffolding.phaseBTitle || 'Fase 2: Ransomware-Crisis') + '</span></span>' +
        '<span class="w4-phase-tab__count">' + phaseBDone + ' / ' + phaseBTasks.length + '</span>' +
        '</button>' +
        '</div>' +
        (state.activePhase === 'A' ? renderPhaseA() : renderPhaseB()) +
        '</div>';

      if (state.activePhase === 'B') {
        runtime.canvasEl = stageEl.querySelector('canvas[data-w4-network-canvas]');
        if (runtime.canvasEl) {
          runtime.canvasEl.addEventListener('click', handleCanvasClick);
        }
        refreshRiskStates();
        drawNetworkCanvas();
        startSpreadLoopIfNeeded();
      } else {
        runtime.canvasEl = null;
        stopSpreadLoop();
      }

      restoreFocusSelector(stageEl, prevFocus, preferredFocusSelector);
    }

    /* ======================================================================
       Unified Event Delegation on [data-game-root]
       ====================================================================== */
    function getCrisisTaskIdForToggle(toggleKey, targetEl) {
      var stationEl = targetEl && targetEl.closest ? targetEl.closest('[data-crisis-station]') : null;
      if (stationEl) {
        var fromAttr = stationEl.getAttribute('data-crisis-task-id');
        if (fromAttr) {
          return fromAttr;
        }
      }
      var kindMap = {
        signal_channel: 'out_of_band_comms',
        non_shaming_coach: 'out_of_band_comms',
        ap_personal_data: 'avg_ap_72h',
        ap_wait_week: 'avg_ap_72h',
        ap_clock_72h: 'avg_ap_72h',
        nmr_checked: 'offline_backup_restore',
        seal_verified: 'offline_backup_restore'
      };
      var kind = kindMap[toggleKey];
      if (kind) {
        var match = crisisStations.find(function (s) { return s.kind === kind; });
        if (match) {
          return match.id;
        }
      }
      return null;
    }

    function handleStageClick(ev) {
      var target = ev.target && ev.target.closest ? ev.target.closest('button') : null;
      if (!target || target.disabled) {
        return;
      }

      // Phase switching (always allowed as read-only navigation)
      var phaseTab = target.getAttribute('data-phase-tab');
      if (phaseTab === 'A' || phaseTab === 'B') {
        if (state.activePhase !== phaseTab) {
          state.activePhase = phaseTab;
          core.SoundFX.play('click');
          if (phaseTab === 'B' && !state.phaseB.outbreakContained && !state.gameFinished) {
            core.HUD.setFeedback(
              'warning',
              isN1 ? 'Alarm! Gijzelvirus op Kassa 1!' : 'Live Ransomware-Uitbraak gestart!',
              isN1
                ? 'Klik op Kassa 1 of een kabel op de kaart.'
                : 'Isoleer besmette apparaten of verbreek kabels/VLAN-trunks voordat de ransomware zich verspreidt!',
              'Alert Online Stap 3'
            );
          }
          render('[data-phase-tab="' + phaseTab + '"]');
        }
        return;
      }

      if (target.hasAttribute('data-btn-start-phase-b')) {
        state.activePhase = 'B';
        if (!state.phaseB.outbreakContained && !state.gameFinished) {
          core.SoundFX.play('alert');
          core.HUD.setFeedback(
            'warning',
            isN1 ? 'Alarm! Gijzelvirus op Kassa 1!' : 'Fase 2: Live Ransomware-Uitbraak!',
            isN1
              ? 'Trek snel de kabel los op de kaart.'
              : 'Stop eerst de verspreiding op het netwerk voordat je bewijs vastlegt, meldt en herstelt.',
            'Alert Online Stap 3'
          );
        } else {
          core.SoundFX.play('click');
        }
        render('[data-phase-tab="B"]');
        return;
      }

      // Phase A hotspot pin or synchronized status strip button (read-only viewing allowed even post-completion)
      var hotspotId = target.getAttribute('data-hotspot-id') || target.getAttribute('data-hotspot-list-btn');
      if (hotspotId && taskById[hotspotId]) {
        state.lastAutoAdvanceTs = 0;
        state.selectedHotspotId = hotspotId;
        core.SoundFX.play('inspect');
        render();
        return;
      }

      // Strict post-completion immutability: block all score/state mutations once gameFinished === true
      if (state.gameFinished) {
        return;
      }

      // Unified Phase A auto-advance double-click guard: block Click 2 bleed across ALL workbench controls
      var wbAnyControl = ev.target && ev.target.closest
        ? ev.target.closest('[data-wb-toggle], [data-wb-action], [data-wb-apply], [data-btn-hint]')
        : null;
      if (
        wbAnyControl &&
        state.activePhase === 'A' &&
        ev.detail > 1 &&
        state.lastAutoAdvanceTs > 0 &&
        (Date.now() - state.lastAutoAdvanceTs) < 400
      ) {
        return;
      }

      // Hints (N1/N2 only)
      var hintTarget = target.getAttribute('data-btn-hint');
      if (hintTarget) {
        if (hintTarget === 'phaseB') {
          if (state.phaseB.outbreakContained) {
            return;
          }
          if (!state.phaseB.hintVisible) {
            if (state.hintsUsed >= (scaffolding.maxHints || 0)) {
              core.SoundFX.play('error');
              core.HUD.setFeedback('info', 'Geen hints meer over', 'Je hebt alle beschikbare hints voor dit niveau al gebruikt.');
              return;
            }
            state.hintsUsed += 1;
          }
          state.phaseB.hintVisible = !state.phaseB.hintVisible;
          core.SoundFX.play('inspect');
          render();
          return;
        }
        state.lastAutoAdvanceTs = 0;
        if (state.completedTasks.has(hintTarget)) {
          return;
        }
        var hsState = state.phaseA[hintTarget];
        if (hsState) {
          if (!hsState.hintVisible) {
            if (state.hintsUsed >= (scaffolding.maxHints || 0)) {
              core.SoundFX.play('error');
              core.HUD.setFeedback('info', 'Geen hints meer over', 'Je hebt alle beschikbare hints voor dit niveau al gebruikt.');
              return;
            }
            state.hintsUsed += 1;
          }
          hsState.hintVisible = !hsState.hintVisible;
          core.SoundFX.play('inspect');
          render();
        }
        return;
      }

      // Phase A workbench role=switch toggles
      var wbToggle = target.getAttribute('data-wb-toggle');
      if (wbToggle && state.selectedHotspotId) {
        state.lastAutoAdvanceTs = 0;
        if (state.completedTasks.has(state.selectedHotspotId)) {
          return;
        }
        var curTask = taskById[state.selectedHotspotId];
        var curState = state.phaseA[state.selectedHotspotId];
        if (curTask && curState) {
          if (wbToggle === 'rogue_off') {
            curState.rogueOff = !curState.rogueOff;
            if (curState.rogueOff && curState.selectedOption === 'free') {
              curState.selectedOption = '';
            }
          } else if (wbToggle === 'vpn_on') {
            curState.vpnOn = !curState.vpnOn;
          } else if (wbToggle === 'smb_off') {
            curState.smbDisabled = !curState.smbDisabled;
          } else if (wbToggle === 'screen_lock') {
            curState.screenLocked = !curState.screenLocked;
          } else if (wbToggle === 'no_save_pw') {
            curState.noSavePw = !curState.noSavePw;
          } else if (wbToggle === 'clean_desk') {
            curState.cleanDesk = !curState.cleanDesk;
          } else if (wbToggle === 'work_profile') {
            curState.workProfile = !curState.workProfile;
          } else if (wbToggle === 'auto_updates') {
            curState.autoUpdates = !curState.autoUpdates;
          } else if (wbToggle === 'remote_wipe') {
            curState.remoteWipe = !curState.remoteWipe;
          } else if (wbToggle === 'private_cloud_sync') {
            curState.privateCloudSync = !curState.privateCloudSync;
          } else if (wbToggle === 'three_copies') {
            curState.threeCopies = !curState.threeCopies;
          } else if (wbToggle === 'two_media') {
            curState.twoMedia = !curState.twoMedia;
          } else if (wbToggle === 'one_offline') {
            curState.oneOffline = !curState.oneOffline;
          } else if (wbToggle === 'firmware_patch') {
            curState.firmwarePatched = !curState.firmwarePatched;
          }
          core.SoundFX.play('click');
          render();
        }
        return;
      }

      // Phase A workbench actions
      var wbAction = target.getAttribute('data-wb-action');
      if (wbAction && state.selectedHotspotId) {
        state.lastAutoAdvanceTs = 0;
        if (state.completedTasks.has(state.selectedHotspotId)) {
          return;
        }
        var tAct = taskById[state.selectedHotspotId];
        var sAct = state.phaseA[state.selectedHotspotId];
        if (!tAct || !sAct) {
          return;
        }
        if (wbAction.indexOf('select-wifi-') === 0) {
          var optId = wbAction.slice('select-wifi-'.length);
          var chosen = (tAct.options || []).find(function (o) { return o.id === optId; });
          if (chosen && !chosen.safe) {
            sAct.selectedOption = optId;
            sAct.rogueOff = false;
            recordError(tAct.errorTitle, tAct.errorText, tAct.ruleRef);
          } else if (chosen && chosen.safe) {
            sAct.selectedOption = optId;
            sAct.rogueOff = true;
            core.SoundFX.play('click');
          }
          render();
          return;
        }
        if (wbAction.indexOf('patch-') === 0) {
          var devId = wbAction.slice('patch-'.length);
          if (sAct.patched) {
            sAct.patched[devId] = true;
            core.SoundFX.play('inspect');
            render();
          }
          return;
        }
        if (wbAction === 'defer' || wbAction === 'plug-in' || wbAction === 'leave-open' || wbAction === 'keep-online') {
          recordError(tAct.errorTitle, tAct.errorText, tAct.ruleRef);
          return;
        }
        if (wbAction === 'quarantine') {
          sAct.inQuarantine = true;
          core.SoundFX.play('inspect');
          core.HUD.setFeedback(
            'info',
            isN1 ? 'USB ligt in de bak.' : 'USB veilig in quarantaine geplaatst',
            isN1 ? 'Geef de bak nu af bij ICT.' : 'Stap 2: geef de quarantaine-bak nu af bij de balie of ICT-helpdesk.'
          );
          render();
          return;
        }
        if (wbAction === 'hand-in') {
          if (!sAct.inQuarantine) {
            core.SoundFX.play('inspect');
            core.HUD.setFeedback(
              'info',
              isN1 ? 'Leg de USB eerst in de bak.' : 'Plaats de USB eerst in de quarantaine-bak',
              isN1 ? 'Klik eerst op stap 1.' : 'Zet de onbekende USB eerst veilig in quarantaine (stap 1) en geef hem dan af bij ICT.'
            );
            return;
          }
          sAct.handedIn = true;
          var nextUsbId = completeTask(tAct.id, tAct.successTitle, tAct.successText, tAct.ruleRef);
          render(nextUsbId ? '[data-hotspot-list-btn="' + cssAttrVal(nextUsbId) + '"]' : '[data-btn-start-phase-b]');
          return;
        }
        if (wbAction === 'privacy-0' || wbAction === 'privacy-50' || wbAction === 'privacy-100') {
          sAct.privacyPct = parseInt(wbAction.slice('privacy-'.length), 10) || 0;
          core.SoundFX.play('click');
          render();
          return;
        }
        return;
      }

      // Phase A workbench Apply button (guarded against accidental auto-advance double-click)
      if (target.hasAttribute('data-wb-apply') && state.selectedHotspotId) {
        if (ev.detail > 1) {
          return;
        }
        if (state.lastAutoAdvanceTs > 0 && (Date.now() - state.lastAutoAdvanceTs) < 400) {
          return;
        }
        var applyTaskAttr = target.getAttribute('data-wb-apply-task');
        if (applyTaskAttr && applyTaskAttr !== state.selectedHotspotId) {
          return;
        }
        if (state.completedTasks.has(state.selectedHotspotId)) {
          return;
        }
        var tApply = taskById[state.selectedHotspotId];
        var sApply = state.phaseA[state.selectedHotspotId];
        if (!tApply || !sApply) {
          return;
        }
        var ok = false;
        if (tApply.workbench === 'wifi_panel') {
          var selOpt = (tApply.options || []).find(function (o) { return o.id === sApply.selectedOption; });
          ok = Boolean(sApply.rogueOff && selOpt && selOpt.safe && (!tApply.requireVpn || sApply.vpnOn));
        } else if (tApply.workbench === 'patch_panel') {
          var allPatched = (tApply.devices || []).every(function (d) {
            return Boolean(sApply.patched && sApply.patched[d.id]);
          });
          ok = allPatched && (!tApply.requireSmbDisable || sApply.smbDisabled);
        } else if (tApply.workbench === 'screen_privacy_panel') {
          ok = Boolean(
            sApply.screenLocked &&
            (!tApply.requireNoSavePassword || sApply.noSavePw) &&
            (!tApply.requireCleanDesk || sApply.cleanDesk) &&
            sApply.privacyPct >= (tApply.minPrivacy || 75)
          );
        } else if (tApply.workbench === 'byod_policy_panel') {
          ok = Boolean(
            sApply.workProfile &&
            sApply.autoUpdates &&
            sApply.remoteWipe &&
            !sApply.privateCloudSync
          );
        } else if (tApply.workbench === 'backup_321_panel') {
          ok = Boolean(
            sApply.threeCopies &&
            sApply.twoMedia &&
            sApply.oneOffline &&
            (!tApply.requireFirmwarePatch || sApply.firmwarePatched)
          );
        }

        if (ok) {
          var nextAutoId = completeTask(tApply.id, tApply.successTitle, tApply.successText, tApply.ruleRef);
          render(nextAutoId ? '[data-hotspot-list-btn="' + cssAttrVal(nextAutoId) + '"]' : '[data-btn-start-phase-b]');
        } else {
          recordError(tApply.errorTitle, tApply.errorText, tApply.ruleRef);
        }
        return;
      }

      // Phase B stepped mode toggle & manual simulation tick
      if (target.hasAttribute('data-btn-step-mode')) {
        state.phaseB.stepMode = !state.phaseB.stepMode;
        core.SoundFX.play('click');
        if (state.phaseB.stepMode) {
          stopSpreadLoop();
        }
        render();
        return;
      }

      if (target.hasAttribute('data-btn-next-tick')) {
        state.phaseB.tickCount += 1;
        core.SoundFX.play('click');
        advancePropagation(0.35);
        return;
      }

      // Phase B synchronized node & cable/VLAN buttons
      var nodeId = target.getAttribute('data-node-id');
      if (nodeId) {
        handleNodeToggle(nodeId);
        return;
      }

      var linkId = target.getAttribute('data-link-id');
      if (linkId) {
        handleLinkToggle(linkId);
        return;
      }

      // Phase B crisis desk role=switch toggles (strictly gated on containment + task not yet done)
      var crisisToggle = target.getAttribute('data-crisis-toggle');
      if (crisisToggle && Object.prototype.hasOwnProperty.call(state.phaseB.crisisToggles, crisisToggle)) {
        if (!state.phaseB.outbreakContained || state.gameFinished) {
          return;
        }
        var toggleTaskId = getCrisisTaskIdForToggle(crisisToggle, target);
        if (toggleTaskId && state.completedTasks.has(toggleTaskId)) {
          return;
        }
        state.phaseB.crisisToggles[crisisToggle] = !state.phaseB.crisisToggles[crisisToggle];
        if (crisisToggle === 'ap_wait_week' && state.phaseB.crisisToggles.ap_wait_week) {
          var apTask = crisisStations.find(function (s) { return s.kind === 'avg_ap_72h'; });
          recordError(
            apTask ? apTask.errorTitle : 'AVG 72-uurs meldplicht!',
            apTask ? apTask.errorText : 'Wacht nooit een week met melden bij de Autoriteit Persoonsgegevens.',
            apTask ? apTask.ruleRef : 'AVG 72-uur AP'
          );
        } else {
          core.SoundFX.play('click');
        }
        render();
        return;
      }

      // Phase B crisis desk actions (strictly gated on containment + task not yet done)
      var crisisAction = target.getAttribute('data-crisis-action');
      var cTaskId = target.getAttribute('data-task-id');
      if (crisisAction && cTaskId && taskById[cTaskId]) {
        if (!state.phaseB.outbreakContained || state.gameFinished || state.completedTasks.has(cTaskId)) {
          return;
        }
        var cTask = taskById[cTaskId];
        var tg = state.phaseB.crisisToggles;

        if (crisisAction === 'reboot-pc' || crisisAction === 'pay-ransom' || crisisAction === 'use-email' || crisisAction === 'use-elo' || crisisAction === 'pay-recovery-scam' || crisisAction === 'dirty-restore') {
          recordError(cTask.errorTitle, cTask.errorText, cTask.ruleRef);
          return;
        }
        if (crisisAction === 'take-screenshot') {
          state.phaseB.evidenceCaptured = true;
          completeTask(cTask.id, cTask.successTitle, cTask.successText, cTask.ruleRef);
          render();
          return;
        }
        if (crisisAction === 'refuse-ransom') {
          state.phaseB.ransomRefused = true;
          completeTask(cTask.id, cTask.successTitle, cTask.successText, cTask.ruleRef);
          render();
          return;
        }
        if (crisisAction === 'send-oob') {
          if (tg.signal_channel && (!cTask.includeCoachingToggle || tg.non_shaming_coach)) {
            state.phaseB.oobSent = true;
            completeTask(cTask.id, cTask.successTitle, cTask.successText, cTask.ruleRef);
            render();
          } else {
            recordError(cTask.errorTitle, cTask.errorText, cTask.ruleRef);
          }
          return;
        }
        if (crisisAction === 'check-nmr') {
          state.phaseB.nmrChecked = true;
          completeTask(cTask.id, cTask.successTitle, cTask.successText, cTask.ruleRef);
          render();
          return;
        }
        if (crisisAction === 'submit-ap') {
          if (tg.ap_personal_data && !tg.ap_wait_week && tg.ap_clock_72h) {
            state.phaseB.apSubmitted = true;
            completeTask(cTask.id, cTask.successTitle, cTask.successText, cTask.ruleRef);
            render();
          } else {
            recordError(cTask.errorTitle, cTask.errorText, cTask.ruleRef);
          }
          return;
        }
        if (crisisAction === 'restore-backup') {
          var readyRestore = tg.seal_verified && (!cTask.includeNoMoreRansomCheck || tg.nmr_checked);
          if (readyRestore) {
            state.phaseB.backupRestored = true;
            state.phaseB.nodes.forEach(function (n) {
              if (n.status === 'isolated' || n.status === 'infected') {
                n.status = 'restored';
              }
            });
            completeTask(cTask.id, cTask.successTitle, cTask.successText, cTask.ruleRef);
            render();
          } else {
            recordError(cTask.errorTitle, cTask.errorText, cTask.ruleRef);
          }
          return;
        }
      }
    }

    function handleStageMousedown(ev) {
      var sliderEl = ev.target && ev.target.closest ? ev.target.closest('[data-wb-slider]') : null;
      if (
        sliderEl &&
        state.activePhase === 'A' &&
        ev.detail > 1 &&
        state.lastAutoAdvanceTs > 0 &&
        (Date.now() - state.lastAutoAdvanceTs) < 400
      ) {
        ev.preventDefault();
      }
    }

    function handleStageInput(ev) {
      if (state.gameFinished || !state.selectedHotspotId || state.completedTasks.has(state.selectedHotspotId)) {
        return;
      }
      var inputEl = ev.target;
      if (inputEl && inputEl.getAttribute('data-wb-slider') === 'privacy') {
        state.lastAutoAdvanceTs = 0;
        var s = state.phaseA[state.selectedHotspotId];
        if (s) {
          s.privacyPct = parseInt(inputEl.value, 10) || 0;
          var visualHost = stageEl.querySelector('.w4-mini-visual');
          var t = taskById[state.selectedHotspotId];
          if (visualHost && t) {
            visualHost.innerHTML = buildMiniScreenSvg(s.screenLocked, s.privacyPct, s.cleanDesk, t.requireCleanDesk);
          }
          var sliderHeadSpan = stageEl.querySelector('.w4-slider-head span');
          if (sliderHeadSpan) {
            sliderHeadSpan.textContent = s.privacyPct + '%';
          }
        }
      }
    }

    function handleStageKeydown(ev) {
      var tabEl = ev.target && ev.target.closest ? ev.target.closest('[role="tab"][data-phase-tab]') : null;
      if (!tabEl) {
        return;
      }
      var key = ev.key;
      var nextPhase = null;
      if (key === 'ArrowRight' || key === 'ArrowLeft') {
        nextPhase = tabEl.getAttribute('data-phase-tab') === 'A' ? 'B' : 'A';
      } else if (key === 'Home') {
        nextPhase = 'A';
      } else if (key === 'End') {
        nextPhase = 'B';
      }
      if (!nextPhase) {
        return;
      }
      ev.preventDefault();
      if (state.activePhase !== nextPhase) {
        state.activePhase = nextPhase;
        core.SoundFX.play('click');
        if (nextPhase === 'B' && !state.phaseB.outbreakContained && !state.gameFinished) {
          core.HUD.setFeedback(
            'warning',
            isN1 ? 'Alarm! Gijzelvirus op Kassa 1!' : 'Live Ransomware-Uitbraak gestart!',
            isN1
              ? 'Klik op Kassa 1 of een kabel op de kaart.'
              : 'Isoleer besmette apparaten of verbreek kabels/VLAN-trunks voordat de ransomware zich verspreidt!',
            'Alert Online Stap 3'
          );
        }
        render('[data-phase-tab="' + nextPhase + '"]');
      } else {
        focusElementSafe(stageEl.querySelector('[data-phase-tab="' + nextPhase + '"]'));
      }
    }

    function resetGame() {
      stopAllLoops();
      if (certPanelEl) {
        core.Certificate.hide(certPanelEl);
      }

      state.activePhase = 'A';
      state.selectedHotspotId = phaseATasks.length > 0 ? phaseATasks[0].id : null;
      state.completedTasks = new Set();
      state.errorCount = 0;
      state.hintsUsed = 0;
      state.gameFinished = false;
      state.lastAutoAdvanceTs = 0;
      state.phaseA = buildInitialPhaseAState();
      state.phaseB = buildInitialPhaseBState();

      core.HUD.resetErrors();
      core.HUD.setProgress(0, allTasks.length);
      core.HUD.setScore(0);
      core.HUD.setFeedback(
        'info',
        scaffolding.initialFeedbackTitle || (isN1 ? 'Start met Fase 1.' : 'Opdracht opnieuw gestart'),
        scaffolding.initialFeedbackText || (isN1 ? 'Klik op een rood punt.' : 'Voer de acties uit in Fase 1 en Fase 2.'),
        cfg.themeRule
      );

      render();
    }

    runtime.resizeHandler = function () {
      if (state.activePhase === 'B' && runtime.canvasEl) {
        drawNetworkCanvas();
      }
    };

    stageEl.addEventListener('mousedown', handleStageMousedown);
    stageEl.addEventListener('click', handleStageClick);
    stageEl.addEventListener('input', handleStageInput);
    stageEl.addEventListener('keydown', handleStageKeydown);
    window.addEventListener('resize', runtime.resizeHandler);

    core.HUD.onReset(resetGame);
    core.HUD.setProgress(0, allTasks.length);
    core.HUD.setScore(0);
    core.HUD.setFeedback(
      'info',
      scaffolding.initialFeedbackTitle || (isN1 ? 'Start met Fase 1.' : 'Aan de slag'),
      scaffolding.initialFeedbackText || (isN1 ? 'Klik op een rood punt.' : 'Voer alle beveiligingsacties uit.'),
      cfg.themeRule
    );

    render();

    activeCleanup = function () {
      stopAllLoops();
      stageEl.removeEventListener('mousedown', handleStageMousedown);
      stageEl.removeEventListener('click', handleStageClick);
      stageEl.removeEventListener('input', handleStageInput);
      stageEl.removeEventListener('keydown', handleStageKeydown);
      if (runtime.resizeHandler) {
        window.removeEventListener('resize', runtime.resizeHandler);
      }
    };
  }

  window.initWeekGame = initWeekGame;
})();
