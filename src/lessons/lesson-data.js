/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   Complete 5-Phase MBO Lesson Series, 20 Case Dossiers & 20 Teacher Plans
   Pure ES5 var literals (parsed by Python stdlib _JSLiteralParser, zero Node)
   Dual-runtime: Browser window.ROCVA_LESSONS + Node CommonJS module.exports
   ========================================================================== */

(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCVA_LESSONS = api;
  } else if (root && typeof root === 'object') {
    root.ROCVA_LESSONS = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  function deepFreeze(value) {
    if (!value || typeof value !== 'object') {
      return value;
    }
    if (Object.isFrozen(value)) {
      return value;
    }
    Object.freeze(value);
    var keys = Object.keys(value);
    for (var i = 0; i < keys.length; i++) {
      var prop = value[keys[i]];
      if (prop && typeof prop === 'object' && !Object.isFrozen(prop)) {
        deepFreeze(prop);
      }
    }
    return value;
  }

  var week1 = {
    week: 1,
    slug: 'phishing',
    title: 'Week 1: Phishing, Smishing, Quishing & Social Engineering',
    shortTitle: 'Phishing & Misleiding',
    themeRule: 'Eerst checken, dan klikken.',
    model3dId: 'w1',
    model3dTitle: '3D Phishing & Social-Engineering Werkplek',
    videoTitle: 'Eerst checken, dan klikken',
    videoScenes: [
      {
        index: 1,
        id: 'w1-scene-1',
        title: 'De valkuil: spoed en een nette mail',
        visualType: 'w1-hook',
        durationSec: 20,
        keyPoint: 'Oplichters gebruiken haast en foutloze AI-teksten.'
      },
      {
        index: 2,
        id: 'w1-scene-2',
        title: 'Echte schade door één verkeerde klik',
        visualType: 'w1-incident',
        durationSec: 24,
        keyPoint: 'Van 160.000 meldingen tot €19,2 miljoen schade.'
      },
      {
        index: 3,
        id: 'w1-scene-3',
        title: 'Sporen checken: afzender, link en QR',
        visualType: 'w1-inspect',
        durationSec: 24,
        keyPoint: 'Controleer adres achter @, echte app en QR-doel.'
      },
      {
        index: 4,
        id: 'w1-scene-4',
        title: 'Veilig handelen en zonder schaamte melden',
        visualType: 'w1-action',
        durationSec: 20,
        keyPoint: 'Eerst checken, dan klikken. Twijfel? Meld direct.'
      }
    ],
    levels: {
      '1': {
        level: 1,
        week: 1,
        totalMinutes: 46,
        phaseMinutes: [6, 12, 8, 15, 5],
        introClipId: 'n1-w1-intro',
        introText: 'Welkom bij week 1 over neppe berichten. Je leert nep-sms, nepmail en valse QR-codes herkennen. Eerst checken, dan klikken!',
        leerdoelen: [
          'Herkennen: je ziet neppe sms\'jes, mails en QR-stickers.',
          'Voorkomen: je klikt niet zomaar op een link.',
          'Handelen: je vraagt hulp of belt zelf je bank.'
        ],
        bpvContext: 'Op school en thuis krijg je vaak berichten. Soms lijkt een sms of mail echt, maar is het nep.',
        opener: {
          prompt: 'Je krijgt een sms over een pakket. Je moet nu meteen 2 euro betalen via een link. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik klik snel op de link om het pakket niet te missen.',
              feedback: 'Pas op! Oplichters maken haast. Klik nooit zomaar op een link in een sms.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik klik niet. Ik open zelf de echte app van het postbedrijf.',
              feedback: 'Heel goed! Je checkt zelf in de echte app. Zo trap je niet in een nep-sms.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik stuur de sms door naar een klasgenoot om te testen.',
              feedback: 'Niet doen! Dan klikt iemand anders misschien op de neplink. Verwijder het bericht of vraag je docent.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: neppe berichten lijken vaak echt',
            body: 'Oplichters sturen nepmails, nep-sms en valse QR-stickers. Let op (NCSC): AI maakt nepmails zonder spelfouten. Een nette mail kan dus toch nep zijn! Kijk altijd goed naar spoed en rare adressen.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Voorkomen: open zelf de echte app',
            body: 'Klik niet op een link in een onverwachte mail. Scan geen losse sticker over een QR-code heen. Typ zelf het webadres in of open je eigen bank-app. Check een vreemde link op checkjelinkje.nl.',
            ruleRef: 'regel-2'
          },
          {
            heading: 'Handelen: stop, vraag hulp en meld',
            body: 'Twijfel je over een bericht? Stop dan meteen. Vraag hulp aan je docent, mentor of ouders. Toch geklikt of betaald? Bel meteen zelf je bank. Schaam je nooit.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Kijk naar het adres achter @',
            pillar: 'herkennen',
            body: 'De naam boven een mail kan nep zijn. Kijk altijd achter het apenstaartje naar het echte adres. Zie je een raar woord? Dan is het nep.',
            clipId: 'n1-w1-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Geen spelfouten betekent niet echt',
            pillar: 'herkennen',
            body: 'Een nette tekst zonder fouten kan toch nep zijn. AI schrijft nu heel net Nederlands. Let vooral op spoed en dreiging.',
            clipId: 'n1-w1-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Nep-sms op je telefoon',
            pillar: 'voorkomen',
            body: 'Krijg je een sms van een bank of pakketdienst? Tik niet op de link. Open zelf de echte app op je telefoon.',
            clipId: 'n1-w1-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Voel en check de QR-sticker',
            pillar: 'voorkomen',
            body: 'Zit er een sticker over een QR-code geplakt? Scan die code niet! Kijk altijd eerst naar de website die in beeld komt.',
            clipId: 'n1-w1-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Onbekende bijlage of vraag',
            pillar: 'handelen',
            body: 'Open geen rare bijlage in een mail. Vraagt iemand bij de deur om binnen te komen? Vraag eerst hulp aan een medewerker.',
            clipId: 'n1-w1-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n1-w1-video-s1',
            text: 'Je telefoon trilt. Er staat dat je nu meteen moet betalen. Oplichters gebruiken haast zodat je niet nadenkt. Ook een nette mail zonder spelfouten kan nep zijn.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Je telefoon trilt. Er staat dat je nu meteen moet betalen.' },
              { start: 10.0, end: 20.0, text: 'Oplichters gebruiken haast. Ook een nette mail kan nep zijn.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n1-w1-video-s2',
            text: 'Dit gebeurt echt in Nederland. De Belastingdienst krijgt elk jaar meer dan 160.000 meldingen. Oplichters sturen neppe sms\'jes over geld terug of een boete. Veel mensen schrikken daarvan.',
            captions: [
              { start: 0.0, end: 12.0, text: 'De Belastingdienst krijgt ruim 160.000 meldingen per jaar.' },
              { start: 12.0, end: 24.0, text: 'Oplichters sturen neppe sms\'jes over een boete of teruggave.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n1-w1-video-s3',
            text: 'Check altijd drie dingen voordat je klikt. Kijk naar het adres achter het apenstaartje. Voel of er geen losse QR-sticker op zit. Gebruik de echte app of checkjelinkje.nl.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Check het adres achter @ en let op losse QR-stickers.' },
              { start: 12.0, end: 24.0, text: 'Open zelf de echte app of gebruik checkjelinkje.nl.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n1-w1-video-s4',
            text: 'Twijfel je over een bericht? Doe het niet! Vraag hulp aan je mentor of bel zelf je bank. Onthoud regel 1: eerst checken, dan klikken.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Twijfel je? Doe het niet en vraag meteen hulp.' },
              { start: 10.0, end: 20.0, text: 'Onthoud regel 1: eerst checken, dan klikken.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n1-w1',
          incidentId: 'belastingdienst-phishing',
          title: 'Nep-sms van de Belastingdienst',
          contextBadge: 'Privé en School',
          scenarioNl: 'Sam krijgt een sms. Er staat: betaal vandaag uw schuld via deze link. Anders komt de deurwaarder morgen langs. De tekst heeft geen spelfouten. Toch klopt er iets niet.',
          timeline: [
            { step: 1, dateLabel: 'Stap 1', event: 'Sam krijgt een onverwachte sms met veel haast.' },
            { step: 2, dateLabel: 'Stap 2', event: 'In de sms staat een rare link met vreemde letters.' },
            { step: 3, dateLabel: 'Stap 3', event: 'Sam klikt niet en checkt zelf MijnOverheid.' },
            { step: 4, dateLabel: 'Stap 4', event: 'In MijnOverheid staat geen schuld. Het was nep.' }
          ],
          redFlagIds: ['rf-1', 'rf-3', 'rf-5'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Aan welke twee tekens ziet Sam dat de sms nep is?',
              hint: 'Kijk naar de haast en naar het webadres.',
              modelAnswer: 'De sms zet grote haast. Ook klopt de link in de sms niet.'
            },
            {
              id: 'q2',
              question: 'Hoe checkt Sam veilig of er echt een schuld is?',
              hint: 'Klik niet op de link. Waar kijk je zelf?',
              modelAnswer: 'Sam opent zelf MijnOverheid of belt zelf de Belastingdienst.'
            }
          ],
          checklistTitle: 'Mijn 5-stappen Check bij een Bericht',
          checklistItems: [
            { id: 'chk-1', text: 'Ik kijk of iemand mij opjaagt met haast.' },
            { id: 'chk-2', text: 'Ik check het e-mailadres achter het apenstaartje.' },
            { id: 'chk-3', text: 'Ik klik niet op links in onverwachte berichten.' },
            { id: 'chk-4', text: 'Ik open zelf de echte app of website.' },
            { id: 'chk-5', text: 'Bij twijfel stop ik en vraag ik hulp.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Ook nette berichten zonder spelfouten kunnen nep zijn.',
            'Eerst checken, dan klikken. Open zelf de echte app.',
            'Twijfel je? Stop en vraag hulp. Schaam je nooit.'
          ],
          selfCheckPrompts: [
            'Ik durf te stoppen als een bericht haast maakt.',
            'Ik weet hoe ik zelf de echte app open.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik klik niet meer op links in een pakket-sms.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn werk vraag ik mijn begeleider bij een rare mail.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D-model en de korte uitlegvideo',
            'Chromebooks of laptops met koptelefoons (voorlezen staat aan voor N1)',
            'Geprinte of digitale 5-stappen Naslagkaart uit Fase 3'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Klassikale start + stemmen', guidance: 'Lees de pakket-sms hardop voor. Laat studenten met handopsteken kiezen en bespreek waarom haast een truc is.' },
            { phase: 2, minutes: 12, werkvorm: 'Geleide 3D-tour + video', guidance: 'Loop stap 1 t/m 5 van het 3D-model klassikaal langs op het digibord. Laat studenten de korte video bekijken met ondertiteling.' },
            { phase: 3, minutes: 8, werkvorm: 'Tweetallen (casus Sam)', guidance: 'Laat tweetallen de Belastingdienst-casus lezen (of beluisteren) en samen de 2 vragen en checklist invullen.' },
            { phase: 4, minutes: 15, werkvorm: 'Individueel praktijkspel', guidance: 'Studenten spelen Berichten-Check: Nep of Echt? (doel ≥80%). Loop rond voor ondersteuning bij lezen en koptelefoongebruik.' },
            { phase: 5, minutes: 5, werkvorm: 'Afsluiting & transfer', guidance: 'Laat iedere student 1 concrete afspraak voor thuis en 1 voor school/stage opschrijven en bewaren.' }
          ],
          differentiationTips: [
            'NT2 / beginnende lezers: laat de voorleesfunctie en ondertiteling standaard aan staan en werk in vaste leestweetallen.',
            'Snelle studenten: laat hen in Fase 3 extra voorbeelden van echte vs. neppe QR-stickers aanwijzen op de werkplek.',
            'Taalsteun: leg de begrippen apenstaartje (@), QR-sticker en MijnOverheid kort visueel uit op het bord.'
          ],
          discussionQuestions: [
            'Wie heeft ooit een nep-sms over een pakketje of bank gekregen?',
            'Waarom sturen oplichters vaak berichten waarin staat dat je vandaag nog moet betalen?',
            'Aan wie vraag jij op school of stage hulp als je een bericht niet vertrouwt?'
          ],
          caseAnswerKey: [
            'Vraag 1: De sms gebruikt spoed en dreiging (deurwaarder morgen) en bevat een afwijkende link; geen spelfouten betekent niet dat het echt is (NCSC).',
            'Vraag 2: Niet op de link klikken; zelf naar MijnOverheid of Belastingdienst.nl gaan, of de link testen via checkjelinkje.nl / hulp vragen.'
          ],
          careNote: null
        }
      },
      '2': {
        level: 2,
        week: 1,
        totalMinutes: 50,
        phaseMinutes: [6, 13, 10, 16, 5],
        introClipId: 'n2-w1-intro',
        introText: 'Welkom bij week 1 voor niveau 2. Vandaag leer je phishing, pakket-smishing en QR-quishing ontmaskeren met concrete sporen en controletools.',
        leerdoelen: [
          'Herkennen: je ontmaskert phishingmails, pakket-smishing, valse facturen en QR-stickers op basis van concrete sporen.',
          'Voorkomen: je controleert domeinen en QR-doelen met check.veiliginternetten.nl / checkjelinkje.nl voordat je handelt.',
          'Handelen: je kiest de juiste route (veilig afhandelen, blokkeren, melden bij stagebegeleider, bank of Fraudehelpdesk).'
        ],
        bpvContext: 'Op school en tijdens je startstage werk je met e-mail, pakketleveringen, betaalverzoeken en QR-codes op de werkvloer.',
        opener: {
          prompt: 'Op je stage krijg je een nette mail namens DigiD over een verlopen certificaat. Er staan nul spelfouten in en de link gaat naar digid-verlengen.info. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik klik op de link, want de mail is foutloos geschreven en ziet er officieel uit.',
              feedback: 'Trap er niet in! Door AI bevatten nepmails vaak nul spelfouten. Het domein digid-verlengen.info hoort niet bij digid.nl.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik klik niet, controleer het domein via check.veiliginternetten.nl en meld de mail bij mijn stagebegeleider.',
              feedback: 'Sterk gehandeld! Het hoofddomein (digid-verlengen.info) verraadt phishing. Controleren en melden beschermt ook je collega\'s.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik stuur een antwoord terug om te vragen of de mail echt is.',
              feedback: 'Niet antwoorden op verdachte mails! Daarmee bevestig je dat je e-mailadres actief is. Ga altijd zelf naar het officiële kanaal.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: sporen in mail, sms en QR (ook zonder spelfouten)',
            body: 'Phishing komt via mail, sms (smishing) en QR-codes (quishing). Let op (NCSC): door AI staan er steeds minder spelfouten in nepmails. Kijk dus naar harde sporen: het echte domein vlak voor .nl/.com, onverwachte spoed, een factuur met gewijzigd IBAN en overgeplakte QR-stickers.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Voorkomen: eerst controleren via onafhankelijke tools',
            body: 'Gemiddeld 1 op de 5 medewerkers trapt in een phishingmail (DTC). Test verdachte links altijd met check.veiliginternetten.nl of checkjelinkje.nl. Open bank- en pakketapps zelf en controleer QR-voorbeelden voordat je doortikt.',
            ruleRef: 'regel-2'
          },
          {
            heading: 'Handelen: de juiste meldroute op school en stage',
            body: 'Niet geklikt? Verwijder de mail of meld hem als phishing bij je stagebegeleider of ICT. Wel geklikt of gegevens ingevuld? Bel direct je eigen bank, wijzig je wachtwoord en schakel de Fraudehelpdesk (088-786 73 72) in. Meld fouten altijd zonder schaamte.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Afzender- & domeinspoor achter @',
            pillar: 'herkennen',
            body: 'Lees een domein van rechts naar links vlak voor de eerste schuine streep. Bij postnl.bezorg-check.net is bezorg-check.net het echte domein, niet postnl.nl.',
            clipId: 'n2-w1-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'AI-tekst & verborgen linkdoel',
            pillar: 'herkennen',
            body: 'Een strakke lay-out en foutloos Nederlands bewijzen niets meer. Bekijk altijd waar een knop echt heen verwijst en test twijfelachtige URL\'s via checkjelinkje.nl.',
            clipId: 'n2-w1-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Smishing op de werk- of privételefoon',
            pillar: 'voorkomen',
            body: 'Pakket- en bank-sms\'jes gebruiken korte linkjes om het echte webadres te verstoppen. Open altijd zelf de officiële app in plaats van op de sms-link te tikken.',
            clipId: 'n2-w1-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Fysieke QR-sticker (quishing)',
            pillar: 'voorkomen',
            body: 'Oplichters plakken valse QR-stickers over betaal- of informatieborden. Controleer fysiek op losse randjes en lees het getoonde webadres voordat je de pagina opent.',
            clipId: 'n2-w1-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Stage-factuur & meldroute',
            pillar: 'handelen',
            body: 'Krijg je een spoedfactuur of onverwachte bijlage op je stageplek? Open niets en betaal niet. Overleg direct met je stagebegeleider of bel het bekende nummer.',
            clipId: 'n2-w1-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n2-w1-video-s1',
            text: 'Wist je dat gemiddeld 1 op de 5 medewerkers in een phishingmail trapt? Oplichters gebruiken AI voor foutloos Nederlands en combineren dat met spoed. Zo proberen ze jou sneller te laten klikken dan je kunt controleren.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Gemiddeld 1 op de 5 medewerkers trapt in phishing (DTC).' },
              { start: 10.0, end: 20.0, text: 'AI maakt nepmails foutloos — spoed is het echte waarschuwingssignaal.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n2-w1-video-s2',
            text: 'In oktober 2019 openden medewerkers van de Universiteit Maastricht twee phishingmails. Kort voor kerst legde Clop-ransomware 267 Windows-servers stil. Het onderwijs lag wekenlang plat en de universiteit betaalde 197.000 euro losgeld.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Universiteit Maastricht (2019): 2 phishingmails openden de deur.' },
              { start: 12.0, end: 24.0, text: '267 servers versleuteld en €197.000 losgeld betaald.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n2-w1-video-s3',
            text: 'Ontmasker neppe berichten altijd op vier vaste sporen: het echte domein achter het apenstaartje, het linkdoel, overgeplakte QR-stickers en onverwachte betaalverzoeken. Twijfel je over een link? Gebruik check.veiliginternetten.nl of checkjelinkje.nl.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Check 4 sporen: domein achter @, linkdoel, QR-sticker en betaaldruk.' },
              { start: 12.0, end: 24.0, text: 'Test links via check.veiliginternetten.nl of checkjelinkje.nl.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n2-w1-video-s4',
            text: 'Zie je phishing op school of stage? Klik niet, verwijder het bericht en waarschuw je begeleider of ICT. Toch geklikt? Meld het direct zonder schaamte en bel bij geldverlies zelf je bank en de Fraudehelpdesk.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Niet geklikt? Verwijder en meld bij stagebegeleider of ICT.' },
              { start: 10.0, end: 20.0, text: 'Toch geklikt? Meld direct zonder schaamte en bel zelf je bank.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n2-w1',
          incidentId: 'um-2019',
          title: 'Universiteit Maastricht: van 2 phishingmails naar 267 platgelegde servers',
          contextBadge: 'School & Startstage',
          scenarioNl: 'Bij de Universiteit Maastricht openden medewerkers in oktober 2019 twee overtuigende phishingmails. Via die instap en ongepatchte servers drongen aanvallers het netwerk binnen. Net voor de kerstvakantie versleutelde Clop-ransomware vrijwel alle Windows-systemen.',
          timeline: [
            { step: 1, dateLabel: 'Oktober 2019', event: 'Twee medewerkers openen een phishingmail met kwaadaardige inhoud.' },
            { step: 2, dateLabel: 'Oktober–december 2019', event: 'Aanvallers bewegen ongemerkt door het netwerk via verouderde servers.' },
            { step: 3, dateLabel: '23 december 2019', event: 'Clop-ransomware versleutelt 267 Windows-servers; tentamens en e-mail liggen stil.' },
            { step: 4, dateLabel: 'Begin januari 2020', event: 'De universiteit betaalt circa €197.000 (30 bitcoin) om onderwijs op 6 januari te hervatten.' },
            { step: 5, dateLabel: '2022', event: 'De Nederlandse politie achterhaalt een deel van het geld (inmiddels ruim €500.000 waard).' }
          ],
          redFlagIds: ['rf-1', 'rf-3', 'rf-4', 'rf-5'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Hoe konden slechts twee phishingmails zo\'n grote impact hebben op een hele onderwijsinstelling?',
              hint: 'Kijk in de tijdlijn naar wat er tussen oktober en december gebeurde.',
              modelAnswer: 'Na de klik kregen aanvallers toegang tot het netwerk en misbruikten ongepatchte servers om zich wekenlang ongemerkt uit te breiden naar 267 servers.'
            },
            {
              id: 'q2',
              question: 'Welke twee controles had een medewerker vooraf kunnen uitvoeren op de mail?',
              hint: 'Denk aan het adres en aan de officiële link-checkers.',
              modelAnswer: 'Het echte domein achter @ en het linkdoel controleren, en de link testen via check.veiliginternetten.nl of checkjelinkje.nl zonder de bijlage te openen.'
            },
            {
              id: 'q3',
              question: 'Waarom is snel melden na een verkeerde klik op stage belangrijker dan het verbergen uit schaamte?',
              hint: 'Bedenk wat ICT kan doen als ze binnen 10 minuten gewaarschuwd worden.',
              modelAnswer: 'Als je meteen meldt, kan ICT het account en apparaat direct blokkeren voordat aanvallers zich door het hele netwerk verspreiden.'
            }
          ],
          checklistTitle: 'Phishing-, Smishing- & Quishing-Checklist (N2)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik vertrouw niet op "geen spelfouten" — AI schrijft foutloze nepmails.' },
            { id: 'chk-2', text: 'Ik lees het hoofddomein achter @ en vlak voor de eerste "/" in elke link.' },
            { id: 'chk-3', text: 'Ik test verdachte links eerst op check.veiliginternetten.nl of checkjelinkje.nl.' },
            { id: 'chk-4', text: 'Ik controleer QR-codes fysiek op overgeplakte stickers en lees de voorvertoning.' },
            { id: 'chk-5', text: 'Bij pakket- of bankberichten open ik altijd zelf de officiële app.' },
            { id: 'chk-6', text: 'Ik meld verdachte mails of een verkeerde klik direct bij stagebegeleider of ICT.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'AI-phishing heeft vaak nul spelfouten; beoordeel altijd het echte domein en het doel van de link of QR-code.',
            'Controleer verdachte URL\'s via check.veiliginternetten.nl of checkjelinkje.nl en open apps altijd zelf.',
            'Meld een verkeerde klik direct bij je stagebegeleider, ICT of Fraudehelpdesk (088-786 73 72) — zonder schaamte.'
          ],
          selfCheckPrompts: [
            'Ik kan uitleggen welk deel van een webadres het echte hoofddomein is.',
            'Ik weet welke tool ik gebruik om een verdachte link of QR-bestemming te testen.',
            'Ik durf een verkeerde klik direct te melden bij mijn stagebegeleider of ICT.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik check elke pakket- of bankmelding zelf via de echte app en test links met checkjelinkje.nl.',
          stagePlaceholder: 'Bijvoorbeeld: Op stage vraag ik mijn begeleider waar ik verdachte mails of spoedfacturen direct moet melden.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor 3D-model, video en gezamenlijke domeinanalyse',
            'Studentenlaptops/Chromebooks voor de casus en de praktijkgame',
            'Toegang tot de digitale of geprinte N2-checklist'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Interactieve opener', guidance: 'Bespreek het foutloze DigiD-voorbeeld en weerleg direct de mythe dat phishing altijd spelfouten heeft (NCSC).' },
            { phase: 2, minutes: 13, werkvorm: '3D-model + video-uitleg', guidance: 'Demonstreer op het 3D-model hoe een subdomein verschilt van het hoofddomein en laat de UM-2019 video zien.' },
            { phase: 3, minutes: 10, werkvorm: 'Casusanalyse in tweetallen', guidance: 'Studenten analyseren de tijdlijn van Universiteit Maastricht en beantwoorden de 3 vragen inclusief meldcultuur.' },
            { phase: 4, minutes: 16, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten voltooien Phishing, Smishing & QR-Inspector (≥80%) en bewaren hun verificatiecode.' },
            { phase: 5, minutes: 5, werkvorm: 'Reflectie & transfer', guidance: 'Laat studenten hun stage-actiepunt koppelen aan de vraag: bij wie meld ik phishing op mijn stageplek?' }
          ],
          differentiationTips: [
            'Extra ondersteuning: schrijf 3 voorbeeld-URL\'s op het bord en onderstreep samen het echte hoofddomein vlak voor de eerste slash.',
            'Uitdaging voor snelle studenten: laat hen in Fase 3 een eigen voorbeeld van een realistische BPV-quishing-valkuil bedenken.',
            'Taalbewust: bespreek het verschil tussen phishing (mail), smishing (sms) en quishing (QR) met concrete voorbeelden uit hun sector.'
          ],
          discussionQuestions: [
            'Waarom werkt "er staan geen spelfouten in" niet meer als bewijs dat een mail echt is?',
            'Welke gevolgen kan één verkeerde klik op een stagecomputer hebben voor collega\'s en klanten?',
            'Wat helpt jou om een fout direct te melden in plaats van stil te blijven?'
          ],
          caseAnswerKey: [
            'Vraag 1: De 2 phishingmails gaven toegang; door ongepatchte servers konden aanvallers wekenlang doordringen tot 267 Windows-servers.',
            'Vraag 2: Domein achter @ en linkdoel controleren, bijlage niet openen, URL checken via check.veiliginternetten.nl / checkjelinkje.nl.',
            'Vraag 3: Snel melden maakt directe isolatie mogelijk (account blokkeren, pc loskoppelen) en voorkomt organisatieschade.'
          ],
          careNote: null
        }
      },
      '3': {
        level: 3,
        week: 1,
        totalMinutes: 55,
        phaseMinutes: [7, 14, 11, 17, 6],
        introClipId: 'n3-w1-intro',
        introText: 'Welkom bij week 1 op vakopleidingsniveau. Je leert AI-gepolijste phishing, macro-bijlagen en fysieke social engineering aan de BPV-balie herkennen en professioneel escaleren.',
        leerdoelen: [
          'Herkennen: je ontmaskert AI-gepolijste phishing (nul spelfouten!), lookalike-domeinen, macro-bijlagen (.docm) en BPV-quishing.',
          'Voorkomen: je herkent en blokkeert fysieke social engineering (tailgating, USB-baiting, ontgrendeld scherm) aan de receptie.',
          'Handelen: je escaleert zonder schaamte bij ICT-helpdesk en verifieert verzoeken altijd via een onafhankelijk kanaal.'
        ],
        bpvContext: 'Op je BPV-werkplek of receptie ben je het eerste aanspreekpunt voor leveranciers, bezoekers, e-mailbijlagen en betaalverzoeken.',
        opener: {
          prompt: 'Aan de BPV-balie staat een man met twee volle dozen en een neppe monteursjas. Hij vraagt of je de beveiligde deur even openhoudt omdat hij zijn pas is vergeten. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik houd de deur beleefd open; hij heeft zijn handen vol en ziet er betrouwbaar uit.',
              feedback: 'Precies zo werkt tailgating! Aanvallers rekenen op beleefdheid en werkdruk om fysieke toegang zonder controle te krijgen.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik laat hem niet door zonder pas, vraag naar zijn contactpersoon en bel die intern op het bekende toestelnummer.',
              feedback: 'Professioneel gehandeld! Vriendelijk maar beslist verifiëren via een onafhankelijk intern kanaal stopt fysieke social engineering.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik vraag hem zijn ID te mailen naar mijn werkmail en laat hem alvast in de serverruimte wachten.',
              feedback: 'Nooit onbevoegden zonder verificatie in beveiligde ruimtes laten, en verzamel geen onnodige ID-kopieën per mail.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: AI-spearphishing, lookalikes en .docm-macro\'s',
            body: 'Moderne phishing is vaak op maat geschreven met AI (nul spelfouten, juiste Nederlandse zakelijke toon — NCSC). Let op lookalike-domeinen (rn lijkt op m, extra koppeltekens), onverwachte Office-macrobijlagen (.docm/.xlsm) die vragen "Inhoud inschakelen" en QR-codes op balie- of kantineposters.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Voorkomen: digitale én fysieke social engineering blokkeren',
            body: 'Aanvallers combineren mails met fysieke trucs (zoals ook zichtbaar bij de gerichte DNC-spearphishing en BPV-balietrucs): meeliften door een toegangsdeur (tailgating), gevonden USB-sticks op de balie (USB-baiting) en meelezen op ontgrendelde schermen. Verifieer elk afwijkend verzoek via een eigen opgezocht nummer.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Handelen: direct escaleren zonder schaamte',
            body: 'Een snelle melding bij de ICT-helpdesk voorkomt dat een valse factuur of geïnfecteerde bijlage het hele bedrijf raakt. Open geen .docm-macro\'s, sluit geen onbekende USB aan en meld een bijna-fout of verkeerde klik direct bij ICT en je BPV-begeleider.',
            ruleRef: 'regel-2'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Lookalike-domein & Reply-To checken',
            pillar: 'herkennen',
            body: 'Vergelijk het afzenderdomein letter voor letter met de echte leverancier. Een subtiele wissel zoals brabant1a.nl of een afwijkend Reply-To-adres verraadt factuurfraude.',
            clipId: 'n3-w1-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'AI-tekst & macro-bijlage (.docm)',
            pillar: 'herkennen',
            body: 'Zelfs perfecte Nederlandse mails kunnen kwaadaardige macro-documenten (.docm/.xlsm) meesturen. Klik nooit op "Inhoud inschakelen" bij een onverwachte bijlage.',
            clipId: 'n3-w1-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Onafhankelijke terugbel-verificatie',
            pillar: 'voorkomen',
            body: 'Gebruik nooit het telefoonnummer uit de verdachte mail zelf. Zoek het bekende leveranciers- of collega-nummer op in het eigen BPV-register en bel terug.',
            clipId: 'n3-w1-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Kantine- & balie-quishing controleren',
            pillar: 'voorkomen',
            body: 'QR-codes voor wifi, parkeren of leveranciersportals op de werkvloer worden vaak overgeplakt. Controleer het volledige doeladres voordat je bedrijfsinloggegevens invoert.',
            clipId: 'n3-w1-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Fysieke balie: tailgating, USB & ICT-escalatie',
            pillar: 'handelen',
            body: 'Laat bezoekers zonder pas altijd aanmelden, stop gevonden USB-sticks in quarantaine bij ICT en vergrendel je scherm met Windows+L zodra je opstaat.',
            clipId: 'n3-w1-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n3-w1-video-s1',
            text: 'Op je stageplek krijg je te maken met foutloze zakelijke nepmails én sociale druk aan de balie. AI maakt zakelijke phishing tegenwoordig niet meer te onderscheiden aan taalfouten. Aanvallers misbruiken haast, autoriteit en behulpzaamheid.',
            captions: [
              { start: 0.0, end: 10.0, text: 'AI-phishing op de werkvloer heeft nul spelfouten.' },
              { start: 10.0, end: 20.0, text: 'Aanvallers misbruiken haast, autoriteit en behulpzaamheid.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n3-w1-video-s2',
            text: 'In Nederland veroorzaakte phishing en valse factuurfraude rond Bol.com en Brabantia 750.000 euro schade. Aanvallers doen zich voor als een bekende leverancier en sturen een subtiel aangepast betaalverzoek of besmette bijlage.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Bol.com & Brabantia: €750.000 schade door phishing en factuurfraude.' },
              { start: 12.0, end: 24.0, text: 'Valse leveranciersverzoeken en aangepaste betaalgegevens lijken levensecht.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n3-w1-video-s3',
            text: 'Controleer zakelijke verzoeken op drie lagen: een lookalike-domein, gevaarlijke macro-bijlagen zoals punt-docm, en fysieke balietrucs zoals tailgating of een gevonden USB-stick. Verifieer wijzigingen altijd via het eigen telefoonregister.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Check lookalike-domeinen, .docm-macro\'s en fysieke balietrucs.' },
              { start: 12.0, end: 24.0, text: 'Bel wijzigingen altijd na via het eigen leveranciersregister.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n3-w1-video-s4',
            text: 'Merk je iets verdachts of heb je per ongeluk geklikt? Escaleer direct naar de ICT-helpdesk en je BPV-begeleider. Zonder schaamte melden is professioneel vakmanschap en beperkt de schade enorm.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Escaleer verdachte mails en balietrucs direct naar ICT.' },
              { start: 10.0, end: 20.0, text: 'Melden zonder schaamte is professioneel vakmanschap.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n3-w1',
          incidentId: 'bol-brabantia-phishing',
          title: 'Bol.com & Brabantia: €750.000 schade door phishing en valse facturen',
          contextBadge: 'Stage / BPV',
          scenarioNl: 'In de Nederlandse praktijkzaak rond Bol.com en Brabantia (gedocumenteerd door Veiliginternetten.nl) wisten criminelen via gerichte phishing en vervalste betaal- en factuurverzoeken €750.000 buit te maken. De mails sloten naadloos aan bij lopende zakelijke bestellingen en zetten druk op een snelle betaling.',
          timeline: [
            { step: 1, dateLabel: 'Stap 1 — Voorbereiding', event: 'Aanvallers bestuderen bekende handelsrelaties en bouwen een geloofwaardig e-mailscenario.' },
            { step: 2, dateLabel: 'Stap 2 — Misleiding', event: 'Medewerkers ontvangen foutloze phishing- en factuurmails met spoed en aangepaste betaalinstructies.' },
            { step: 3, dateLabel: 'Stap 3 — Uitvoering', event: 'Zonder onafhankelijke terugbelcontrole worden valse betaalverzoeken goedgekeurd.' },
            { step: 4, dateLabel: 'Stap 4 — Schade & les', event: 'De totale schade loopt op tot €750.000; sindsdien zijn extra verificatiestappen bij factuurwijzigingen cruciaal.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-3', 'rf-5', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Welke combinatie van rode vlaggen maakte de valse facturen rond Bol.com en Brabantia zo gevaarlijk?',
              hint: 'Denk aan zakelijke context, spoed, domeinafwijking en betaalwijziging.',
              modelAnswer: 'De mails sloten aan op echte leveranciersrelaties, gebruikten tijdsdruk (rf-1), vroegen om geldovermaking op een afwijkende rekening (rf-2) en stuurden medewerkers weg van het normale controleproces (rf-5, rf-9).'
            },
            {
              id: 'q2',
              question: 'Welke vaste verificatiestap moet een BPV-medewerker altijd uitvoeren voordat een nieuwe bankrekening of .docm-factuur wordt verwerkt?',
              hint: 'Hoe controleer je los van de ontvangen mail?',
              modelAnswer: 'Geen .docm-macro\'s inschakelen en altijd via het bestaande interne crediteurenregister (out-of-band) terugbellen met de bekende contactpersoon.'
            },
            {
              id: 'q3',
              question: 'Wat doe je op je stageplek als een collega per ongeluk wél op een macro-bijlage heeft geklikt?',
              hint: 'Koppel techniek (ICT) aan houding (meldcultuur).',
              modelAnswer: 'Reageer zonder verwijt (open meldcultuur), koppel het werkstation zo nodig in overleg met ICT los van het netwerk en meld direct bij de ICT-helpdesk zodat sessies en accounts worden gecontroleerd.'
            }
          ],
          checklistTitle: 'BPV-Werkplek & Balie Verificatie-Checklist (N3)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik vertrouw nooit op foutloos Nederlands; AI-phishing heeft nul spelfouten.' },
            { id: 'chk-2', text: 'Ik inspecteer het volledige afzenderdomein en Reply-To op lookalike-tekens.' },
            { id: 'chk-3', text: 'Ik open geen onverwachte .docm/.xlsm-macro\'s en schakel nooit "Inhoud inschakelen" in.' },
            { id: 'chk-4', text: 'Ik verifieer elke IBAN- of betaalwijziging via het eigen telefoonregister.' },
            { id: 'chk-5', text: 'Ik controleer QR-codes op de werkvloer op overgeplakte stickers en doel-URL.' },
            { id: 'chk-6', text: 'Ik laat niemand zonder geldige pas meeliften (anti-tailgating) en sluit nooit gevonden USB-sticks aan.' },
            { id: 'chk-7', text: 'Ik escaleer verdachte verzoeken of klikfouten direct en zonder schaamte naar ICT.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'AI-gepolijste phishing, .docm-macro\'s en lookalike-domeinen vragen om systematische verificatie in plaats van gevoel.',
            'Fysieke social engineering (tailgating, USB-baiting, ontgrendelde schermen) is net zo gevaarlijk als digitale phishing.',
            'Onafhankelijk terugbellen en direct melden bij ICT zonder schaamte beschermen je hele BPV-organisatie.'
          ],
          selfCheckPrompts: [
            'Ik herken een .docm-macrovalkuil en een lookalike-domein in een foutloze zakelijke mail.',
            'Ik durf aan de receptie vriendelijk maar beslist "nee" te zeggen tegen tailgating.',
            'Ik weet hoe ik een verdachte mail of klikfout binnen mijn BPV-organisatie escaleer.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik schakel macro\'s nooit in en controleer afzenderdomeinen ook bij bekende merken.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek zoek ik het interne meldpunt van ICT op en controleer ik bezoekers altijd op pas.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor 3D-werkplekmodel en BPV-balierollenspel',
            'Laptops voor casusanalyse en AI-Phishing & Stage-Balie Detective',
            'Printbare BPV-verificatiechecklist uit Fase 3'
          ],
          phaseGuide: [
            { phase: 1, minutes: 7, werkvorm: 'Kort balie-dilemma', guidance: 'Speel de tailgating-opener kort uit met twee studenten: hoe zeg je professioneel en klantvriendelijk nee zonder onbeleefd te worden?' },
            { phase: 2, minutes: 14, werkvorm: '3D-model + video-uitleg', guidance: 'Behandel alle 5 hotspots op de 3D-werkplek met focus op lookalikes, .docm-macro\'s en fysieke receptierisico\'s.' },
            { phase: 3, minutes: 11, werkvorm: 'BPV-casusanalyse in drietallen', guidance: 'Laat studenten de Bol.com & Brabantia-casus koppelen aan hun eigen BPV-sector (horeca, zorg, techniek, handel, ICT).' },
            { phase: 4, minutes: 17, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen AI-Phishing & Stage-Balie Detective (≥80%) en bewaren hun verificatiecode.' },
            { phase: 5, minutes: 6, werkvorm: 'BPV-transfer & nabespreking', guidance: 'Bespreek 2 concrete BPV-afspraken uit de klas en koppel deze aan het BPV-gesprek met de praktijkopleider.' }
          ],
          differentiationTips: [
            'Sector-koppeling: laat studenten per beroepsrichting 1 typisch balie- of factuurrisico uit hun eigen BPV benoemen.',
            'Snelle studenten: laat hen een korte 3-regelige standaardzin formuleren om tailgating professioneel te weigeren.',
            'Extra houvast: geef studenten die moeite hebben met URL-structuur een visueel voorbeeld van subdomein vs. hoofddomein.'
          ],
          discussionQuestions: [
            'Waarom is beleefdheid op de werkvloer vaak het grootste wapen van een social engineer?',
            'Hoe voorkom je dat tijdsdruk op vrijdagmiddag leidt tot het goedkeuren van een valse factuur?',
            'Hoe reageer je op een collega die zich schaamt na het openen van een verkeerde bijlage?'
          ],
          caseAnswerKey: [
            'Vraag 1: Combinatie van herkenbare leverancierscontext, tijdsdruk (rf-1), betalingsvraag (rf-2), afwijkende mail-/betaalgegevens (rf-5) en omzeiling van normale controle (rf-9).',
            'Vraag 2: Macro\'s nooit inschakelen en factuur-/IBAN-wijzigingen altijd out-of-band terugbellen via het eigen crediteurenregister.',
            'Vraag 3: Zonder verwijt handelen, direct escaleren naar ICT voor sessie- en werkstationisolatie, en ervaring delen als leermoment.'
          ],
          careNote: null
        }
      },
      '4': {
        level: 4,
        week: 1,
        totalMinutes: 60,
        phaseMinutes: [8, 15, 12, 18, 7],
        introClipId: 'n4-w1-intro',
        introText: 'Welkom bij week 1 op middenkader- en SOC-niveau. Je analyseert SMTP-authenticatie met SPF, DKIM en DMARC, ontmaskert CEO-fraude en bouwt aan een veilige meldcultuur.',
        leerdoelen: [
          'Herkennen: je beoordeelt SMTP-authenticatie (SPF, DKIM, DMARC, Return-Path), B2B-quishing en CEO-fraude/spookfacturen.',
          'Voorkomen: je past het 4-ogenprincipe, interne IBAN-verificatie en uit-band terugbellen toe bij financiële en bestuurlijke druk.',
          'Handelen: je coacht een getroffen collega zonder schaamte (meldcultuur) en escaleert forensisch zuiver richting ICT/SOC.'
        ],
        bpvContext: 'Als aankomend middenkader-professional beoordeel je mailheaders, richt je betaalcontroles in en coach je collega\'s bij verdachte incidenten.',
        opener: {
          prompt: 'De financieel medewerker ontvangt een "strikt geheime" mail van de CEO voor een spoedbetaling van €45.000. SPF geeft SOFTFAIL, DMARC geeft FAIL en Return-Path wijkt af. Wat is je eerste stap?',
          options: [
            {
              id: 'opt-a',
              label: 'De betaling alvast klaarzetten omdat de CEO geheimhouding eist en de mail netjes is opgesteld.',
              feedback: 'Precies de klassieke CEO-fraudeval (zoals bij Pathé €19,2M en Crelan €70M)! Geheimhouding en bestuurlijke spoed zijn zware rode vlaggen.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'De betaling direct blokkeren, het 4-ogenprincipe en out-of-band terugbellen toepassen, en de volledige mailheaders veiligstellen voor SOC/ICT.',
              feedback: 'Forensisch én organisatorisch exact juist! Je stopt de transactie, verifieert out-of-band en bewaart SPF/DKIM/DMARC-bewijs voor incidentonderzoek.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'De mail direct permanent verwijderen uit alle mappen zodat niemand er meer op kan klikken.',
              feedback: 'Pas op: permanent verwijderen zonder headers veilig te stellen vernietigt forensisch bewijs voor ICT/SOC en voorkomt blokkade bij collega\'s.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: SMTP-headers (SPF, DKIM, DMARC) en CEO-fraude',
            body: 'De zichtbare From-naam is triviaal te vervalsen. Controleer Authentication-Results: SPF toetst de verzendende IP-server, DKIM de cryptografische handtekening en DMARC de uitlijning (alignment) met het From-domein plus beleid (reject/quarantine). Let ook op Return-Path-afwijkingen, AI-spearphishing (nul spelfouten, NCSC) en de historische les van DigiNotar (2011, 531 valse SSL-certificaten): zelfs een hangslotje bewijst geen betrouwbaarheid van de inhoud.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Voorkomen: 4-ogenprincipe, out-of-band verificatie en B2B-quishing',
            body: 'Tegen CEO-fraude (Pathé €19,2M, Crelan €70M) werken harde procesbarrières: een niet-onderhandelbaar 4-ogenprincipe boven drempelbedragen, verplichte interne IBAN-verificatie en out-of-band terugbellen op een vooraf geregistreerd nummer. Geheimhoudingseisen ("praat met niemand") doorbreken is een verplichting, geen ongehoorzaamheid.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Handelen: forensische escalatie en schaamtevrije meldcultuur',
            body: 'Verzamel ruwe mailheaders (.eml) zonder links aan te klikken, escaleer direct naar ICT/SOC om het verzenddomein tenant-breed te blokkeren en coach betrokken collega\'s zonder verwijt. Een open meldcultuur verkort de detectietijd drastisch.',
            ruleRef: 'regel-2'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'SMTP Authentication-Results (SPF/DKIM/DMARC)',
            pillar: 'herkennen',
            body: 'Inspecteer SPF, DKIM, DMARC en Return-Path samen. Een SPF-pass op een aanvallersdomein betekent niets als DMARC-alignment op het From-domein faalt.',
            clipId: 'n4-w1-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'AI-spearphishing & CEO-geheimhoudingsdruk',
            pillar: 'herkennen',
            body: 'CEO-fraude combineert foutloze AI-stijl met urgentie en geheimhouding (rf-1, rf-8). Elke opdracht om standaard betaalcontroles over te slaan is een direct alarmsignaal.',
            clipId: 'n4-w1-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Out-of-band terugbelprotocol & 4-ogen',
            pillar: 'voorkomen',
            body: 'Verifieer grote overboekingen en bankrekeningwijzigingen altijd via een onafhankelijk intern kanaal en twee onafhankelijke goedkeurders (4-ogenprincipe).',
            clipId: 'n4-w1-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'B2B-quishing & KvK-omleidingen',
            pillar: 'voorkomen',
            body: 'Zakelijke QR-codes in brieven of mails omzeilen vaak e-mailscanners door gebruikers naar hun mobiele telefoon te verplaatsen. Inspecteer het einddomein altijd in een veilige omgeving.',
            clipId: 'n4-w1-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Forensische escalatie & collega-coaching',
            pillar: 'handelen',
            body: 'Stel ruwe headers veilig voor het SOC, blokkeer afzenderdomeinen centraal en voer een schaamtevrij nagesprek met de betrokken collega om de meldcultuur te versterken.',
            clipId: 'n4-w1-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n4-w1-video-s1',
            text: 'Bij geavanceerde CEO-fraude en spearphishing zie je geen spelfouten meer. Aanvallers combineren overtuigende AI-communicatie, gespoofte headers en psychologische druk rond geheimhouding om het 4-ogenprincipe uit te schakelen.',
            captions: [
              { start: 0.0, end: 10.0, text: 'CEO-fraude combineert foutloze AI-stijl met druk en geheimhouding.' },
              { start: 10.0, end: 20.0, text: 'Het doel is altijd het omzeilen van het 4-ogenprincipe.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n4-w1-video-s2',
            text: 'In 2018 verloor Pathé Nederland 19,2 miljoen euro door nepmails namens het Franse hoofdkantoor over een strikt geheime overname. Ook bij de Belgische Crelan Bank leidde CEO-fraude tot 70 miljoen euro schade. Zelfs ervaren bestuurders kunnen worden misleid zonder harde procescontroles.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Pathé Nederland (2018): €19,2 miljoen schade door CEO-fraude.' },
              { start: 12.0, end: 24.0, text: 'Crelan Bank: €70 miljoen schade — harde procescontroles zijn onmisbaar.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n4-w1-video-s3',
            text: 'Technische én organisatorische verdediging horen samen: controleer SPF, DKIM, DMARC en Return-Path in de mailheaders, handhaaf het 4-ogenprincipe zonder uitzondering voor directieleden en verifieer betalingen altijd out-of-band.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Inspecteer SPF, DKIM, DMARC en Return-Path in ruwe headers.' },
              { start: 12.0, end: 24.0, text: 'Handhaaf het 4-ogenprincipe en out-of-band verificatie zonder uitzonderingen.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n4-w1-video-s4',
            text: 'Gaat er toch iets bijna of helemaal mis? Bewaar het originele mailbestand voor forensische SOC-analyse en coach de betrokken collega zonder verwijt. Een sterke meldcultuur is je snelste detectiesysteem.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Stel ruwe .eml-headers veilig voor SOC-triage en blokkade.' },
              { start: 10.0, end: 20.0, text: 'Coach collega\'s zonder schaamte: open meldcultuur redt organisaties.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n4-w1',
          incidentId: 'pathe-2018',
          title: 'Pathé Nederland (2018): €19,2 miljoen CEO-fraude onder "strikt geheime overname"',
          contextBadge: 'Organisatie & SOC',
          scenarioNl: 'In 2018 ontving de Nederlandse directie van Pathé overtuigende e-mails die leken op opdrachten van het Franse hoofdkantoor over een "strikt geheime overname" in Dubai. Onder sterke tijdsdruk en geheimhouding werd €19,2 miljoen overgemaakt naar buitenlandse rekeningen van criminelen.',
          timeline: [
            { step: 1, dateLabel: '2018 — Eerste contact', event: 'Nepmails namens de Franse top leggen contact over een zogenaamd vertrouwelijke overname.' },
            { step: 2, dateLabel: '2018 — Escalatie van druk', event: 'Met beroep op strikte geheimhouding en spoed worden reguliere controlevragen omzeild.' },
            { step: 3, dateLabel: '2018 — Overboekingen', event: 'In meerdere tranches wordt in totaal €19,2 miljoen overgemaakt buiten reguliere leverancierscontroles.' },
            { step: 4, dateLabel: 'November 2018 — Onthulling', event: 'De fraude komt aan het licht; algemeen en financieel directeur worden ontslagen en de zaak wordt een Nederlands leerboekvoorbeeld.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-5', 'rf-8', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Welke psychologische en procesmatige mechanismen schakelden bij Pathé de normale financiële controle uit?',
              hint: 'Combineer autoriteit, geheimhouding (rf-8), tijdsdruk (rf-1) en afwijking van de standaardprocedure (rf-9).',
              modelAnswer: 'Autoriteitsdruk namens het hoofdkantoor, een geheimhoudingseis die onderlinge toetsing blokkeerde (rf-8), kunstmatige tijdsdruk (rf-1) en het passeren van reguliere financiële verificatiekanalen (rf-9).'
            },
            {
              id: 'q2',
              question: 'Welke technische e-mailcontroles (SPF, DKIM, DMARC, Return-Path) hadden een afwijkend afzenderdomein in het SOC kunnen signaleren?',
              hint: 'Leg kort de rol van alignment bij DMARC uit.',
              modelAnswer: 'DMARC met beleid p=reject of p=quarantine controleert of SPF/DKIM zijn uitgelijnd met het zichtbare From-domein; een afwijkend Return-Path of lookalike-domein triggert quarantaine en een SOC-alert.'
            },
            {
              id: 'q3',
              question: 'Ontwerp een concreet 3-staps betaalprotocol waarmee een mkb- of BPV-organisatie CEO-fraude structureel voorkomt.',
              hint: 'Denk aan drempelbedrag, 4-ogenprincipe en out-of-band terugbellen.',
              modelAnswer: '1) Verplicht 4-ogenprincipe boven een vast bedrag zonder uitzondering voor directie; 2) Out-of-band terugbelcontrole op een vooraf geregistreerd nummer; 3) Geheimhoudingsverzoeken nooit laten prevaleren boven de dubbele handtekening.'
            },
            {
              id: 'q4',
              question: 'Hoe coach je als leidinggevende of SOC-analist een medewerker die een verdachte CEO-mail bijna heeft betaald?',
              hint: 'Focus op psychologische veiligheid en forensische opvolging.',
              modelAnswer: 'Geef expliciet compliment voor het melden (geen verwijt of schaamte), stel samen de ruwe .eml-headers veilig voor het SOC en gebruik het geanonimiseerde voorbeeld om het team te trainen.'
            }
          ],
          checklistTitle: 'SOC & Middenkader Anti-Phishing & CEO-Fraude Audit (N4)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik beoordeel altijd SPF, DKIM, DMARC-alignment én Return-Path in ruwe headers.' },
            { id: 'chk-2', text: 'Ik zie geheimhoudingseisen ("met niemand bespreken") direct als zware rode vlag (rf-8).' },
            { id: 'chk-3', text: 'Ik handhaaf het 4-ogenprincipe ook wanneer het verzoek zogenaamd van de directie komt.' },
            { id: 'chk-4', text: 'Ik verifieer IBAN-wijzigingen en spoedbetalingen uitsluitend out-of-band via het eigen register.' },
            { id: 'chk-5', text: 'Ik behandel B2B-quishing en onverwachte macro-bijlagen als hoog-risico-vectoren.' },
            { id: 'chk-6', text: 'Ik stel verdachte e-mails forensisch veilig (.eml) voor tenant-brede blokkade in het SOC.' },
            { id: 'chk-7', text: 'Ik bewaak een schaamtevrije meldcultuur waarin collega\'s direct durven escaleren.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'SPF, DKIM, DMARC-alignment en Return-Path vormen samen de technische basis tegen e-mailspoofing.',
            'Tegen CEO-fraude (Pathé €19,2M, Crelan €70M) is een uitzonderingsloos 4-ogen- en terugbelprotocol doorslaggevend.',
            'Forensisch schoon escaleren én collega\'s zonder schaamte coachen versterken zowel techniek als cultuur.'
          ],
          selfCheckPrompts: [
            'Ik kan uitleggen waarom een SPF-pass zonder DMARC-alignment nog steeds spoofing toelaat.',
            'Ik kan een 4-ogen- en terugbelprotocol verdedigen tegenover een gehaaste leidinggevende.',
            'Ik weet hoe ik een collega zonder verwijt coach en bewijs veiligstel voor ICT/SOC.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik check headers en afzenderdomeinen bij afwijkende zakelijke of financiële verzoeken.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek toets ik of er een 4-ogenprotocol en een laagdrempelige phishing-meldknop bestaan.'
        },
        teacherPlan: {
          materials: [
            'Digibord met voorbeelden van ruwe Authentication-Results headers',
            'Laptops voor de Pathé-casus en het E-mailheaders & CEO-Fraude Lab',
            'Printbare N4 Audit-checklist voor koppeling met keuzedeel K0023'
          ],
          phaseGuide: [
            { phase: 1, minutes: 8, werkvorm: 'SOC-triage opener', guidance: 'Laat studenten de header-signalen (SPF SOFTFAIL, DMARC FAIL, Return-Path) en de psychologische druk direct ontleden.' },
            { phase: 2, minutes: 15, werkvorm: '3D-model + diepgaande video', guidance: 'Koppel de 5 3D-stappen aan SPF/DKIM/DMARC, DigiNotar (hangslotje != betrouwbaar) en Pathé/Crelan.' },
            { phase: 3, minutes: 12, werkvorm: 'Boardroom-casusanalyse', guidance: 'Groepjes van 3 ontwerpen op basis van Pathé (2018) een kort 3-staps anti-CEO-fraudeprotocol en pitchen 1 maatregel.' },
            { phase: 4, minutes: 18, werkvorm: 'Praktijkgame N4', guidance: 'Studenten voltooien E-mailheaders & CEO-Fraude Lab (≥80%), inclusief SMTP-analyse en meldcultuur-coaching.' },
            { phase: 5, minutes: 7, werkvorm: 'Professionele reflectie', guidance: 'Koppel de reflectie aan DigComp CS4.1.11 / CS4.2.18: hoe neem je een voorbeeldfunctie in op stage?' }
          ],
          differentiationTips: [
            'ICT-richting: laat studenten naast DMARC ook kort het verschil tussen p=none, p=quarantine en p=reject toelichten.',
            'Economie/administratie-richting: leg extra nadruk op functiescheiding, crediteurenbeheer en 4-ogenprincipe.',
            'Begeleiding bij moeilijke headers: vat SPF (server), DKIM (handtekening) en DMARC (beleid + alignment) in één 3-kolomstabel op het bord samen.'
          ],
          discussionQuestions: [
            'Waarom mogen ook directeuren of bestuurders nooit vrijgesteld worden van het 4-ogenprincipe?',
            'Welk risico ontstaat als een medewerker een phishingmail "netjes" permanent verwijdert zonder ICT te waarschuwen?',
            'Hoe herken je het verschil tussen gezonde snelheid op de werkvloer en gemanipuleerde urgentie?'
          ],
          caseAnswerKey: [
            'Vraag 1: Autoriteit, geheimhouding (rf-8), urgentie (rf-1) en het omzeilen van standaard financiële controles (rf-9).',
            'Vraag 2: DMARC (p=quarantine/reject) toetst alignment tussen SPF/DKIM en het zichtbare From-domein; Return-Path-afwijking triggert alert.',
            'Vraag 3: 4-ogenprincipe zonder directie-uitzondering, out-of-band terugbellen via eigen register, geheimhouding nooit boven dubbele controle.',
            'Vraag 4: Complimenteren voor melden (nul schaamte), ruwe .eml-headers bewaren voor SOC, en geanonimiseerd delen ter lering.'
          ],
          careNote: null
        }
      }
    }
  };

  var week2 = {
    week: 2,
    slug: 'accounts',
    title: 'Week 2: Accounts, Wachtwoorden, 2FA & KopieID',
    shortTitle: 'Accounts, 2FA & KopieID',
    themeRule: 'Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.',
    model3dId: 'w2',
    model3dTitle: '3D Accountkluis, 2FA-Toren & KopieID-Lagenmodel',
    videoTitle: 'Sterke zinnen, 2FA en veilig ID',
    videoScenes: [
      {
        index: 1,
        id: 'w2-scene-1',
        title: 'Waarom korte wachtwoorden snel breken',
        visualType: 'w2-hook',
        durationSec: 20,
        keyPoint: 'Lengte wint altijd: kies een lange wachtwoordzin.'
      },
      {
        index: 2,
        id: 'w2-scene-2',
        title: 'Echte schade door zwakke accounts en brede rechten',
        visualType: 'w2-incident',
        durationSec: 24,
        keyPoint: 'Hof van Twente, GGD CoronIT en Politie NL tonen de impact.'
      },
      {
        index: 3,
        id: 'w2-scene-3',
        title: 'Vier sterke sloten: zin, 2FA, scherm en KopieID',
        visualType: 'w2-inspect',
        durationSec: 24,
        keyPoint: 'Combineer lange zin, 2FA, scherm op slot en KopieID.'
      },
      {
        index: 4,
        id: 'w2-scene-4',
        title: 'Account of ID gelekt? Herstel en meld direct',
        visualType: 'w2-action',
        durationSec: 20,
        keyPoint: 'Deel nooit codes of ID. Meld bij CMI of Politie.'
      }
    ],
    levels: {
      '1': {
        level: 1,
        week: 2,
        totalMinutes: 46,
        phaseMinutes: [6, 12, 8, 15, 5],
        introClipId: 'n1-w2-intro',
        introText: 'Welkom bij week 2 over veilige accounts. Je leert een sterke wachtwoordzin maken en 2FA aanzetten. Ook bescherm je veilig je ID-kaart.',
        leerdoelen: [
          'Herkennen: je ziet wanneer een wachtwoord te makkelijk is.',
          'Voorkomen: je maakt een sterke zin en zet 2FA aan.',
          'Handelen: je vergrendelt je schoolcomputer en beschermt je BSN.'
        ],
        bpvContext: 'Op school en thuis log je elke dag in. Je account en ID-kaart zijn veel waard voor oplichters.',
        opener: {
          prompt: 'Je gaat even naar de wc in het computerlokaal. Je bent nog ingelogd op je schoolcomputer. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik loop snel weg. Ik ben over twee minuten weer terug.',
              feedback: 'Pas op! In twee minuten kan iemand bij je mail en bestanden. Zet je scherm altijd op slot.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik zet mijn scherm eerst op slot met Windows en L.',
              feedback: 'Top gedaan! Met Windows en L staat je scherm meteen veilig op slot. Niemand kan bij je spullen.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik schrijf mijn wachtwoord op een geeltje zodat ik snel weer inlog.',
              feedback: 'Niet doen! Een briefje bij je scherm kan iedereen lezen. Bewaar wachtwoorden nooit op een geeltje.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: makkelijke wachtwoorden zijn zo gekraakt',
            body: 'Een kort woord zoals Welkom2020 is veel te makkelijk. Computers raden korte woorden in een paar tellen. Gebruik ook niet hetzelfde wachtwoord op twee plekken.',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Voorkomen: maak een lange zin en zet 2FA aan',
            body: 'Kies een lange zin van vier gewone woorden. Zet altijd 2FA aan met een extra code. Geef een inlogcode nooit aan iemand anders. Ook niet aan een bekende.',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Handelen: scherm op slot en veilig ID-kopie',
            body: 'Loop je weg bij een schoolcomputer? Log uit of druk op Windows en L. Moet je een kopie van je ID geven? Gebruik de KopieID-app van de overheid. Streep je BSN door.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Kies een lange wachtwoordzin',
            pillar: 'voorkomen',
            body: 'Een kort woord zoals Welkom2020 breekt heel snel. Een lange zin met vier losse woorden is veel sterker. Zo blijft jouw account veilig.',
            clipId: 'n1-w2-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Zet 2FA aan als extra slot',
            pillar: 'voorkomen',
            body: 'Met 2FA heb je twee sloten op je account. Eerst je wachtwoordzin en daarna een extra code op je telefoon. Zo komt een dief niet binnen.',
            clipId: 'n1-w2-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Geef nooit een inlogcode weg',
            pillar: 'herkennen',
            body: 'Vraagt iemand om jouw code via app of telefoon? Dat is altijd een truc! Deel nooit een code en klik niet zomaar op Ja.',
            clipId: 'n1-w2-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Zet je schoolcomputer op slot',
            pillar: 'handelen',
            body: 'Ga je even weg van je plek? Druk eerst op Windows en L of log helemaal uit. Laat geen briefjes met wachtwoorden liggen.',
            clipId: 'n1-w2-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Bescherm je ID met KopieID',
            pillar: 'handelen',
            body: 'Leen je ID-kaart nooit uit aan een ander. Maak een veilige kopie met de KopieID-app. Streep je BSN door en zet de datum erop.',
            clipId: 'n1-w2-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n1-w2-video-s1',
            text: 'Een kort wachtwoord is een zwak slot op je deur. Snelle computers raden korte woorden in een paar seconden. Een lange zin van vier woorden is veel beter.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Een kort wachtwoord is in een paar seconden gekraakt.' },
              { start: 10.0, end: 20.0, text: 'Een lange zin van vier woorden is veel sterker.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n1-w2-video-s2',
            text: 'In december 2020 ging het flink mis bij gemeente Hof van Twente. Een beheerder gebruikte het makkelijke wachtwoord Welkom2020 zonder extra slot. Hackers kwamen binnen en alles lag stil. De schade was meer dan 4 miljoen euro.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Gemeente Hof van Twente gebruikte Welkom2020 zonder 2FA.' },
              { start: 12.0, end: 24.0, text: 'Hackers kwamen binnen. De schade was ruim 4 miljoen euro.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n1-w2-video-s3',
            text: 'Bescherm jezelf op vier makkelijke manieren. Maak een lange zin en zet 2FA aan. Zet je schoolcomputer altijd op slot als je wegloopt. Gebruik de KopieID-app om je BSN af te dekken.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Maak een lange zin en zet 2FA aan.' },
              { start: 12.0, end: 24.0, text: 'Zet je scherm op slot en scherm je BSN af.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n1-w2-video-s4',
            text: 'Deel nooit je wachtwoord, inlogcode of ID-kaart. Is er toch iets gelekt? Verander meteen je wachtwoord en vraag hulp aan je mentor.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Deel nooit je wachtwoord, inlogcode of ID-kaart.' },
              { start: 10.0, end: 20.0, text: 'Toch iets gelekt? Verander je wachtwoord en vraag hulp.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n1-w2',
          incidentId: 'hof-van-twente-2020',
          title: 'Gemeente Hof van Twente: het gevaar van Welkom2020',
          contextBadge: 'Privé en School',
          scenarioNl: 'Bij gemeente Hof van Twente stond een digitale deur open. Het wachtwoord was heel makkelijk: Welkom2020. Ook stond het extra slot 2FA uit. Hackers konden zo binnenkomen en bestanden op slot zetten.',
          timeline: [
            { step: 1, dateLabel: 'Voor dec 2020', event: 'Een belangrijk account krijgt het makkelijke wachtwoord Welkom2020.' },
            { step: 2, dateLabel: '1 december 2020', event: 'Hackers raden het wachtwoord en komen zonder 2FA binnen.' },
            { step: 3, dateLabel: '2021 en 2022', event: 'De gemeente bouwt twee jaar lang alles opnieuw op.' },
            { step: 4, dateLabel: '2023 en 2025', event: 'De schade is ruim 4 miljoen euro. De gemeente is zelf verantwoordelijk.' }
          ],
          redFlagIds: ['rf-2'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Welke twee fouten maakten het de hackers zo makkelijk?',
              hint: 'Kijk naar het wachtwoord en naar het extra slot.',
              modelAnswer: 'Het wachtwoord Welkom2020 was te makkelijk. Ook stond 2FA niet aan.'
            },
            {
              id: 'q2',
              question: 'Hoe maak jij jouw eigen schoolaccount veel veiliger?',
              hint: 'Denk aan een lange zin en een extra code.',
              modelAnswer: 'Ik kies een lange wachtwoordzin en zet 2FA aan.'
            }
          ],
          checklistTitle: 'Mijn 5 Veilige Account-Afspraken',
          checklistItems: [
            { id: 'chk-1', text: 'Ik kies een lange zin in plaats van een kort woord.' },
            { id: 'chk-2', text: 'Ik zet 2FA aan op mijn mail en schoolaccount.' },
            { id: 'chk-3', text: 'Ik geef nooit mijn wachtwoord of inlogcode aan anderen.' },
            { id: 'chk-4', text: 'Ik zet mijn schoolcomputer altijd op slot als ik wegloop.' },
            { id: 'chk-5', text: 'Ik gebruik de KopieID-app en leen mijn ID nooit uit.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Een lange wachtwoordzin is veel sterker dan een kort woord.',
            'Zet 2FA aan en geef nooit een inlogcode weg.',
            'Zet je schoolcomputer op slot en dek je BSN af met KopieID.'
          ],
          selfCheckPrompts: [
            'Ik kan zelf een sterke wachtwoordzin bedenken.',
            'Ik weet hoe ik mijn BSN afscherm met KopieID.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik zet vandaag 2FA aan op mijn belangrijkste e-mailaccount.',
          stagePlaceholder: 'Bijvoorbeeld: Ik zet mijn scherm op slot met Windows en L.'
        },
        teacherPlan: {
          materials: [
            'Digibord met het 3D Accountkluis-model en wachtwoord-voorbeelden',
            'Chromebooks/laptops met koptelefoon voor voorleesfunctie',
            'Voorbeeld van een veilig afgeschermde KopieID (zonder echte persoonsgegevens)'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Klassikale opener', guidance: 'Demonstreer live de sneltoets Windows+L en laat studenten bedenken wat er mis kan gaan op een open school-pc.' },
            { phase: 2, minutes: 12, werkvorm: '3D-model + video', guidance: 'Loop de 5 stappen langs: lange zin, 2FA-slot, code-truc, school-pc en KopieID. Gebruik geen persoonlijke wachtwoorden op het bord.' },
            { phase: 3, minutes: 8, werkvorm: 'Casus Hof van Twente in tweetallen', guidance: 'Bespreek waarom Welkom2020 gevaarlijk was en laat tweetallen de 2 vragen en 5 checklist-punten invullen.' },
            { phase: 4, minutes: 15, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen Wachtwoord-Kluis & School-PC Veilig (≥80%) met aandacht voor wachtwoordlengte en BSN-afscherming.' },
            { phase: 5, minutes: 5, werkvorm: 'Afsluiting & transfer', guidance: 'Laat studenten één veilige accountgewoonte voor thuis en één voor school/stage opslaan.' }
          ],
          differentiationTips: [
            'NT2 / taalsteun: leg de afkortingen 2FA en BSN kort uit in gewone woorden (extra inlogslot; jouw persoonlijke nummer op je ID).',
            'Privacyregel in de klas: laat studenten nooit hun echte wachtwoorden intypen of hardop zeggen tijdens het oefenen.',
            'Snelle studenten: laat hen een creatieve 4-woorden-zin bedenken zonder eigen naam of geboortedatum.'
          ],
          discussionQuestions: [
            'Waarom is "fiets-appel-wolk-trein" veel veiliger dan "Welkom2020"?',
            'Wat doe je als een vriend vraagt of hij even jouw ID-kaart of bankpas mag lenen?',
            'Waarom vergeet je soms je schoolcomputer op slot te zetten en hoe maak je er een vaste gewoonte van?'
          ],
          caseAnswerKey: [
            'Vraag 1: Het zwakke wachtwoord Welkom2020 en het ontbreken van 2FA (plus de open verbinding).',
            'Vraag 2: Een lange unieke wachtwoordzin gebruiken (minimaal 18 tekens op N1) en 2FA aanzetten.'
          ],
          careNote: null
        }
      },
      '2': {
        level: 2,
        week: 2,
        totalMinutes: 50,
        phaseMinutes: [6, 13, 10, 16, 5],
        introClipId: 'n2-w2-intro',
        introText: 'Welkom bij week 2 voor niveau 2. Je leert hoe wachtwoordkrakers werken, waarom unieke zinnen in een wachtwoordmanager helpen en hoe je 2FA en KopieID veilig inzet.',
        leerdoelen: [
          'Herkennen: zwakke/hergebruikte wachtwoorden, 2FA-codescams en risico\'s van ID uitlenen herkennen.',
          'Voorkomen: een sterke wachtwoordzin (≥24 tekens) en unieke wachtwoorden in een wachtwoordmanager gebruiken en 2FA veilig koppelen.',
          'Handelen: je stage-pc opschonen, een veilige KopieID met BSN-afscherming en watermerk maken en weten wanneer je CMI of Politie meldt.'
        ],
        bpvContext: 'Op je stageplek werk je met gedeelde computers, werkaccounts, 2FA-apps en soms een ID-kopie bij het tekenen van je stagecontract.',
        opener: {
          prompt: 'Een klasgenoot vraagt of hij jouw ID-kaart een middag mag lenen om een pakketje op te halen of een telefoonabonnement af te sluiten. Hij belooft €50. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik leen mijn ID even uit omdat ik hem goed ken en €50 goed kan gebruiken.',
              feedback: 'Nooit doen! Ook uitlenen aan vrienden is strafbaar (HALT/boete) en leidt tot schulden en opname in het Register paspoortsignaleringen (RPS).',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik weiger direct. Mijn ID is strikt persoonlijk en ik deel nooit mijn ID of codes.',
              feedback: 'Heel sterk! Zo voorkom je identiteitsfraude, hoge schulden en een jarenlang paspoortverbod (RPS).',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik stuur hem een gewone foto van de voor- en achterkant van mijn ID via WhatsApp.',
              feedback: 'Even gevaarlijk! Met een onbeschermde foto van je ID en BSN kunnen oplichters direct abonnementen of leningen op jouw naam openen.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: hergebruik, 2FA-codescams en ID-misbruik',
            body: 'Gebruik je hetzelfde wachtwoord op meerdere websites? Als één site lekt, proberen aanvallers dat wachtwoord automatisch overal. Trap ook niet in 2FA-codescams (iemand belt en vraagt om jouw sms-code) en leen je ID-kaart nooit uit: dat kan leiden tot een HALT-straf, boete en het Register paspoortsignaleringen (RPS).',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Voorkomen: wachtwoordzin van 24+ tekens, wachtwoordmanager en 2FA',
            body: 'Maak voor je belangrijkste kluis een lange wachtwoordzin van minimaal 24 tekens (vier willekeurige woorden). Laat een wachtwoordmanager voor elke website een uniek wachtwoord bewaren en koppel 2FA via een authenticator-app.',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Handelen: stage-pc opschonen, KopieID en CMI/Politie',
            body: 'Laat nooit post-its bij een stage-Chromebook achter en log uit na je dienst. Moet je werkgever een ID-kopie hebben? Gebruik de officiële KopieID-app: scherm BSN en pasfoto af (tenzij wettelijk verplicht zoals bij werkgever/zorg) en plaats een watermerk met datum en doel. Vermoed je ID-fraude? Bel het CMI (088-900 1000) en doe aangifte bij Politie (0900-8844).',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Wachtwoord-entropie & wachtwoordmanager',
            pillar: 'voorkomen',
            body: 'Korte wachtwoorden met een uitroepteken kraken moderne systemen razendsnel. Een zin van minimaal 24 tekens met unieke wachtwoorden per site in een wachtwoordmanager stopt geautomatiseerd inbreken.',
            clipId: 'n2-w2-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: '2FA-toren: weet, hebt en bent',
            pillar: 'voorkomen',
            body: 'Tweefactorauthenticatie combineert iets wat je weet (wachtwoordzin) met iets wat je hebt (authenticator-app) of bent (vingerafdruk). Zo blijft je account dicht zelfs als je wachtwoord lekt.',
            clipId: 'n2-w2-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: '2FA-codescam ontmaskeren',
            pillar: 'herkennen',
            body: 'Een bank, school of marktplaats-koper vraagt nooit telefonisch of via chat om jouw 6-cijferige 2FA-code. Deel een code nooit en keur onverwachte inlogmeldingen altijd af.',
            clipId: 'n2-w2-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Stage-pc & gedeelde Chromebook opschonen',
            pillar: 'handelen',
            body: 'Verwijder wachtwoord-briefjes, sla geen wachtwoorden op in een gedeelde browser en druk op Windows+L of log volledig uit voordat je je werkplek verlaat.',
            clipId: 'n2-w2-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'KopieID-lagenmodel & CMI-meldpunt',
            pillar: 'handelen',
            body: 'Scherm op een ID-kopie het BSN af als het niet wettelijk nodig is en zet altijd een watermerk met datum en ontvanger. Bij ID-misbruik bel je het CMI op 088-900 1000 en Politie op 0900-8844.',
            clipId: 'n2-w2-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n2-w2-video-s1',
            text: 'Veel mensen gebruiken hetzelfde korte wachtwoord op vijf websites. Als één webshop gehackt wordt, testen criminelen dat wachtwoord automatisch op je mail, bank en schoolaccount. Lengte en unieke wachtwoorden maken het verschil.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Eén gelekt wachtwoord opent bij hergebruik al je andere accounts.' },
              { start: 10.0, end: 20.0, text: 'Unieke wachtwoorden en een lange zin (≥24 tekens) stoppen dit.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n2-w2-video-s2',
            text: 'Gemeente Hof van Twente leerde deze les keihard in december 2020. Door een open verbinding en het zwakke beheerderswachtwoord Welkom2020 zonder 2FA gingen back-ups verloren. De heropbouw duurde twee jaar en kostte meer dan 4 miljoen euro.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Hof van Twente (2020): zwak wachtwoord Welkom2020 zonder 2FA.' },
              { start: 12.0, end: 24.0, text: 'Twee jaar heropbouw en meer dan €4 miljoen schade.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n2-w2-video-s3',
            text: 'Gebruik vier sterke sloten: een wachtwoordzin van minstens 24 tekens met een wachtwoordmanager, een 2FA-authenticator, een vergrendelde stage-pc zonder post-its en de KopieID-app met watermerk voor elke ID-kopie.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Gebruik ≥24 tekens, een wachtwoordmanager en een 2FA-app.' },
              { start: 12.0, end: 24.0, text: 'Vergrendel je stage-pc en bescherm je ID met KopieID.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n2-w2-video-s4',
            text: 'Leen je ID nooit uit, ook niet aan vrienden — dat kan een HALT-straf en opname in het Register paspoortsignaleringen opleveren. Is je ID toch misbruikt? Bel direct het CMI op 088-900 1000 en doe aangifte bij de politie.',
            captions: [
              { start: 0.0, end: 10.0, text: 'ID uitlenen riskeert HALT-straf, boete en paspoortverbod (RPS).' },
              { start: 10.0, end: 20.0, text: 'ID misbruikt? Bel CMI (088-900 1000) en Politie (0900-8844).' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n2-w2',
          incidentId: 'hof-van-twente-2020',
          title: 'Gemeente Hof van Twente (2020): Welkom2020, €4 miljoen schade en eigen verantwoordelijkheid',
          contextBadge: 'School & Startstage',
          scenarioNl: 'Op 1 december 2020 werd gemeente Hof van Twente getroffen door zware ransomware. Aanvallers kwamen binnen via een open beheerdersverbinding met het extreem zwakke wachtwoord "Welkom2020" zonder tweefactorauthenticatie. Ook back-ups werden vernietigd.',
          timeline: [
            { step: 1, dateLabel: 'Voor dec 2020', event: 'Een beheerdersaccount staat direct bereikbaar vanaf internet met wachtwoord Welkom2020 en zonder 2FA.' },
            { step: 2, dateLabel: '1 december 2020', event: 'Aanvallers kraken het account, vernietigen back-ups en versleutelen gemeentesystemen.' },
            { step: 3, dateLabel: '2021–2022', event: 'De volledige digitale infrastructuur moet in circa twee jaar vanaf nul worden opgebouwd; schade >€4 miljoen.' },
            { step: 4, dateLabel: 'Mei 2023 & feb 2025', event: 'Zowel de rechtbank als het gerechtshof oordelen dat de gemeente zelf verantwoordelijk is voor haar basisbeveiliging.' }
          ],
          redFlagIds: ['rf-2'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom kostte dit incident niet een paar dagen, maar bijna twee jaar en meer dan €4 miljoen om te herstellen?',
              hint: 'Kijk naar wat er gebeurde met de back-ups en systemen.',
              modelAnswer: 'Doordat aanvallers met beheerdersrechten binnenkwamen, konden ze ook de back-ups vernietigen waardoor vrijwel alle systemen vanaf nul moesten worden herbouwd.'
            },
            {
              id: 'q2',
              question: 'Welke twee basismaatregelen hadden deze inbraak direct voorkomen?',
              hint: 'Denk aan wachtwoordbeleid en een tweede inlogfactor.',
              modelAnswer: 'Een lang uniek wachtwoord (≥24 tekens uit een wachtwoordmanager) gecombineerd met verplichte 2FA (plus het sluiten van de open internetpoort).'
            },
            {
              id: 'q3',
              question: 'Welke parallel zie je tussen het delen van wachtwoorden op een stage-pc en het uitlenen van een ID-kaart?',
              hint: 'Denk aan wie juridisch en praktisch verantwoordelijk blijft.',
              modelAnswer: 'In beide gevallen geef je jouw digitale of officiële identiteit uit handen; jij blijft verantwoordelijk voor misbruik (zoals schade op stage of HALT/RPS bij ID-uitlenen).'
            }
          ],
          checklistTitle: 'Account-, 2FA- & KopieID-Checklist (N2)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik gebruik een wachtwoordzin van minstens 24 tekens voor mijn belangrijkste account.' },
            { id: 'chk-2', text: 'Ik hergebruik geen wachtwoorden en sla ze veilig op in een wachtwoordmanager.' },
            { id: 'chk-3', text: 'Ik schakel 2FA via een authenticator-app in en deel nooit een 2FA-code.' },
            { id: 'chk-4', text: 'Ik verwijder post-its, log uit op gedeelde stage-pc\'s en druk bij weglopen op Windows+L.' },
            { id: 'chk-5', text: 'Ik maak ID-kopieën alleen via de KopieID-app met afgeschermd BSN en watermerk.' },
            { id: 'chk-6', text: 'Ik leen mijn ID nooit uit en ken CMI (088-900 1000) en Politie (0900-8844).' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Een lange wachtwoordzin (≥24 tekens), unieke wachtwoorden in een wachtwoordmanager en 2FA stoppen vrijwel alle accountinbraken.',
            'Laat nooit post-its achter bij een stage-pc en geef nooit een 2FA-code weg via telefoon of chat.',
            'Leen je ID nooit uit (HALT/RPS-risico), gebruik de KopieID-app en meld ID-fraude bij CMI (088-900 1000) en Politie.'
          ],
          selfCheckPrompts: [
            'Ik weet hoe ik een wachtwoordmanager en een 2FA-app veilig inricht.',
            'Ik kan uitleggen waarom BSN-afscherming en een watermerk op een ID-kopie belangrijk zijn.',
            'Ik weet welke instanties ik bel bij misbruik van mijn identiteitsbewijs.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik vervang hergebruikte wachtwoorden met behulp van een wachtwoordmanager en activeer 2FA.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn stageplek sla ik geen wachtwoorden op in gedeelde browsers en gebruik ik altijd KopieID.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D Accountkluis-model en Hof van Twente-tijdlijn',
            'Laptops voor Kraak-Lab, 2FA & KopieID-Werkbank',
            'Overzicht van HALT-regels rond ID-uitlenen en CMI-contactgegevens'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Dilemma-discussie', guidance: 'Bespreek het "ID uitlenen voor €50"-dilemma en benoem concreet de gevolgen van HALT en het Register paspoortsignaleringen (RPS).' },
            { phase: 2, minutes: 13, werkvorm: '3D-model + video-uitleg', guidance: 'Laat via het 3D-model het verschil zien tussen korte complexiteit en lange zinnen (≥24 tekens), plus het KopieID-lagenmodel.' },
            { phase: 3, minutes: 10, werkvorm: 'Casus Hof van Twente', guidance: 'Studenten analyseren in tweetallen de uitspraak van rechtbank (2023) en gerechtshof (2025) over eigen verantwoordelijkheid.' },
            { phase: 4, minutes: 16, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten voltooien Kraak-Lab, 2FA & KopieID-Werkbank (≥80%).' },
            { phase: 5, minutes: 5, werkvorm: 'Reflectie & transfer', guidance: 'Laat studenten concreet noteren voor welke 2 accounts zij vandaag 2FA aanzetten.' }
          ],
          differentiationTips: [
            'Praktijkkoppeling: bespreek wanneer een werkgever wél het BSN mag zien (loonheffing na indiensttreding) versus bij een hotel, webshop of bezichtiging (nooit nodig).',
            'Snelle studenten: laat hen in Fase 3 uitleggen waarom een authenticator-app veiliger is dan sms-2FA.',
            'Extra ondersteuning: geef een stap-voor-stap kaartje voor het instellen van KopieID zonder dat studenten echte ID\'s hoeven te tonen.'
          ],
          discussionQuestions: [
            'Waarom denken veel jongeren dat even een ID-kaart uitlenen aan een bekende onschuldig is?',
            'Wat maakt een wachtwoordmanager veiliger dan alles zelf onthouden of opschrijven op papier?',
            'Welke gevolgen had het ontbreken van 2FA voor de inwoners van Hof van Twente?'
          ],
          caseAnswerKey: [
            'Vraag 1: Aanvallers hadden beheerdersrechten en vernietigden ook de back-ups, waardoor herbouw vanaf nul ~2 jaar en >€4 miljoen kostte.',
            'Vraag 2: Sterk uniek wachtwoord (≥24 tekens/wachtwoordmanager) + verplichte 2FA + dichten van de open RDP-verbinding.',
            'Vraag 3: In beide gevallen blijf je verantwoordelijk voor acties op jouw naam/account (schade op stage; bij ID-uitlenen HALT, boete, schulden en RPS).'
          ],
          careNote: null
        }
      },
      '3': {
        level: 3,
        week: 2,
        totalMinutes: 55,
        phaseMinutes: [7, 14, 11, 17, 6],
        introClipId: 'n3-w2-intro',
        introText: 'Welkom bij week 2 voor niveau 3. Je leert MFA push-bombing afweren, een gekaapt BPV-account volledig opschonen en persoonsgegevens volgens de AVG beschermen.',
        leerdoelen: [
          'Herkennen: korte complexiteit, bekende citaat-valkuilen, MFA push-bombing, vreemde actieve sessies en kwaadaardige e-maildoorstuurregels signaleren.',
          'Voorkomen: een ≥30-tekens wachtwoordzin bouwen, overstappen op Number-Matching/Passkeys (FIDO2) en pasfoto + BSN/docnr/MRZ afschermen via KopieID.',
          'Handelen: een gekaapt account systematisch herstellen (checkjehack.nl, sessies, doorstuurregels, herstelmail) en ID-misbruik melden bij CMI (088-900 1000) en Politie (0900-8844).'
        ],
        bpvContext: 'Tijdens je BPV krijg je toegang tot klant- of cliëntsystemen; één gekaapt account of onnodige data-export kan duizenden mensen raken.',
        opener: {
          prompt: 'Het is 23:15 uur en je krijgt ineens acht MFA-goedkeuringsmeldingen achter elkaar van je stage-account op je telefoon. Wat is er aan de hand en wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik tik één keer op Goedkeuren zodat het trillen stopt en ik kan slapen.',
              feedback: 'Precies daar hopen aanvallers op! Dit is MFA push-bombing (MFA-fatigue): ze hebben je wachtwoord al en wachten tot jij moe wordt en op Ja tikt.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik weiger alle meldingen, wijzig direct mijn wachtwoord naar een ≥30-tekens zin, meld alle actieve sessies af en waarschuw ICT/BPV.',
              feedback: 'Exact de juiste respons! Push-bombing bewijst dat je wachtwoord gelekt is; direct weigeren, wachtwoord wijzigen, sessies intrekken en ICT melden stopt de overname.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik zet mijn telefoon op vliegtuigstand en kijk er volgende week op stage wel naar.',
              feedback: 'Te traag! De aanvaller heeft jouw wachtwoord al in handen en kan andere diensten proberen waar je dat wachtwoord hergebruikte.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: citaat-valkuilen, MFA-fatigue en verborgen doorstuurregels',
            body: 'Ook een lange zin uit een bekend liedje of citaat staat in kraakwoordenboeken. Bij MFA push-bombing bestookt een aanvaller je met goedkeuringsmeldingen totdat je uit gewoonte op Ja drukt. Na een inbraak plaatsen aanvallers vaak onzichtbare e-maildoorstuurregels of vreemde gekoppelde apparaten om blijvend mee te lezen.',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Voorkomen: ≥30-tekens zin, Number-Matching/Passkeys en minimale rechten',
            body: 'Gebruik voor kritieke accounts een unieke, niet-voorspelbare zin van minstens 30 tekens en stap over op phishing-bestendige MFA zoals Number-Matching of Passkeys (FIDO2). Exporteer op stage nooit meer persoonsgegevens dan strikt nodig — de GGD CoronIT-zaak liet zien hoe gevaarlijk te brede exportrechten zijn.',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Handelen: 5-staps accountherstel en KopieID/CMI',
            body: 'Vermoeidheid of lek vermoed? Controleer via checkjehack.nl, verander je wachtwoord, trek ALLE actieve sessies in, verwijder verdachte e-maildoorstuurregels en hersteladressen, en schakel Number-Matching/FIDO2 in. Scherm op KopieID ook pasfoto, documentnummer en MRZ af wanneer niet vereist, en meld ID-fraude bij CMI (088-900 1000) en Politie (0900-8844).',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: '≥30-tekens entropie (geen bekende citaten)',
            pillar: 'voorkomen',
            body: 'Vermijd bekende gezegden of songteksten: die zitten in aanvalswoordenboeken. Combineer vijf willekeurige woorden (≥30 tekens) en bewaar unieke wachtwoorden per dienst in een kluis.',
            clipId: 'n3-w2-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Number-Matching & Passkeys (FIDO2)',
            pillar: 'voorkomen',
            body: 'Simpele "Ja/Nee"-pushmeldingen zijn kwetsbaar voor push-bombing. Number-Matching en FIDO2-Passkeys koppelen het inlogverzoek cryptografisch aan het echte domein.',
            clipId: 'n3-w2-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Gekaapt account volledig opschonen',
            pillar: 'handelen',
            body: 'Alleen je wachtwoord wijzigen is niet genoeg! Check checkjehack.nl, meld alle actieve sessies af, controleer e-maildoorstuurregels en verifieer je herstelmail en herstelnummer.',
            clipId: 'n3-w2-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'BPV-dataminimalisatie & toegangsrechten',
            pillar: 'herkennen',
            body: 'Vraag op stage alleen de systeemrechten die bij jouw taak horen en maak nooit onbevoegde screenshots of exports van cliënt- of klantlijsten.',
            clipId: 'n3-w2-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'KopieID BPV: BSN, pasfoto, docnr & MRZ',
            pillar: 'handelen',
            body: 'Verberg naast het BSN ook de strook onderaan (MRZ), het documentnummer en waar toegestaan de pasfoto. Voeg altijd datum en ontvanger toe als watermerk.',
            clipId: 'n3-w2-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n3-w2-video-s1',
            text: 'Een wachtwoord wijzigen alleen is na een hack vaak niet genoeg. Aanvallers gebruiken MFA push-bombing om binnen te komen en leggen daarna stiekem doorstuurregels aan zodat ze maandenlang kunnen meelezen.',
            captions: [
              { start: 0.0, end: 10.0, text: 'MFA push-bombing probeert je door vermoeidheid op Ja te laten tikken.' },
              { start: 10.0, end: 20.0, text: 'Na inbraak blijven aanvallers vaak binnen via sessies en doorstuurregels.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n3-w2-video-s2',
            text: 'In januari 2021 bleek bij GGD CoronIT en HPZone Light hoe groot de impact van te brede toegangsrechten is. Circa 26.000 medewerkers hadden uitgebreide zoek- en exportrechten op gegevens van ongeveer 6,5 tot 6,7 miljoen Nederlanders. Gegevens werden via Telegram en Snapchat verhandeld.',
            captions: [
              { start: 0.0, end: 12.0, text: 'GGD CoronIT (2021): ca. 26.000 medewerkers hadden te brede exportrechten.' },
              { start: 12.0, end: 24.0, text: 'Gegevens van ~6,5–6,7 miljoen Nederlanders gelekt en verhandeld.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n3-w2-video-s3',
            text: 'Beveilig accounts met een unieke wachtwoordzin van minstens 30 tekens zonder bekende citaten en stap over op Number-Matching of Passkeys. Scherm op KopieID naast BSN ook documentnummer, MRZ en waar mogelijk je pasfoto af.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Gebruik ≥30 tekens (geen citaten) + Number-Matching of FIDO2-Passkeys.' },
              { start: 12.0, end: 24.0, text: 'KopieID: scherm BSN, documentnummer, MRZ en pasfoto waar mogelijk af.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n3-w2-video-s4',
            text: 'Is een account toch gecompromitteerd? Loop altijd de volledige opschoonroute: checkjehack.nl, nieuw wachtwoord, alle sessies intrekken, doorstuurregels en herstelmail nakijken en ICT melden. Bij ID-misbruik bel je CMI en Politie.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Opschonen: checkjehack.nl, nieuw wachtwoord, sessies & doorstuurregels.' },
              { start: 10.0, end: 20.0, text: 'Meld ID-fraude bij CMI (088-900 1000) en Politie (0900-8844).' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n3-w2',
          incidentId: 'ggd-coronit-2021',
          title: 'GGD CoronIT / HPZone Light (2021): insider-misbruik door te brede exportrechten',
          contextBadge: 'Stage / BPV',
          scenarioNl: 'In januari 2021 werd onthuld dat enkele medewerkers van de GGD-coronalijn op grote schaal persoonsgegevens (BSN, adres, telefoonnummer) uit CoronIT en HPZone Light hadden geëxporteerd en verkocht via Telegram en Snapchat. Ongeveer 26.000 medewerkers konden eenvoudig grote hoeveelheden data van ~6,5 tot 6,7 miljoen Nederlanders inzien of exporteren.',
          timeline: [
            { step: 1, dateLabel: '2020 — Snelle opschaling', event: 'Door spoed tijdens de pandemie krijgen ca. 26.000 medewerkers brede zoek- en exportrechten.' },
            { step: 2, dateLabel: 'Eind 2020', event: 'Enkele medewerkers misbruiken hun reguliere inlog om duizenden burgerrecords te verhandelen via Telegram/Snapchat.' },
            { step: 3, dateLabel: '25 januari 2021', event: 'Het grootschalige datalek wordt publiek onthuld; politie verricht meerdere arrestaties.' },
            { step: 4, dateLabel: 'Juli 2024', event: 'De zaak leidt tot een collectieve rechtszaak bij Rechtbank Amsterdam en aangescherpte toegangsbeveiliging.' }
          ],
          redFlagIds: ['rf-2', 'rf-8', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom konden enkele kwaadwillende medewerkers zo gemakkelijk gegevens van miljoenen burgers bereiken zonder een technische hack?',
              hint: 'Kijk naar het verschil tussen toegang voor je eigen taak en brede exportrechten.',
              modelAnswer: 'Medewerkers kregen veel ruimere zoek- en exportrechten dan nodig voor hun dagelijkse werk (schending van dataminimalisatie en minimale rechten), zonder strikte exportblokkades.'
            },
            {
              id: 'q2',
              question: 'Stel dat jouw BPV-account is overgenomen na MFA push-bombing. Welke 4 concrete herstelstappen voer je ná het wijzigen van je wachtwoord uit?',
              hint: 'Denk aan sessies, doorstuurregels, herstelgegevens en MFA-upgrade.',
              modelAnswer: '1) Alle actieve sessies en gekoppelde apparaten intrekken; 2) Verborgen e-maildoorstuurregels verwijderen; 3) Herstelmail en herstelnummer controleren; 4) Overstappen op Number-Matching/Passkeys en direct ICT + checkjehack.nl inschakelen.'
            },
            {
              id: 'q3',
              question: 'Welke vier velden controleer of scherm je af op een ID-kopie via KopieID wanneer je stagebedrijf om identificatie vraagt?',
              hint: 'Let ook op de onderste strook (MRZ) van het document.',
              modelAnswer: 'BSN (indien niet wettelijk vereist), pasfoto (indien niet vereist), documentnummer en de onderste machine-leesbare strook (MRZ — waarin BSN en documentnummer herhaald staan!), plus altijd een watermerk met datum en doel.'
            }
          ],
          checklistTitle: 'BPV Account-Herstel, FIDO2 & KopieID-Checklist (N3)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik gebruik een unieke, willekeurige wachtwoordzin van ≥30 tekens (geen bekende citaten).' },
            { id: 'chk-2', text: 'Ik weiger onverwachte MFA-pushes direct en gebruik Number-Matching of Passkeys (FIDO2).' },
            { id: 'chk-3', text: 'Na vermoedelijke overname trek ik alle actieve sessies in en controleer ik e-maildoorstuurregels.' },
            { id: 'chk-4', text: 'Ik check mijn e-mailadressen regelmatig via checkjehack.nl.' },
            { id: 'chk-5', text: 'Ik exporteer op stage nooit meer persoonsgegevens dan strikt vereist voor mijn taak.' },
            { id: 'chk-6', text: 'Ik scherm via KopieID BSN, documentnummer, MRZ en waar mogelijk pasfoto af met watermerk.' },
            { id: 'chk-7', text: 'Ik meld accountovername direct bij ICT en ID-fraude bij CMI (088-900 1000) en Politie (0900-8844).' }
          ]
        },
        reflection: {
          summaryPoints: [
            'MFA push-bombing en verborgen e-maildoorstuurregels vragen om Number-Matching/Passkeys én volledig 5-staps accountherstel.',
            'GGD CoronIT (2021) bewijst dat te brede rechten en ongecontroleerde exports net zo schadelijk zijn als externe hackers.',
            'Scherm bij KopieID ook de MRZ-strook af en meld identiteitsmisbruik direct bij CMI (088-900 1000) en Politie.'
          ],
          selfCheckPrompts: [
            'Ik kan precies uitleggen hoe ik een gekaapt account opschoon voorbij het wijzigen van mijn wachtwoord.',
            'Ik herken waarom de MRZ-strook onderaan een ID-kaart apart afgeschermd moet worden.',
            'Ik bewaak op mijn stageplek dat ik niet onnodig persoonsgegevens exporteer of bewaar.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik check mijn eigen e-mail op checkjehack.nl en activeer waar mogelijk Passkeys of Number-Matching.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek meld ik te brede systeemrechten en ruim ik oude klantsheets direct op.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor 3D-model (FIDO2/Number-Matching en KopieID MRZ-laag)',
            'Laptops voor GGD CoronIT-casus en Account-Herstel, 2FA & KopieID BPV',
            'KopieID-overzicht met toelichting op de MRZ-strook'
          ],
          phaseGuide: [
            { phase: 1, minutes: 7, werkvorm: 'Scenario-opener (MFA-fatigue)', guidance: 'Bespreek waarom gebruikers om 23:15 uur op Ja drukken en hoe Number-Matching die aanval neutraliseert.' },
            { phase: 2, minutes: 14, werkvorm: '3D-model + video-uitleg', guidance: 'Toon het verschil tussen wachtwoord wijzigen en écht opschonen (sessies, doorstuurregels, herstelmail) en licht de MRZ-strook toe.' },
            { phase: 3, minutes: 11, werkvorm: 'Casus GGD CoronIT in groepjes', guidance: 'Laat studenten de GGD-casus verbinden aan BPV-toegangsrechten in hun eigen beroepspraktijk.' },
            { phase: 4, minutes: 17, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen Account-Herstel, 2FA & KopieID BPV (≥80%).' },
            { phase: 5, minutes: 6, werkvorm: 'Reflectie & transfer', guidance: 'Sluit af met een korte ronde: welke herstelstap hadden studenten vooraf vergeten?' }
          ],
          differentiationTips: [
            'Zorg/administratie-studenten: verdiep de GGD-casus met de vraag wie een cliëntdossier mag inzien (behandelrelatie / need-to-know).',
            'ICT-studenten: laat hen kort toelichten hoe OAuth-tokens/actieve sessies blijven werken zelfs ná een wachtwoordwijziging.',
            'Extra ondersteuning: schrijf de 5 opschoonstappen op volgorde op het bord als geheugensteun voor Fase 4.'
          ],
          discussionQuestions: [
            'Waarom denken veel mensen dat het wijzigen van hun wachtwoord voldoende is na een accounthack?',
            'Waarom is de MRZ-strook onderaan een ID-kaart gevaarlijk als je alleen je BSN bovenin doorstreept?',
            'Wat doe je als je op je stageplek merkt dat je toegang hebt tot salaris- of klantgegevens die je helemaal niet nodig hebt?'
          ],
          caseAnswerKey: [
            'Vraag 1: Circa 26.000 medewerkers hadden veel te brede zoek- en exportrechten zonder dataminimalisatie of exportlimieten.',
            'Vraag 2: Alle actieve sessies intrekken, e-maildoorstuurregels verwijderen, herstelmail/-nummer controleren, Number-Matching/Passkeys aanzetten + checkjehack.nl & ICT melden.',
            'Vraag 3: BSN, documentnummer, MRZ-strook (herhaalt BSN/docnr!) en waar toegestaan pasfoto afschermen + watermerk met datum en ontvanger.'
          ],
          careNote: null
        }
      },
      '4': {
        level: 4,
        week: 2,
        totalMinutes: 60,
        phaseMinutes: [8, 15, 12, 18, 7],
        introClipId: 'n4-w2-intro',
        introText: 'Welkom bij week 2 op middenkader- en IAM-niveau. Je auditeert RDP- en M365-hardening, past RBAC least-privilege toe en toetst de AVG 72-uursmeldplicht.',
        leerdoelen: [
          'Herkennen: structurele IAM-zwaktes zoals open RDP, zwak wachtwoordbeleid (Welkom2020), over-brede RBAC-exportrechten (GGD) en ontbrekende M365-hardening (Politie NL) identificeren.',
          'Voorkomen: NCSC-wachtwoordbeleid (≥30 tekens + kluis + FIDO2), VPN/jump-host RDP-hardening, GAL-beperking en minimale rechten (least privilege) inrichten.',
          'Handelen: AVG-dataminimalisatie via KopieID borgen en de wettelijke 72-uursmeldplicht bij de Autoriteit Persoonsgegevens (AP) plus CMI/Politie toepassen.'
        ],
        bpvContext: 'Als middenkader-professional of junior beheerder beoordeel je toegangsarchitectuur (IAM/RBAC), M365-configuraties en wettelijke datalek-opvolging.',
        opener: {
          prompt: 'Tijdens een IAM-audit op je BPV-organisatie ontdek je: (1) RDP-poort 3389 staat open op internet, (2) stagiairs hebben volledige exportrechten op alle klant-BSN\'s, en (3) M365 gebruikt nog sms-MFA. Welke prioritering is het sterkst?',
          options: [
            {
              id: 'opt-a',
              label: 'Eerst een nieuwsbrief sturen dat medewerkers langere wachtwoorden moeten kiezen; de rest plannen voor volgend kwartaal.',
              feedback: 'Veel te zwak! Een open RDP-poort zonder VPN/MFA (Hof van Twente) en over-brede exportrechten (GGD) zijn acute kritieke risico\'s die direct dicht moeten.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Direct RDP-3389 afsluiten achter VPN/jump-host + FIDO2, RBAC-exportrechten terugbrengen naar least privilege en een gefaseerde M365-hardening uitvoeren.',
              feedback: 'Volledig raak! Je dicht eerst de direct exploiteerbare aanvalsvlakken (RDP + over-brede RBAC) en vervangt daarna sms-MFA door FIDO2/Passkeys.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Alleen de stagiairs een extra geheimhoudingsverklaring laten tekenen zonder technische rechten te wijzigen.',
              feedback: 'Papieren regels vervangen geen technische toegangscontrole! GGD CoronIT bewees dat over-brede technische rechten vroeg of laat worden misbruikt.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: structurele IAM-zwaktes in Nederlandse praktijkincidenten',
            body: 'Drie spraakmakende Nederlandse zaken plus de internationale DNC-spearphishing tonen de vier hoofdrisico\'s van IAM: open RDP-3389 met zwak wachtwoord (Hof van Twente, Welkom2020, >€4M), ontbrekende RBAC least-privilege (GGD CoronIT, 26.000 accounts met brede export op ~6,5–6,7M burgers), en onvoldoende M365-hardening rond de Global Address List (Politie NL, sep 2024, ~63.000 werkcontacten).',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Voorkomen: NCSC-wachtwoordbeleid, FIDO2, VPN/jump-host en RBAC',
            body: 'Pas defense-in-depth toe op identiteiten: minimaal 30 tekens voor beheerders + wachtwoordkluis, phishing-bestendige FIDO2/Passkeys, RDP nooit direct op internet maar via VPN en jump-host, RBAC strikt volgens least-privilege (geen bulk-exports zonder noodzaak) en afscherming van de M365 Global Address List (GAL) plus Conditional Access.',
            ruleRef: 'regel-5'
          },
          {
            heading: 'Handelen: AVG-dataminimalisatie en 72-uursmeldplicht bij de AP',
            body: 'Wanneer door een gehackt account of onbevoegde export persoonsgegevens zijn ingezien of gestolen, geldt onder de AVG een meldplicht binnen 72 uur bij de Autoriteit Persoonsgegevens (AP) wanneer er risico is voor betrokkenen — en bij hoog risico ook melding aan de betrokkenen zelf. Borg vooraf dataminimalisatie (KopieID) en schakel bij ID-fraude direct CMI (088-900 1000) en Politie in.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'NCSC-wachtwoordbeleid & RDP-3389 dicht',
            pillar: 'voorkomen',
            body: 'Sluit directe internettoegang op RDP-poort 3389 af, forceer VPN + jump-host en hanteer unieke beheerderszinnen van ≥30 tekens in een kluis.',
            clipId: 'n4-w2-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Phishing-bestendige FIDO2 / Passkeys',
            pillar: 'voorkomen',
            body: 'Vervang sms- en push-MFA op beheer- en M365-accounts door hardwarematige FIDO2-sleutels of Passkeys met Conditional Access.',
            clipId: 'n4-w2-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'M365-hardening & GAL-beperking',
            pillar: 'herkennen',
            body: 'Beperk wie de volledige Global Address List (GAL) kan opvragen, blokkeer legacy-authenticatie en monitor afwijkende aanmeldingen en exportacties.',
            clipId: 'n4-w2-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'RBAC Least-Privilege & Export-Logging',
            pillar: 'herkennen',
            body: 'Splits rollen strikt naar taaknoodzaak (least privilege), schakel bulk-exports standaard uit en log elk opgevraagd burger- of klantrecord.',
            clipId: 'n4-w2-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'AVG-dataminimalisatie & AP 72-uursmeldplicht',
            pillar: 'handelen',
            body: 'Minimaliseer opgeslagen ID-data via KopieID-principes en toets elk account- of exportincident direct aan de 72-uursmeldplicht bij de Autoriteit Persoonsgegevens.',
            clipId: 'n4-w2-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n4-w2-video-s1',
            text: 'Op middenkader- en IAM-niveau draait accountbeveiliging om architectuur: hoe voorkom je dat één gecompromitteerd account toegang geeft tot 63.000 werkcontacten of miljoenen burgerrecords?',
            captions: [
              { start: 0.0, end: 10.0, text: 'IAM-architectuur bepaalt hoe groot de schade van één gehackt account wordt.' },
              { start: 10.0, end: 20.0, text: 'Least privilege en M365/RDP-hardening beperken de blast radius.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n4-w2-video-s2',
            text: 'In september 2024 hackte een statelijke actor een politieaccount in Microsoft 365 en maakte via de Global Address List de werkcontactgegevens van alle circa 63.000 politiemedewerkers buit. Eerder beveiligingsadvies bleek niet volledig uitgevoerd.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Politie NL (sep 2024): statelijke actor hackt M365-politieaccount.' },
              { start: 12.0, end: 24.0, text: 'Global Address List van ~63.000 medewerkers buitgemaakt.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n4-w2-video-s3',
            text: 'Combineer vier technische pilaren: NCSC-wachtwoordbeleid van minstens 30 tekens met FIDO2-Passkeys, RDP achter VPN en jump-host, strikte RBAC least-privilege tegen GGD-achtige bulk-exports, en M365 GAL-beperking met Conditional Access.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Vier pilaren: ≥30 tekens + FIDO2, VPN/jump-host voor RDP en RBAC.' },
              { start: 12.0, end: 24.0, text: 'Beperk de M365 Global Address List en log afwijkende exports.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n4-w2-video-s4',
            text: 'Gaat het toch mis? Beperk persoonsgegevens vooraf via AVG-dataminimalisatie en meld een datalek binnen 72 uur bij de Autoriteit Persoonsgegevens. Schakel bij identiteitsfraude ook het CMI en de politie in.',
            captions: [
              { start: 0.0, end: 10.0, text: 'AVG-dataminimalisatie verkleint de impact van elk datalek.' },
              { start: 10.0, end: 20.0, text: 'Toets elk incident direct aan de 72-uursmeldplicht bij de AP.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n4-w2',
          incidentId: 'politie-m365-2024',
          title: 'Politie Nederland (2024): M365-accountovername en buitgemaakte Global Address List',
          contextBadge: 'Organisatie & SOC',
          scenarioNl: 'In september 2024 werd bekend dat een statelijke actor toegang had gekregen tot een account van een politiemedewerker binnen Microsoft 365. Via de Global Address List (GAL) werden de werkcontactgegevens (naam, werkmail, telefoonnummer, functiegegevens) van alle circa 63.000 politiemedewerkers buitgemaakt. Eerder intern beveiligingsadvies was niet volledig geïmplementeerd.',
          timeline: [
            { step: 1, dateLabel: 'Voor sep 2024', event: 'Eerder beveiligingsadvies rond account- en M365-hardening wordt niet volledig uitgevoerd.' },
            { step: 2, dateLabel: 'September 2024', event: 'Een statelijke actor compromitteert een politieaccount binnen de Microsoft 365-omgeving.' },
            { step: 3, dateLabel: 'September 2024', event: 'Via standaardtoegang tot de Global Address List worden werkcontacten van ~63.000 medewerkers uitgelezen.' },
            { step: 4, dateLabel: '27 september 2024', event: 'Het datalek wordt publiek gemeld; risico op gerichte spearphishing tegen medewerkers stijgt direct.' }
          ],
          redFlagIds: ['rf-2', 'rf-4', 'rf-5'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom vormt het lekken van "alleen" werkcontactgegevens (GAL) van ~63.000 medewerkers toch een ernstig vervolgrisico?',
              hint: 'Koppel dit aan Week 1 (spearphishing / social engineering).',
              modelAnswer: 'Met namen, functies, e-mailadressen en telefoonnummers kunnen aanvallers extreem geloofwaardige, gepersonaliseerde spearphishing, smishing en CEO-fraude opzetten tegen specifieke afdelingen.'
            },
            {
              id: 'q2',
              question: 'Welke drie M365/IAM-hardeningmaatregelen beperken zowel de kans op overname als de blast radius na inbraak?',
              hint: 'Denk aan authenticatie, apparaatvoorwaarden en adresboek-segmentatie.',
              modelAnswer: '1) Phishing-bestendige FIDO2/Passkey-MFA en blokkeren van legacy-authenticatie; 2) Conditional Access op beheerde apparaten en risicovolle aanmeldingen; 3) Address Book Policies / RBAC least-privilege zodat één regulier account nooit de gehele GAL kan exporteren.'
            },
            {
              id: 'q3',
              question: 'Vergelijk Hof van Twente (2020), GGD CoronIT (2021) en Politie NL (2024): welk gezamenlijk IAM-principe faalde in alle drie?',
              hint: 'Denk aan least privilege en het tijdig opvolgen van bekende risico\'s.',
              modelAnswer: 'In alle drie de zaken ontbrak consequente toepassing van defense-in-depth en least privilege (geen MFA/open RDP, over-brede exportrechten, volledige GAL-inzage) én bleven bekende risico\'s te lang openstaan.'
            },
            {
              id: 'q4',
              question: 'Welke wettelijke stappen gelden onder de AVG binnen 72 uur zodra een dergelijk accountdatalek wordt ontdekt?',
              hint: 'Denk aan FG/CISO, AP-melding en informeren van betrokkenen.',
              modelAnswer: 'Direct opschalen naar FG/CISO, forensisch vaststellen welke persoonsgegevens zijn ingezien, binnen 72 uur melden bij de Autoriteit Persoonsgegevens (AP) tenzij risico onwaarschijnlijk is, en bij hoog risico (zoals spearphishing-risico) de betrokken medewerkers informeren.'
            }
          ],
          checklistTitle: 'IAM-Audit, M365/RDP-Hardening & AVG-Checklist (N4)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik sluit open RDP-poorten (3389) volledig af achter VPN/jump-host en sterke MFA.' },
            { id: 'chk-2', text: 'Ik handhaaf NCSC-wachtwoordbeleid (≥30 tekens + wachtwoordkluis) en FIDO2/Passkeys.' },
            { id: 'chk-3', text: 'Ik richt RBAC strikt in op least privilege en schakel onnodige bulk-exportrechten uit.' },
            { id: 'chk-4', text: 'Ik beperk M365 GAL-inzage, schakel legacy-auth uit en activeer Conditional Access.' },
            { id: 'chk-5', text: 'Ik volg bekende audit- en hardeningadviezen traceerbaar op met eigenaar en deadline.' },
            { id: 'chk-6', text: 'Ik borg AVG-dataminimalisatie (incl. KopieID-principes) op alle opgeslagen persoonsgegevens.' },
            { id: 'chk-7', text: 'Ik ken de AVG 72-uursmeldplicht bij de AP en de meldroute via FG/CISO, CMI en Politie.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Hof van Twente, GGD CoronIT en Politie NL (M365 GAL) bewijzen dat sterke IAM-architectuur even belangrijk is als gebruikersbewustzijn.',
            'Combineer ≥30-tekens zinnen, FIDO2/Passkeys, VPN/jump-host voor RDP, RBAC least-privilege en GAL-beperking.',
            'Borg AVG-dataminimalisatie vooraf en pas bij een datalek direct het 72-uurs AP-meldproces toe.'
          ],
          selfCheckPrompts: [
            'Ik kan een concrete IAM-risicoprioritering onderbouwen op basis van Nederlandse praktijkincidenten.',
            'Ik begrijp hoe RBAC least-privilege en GAL-segmentatie de blast radius na een accountovername verkleinen.',
            'Ik weet wanneer een incident gemeld moet worden bij de Autoriteit Persoonsgegevens binnen 72 uur.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik stap op mijn eigen kritieke accounts over op FIDO2/Passkeys en ruim vergeten sessies op.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek toets ik tijdens een audit op least privilege, MFA-sterkte en export-logging.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor 3D Accountkluis-model en IAM-vergelijkingsmatrix (Hof van Twente / GGD / Politie NL)',
            'Laptops voor de Politie M365-casus en IAM-Audit, M365/RDP-Hardening & Least Privilege',
            'Overzicht van de AVG 72-uursmeldplicht (Autoriteit Persoonsgegevens)'
          ],
          phaseGuide: [
            { phase: 1, minutes: 8, werkvorm: 'IAM-prioritering opener', guidance: 'Laat studenten de 3 risico\'s uit de opener rangschikken op urgentie en impact, met verwijzing naar echte NL-zaken.' },
            { phase: 2, minutes: 15, werkvorm: '3D-model + video-uitleg', guidance: 'Behandel RDP-3389, FIDO2, M365 GAL, RBAC least-privilege en de AVG 72-uursmeldplicht in samenhang.' },
            { phase: 3, minutes: 12, werkvorm: 'Vergelijkende casusanalyse', guidance: 'Groepjes vergelijken Politie NL (2024) met GGD (2021) en Hof van Twente (2020) en formuleren 3 governance-lessen.' },
            { phase: 4, minutes: 18, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten voltooien IAM-Audit, M365/RDP-Hardening & Least Privilege (≥80%).' },
            { phase: 5, minutes: 7, werkvorm: 'Reflectie & K0023-koppeling', guidance: 'Koppel de uitkomsten aan SBB K0023 en MBO Raad niveau B–C (beveiligen van apparaten & persoonsgegevens).' }
          ],
          differentiationTips: [
            'ICT/Beheer: laat studenten Conditional Access-regels en PAM/JIT-toegang kort koppelen aan de Politie M365-casus.',
            'Bedrijfsadministratie/Management: focus op governance — waarom blijft eerder beveiligingsadvies in organisaties soms liggen?',
            'Ondersteuning bij juridische context: maak helder onderscheid tussen "melden bij AP (72u)" en "melden bij betrokkenen (hoog risico)".'
          ],
          discussionQuestions: [
            'Waarom is een eerder genegeerd beveiligingsadvies achteraf vaak het pijnlijkste onderdeel van een incidentonderzoek?',
            'Hoe voorkom je in een grote organisatie dat werkbaarheid en least privilege met elkaar botsen?',
            'Waarom verhoogt een gelekte adreslijst (GAL) direct de kans op succesvolle spearphishing?'
          ],
          caseAnswerKey: [
            'Vraag 1: Namen, functies en contactgegevens maken extreem geloofwaardige, gepersonaliseerde spearphishing en CEO-fraude mogelijk.',
            'Vraag 2: FIDO2/Passkeys + blokkeren legacy-auth; Conditional Access op beheerde devices; Address Book Policies / RBAC om bulk-GAL-inzage te beperken.',
            'Vraag 3: Gebrek aan defense-in-depth en least privilege, plus bekende kwetsbaarheden die niet tijdig werden gedicht.',
            'Vraag 4: Direct melden bij FG/CISO, omvang vaststellen, binnen 72 uur melden bij de AP bij risico, en betrokkenen informeren bij hoog risico.'
          ],
          careNote: null
        }
      }
    }
  };

  var week3 = {
    week: 3,
    slug: 'fraude-ai',
    title: 'Week 3: Online Fraude, Geldezels, Crypto & AI-Deepfakes',
    shortTitle: 'Online Fraude & AI',
    themeRule: 'Niet gebeld = geen geld.',
    model3dId: 'w3',
    model3dTitle: '3D Fraude-, AI-Deepfake & Betaalketen-Model',
    videoTitle: 'Niet gebeld = geen geld',
    videoScenes: [
      {
        index: 1,
        id: 'w3-scene-1',
        title: 'Nep-appjes, nep-bellen en AI-stemmen',
        visualType: 'w3-hook',
        durationSec: 20,
        keyPoint: 'Een bekende stem of appje bewijst niet wie er belt.'
      },
      {
        index: 2,
        id: 'w3-scene-2',
        title: 'Miljoenenschade: bankhelpdesk, geldezels en Arup',
        visualType: 'w3-incident',
        durationSec: 24,
        keyPoint: '€25,8M bankhelpdeskfraude (NVB) en $25M Arup-deepfake.'
      },
      {
        index: 3,
        id: 'w3-scene-3',
        title: 'Zo controleer je verkopers, banen en betalingen',
        visualType: 'w3-inspect',
        durationSec: 24,
        keyPoint: 'Gebruik codewoord, checkdeverkoper, stopheling en 4-ogen.'
      },
      {
        index: 4,
        id: 'w3-scene-4',
        title: 'Hang op, betaal niet en schakel hulp in',
        visualType: 'w3-action',
        durationSec: 20,
        keyPoint: 'Niet gebeld = geen geld. Schaam je nooit bij oplichting.'
      }
    ],
    levels: {
      '1': {
        level: 1,
        week: 3,
        totalMinutes: 46,
        phaseMinutes: [6, 12, 8, 15, 5],
        introClipId: 'n1-w3-intro',
        introText: 'Welkom bij week 3 over online oplichting. Je leert nep-appjes, nepshops en geldezel-trucs herkennen. Onthoud: niet gebeld is geen geld!',
        leerdoelen: [
          'Herkennen: Je ziet neppe appjes, nepshops en geldezel-trucs.',
          'Voorkomen: Je geeft nooit geld, codes of je pinpas.',
          'Handelen: Je belt eerst zelf terug. Je vraagt meteen hulp.'
        ],
        bpvContext: 'Via WhatsApp en webshops proberen oplichters geld te stelen. Soms vragen ze om je bankpas.',
        opener: {
          prompt: 'Iemand stuurt een DM op social media. Je krijgt 300 euro als je geld via jouw rekening doorstuurt. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik zeg nee en blokkeer het account meteen.',
              feedback: 'Heel slim! Dat is een geldezel-truc. Door te weigeren voorkom je hoge schulden en een strafblad.',
              isRecommended: true
            },
            {
              id: 'opt-b',
              label: 'Ik doe het één keer. Er staat toch nul euro op.',
              feedback: 'Pas op! Ook bij nul euro saldo ben je strafbaar als geldezel. Je kunt jaren geen bankrekening krijgen.',
              isRecommended: false
            },
            {
              id: 'opt-c',
              label: 'Ik geef mijn pinpas alleen even aan een vriend die het regelt.',
              feedback: 'Nooit doen! Jouw bankpas en pincode zijn alleen van jou. Jij blijft aansprakelijk voor alle schade.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: nep-appjes, neppe bank en geldezel-trucs',
            body: 'Een op de drie mensen krijgt weleens een nep-appje over geld. Oplichters bellen ook namens de bank of overheid. Ze vragen om geld, je pinpas of een kijk-app op je scherm. Snel rijk worden via jouw bankrekening is altijd een geldezel-truc.',
            ruleRef: 'regel-3'
          },
          {
            heading: 'Voorkomen: bel eerst zelf het oude nummer',
            body: 'Vraagt een bekende vanaf een nieuw nummer om geld? Bel eerst zelf het oude telefoonnummer. Spreek met familie een geheim codewoord af. Installeer nooit een meekijk-app voor iemand aan de telefoon. Te goedkoop in een webshop is meestal nep.',
            ruleRef: 'regel-4'
          },
          {
            heading: 'Handelen: hang op, betaal niet en bel hulp',
            body: 'Vraagt iemand aan de telefoon om je bankpas of pincode? Hang meteen op! Staat er een nep-koerier voor de deur? Bel direct 112. Toch geld kwijt of benaderd als geldezel? Praat erover met je mentor of bel Slachtofferhulp.',
            ruleRef: 'regel-2'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Nep-appje vanaf een nieuw nummer',
            pillar: 'herkennen',
            body: 'Appt iemand met een nieuw nummer om snel geld? Oplichters kunnen zelfs een stem namaken met AI. Bel altijd zelf het oude nummer terug.',
            clipId: 'n1-w3-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Neppe bank en meekijk-app',
            pillar: 'herkennen',
            body: 'Een echte bank vraagt nooit om je pincode of bankpas. Installeer nooit een meekijk-app zoals AnyDesk. Hang meteen op en bel zelf je bank.',
            clipId: 'n1-w3-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Check een te goedkope webshop',
            pillar: 'voorkomen',
            body: 'Is een sneaker of scooter veel goedkoper dan normaal? Dan is de webshop vaak nep. Check de verkoper eerst en betaal niet buiten Marktplaats.',
            clipId: 'n1-w3-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Zeg altijd nee tegen geldezel-trucs',
            pillar: 'voorkomen',
            body: 'Biedt iemand makkelijk geld aan voor jouw bankrekening of pas? Dat is strafbaar als geldezel. Ook als er nul euro op staat.',
            clipId: 'n1-w3-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Zelf terugbellen en hulp vragen',
            pillar: 'handelen',
            body: 'Gebruik je familie-codewoord en bel zelf je eigen bank. Ben je toch opgelicht? Schaam je niet en vraag direct hulp aan je mentor.',
            clipId: 'n1-w3-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n1-w3-video-s1',
            text: 'Je krijgt een bericht vanaf een nieuw nummer over geld. Of iemand belt en zegt dat hij van de bank is. Ze praten rustig en maken veel haast. Geloof het niet zomaar.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Een nieuw nummer of een beller namens de bank maakt haast.' },
              { start: 10.0, end: 20.0, text: 'Geloof een stem of appje niet zomaar.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n1-w3-video-s2',
            text: 'In Nederland zijn veel mensen slachtoffer van deze trucs. De Belastingdienst krijgt ruim 160.000 meldingen per jaar. Ook krijgt 30 procent weleens een nep-appje over geld. De gemiddelde schade is ruim 2000 euro.',
            captions: [
              { start: 0.0, end: 12.0, text: 'De Belastingdienst krijgt ruim 160.000 meldingen per jaar.' },
              { start: 12.0, end: 24.0, text: 'Ook 30 procent krijgt weleens een nep-appje over geld.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n1-w3-video-s3',
            text: 'Zo blijf je veilig bij elke deal. Bel eerst zelf het oude nummer met een geheim codewoord. Leen je bankpas nooit uit voor makkelijk geld. En check elke goedkope webshop eerst.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Bel altijd zelf het oude nummer en gebruik een codewoord.' },
              { start: 12.0, end: 24.0, text: 'Leen je bankpas nooit uit en check goedkope webshops.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n1-w3-video-s4',
            text: 'Hang meteen op als iemand je pincode of bankpas vraagt. Is er spoed? Bel dan 112. Onthoud: niet gebeld betekent geen geld!',
            captions: [
              { start: 0.0, end: 10.0, text: 'Hang meteen op bij een vraag om pas of pincode.' },
              { start: 10.0, end: 20.0, text: 'Onthoud: niet gebeld betekent geen geld!' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n1-w3',
          incidentId: 'belastingdienst-phishing',
          title: 'Neppe overheids- en betaaltruc via telefoon en app',
          contextBadge: 'Privé en School',
          scenarioNl: 'Nadia krijgt eerst een nep-sms namens de Belastingdienst over een rekening. Daarna belt iemand zogenaamd van haar bank. Hij wil haar geld veilig stellen. Hij vraagt om haar bankpas en pincode. Nadia stopt op tijd.',
          timeline: [
            { step: 1, dateLabel: 'Stap 1', event: 'Nadia krijgt een nep-sms namens de Belastingdienst met haast.' },
            { step: 2, dateLabel: 'Stap 2', event: 'Kort daarna belt een oplichter zogenaamd namens haar bank.' },
            { step: 3, dateLabel: 'Stap 3', event: 'De beller vraagt om een meekijk-app en haar bankpas.' },
            { step: 4, dateLabel: 'Stap 4', event: 'Nadia hangt op en belt zelf het nummer van haar bank.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-3', 'rf-6', 'rf-7'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom weet Nadia meteen dat de beller nep is?',
              hint: 'Wat vraagt een echte bank nooit?',
              modelAnswer: 'Een echte bank vraagt nooit om een bankpas, pincode of meekijk-app.'
            },
            {
              id: 'q2',
              question: 'Wat moet je doen als iemand je bankpas wil lenen voor geld?',
              hint: 'Denk aan geldezel en hulp vragen.',
              modelAnswer: 'Ik zeg meteen nee en blokkeer die persoon. Ik vraag hulp.'
            }
          ],
          checklistTitle: 'Mijn 5 Regels tegen Online Oplichting',
          checklistItems: [
            { id: 'chk-1', text: 'Ik stuur nooit geld naar een nieuw nummer zonder terugbellen.' },
            { id: 'chk-2', text: 'Ik geef nooit mijn bankpas, pincode of inlogcode weg.' },
            { id: 'chk-3', text: 'Ik installeer nooit een meekijk-app voor een beller.' },
            { id: 'chk-4', text: 'Ik zeg altijd nee tegen makkelijk geld via mijn bankrekening.' },
            { id: 'chk-5', text: 'Bij spoed bel ik 112 en ik praat met mijn mentor.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Niet gebeld is geen geld. Bel altijd zelf het oude nummer.',
            'Een echte bank vraagt nooit om je bankpas, pincode of meekijk-app.',
            'Zeg nee tegen geldezel-trucs. Ook bij nul euro saldo is het strafbaar.'
          ],
          selfCheckPrompts: [
            'Ik durf direct op te hangen bij druk aan de telefoon.',
            'Ik weet waarom ik mijn bankpas nooit mag uitlenen.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik spreek vandaag met mijn familie een geheim codewoord af.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn werk betaal ik nooit zomaar na een vreemd telefoontje.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D Fraude-model en de korte uitlegvideo',
            'Chromebooks met koptelefoons (voorleesfunctie actief voor N1)',
            'HALT-kernpunten over geldezels en contactkaart Meldknop.nl / Slachtofferhulp'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Klassikale opener (geldezel-DM)', guidance: 'Bespreek waarom oplichters jongeren via social media benaderen en maak helder dat ook €0 saldo strafbaar is.' },
            { phase: 2, minutes: 12, werkvorm: '3D-model + video-uitleg', guidance: 'Loop stap 1 t/m 5 rustig langs: nieuw nummer, neppe bank/AnyDesk, nepshop, geldezel en terugbellen.' },
            { phase: 3, minutes: 8, werkvorm: 'Tweetallen (casus Nadia)', guidance: 'Laat tweetallen de casus beluisteren of lezen en bespreek klassikaal hoe je beleefd maar direct ophangt.' },
            { phase: 4, minutes: 15, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen Niet Gebeld = Geen Geld & Veilige Deal (≥80%).' },
            { phase: 5, minutes: 5, werkvorm: 'Reflectie & codewoord-opdracht', guidance: 'Moedig studenten aan thuis een familie-codewoord af te spreken.' }
          ],
          differentiationTips: [
            'NT2 / taalsteun: leg het woord geldezel en meekijk-app eenvoudig uit met voorbeelden.',
            'Oefen het letterlijk uitspreken van een stopzin: "Ik hang nu op en bel zelf mijn bank."',
            'Snelle studenten: laat hen een kort familie-codewoord bedenken dat niemand kan raden.'
          ],
          discussionQuestions: [
            'Waarom vinden mensen het soms moeilijk om midden in een telefoongesprek op te hangen?',
            'Waarom trappen jongeren soms in berichten over makkelijk geld verdienen via hun bankpas?',
            'Met wie kun je praten als je onder druk bent gezet om je bankpas uit te lenen?'
          ],
          caseAnswerKey: [
            'Vraag 1: Een echte bank vraagt nooit om je bankpas, pincode, inlogcodes of een meekijk-app zoals AnyDesk.',
            'Vraag 2: Direct nee zeggen, blokkeren, nooit pas of rekening uitlenen (strafbaar als geldezel, ook bij €0 saldo) en hulp vragen aan mentor, ouders of politie.'
          ],
          careNote: 'Zorgplicht geldezels en financiële schaamte: jongeren in de klas kunnen zelf benaderd zijn als geldezel of geld hebben verloren door oplichting. Dwing nooit persoonlijke financiële of scam-ervaringen af in de klas en veroordeel niemand. Benadruk dat oplichters professionele manipulators zijn en verwijs laagdrempelig naar mentor, vertrouwenspersoon, Meldknop.nl, Slachtofferhulp (0900-0101) en Politie (0900-8844) / HALT.'
        }
      },
      '2': {
        level: 2,
        week: 3,
        totalMinutes: 50,
        phaseMinutes: [6, 13, 10, 16, 5],
        introClipId: 'n2-w3-intro',
        introText: 'Welkom bij week 3 voor niveau 2. Je leert bankhelpdeskfraude, nepwebshops, heling en geldezel- of vacaturefraude ontmaskeren met Nederlandse controletools.',
        leerdoelen: [
          'Herkennen: Je doorziet bankhelpdeskfraude (AnyDesk/nepkoerier/victim coaching), hulpvraagfraude, nepwebshops, heling, geldezel-DM\'s en nepvacatures.',
          'Voorkomen: Je test keurmerken, gebruikt check.veiliginternetten.nl, politie.nl/checkdeverkoper en stopheling.nl, en spreekt een familie-codewoord af.',
          'Handelen: Je hangt direct op, belt zelf het opgeslagen nummer of je bank, belt 112 bij lopende fraude en meldt bij Fraudehelpdesk en Politie.'
        ],
        bpvContext: 'Zowel privé als op zoek naar een bijbaan of stage (via Indeed/social media) kom je nepwebshops, bankhelpdesk-bellers en geldezel-aanbiedingen tegen.',
        opener: {
          prompt: 'Een beller namens de bank zegt dat er net een hackpoging was. Hij stuurt een "veilige koerier" om je bankpas op te halen en zegt wat je tegen de bank moet liegen als die vraagt waarom je overboekt. Wat is dit?',
          options: [
            {
              id: 'opt-a',
              label: 'Bankhelpdeskfraude met victim coaching: direct ophangen, niets meegeven en bij een koerier aan de deur meteen 112 bellen.',
              feedback: 'Exact! Dit heet bankhelpdeskfraude + victim coaching. Een bank stuurt nooit een koerier en vraagt nooit om te liegen. Bij een koerier aan de deur bel je direct 112!',
              isRecommended: true
            },
            {
              id: 'opt-b',
              label: 'Een spoedprocedure van de bank; ik knip de pas doormidden behalve de chip en geef hem mee.',
              feedback: 'Levensgrote valkuil! Oplichters laten je bewust de pas naast de chip doorknippen zodat de chip gewoon blijft werken!',
              isRecommended: false
            },
            {
              id: 'opt-c',
              label: 'Ik installeer eerst AnyDesk zodat hij op mijn scherm kan laten zien dat hij echt van de bank is.',
              feedback: 'Nooit AnyDesk of TeamViewer installeren voor een beller! Daarmee geef je de oplichter volledige controle over je bankieren-scherm.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: bankhelpdeskfraude (€25,8M NVB), aankoopfraude en geldezels',
            body: 'Bankhelpdeskfraude veroorzaakte in 2025 €25,8 miljoen schade in Nederland (NVB, +€3 mln t.o.v. 2024). Typische trucs: AnyDesk installeren, een "nepkoerier" aan de deur en victim coaching (je krijgt een verhaal om tegen je eigen bank te vertellen). Ook stijgt aankoopfraude via social-media-ads (Consumentenbond 2025) en vermommen geldezel-trucs zich als makkelijke bijbanen buiten Indeed.',
            ruleRef: 'regel-2'
          },
          {
            heading: 'Voorkomen: keurmerken en Nederlandse controletools inzetten',
            body: 'Koop je online een product of tweedehands scooter? Check de verkoper via politie.nl/checkdeverkoper, controleer het serienummer op stopheling.nl (voorkom heling!) en test webshops via check.veiliginternetten.nl. Klik altijd op een keurmerklogo om te zien of het naar het echte register linkt. Gebruik een familie-codewoord tegen "hoi mam"-appjes.',
            ruleRef: 'regel-4'
          },
          {
            heading: 'Handelen: ophangen, 112 bij lopende scam en melden zonder schaamte',
            body: 'Hang direct op en bel zelf het echte nummer van je bank. Staat er een nepkoerier voor de deur of is de oplichter nu actief? Bel direct 112! Meld fraude bij de Fraudehelpdesk (088-786 73 72) en doe aangifte via politie.nl (0900-8844). Word je benaderd als geldezel? Onthoud de HALT-gevolgen: strafblad, terugbetalen, geblokkeerde rekening (tot 8 jaar EVR) en mogelijk geen VOG.',
            ruleRef: 'regel-3'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Hulpvraagfraude ("hoi mam") & codewoord',
            pillar: 'herkennen',
            body: '30% van Nederland is weleens benaderd met een "nieuw nummer"-appje (gemiddelde schade >€2.000). Bel altijd het oude opgeslagen nummer en toets jullie familie-codewoord.',
            clipId: 'n2-w3-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Bankhelpdeskfraude, AnyDesk & nepkoerier',
            pillar: 'herkennen',
            body: 'Een bank vraagt nooit om AnyDesk/TeamViewer, een kluisrekening, het doorknippen naast de chip of liegen tegen de bank (victim coaching). Hang op en bel 112 bij een koerier aan de deur.',
            clipId: 'n2-w3-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Webshop- & tweedehands-verificatiekubus',
            pillar: 'voorkomen',
            body: 'Check verkopers op politie.nl/checkdeverkoper, test verdachte links op check.veiliginternetten.nl en controleer tweedehands spullen op stopheling.nl tegen heling.',
            clipId: 'n2-w3-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Geldezel-DM & nepvacature buiten Indeed',
            pillar: 'voorkomen',
            body: 'Een "bijbaan" via WhatsApp/Telegram waarbij je betalingen doorstuurt is witwassen als geldezel — ook bij €0 saldo. Gevolgen: strafblad, schulden, EVR-blokkade en geen VOG.',
            clipId: 'n2-w3-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Onafhankelijk terugbellen & 112/Fraudehelpdesk',
            pillar: 'handelen',
            body: 'Bel altijd zelf het opgeslagen nummer of je bank, bel 112 bij een lopende scam en meld bij Fraudehelpdesk (088-786 73 72) en Politie (0900-8844).',
            clipId: 'n2-w3-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n2-w3-video-s1',
            text: 'Online fraude komt vaak rechtstreeks via je smartphone: een neppe bankmedewerker, een "hoi mam"-appje, een te goedkope social-media-webshop of een makkelijke bijbaan via DM. Oplichters spelen in op schrik én op hebzucht.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Online fraude gebruikt spoed, schrik of te mooie aanbiedingen.' },
              { start: 10.0, end: 20.0, text: 'Herken bankhelpdeskfraude, nepwebshops en geldezel-vacatures.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n2-w3-video-s2',
            text: 'In 2025 verloren Nederlanders 25,8 miljoen euro aan bankhelpdeskfraude volgens de NVB — drie miljoen meer dan een jaar eerder. Ook bij overheids- en Belastingdienst-phishing komen jaarlijks ruim 160.000 meldingen binnen, naast een sterke stijging van aankoopfraude via social-media-advertenties.',
            captions: [
              { start: 0.0, end: 12.0, text: 'NVB (2025): €25,8 miljoen schade door bankhelpdeskfraude.' },
              { start: 12.0, end: 24.0, text: '>160.000 overheidsmeldingen/jr en stijgende aankoopfraude.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n2-w3-video-s3',
            text: 'Gebruik de drie Nederlandse controlemiddelen: check.veiliginternetten.nl voor webshops, politie.nl/checkdeverkoper voor bankrekeningen en stopheling.nl tegen gestolen spullen. Spreek thuis een codewoord af en wijk nooit uit naar Telegram voor een baan via Indeed.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Gebruik check.veiliginternetten.nl, checkdeverkoper en stopheling.nl.' },
              { start: 12.0, end: 24.0, text: 'Gebruik een familie-codewoord en blijf op het officiële platform.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n2-w3-video-s4',
            text: 'Vraagt een beller om AnyDesk, je bankpas of een nepverhaal voor je bank? Hang direct op. Staat een nepkoerier aan de deur? Bel 112. Meld daarnaast altijd bij je bank, Fraudehelpdesk en Politie — zonder schaamte.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Hang direct op bij AnyDesk, pasvraag of victim coaching.' },
              { start: 10.0, end: 20.0, text: 'Bel 112 bij lopende fraude en meld bij Fraudehelpdesk & Politie.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n2-w3',
          incidentId: 'belastingdienst-phishing',
          title: 'Overheids- & bankhelpdeskfraude (€25,8M NVB) gecombineerd met nepwebshop- en geldezel-signalen',
          contextBadge: 'School & Startstage',
          scenarioNl: 'Net als bij de ruim 160.000 jaarlijkse Belastingdienst-phishingmeldingen begint veel telefoonfraude met een schrikwekkend sms\'je of mailtje. Zodra iemand schrikt, belt een "bankmedewerker" die AnyDesk wil installeren en een koerier stuurt. In 2025 liep de schade door bankhelpdeskfraude in Nederland op tot €25,8 miljoen (NVB).',
          timeline: [
            { step: 1, dateLabel: 'Stap 1 — Schrikbericht', event: 'Slachtoffer ontvangt een spoed-sms namens Belastingdienst of overheid over beslaglegging.' },
            { step: 2, dateLabel: 'Stap 2 — Spoedtelefoontje', event: 'Een zogenaamde bankhelpdesk belt met gespooft nummer en biedt aan "het geld veilig te stellen".' },
            { step: 3, dateLabel: 'Stap 3 — AnyDesk & coaching', event: 'De beller vraagt om AnyDesk, laat een pas naast de chip doorknippen en coacht wat je tegen de bank moet zeggen.' },
            { step: 4, dateLabel: 'Stap 4 — Ingrijpen', event: 'Slachtoffer herkent de rode vlaggen, hangt direct op, belt zelf de bank en belt 112 bij de nepkoerier.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-3', 'rf-8', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Wat is "victim coaching" bij bankhelpdeskfraude en waarom is dit een duidelijke rode vlag (rf-8)?',
              hint: 'Let op wat de beller je influistert om tegen je eigen bank of familie te zeggen.',
              modelAnswer: 'Bij victim coaching draagt de oplichter je op om te liegen tegen je echte bank of naasten (geheimhouding, rf-8) zodat de bankfraudedetectie de overboeking niet stopt.'
            },
            {
              id: 'q2',
              question: 'Welke drie gratis Nederlandse controletools gebruik je voordat je online een goedkope tweedehands scooter of sneaker koopt?',
              hint: 'Denk aan verkoper checken, link checken en gestolen goederen checken.',
              modelAnswer: 'politie.nl/checkdeverkoper (handelsgegevens/IBAN checken), check.veiliginternetten.nl (webshop/URL testen) en stopheling.nl (serienummer/framenummer op heling controleren).'
            },
            {
              id: 'q3',
              question: 'Waarom leidt het aannemen van een "makkelijke betaal-bijbaan" via Telegram buiten Indeed tot grote problemen — ook als er €0 op je rekening staat?',
              hint: 'Noem minstens drie HALT-gevolgen van geldezels.',
              modelAnswer: 'Je maakt je schuldig aan witwassen als geldezel (ook bij €0 saldo). Gevolgen: strafblad, gestolen geld terugbetalen, rekening geblokkeerd (tot 8 jaar EVR geen nieuwe rekening/lening) en mogelijk geen VOG voor je stage.'
            }
          ],
          checklistTitle: 'Anti-Fraude, Webshop & Geldezel Checklist (N2)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik hang direct op als een beller vraagt om AnyDesk, mijn bankpas, pincode of liegen tegen de bank.' },
            { id: 'chk-2', text: 'Ik bel direct 112 wanneer een nepkoerier voor de deur staat of fraude nu gaande is.' },
            { id: 'chk-3', text: 'Ik gebruik een familie-codewoord en bel altijd het opgeslagen oude nummer bij "hoi mam"-appjes.' },
            { id: 'chk-4', text: 'Ik check webshops en tweedehands deals met check.veiliginternetten.nl, checkdeverkoper en stopheling.nl.' },
            { id: 'chk-5', text: 'Ik blijf binnen officiële platforms (Marktplaats, Indeed, bank-app) en zeg nee tegen geldezel-DM\'s.' },
            { id: 'chk-6', text: 'Ik ken de route: bank bellen, Fraudehelpdesk (088-786 73 72) en aangifte Politie (0900-8844).' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Bankhelpdeskfraude (€25,8M NVB 2025) herken je direct aan AnyDesk, nepkoeriers en victim coaching — hang op en bel bij spoed 112.',
            'Controleer webshops en tweedehands deals met check.veiliginternetten.nl, politie.nl/checkdeverkoper en stopheling.nl.',
            'Zeg altijd nee tegen geldezel-aanbiedingen (ook bij €0 saldo: strafblad, schulden, EVR en geen VOG).'
          ],
          selfCheckPrompts: [
            'Ik herken victim coaching en durf een neppe bankmedewerker direct af te kappen.',
            'Ik weet hoe ik stopheling.nl en politie.nl/checkdeverkoper inzet voordat ik betaal.',
            'Ik kan uitleggen waarom een geldezel-bijbaan mijn toekomstige VOG en stage in gevaar brengt.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik check elke tweedehands aankoop via checkdeverkoper en stopheling.nl voordat ik overmaak.',
          stagePlaceholder: 'Bijvoorbeeld: Ik bescherm mijn VOG door nooit op dubieuze betaal-bijbanen buiten officiële vacaturesites in te gaan.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor 3D Fraude-model, NVB-cijfers (€25,8M) en live uitleg van checkdeverkoper/stopheling.nl',
            'Laptops voor Smartphone-, Webshop- & Geldezel-Check',
            'Kaart met HALT-gevolgen (strafblad, EVR, VOG) en hulpnummers'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Bankhelpdesk-opener', guidance: 'Bespreek het "pas naast de chip doorknippen"-trucje en victim coaching; vraag wanneer studenten 112 mogen bellen (lopende fraude = altijd 112!).' },
            { phase: 2, minutes: 13, werkvorm: '3D-model + video-uitleg', guidance: 'Loop alle 5 onderdelen langs en licht toe hoe een VOG-verlies bij geldezels direct een MBO-stage kan blokkeren.' },
            { phase: 3, minutes: 10, werkvorm: 'Casusanalyse in tweetallen', guidance: 'Laat studenten de 3 vragen beantwoorden en de 3 NL-controletools (check.veiliginternetten.nl, checkdeverkoper, stopheling.nl) koppelen aan situaties.' },
            { phase: 4, minutes: 16, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen Smartphone-, Webshop- & Geldezel-Check (≥80%).' },
            { phase: 5, minutes: 5, werkvorm: 'Reflectie & transfer', guidance: 'Sluit af met het opstellen van één concrete koop- en belregel.' }
          ],
          differentiationTips: [
            'Sectorlink VOG: bespreek met zorg-, veiligheids- en onderwijsstudenten concreet wat het verliezen van een VOG betekent voor hun opleiding.',
            'Snelle studenten: laat hen uitleggen waarom een geklikt keurmerklogo naar het officiële register moet leiden in plaats van een plaatje op de site zelf.',
            'Visuele steun: noteer de 3 check-URL\'s zichtbaar op het bord.'
          ],
          discussionQuestions: [
            'Waarom bellen veel slachtoffers geen 112 als er een nepkoerier voor de deur staat, terwijl dat juist wél moet?',
            'Hoe herken je dat een vacature via WhatsApp of Telegram eigenlijk een geldezel-truc is?',
            'Wat maakt een "te mooie deal" op Marktplaats potentieel strafbare heling?'
          ],
          caseAnswerKey: [
            'Vraag 1: Victim coaching = de oplichter leert je liegen tegen je bank/familie (rf-8 geheimhouding) zodat bankcontroles de fraude niet blokkeren.',
            'Vraag 2: politie.nl/checkdeverkoper, check.veiliginternetten.nl en stopheling.nl.',
            'Vraag 3: Witwassen als geldezel (ook bij €0 saldo) leidt tot strafblad, terugbetalen van gestolen geld, geblokkeerde rekening (tot 8 jr EVR) en mogelijk geen VOG.'
          ],
          careNote: 'Zorgplicht geldezels, schulden & oplichtingsschaamte: benader geldezel- en aankoopfraude altijd oordeelvrij. Vraag studenten nooit in de groep of zijzelf zijn opgelicht of ooit hun rekening hebben uitgeleend. Benadruk dat oplichters bewust druk en schaamte inzetten, en deel discreet de hulproutes: mentor/vertrouwenspersoon, Meldknop.nl, Slachtofferhulp (0900-0101), Fraudehelpdesk (088-786 73 72) en Politie (0900-8844).'
        }
      },
      '3': {
        level: 3,
        week: 3,
        totalMinutes: 55,
        phaseMinutes: [7, 14, 11, 17, 6],
        introClipId: 'n3-w3-intro',
        introText: 'Welkom bij week 3 voor niveau 3. Je leert AI-stemklonen, crypto address poisoning, rug pulls, recovery scams en zakelijke BPV-betaalfraude ontmaskeren.',
        leerdoelen: [
          'Herkennen: Je spot AI-stemklonen via golfvorm-anomalieën, ontmaskert EBA address poisoning in midden-tekens en herkent crypto rug pulls, recovery scams en zakelijke BPV-fraude.',
          'Voorkomen: Je verifieert betalingen out-of-band, controleert AFM-registers, beschermt je herstelzin (seed phrase) en test keurmerken en zakelijke verkopers.',
          'Handelen: Je verbreekt verdachte gesprekken, waarschuwt je BPV-begeleider, wijst recovery scams af en kent de EBA-herstelstappen en Nederlandse meldpunten.'
        ],
        bpvContext: 'Op je BPV-plek en privé zie je steeds vaker AI-gegenereerde stemmen, snelle crypto-beloftes en valse zakelijke betaalverzoeken.',
        opener: {
          prompt: 'Je krijgt een spraakbericht dat precies klinkt als je BPV-begeleider: "Ik sta vast bij een leverancier, maak snel €1.850 over naar dit nieuwe rekeningnummer." Wat is je eerste stap?',
          options: [
            {
              id: 'opt-a',
              label: 'Direct betalen omdat ik zijn stem duidelijk herken en hij gehaast klinkt.',
              feedback: 'Gevaarlijk! Met een paar seconden audio van social media of voicemail maakt AI een overtuigende stemkloon (voice cloning).',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Niet betalen; ik verbreek het contact en bel mijn BPV-begeleider zelf terug op het bekende zakelijke nummer (out-of-band).',
              feedback: 'Exact de juiste BPV-reactie! Out-of-band terugbellen via een onafhankelijk kanaal ontmaskert AI-stemklonen onmiddellijk.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik stuur een WhatsApp terug op hetzelfde nummer om te vragen of hij het echt is.',
              feedback: 'Als dat kanaal of nummer is overgenomen, antwoordt de oplichter gewoon zelf "ja natuurlijk". Verifieer altijd via een ander, onafhankelijk kanaal!',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: AI-voice cloning, address poisoning en recovery scams',
            body: 'AI-stemklonen en deepfake-videocalls (zoals de Arup-zaak van $25M) maken "ik hoorde zijn stem" onbetrouwbaar. Let bij crypto- en betaaltransacties op EBA address poisoning: oplichters kopiëren de eerste en laatste tekens van een wallet-adres, maar veranderen de midden-tekens! Na een verlies volgen vaak "recovery scams": nep-experts die tegen vooruitbetaling beloven je geld terug te halen.',
            ruleRef: 'regel-3'
          },
          {
            heading: 'Voorkomen: AFM-registers, seed phrase beschermen en out-of-band controle',
            body: 'Controleer financiële en crypto-aanbieders altijd vooraf in de AFM-registers (afm.nl / Checkjeaanbieder). Beloofd gegarandeerd hoog rendement wijst op een rug pull of piramidespel (rf-7). Deel je seed phrase (herstelzin) met werkelijk niemand, controleer elk adres volledig (inclusief midden-tekens) en verifieer zakelijke betalingen altijd out-of-band.',
            ruleRef: 'regel-4'
          },
          {
            heading: 'Handelen: gesprek verbreken, BPV waarschuwen en EBA-herstelroute',
            body: 'Verbreek verdachte voice- of videocalls direct, betaal niets aan recovery scammers en informeer meteen je BPV-begeleider. Toch geld of crypto verloren? Volg de EBA-herstelstappen: stop verdere overboekingen, bewaar transactie-ID\'s/hashes en chats, bel je bank, en meld bij Fraudehelpdesk (088-786 73 72), Politie (0900-8844) en AFM.',
            ruleRef: 'regel-2'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'AI-stemkloon & onnatuurlijke pausen',
            pillar: 'herkennen',
            body: 'Een stemkloon bootst toon en accent na, maar hapert vaak bij onverwachte tegenvragen of golfvorm-anomalieën. Bel de persoon altijd out-of-band terug op het bekende nummer.',
            clipId: 'n3-w3-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Bankhelpdesk, AnyDesk & Recovery Scams',
            pillar: 'herkennen',
            body: 'Weiger zowel neppe bankhelpdesks als "recovery experts" die na eerdere fraude geld vooraf vragen om je verlies terug te halen — dat is dubbele oplichting.',
            clipId: 'n3-w3-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Address Poisoning & AFM-verificatie',
            pillar: 'voorkomen',
            body: 'Controleer bij wallet-adressen en IBAN\'s niet alleen het begin en einde, maar ook de midden-tekens! Check elke beleggings- of crypto-aanbieder in het AFM-register.',
            clipId: 'n3-w3-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Seed Phrase, Rug Pulls & BPV-nepvacatures',
            pillar: 'voorkomen',
            body: 'Deel nooit je seed phrase en trap niet in gegarandeerd rendement (rug pull) of een BPV-bijbaan waar je betalingen moet doorsturen (geldezel).',
            clipId: 'n3-w3-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Out-of-band terugbelbrug & EBA-meldroute',
            pillar: 'handelen',
            body: 'Bevestig zakelijke betalingen altijd via een tweede kanaal. Bij fraude: bewaar transactiebewijs en meld bij bank, BPV-begeleider, Fraudehelpdesk, Politie en AFM.',
            clipId: 'n3-w3-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n3-w3-video-s1',
            text: 'Met AI-voice cloning en deepfakes kunnen oplichters binnen enkele seconden de stem of het gezicht van een collega of directeur namaken. Alleen op je oren of ogen vertrouwen is niet langer genoeg op de werkvloer.',
            captions: [
              { start: 0.0, end: 10.0, text: 'AI-stemklonen en deepfakes maken "ik herkende de stem" onbetrouwbaar.' },
              { start: 10.0, end: 20.0, text: 'Combinatie van AI en urgentie richt zich op BPV en financiën.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n3-w3-video-s2',
            text: 'In januari 2024 werd een medewerker van ingenieursbureau Arup in Hongkong misleid tijdens een groepsvideogesprek waarin zowel de financieel directeur als collega\'s volledige AI-deepfakes waren. De medewerker voerde 15 overboekingen uit ter waarde van ongeveer 25 miljoen dollar.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Arup (jan 2024): hele groepsvideocall bestond uit AI-deepfakes.' },
              { start: 12.0, end: 24.0, text: '15 transacties uitgevoerd t.w.v. circa $25 miljoen (HK$200 mln).' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n3-w3-video-s3',
            text: 'Bescherm je financiën met drie gewoontes: controleer bij address poisoning ook de midden-tekens van elk wallet- of rekeningadres, toets crypto-aanbieders in de AFM-registers en bewaar je seed phrase offline voor jezelf. Wijzigingen op stage verifieer je altijd out-of-band.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Check bij address poisoning altijd de midden-tekens van het adres.' },
              { start: 12.0, end: 24.0, text: 'Toets aanbieders in AFM-registers en deel nooit je seed phrase.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n3-w3-video-s4',
            text: 'Word je benaderd door een zogenaamde "recovery expert" die je verloren geld tegen betaling terughaalt? Dat is een recovery scam. Verbreek het contact, waarschuw je BPV-begeleider en meld bij bank, Fraudehelpdesk, Politie en AFM.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Weiger recovery scams: betaal nooit vooraf om verlies terug te halen.' },
              { start: 10.0, end: 20.0, text: 'Meld met transactiebewijs bij bank, Fraudehelpdesk, Politie en AFM.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n3-w3',
          incidentId: 'arup-deepfake-2024',
          title: 'Arup (2024): AI-deepfake groepscall van $25 miljoen — waarom zien en horen niet genoeg zijn',
          contextBadge: 'Stage / BPV',
          scenarioNl: 'In januari 2024 ontving een financieel medewerker van ingenieursbureau Arup eerst een phishingmail over een vertrouwelijke transactie en werd daarna uitgenodigd voor een groepsvideocall. De CFO én andere collega\'s in beeld leken levensecht, maar waren volledig met AI nagemaakt. Na de call deed de medewerker 15 overboekingen ter waarde van HK$200 miljoen (~$25 miljoen).',
          timeline: [
            { step: 1, dateLabel: 'Januari 2024 — Mail', event: 'Medewerker ontvangt een mail over een zogenaamd vertrouwelijke transactie en twijfelt terecht.' },
            { step: 2, dateLabel: 'Januari 2024 — Videocall', event: 'Om twijfel weg te nemen volgt een groepsvideogesprek met AI-deepfakes van CFO en collega\'s.' },
            { step: 3, dateLabel: 'Januari 2024 — Betalingen', event: 'Overtuigd door beeld en geluid voert de medewerker 15 transacties uit (~$25 miljoen).' },
            { step: 4, dateLabel: 'Mei 2024 — Bevestiging', event: 'Arup bevestigt het incident publiekelijk als waarschuwing voor AI-fraude op de werkvloer.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-8', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'De medewerker bij Arup twijfelde in eerste instantie over de mail. Hoe slaagden de oplichters er toch in die twijfel weg te nemen?',
              hint: 'Kijk naar het medium en de sociale bewijskracht van meerdere bekende gezichten.',
              modelAnswer: 'Door een groepsvideocall op te zetten met AI-deepfakes van zowel de CFO als meerdere collega\'s (sociale bewijskracht) in combinatie met geheimhouding (rf-8) en spoed (rf-1).'
            },
            {
              id: 'q2',
              question: 'Hoe werkt EBA address poisoning bij crypto- of IBAN-betalingen en hoe herken je het op tijd?',
              hint: 'Welk deel van het adres bekijken mensen meestal alleen?',
              modelAnswer: 'Aanvallers maken een vals adres met identieke begin- en eindtekens en zetten dat in je transactiegeschiedenis. Je herkent het alleen door ook de midden-tekens volledig te controleren en nooit blind te kopiëren uit historie.'
            },
            {
              id: 'q3',
              question: 'Waarom moet je een "recovery scam" na crypto- of betaalfraude direct afwijzen, en welke EBA/NL-route volg je wél?',
              hint: 'Denk aan dubbele afpersing/oplichting en de echte instanties.',
              modelAnswer: 'Officiële opsporingsdiensten en banken vragen nooit vooruitbetaling of je seed phrase om gestolen geld terug te halen. Bewaar transactie-hashes/bewijs, bel je bank, waarschuw BPV en meld bij Fraudehelpdesk (088-786 73 72), Politie (0900-8844) en AFM.'
            }
          ],
          checklistTitle: 'AI-Voice, Crypto & BPV-Betaalveiligheid Checklist (N3)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik vertrouw stem en video niet blind; bij geld- of wijzigingsverzoeken bel ik out-of-band terug.' },
            { id: 'chk-2', text: 'Ik controleer bij elk wallet-adres of IBAN óók de midden-tekens (anti-address poisoning).' },
            { id: 'chk-3', text: 'Ik deel mijn crypto seed phrase met niemand en bewaar hem strikt offline.' },
            { id: 'chk-4', text: 'Ik check financiële en crypto-aanbieders vooraf in het AFM-register (afm.nl).' },
            { id: 'chk-5', text: 'Ik wijs recovery scams direct af en betaal nooit vooraf om verloren geld terug te krijgen.' },
            { id: 'chk-6', text: 'Ik herken nepvacatures en geldezel-aanbiedingen die wegsturen van officiële platforms.' },
            { id: 'chk-7', text: 'Ik bewaar transactiebewijs en meld fraude direct bij BPV-begeleider, bank, Fraudehelpdesk, Politie en AFM.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'De Arup-zaak ($25M) bewijst dat AI-deepfakes en stemklonen alleen te stoppen zijn met onafhankelijke out-of-band verificatie.',
            'Controleer bij EBA address poisoning altijd de midden-tekens, toets aanbieders via de AFM en bescherm je seed phrase.',
            'Weiger recovery scams en volg direct de officiële Nederlandse meldroute zonder schaamte.'
          ],
          selfCheckPrompts: [
            'Ik weet hoe ik een verdachte voice- of videocall op mijn BPV-plek out-of-band verifieer.',
            'Ik herken address poisoning, rug pulls en recovery scams voordat ik actie onderneem.',
            'Ik durf een verdacht betaalverzoek op stage stil te leggen en mijn begeleider te waarschuwen.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik check elke beleggings- of crypto-aanbieder in het AFM-register en controleer volledige adressen.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek bevestig ik elk spoedbetaalverzoek via een eigen opgezocht intern telefoonnummer.'
        },
        teacherPlan: {
          materials: [
            'Digibord met het 3D Fraude-/AI-model en de Arup-tijdlijn',
            'Laptops voor Voice-Cloning, Nepbaan & Crypto-Scanner',
            'Voorbeeld van twee bijna identieke wallet-adressen (midden-tekens afwijkend) en AFM-check'
          ],
          phaseGuide: [
            { phase: 1, minutes: 7, werkvorm: 'Voice-clone BPV-opener', guidance: 'Laat studenten bespreken hoe eenvoudig een AI-stemkloon is te maken van een openbaar filmpje of voicemail en waarom out-of-band cruciaal is.' },
            { phase: 2, minutes: 14, werkvorm: '3D-model + Arup-video', guidance: 'Behandel voice cloning, EBA address poisoning (midden-tekens!), AFM-registers, seed phrase en recovery scams.' },
            { phase: 3, minutes: 11, werkvorm: 'Casus Arup in groepjes', guidance: 'Laat studenten de Arup-tijdlijn ontleden en de 3 vragen beantwoorden, met directe vertaling naar hun eigen BPV-praktijk.' },
            { phase: 4, minutes: 17, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen Voice-Cloning, Nepbaan & Crypto-Scanner (≥80%).' },
            { phase: 5, minutes: 6, werkvorm: 'Reflectie & transfer', guidance: 'Bespreek klassikaal hoe studenten recovery scams en financiële druk kunnen herkennen bij zichzelf én bij vrienden.' }
          ],
          differentiationTips: [
            'Economie/ICT: laat studenten een live oefening doen met twee lange hex-strings die alleen in het midden verschillen.',
            'Financieel bewustzijn: leg kort uit waarom gegarandeerd hoog rendement bij crypto altijd een waarschuwingssignaal (rf-7) is.',
            'Extra ondersteuning: vat het begrip "out-of-band" samen als "zelf een ander, bekend kanaal openen".'
          ],
          discussionQuestions: [
            'Waarom hielp de oorspronkelijke gezonde twijfel bij Arup uiteindelijk niet, en wat had wél geholpen?',
            'Waarom richten recovery scammers zich juist op mensen die al een keer zijn opgelicht?',
            'Welke afspraak zou je met je BPV-begeleider kunnen maken voor spoedverzoeken over geld of inkoop?'
          ],
          caseAnswerKey: [
            'Vraag 1: Een groepsvideocall met meerdere AI-deepfakes (sociale bewijskracht) gecombineerd met geheimhouding (rf-8) en spoed (rf-1) nam de eerste twijfel weg.',
            'Vraag 2: Bij address poisoning komen begin- en eindtekens overeen maar wijken de midden-tekens af; volledige karaktercheck en adresboek voorkomen verlies.',
            'Vraag 3: Recovery scams zijn vervolgoplichting tegen vooruitbetaling; volg de EBA/NL-route (bewijs/hashes bewaren, bank, BPV, Fraudehelpdesk, Politie, AFM).'
          ],
          careNote: 'Zorgplicht financiële schaamte, crypto-verlies & geldezels: jongeren kunnen verliezen hebben geleden door crypto-scams, nepwebshops of geldezel-druk en schamen zich daar sterk voor — precies waardoor ze kwetsbaar zijn voor recovery scams. Dwing nooit persoonlijke financiële verhalen af in de klas. Benadruk een veilige houding en deel discreet de hulproutes: mentor/vertrouwenspersoon, Meldknop.nl, Slachtofferhulp (0900-0101), Fraudehelpdesk (088-786 73 72) en Politie (0900-8844).'
        }
      },
      '4': {
        level: 4,
        week: 3,
        totalMinutes: 60,
        phaseMinutes: [8, 15, 12, 18, 7],
        introClipId: 'n4-w3-intro',
        introText: 'Welkom bij week 3 op middenkader-niveau. Je analyseert de Arup CFO-deepfake, ontwerpt organisatorische betaalbeheersing en coacht kwetsbare stagiairs zonder schaamte.',
        leerdoelen: [
          'Herkennen: Je analyseert forensisch een Arup-achtige CFO-deepfake videocall, multi-transactie address poisoning (hex & IBAN), .docm-macro\'s en recovery scams.',
          'Voorkomen: Je ontwerpt organisatorische betaalcontroles (4-ogenprincipe, out-of-band terugbelprotocol, verbod op externe AnyDesk/TeamViewer/LogMeIn en leveranciers-whitelisting).',
          'Handelen & Coachen (CS4.1.11, CS4.2.18): Je begeleidt een kwetsbare stagiair zonder schaamte (meldcultuur), legt HALT/EBA-gevolgen uit en routeert direct naar 112, bank, Politie, AFM en Fraudehelpdesk.'
        ],
        bpvContext: 'Als middenkader-professional ontwerp je fraudebestendige betaalprocedures en vang je stagiairs of junioren op wanneer zij onder financiële of sociale druk staan.',
        opener: {
          prompt: 'Een eerstejaars stagiair vertelt je in vertrouwen dat hij gisteren via Telegram een "makkelijke betaalklus" heeft aangenomen en bang is dat hij gebruikt is als geldezel. Hoe reageer je?',
          options: [
            {
              id: 'opt-a',
              label: 'Hem direct de schuld geven en dreigen met onmiddellijk ontslag zonder hulp te bieden.',
              feedback: 'Averechts! Schaamte en dreiging zorgen dat jongeren zwijgen, verder in handen van criminelen raken en eventuele bedrijfsschade verbergen.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Rustig en zonder schaamte opvangen, direct verdere overboekingen stoppen, bewijs bewaren en samen de route naar bank, vertrouwenspersoon, Politie (0900-8844) / HALT en Slachtofferhulp (0900-0101) inzetten.',
              feedback: 'Voorbeeldig leiderschap (CS4.1.11 / CS4.2.18)! Je stopt de schade direct, voorkomt vervolgafpersing en schakelt de juiste hulp- en meldpunten in.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Hem aanraden een online "fraud recovery service" te betalen om het geld terug te halen zonder de bank te bellen.',
              feedback: 'Levensgevaarlijk! Betaalde recovery services zijn vrijwel altijd vervolgscams die extra geld en gegevens aftroggelen.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: multi-vector AI-fraude (Arup $25M), hex/IBAN-poisoning en recovery scams',
            body: 'Bij geavanceerde zakelijke fraude combineren aanvallers AI-deepfake videocalls (Arup Hongkong: 15 transacties, HK$200M / ~$25M), .docm-macrofacturen, multi-transactie address poisoning (identieke begin-/eindtekens bij hex én IBAN-lookalikes) en gerichte recovery scams tegen eerdere slachtoffers. Vertrouwen op één kanaal of visuele herkenning faalt structureel.',
            ruleRef: 'regel-3'
          },
          {
            heading: 'Voorkomen: organisatorische betaalbeheersing en remote-toolverbod',
            body: 'Bouw fraudebestendige barrières in bedrijfsprocessen: een uitzonderingsloos 4-ogenprincipe met drempelbedragen, leveranciers-whitelisting voor IBAN-wijzigingen, een vast out-of-band terugbelprotocol, en een hard technisch/beleidsmatig verbod op ongeautoriseerde remote-tools (AnyDesk, TeamViewer, LogMeIn) op werkstations.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Handelen & Coachen: stagiairs opvangen en route naar 112/bank/Politie/AFM',
            body: 'Begeleid kwetsbare stagiairs en collega\'s zonder verwijt (open meldcultuur, DigComp CS4.1.11 & CS4.2.18). Leg helder de HALT- en EBA-gevolgen uit (witwassen ook bij €0 saldo, EVR-registratie tot 8 jaar, VOG-impact) en routeer direct naar 112 (bij lopende fraude), eigen bank, Fraudehelpdesk (088-786 73 72), Politie (0900-8844), AFM en Slachtofferhulp (0900-0101).',
            ruleRef: 'regel-2'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Forensische analyse: Arup CFO-deepfake',
            pillar: 'herkennen',
            body: 'Analyseer deepfake-indicatoren (lichtval, lip-sync, ontwijkende antwoorden op ad-hoc vragen) én procesafwijkingen (geheimhouding + 15 spoedtranches buiten reguliere goedkeuring).',
            clipId: 'n4-w3-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Verbod op externe AnyDesk/TeamViewer/LogMeIn',
            pillar: 'voorkomen',
            body: 'Blokkeer ongeautoriseerde remote-access tools op bedrijfs- en stage-apparaten via beleid en applicatiebeheer om bankhelpdesk- en supportfraude technisch af te kappen.',
            clipId: 'n4-w3-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Multi-transactie Hex & IBAN Audit',
            pillar: 'herkennen',
            body: 'Controleer volledige IBAN\'s en cryptografische wallet-adressen op midden-tekens via leveranciers-whitelisting en weiger .docm-macrofacturen.',
            clipId: 'n4-w3-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Stagiair coachen: HALT/EBA & anti-recovery scam',
            pillar: 'handelen',
            body: 'Vang getroffen stagiairs zonder schaamte op, blokkeer recovery scams en licht transparant de HALT/EBA-gevolgen en hulproutes toe.',
            clipId: 'n4-w3-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: '4-Ogen-Betaalbeheersing & Volledige Meldroute',
            pillar: 'voorkomen',
            body: 'Borg 4-ogenprincipe, out-of-band terugbellen en leveranciers-whitelisting; routeer incidenten direct naar 112, bank, Politie, AFM en Fraudehelpdesk.',
            clipId: 'n4-w3-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n4-w3-video-s1',
            text: 'Hoe bescherm je een hele organisatie als een aanvaller niet alleen een mail vervalst, maar een compleet directieteam in een live videocall namaakt met AI? Op middenkader-niveau lossen we dat op met procesontwerp, niet met individueel wantrouwen.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Individuele alertheid is niet genoeg tegen multi-person AI-deepfakes.' },
              { start: 10.0, end: 20.0, text: 'Organisatorische betaalbeheersing vormt de harde verdedigingslinie.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n4-w3-video-s2',
            text: 'In de Arup-zaak in Hongkong begin 2024 maakte een medewerker na een AI-deepfake groepscall in 15 transacties 200 miljoen Hongkongse dollar — ongeveer 25 miljoen Amerikaanse dollar — over. In Nederland kostte bankhelpdeskfraude in 2025 bovendien 25,8 miljoen euro.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Arup (2024): 15 transacties, HK$200M (~$25M) na deepfake-groepscall.' },
              { start: 12.0, end: 24.0, text: 'NL bankhelpdeskfraude (NVB 2025): €25,8 miljoen verlies.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n4-w3-video-s3',
            text: 'Vier organisatorische controles werken aantoonbaar: een uitzonderingsloos 4-ogenprincipe, leveranciers-whitelisting met volledige IBAN- en hex-controle, een technisch verbod op ongeautoriseerde AnyDesk of TeamViewer, en verplichte out-of-band verificatie bij elke afwijking.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Borg 4-ogen, leveranciers-whitelisting en volledige IBAN/hex-check.' },
              { start: 12.0, end: 24.0, text: 'Blokkeer externe remote-tools en handhaaf out-of-band verificatie.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n4-w3-video-s4',
            text: 'Net zo belangrijk is leiderschap: begeleid een stagiair of collega na fraude of geldezel-druk zonder schaamte, bescherm tegen recovery scams en schakel direct 112, bank, Fraudehelpdesk, Politie, AFM en Slachtofferhulp in.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Coach stagiairs en collega\'s zonder schaamte bij fraude of geldezel-druk.' },
              { start: 10.0, end: 20.0, text: 'Routeer direct naar 112, bank, Fraudehelpdesk, Politie, AFM en Slachtofferhulp.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n4-w3',
          incidentId: 'arup-deepfake-2024',
          title: 'Arup Hongkong (2024): $25M multi-person CFO-deepfake en herontwerp van betaalbeheersing',
          contextBadge: 'Organisatie & SOC',
          scenarioNl: 'In januari 2024 wisten cybercriminelen via een combinatie van phishing en een volledig met AI nagebootste groepsvideocall een medewerker van Arup in Hongkong te bewegen tot 15 transacties ter waarde van HK$200 miljoen (~$25 miljoen / £20 miljoen). Het incident toont dat klassieke "visuele of telefonische herkenning" faalt zonder harde betaalgovernance.',
          timeline: [
            { step: 1, dateLabel: 'Januari 2024 — Voorbereiding', event: 'Aanvallers verzamelen openbaar video- en audiomateriaal van de CFO en collega\'s om deepfake-modellen te trainen.' },
            { step: 2, dateLabel: 'Januari 2024 — Phishing & druk', event: 'Een eerste mail over een geheime transactie wekt achterdocht, maar introduceert urgentie en geheimhouding.' },
            { step: 3, dateLabel: 'Januari 2024 — Multi-person deepfake', event: 'In een groepsvideocall bevestigen nagebootste directieleden de opdracht; 15 betalingen (~$25M) worden uitgevoerd.' },
            { step: 4, dateLabel: 'Mei 2024 — Sectorles', event: 'Arup bevestigt het incident; financiële teams wereldwijd herzien 4-ogen-, whitelisting- en out-of-band controles.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-8', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom volstond een "even videobellen met de CFO" bij Arup niet meer als verificatiemaatregel?',
              hint: 'Denk aan AI-deepfakes én aan het verschil tussen kanaalverificatie en procesverificatie.',
              modelAnswer: 'Realtime AI-video- en stemklonen bootsen bekende personen overtuigend na; bovendien werd de call door de aanvallers zelf geïnitieerd zonder onafhankelijk out-of-band terugbelprotocol of leveranciers-whitelisting.'
            },
            {
              id: 'q2',
              question: 'Ontwerp 4 harde betaalbeheersingsmaatregelen die 15 ongeautoriseerde tranches zoals bij Arup technisch en procedureel blokkeren.',
              hint: 'Combineer 4-ogen, whitelisting, banklimieten en out-of-band codewoord/terugbellen.',
              modelAnswer: '1) Uitzonderingsloos 4-ogenprincipe met aparte fysieke/FIDO2-goedkeuring; 2) Leveranciers-whitelisting met wachttijd bij nieuwe IBAN\'s/wallets; 3) Dag- en transactielimieten met bankalert; 4) Verplicht zelf-geïnitieerd out-of-band terugbellen met vast verificatieprotocol.'
            },
            {
              id: 'q3',
              question: 'Waarom hoort een technisch verbod op externe remote-access tools (AnyDesk/TeamViewer/LogMeIn) thuis in een MBO/mkb-beveiligingsbeleid?',
              hint: 'Koppel dit aan bankhelpdeskfraude (€25,8M NVB) en beheerstandaarden.',
              modelAnswer: 'Oplichters gebruiken legale remote-tools om live mee te kijken en betalingen over te nemen; door alleen de eigen beheerde ICT-supporttool toe te staan en externe remote-tools te blokkeren, snijd je die aanvalsketen technisch af.'
            },
            {
              id: 'q4',
              question: 'Welke stappen zet je als leidinggevende/coach wanneer een stagiair onder druk staat van geldezel-ronselaars of al slachtoffer is van crypto/recovery-fraude?',
              hint: 'Focus op psychologische veiligheid, schadestop en officiële NL-meldpunten.',
              modelAnswer: 'Reageer kalm en schaamtevrij, stop directe financiële handelingen, bewaar alle chats en transactiebewijzen, wijs recovery scams af, licht HALT/EBA-gevolgen eerlijk toe en schakel samen bank, vertrouwenspersoon, Politie (0900-8844 / 112 bij spoed), Fraudehelpdesk, AFM en Slachtofferhulp (0900-0101) in.'
            }
          ],
          checklistTitle: 'Middenkader Betaalbeheersing, AI-Deepfake & Coaching Audit (N4)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik bouw een uitzonderingsloos 4-ogenprincipe met drempelbedragen in het betaalproces.' },
            { id: 'chk-2', text: 'Ik verplicht zelf-geïnitieerde out-of-band verificatie bij elke afwijkende betaalopdracht of videocall.' },
            { id: 'chk-3', text: 'Ik pas leveranciers-whitelisting en volledige hex/IBAN-midden-tekencheck toe.' },
            { id: 'chk-4', text: 'Ik blokkeer ongeautoriseerde externe remote-tools (AnyDesk, TeamViewer, LogMeIn) op werkstations.' },
            { id: 'chk-5', text: 'Ik wijs .docm-macrofacturen en betaalde recovery scams resoluut af.' },
            { id: 'chk-6', text: 'Ik coach stagiairs en collega\'s zonder schaamte bij fraude- of geldezel-signalen.' },
            { id: 'chk-7', text: 'Ik routeer incidenten direct naar 112, bank, Fraudehelpdesk, Politie, AFM en Slachtofferhulp.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Arup ($25M) en NL-bankhelpdeskfraude (€25,8M) tonen dat harde betaalbeheersing (4-ogen, whitelisting, verbod op externe remote-tools) onmisbaar is.',
            'Volledige hex/IBAN-audits en out-of-band protocollen neutraliseren zowel AI-deepfakes als address poisoning.',
            'Schaamtevrij coachen van stagiairs (HALT/EBA/meldcultuur) voorkomt vervolgschade en recovery scams.'
          ],
          selfCheckPrompts: [
            'Ik kan een concreet 4-staps betaalbeheersingsprotocol opstellen voor mijn BPV-organisatie.',
            'Ik kan uitleggen waarom applicatiebeheer tegen externe remote-tools een effectieve anti-fraudemaatregel is.',
            'Ik weet hoe ik een getroffen stagiair schaamtevrij opvang en naar de juiste Nederlandse instanties begeleid.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik hanteer volledige adrescontrole en out-of-band verificatie bij elke ongebruikelijke transactie.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek toets ik de betaalbeheersing op 4-ogen, leveranciers-whitelisting en remote-toolbeleid.'
        },
        teacherPlan: {
          materials: [
            'Digibord met de Arup-architectuuranalyse en betaalbeheersingsmatrix',
            'Laptops voor Deepfake CFO-Call, Address Poisoning & 4-Ogen-Protocol',
            'Overzicht van Nederlandse instanties (112, bank, Fraudehelpdesk, Politie, AFM, Slachtofferhulp, HALT)'
          ],
          phaseGuide: [
            { phase: 1, minutes: 8, werkvorm: 'Leiderschaps-opener (stagiair-geldezel)', guidance: 'Laat studenten in tweetallen formuleren wat hun exacte eerste drie zinnen richting de stagiair zouden zijn (zonder verwijt, wel handelingsgericht).' },
            { phase: 2, minutes: 15, werkvorm: '3D-model + Arup-video', guidance: 'Koppel AI-deepfakes, hex/IBAN address poisoning en technisch remote-toolverbod aan organisatorische betaalgovernance.' },
            { phase: 3, minutes: 12, werkvorm: 'Beleidsontwerp in groepjes', guidance: 'Groepjes ontwerpen een 1-pagina betaalprotocol dat Arup-achtige 15-tranches onmogelijk maakt.' },
            { phase: 4, minutes: 18, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten voltooien Deepfake CFO-Call, Address Poisoning & 4-Ogen-Protocol (≥80%).' },
            { phase: 5, minutes: 7, werkvorm: 'Reflectie & coachende rol', guidance: 'Sluit af met DigComp CS4.1.11 en CS4.2.18: hoe combineer je stevige controle met een veilige meldcultuur?' }
          ],
          differentiationTips: [
            'ICT-studenten: verdiep het remote-toolverbod met AppLocker/Intune-allowlisting en EDR-detectie op AnyDesk/TeamViewer.',
            'Financieel/management-studenten: verdiep functiescheiding tussen crediteurenbeheer (IBAN invoeren) en fiatteur (betaling vrijgeven).',
            'Extra ondersteuning: geef een sjabloon met de 4 vaste bouwstenen van betaalbeheersing.'
          ],
          discussionQuestions: [
            'Hoe voorkom je dat een uitzonderingsloos 4-ogenprincipe wordt ervaren als wantrouwen tegen collega\'s?',
            'Waarom falen technische detectietools alleen als medewerkers niet durven twijfelen aan een "CFO" in een videocall?',
            'Welke rol speel jij als middenkader-professional in het voorkomen dat een stagiair in een geldezel-netwerk belandt?'
          ],
          caseAnswerKey: [
            'Vraag 1: Realtime AI-deepfakes imiteren gezicht en stem overtuigend; de call was door de aanvaller geïnitieerd zonder onafhankelijk out-of-band terugbelprotocol of whitelisting.',
            'Vraag 2: Uitzonderingsloos 4-ogenprincipe + FIDO2, leveranciers-whitelisting met wachttijd, transactie-/daglimieten en zelf-geïnitieerd out-of-band terugbellen.',
            'Vraag 3: Externe remote-tools (AnyDesk/TeamViewer/LogMeIn) zijn hét instrument bij bankhelpdeskfraude (€25,8M NVB); blokkeren via applicatiebeheer stopt dit aanvalspad.',
            'Vraag 4: Schaamtevrij opvangen, transacties stoppen, bewijs bewaren, recovery scams afwijzen, HALT/EBA-gevolgen eerlijk uitleggen en samen 112/bank/vertrouwenspersoon/Politie/Fraudehelpdesk/AFM/Slachtofferhulp inschakelen.'
          ],
          careNote: 'Zorgplicht geldezels, financiële schaamte & coaching: benadruk ook op niveau 4 dat financiële druk en geldezel-ronseling midden in het mbo voorkomen. Vraag nooit om persoonlijke onthullingen in de groep. Train studenten in schaamtevrij doorverwijzen naar vertrouwenspersoon, mentor, Meldknop.nl, Slachtofferhulp (0900-0101), Fraudehelpdesk (088-786 73 72) en Politie (0900-8844) / HALT.'
        }
      }
    }
  };

  var week4 = {
    week: 4,
    slug: 'ransomware-netwerk',
    title: 'Week 4: Ransomware, Updates, Netwerken & BYOD',
    shortTitle: 'Ransomware, Wifi & BYOD',
    themeRule: 'Twijfel je? Doe het niet.',
    model3dId: 'w4',
    model3dTitle: '3D Kantoor-Netwerktopologie & Ransomware-Isolatiemodel',
    videoTitle: 'Kabel los, foto maken, nooit betalen',
    videoScenes: [
      {
        index: 1,
        id: 'w4-scene-1',
        title: 'Hoe één USB, open wifi of oude update binnenkomt',
        visualType: 'w4-hook',
        durationSec: 20,
        keyPoint: 'Updates, veilige wifi en geen onbekende USB stoppen inbraak.'
      },
      {
        index: 2,
        id: 'w4-scene-2',
        title: 'Winkels, supermarkten en scholen stil door ransomware',
        visualType: 'w4-incident',
        durationSec: 24,
        keyPoint: 'MediaMarkt, Bakker Logistiek, TU/e en Maersk/NotPetya.'
      },
      {
        index: 3,
        id: 'w4-scene-3',
        title: 'De 4 acute stappen bij een besmet scherm',
        visualType: 'w4-inspect',
        durationSec: 24,
        keyPoint: 'Kabel/wifi los, niet herstarten, foto maken, geen losgeld.'
      },
      {
        index: 4,
        id: 'w4-scene-4',
        title: 'Veilig herstellen met 3-2-1 back-up en No More Ransom',
        visualType: 'w4-action',
        durationSec: 20,
        keyPoint: 'Een losse offline back-up redt je bestanden zonder betalen.'
      }
    ],
    levels: {
      '1': {
        level: 1,
        week: 4,
        totalMinutes: 46,
        phaseMinutes: [6, 12, 8, 15, 5],
        introClipId: 'n1-w4-intro',
        introText: 'Welkom bij week 4 over veilige wifi, updates en een gijzelvirus. Je leert hoe je snel de kabel lostrekt en veilig herstelt.',
        leerdoelen: [
          'Herkennen: je ziet nep-wifi, oude updates en een gevonden USB.',
          'Voorkomen: je kiest veilige wifi en sluit je scherm af.',
          'Handelen: trek de kabel los. Maak een foto en bel hulp.'
        ],
        bpvContext: 'In de trein en op school gebruik je wifi. Bij je bijbaan werk je met een pc of kassa.',
        opener: {
          prompt: 'Je vindt een losse USB-stick op de grond bij de schoolkantine. Je bent nieuwsgierig wat erop staat. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'Ik steek de USB-stick even in een schoolcomputer om te kijken.',
              feedback: 'Niet doen! Op een gevonden USB-stick kan een gevaarlijk virus staan.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Ik sluit de USB niet aan. Ik geef hem af.',
              feedback: 'Heel goed! Zo bescherm je alle computers op school. Geef een gevonden USB altijd af bij de balie of ICT.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Ik neem hem mee naar huis voor mijn eigen laptop.',
              feedback: 'Ook thuis is dat gevaarlijk! Een virus op een USB zet jouw bestanden op slot.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: open wifi, oude updates en vreemde USB',
            body: 'Gratis open wifi in de trein of winkel kan nep zijn. Oplichters kunnen dan meekijken. Oude updates laten gaten open voor een virus. Een gevonden USB-stick kan een valstrik zijn.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Voorkomen: kies Publicroam, update op tijd en maak back-up',
            body: 'Gebruik liever Publicroam of je eigen mobiele hotspot met 4G of 5G. Installeer updates op je telefoon en laptop meteen. Bewaar een kopie van belangrijke bestanden op een losse schijf.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: kabel los, niet herstarten en foto maken',
            body: 'Zie je een scherm dat losgeld vraagt voor je bestanden? Trek meteen de internetkabel los of zet wifi uit. Zet de computer niet uit en start niet opnieuw op. Maak een foto van het scherm en bel hulp. Betaal nooit losgeld.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Kies veilige wifi zoals Publicroam',
            pillar: 'voorkomen',
            body: 'Open gratis wifi zonder slotje is onveilig voor bankieren of inloggen. Kies liever Publicroam of je eigen mobiele hotspot. Zo kijkt niemand mee.',
            clipId: 'n1-w4-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Voer updates altijd op tijd uit',
            pillar: 'voorkomen',
            body: 'Updates maken fouten dicht in je telefoon, laptop en router. Stel een update niet weken uit. Zo blijven virussen buiten de deur.',
            clipId: 'n1-w4-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Pas op met gevonden USB-sticks',
            pillar: 'herkennen',
            body: 'Steek een gevonden USB-stick nooit in een computer of laptop. Er kan een gijzelvirus op staan. Geef de stick dicht af bij de balie.',
            clipId: 'n1-w4-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Kassa besmet? Kabel los en foto maken',
            pillar: 'handelen',
            body: 'Verschijnt er een losgeldscherm op een kassa of computer? Trek meteen de netwerkkabel los. Start niet opnieuw op, maak een foto en bel ICT.',
            clipId: 'n1-w4-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Herstel veilig vanaf een losse back-up',
            pillar: 'handelen',
            body: 'Betaal nooit losgeld aan hackers. Met een veilige losse kopie kun je bestanden terugzetten. Vraag ICT om hulp bij het herstel.',
            clipId: 'n1-w4-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n1-w4-video-s1',
            text: 'Een gijzelvirus komt binnen via oude updates, nep-wifi of een vreemde USB. Het virus zet dan alle bestanden op slot. De hackers vragen daarna om losgeld.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Een gijzelvirus komt binnen via oude updates of vreemde USB.' },
              { start: 10.0, end: 20.0, text: 'Het virus zet bestanden op slot en vraagt om losgeld.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n1-w4-video-s2',
            text: 'In november 2021 gebeurde dit echt bij MediaMarkt. Een gijzelvirus zette kassa\'s en winkelcomputers op slot. Medewerkers kregen een snelle opdracht: trek de netwerkkabel uit elke kassa. Zo verspreidde het virus minder snel.',
            captions: [
              { start: 0.0, end: 12.0, text: 'MediaMarkt (nov 2021): een gijzelvirus trof kassa\'s en computers.' },
              { start: 12.0, end: 24.0, text: 'De spoedregel was: trek meteen de netwerkkabel los.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n1-w4-video-s3',
            text: 'Zie jij zo een melding op een scherm? Doe vier simpele dingen. Trek de internetkabel los of zet wifi uit. Herstart de computer niet. Maak een foto en betaal geen losgeld.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Trek kabel of wifi los en herstart de computer niet.' },
              { start: 12.0, end: 24.0, text: 'Maak een foto van het scherm en betaal geen losgeld.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n1-w4-video-s4',
            text: 'Kies veilige wifi zoals Publicroam. Doe updates op tijd en maak een losse back-up. Twijfel je over een USB of netwerk? Doe het niet!',
            captions: [
              { start: 0.0, end: 10.0, text: 'Gebruik Publicroam, voer updates uit en maak een losse back-up.' },
              { start: 10.0, end: 20.0, text: 'Twijfel je over wifi of een USB? Doe het niet!' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n1-w4',
          incidentId: 'mediamarkt-2021',
          title: 'MediaMarkt (2021): netwerkkabels uit de kassa bij gijzelvirus',
          contextBadge: 'Privé en Bijbaan',
          scenarioNl: 'Op 8 november 2021 viel een gijzelvirus MediaMarkt aan. Veel kassa\'s en winkelcomputers werkten niet meer. Klanten konden niets afhalen of ruilen. Het personeel moest meteen de kabels uit de kassa\'s trekken.',
          timeline: [
            { step: 1, dateLabel: '8 november 2021', event: 'Een gijzelvirus blokkeert kassa\'s en winkelcomputers van MediaMarkt.' },
            { step: 2, dateLabel: '8 november 2021', event: 'Het personeel krijgt de opdracht: trek meteen de netwerkkabels los.' },
            { step: 3, dateLabel: '8 november 2021', event: 'De computers mogen niet opnieuw worden opgestart.' },
            { step: 4, dateLabel: 'Dagen daarna', event: 'ICT maakt de systemen stap voor stap weer veilig.' }
          ],
          redFlagIds: ['rf-1', 'rf-3'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom moesten medewerkers meteen de netwerkkabel uit elke kassa trekken?',
              hint: 'Hoe gaat een virus van de ene computer naar de andere?',
              modelAnswer: 'Zo kan het virus niet via het netwerk naar andere computers gaan.'
            },
            {
              id: 'q2',
              question: 'Welke twee dingen doe je nadat de kabel los is?',
              hint: 'Denk aan bewijs op het scherm en aan hulp bellen.',
              modelAnswer: 'Ik maak een foto van het scherm en ik bel meteen hulp.'
            }
          ],
          checklistTitle: 'Mijn 5 Veilige Werkplek- en Wifi-Regels',
          checklistItems: [
            { id: 'chk-1', text: 'Ik gebruik Publicroam of mijn eigen hotspot in plaats van open wifi.' },
            { id: 'chk-2', text: 'Ik installeer updates op mijn telefoon en laptop op tijd.' },
            { id: 'chk-3', text: 'Ik steek nooit een gevonden USB-stick in een computer.' },
            { id: 'chk-4', text: 'Bij een gijzelvirus trek ik de kabel los. Ik maak een foto.' },
            { id: 'chk-5', text: 'Ik betaal nooit losgeld en bel direct mijn begeleider of ICT.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Kies Publicroam of hotspot, doe updates en sluit geen vreemde USB aan.',
            'Zie je een gijzelvirus? Kabel of wifi los, niet herstarten en een foto maken.',
            'Betaal nooit losgeld. Een losse back-up helpt om veilig te herstellen.'
          ],
          selfCheckPrompts: [
            'Ik weet waarom ik geen gevonden USB-stick mag aansluiten.',
            'Ik kan de eerste drie stappen bij een besmet scherm opnoemen.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik zet automatische updates aan op mijn telefoon en laptop.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn werk of stage gebruik ik nooit een onbekende USB-stick.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D Netwerk- & Kassa-isolatiemodel',
            'Chromebooks met koptelefoons (voorleesfunctie actief voor N1)',
            'Visuele kaart: Kabel los — Niet herstarten — Foto maken — Hulp bellen'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Klassikale opener (gevonden USB)', guidance: 'Laat een dummy-USB-stick zien in de klas en vraag eerlijk wie hem zou bekijken; leg simpel uit waarom dat een valstrik kan zijn.' },
            { phase: 2, minutes: 12, werkvorm: '3D-model + MediaMarkt-video', guidance: 'Loop de 5 stappen langs: Publicroam, updates, USB, kassa-kabel los en losse back-up.' },
            { phase: 3, minutes: 8, werkvorm: 'Casus MediaMarkt in tweetallen', guidance: 'Laat tweetallen de 2 vragen bespreken: waarom niet herstarten en waarom kabel eruit?' },
            { phase: 4, minutes: 15, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen Veilige Werkplek, Wifi & Updates (≥80%).' },
            { phase: 5, minutes: 5, werkvorm: 'Reflectie & transfer', guidance: 'Laat studenten één directe update- of wifi-afspraak noteren.' }
          ],
          differentiationTips: [
            'NT2 / taalsteun: gebruik naast "ransomware" steeds het duidelijke woord "gijzelvirus" en toon een echte netwerkkabel in het lokaal.',
            'Praktijkkoppeling: winkel- en horecastudenten herkennen MediaMarkt direct; vraag wat er gebeurt als de kassa op zaterdag uitvalt.',
            'Snelle studenten: laat hen uitleggen hoe je op een laptop snel wifi uitzet (vliegtuigstand).'
          ],
          discussionQuestions: [
            'Wat gebeurt er in een winkel als de kassa\'s opeens niet meer werken?',
            'Waarom klikken veel mensen updates op hun telefoon steeds weg met "later"?',
            'Waarom is het beter om het scherm aan te laten en een foto te maken in plaats van opnieuw op te starten?'
          ],
          caseAnswerKey: [
            'Vraag 1: Om te voorkomen dat het gijzelvirus zich via het netwerk verder verspreidt naar andere kassa\'s en servers.',
            'Vraag 2: Niet herstarten, een foto maken van de melding op het scherm (bewijs), geen losgeld betalen en direct ICT/leidinggevende bellen.'
          ],
          careNote: null
        }
      },
      '2': {
        level: 2,
        week: 4,
        totalMinutes: 50,
        phaseMinutes: [6, 13, 10, 16, 5],
        introClipId: 'n2-w4-intro',
        introText: 'Welkom bij week 4 voor niveau 2. Je leert hoe ransomware winkels en distributiecentra stillegt, hoe de 3-2-1 back-up werkt en hoe je een besmette werkplek direct isoleert.',
        leerdoelen: [
          'Herkennen: je herkent onveilige gast-wifi, achterstallige updates (kassa, router, deurbel) en een gevonden USB-stick op de winkelvloer.',
          'Voorkomen: je schakelt over op Publicroam/hotspot, vergrendelt schermen en stelt een offline 3-2-1 back-up in.',
          'Handelen: je koppelt een besmette kassa direct los, maakt een bewijsfoto, weigert losgeld, checkt nomoreransom.org en herstelt vanaf offline back-up.'
        ],
        bpvContext: 'In een winkel, magazijn, kantoor of zorginstelling zijn kassa\'s, routers, slimme apparaten en back-ups directe schakels in de continuïteit.',
        opener: {
          prompt: 'Je maakt altijd trouw een back-up van je stage- en schoolbestanden op een externe harde schijf die permanent in je laptop blijft zitten. Helpt die schijf tegen ransomware?',
          options: [
            {
              id: 'opt-a',
              label: 'Ja, want de bestanden staan op twee verschillende schijven tegelijk.',
              feedback: 'Helaas niet! Ransomware versleutelt óók elke aangesloten USB-schijf of gesynchroniseerde netwerkschijf. Een back-up moet losgekoppeld (offline) zijn!',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Nee, alleen een losgekoppelde offline kopie (onderdeel van de 3-2-1 regel) blijft onbereikbaar voor ransomware.',
              feedback: 'Helemaal juist! De 3-2-1 regel betekent: 3 kopieën, op 2 verschillende media, waarvan minimaal 1 offline/elders opgeslagen.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Back-ups zijn niet nodig als je een goed antivirusprogramma hebt.',
              feedback: 'Een virusscanner stopt veel, maar nooit 100% van alle nieuwe aanvallen. Zonder offline back-up ben je na een infectie alles kwijt.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: gast-wifi, IoT-updates en USB-valkuilen',
            body: 'Onveilige gast-wifi op openbare plekken maakt afluisteren mogelijk. Niet alleen laptops, maar ook kassa\'s, routers en slimme deurbellen (IoT) hebben beveiligingsupdates nodig — bij WannaCry (2017) trof één ongepatcht lek wereldwijd >230.000 pc\'s. Sluit gevonden USB-sticks op de winkelvloer nooit aan.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Voorkomen: Publicroam, privacyscherm en 3-2-1 offline back-up',
            body: 'Gebruik onderweg Publicroam (veilige publieke wifi met automatische versleuteling) of je eigen 4G/5G-hotspot. Gebruik op drukke plekken een privacyfilter en vergrendel je scherm. Bescherm bestanden met de 3-2-1 back-upregel: 3 kopieën, 2 soorten opslag en 1 kopie volledig offline losgekoppeld.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: isoleren, bewijsfoto, geen losgeld en nomoreransom.org',
            body: 'Raakt een kassa of stage-pc besmet? 1) Trek direct de netwerkkabel los en zet wifi uit; 2) Herstart niet; 3) Maak een bewijsfoto van het losgeldscherm en meld bij ICT; 4) Betaal geen losgeld (geen garantie en je financiert criminelen); 5) Check met ICT gratis ontsleuteltools op nomoreransom.org en herstel vanaf de offline 3-2-1 back-up.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Gast-wifi vs. Publicroam & Hotspot',
            pillar: 'voorkomen',
            body: 'Open gast-wifi zonder versleuteling is kwetsbaar voor meeluisteren. Schakel op school, in de trein of in een café over op Publicroam of je eigen mobiele hotspot.',
            clipId: 'n2-w4-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Updates op kassa, router en slimme deurbel (IoT)',
            pillar: 'herkennen',
            body: 'Ook routers, kassasystemen en slimme camera\'s bevatten softwarelekken. Houd firmware en besturingssystemen actueel om ransomware-inbraak voor te blijven.',
            clipId: 'n2-w4-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Gevonden USB & privacyfilter op de werkvloer',
            pillar: 'herkennen',
            body: 'Een achtergelaten USB-stick kan kwaadaardige software bevatten en hoort direct dicht bij ICT. Gebruik bij klantgegevens een schermfilter en Windows+L.',
            clipId: 'n2-w4-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Besmette kassa: isoleren, foto & nomoreransom.org',
            pillar: 'handelen',
            body: 'Koppel een besmette kassa direct los van het netwerk, herstart niet, maak een bewijsfoto, betaal geen losgeld en controleer met ICT nomoreransom.org.',
            clipId: 'n2-w4-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'De 3-2-1 offline back-upkluis',
            pillar: 'voorkomen',
            body: 'Drie kopieën, twee verschillende dragers, waarvan één losgekoppeld offline: alleen zo overleven je bestanden een ransomware-aanval en herstel je zonder losgeld.',
            clipId: 'n2-w4-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n2-w4-video-s1',
            text: 'Een ransomware-aanval op één schakel in een bedrijf kan binnen enkele uren hele winkels of schappen leegtrekken. Achterstallige updates op een server, router of kassa, open gast-wifi en gevonden USB-sticks vormen veelgebruikte ingangen.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Achterstallige updates, gast-wifi en USB-sticks zijn geliefde ingangen.' },
              { start: 10.0, end: 20.0, text: 'Ransomware raakt niet alleen ICT, maar de hele fysieke winkelvloer.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n2-w4-video-s2',
            text: 'In april 2021 legde ransomware de magazijn- en distributiesystemen van Bakker Logistiek in Zeewolde plat. Het gevolg zag heel Nederland direct in de supermarkt: dagenlang lege kaasschappen bij Albert Heijn. Eén besmet logistiek netwerk raakte miljoenen klanten.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Bakker Logistiek / Albert Heijn (apr 2021): de bekende "Kaas-hack".' },
              { start: 12.0, end: 24.0, text: 'Ransomware bij een logistieke partner zorgde voor lege kaasschappen.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n2-w4-video-s3',
            text: 'Weer ransomware met vier vaste routines: kies Publicroam of je hotspot, installeer updates op pc, router en IoT, koppel bij infectie direct de netwerkkabel los zonder te herstarten, en maak een bewijsfoto van de losgeldmelding.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Preventie: Publicroam/hotspot en updates op pc, router en IoT.' },
              { start: 12.0, end: 24.0, text: 'Crisis: kabel los, niet herstarten, bewijsfoto maken en ICT bellen.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n2-w4-video-s4',
            text: 'Betaal nooit zomaar losgeld. Controleer samen met ICT eerst gratis ontsleuteltools op nomoreransom.org en zet schone bestanden terug vanaf een losgekoppelde 3-2-1 offline back-up.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Betaal geen losgeld; check eerst nomoreransom.org met ICT.' },
              { start: 10.0, end: 20.0, text: 'Herstel veilig vanaf een losgekoppelde 3-2-1 offline back-up.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n2-w4',
          incidentId: 'bakker-logistiek-2021',
          title: 'Bakker Logistiek / Albert Heijn (2021): de "Kaas-hack" en de kracht van offline back-ups',
          contextBadge: 'Winkel & Logistiek',
          scenarioNl: 'In april 2021 trof ransomware het magazijn- en distributienetwerk van Bakker Logistiek in Zeewolde, een belangrijke vervoerder voor Albert Heijn. Doordat order- en voorraadsystemen stilvielen, stonden in heel Nederland dagenlang lege kaasschappen in de supermarkt.',
          timeline: [
            { step: 1, dateLabel: 'April 2021 — Infectie', event: 'Ransomware versleutelt logistieke en magazijnsystemen bij Bakker Logistiek in Zeewolde.' },
            { step: 2, dateLabel: 'April 2021 — Ketenstilstand', event: 'Bestellingen, vrachtbonnen en voorraadbeheer vallen stil; vrachtwagens kunnen nauwelijks geladen worden.' },
            { step: 3, dateLabel: 'April 2021 — Lege schappen', event: 'Supermarkten van Albert Heijn kampen dagenlang met lege kaas- en koelschappen.' },
            { step: 4, dateLabel: 'April 2021 — Herstel', event: 'Via handmatige noodprocedures en gefaseerde systeemheropbouw komt de levering langzaam weer op gang.' }
          ],
          redFlagIds: ['rf-1', 'rf-3'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom stonden de schappen bij Albert Heijn leeg terwijl de cyberaanval bij Bakker Logistiek plaatsvond?',
              hint: 'Denk aan ketenafhankelijkheid tussen bedrijven.',
              modelAnswer: 'Supermarkten zijn volledig afhankelijk van digitale logistieke partners voor orderverwerking en voorraadsturing; als één schakel in de keten uitvalt, stokt de hele levering.'
            },
            {
              id: 'q2',
              question: 'Leg de 3-2-1 back-upregel uit en vertel waarom de "1" (offline/elders) cruciaal is bij ransomware.',
              hint: 'Wat doet ransomware met schijven die nog met het netwerk verbonden zijn?',
              modelAnswer: '3 kopieën van je data, op 2 verschillende soorten opslag, waarvan minstens 1 losgekoppeld offline/elders. Ransomware versleutelt ook verbonden USB- en netwerkschijven; alleen een offline kopie blijft veilig.'
            },
            {
              id: 'q3',
              question: 'Waarvoor dient nomoreransom.org en welke twee acties voer je vóór die stap al uit op de werkvloer?',
              hint: 'Kijk naar de eerste reactie bij een besmette kassa of pc.',
              modelAnswer: 'Op nomoreransom.org (initiatief van o.a. Nederlandse politie en Europol) staan gratis decryptietools voor bekende ransomware-varianten. Vooraf isoleer je de pc/kassa (kabel/wifi los zonder herstart) en maak je een bewijsfoto voor ICT.'
            }
          ],
          checklistTitle: 'Winkel-, Stage- & 3-2-1 Back-up Checklist (N2)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik gebruik onderweg Publicroam of mijn eigen hotspot in plaats van open gast-wifi.' },
            { id: 'chk-2', text: 'Ik houd updates bij op laptop, telefoon, kassa, router én slimme IoT-apparaten.' },
            { id: 'chk-3', text: 'Ik sluit nooit gevonden USB-sticks aan en lever ze dicht in bij ICT.' },
            { id: 'chk-4', text: 'Ik pas de 3-2-1 back-upregel toe met minstens één losgekoppelde offline kopie.' },
            { id: 'chk-5', text: 'Bij ransomware: kabel/wifi los, niet herstarten, bewijsfoto maken en ICT alarmeren.' },
            { id: 'chk-6', text: 'Ik betaal geen losgeld en weet dat ICT gratis tools kan checken op nomoreransom.org.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'De "Kaas-hack" bij Bakker Logistiek (2021) laat zien hoe één digitale aanval de fysieke winkel- en logistieke keten stillegt.',
            'Combineer Publicroam/hotspot, tijdige updates (incl. router/IoT) en een losgekoppelde 3-2-1 offline back-up.',
            'Bij ransomware: kabel/wifi direct los, niet herstarten, bewijsfoto maken, niet betalen en nomoreransom.org + offline herstel inzetten.'
          ],
          selfCheckPrompts: [
            'Ik kan de 3-2-1 back-upregel helder uitleggen aan een collega of familielid.',
            'Ik weet het verschil tussen open gast-wifi en Publicroam.',
            'Ik ken de exacte volgorde als een kassa of stagecomputer een losgeldscherm toont.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik maak een maandelijkse offline back-up van mijn schoolwerk op een losse USB-schijf die ik daarna loskoppel.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn stageplek vraag ik hoe de noodprocedure bij een besmette kassa of pc werkt.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D Netwerk-/Kassamodel en de Bakker Logistiek-casus',
            'Laptops voor Winkel- & Stage-Crisis: Stekker Eruit & Back-up',
            'Overzichtskaart 3-2-1 back-up en nomoreransom.org'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: '3-2-1 back-up opener', guidance: 'Bespreek het misverstand dat een altijd-aangesloten USB-schijf veilig is tegen ransomware.' },
            { phase: 2, minutes: 13, werkvorm: '3D-model + video-uitleg', guidance: 'Loop alle 5 hotspots langs inclusief IoT-updates (router/deurbel), Publicroam en het 4-stappen isolatieprotocol.' },
            { phase: 3, minutes: 10, werkvorm: 'Casus Bakker Logistiek', guidance: 'Laat tweetallen de keteneffecten van de Kaas-hack analyseren (vergelijk eventueel kort met Ahold Delhaize 2026).' },
            { phase: 4, minutes: 16, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten voltooien Winkel- & Stage-Crisis: Stekker Eruit & Back-up (≥80%).' },
            { phase: 5, minutes: 5, werkvorm: 'Reflectie & transfer', guidance: 'Inventariseer welke studenten nu al een offline kopie van hun belangrijkste opleidingbestanden hebben.' }
          ],
          differentiationTips: [
            'Logistiek/retail-studenten: bespreek hoe handmatige noodprocedures werken als voorraadsystemen wegvallen.',
            'Snelle studenten: laat hen opzoeken/benoemen welke 3 slimme apparaten thuis (router, deurbel, tv) óók updates nodig hebben.',
            'Extra ondersteuning: teken de 3-2-1 regel visueel op het bord (3 kopieën → 2 media → 1 losgekoppeld).'
          ],
          discussionQuestions: [
            'Waarom denken veel mensen dat ransomware alleen grote banken of ICT-bedrijven raakt?',
            'Waarom adviseert de politie om geen losgeld te betalen en eerst op nomoreransom.org te kijken?',
            'Welke bestanden op jouw laptop zou je echt niet kwijt willen als hij vandaag versleuteld raakt?'
          ],
          caseAnswerKey: [
            'Vraag 1: Ketenafhankelijkheid: Albert Heijn leunt op digitale voorraad- en distributiesystemen van Bakker Logistiek.',
            'Vraag 2: 3 kopieën, 2 verschillende opslagmedia, 1 offline/elders — omdat ransomware ook aangesloten netwerk- en USB-schijven versleutelt.',
            'Vraag 3: nomoreransom.org biedt gratis decryptietools van politie/Europol; eerst kabel/wifi los (niet herstarten) en een bewijsfoto maken voor ICT.'
          ],
          careNote: null
        }
      },
      '3': {
        level: 3,
        week: 4,
        totalMinutes: 55,
        phaseMinutes: [7, 14, 11, 17, 6],
        introClipId: 'n3-w4-intro',
        introText: 'Welkom bij week 4 voor niveau 3. Je leert BYOD-risico\'s, Evil Twin-wifi en multi-node ransomware-isolatie beheersen, geïnspireerd op de preventieve shutdown van TU Eindhoven.',
        leerdoelen: [
          'Herkennen: je signaleert BYOD-risico\'s (1-op-4 werkgevers), Evil Twin-wifi, wachtwoordnotities, USB-baiting en recovery scams.',
          'Voorkomen: je combineert Publicroam/hotspot met bedrijfs-VPN, privacyfilter, clean desk, IoT-updates en een offline 3-2-1 back-up.',
          'Handelen: je isoleert meerdere knooppunten tijdens een ransomware-uitbraak, schakelt over op TU/e out-of-band Signal/WhatsApp-communicatie en herstelt veilig via nomoreransom.org & 3-2-1 back-up.'
        ],
        bpvContext: 'Op je BPV-plek gebruik je soms eigen apparaten (BYOD) en werk je samen op een bedrijfsnetwerk waar snel isoleren en buiten-band communiceren cruciaal zijn.',
        opener: {
          prompt: 'Op je BPV-plek valt plots het bedrijfsnetwerk uit door verdachte ransomware-activiteit. Je wilt collega\'s waarschuwen, maar bedrijfsmail en Teams draaien op datzelfde netwerk. Hoe communiceer je?',
          options: [
            {
              id: 'opt-a',
              label: 'Gewoon blijven mailen en Teams-berichten sturen tot het netwerk weer terugkomt.',
              feedback: 'Gevaarlijk en zinloos: als het netwerk platligt of aanvallers meelezen in je mail/Teams, bereik je niemand of verraad je juist jullie tegenmaatregelen!',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Direct overschakelen op een vooraf afgesproken out-of-band kanaal (zoals Signal of WhatsApp op 4G/5G), precies zoals TU Eindhoven deed in januari 2025.',
              feedback: 'Professioneel crisismanagement! Out-of-band communicatie via mobiele data (Signal/WhatsApp) blijft werken en blijft buiten zicht van aanvallers op het interne netwerk.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Alle computers uitzetten en met de persoonlijke USB-stick bestanden van collega\'s kopiëren.',
              feedback: 'Niet doen! Computers hard uitzetten wist geheugensporen (RAM), en USB-sticks verspreiden ransomware juist naar schone apparaten.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: BYOD-gaten (1-op-4), Evil Twin-wifi en dubbele afpersing',
            body: 'Slechts 1 op de 4 werkgevers heeft een duidelijk BYOD-beleid (Alert Online), terwijl veel studenten en medewerkers privé-telefoons of laptops op stage gebruiken. Let ook op Evil Twin-wifi (een nep-toegangspunt met dezelfde naam als de echte wifi), wachtwoordnotities op bureaus, USB-baiting en dubbele afpersing (ransomware versleutelt én dreigt gestolen data te publiceren).',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Voorkomen: Publicroam + VPN, Clean Desk, patching en 3-2-1 back-up',
            body: 'Werk onderweg of op externe BPV-locaties via Publicroam of eigen hotspot in combinatie met de bedrijfs-VPN. Houd een clean desk aan (geen wachtwoordbriefjes, privacyfilter bij gevoelige schermen), patch werkstations en IoT-apparatuur direct en onderhoud een geteste offline 3-2-1 back-up.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: multi-node isolatie, TU/e out-of-band communicatie en schoon herstel',
            body: 'Bij een uitbraak (zoals bij VDL Groep over 105 bedrijven of TU Eindhoven in jan 2025) telt elke minuut: isoleer direct alle verdachte knooppunten van het netwerk (niet herstarten), schakel over op out-of-band crisiscommunicatie (Signal/WhatsApp op mobiele data), weiger dubbele afpersing en recovery scams, check nomoreransom.org en herstel gecontroleerd vanuit de offline 3-2-1 back-up.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Evil Twin-wifi vs. Publicroam + Bedrijfs-VPN',
            pillar: 'voorkomen',
            body: 'Een Evil Twin kopieert een vertrouwde wifinaam om inlogverkeer te onderscheppen. Combineer Publicroam of 4G/5G-hotspot altijd met de bedrijfs-VPN voor versleuteld verkeer.',
            clipId: 'n3-w4-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Patch-poort, Router & IoT-updates',
            pillar: 'voorkomen',
            body: 'Verouderde routers, printers en netwerkdiensten bieden aanvallers toegang tot het hele BPV-netwerk. Controleer regelmatig op openstaande beveiligingspatches.',
            clipId: 'n3-w4-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'BYOD-werkplek (1-op-4), Clean Desk & USB-baiting',
            pillar: 'herkennen',
            body: 'Omdat slechts 1 op de 4 werkgevers een BYOD-beleid heeft, moet je zelf privé en stage strikt scheiden: geen klantdata op privé-telefoon, geen post-its en geen gevonden USB\'s.',
            clipId: 'n3-w4-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Multi-node isolatie & TU/e Out-of-Band (Signal/WhatsApp)',
            pillar: 'handelen',
            body: 'Isoleer verdachte werkstations en netwerksegmenten direct, bewaar RAM-sporen (niet herstarten) en coördineer crisisstappen via out-of-band Signal/WhatsApp.',
            clipId: 'n3-w4-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Dubbele afpersing weerstaan & 3-2-1 herstel',
            pillar: 'handelen',
            body: 'Weiger zowel losgeld bij dubbele afpersing als betaalde recovery scams; check nomoreransom.org en herstel stap voor stap vanaf de geteste offline 3-2-1 back-up.',
            clipId: 'n3-w4-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n3-w4-video-s1',
            text: 'Wist je dat slechts 1 op de 4 werkgevers een officieel BYOD-beleid heeft voor eigen telefoons en laptops? Gecombineerd met Evil Twin-wifi, USB-baiting en uitgestelde patches ontstaat zo een kwetsbare BPV-werkplek.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Slechts 1 op de 4 werkgevers heeft een BYOD-beleid (Alert Online).' },
              { start: 10.0, end: 20.0, text: 'Evil Twin-wifi, USB-baiting en gemiste patches openen bedrijfsnetwerken.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n3-w4-video-s2',
            text: 'In de nacht van 11 januari 2025 ontdekte de TU Eindhoven verdachte activiteit en trok preventief direct de stekker uit het hele netwerk. Circa 14.000 studenten en 4.700 medewerkers zaten ruim een week zonder ICT, maar een veel grotere ramp werd voorkomen. Crisiscommunicatie verliep out-of-band via Signal en WhatsApp.',
            captions: [
              { start: 0.0, end: 12.0, text: 'TU Eindhoven (11 jan 2025): preventieve netwerk-shutdown voorkwam erger.' },
              { start: 12.0, end: 24.0, text: '~14.000 studenten & ~4.700 medewerkers ~1 week offline; crisis via Signal/WhatsApp.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n3-w4-video-s3',
            text: 'Bescherm je BPV-werkplek met Publicroam plus bedrijfs-VPN, een clean desk met privacyfilter en strakke BYOD-scheiding. Bij een uitbraak isoleer je direct alle getroffen knooppunten zonder te herstarten en communiceer je out-of-band.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Werk via Publicroam + VPN, clean desk en strakke BYOD-scheiding.' },
              { start: 12.0, end: 24.0, text: 'Isoleer knooppunten direct en communiceer out-of-band via Signal/WhatsApp.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n3-w4-video-s4',
            text: 'Zie ook VDL Groep (105 werkmaatschappijen een maand ontregeld): voorbereiding bepaalt je herstelsnelheid. Weiger dubbele afpersing en recovery scams, check nomoreransom.org en herstel gecontroleerd vanuit je offline 3-2-1 back-up.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Weiger losgeld bij dubbele afpersing en trap niet in recovery scams.' },
              { start: 10.0, end: 20.0, text: 'Check nomoreransom.org en herstel vanuit je offline 3-2-1 back-up.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n3-w4',
          incidentId: 'tue-2025',
          title: 'TU Eindhoven (11 januari 2025): preventieve netwerk-shutdown en out-of-band crisiscommunicatie',
          contextBadge: 'Stage / BPV',
          scenarioNl: 'In de nacht van 11 januari 2025 signaleerden beheerders van de Technische Universiteit Eindhoven verdachte activiteit op het netwerk. Uit voorzorg trok de universiteit direct de stekker uit het hele netwerk. Circa 14.000 studenten en 4.700 medewerkers hadden ruim een week geen toegang tot ICT-systemen (hervat vanaf 20 januari 2025), maar versleuteling en grootschalige schade werden voorkomen.',
          timeline: [
            { step: 1, dateLabel: 'Nacht 11 jan 2025', event: 'Beveiligingsteams detecteren verdachte activiteit op het TU/e-netwerk.' },
            { step: 2, dateLabel: '11 januari 2025', event: 'Besluit tot preventieve shutdown: het volledige netwerk wordt afgesloten om uitbreiding te stoppen.' },
            { step: 3, dateLabel: '11–19 jan 2025', event: 'Onderwijs en werk liggen grotendeels stil; crisiscommunicatie verloopt out-of-band via Signal en WhatsApp.' },
            { step: 4, dateLabel: '20 januari 2025', event: 'Na grondige controle en wachtwoordherstel worden systemen gefaseerd en veilig hervat.' }
          ],
          redFlagIds: ['rf-1', 'rf-3'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom was het preventief afsluiten van het netwerk bij TU Eindhoven — ondanks een week hinder voor ~18.700 mensen — toch een verstandig besluit?',
              hint: 'Vergelijk een week geplande isolatie met de gevolgen bij Hof van Twente (~2 jaar) of VDL (105 bedrijven).',
              modelAnswer: 'Door razendsnel te isoleren nog voordat ransomware alles kon versleutelen en back-ups kon vernietigen, voorkwam de TU/e maandenlange uitval, dataverlies en miljoenen aan herstelkosten.'
            },
            {
              id: 'q2',
              question: 'Waarom koos TU Eindhoven tijdens de netwerk-shutdown voor crisiscommunicatie via Signal/WhatsApp (out-of-band)?',
              hint: 'Wat werkt niet meer — en is mogelijk onveilig — tijdens een netwerkinbraak?',
              modelAnswer: 'Interne e-mail, intranet en telefonie via het bedrijfsnetwerk zijn offline of mogelijk door aanvallers meegelezen; een onafhankelijk mobiel kanaal (Signal/WhatsApp) blijft beschikbaar en vertrouwelijk.'
            },
            {
              id: 'q3',
              question: 'Slechts 1 op de 4 werkgevers heeft een BYOD-beleid. Welke drie concrete afspraken maak jij als BPV-student voor je eigen telefoon of laptop op stage?',
              hint: 'Denk aan data-scheiding, wifi/VPN en updates/schermvergrendeling.',
              modelAnswer: '1) Geen vertrouwelijke klant- of bedrijfsdata lokaal op mijn privé-apparaat opslaan; 2) Alleen via Publicroam/hotspot + bedrijfs-VPN verbinden en nooit op open gast-wifi; 3) Automatische updates, sterke pincode/biometrie en clean desk/privacyfilter handhaven.'
            }
          ],
          checklistTitle: 'BPV Netwerk-, BYOD- & Crisis-Isolatie Checklist (N3)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik combineer Publicroam of mobiele hotspot altijd met de bedrijfs-VPN (anti-Evil Twin).' },
            { id: 'chk-2', text: 'Ik houd een clean desk aan, gebruik een privacyfilter en vergrendel direct met Windows+L.' },
            { id: 'chk-3', text: 'Ik scheid privé en BPV strak op eigen apparaten (BYOD — ook als beleid nog ontbreekt).' },
            { id: 'chk-4', text: 'Ik lever gevonden USB-sticks dicht in bij ICT en voer OS- en IoT-updates direct uit.' },
            { id: 'chk-5', text: 'Bij een uitbraak isoleer ik meerdere knooppunten zonder te herstarten en maak bewijsfoto\'s.' },
            { id: 'chk-6', text: 'Ik schakel bij netwerkuitval over op afgesproken out-of-band communicatie (Signal/WhatsApp).' },
            { id: 'chk-7', text: 'Ik weiger dubbele afpersing en recovery scams en herstel via nomoreransom.org & offline 3-2-1 back-up.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'TU Eindhoven (jan 2025) toont de waarde van vroegtijdige isolatie én vooraf afgesproken out-of-band communicatie (Signal/WhatsApp).',
            'Omdat slechts 1 op de 4 werkgevers een BYOD-beleid heeft, vraagt veilig werken op stage om eigen discipline (VPN, clean desk, updates).',
            'Weiger dubbele afpersing en recovery scams; herstel gecontroleerd met nomoreransom.org en een offline 3-2-1 back-up.'
          ],
          selfCheckPrompts: [
            'Ik weet waarom out-of-band communicatie onmisbaar is tijdens een netwerkincident.',
            'Ik herken het verschil tussen legitieme wifi en een Evil Twin en zet mijn VPN correct in.',
            'Ik weet hoe ik privé- en BPV-gegevens scheid als mijn stagebedrijf geen BYOD-beleid heeft.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik controleer of mijn wifi-instellingen automatisch verbinden met open netwerken blokkeren.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek vraag ik na wat het BYOD-beleid en het out-of-band noodkanaal zijn.'
        },
        teacherPlan: {
          materials: [
            'Digibord met het 3D Netwerktopologie-model en de TU/e 2025-tijdlijn',
            'Laptops voor BYOD-Werkplek, Patch-Lab & Ransomware-Isolatie',
            'Alert Online Spiekbriefje BYOD (kerncijfer 1-op-4 werkgevers)'
          ],
          phaseGuide: [
            { phase: 1, minutes: 7, werkvorm: 'Out-of-band crisis-opener', guidance: 'Vraag studenten hoe zij hun stagebegeleider bereiken als e-mail, Teams én vaste telefonie ineens uitvallen.' },
            { phase: 2, minutes: 14, werkvorm: '3D-model + TU/e-video', guidance: 'Behandel Evil Twin + VPN, BYOD 1-op-4, multi-node isolatie, dubbele afpersing en de keuze van TU Eindhoven.' },
            { phase: 3, minutes: 11, werkvorm: 'Casusanalyse TU Eindhoven', guidance: 'Groepjes vergelijken preventieve shutdown (~1 week) met ongecontroleerde versleuteling (VDL 1 maand / Hof van Twente 2 jaar).' },
            { phase: 4, minutes: 17, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten spelen BYOD-Werkplek, Patch-Lab & Ransomware-Isolatie (≥80%).' },
            { phase: 5, minutes: 6, werkvorm: 'BPV-transfer', guidance: 'Laat studenten één concrete vraag formuleren die zij komende week op hun BPV stellen over BYOD of noodcommunicatie.' }
          ],
          differentiationTips: [
            'ICT/Techniek: verdiep hoe een Evil Twin-access point werkt en waarom een VPN-tunnel verkeer daaroverheen beschermt.',
            'Zorg/Zakelijke dienstverlening: focus op BYOD (foto\'s/appjes met cliëntdata op privé-telefoon = verboden!).',
            'Extra ondersteuning: schrijf de 4 crisiskernwoorden op het bord: Isoleren — Niet herstarten — Out-of-band — Offline 3-2-1.'
          ],
          discussionQuestions: [
            'Waarom wachten sommige bedrijven te lang met het afsluiten van hun netwerk tijdens een verdachte melding?',
            'Welke risico\'s ontstaan wanneer stagiairs zonder BYOD-beleid werkfoto\'s of klantgegevens op hun privételefoon opslaan?',
            'Waarom maakt "dubbele afpersing" (dreigen met datapublicatie) het betalen van losgeld niet ineens zinvol?'
          ],
          caseAnswerKey: [
            'Vraag 1: Snel preventief isoleren voorkwam volledige versleuteling, back-upvernietiging en maandenlange uitval (~1 week i.p.v. maanden/jaren).',
            'Vraag 2: Interne mail/Teams zijn offline of mogelijk gecompromitteerd; Signal/WhatsApp over mobiele data blijft beschikbaar en buiten zicht van de aanvaller.',
            'Vraag 3: Geen klantdata op privé-apparaat, alleen Publicroam/hotspot + bedrijfs-VPN, en strakke updates + schermvergrendeling/privacyfilter.'
          ],
          careNote: null
        }
      },
      '4': {
        level: 4,
        week: 4,
        totalMinutes: 60,
        phaseMinutes: [8, 15, 12, 18, 7],
        introClipId: 'n4-w4-intro',
        introText: 'Welkom bij week 4 op SOC- en architectuurniveau. Je auditeert SMBv1- en ketenrisico\'s zoals NotPetya, voert VLAN-segmentatie en air-gapped 3-2-1 uit en borgt de AVG 72-uursmeldplicht.',
        leerdoelen: [
          'Herkennen: je auditeert SMBv1/MS17-010-risico\'s, verouderde ketencomponenten (DigiNotar/NotPetya), BYOD-gaten (1-op-4) en dubbele afpersing.',
          'Voorkomen: je richt MDM/BYOD-beleid, VPN+Publicroam, Clean Desk, USB-quarantaine en een air-gapped 3-2-1 kluis in.',
          'Handelen: je voert SOC VLAN-segmentatie uit onder actieve lateral movement, coacht collega\'s via TU/e out-of-band comms zonder schaamte en activeert tijdig de AVG 72-uurs AP-meldplicht.'
        ],
        bpvContext: 'Op middenkader- en SOC-niveau ontwerp je netwerksegmentatie, patch-governance, MDM/BYOD-beheer en forensische containment tijdens actieve lateral movement.',
        opener: {
          prompt: 'Je SOC-monitor detecteert actieve lateral movement via SMB vanuit een besmette leveranciersupdate. Een afdelingsmanager roept: "Start alle servers nu hard opnieuw op, dan zijn we ervan af!" Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'De servers direct hard herstarten zoals de manager vraagt om de productie snel te hervatten.',
              feedback: 'Kritieke fout! Hard herstarten vernietigt vluchtig RAM-bewijs (encryptiesleutels/IOC\'s) en kan boot-sector wipers zoals NotPetya juist activeren!',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Direct VLAN-segmentatie / netwerkisolatie toepassen met RAM-behoud, out-of-band crisisteam (Signal) activeren en de AVG 72-uurs AP-klok starten.',
              feedback: 'SOC-handboek perfect uitgevoerd! VLAN-isolatie stopt lateral movement direct, RAM blijft behouden voor forensisch onderzoek en de juridische AVG-klok loopt vanaf minuut één.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Eerst 48 uur observeren welke servers precies besmet raken voordat je netwerksegmenten afsluit.',
              feedback: 'Fataal bij worm-achtige verspreiding zoals WannaCry of NotPetya: binnen enkele minuten zijn duizenden werkstations en servers onherstelbaar verloren.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen: SMBv1/MS17-010, supply-chain ketens (NotPetya/DigiNotar) en dubbele afpersing',
            body: 'WannaCry (12 mei 2017, SMBv1-lek MS17-010 twee maanden ná Microsofts patch, >230.000 pc\'s) en NotPetya bij Maersk/APM Terminals Rotterdam (27 jun 2017, gekaapte M.E.Doc-update + SMBv1, 4.000 servers en 45.000 pc\'s, €256M schade) bewijzen dat één ongepatchte dienst of gecompromitteerde ketenpartner (zie ook DigiNotar 2011 en Ahold Delhaize okt 2026 ~€250M omzetimpact) razendsnel tot totale uitval leidt.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Voorkomen: MDM/BYOD-beleid, netwerksegmentatie en air-gapped/immutable 3-2-1 kluis',
            body: 'Sluit BYOD-gaten (slechts 1 op de 4 werkgevers heeft beleid) met MDM-containers en app-beheer, blokkeer legacy-protocollen zoals SMBv1, dwing USB-quarantaine en VPN+Publicroam af, en beveilig back-ups in een air-gapped of immutable 3-2-1 kluis waar zelfs een gehackt domeinbeheerdersaccount niets kan wissen.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: SOC VLAN-containment, RAM-behoud, out-of-band coaching en AVG 72u AP',
            body: 'Bij actieve lateral movement: isoleer direct op VLAN-/switchniveau zonder servers blind te herstarten (RAM-behoud voor forensische triage), communiceer en coach collega\'s schaamtevrij via out-of-band kanalen (TU/e-model), toets decryptie via nomoreransom.org, herstel gefaseerd vanuit air-gapped back-ups en activeer direct de AVG 72-uursmeldplicht bij de AP zodra persoonsgegevens versleuteld of geëxfiltreerd zijn.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Zero-Trust toegang: Publicroam + VPN + VLAN',
            pillar: 'voorkomen',
            body: 'Scheid gast-, kassa-, werkstation- en servernetwerken strikt in afzonderlijke VLAN\'s met firewallregels, zodat een inbraak op één endpoint geen vrij spel krijgt.',
            clipId: 'n4-w4-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'SMBv1 uitschakelen, Patch-SLA & Ketenrisico',
            pillar: 'herkennen',
            body: 'Schakel verouderde protocollen zoals SMBv1 uit, handhaaf strakke patch-SLA\'s (MS17-010) en valideer software-updates van ketenleveranciers (les uit NotPetya & DigiNotar).',
            clipId: 'n4-w4-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'BYOD MDM-beheer, Clean Desk & USB-quarantaine',
            pillar: 'voorkomen',
            body: 'Dicht het 1-op-4 BYOD-gat met MDM-beleid en gecontroleerde werkcontainers, blokkeer onbekende USB-poorten technisch en handhaaf een clean desk.',
            clipId: 'n4-w4-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'SOC VLAN-Containment, RAM-behoud & Out-of-Band',
            pillar: 'handelen',
            body: 'Isoleer getroffen VLAN\'s direct onder actieve lateral movement, behoud RAM voor forensisch onderzoek en stuur/coach teams schaamtevrij via out-of-band Signal.',
            clipId: 'n4-w4-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Air-Gapped 3-2-1 Kluis & AVG 72u AP-Meldplicht',
            pillar: 'handelen',
            body: 'Herstel gefaseerd vanuit een air-gapped/immutable 3-2-1 back-up, check nomoreransom.org en meld versleuteling of exfiltratie van persoonsgegevens binnen 72 uur bij de AP.',
            clipId: 'n4-w4-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n4-w4-video-s1',
            text: 'Op SOC- en middenkader-niveau kan één gekaapte leveranciersupdate of één open SMBv1-poort binnen minuten een wereldwijde keten platleggen. Zonder netwerksegmentatie en air-gapped back-ups wordt een incident razendsnel existentieel.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Eén supply-chain lek of SMBv1-poort verspreidt zich binnen minuten.' },
              { start: 10.0, end: 20.0, text: 'Segmentatie en air-gapped back-ups voorkomen totale uitval.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n4-w4-video-s2',
            text: 'Op 27 juni 2017 trof de wiper NotPetya via een gekaapte update van M.E.Doc en SMBv1 onder meer Maersk en APM Terminals in Rotterdam. Containerterminals vielen stil; Maersk moest 4.000 servers en 45.000 pc\'s in tien dagen herinstalleren met schade tot 256 miljoen euro — vergelijkbaar met de latere impact bij Ahold Delhaize in 2026.',
            captions: [
              { start: 0.0, end: 12.0, text: 'NotPetya / Maersk Rotterdam (2017): gekaapte M.E.Doc-update + SMBv1.' },
              { start: 12.0, end: 24.0, text: '4.000 servers & 45.000 pc\'s hersteld; schade tot €256 miljoen.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n4-w4-video-s3',
            text: 'Ontwerp weerbaarheid in lagen: schakel SMBv1 uit, pas MDM-beheer toe op BYOD-apparaten, scheid kritieke netwerken met VLAN-segmentatie en bewaar back-ups in een air-gapped of immutable 3-2-1 kluis.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Schakel SMBv1 uit, pas MDM/BYOD toe en segmenteer met VLAN\'s.' },
              { start: 12.0, end: 24.0, text: 'Borg herstel via een air-gapped of immutable 3-2-1 back-upkluis.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n4-w4-video-s4',
            text: 'Tijdens actieve lateral movement voer je direct VLAN-containment uit met behoud van RAM, schakel je naar out-of-band crisiscommunicatie zonder schaamte en activeer je tijdig de wettelijke AVG 72-uursmeldplicht bij de Autoriteit Persoonsgegevens.',
            captions: [
              { start: 0.0, end: 10.0, text: 'SOC-crisis: VLAN-isolatie, RAM-behoud en out-of-band coachen.' },
              { start: 10.0, end: 20.0, text: 'Start de AVG 72-uurs AP-meldplicht zodra persoonsgegevens geraakt zijn.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n4-w4',
          incidentId: 'notpetya-maersk-2017',
          title: 'NotPetya — Maersk & APM Terminals Rotterdam (2017): supply-chain wiper en €256M schade',
          contextBadge: 'Organisatie & SOC',
          scenarioNl: 'Op 27 juni 2017 verspreidde de destructieve wiper NotPetya zich via een gekaapte update van het Oekraïense boekhoudpakket M.E.Doc en het Windows SMBv1-lek (MS17-010). Ook APM Terminals in de Rotterdamse haven viel direct stil. Maersk moest in 10 dagen 4.000 servers en 45.000 pc\'s opnieuw opbouwen; de financiële schade liep op tot €256 miljoen.',
          timeline: [
            { step: 1, dateLabel: '14 maart 2017', event: 'Microsoft brengt patch MS17-010 uit tegen het SMBv1-lek (later misbruikt door WannaCry en NotPetya).' },
            { step: 2, dateLabel: '27 juni 2017', event: 'Een gekaapte M.E.Doc-software-update installeert NotPetya; via SMBv1 en gestolen beheerdersgegevens valt het wereldwijde netwerk binnen minuten uit.' },
            { step: 3, dateLabel: '27 juni – begin juli 2017', event: 'Containerterminals in Rotterdam liggen stil; een enkel offline domeincontroller-exemplaar in Ghana redt het Active Directory-herstel.' },
            { step: 4, dateLabel: 'Juli 2017', event: 'In 10 dagen worden 4.000 servers en 45.000 pc\'s opnieuw ingericht; totale schade loopt op tot €256 miljoen.' }
          ],
          redFlagIds: ['rf-1', 'rf-3'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Welke twee kwetsbaarheden combineerde NotPetya om vanuit één Oekraïens boekhoudkantoor de Rotterdamse haven stil te leggen?',
              hint: 'Kijk naar de instapvector (leverancier) én de interne verspreiding (netwerk/protocol).',
              modelAnswer: 'Een supply-chain aanval via de gekaapte M.E.Doc-update als instapvector, gecombineerd met ongepatchte SMBv1/MS17-010-systemen en vlakke netwerkstructuur (gebrek aan VLAN-segmentatie) voor razendsnelle lateral movement.'
            },
            {
              id: 'q2',
              question: 'Waarom is een "air-gapped" of "immutable" 3-2-1 back-up essentieel tegen zowel wipers (NotPetya) als moderne dubbele afpersing?',
              hint: 'Wat gebeurt er als een aanvaller domeinbeheerdersrechten bemachtigt?',
              modelAnswer: 'Met domeinbeheerdersrechten wissen aanvallers online back-ups en snapshots voordat ze versleutelen. Een fysiek losgekoppelde (air-gapped) of onwijzigbare (immutable) kopie blijft intact voor gefaseerd herstel.'
            },
            {
              id: 'q3',
              question: 'Waarom vereist SOC-containment bij actieve lateral movement directe VLAN-segmentatie mét RAM-behoud in plaats van het hard uitzetten van servers?',
              hint: 'Welke forensische informatie gaat bij stroomuitval direct verloren?',
              modelAnswer: 'VLAN-isolatie stopt netwerkverspreiding onmiddellijk terwijl het werkgeheugen (RAM) lopende processen, netwerkverbindingen, IOC\'s en soms decryptiesleutels vasthoudt voor forensisch onderzoek; bovendien kan een reboot boot-wipers triggeren.'
            },
            {
              id: 'q4',
              question: 'Waarom valt ook "alleen" ransomware-versleuteling zonder bewezen datadiefstal tóch onder de AVG 72-uursmeldplicht bij de Autoriteit Persoonsgegevens?',
              hint: 'Denk aan de drie CIA-pijlers: vertrouwelijkheid, integriteit en beschikbaarheid.',
              modelAnswer: 'Onder de AVG is óók het verlies van beschikbaarheid van persoonsgegevens (bijv. onbereikbare patiënt-, klant- of medewerkersdossiers) een inbreuk op de beveiliging (datalek) die binnen 72 uur getoetst en gemeld moet worden bij de AP — en bij dubbele afpersing geldt extra hoog risico.'
            }
          ],
          checklistTitle: 'SOC Netwerk-Segmentatie, Air-Gap 3-2-1 & AVG 72u Audit (N4)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik schakel legacy-protocollen zoals SMBv1 uit en handhaaf strakke patch-SLA\'s (MS17-010-les).' },
            { id: 'chk-2', text: 'Ik scheid kritieke netwerken en leverancierskoppelingen met strikte VLAN-segmentatie.' },
            { id: 'chk-3', text: 'Ik borg BYOD-veiligheid (1-op-4-gat) via MDM-beleid, VPN+Publicroam en USB-poortbeheer.' },
            { id: 'chk-4', text: 'Ik onderhoud een geteste air-gapped of immutable 3-2-1 back-upkluis buiten domeinbeheer.' },
            { id: 'chk-5', text: 'Bij actieve lateral movement isoleer ik VLAN\'s direct met RAM-behoud (geen blinde reboot).' },
            { id: 'chk-6', text: 'Ik communiceer en coach collega\'s schaamtevrij via vooraf geteste out-of-band kanalen (Signal).' },
            { id: 'chk-7', text: 'Ik check nomoreransom.org, weiger losgeld en start binnen 72 uur het AVG AP-meldproces.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'NotPetya/Maersk (€256M), WannaCry (MS17-010) en Ahold Delhaize (2026) tonen hoe supply-chain- en netwerkrisico\'s hele sectoren stilleggen.',
            'VLAN-segmentatie, SMBv1-uitfasering, MDM/BYOD-beheer en air-gapped/immutable 3-2-1 back-ups vormen de technische ruggengraat.',
            'Combineer tijdens crisis directe VLAN-containment met RAM-behoud, out-of-band coaching zonder schaamte en de AVG 72-uurs AP-meldplicht.'
          ],
          selfCheckPrompts: [
            'Ik kan onderbouwen waarom een vlak bedrijfsnetwerk zonder VLAN-segmentatie onacceptabel is.',
            'Ik begrijp waarom ransomware-versleuteling ook zonder datadiefstal een AVG-datalek (beschikbaarheid) vormt.',
            'Ik kan uitleggen hoe air-gapped/immutable 3-2-1 back-ups en gefaseerd herstel na een aanval werken.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik houd mijn eigen netwerkapparatuur en apparaten up-to-date en test mijn offline back-up.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek toets ik tijdens een audit op netwerksegmentatie, patch-SLA\'s en air-gapped back-ups.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D Netwerktopologie-model en de NotPetya/WannaCry-ketenanalyse',
            'Laptops voor SOC Netwerk-Segmentatie, Containment & AVG 72u',
            'Schema CIA-triade (Beschikbaarheid onder AVG 72u AP) en VLAN-segmentatievoorbeeld'
          ],
          phaseGuide: [
            { phase: 1, minutes: 8, werkvorm: 'SOC-crisis opener (reboot vs. RAM-behoud)', guidance: 'Bespreek waarom intuïtief "stekker uit stopcontact / hard herstarten" forensisch en technisch averechts werkt t.o.v. netwerkisolatie.' },
            { phase: 2, minutes: 15, werkvorm: '3D-model + NotPetya-video', guidance: 'Koppel SMBv1/MS17-010, supply-chain risico\'s (M.E.Doc, DigiNotar), VLAN-segmentatie, MDM/BYOD en air-gapped 3-2-1 aan elkaar.' },
            { phase: 3, minutes: 12, werkvorm: 'Architectuur-casusanalyse', guidance: 'Groepjes ontleden NotPetya/Maersk (2017) en beantwoorden de 4 analysevragen inclusief AVG-beschikbaarheid.' },
            { phase: 4, minutes: 18, werkvorm: 'Individuele praktijkgame', guidance: 'Studenten voltooien SOC Netwerk-Segmentatie, Containment & AVG 72u (≥80%).' },
            { phase: 5, minutes: 7, werkvorm: 'Reflectie & architectuur-transfer', guidance: 'Laat studenten één verbeterpunt voor netwerk- of back-upweerbaarheid meenemen naar hun BPV-organisatie.' }
          ],
          differentiationTips: [
            'ICT-beheer/Security: verdiep de rol van het ene offline domeincontroller-exemplaar van Maersk in Ghana bij het herbouwen van Active Directory.',
            'Management/Compliance: focus op de 72-uurs AVG-tijdlijn en leveranciersrisicobeheer (NIS2-context voor ketenpartners).',
            'Extra ondersteuning: vat het verschil tussen netwerk-isoleren (wel!) en stroom-uitschakelen (niet!) scherp samen op het bord.'
          ],
          discussionQuestions: [
            'Waarom blijkt het handhaven van patches zoals MS17-010 in grote organisaties twee maanden na release nog steeds zo lastig?',
            'Welke rol speelt een air-gapped back-up wanneer een aanvaller volledige domeinbeheerdersrechten heeft gekregen?',
            'Hoe overtuig je een gestreste manager tijdens een uitbraak om eerst netwerksegmenten te isoleren in plaats van servers te herstarten?'
          ],
          caseAnswerKey: [
            'Vraag 1: Gekaapte leveranciersupdate (M.E.Doc supply-chain) + ongepatcht SMBv1 (MS17-010) en ontbrekende VLAN-segmentatie.',
            'Vraag 2: Domeinbeheerdersrechten kunnen online back-ups wissen; alleen een fysiek losgekoppelde (air-gapped) of onwijzigbare (immutable) kopie blijft intact.',
            'Vraag 3: VLAN-isolatie stopt lateral movement direct terwijl RAM vluchtig forensisch bewijs vasthoudt en reboot-triggers (boot-wipers) vermeden worden.',
            'Vraag 4: Verlies van beschikbaarheid van persoonsgegevens is onder de AVG óók een datalek dat binnen 72 uur aan de AP getoetst/gemeld moet worden.'
          ],
          careNote: null
        }
      }
    }
  };

  var week5 = {
    week: 5,
    slug: 'crisis-examen',
    title: 'Week 5: Cyber Response Desk, Welzijn & Praktijkexamen (≥80%)',
    shortTitle: 'Response Desk & Examen',
    themeRule: 'Eerst schade stoppen, daarna melden — en schaam je nooit.',
    model3dId: 'w5',
    model3dTitle: '3D Cyber Response Command Desk & 8-Stappenplan-Podium',
    videoTitle: 'Eerst schade stoppen, daarna melden',
    videoScenes: [
      {
        index: 1,
        id: 'w5-scene-1',
        title: 'Volgorde redt: eerst schade stoppen, daarna melden',
        visualType: 'w5-hook',
        durationSec: 20,
        keyPoint: 'Het 8-stappenplan brengt rust en volgorde bij elk incident.'
      },
      {
        index: 2,
        id: 'w5-scene-2',
        title: 'Grote incidenten in onderwijs, sport, zorg en banken',
        visualType: 'w5-incident',
        durationSec: 24,
        keyPoint: 'Canvas LMS (2026), KNVB (2023), Clinical Diagnostics (2025) & Crelan.'
      },
      {
        index: 3,
        id: 'w5-scene-3',
        title: 'De 13 Nederlandse meldpunten en zorg bij sextortion',
        visualType: 'w5-inspect',
        durationSec: 24,
        keyPoint: 'Het is niet jouw schuld: Helpwanted.nl, Zeden, Meldknop, Slachtofferhulp.'
      },
      {
        index: 4,
        id: 'w5-scene-4',
        title: 'Praktijkexamen (≥80%), certificaat en open meldcultuur',
        visualType: 'w5-action',
        durationSec: 20,
        keyPoint: 'Schaam je nooit. Behaal ≥80% en toon jouw ROC van Amsterdam certificaat.'
      }
    ],
    levels: {
      '1': {
        level: 1,
        week: 5,
        totalMinutes: 46,
        phaseMinutes: [6, 12, 8, 15, 5],
        introClipId: 'n1-w5-intro',
        introText: 'Welkom bij week 5, het praktijkexamen! Je oefent de 8 stappen en de juiste meldpunten. Ook leer je hulp bij afpersing. Schaam je nooit.',
        leerdoelen: [
          'Herkennen: Je ziet wanneer een rekening of bericht nep is.',
          'Voorkomen: Je schermt je BSN en pasfoto af op kopie.',
          'Handelen en Melden: Je kent de 8 stappen en juiste hulp.'
        ],
        bpvContext: 'Na vandaag weet je wie je belt als er iets misgaat. Dat helpt thuis, op school en op stage.',
        opener: {
          prompt: 'Iemand perst een vriend af met een privéfoto of nepbeeld. Hij is heel bang en wil betalen. Wat zeg jij?',
          options: [
            {
              id: 'opt-a',
              label: 'Betaal snel het geld, dan stopt de dader vast.',
              feedback: 'Niet betalen! Afpersers stoppen bijna nooit na betalen. Ze vragen juist om nog meer geld.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Het is niet jouw schuld. Betaal niet en zoek samen hulp.',
              feedback: 'Heel goed en zorgzaam! Het is nooit jouw schuld. Betaal niet, maak screenshots en schakel Helpwanted.nl of Politie Zeden in.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Wis meteen alle berichten en praat er met niemand over.',
              feedback: 'Bewaar juist het bewijs! Wis chats niet en zoek hulp bij een volwassene of Helpwanted.nl.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen en Schade Stoppen: stap 1 tot en met 4',
            body: 'Gaat er iets mis? Volg eerst stap 1 tot en met 4. Stap 1: stop en bel 112 bij spoed. Stap 2: bewaar bewijs met screenshots. Stap 3: bel zelf je bank. Stap 4: verander wachtwoorden en zet 2FA aan.',
            ruleRef: 'regel-2'
          },
          {
            heading: 'Melden en Praten: stap 5 tot en met 8',
            body: 'Daarna meld je het incident. Stap 5: bel de Fraudehelpdesk. Stap 6: doe aangifte bij de politie via 0900-8844. Stap 7: meld bij extra hulp zoals CMI of Helpwanted. Stap 8: praat erover en schaam je niet.',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Zorg bij sextortion: het is niet jouw schuld',
            body: 'Wordt iemand afgeperst met echte of met AI gemaakte beelden? Het is niet jouw schuld! Schaam je niet. Betaal nooit en stuur geen extra beelden. Bewaar screenshots zonder beelden door te sturen. Zoek hulp bij Helpwanted.nl of Meldknop.nl. Bel Politie Zeden 0900-8844 of Slachtofferhulp 0900-0101.',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Zone A: Eerst schade stoppen (1 tot 4)',
            pillar: 'handelen',
            body: 'Begin altijd met de schade stoppen. Stop en betaal niet. Maak screenshots, bel zelf je bank en verander meteen je wachtwoord.',
            clipId: 'n1-w5-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Zone B: Melden en aangifte (5 tot 7)',
            pillar: 'handelen',
            body: 'Meld oplichting bij de Fraudehelpdesk en doe aangifte bij politie.nl. Bel 0900-8844 bij vragen. Meld bij CMI als je ID is gestolen.',
            clipId: 'n1-w5-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Zone C: Praat erover (stap 8)',
            pillar: 'handelen',
            body: 'Stap 8 is praten. Schaam je niet als er iets misgaat. Praat met je mentor, ouders of een goede vriend. Samen sta je sterker.',
            clipId: 'n1-w5-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Kies het juiste Nederlandse meldpunt',
            pillar: 'herkennen',
            body: 'Elke situatie heeft een eigen hulplijn. Bel 112 bij directe spoed. Gebruik Helpwanted.nl en Slachtofferhulp 0900-0101 als iemand je afperst.',
            clipId: 'n1-w5-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Welzijn, KopieID en valse rekening',
            pillar: 'voorkomen',
            body: 'Check het rekeningnummer bij een vreemde factuur. Dek je BSN af met KopieID. Onthoud bij afpersing met beelden: het is nooit jouw schuld.',
            clipId: 'n1-w5-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n1-w5-video-s1',
            text: 'Als er online iets misgaat, helpt een vast plan. Eerst stop je de schade in stap 1 tot en met 4. Daarna meld je het in stap 5 tot en met 8.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Stop eerst de schade met stap 1 tot en met 4.' },
              { start: 10.0, end: 20.0, text: 'Daarna meld je het in stap 5 tot en met 8.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n1-w5-video-s2',
            text: 'Zelfs grote scholen krijgen te maken met cyberincidenten. In mei 2026 ontkoppelden 7 Nederlandse scholen tijdelijk Canvas uit voorzorg. Ze handelden snel om gegevens van studenten veilig te houden.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Mei 2026: 7 Nederlandse scholen ontkoppelden Canvas uit voorzorg.' },
              { start: 12.0, end: 24.0, text: 'Snel handelen en melden voorkomt grotere schade.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n1-w5-video-s3',
            text: 'Wordt iemand afgeperst met echte of neppe beelden? Het is niet jouw schuld! Schaam je niet. Betaal niet, stuur geen extra beelden en bewaar screenshots. Vraag hulp bij Helpwanted.nl of Meldknop.nl. Bel Politie Zeden 0900-8844 of Slachtofferhulp 0900-0101.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Afpersing met beelden? Het is niet jouw schuld. Betaal nooit.' },
              { start: 12.0, end: 24.0, text: 'Ga naar Helpwanted.nl of Meldknop.nl. Bel 0900-8844 of 0900-0101.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n1-w5-video-s4',
            text: 'Straks maak je het praktijkexamen in week 5. Haal 80 procent of meer voor jouw ROC van Amsterdam certificaat. Je kunt dit!',
            captions: [
              { start: 0.0, end: 10.0, text: 'Maak straks het praktijkexamen van week 5.' },
              { start: 10.0, end: 20.0, text: 'Haal 80 procent of meer voor je ROC van Amsterdam certificaat.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n1-w5',
          incidentId: 'canvas-shinyhunters-2026',
          title: 'Canvas LMS (mei 2026): 7 scholen handelen snel uit voorzorg',
          contextBadge: 'School en Welzijn',
          scenarioNl: 'In mei 2026 beweerde hackersgroep ShinyHunters onderwijsdata bij Canvas te hebben gestolen. Zeven Nederlandse universiteiten en hogescholen ontkoppelden Canvas meteen uit voorzorg. Ze stopten eerst het gevaar en informeerden daarna studenten.',
          timeline: [
            { step: 1, dateLabel: 'Mei 2026', event: 'Hackersgroep ShinyHunters claimt diefstal van onderwijsdata bij Canvas.' },
            { step: 2, dateLabel: 'Mei 2026', event: 'Zeven Nederlandse onderwijsinstellingen ontkoppelen Canvas direct uit voorzorg.' },
            { step: 3, dateLabel: 'Mei 2026', event: 'ICT onderzoekt de schade en beschermt accounts van studenten.' },
            { step: 4, dateLabel: 'Mei 2026', event: 'Studenten krijgen duidelijke uitleg om veilig verder te werken.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-8'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom stopten de 7 scholen eerst de koppeling met Canvas?',
              hint: 'Denk aan het eerste deel van het 8-stappenplan.',
              modelAnswer: 'Ze stopten eerst mogelijke extra schade. Daarna onderzochten en meldden ze het.'
            },
            {
              id: 'q2',
              question: 'Wat doe je bij afpersing met een foto of nepbeeld?',
              hint: 'Denk aan schuld, betalen, screenshots en hulplijnen.',
              modelAnswer: 'Het is niet jouw schuld. Betaal niet, bewaar screenshots en bezoek Helpwanted.nl.'
            }
          ],
          checklistTitle: 'Mijn 5 Belangrijkste Hulp- en Examenregels',
          checklistItems: [
            { id: 'chk-1', text: 'Ik stop eerst de schade en bewaar daarna screenshots als bewijs.' },
            { id: 'chk-2', text: 'Ik bel zelf mijn bank en verander direct mijn wachtwoord.' },
            { id: 'chk-3', text: 'Ik meld fraude bij de Fraudehelpdesk en doe aangifte bij politie.nl.' },
            { id: 'chk-4', text: 'Bij afpersing met beelden: het is niet jouw schuld, betaal nooit.' },
            { id: 'chk-5', text: 'Ik ken Helpwanted.nl en Meldknop.nl. Ik ken 0900-8844 en 0900-0101.' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Volgorde is belangrijk: eerst de schade stoppen, daarna melden.',
            'Bij afpersing met beelden: het is niet jouw schuld en betaal nooit.',
            'Praat er altijd over met iemand die je vertrouwt. Schaam je niet.'
          ],
          selfCheckPrompts: [
            'Ik ken de volgorde: eerst schade stoppen, daarna melden.',
            'Ik weet welke hulplijn ik gebruik bij afpersing met beelden.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik sla de nummers van mijn bank en Slachtofferhulp op.',
          stagePlaceholder: 'Bijvoorbeeld: Op school of stage meld ik een fout meteen zonder schaamte.'
        },
        teacherPlan: {
          materials: [
            'Digibord voor het 3D 8-Stappenplan-Podium en de hulpkaart',
            'Chromebooks met koptelefoons voor Hulp-Balie & Praktijkexamen (N1)',
            'Visueel overzicht van de Nederlandse hulplijnen (Helpwanted.nl, Zeden 0900-8844, Meldknop.nl, Slachtofferhulp 0900-0101)'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Zorgvuldige opener (omstanderhulp)', guidance: 'Bespreek het vriendschapsscenario rustig en benoem expliciet: "Het is niet jouw schuld." Vraag nooit naar persoonlijke ervaringen.' },
            { phase: 2, minutes: 12, werkvorm: '3D-podium + video', guidance: 'Verdeel het 8-stappenplan visueel in twee blokken (1–4 schade stoppen; 5–8 melden en praten) zodat N1 het makkelijk onthoudt.' },
            { phase: 3, minutes: 8, werkvorm: 'Casus Canvas (2026) in tweetallen', guidance: 'Koppel snel uit voorzorg handelen aan het eigen schoolleven en doorloop samen de 5 hulp- en examenregels.' },
            { phase: 4, minutes: 15, werkvorm: 'Praktijkexamen N1 (≥80%)', guidance: 'Studenten maken Hulp-Balie & Praktijkexamen (≥80%) en printen of bewaren hun ROC van Amsterdam certificaat + code.' },
            { phase: 5, minutes: 5, werkvorm: 'Certificaat & afsluiting', guidance: 'Vier het afronden van de 5-weekse module en herhaal kort waar studenten altijd terechtkunnen.' }
          ],
          differentiationTips: [
            'NT2 / taalsteun: houd de twee kleuren voor blok 1–4 (stoppen) en 5–8 (melden) zichtbaar op het digibord.',
            'Extra tijd: gun studenten die nog net onder 80% scoren een rustige herkansing met korte feedback.',
            'Groepsveiligheid: bespreek sextortion altijd via een derde persoon ("een vriend") zodat niemand zich bloot hoeft te geven.'
          ],
          discussionQuestions: [
            'Waarom is het slim om eerst screenshots te maken voordat je iemand blokkeert?',
            'Welke hulpzin kun jij tegen een vriend zeggen die zich schaamt na online oplichting of afpersing?',
            'Wat is het belangrijkste dat jij in deze 5 weken hebt geleerd?'
          ],
          caseAnswerKey: [
            'Vraag 1: Eerst verdere schade stoppen (net als stap 1–4 van het 8-stappenplan) voordat je onderzoekt en meldt.',
            'Vraag 2: Zeggen "Het is niet jouw schuld", niet betalen, geen extra beelden sturen, screenshots bewaren zonder doorsturen, en samen Helpwanted.nl, Politie Zeden (0900-8844), Meldknop.nl of Slachtofferhulp (0900-0101) inschakelen.'
          ],
          careNote: 'VERPLICHTE TRAUMA-SENSITIEVE ZORGPLICHT (SEXTORTION): Spreek altijd expliciet uit: "Het is niet jouw schuld. Schaam je niet — niemand mag jou afpersen met echte of met AI gemaakte beelden (deepnudes)." Toon NOOIT expliciet beeldmateriaal, vraag NOOIT naar persoonlijke ervaringen in de klas en hanteer geen schaamte. Benoem helder de 3 regels (nooit betalen, geen extra beelden sturen, screenshots bewaren zonder beelden door te sturen) en deel de 4 Nederlandse hulplijnen: Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp Nederland (0900-0101), plus de vertrouwenspersoon van school.'
        }
      },
      '2': {
        level: 2,
        week: 5,
        totalMinutes: 50,
        phaseMinutes: [6, 13, 10, 16, 5],
        introClipId: 'n2-w5-intro',
        introText: 'Welkom bij week 5 voor niveau 2: de Cyber Response Desk en het praktijkexamen. Je oefent het volledige 8-stappenplan, alle 13 Nederlandse meldpunten en omstanderhulp bij sextortion.',
        leerdoelen: [
          'Herkennen: Je spot spookfacturen (gewijzigd IBAN, vals domein, verkeerd telefoonnummer) en online fraude.',
          'Voorkomen: Je past AVG-dataminimalisatie toe op stageformulieren en herkent geldezel- en hackrisico\'s (HALT / ChangeYourGame).',
          'Handelen & Welzijn: Je voert het 8-stappenplan uit, kiest de 13 NL-meldpunten en helpt bij sextortion zonder schaamte (Het is nooit jouw schuld).'
        ],
        bpvContext: 'In het praktijkexamen breng je alle vijf weken samen voor privé, school en stage — van spookfactuur en AVG tot omstanderhulp.',
        opener: {
          prompt: 'Een vriend stuurt je in paniek een bericht: iemand dreigt een (met AI gemaakte) intieme foto van hem rond te sturen tenzij hij binnen een uur €250 overmaakt. Hoe help je hem als omstander?',
          options: [
            {
              id: 'opt-a',
              label: 'Zeggen dat hij het maar snel moet betalen zodat het stopt, en er verder met niemand over praten.',
              feedback: 'Nooit betalen! Afpersers blijven na een betaling juist hogere bedragen eisen. En zwijgen vergroot het isolement.',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Hem direct geruststellen ("Het is nooit jouw schuld"), laten stoppen met betalen of extra beelden sturen, screenshots bewaren (zonder foto door te sturen) en samen Helpwanted.nl, Politie Zeden (0900-8844), Meldknop.nl of Slachtofferhulp (0900-0101) inschakelen.',
              feedback: 'Zorgzaam én exact juist! Zonder schaamte naast iemand gaan staan en de juiste Nederlandse hulplijnen inschakelen maakt het verschil.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'De bedreigende foto eerst doorsturen naar de groepsapp zodat iedereen ziet wie de dader is.',
              feedback: 'Nooit intieme beelden doorsturen! Dat vergroot de schade voor het slachtoffer en is bovendien strafbaar. Bewaar alleen screenshots voor de politie.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen & Voorkomen: spookfacturen, AVG-formulieren en HALT / ChangeYourGame',
            body: 'Een spookfactuur vermomt een offerte als rekening met een gewijzigd IBAN, vals domein of vreemd telefoonnummer — betalen kan juridisch gelden als akkoord! Beperk persoonsgegevens op stageformulieren volgens de AVG (dataminimalisatie). Onthoud ook de HALT-wetgeving rond hacken (max. 2 jaar cel / €20.500 boete, geen VOG): jongeren met ICT-talent kunnen dat legaal inzetten via ChangeYourGame (Politie).',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: het vaste 8-stappenplan en de 13 officiële Nederlandse meldpunten',
            body: 'Volgorde is belangrijk: eerst de schade stoppen (1 Stop/112, 2 Bewijs bewaren, 3 Eigen bank bellen, 4 Accounts & 2FA beveiligen), daarna melden (5 Fraudehelpdesk 088-786 73 72, 6 Aangifte Politie 0900-8844 / politie.nl, 7 Extra meldingen zoals CMI 088-900 1000 / platform / Helpwanted, 8 Praat erover — schaam je niet).',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Welzijn: zorgvuldige omstanderhulp bij sextortion (geen schaamte)',
            body: 'Het is nooit jouw schuld. Niemand mag jou of een vriend afpersen met echte of met AI gemaakte beelden (deepnudes). De drie vaste regels: nooit betalen, geen extra beelden sturen en bewijs (screenshots van chats en profielen) bewaren zonder beelden door te sturen. Directe Nederlandse hulp: Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101).',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Zone A: Schade stoppen (stappen 1–4)',
            pillar: 'handelen',
            body: 'Stop direct (112 bij spoed), bewaar screenshots zonder iets te wissen, bel zelf je eigen bank en wijzig wachtwoorden + zet 2FA aan (checkjehack.nl).',
            clipId: 'n2-w5-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Zone B: Melden & aangifte (stappen 5–7)',
            pillar: 'handelen',
            body: 'Meld bij Fraudehelpdesk (088-786 73 72), doe aangifte bij Politie (0900-8844 / politie.nl) en schakel waar nodig CMI, het platform of Helpwanted in.',
            clipId: 'n2-w5-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Zone C: Praten & schaamtevrije meldcultuur (stap 8)',
            pillar: 'handelen',
            body: 'Schaam je niet: oplichting overkomt heel veel mensen. Praten met mentor, vertrouwenspersoon, ouders of Slachtofferhulp (0900-0101) helpt herstellen én voorkomt nieuwe slachtoffers.',
            clipId: 'n2-w5-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'De 13 Nederlandse Meldpunten-Routeringstoren',
            pillar: 'herkennen',
            body: 'Koppel elk incident aan de juiste instantie: 112 (spoed), Bank, Fraudehelpdesk, Politie, CMI (ID), Check de Verkoper, Stopheling, Checkjehack, Helpwanted, Meldknop en Slachtofferhulp.',
            clipId: 'n2-w5-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'Welzijn (sextortion), AVG & Spookfactuur-Balie',
            pillar: 'voorkomen',
            body: 'Controleer spookfacturen op IBAN en domein, minimaliseer gegevens op stageformulieren en help bij sextortion vanuit één uitgangspunt: Het is nooit jouw schuld.',
            clipId: 'n2-w5-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n2-w5-video-s1',
            text: 'In week 5 kom je in actie op de Cyber Response Desk. Het geheim van goed incidentbeheer is de juiste volgorde: eerst de schade stoppen in stappen 1 tot en met 4, daarna gericht melden in stappen 5 tot en met 7, en altijd praten in stap 8.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Volgorde is cruciaal: eerst schade stoppen (1–4), dan melden (5–7).' },
              { start: 10.0, end: 20.0, text: 'Stap 8 is praten — schaamte maakt plaats voor actie.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n2-w5-video-s2',
            text: 'In april 2023 stal de ransomwaregroep LockBit 3.0 maar liefst 305 gigabyte aan interne data bij de KNVB en zette dubbele afpersing in. De KNVB betaalde destijds losgeld, maar later trof internationale politie LockBit hard tijdens Operatie Cronos in februari 2024. Aangifte en melden leveren opsporingsbewijs op.',
            captions: [
              { start: 0.0, end: 12.0, text: 'KNVB (apr 2023): LockBit 3.0 stal 305 GB met dubbele afpersing.' },
              { start: 12.0, end: 24.0, text: 'Operatie Cronos (feb 2024): aangifte helpt opsporing tegen aanvallers.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n2-w5-video-s3',
            text: 'Ken de 13 officiële Nederlandse meldpunten en help vrienden bij sextortion of deepnudes. Zeg altijd duidelijk: het is nooit jouw schuld! Betaal niet, stuur geen extra beelden, bewaar screenshots en schakel Helpwanted.nl, Politie afdeling Zeden 0900-8844, Meldknop.nl of Slachtofferhulp 0900-0101 in.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Sextortion/deepnudes: Het is nooit jouw schuld. Betaal nooit.' },
              { start: 12.0, end: 24.0, text: 'Hulp: Helpwanted.nl, Politie Zeden 0900-8844, Meldknop.nl, Slachtofferhulp 0900-0101.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n2-w5-video-s4',
            text: 'Klaar voor de praktijktoets? Test jouw kennis op spookfacturen, AVG, het 8-stappenplan en alle meldpunten. Met 80 procent of meer ontgrendel je jouw officiële ROC van Amsterdam certificaat en Canvas-verificatiecode.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Oefen spookfacturen, AVG, 8-stappenplan en alle 13 meldpunten.' },
              { start: 10.0, end: 20.0, text: 'Scoor ≥80% voor jouw ROC van Amsterdam certificaat en code.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n2-w5',
          incidentId: 'knvb-2023',
          title: 'KNVB (2023): LockBit 3.0 dubbele afpersing (305 GB) en het belang van aangifte & melden',
          contextBadge: 'Sport, Stage & Welzijn',
          scenarioNl: 'In april 2023 werd de KNVB getroffen door ransomwaregroep LockBit 3.0. Aanvallers stalen 305 GB aan interne data (potentieel gegevens van 500+ medewerkers en 1,2 miljoen leden) en dreigden met publicatie (dubbele afpersing). Hoewel de KNVB losgeld betaalde, bleek later bij Operatie Cronos (feb 2024) dat criminelen gestolen data vaak toch bewaren — melden en aangifte bij de politie blijven essentieel.',
          timeline: [
            { step: 1, dateLabel: 'April 2023', event: 'LockBit 3.0 dringt binnen bij de KNVB en steelt 305 GB aan interne bestanden.' },
            { step: 2, dateLabel: 'April 2023', event: 'Criminelen dreigen de gegevens openbaar te maken (dubbele afpersing).' },
            { step: 3, dateLabel: 'September 2023', event: 'De KNVB bevestigt publiekelijk dat er losgeld is betaald en informeert betrokkenen.' },
            { step: 4, dateLabel: 'Februari 2024', event: 'Tijdens Operatie Cronos haalt internationale politie LockBit-servers offline; data van betalende slachtoffers blijkt vaak niet gewist.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-8'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Wat toonde Operatie Cronos (feb 2024) aan over de belofte van afpersers om gestolen data te wissen na betaling?',
              hint: 'Kun je een afperser op zijn woord vertrouwen?',
              modelAnswer: 'Afpersers zijn niet te vertrouwen: zelfs na betaling bleken gegevens op LockBit-servers vaak bewaard gebleven. Daarom blijft het advies: nooit betalen en altijd aangifte doen.'
            },
            {
              id: 'q2',
              question: 'Welke overeenkomst is er tussen de aanpak bij afpersing van een organisatie (KNVB) en omstanderhulp bij sextortion?',
              hint: 'Denk aan betalen, bewijs bewaren en melden zonder schaamte.',
              modelAnswer: 'In beide gevallen geldt: nooit betalen (garandeert geen verwijdering), bewijs veiligstellen (screenshots), direct de juiste Nederlandse meldpunten inschakelen (Politie / Helpwanted.nl / Meldknop.nl / Slachtofferhulp) en schaamte doorbreken ("Het is nooit jouw schuld").'
            },
            {
              id: 'q3',
              question: 'Een jongere met veel computerkennis overweegt "even te testen" of hij op een school- of stageaccount kan inbreken. Welke wet (HALT) en welk positief alternatief noem je?',
              hint: 'Denk aan de strafmaat en het politie-initiatief voor jong hacktalent.',
              modelAnswer: 'Onbevoegd inbreken is strafbare computervredebreuk (max. 2 jaar cel of €20.500 boete, strafblad, mogelijk geen VOG). Het positieve legale alternatief is ChangeYourGame van de politie.'
            }
          ],
          checklistTitle: 'Cyber Response Desk & Praktijkexamen Checklist (N2)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik ken de volgorde van het 8-stappenplan: eerst schade stoppen (1–4), dan melden (5–7) en praten (8).' },
            { id: 'chk-2', text: 'Ik kan incidenten koppelen aan de 13 officiële Nederlandse meldpunten (incl. 112, Fraudehelpdesk, Politie, CMI).' },
            { id: 'chk-3', text: 'Ik herken een spookfactuur aan afwijkend IBAN, vals domein of verborgen offerte-voorwaarden.' },
            { id: 'chk-4', text: 'Ik pas AVG-dataminimalisatie toe op stageformulieren en ken ChangeYourGame als legaal alternatief.' },
            { id: 'chk-5', text: 'Bij sextortion zeg ik: "Het is nooit jouw schuld" — nooit betalen, geen extra beelden, screenshots bewaren.' },
            { id: 'chk-6', text: 'Ik ken de 4 welzijnsroutes: Helpwanted.nl, Politie Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101).' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Het 8-stappenplan (eerst schade stoppen 1–4, dan melden 5–7, en praten 8) geeft structuur bij elk digitaal incident.',
            'KNVB / Operatie Cronos bewijst dat afpersers niet te vertrouwen zijn — betalen werkt niet, aangifte wel.',
            'Bij sextortion geldt altijd: Het is nooit jouw schuld (Helpwanted.nl, Politie Zeden 0900-8844, Meldknop.nl, Slachtofferhulp 0900-0101).'
          ],
          selfCheckPrompts: [
            'Ik kan het 8-stappenplan in de juiste volgorde toepassen op een echt incident.',
            'Ik weet hoe ik een vriend bij sextortion zorgvuldig en zonder schaamte help.',
            'Ik herken een spookfactuur en pas AVG-dataminimalisatie toe op mijn stage.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik help vrienden zonder oordeel en weet direct welke Nederlandse hulplijn past bij elk incident.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn stageplek controleer ik facturen altijd op IBAN/domein en schaam ik me niet om fouten te melden.'
        },
        teacherPlan: {
          materials: [
            'Digibord met het 3D 8-Stappenplan-Podium en de 13-meldpuntenkaart',
            'Laptops voor Cyber Response Desk & Praktijkexamen (Niveau 2)',
            'Overzicht van ChangeYourGame (Politie) en de 4 Nederlandse welzijnshulplijnen'
          ],
          phaseGuide: [
            { phase: 1, minutes: 6, werkvorm: 'Omstander-opener (sextortion)', guidance: 'Bespreek waarom "foto doorsturen naar de groepsapp" en "betalen" de schade vergroten, en benoem expliciet: "Het is nooit jouw schuld."' },
            { phase: 2, minutes: 13, werkvorm: '3D-podium + KNVB-video', guidance: 'Loop het 8-stappenplan, de 13 meldpunten, spookfacturen, AVG-dataminimalisatie en ChangeYourGame systematisch langs.' },
            { phase: 3, minutes: 10, werkvorm: 'Casus KNVB & Operatie Cronos', guidance: 'Laat tweetallen de 3 vragen beantwoorden en de link leggen tussen afpersing, aangifte en schaamtevrije hulp.' },
            { phase: 4, minutes: 16, werkvorm: 'Praktijkexamen N2 (≥80%)', guidance: 'Studenten maken Cyber Response Desk & Praktijkexamen (≥80%) en downloaden hun ROC van Amsterdam certificaat + code.' },
            { phase: 5, minutes: 5, werkvorm: 'Afronding & Canvas-inlevering', guidance: 'Laat studenten hun reflectie + verificatiecode kopiëren voor Canvas en sluit de module positief af.' }
          ],
          differentiationTips: [
            'ICT-geïnteresseerde studenten: licht ChangeYourGame kort uit als positieve route voor ethisch hacken en cyber-talent.',
            'Extra ondersteuning: laat studenten tijdens Fase 3 de 13 meldpunten groeperen in 3 categorieën (Spoed/Bank, Fraude/ID, Welzijn/Hulp).',
            'Veilig klasklimaat: blijf bij sextortion altijd in de derde persoon ("een vriend helpen") en deel de hulplijnen ook schriftelijk/digitaal.'
          ],
          discussionQuestions: [
            'Waarom maakt schaamte het werk van afpersers makkelijker — en hoe doorbreek je dat als omstander?',
            'Waarom leerde Operatie Cronos (KNVB/LockBit) dat betalen geen garantie biedt dat gestolen data echt verdwijnt?',
            'Welke van de 5 weken vond jij het meest herkenbaar voor jouw eigen stage of bijbaan?'
          ],
          caseAnswerKey: [
            'Vraag 1: Operatie Cronos toonde aan dat criminelen data vaak toch bewaren na betaling; betalen biedt geen garantie en aangifte helpt opsporing.',
            'Vraag 2: Nooit betalen, bewijs (screenshots) bewaren, juiste NL-meldpunten inschakelen en schaamte wegnemen ("Het is nooit jouw schuld").',
            'Vraag 3: HALT: computervredebreuk (max. 2 jr cel / €20.500 boete, strafblad, mogelijk geen VOG); positief alternatief: ChangeYourGame (Politie).'
          ],
          careNote: 'VERPLICHTE TRAUMA-SENSITIEVE ZORGPLICHT (SEXTORTION): Benoem expliciet: "Het is nooit jouw schuld. Schaam je niet — niemand mag jou afpersen met echte of met AI gemaakte beelden (deepnudes)." Toon nooit expliciete voorbeelden, voorkom schaamte (geen schaamte) en vraag nooit naar persoonlijke ervaringen in de groep. Benadruk de 3 vaste handelingsregels (nooit betalen, geen extra beelden sturen, screenshots bewaren zonder beelden door te sturen) en deel alle 4 Nederlandse hulplijnen: Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp Nederland (0900-0101), naast schoolmentor/vertrouwenspersoon.'
        }
      },
      '3': {
        level: 3,
        week: 5,
        totalMinutes: 55,
        phaseMinutes: [7, 14, 11, 17, 6],
        introClipId: 'n3-w5-intro',
        introText: 'Welkom bij week 5 voor niveau 3: de Cyber Response Desk, Welzijn en het BPV-praktijkexamen. Je combineert het 8-stappenplan, AVG-klantexports, spookfacturen en zorgvuldige omstanderhulp.',
        leerdoelen: [
          'Herkennen: Je ontmaskert foutloze AI-phishing, spookfacturen (Pathé/Bol.com) en signalen van accountovername op je stageplek.',
          'Voorkomen: Je minimaliseert persoonsgegevens in BPV-klantexports volgens de AVG en controleert facturen via het eigen crediteurenregister.',
          'Handelen & Welzijn: Je past het 8-stappenplan, accountherstel en 13 meldpunten toe en helpt collega\'s bij sextortion zonder schaamte (Het is niet jouw schuld).'
        ],
        bpvContext: 'Op je BPV-plek kun je als volwaardig teamlid te maken krijgen met klantexports, spookfacturen, datalekken en collega\'s die ondersteuning nodig hebben.',
        opener: {
          prompt: 'Je BPV-begeleider vraagt je een klantlijst voor een nieuwsbrief te exporteren. De standaard-export bevat naast voornaam en e-mail ook BSN, geboortedatum en medische aantekeningen. Wat doe je?',
          options: [
            {
              id: 'opt-a',
              label: 'De volledige export direct mailen; het systeem heeft die kolommen er immers zelf in gezet.',
              feedback: 'Ernstige AVG-overtreding! Bijzondere persoonsgegevens (medische data) en BSN horen nooit in een nieuwsbriefexport — denk aan Clinical Diagnostics (2025) en GGD (2021).',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Alleen de strikt noodzakelijke velden (naam + nieuwsbrief-mail met toestemming) exporteren volgens AVG-dataminimalisatie en dit direct afstemmen met je begeleider.',
              feedback: 'Professioneel BPV-vakmanschap! Dataminimalisatie voorkomt dat een later incident direct tot een groot datalek met bijzondere persoonsgegevens leidt.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'De volledige lijst tijdelijk op mijn eigen USB-stick zetten om de kolommen thuis op mijn laptop te verwijderen.',
              feedback: 'Nooit klant- of cliëntdata op een privé-USB of thuis-laptop zetten! Daarmee verplaats je gevoelige gegevens buiten de beveiligde BPV-omgeving.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen & Voorkomen: AVG-klantexports, NEN 7510 en spookfacturen op stage',
            body: 'Het datalek bij Clinical Diagnostics / Bevolkingsonderzoek NL (2025, structurele schending van NEN 7510 volgens IGJ mei 2026) bewijst hoe ingrijpend slordige beveiliging van persoonsgegevens is. Pas op je BPV altijd AVG-dataminimalisatie toe bij klantexports, controleer elke afwijkende factuur via het eigen crediteurenregister en herken foutloze AI-phishing.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: BPV-escalatie, 8-stappenplan, accountherstel en 13 meldpunten',
            body: 'Bij een BPV-incident voer je het vaste 8-stappenplan uit (1–4 schade stoppen; 5–7 melden; 8 praten), schoon je een gekaapt account volledig op (checkjehack.nl, actieve sessies, doorstuurregels, 2FA) en escaleer je direct naar BPV-begeleider, ICT en relevante Nederlandse meldpunten (112, Bank, Fraudehelpdesk 088-786 73 72, Politie 0900-8844, CMI 088-900 1000, AP via FG).',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Welzijn & Omstanderhulp: sextortion en phishing-fouten zonder schaamte',
            body: 'Ondersteun collega\'s, medestudenten en omstanders zonder oordeel. Bij sextortion (ook met AI-deepnudes) geldt altijd: Het is niet jouw schuld! Schaam je niet. Nooit betalen, geen extra beelden sturen, screenshots bewaren zonder beelden door te sturen, en direct doorverwijzen naar Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101).',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Zone A: Schade stoppen & BPV-accountherstel (1–4)',
            pillar: 'handelen',
            body: 'Stop lopende transacties (112 bij spoed), bewaar forensische screenshots, bel bank/ICT en schoon gekaapte accounts op (checkjehack.nl, sessies, doorstuurregels, 2FA).',
            clipId: 'n3-w5-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Zone B: Melden, Aangifte & FG-escalatie (5–7)',
            pillar: 'handelen',
            body: 'Meld bij Fraudehelpdesk (088-786 73 72), doe aangifte bij Politie (0900-8844), schakel CMI in bij ID-misbruik en meld mogelijke BPV-datalekken direct bij de FG/ICT (72u AP).',
            clipId: 'n3-w5-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Zone C: Schaamtevrije Meldcultuur & Nazorg (8)',
            pillar: 'handelen',
            body: 'Een collega die een phishingfout of afpersing meldt verdient steun, geen verwijt. Open praten met mentor, BPV-begeleider of Slachtofferhulp (0900-0101) voorkomt herhaling.',
            clipId: 'n3-w5-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: '13 Meldpunten-Routering voor Privé & BPV',
            pillar: 'herkennen',
            body: 'Routeer elk ticket feilloos naar het juiste meldpunt: van check.veiliginternetten.nl en stopheling.nl tot CMI, Helpwanted.nl, Meldknop.nl, Politie Zeden en Slachtofferhulp.',
            clipId: 'n3-w5-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'AVG Klantexport, Spookfactuur & Sextortion-Zorg',
            pillar: 'voorkomen',
            body: 'Minimaliseer AVG-exports (les van Clinical Diagnostics), verifieer facturen via het crediteurenregister en vang sextortion altijd op met: Het is niet jouw schuld.',
            clipId: 'n3-w5-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n3-w5-video-s1',
            text: 'In week 5 toon je als BPV-professional dat je alle vijf weken beheerst: van AVG-klantexports en spookfacturen tot accountherstel, het 8-stappenplan en zorgvuldige omstanderhulp.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Week 5 integreert AVG, spookfacturen, accountherstel en welzijn.' },
              { start: 10.0, end: 20.0, text: 'Eerst de schade stoppen (1–4), dan melden (5–7) en praten (8).' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n3-w5-video-s2',
            text: 'In juli 2025 raakte een cyberaanval medisch laboratorium Clinical Diagnostics in Rijswijk, waardoor medische gegevens van honderdduizenden deelnemers aan het bevolkingsonderzoek lekten. De IGJ constateerde in mei 2026 structurele schendingen van NEN 7510; het OM onderzoekt de zaak en achterstanden duren tot 2028.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Clinical Diagnostics / Bevolkingsonderzoek NL (2025): medisch datalek.' },
              { start: 12.0, end: 24.0, text: 'IGJ (mei 2026): schending NEN 7510; maatschappelijke impact tot 2028.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n3-w5-video-s3',
            text: 'Naast techniek en AVG staat menselijk welzijn centraal. Help collega\'s of vrienden bij sextortion of AI-deepnudes altijd zonder schaamte: het is niet jouw schuld! Nooit betalen, geen extra beelden sturen, screenshots bewaren zonder doorsturen, en Helpwanted.nl, Politie Zeden 0900-8844, Meldknop.nl of Slachtofferhulp 0900-0101 inschakelen.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Sextortion & deepnudes: Het is niet jouw schuld. Betaal nooit.' },
              { start: 12.0, end: 24.0, text: 'Helpwanted.nl, Politie Zeden 0900-8844, Meldknop.nl & Slachtofferhulp 0900-0101.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n3-w5-video-s4',
            text: 'Start nu het praktijkexamen voor niveau 3. Behaal minimaal 80 procent over alle vijf stations en verdien jouw officiële ROC van Amsterdam certificaat en verificatiecode voor Canvas.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Voltooi alle 5 stations van het BPV-praktijkexamen.' },
              { start: 10.0, end: 20.0, text: 'Haal ≥80% voor jouw ROC van Amsterdam certificaat en Canvas-code.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n3-w5',
          incidentId: 'clinical-diagnostics-2025',
          title: 'Clinical Diagnostics / Bevolkingsonderzoek NL (2025): bijzondere persoonsgegevens en NEN 7510',
          contextBadge: 'Stage / BPV & Zorg',
          scenarioNl: 'In juli 2025 werd medisch laboratorium Clinical Diagnostics in Rijswijk getroffen door een zware cyberaanval waarbij medische gegevens van honderdduizenden deelnemers aan het bevolkingsonderzoek werden buitgemaakt. Inspectie Gezondheidszorg en Jeugd (IGJ) concludeerde in mei 2026 dat de beveiligingsnorm NEN 7510 structureel was geschonden; het OM startte onderzoek en zorgachterstanden lopen door tot 2028.',
          timeline: [
            { step: 1, dateLabel: 'Juli 2025', event: 'Cyberaanval op medisch laboratorium Clinical Diagnostics in Rijswijk.' },
            { step: 2, dateLabel: 'Augustus 2025', event: 'Het datalek van honderdduizenden deelnemers aan het bevolkingsonderzoek wordt publiek bekend.' },
            { step: 3, dateLabel: 'Mei 2026', event: 'IGJ-inspectierapport stelt structurele schending van NEN 7510 vast; het OM start strafrechtelijk onderzoek.' },
            { step: 4, dateLabel: 'Tot 2028', event: 'Uitval en herstel veroorzaken jarenlange verwerkingsachterstanden en grote onrust bij burgers.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-8'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Waarom is een datalek bij een medisch laboratorium (zoals Clinical Diagnostics) extra ingrijpend onder de AVG?',
              hint: 'Denk aan het soort persoonsgegevens en de gevolgen voor burgers op lange termijn.',
              modelAnswer: 'Medische gegevens en BSN zijn bijzondere/zeer gevoelige persoonsgegevens die je niet kunt "resetten" zoals een wachtwoord; bovendien tast het lek het vertrouwen in de volksgezondheid aan en veroorzaakt het zorgachterstanden.'
            },
            {
              id: 'q2',
              question: 'Welke drie concrete BPV-gewoontes verkleinen op jouw eigen stageplek de kans op zo\'n datalek of op een betaalde spookfactuur?',
              hint: 'Koppel AVG-dataminimalisatie, crediteurenregister en snelle ICT-escalatie.',
              modelAnswer: '1) Strikt AVG-dataminimalisatie bij klantexports (geen onnodig BSN/medische kolommen); 2) Factuur- en IBAN-wijzigingen altijd verifiëren via het eigen crediteurenregister; 3) Verdachte mails of accountsignalen direct en zonder schaamte escaleren naar BPV-begeleider en ICT/FG.'
            },
            {
              id: 'q3',
              question: 'Hoe pas je zorgvuldige omstanderhulp toe als een medestagiair vertelt afgeperst te worden met (AI-)intieme beelden?',
              hint: 'Noem de kernboodschap, de 3 regels en alle 4 de Nederlandse hulplijnen.',
              modelAnswer: 'Zeg direct: "Het is niet jouw schuld." Neem schaamte weg, laat de persoon nooit betalen en geen extra beelden sturen, bewaar screenshots van chats/profielen zonder beelden door te sturen, en schakel samen Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl of Slachtofferhulp (0900-0101) plus vertrouwenspersoon in.'
            }
          ],
          checklistTitle: 'BPV Response Desk, AVG & Welzijn Examen-Checklist (N3)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik pas het vaste 8-stappenplan toe: eerst schade stoppen (1–4), dan melden (5–7) en praten (8).' },
            { id: 'chk-2', text: 'Ik pas AVG-dataminimalisatie toe bij BPV-klantexports en houd bijzondere gegevens strikt afgeschermd.' },
            { id: 'chk-3', text: 'Ik controleer afwijkende facturen en IBAN\'s altijd via het eigen crediteurenregister.' },
            { id: 'chk-4', text: 'Ik schoon een gekaapt account volledig op (checkjehack.nl, sessies, doorstuurregels, 2FA).' },
            { id: 'chk-5', text: 'Ik routeer BPV- en privé-incidenten feilloos naar de 13 officiële Nederlandse meldpunten.' },
            { id: 'chk-6', text: 'Ik bied schaamtevrije omstanderhulp bij sextortion: "Het is niet jouw schuld", nooit betalen, screenshots bewaren.' },
            { id: 'chk-7', text: 'Ik ken Helpwanted.nl, Politie Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101).' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Clinical Diagnostics (2025) toont waarom AVG-dataminimalisatie en NEN 7510-discipline geen papierwerk zijn, maar bescherming van echte mensen.',
            'Het 8-stappenplan, volledig accountherstel, crediteurencheck en de 13 meldpunten vormen jouw professionele BPV-toolbox.',
            'Schaamtevrije omstanderhulp ("Het is niet jouw schuld") en een open meldcultuur maken elke werkplek veiliger.'
          ],
          selfCheckPrompts: [
            'Ik pas AVG-dataminimalisatie en het crediteurenregister zelfstandig toe op mijn BPV-plek.',
            'Ik kan een gekaapt account opschonen en het juiste meldpunt uit de 13 kiezen.',
            'Ik kan een collega of vriend bij sextortion zorgvuldig en zonder oordeel naar de 4 NL-hulplijnen begeleiden.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik houd het 8-stappenplan en de 4 welzijnshulplijnen paraat voor mezelf en mijn omgeving.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek toets ik elke data-export op AVG-dataminimalisatie en meld ik incidenten direct.'
        },
        teacherPlan: {
          materials: [
            'Digibord met het 3D Cyber Response Podium en de Clinical Diagnostics-tijdlijn',
            'Laptops voor Cyber Response Desk, Welzijn & Praktijkexamen (Niveau 3)',
            'Overzicht van de 13 Nederlandse meldpunten en AVG-dataminimalisatie'
          ],
          phaseGuide: [
            { phase: 1, minutes: 7, werkvorm: 'AVG-export BPV-opener', guidance: 'Laat studenten direct benoemen welke kolommen uit de standaard-export verwijderd moeten worden en waarom "even op eigen USB" fout is.' },
            { phase: 2, minutes: 14, werkvorm: '3D-podium + video-uitleg', guidance: 'Verbind Clinical Diagnostics (2025), het 8-stappenplan, BPV-escalatie en trauma-sensitieve sextortion-omstanderhulp.' },
            { phase: 3, minutes: 11, werkvorm: 'Casusanalyse in tweetallen', guidance: 'Studenten beantwoorden de 3 vragen en lopen de 7-punts examenchecklist door.' },
            { phase: 4, minutes: 17, werkvorm: 'Praktijkexamen N3 (≥80%)', guidance: 'Studenten maken Cyber Response Desk, Welzijn & Praktijkexamen (5 stations, ≥80%) en bewaren certificaat + code.' },
            { phase: 5, minutes: 6, werkvorm: 'Reflectie & diplomering', guidance: 'Bespreek 2 sterke transferpunten voor BPV en laat studenten reflectie + verificatiecode indienen in Canvas.' }
          ],
          differentiationTips: [
            'Zorg/Welzijn-studenten: verdiep NEN 7510 als specifieke informatiebeveiligingsnorm voor de Nederlandse zorgsector.',
            'Zakelijke/ICT-studenten: verdiep de BPV-escalatieroute richting Functionaris Gegevensbescherming (FG) en crediteurenadministratie.',
            'Veilige gespreksleiding: behandel sextortion altijd vanuit de professionele omstander- en collega-rol, nooit met persoonlijke vragen.'
          ],
          discussionQuestions: [
            'Waarom leidt gemakzucht ("het systeem exporteerde die kolommen nu eenmaal") zo vaak tot onnodig grote datalekken?',
            'Hoe reageer je op je BPV-plek als een leidinggevende je onder tijdsdruk vraagt toch even snel een afwijkende factuur te betalen?',
            'Wat maakt een collega een goede, veilige omstander bij sextortion of online schaamte?'
          ],
          caseAnswerKey: [
            'Vraag 1: Medische data en BSN zijn bijzondere/onvervangbare gegevens; een lek schaadt vertrouwen en veroorzaakt langdurige zorgachterstanden.',
            'Vraag 2: AVG-dataminimalisatie bij exports, factuur-/IBAN-verificatie via eigen crediteurenregister, en directe schaamtevrije escalatie naar ICT/FG.',
            'Vraag 3: Zeg "Het is niet jouw schuld", geen schaamte, nooit betalen, geen extra beelden, screenshots bewaren zonder doorsturen, en Helpwanted.nl / Politie Zeden (0900-8844) / Meldknop.nl / Slachtofferhulp (0900-0101) + vertrouwenspersoon inschakelen.'
          ],
          careNote: 'VERPLICHTE TRAUMA-SENSITIEVE ZORGPLICHT (SEXTORTION): Spreek altijd expliciet uit: "Het is niet jouw schuld. Schaam je niet — niemand mag jou afpersen met echte of met AI gemaakte beelden (deepnudes)." Toon nooit expliciet materiaal, hanteer nul schaamte en vraag nooit om persoonlijke ervaringen in de groep. Herhaal de 3 vaste regels (nooit betalen, geen extra beelden sturen, screenshots bewaren zonder beelden door te sturen) en deel zichtbaar de 4 Nederlandse hulplijnen: Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp Nederland (0900-0101), plus de vertrouwenspersoon op school of BPV.'
        }
      },
      '4': {
        level: 4,
        week: 5,
        totalMinutes: 60,
        phaseMinutes: [8, 15, 12, 18, 7],
        introClipId: 'n4-w5-intro',
        introText: 'Welkom bij week 5 op middenkader- en SOC-niveau: Crisis Command, AVG 72-uursmeldplicht, schaamtevrije meldcultuur en het afsluitende praktijkexamen.',
        leerdoelen: [
          'Herkennen: Je identificeert geavanceerde CEO-fraude (Pathé/Crelan), recovery scams, dubbele ransomware-afpersing (KNVB) en M365-accountovername (Politie NL).',
          'Voorkomen: Je handhaaft AVG-dataminimalisatie en NEN 7510-bescherming op bijzondere persoonsgegevens (Clinical Diagnostics / GGD) en past het 4-ogenprincipe toe.',
          'Handelen, Leiden & Welzijn: Je coördineert het 8-stappenplan, 6 SOC-tickets, AVG 72u AP, ChangeYourGame-coaching en vertrouwelijke sextortion-opvang (Het is nooit jouw schuld).'
        ],
        bpvContext: 'Als aankomend middenkader-professional of SOC-coördinator integreer je techniek, AVG/NEN 7510-compliance, crisiscoördinatie en menselijk welzijn.',
        opener: {
          prompt: 'Vrijdag 16:40 uur komen tegelijk drie meldingen binnen: (1) €65.000 spoed-CEO-factuur met gewijzigd IBAN, (2) medische cliëntdata geraakt door ransomware-exfiltratie, (3) een stagiair meldt vertrouwelijk dat hij wordt afgeperst met een AI-deepnude. Welke integrale triage is juist?',
          options: [
            {
              id: 'opt-a',
              label: 'Alle drie laten liggen tot maandagochtend 09:00 uur zodat het volledige management erbij is.',
              feedback: 'Fataal op alle drie de fronten: de €65.000 is weg, de AVG 72-uursklok loopt in het weekend door én de stagiair blijft het hele weekend alleen met acute dreiging!',
              isRecommended: false
            },
            {
              id: 'opt-b',
              label: 'Parallel schakelen: betaling direct blokkeren (4-ogen/out-of-band), ICT-isolatie + FG/AVG 72-uurs AP-proces starten, en de stagiair direct vertrouwelijk en zonder schaamte opvangen ("Het is nooit jouw schuld") met Helpwanted.nl / Zeden / Meldknop / Slachtofferhulp.',
              feedback: 'Uitmuntend SOC- en middenkaderleiderschap! Je beschermt gelijktijdig financiën, wettelijke AVG/NEN 7510-compliance én menselijk welzijn.',
              isRecommended: true
            },
            {
              id: 'opt-c',
              label: 'Eerst een interne schuldvraag-mail rondsturen om te achterhalen wie de ransomware heeft binnengehaald voordat je isoleert.',
              feedback: 'Averechts! Blaming vertraagt isolatie, vernietigt de meldcultuur en laat medewerkers fouten verbergen bij toekomstige incidenten.',
              isRecommended: false
            }
          ]
        },
        theoryBlocks: [
          {
            heading: 'Herkennen & Voorkomen: Crelan (€70M), Clinical Diagnostics (NEN 7510) en SOC-preventie',
            body: 'De grootste cyberincidenten combineren zwakke procescontroles met menselijke druk: Crelan Bank (€70M CEO-fraude) en Pathé (€19,2M) tonen het belang van het 4-ogenprincipe; Clinical Diagnostics (2025, IGJ-rapport mei 2026: schending NEN 7510) en GGD CoronIT tonen het belang van AVG-dataminimalisatie en toegangsbeperking; KNVB (305 GB LockBit) en Canvas LMS (mei 2026) tonen waarom snelle isolatie en voorbereide respons onmisbaar zijn.',
            ruleRef: 'regel-1'
          },
          {
            heading: 'Handelen: SOC Crisis Command, 8-stappenplan, 13 meldpunten en AVG 72u AP',
            body: 'Coördineer elk groot incident langs het 8-stappenplan (1–4 schade stoppen incl. netwerkisolatie/RAM-behoud/accountherstel; 5–7 melden bij Fraudehelpdesk, Politie, CMI, No More Ransom en binnen 72 uur bij de Autoriteit Persoonsgegevens bij elk risico voor persoonsgegevens — ook in het weekend!; 8 schaamtevrije nazorg).',
            ruleRef: 'regel-6'
          },
          {
            heading: 'Leiden & Welzijn: veilige meldcultuur, ChangeYourGame en vertrouwelijke sextortion-opvang',
            body: 'Professioneel leiderschap omvat psychologische veiligheid: coach collega\'s na phishingfouten zonder verwijt, leid nieuwsgierig jong hacktalent via ChangeYourGame (Politie) naar legaal ethisch hacken (i.p.v. strafbare computervredebreuk) en vang sextortion-meldingen strikt vertrouwelijk op met de vaste boodschap: "Het is nooit jouw schuld." Nooit betalen, geen extra beelden, screenshots bewaren zonder doorsturen, en direct doorverwijzen naar Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101).',
            ruleRef: 'regel-6'
          }
        ],
        model3dSteps: [
          {
            step: 1,
            hotspotId: 'h1',
            title: 'Zone A: SOC Containment & Schade Stoppen (1–4)',
            pillar: 'handelen',
            body: 'Blokkeer frauduleuze betalingen, isoleer getroffen VLAN\'s met RAM-behoud, trek M365-sessies in, stel bewijs veilig en activeer out-of-band communicatie.',
            clipId: 'n4-w5-3d-s1'
          },
          {
            step: 2,
            hotspotId: 'h2',
            title: 'Zone B: 13 Meldpunten, No More Ransom & AVG 72u AP (5–7)',
            pillar: 'handelen',
            body: 'Routeer forensisch naar 112, Bank, Fraudehelpdesk, Politie, CMI, AFM, nomoreransom.org en dien binnen 72 uur de AVG-melding in bij de Autoriteit Persoonsgegevens.',
            clipId: 'n4-w5-3d-s2'
          },
          {
            step: 3,
            hotspotId: 'h3',
            title: 'Zone C: Schaamtevrije Meldcultuur & ChangeYourGame (8)',
            pillar: 'handelen',
            body: 'Bouw een cultuur waarin elke fout zonder angst gemeld wordt, coach collega\'s constructief en wijs jong ICT-talent op het legale politie-programma ChangeYourGame.',
            clipId: 'n4-w5-3d-s3'
          },
          {
            step: 4,
            hotspotId: 'h4',
            title: 'Multi-Incident Routering (6 Complexe SOC-Tickets)',
            pillar: 'herkennen',
            body: 'Prioriteer en routeer parallelle incidenten (CEO-fraude, dubbele afpersing, M365 GAL-lek, recovery scam, ID-fraude en medisch datalek) zonder blinde vlekken.',
            clipId: 'n4-w5-3d-s4'
          },
          {
            step: 5,
            hotspotId: 'h5',
            title: 'NEN 7510 / AVG-Balie & Vertrouwelijke Sextortion-Opvang',
            pillar: 'voorkomen',
            body: 'Handhaaf NEN 7510 en 4-ogenprincipe, en vang sextortion-meldingen strikt vertrouwelijk op: Het is nooit jouw schuld (Helpwanted.nl, Zeden 0900-8844, Meldknop.nl, Slachtofferhulp).',
            clipId: 'n4-w5-3d-s5'
          }
        ],
        videoNarration: [
          {
            sceneIndex: 1,
            clipId: 'n4-w5-video-s1',
            text: 'In het afsluitende praktijkexamen op niveau 4 neem je de regie op de SOC Crisis Command Desk. Je bewaakt tegelijk technische containment, AVG- en NEN 7510-compliance, financiële controles én menselijke zorg.',
            captions: [
              { start: 0.0, end: 10.0, text: 'SOC Crisis Command: techniek, AVG/NEN 7510, financiën en welzijn samen.' },
              { start: 10.0, end: 20.0, text: 'Parallelle triage volgens het 8-stappenplan voorkomt escalatie.' }
            ]
          },
          {
            sceneIndex: 2,
            clipId: 'n4-w5-video-s2',
            text: 'Kijk naar de keten van echte Europese en Nederlandse lessen: Crelan Bank verloor 70 miljoen euro door CEO-fraude, Clinical Diagnostics schond NEN 7510 met grote medische gevolgen, KNVB werd geraakt door 305 gigabyte dubbele afpersing en in mei 2026 ontkoppelden 7 Nederlandse instellingen Canvas uit voorzorg.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Crelan (€70M), Clinical Diagnostics (NEN 7510) & KNVB (305 GB).' },
              { start: 12.0, end: 24.0, text: 'Canvas LMS (mei 2026): snel uit voorzorg ontkoppelen beperkt risico.' }
            ]
          },
          {
            sceneIndex: 3,
            clipId: 'n4-w5-video-s3',
            text: 'Goed leiderschap stopt niet bij firewalls. Coördineer de 72-uurs AVG-meldplicht bij de AP, stimuleer een schaamtevrije meldcultuur met ChangeYourGame voor jong talent, en vang sextortion vertrouwelijk op: het is nooit jouw schuld — verwijs naar Helpwanted.nl, Politie Zeden 0900-8844, Meldknop.nl en Slachtofferhulp 0900-0101.',
            captions: [
              { start: 0.0, end: 12.0, text: 'Borg AVG 72u AP, veilige meldcultuur en ChangeYourGame-coaching.' },
              { start: 12.0, end: 24.0, text: 'Sextortion: Het is nooit jouw schuld — Helpwanted.nl, Zeden, Meldknop, Slachtofferhulp.' }
            ]
          },
          {
            sceneIndex: 4,
            clipId: 'n4-w5-video-s4',
            text: 'Bewijs nu je vakmanschap in de 6 stations van het niveau 4 praktijkexamen. Scoor minimaal 80 procent om jouw ROC van Amsterdam certificaat en verifieerbare Canvas-code te behalen.',
            captions: [
              { start: 0.0, end: 10.0, text: 'Voltooi alle 6 stations van SOC Crisis Command & Praktijkexamen.' },
              { start: 10.0, end: 20.0, text: 'Scoor ≥80% voor jouw ROC van Amsterdam certificaat en Canvas-code.' }
            ]
          }
        ],
        caseDossier: {
          id: 'case-n4-w5',
          incidentId: 'crelan-bank-belgie',
          title: 'Crelan Bank (€70M CEO-fraude) & Integrale SOC Crisis Command (NEN 7510 / AVG 72u / Welzijn)',
          contextBadge: 'Organisatie & SOC',
          scenarioNl: 'In de Europese praktijkzaak bij de Belgische Crelan Bank (gedocumenteerd door Veiliginternetten.nl) wisten criminelen via phishing en CEO-fraude met vervalste bestuurlijke opdrachten €70 miljoen buit te maken. In deze eindcasus combineer je die bestuurlijke betaalcrisis met lessen uit Clinical Diagnostics (2025, NEN 7510), KNVB (2023, dubbele afpersing), TU/e (2025) en Canvas LMS (mei 2026).',
          timeline: [
            { step: 1, dateLabel: 'Fase 1 — Infiltratie & misleiding', event: 'Aanvallers vervalsen bestuurlijke betaalopdrachten via gerichte phishing en CEO-fraude richting sleutelmedewerkers.' },
            { step: 2, dateLabel: 'Fase 2 — Omzeiling controle', event: 'Door hoge autoriteitsdruk en urgentie worden reguliere 4-ogen- en terugbelcontroles onvoldoende gehandhaafd.' },
            { step: 3, dateLabel: 'Fase 3 — Financiële schade', event: 'De vervalste overboekingen leiden bij Crelan Bank tot een gerapporteerde schade van €70 miljoen.' },
            { step: 4, dateLabel: 'Fase 4 — Crisisgovernance & cultuur', event: 'Organisaties herinrichten 4-ogen-betaalbeheersing, 72-uurs meldprocessen en een schaamtevrije meldcultuur waarin tegenspraak wordt beloond.' }
          ],
          redFlagIds: ['rf-1', 'rf-2', 'rf-5', 'rf-8', 'rf-9'],
          analysisQuestions: [
            {
              id: 'q1',
              question: 'Welke overeenkomst tussen Crelan Bank (€70M) en Pathé (€19,2M) toont aan dat organisaties niet op hiërarchische gehoorzaamheid maar op harde procescontroles moeten bouwen?',
              hint: 'Kijk naar autoriteitsdruk, geheimhouding en het 4-ogenprincipe.',
              modelAnswer: 'In beide zaken gebruikten aanvallers de naam en autoriteit van de hoogste top met geheimhouding en spoed om controle te omzeilen; alleen een uitzonderingsloos 4-ogen- en out-of-band terugbelprotocol (en een cultuur waarin tegenspraak mag) voorkomt dit.'
            },
            {
              id: 'q2',
              question: 'Hoe pas je de AVG 72-uursmeldplicht en NEN 7510-lessen (Clinical Diagnostics 2025) toe tijdens een weekend-incident met ransomware en mogelijke data-exfiltratie?',
              hint: 'Telt het weekend mee voor de 72-uursklok, en wie schakel je direct in?',
              modelAnswer: 'Ja, de 72-uursklok start zodra het incident bekend is en loopt gewoon door in het weekend. Schakel direct FG/CISO in, documenteer welke bijzondere gegevens geraakt zijn (NEN 7510), doe zo nodig een voorlopige AP-melding binnen 72 uur en vul die later forensisch aan.'
            },
            {
              id: 'q3',
              question: 'Hoe combineer je als middenkader-professional een open meldcultuur met het begeleiden van nieuwsgierig jong hacktalent op je stage- of werkplek?',
              hint: 'Denk aan psychologische veiligheid, HALT-bewustzijn en het politieprogramma ChangeYourGame.',
              modelAnswer: 'Beloon vroege foutmeldingen zonder verwijt (geen blaming), leg transparant de juridische grens van computervredebreuk (max. 2 jr cel / €20.500 boete / geen VOG) uit en wijs nieuwsgierig talent actief op het legale programma ChangeYourGame (Politie) en verantwoorde CVD (coordinated vulnerability disclosure).'
            },
            {
              id: 'q4',
              question: 'Een jonge collega meldt vertrouwelijk bij jou dat hij/zij wordt afgeperst met een (AI-)intiem beeld. Wat is jouw exacte 4-staps handelingsprotocol als leidinggevende/coach?',
              hint: 'Combineer vertrouwelijkheid, de verplichte kernboodschap, de 3 regels en alle 4 de Nederlandse hulplijnen.',
              modelAnswer: '1) Garandeer strikte vertrouwelijkheid en spreek expliciet uit: "Het is nooit jouw schuld" (nul schaamte); 2) Help direct de 3 regels toe te passen: nooit betalen, geen extra beelden sturen, screenshots van chats/profielen bewaren zonder beelden door te sturen; 3) Begeleid direct naar de 4 Nederlandse hulplijnen: Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101) plus interne vertrouwenspersoon; 4) Vraag nooit naar expliciete details of foto\'s.'
            }
          ],
          checklistTitle: 'SOC Crisis Command, AVG 72u & Leiderschaps-Audit (N4)',
          checklistItems: [
            { id: 'chk-1', text: 'Ik coördineer het 8-stappenplan parallel (schade stoppen 1–4, melden 5–7, nazorg 8) ook buiten kantoortijd.' },
            { id: 'chk-2', text: 'Ik handhaaf een uitzonderingsloos 4-ogen- en out-of-band terugbelprotocol tegen CEO-fraude (Crelan/Pathé).' },
            { id: 'chk-3', text: 'Ik borg AVG-dataminimalisatie en NEN 7510 op bijzondere persoonsgegevens (Clinical Diagnostics/GGD).' },
            { id: 'chk-4', text: 'Ik start de AVG 72-uurs AP-meldplicht direct (ook in het weekend) en routeer feilloos naar alle 13 NL-meldpunten.' },
            { id: 'chk-5', text: 'Ik wijs dubbele afpersing en recovery scams af, benut nomoreransom.org en coach zonder blaming.' },
            { id: 'chk-6', text: 'Ik bouw aan een schaamtevrije meldcultuur en ken ChangeYourGame (Politie) voor jong hacktalent.' },
            { id: 'chk-7', text: 'Ik vang sextortion strikt vertrouwelijk op ("Het is nooit jouw schuld") via Helpwanted.nl, Zeden (0900-8844), Meldknop.nl en Slachtofferhulp (0900-0101).' }
          ]
        },
        reflection: {
          summaryPoints: [
            'Integrale weerbaarheid verenigt techniek (containment/IAM), governance (4-ogen, NEN 7510, AVG 72u AP) en menselijke cultuur.',
            'Crelan (€70M), Clinical Diagnostics (2025), KNVB (2023) en Canvas (2026) bewijzen dat voorbereide triage het verschil maakt.',
            'Een veilige meldcultuur, ChangeYourGame en vertrouwelijke sextortion-opvang ("Het is nooit jouw schuld") horen bij modern mbo-leiderschap.'
          ],
          selfCheckPrompts: [
            'Ik kan bij parallelle crisismeldingen zowel financieel, juridisch (AVG 72u) als menselijk de juiste triage uitvoeren.',
            'Ik weet hoe ik een schaamtevrije meldcultuur veranker in een team of BPV-organisatie.',
            'Ik kan een collega bij sextortion strikt vertrouwelijk en zonder oordeel naar de 4 NL-hulplijnen begeleiden.'
          ],
          privatePlaceholder: 'Bijvoorbeeld: Ik combineer technische hygiëne met het actief ondersteunen van mijn omgeving bij online incidenten.',
          stagePlaceholder: 'Bijvoorbeeld: Op mijn BPV-plek bespreek ik het incident-escalatieplan, de 72-uurs AVG-route en de rol van de vertrouwenspersoon.'
        },
        teacherPlan: {
          materials: [
            'Digibord met het 3D Crisis Command Podium en de multi-incident matrix (Crelan / Clinical Diagnostics / KNVB / Canvas)',
            'Laptops voor SOC Crisis Command, AVG 72u & Praktijkexamen (Niveau 4)',
            'K0023 / Burgerschap (aug 2027) afsluitend reflectie- en certificeringskader'
          ],
          phaseGuide: [
            { phase: 1, minutes: 8, werkvorm: 'Vrijdag 16:40 uur crisis-triage', guidance: 'Laat studenten de 3 parallelle incidenten prioriteren en direct benoemen waarom de AVG-klok én menselijke zorg niet tot maandag wachten.' },
            { phase: 2, minutes: 15, werkvorm: '3D-podium + geïntegreerde video', guidance: 'Synthetiseer alle 5 weken (Crelan, Clinical Diagnostics/NEN 7510, KNVB, Canvas 2026, ChangeYourGame en sextortion-opvang).' },
            { phase: 3, minutes: 12, werkvorm: 'Bestuurlijke casusanalyse', guidance: 'Groepjes beantwoorden de 4 vragen en verdedigen kort hun triage-keuzes.' },
            { phase: 4, minutes: 18, werkvorm: 'Praktijkexamen N4 (≥80%)', guidance: 'Studenten maken SOC Crisis Command, AVG 72u & Praktijkexamen (6 stations, ≥80%) en bewaren certificaat + verificatiecode.' },
            { phase: 5, minutes: 7, werkvorm: 'Afronding & certificering', guidance: 'Laat studenten hun eindreflectie + verificatiecode kopiëren voor Canvas en koppel dit aan K0023 & Burgerschap.' }
          ],
          differentiationTips: [
            'ICT/Security-studenten: verdiep de voorlopige (gefaseerde) AVG-melding bij de AP binnen 72 uur wanneer het forensisch onderzoek nog loopt.',
            'Management/Zorg-studenten: verdiep de aansluiting tussen NEN 7510, IGJ-toezicht en leiderschap bij psychologische veiligheid.',
            'Zorgvuldige gespreksleiding: benader de sextortion-casus altijd strikt professioneel vanuit de leidinggevende/vertrouwensrol, nooit persoonlijk.'
          ],
          discussionQuestions: [
            'Waarom blijkt het creëren van een cultuur waarin medewerkers "nee" durven zeggen tegen de directie lastiger dan het installeren van een firewall?',
            'Hoe zorg je ervoor dat de AVG 72-uursmeldplicht ook op vrijdagavond of in een vakantieperiode haalbaar blijft?',
            'Welke verantwoordelijkheid heb jij als toekomstig middenkader-professional voor het digitaal welzijn van jongere stagiairs?'
          ],
          caseAnswerKey: [
            'Vraag 1: Autoriteitsdruk + geheimhouding omzeilden controles bij Crelan (€70M) en Pathé (€19,2M); alleen uitzonderingsloos 4-ogen, out-of-band terugbellen en veilige tegenspraak voorkomen dit.',
            'Vraag 2: De 72-uursklok loopt in het weekend door; direct FG/CISO inschakelen, impact op bijzondere gegevens (NEN 7510) vaststellen en binnen 72u een (voorlopige) AP-melding doen.',
            'Vraag 3: Fouten zonder blaming belonen, grenzen van computervredebreuk (HALT/VOG) duidelijk maken en talent wijzen op ChangeYourGame (Politie) en CVD.',
            'Vraag 4: Strikte vertrouwelijkheid + expliciet "Het is nooit jouw schuld", 3 regels (nooit betalen, geen extra beelden, screenshots bewaren zonder doorsturen), direct begeleiden naar Helpwanted.nl / Politie Zeden (0900-8844) / Meldknop.nl / Slachtofferhulp (0900-0101) + vertrouwenspersoon, nooit om expliciete beelden vragen.'
          ],
          careNote: 'VERPLICHTE TRAUMA-SENSITIEVE ZORGPLICHT (SEXTORTION): Spreek altijd expliciet uit: "Het is nooit jouw schuld. Schaam je niet — niemand mag jou afpersen met echte of met AI gemaakte beelden (deepnudes)." Toon nooit expliciete beelden en dwing nooit persoonlijke onthullingen in de groep af. Train niveau 4 studenten in strikt vertrouwelijke opvang zonder schaamte, de 3 vaste regels (nooit betalen, geen extra beelden sturen, screenshots bewaren zonder beelden door te sturen) en directe verwijzing naar de 4 Nederlandse hulplijnen: Helpwanted.nl, Politie afdeling Zeden (0900-8844), Meldknop.nl en Slachtofferhulp Nederland (0900-0101), naast de interne vertrouwenspersoon.'
        }
      }
    }
  };

  var weeks = {
    '1': week1,
    '2': week2,
    '3': week3,
    '4': week4,
    '5': week5
  };

  function resolveWeekKey(weekOrSlug) {
    if (typeof weekOrSlug === 'number') {
      if (weekOrSlug >= 1 && weekOrSlug <= 5 && Math.floor(weekOrSlug) === weekOrSlug) {
        return String(weekOrSlug);
      }
      return null;
    }
    if (typeof weekOrSlug === 'string') {
      var trimmed = weekOrSlug.trim().toLowerCase();
      var numMatch = /^(?:w|week[-_\s]?)?([1-5])$/.exec(trimmed);
      if (numMatch) {
        return numMatch[1];
      }
      var keys = ['1', '2', '3', '4', '5'];
      for (var i = 0; i < keys.length; i++) {
        var wk = weeks[keys[i]];
        if (wk && wk.slug === trimmed) {
          return keys[i];
        }
      }
    }
    return null;
  }

  function resolveLevelKey(levelInput) {
    if (typeof levelInput === 'number') {
      if (levelInput >= 1 && levelInput <= 4 && Math.floor(levelInput) === levelInput) {
        return String(levelInput);
      }
      return null;
    }
    if (typeof levelInput === 'string') {
      var trimmed = levelInput.trim().toLowerCase();
      var m = /^(?:n|niveau[-_\s]?)?([1-4])$/.exec(trimmed);
      if (m) {
        return m[1];
      }
    }
    return null;
  }

  function getWeek(weekOrSlug) {
    var wkKey = resolveWeekKey(weekOrSlug);
    if (!wkKey || !Object.prototype.hasOwnProperty.call(weeks, wkKey)) {
      return null;
    }
    return weeks[wkKey];
  }

  function getLesson(levelInput, weekOrSlug) {
    var wk = getWeek(weekOrSlug);
    var lvlKey = resolveLevelKey(levelInput);
    if (!wk || !lvlKey || !Object.prototype.hasOwnProperty.call(wk.levels, lvlKey)) {
      return null;
    }
    return wk.levels[lvlKey];
  }

  function getCaseDossier(levelInput, weekOrSlug) {
    var lesson = getLesson(levelInput, weekOrSlug);
    return lesson ? lesson.caseDossier : null;
  }

  function getTeacherPlan(levelInput, weekOrSlug) {
    var lesson = getLesson(levelInput, weekOrSlug);
    return lesson ? lesson.teacherPlan : null;
  }

  function buildLessonClips(wk, lesson) {
    var out = [];
    out.push({
      id: lesson.introClipId,
      level: lesson.level,
      week: lesson.week,
      kind: 'intro',
      index: 0,
      title: 'Week ' + lesson.week + ' (Niveau ' + lesson.level + '): Lesintroductie',
      text: lesson.introText,
      subtitles: null
    });
    for (var s = 0; s < lesson.model3dSteps.length; s++) {
      var stepObj = lesson.model3dSteps[s];
      out.push({
        id: stepObj.clipId,
        level: lesson.level,
        week: lesson.week,
        kind: '3d',
        index: stepObj.step,
        title: stepObj.title,
        text: stepObj.body,
        subtitles: null
      });
    }
    for (var v = 0; v < lesson.videoNarration.length; v++) {
      var vn = lesson.videoNarration[v];
      var scene = wk.videoScenes[v];
      out.push({
        id: vn.clipId,
        level: lesson.level,
        week: lesson.week,
        kind: 'video',
        index: vn.sceneIndex,
        title: scene ? scene.title : ('Scene ' + vn.sceneIndex),
        text: vn.text,
        subtitles: vn.captions
      });
    }
    return out;
  }

  function listNarrationClips(levelInput, weekOrSlug) {
    if (arguments.length > 0 && levelInput !== null && typeof levelInput !== 'undefined') {
      var wkSingle = getWeek(weekOrSlug);
      var lessonSingle = getLesson(levelInput, weekOrSlug);
      if (!wkSingle || !lessonSingle) {
        return [];
      }
      return buildLessonClips(wkSingle, lessonSingle);
    }
    var allClips = [];
    var lvlKeys = ['1', '2', '3', '4'];
    var wkKeys = ['1', '2', '3', '4', '5'];
    for (var li = 0; li < lvlKeys.length; li++) {
      for (var wi = 0; wi < wkKeys.length; wi++) {
        var wkObj = weeks[wkKeys[wi]];
        var lesObj = wkObj.levels[lvlKeys[li]];
        var subset = buildLessonClips(wkObj, lesObj);
        for (var ci = 0; ci < subset.length; ci++) {
          allClips.push(subset[ci]);
        }
      }
    }
    return allClips;
  }

  var ROCVA_LESSONS = {
    version: '1.0.0',
    institution: 'ROC van Amsterdam (Alle mbo-colleges)',
    weeks: weeks,
    getWeek: getWeek,
    getLesson: getLesson,
    getCaseDossier: getCaseDossier,
    getTeacherPlan: getTeacherPlan,
    listNarrationClips: listNarrationClips
  };

  return deepFreeze(ROCVA_LESSONS);
});
