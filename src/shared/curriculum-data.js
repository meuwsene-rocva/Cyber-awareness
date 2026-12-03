/* ==========================================================================
   ROC van Amsterdam — MBO College Westpoort
   Authoritative Curriculum, Frameworks, Meldpunten & 21 Real-World Incidents
   Dual-runtime (Browser window.ROCVA_CURRICULUM + Node CommonJS module.exports)
   ========================================================================== */

(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCVA_CURRICULUM = api;
  } else if (root && typeof root === 'object') {
    root.ROCVA_CURRICULUM = api;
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

  var levels = {
    1: {
      level: 1,
      name: 'MBO Niveau 1 (Entree)',
      shortName: 'Niveau 1 · Entree',
      nlqf: 'NLQF 1',
      eqf: 'EQF 1',
      isced: 'ISCED 2',
      taalniveau: '1F / A2–B1 eenvoudig Nederlands (formeel uitstroomdoel 2F)',
      mboRaad: 'Oriëntatie → Niveau A (4.1 & 4.2)',
      digComp: 'Basic A1 (Niveau 1)',
      sbb: 'Voorbereiding K0022 Digitale vaardigheden basis',
      scaffolding: {
        hintsEnabled: true,
        readAloud: true,
        maxHints: 99,
        maxSentenceWords: 12,
        autoStepChecklist: true,
        timePressure: false
      },
      toneGuidance: 'Korte actieve zinnen (≤12 woorden), alledaagse taal, elk begrip direct uitgelegd, duidelijke iconen, onbeperkte hulpknop en voorleesknop (speechSynthesis).',
      summaryNl: 'Je leert stap voor stap neppe berichten herkennen. Je beschermt je wachtwoord en pas. Gaat er iets mis? Dan vraag je meteen hulp.',
      autonomyNl: 'Eenvoudige uitvoerende taken in het dagelijks leven en op school met directe stap-voor-stap begeleiding.'
    },
    2: {
      level: 2,
      name: 'MBO Niveau 2 (Basisberoeps)',
      shortName: 'Niveau 2 · Basisberoeps',
      nlqf: 'NLQF 2',
      eqf: 'EQF 2',
      isced: 'ISCED 3 (Startkwalificatie)',
      taalniveau: '2F basis MBO-Nederlands',
      mboRaad: 'Niveau A (4.1 & 4.2)',
      digComp: 'Basic A2 (Niveau 2–3)',
      sbb: 'K0022 Digitale vaardigheden basis',
      scaffolding: {
        hintsEnabled: true,
        readAloud: false,
        maxHints: 2,
        maxSentenceWords: 18,
        autoStepChecklist: true,
        timePressure: false
      },
      toneGuidance: 'Helder alledaags 2F-Nederlands; kernbegrippen (phishing, 2FA, geldezel, IBAN) kort uitgelegd; max. 2 optionele hints per casus.',
      summaryNl: 'Je herkent zelfstandig veelvoorkomende online trucs (pakket-sms, nepshop, geldezel, 2FA-scam) en past veilige basisregels toe in privé, op school en op je eerste stage.',
      autonomyNl: 'Zelfstandig uitvoeren van duidelijke, veelvoorkomende veiligheidstaken in privé-, school- en basis-stagesituaties.'
    },
    3: {
      level: 3,
      name: 'MBO Niveau 3 (Vakopleiding)',
      shortName: 'Niveau 3 · Vakopleiding',
      nlqf: 'NLQF 3',
      eqf: 'EQF 3',
      isced: 'ISCED 3',
      taalniveau: '2F beroepsgericht MBO-Nederlands',
      mboRaad: 'Niveau B (4.1 & 4.2)',
      digComp: 'Intermediate B1–B2 (Niveau 3–4)',
      sbb: 'K0022 basis / K0023 gevorderd',
      scaffolding: {
        hintsEnabled: false,
        readAloud: false,
        maxHints: 0,
        maxSentenceWords: 24,
        autoStepChecklist: false,
        timePressure: true
      },
      toneGuidance: 'Beroepsgericht 2F-Nederlands voor stage/BPV (social engineering, quishing, MFA, VPN, AVG-datalek, seed phrase); geen automatische hints; inclusief foutloze AI-phishing.',
      summaryNl: 'Je handelt zelfstandig op school en stage (BPV): je doorziet foutloze AI-phishing, beveiligt werk- en privéapparaten (BYOD), beschermt klantgegevens en voert eerste hulp bij incidenten uit.',
      autonomyNl: 'Zelfstandig handelen in gevarieerde privé- en BPV-situaties met verantwoordelijkheid voor eigen werk en klantgegevens.'
    },
    4: {
      level: 4,
      name: 'MBO Niveau 4 (Middenkader / Specialist)',
      shortName: 'Niveau 4 · Middenkader',
      nlqf: 'NLQF 4',
      eqf: 'EQF 4',
      isced: 'ISCED 3 (HBO-doorstroom)',
      taalniveau: '3F professioneel MBO-Nederlands',
      mboRaad: 'Niveau B → C (4.1 & 4.2)',
      digComp: 'Intermediate B2 → Advanced C1 (Niveau 4–5)',
      sbb: 'K0023 Digitale vaardigheden gevorderd',
      scaffolding: {
        hintsEnabled: false,
        readAloud: false,
        maxHints: 0,
        maxSentenceWords: 30,
        autoStepChecklist: false,
        timePressure: true
      },
      toneGuidance: 'Professioneel 3F-Nederlands met technische, juridische en organisatorische diepgang (SPF/DKIM/DMARC, least privilege, AVG 72u AP, 4-ogenprincipe, CEO-fraude, meldcultuur & collega\'s coachen).',
      summaryNl: 'Je analyseert complexe cyberrisico\'s op organisatieniveau (e-mailheaders, rechtenbeheer, deepfake-videocalls, ransomware-containment en AVG-datalekmelding) en coacht collega\'s naar een sterke meldcultuur.',
      autonomyNl: 'Volledig zelfstandig in complexe en onbekende situaties; leidinggevende, adviserende en coachende voorbeeldfunctie (CS4.1.11, CS4.2.18).'
    }
  };

  var basisregels = [
    {
      id: 'regel-1',
      number: 1,
      rule: 'Eerst checken, dan klikken.',
      explanation: 'Klik niet op een link in een onverwacht bericht. Ga zelf naar de bekende website of app.',
      simpleNl: 'Klik niet zomaar op een link. Ga zelf naar de echte app.',
      weeks: [1, 2, 3, 4, 5]
    },
    {
      id: 'regel-2',
      number: 2,
      rule: 'Hang op, klik weg, bel je bank.',
      explanation: 'Banken, de Belastingdienst en de politie vragen nooit in een mail, sms of app om je pincode, inlogcode of bankpas.',
      simpleNl: 'Vraagt iemand om je pincode of bankpas? Hang op en bel je bank.',
      weeks: [1, 3, 5]
    },
    {
      id: 'regel-3',
      number: 3,
      rule: 'Niet gebeld = geen geld.',
      explanation: 'Maak nooit geld over alleen omdat je een appje, mail of (nep)stem hoort. Bel de persoon eerst zelf op een nummer dat jíj al kende.',
      simpleNl: 'Vraagt iemand via WhatsApp om geld? Bel eerst zelf het oude nummer.',
      weeks: [3, 5]
    },
    {
      id: 'regel-4',
      number: 4,
      rule: 'Te mooi om waar te zijn, is het meestal ook.',
      explanation: 'Snel veel geld verdienen, een product dat veel te goedkoop is, of een baan zonder moeite: wees extra alert.',
      simpleNl: 'Snel rijk worden of veel te goedkoop? Dat is bijna altijd nep.',
      weeks: [3, 5]
    },
    {
      id: 'regel-5',
      number: 5,
      rule: 'Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.',
      explanation: 'Deel deze gegevens met niemand. Ook niet met "de bank", "de politie" of een bekende in een chat.',
      simpleNl: 'Geef nooit je wachtwoord, inlogcode, pinpas of ID aan een ander.',
      weeks: [2, 3, 5]
    },
    {
      id: 'regel-6',
      number: 6,
      rule: 'Twijfel je? Doe het niet.',
      explanation: 'Twijfel je of iets klopt? Stop ermee en praat erover met iemand die je vertrouwt.',
      simpleNl: 'Twijfel je? Stop en vraag hulp aan iemand die je vertrouwt.',
      weeks: [1, 2, 3, 4, 5]
    }
  ];

  var redFlagsAiWarning = 'Let op (NCSC): door AI staan er steeds minder spelfouten in nepmails. Een bericht dat er professioneel en foutloos uitziet, is dus niet automatisch echt!';

  var redFlags = [
    {
      id: 'rf-1',
      number: 1,
      label: 'Spoed of dreiging',
      description: 'Er moet iets heel snel. Anders wordt je account geblokkeerd, mis je een pakket, of zit iemand "in nood".',
      simpleNl: 'Iemand zet druk: je moet nu meteen betalen of klikken.',
      weeks: [1, 3, 5]
    },
    {
      id: 'rf-2',
      number: 2,
      label: 'Vraag om geld, codes of ID',
      description: 'Er wordt gevraagd om geld, codes, inloggegevens, een bankpas of een kopie van je ID.',
      simpleNl: 'Iemand vraagt om geld, een inlogcode, je pinpas of je ID.',
      weeks: [1, 2, 3, 5]
    },
    {
      id: 'rf-3',
      number: 3,
      label: 'Link, QR, bijlage of app',
      description: 'Je moet op een link klikken, een QR-code scannen, een bijlage openen of een programma installeren.',
      simpleNl: 'Je moet klikken, een QR-code scannen of een app installeren.',
      weeks: [1, 3, 4]
    },
    {
      id: 'rf-4',
      number: 4,
      label: 'Onverwachte afzender',
      description: 'Het bericht komt onverwacht, of van een organisatie waar jij geen klant bent.',
      simpleNl: 'Het bericht komt opeens van een bedrijf dat je niet kent.',
      weeks: [1, 3]
    },
    {
      id: 'rf-5',
      number: 5,
      label: 'Subtiel afwijkend adres',
      description: 'Het e-mailadres of de website lijkt bijna echt, maar wijkt een beetje af.',
      simpleNl: 'Het adres lijkt echt, maar er zit een raar stukje in.',
      weeks: [1, 3]
    },
    {
      id: 'rf-6',
      number: 6,
      label: 'Nieuw telefoonnummer',
      description: 'Iemand heeft een nieuw telefoonnummer en vraagt je het oude nummer te verwijderen.',
      simpleNl: 'Een bekende appt vanaf een nieuw nummer over geld.',
      weeks: [3, 5]
    },
    {
      id: 'rf-7',
      number: 7,
      label: 'Te mooi om waar te zijn',
      description: 'De beloning is veel te hoog voor weinig werk, of de prijs is veel te laag.',
      simpleNl: 'Het loon is veel te hoog. Of de prijs is veel te laag.',
      weeks: [3]
    },
    {
      id: 'rf-8',
      number: 8,
      label: 'Geheimhouding',
      description: 'Je mag er met niemand over praten.',
      simpleNl: 'Je mag het aan niemand vertellen.',
      weeks: [1, 3, 5]
    },
    {
      id: 'rf-9',
      number: 9,
      label: 'Buiten officieel platform',
      description: 'Je moet buiten het officiële platform verder praten of betalen (niet via Marktplaats, Indeed of je bank-app).',
      simpleNl: 'Je moet weg uit Marktplaats, Indeed of je eigen bank-app.',
      weeks: [1, 3]
    }
  ];

  var dtcPhishingBingo = [
    { id: 'bingo-1', number: 1, label: 'E-mail van bank of overheid (KVK/Belastingdienst)', note: '' },
    { id: 'bingo-2', number: 2, label: '"Klik hier om in te loggen"', note: '' },
    { id: 'bingo-3', number: 3, label: '"Er gaat iets verlopen"', note: '' },
    { id: 'bingo-4', number: 4, label: '"Let op: belangrijk!"', note: '' },
    { id: 'bingo-5', number: 5, label: '"Spoed" of "urgent"', note: '' },
    { id: 'bingo-6', number: 6, label: 'Uitroepteken', note: '' },
    { id: 'bingo-7', number: 7, label: 'Geen persoonlijke aanhef', note: 'Let op: een gepersonaliseerde mail met jouw naam kan óók phishing zijn.' },
    { id: 'bingo-8', number: 8, label: 'Afzender e-mailadres ziet er vreemd uit', note: '' },
    { id: 'bingo-9', number: 9, label: 'Onverwacht verzoek van een bekende (spoofing)', note: '' },
    { id: 'bingo-10', number: 10, label: 'E-mailbijlage (PDF/Word/macro-malware)', note: '' },
    { id: 'bingo-11', number: 11, label: 'Taalfouten', note: 'Let op (NCSC): taalfouten nemen snel af door generatieve AI — foutloos Nederlands betekent niet veilig!' },
    { id: 'bingo-12', number: 12, label: 'Actueel nieuws als haakje', note: '' }
  ];

  var incidentPrinciple = 'Volgorde is belangrijk: eerst de schade stoppen, daarna melden.';

  var incidentSteps = [
    {
      step: 1,
      id: 'step-1-stop',
      phase: 'schade-stoppen',
      title: 'Stop',
      action: 'Reageer niet meer, betaal niets meer, deel geen extra gegevens of beelden. Bij een gesprek dat nú nog loopt en waarbij geld of toegang dreigt: bel 112.',
      simpleNl: 'Stop meteen. Betaal niets. Gebeurt het nu? Bel 112.',
      meldpuntIds: ['noodnummer-112']
    },
    {
      step: 2,
      id: 'step-2-bewijs',
      phase: 'schade-stoppen',
      title: 'Bewijs bewaren',
      action: 'Maak screenshots van chats, e-mails, websites, telefoonnummers, IBAN\'s en transacties. Verwijder nog niet alles.',
      simpleNl: 'Maak screenshots van chats, mails en nummers. Wis nog niets.',
      meldpuntIds: []
    },
    {
      step: 3,
      id: 'step-3-bank',
      phase: 'schade-stoppen',
      title: 'Bank bellen',
      action: 'Bel je eigen bank op een nummer dat je zelf opzoekt (niet het nummer uit het scam-bericht). Vraag om transacties te blokkeren of terug te draaien.',
      simpleNl: 'Bel zelf je eigen bank. Zoek het nummer zelf op.',
      meldpuntIds: ['eigen-bank']
    },
    {
      step: 4,
      id: 'step-4-accounts',
      phase: 'schade-stoppen',
      title: 'Accounts beveiligen',
      action: 'Wijzig je wachtwoorden (ook op andere accounts waar je hetzelfde wachtwoord gebruikte), zet 2FA aan en verwijder onbekende sessies of doorstuurregels.',
      simpleNl: 'Verander je wachtwoord en zet 2FA aan.',
      meldpuntIds: ['checkjehack']
    },
    {
      step: 5,
      id: 'step-5-fraudehelpdesk',
      phase: 'melden',
      title: 'Melden bij de Fraudehelpdesk',
      action: 'Meld via fraudehelpdesk.nl of bel 088-786 73 72 (vanaf 16 jaar). Zij geven advies en waarschuwen anderen, maar doen zelf geen opsporing.',
      simpleNl: 'Meld het bij de Fraudehelpdesk (088-786 73 72) voor advies.',
      meldpuntIds: ['fraudehelpdesk']
    },
    {
      step: 6,
      id: 'step-6-politie',
      phase: 'melden',
      title: 'Aangifte bij de politie',
      action: 'Doe aangifte via politie.nl (met DigiD, o.a. bij hulpvraagfraude en vormen van phishing) of bel 0900-8844 voor een afspraak. Zonder aangifte start geen opsporing.',
      simpleNl: 'Doe aangifte bij de politie via politie.nl of 0900-8844.',
      meldpuntIds: ['politie']
    },
    {
      step: 7,
      id: 'step-7-extra-meldingen',
      phase: 'melden',
      title: 'Extra meldingen',
      action: 'Meld ook bij de geïmiteerde organisatie, WhatsApp/social media, het Centraal Meldpunt Identiteitsfraude (CMI, 088-900 1000) bij ID-misbruik, Helpwanted.nl bij sextortion, Meldknop.nl voor advies, of Slachtofferhulp (0900-0101).',
      simpleNl: 'Meld ook bij het platform, CMI (ID), Helpwanted of Slachtofferhulp.',
      meldpuntIds: ['cmi', 'helpwanted', 'meldknop', 'slachtofferhulp']
    },
    {
      step: 8,
      id: 'step-8-praten',
      phase: 'herstel',
      title: 'Praat erover',
      action: 'Schaam je niet: oplichting overkomt heel veel mensen. Vertel het aan iemand die je vertrouwt: ouder, mentor, buddy of vertrouwenspersoon op school.',
      simpleNl: 'Schaam je niet. Praat erover met je mentor, ouders of een vriend.',
      meldpuntIds: ['slachtofferhulp']
    }
  ];

  var meldpunten = [
    {
      id: 'fraudehelpdesk',
      name: 'Fraudehelpdesk',
      category: 'melding',
      situatie: 'Advies en melding van fraude (vanaf 16 jaar; geen opsporing)',
      phone: '088-786 73 72',
      domain: 'fraudehelpdesk.nl',
      url: 'https://www.fraudehelpdesk.nl/',
      weeks: [1, 3, 4, 5]
    },
    {
      id: 'politie',
      name: 'Politie (aangifte & melding)',
      category: 'opsporing',
      situatie: 'Aangifte (nodig voor opsporing), of twijfel over de vorm van het delict',
      phone: '0900-8844',
      domain: 'politie.nl',
      url: 'https://www.politie.nl/',
      weeks: [1, 2, 3, 4, 5]
    },
    {
      id: 'noodnummer-112',
      name: '112 (Spoed / lopende scam)',
      category: 'spoed',
      situatie: 'Scam die op dit moment gebeurt, acuut gevaar of geld dat nu wordt afgehaald',
      phone: '112',
      domain: null,
      url: null,
      weeks: [1, 3, 5]
    },
    {
      id: 'eigen-bank',
      name: 'Je eigen bank',
      category: 'bank',
      situatie: 'Bankzaken, passen blokkeren en betalingen proberen terug te draaien (Hang op, klik weg, bel je bank)',
      phone: 'Nummer zelf opzoeken (nooit uit het bericht)',
      domain: 'veiligbankieren.nl',
      url: 'https://www.veiligbankieren.nl/',
      weeks: [1, 2, 3, 4, 5]
    },
    {
      id: 'check-veiliginternetten',
      name: 'Check.veiliginternetten.nl / Checkjelinkje / ScamCheck',
      category: 'check-tool',
      situatie: 'Verdachte link of website controleren zonder te klikken',
      phone: null,
      domain: 'check.veiliginternetten.nl',
      url: 'https://check.veiliginternetten.nl/',
      weeks: [1, 3, 5]
    },
    {
      id: 'politie-checkdeverkoper',
      name: 'Politie Check de Verkoper',
      category: 'check-tool',
      situatie: 'Verkoper, IBAN, telefoonnummer, e-mail of webadres checken vóór betaling',
      phone: null,
      domain: 'politie.nl/checkdeverkoper',
      url: 'https://www.politie.nl/aangifte-of-melding-doen/controleer-handelspartij.html',
      weeks: [3, 5]
    },
    {
      id: 'stopheling',
      name: 'Stopheling.nl',
      category: 'check-tool',
      situatie: 'Checken of een tweedehands product als gestolen staat geregistreerd (heling voorkomen)',
      phone: null,
      domain: 'stopheling.nl',
      url: 'https://www.stopheling.nl/',
      weeks: [3, 5]
    },
    {
      id: 'checkjehack',
      name: 'Checkjehack.nl / Have I Been Pwned',
      category: 'check-tool',
      situatie: 'Checken of jouw e-mailadres of gegevens voorkomen in een bekend datalek',
      phone: null,
      domain: 'checkjehack.nl',
      url: 'https://checkjehack.nl/',
      weeks: [2, 5]
    },
    {
      id: 'cmi',
      name: 'Centraal Meldpunt Identiteitsfraude (CMI)',
      category: 'melding',
      situatie: 'Identiteitsfraude of misbruik van ID-bewijs / persoonsgegevens (altijd i.c.m. politie)',
      phone: '088-900 1000',
      domain: 'rvig.nl/cmi',
      url: 'https://www.rvig.nl/cmi',
      weeks: [2, 3, 5]
    },
    {
      id: 'helpwanted',
      name: 'Helpwanted.nl & Politie afdeling Zeden',
      category: 'welzijn',
      situatie: 'Sextortion, deepnudes en online seksueel geweld (vertrouwelijk, zonder schaamte)',
      phone: '0900-8844 (afdeling Zeden)',
      domain: 'helpwanted.nl',
      url: 'https://helpwanted.nl/',
      weeks: [5]
    },
    {
      id: 'meldknop',
      name: 'Meldknop.nl',
      category: 'welzijn',
      situatie: 'Wegwijzer van de politie voor jongeren bij online misbruik, oplichting, hacken of pesten',
      phone: null,
      domain: 'meldknop.nl',
      url: 'https://meldknop.nl/',
      weeks: [3, 5]
    },
    {
      id: 'slachtofferhulp',
      name: 'Slachtofferhulp Nederland',
      category: 'welzijn',
      situatie: 'Praten, emotionele steun en praktische/juridische hulp na oplichting of misdrijf',
      phone: '0900-0101',
      domain: 'slachtofferhulp.nl',
      url: 'https://www.slachtofferhulp.nl/',
      weeks: [3, 5]
    },
    {
      id: 'veiliginternetten',
      name: 'Veiliginternetten.nl',
      category: 'informatie',
      situatie: 'Algemene tips, actuele waarschuwingen en stappenplannen van de Rijksoverheid',
      phone: null,
      domain: 'veiliginternetten.nl',
      url: 'https://veiliginternetten.nl/',
      weeks: [1, 2, 3, 4, 5]
    }
  ];

  var supportingTools = [
    {
      id: 'nomoreransom',
      name: 'No More Ransom',
      category: 'herstel',
      situatie: 'Gratis officiële decryptietools en ransomware-advies van Politie, Europol en partners',
      phone: null,
      domain: 'nomoreransom.org',
      url: 'https://www.nomoreransom.org/',
      weeks: [4, 5]
    },
    {
      id: 'kopieid',
      name: 'KopieID-app (Rijksoverheid)',
      category: 'preventie',
      situatie: 'Veilige kopie van ID-bewijs maken: BSN doorstrepen en watermerk met datum + doel toevoegen',
      phone: null,
      domain: 'rijksoverheid.nl/onderwerpen/identiteitsfraude',
      url: 'https://www.rijksoverheid.nl/onderwerpen/identiteitsfraude/vraag-en-antwoord/veilige-kopie-identiteitsbewijs',
      weeks: [2, 3, 5]
    },
    {
      id: 'publicroam',
      name: 'Publicroam',
      category: 'preventie',
      situatie: 'Veilig, automatisch versleuteld gast-wifi-netwerk, o.a. op NS-stations en bij gemeenten',
      phone: null,
      domain: 'publicroam.nl',
      url: 'https://publicroam.nl/',
      weeks: [4]
    },
    {
      id: 'changeyourgame',
      name: 'ChangeYourGame (Politie)',
      category: 'preventie',
      situatie: 'Positief alternatief voor jongeren met hacktalent: ethisch hacken challenges en grenzen leren',
      phone: null,
      domain: 'publicaties.politie.nl/changeyourgame/',
      url: 'https://publicaties.politie.nl/changeyourgame/',
      weeks: [5]
    },
    {
      id: 'afm-registers',
      name: 'AFM-registers & Checkjeaanbieder',
      category: 'check-tool',
      situatie: 'Controleren of een beleggings- of cryptoaanbieder een vergunning heeft of op een waarschuwingslijst staat',
      phone: null,
      domain: 'afm.nl',
      url: 'https://www.afm.nl/nl-nl/consumenten/registers',
      weeks: [3]
    },
    {
      id: 'autoriteit-persoonsgegevens',
      name: 'Autoriteit Persoonsgegevens (AP — 72-uursmeldplicht)',
      category: 'melding',
      situatie: 'Verplichte AVG-datalekmelding binnen 72 uur voor organisaties wanneer persoonsgegevens gelekt of door ransomware geblokkeerd zijn',
      phone: null,
      domain: 'autoriteitpersoonsgegevens.nl',
      url: 'https://www.autoriteitpersoonsgegevens.nl/',
      weeks: [4, 5]
    }
  ];

  var incidents = [
    {
      id: 'diginotar-2011',
      title: 'DigiNotar — Valse SSL-certificaten',
      year: 2011,
      dateLabel: 'Juni–september 2011',
      region: 'NL',
      category: 'certificaten-supply-chain',
      weeks: [1, 4],
      levels: [3, 4],
      mechanism: 'Inbraak op verouderde systemen van Nederlandse certificaatautoriteit (CA) in Beverwijk; 531 SSL-certificaten vervalst (o.a. *.google.com).',
      impact: 'Internetverkeer van ~300.000 Iraniërs mogelijk onderschept; crisis bij Nederlandse overheid (DigiD, PKIoverheid); DigiNotar failliet (sep 2011).',
      lessonSimpleNl: 'Een slotje maakt een website niet automatisch veilig. Controleer het adres altijd zelf.',
      lessonDetailedNl: 'HTTPS waarborgt alleen transportversleuteling; verouderde systemen bij een ketenpartij kunnen het vertrouwen in de hele keten ondermijnen.',
      sources: ['Rijksoverheid (sep 2011)', 'Fox-IT', 'Tweakers']
    },
    {
      id: 'wannacry-2017',
      title: 'WannaCry Ransomware',
      year: 2017,
      dateLabel: '12 mei 2017',
      region: 'Wereldwijd',
      category: 'ransomware',
      weeks: [4],
      levels: [2, 3, 4],
      mechanism: 'Cryptoworm misbruikte Windows SMBv1-lek MS17-010 (EternalBlue), 2 maanden ná Microsofts beveiligingspatch (14 mrt 2017).',
      impact: '>230.000–300.000 computers in 150 landen getroffen; Britse NHS £92 mln schade & uitgestelde operaties; gestopt door kill-switch domein (Marcus Hutchins).',
      lessonSimpleNl: 'Voer updates meteen uit. Oude software maakt je computer makkelijk te hacken.',
      lessonDetailedNl: 'Tijdig patchen en het uitschakelen van verouderde protocollen (SMBv1) voorkomen snelle wormverspreiding over netwerken.',
      sources: ['CISA Alert (2017)', 'UK National Audit Office']
    },
    {
      id: 'notpetya-maersk-2017',
      title: 'NotPetya — Maersk & APM Terminals Rotterdam',
      year: 2017,
      dateLabel: '27 juni 2017',
      region: 'NL',
      category: 'ransomware-supply-chain',
      weeks: [4],
      levels: [3, 4],
      mechanism: 'Destructieve wiper vermomd als ransomware, verspreid via gekaapte update van Oekraïense boekhoudsoftware (M.E.Doc) + SMBv1.',
      impact: 'Containerterminals in Rotterdam lagen stil; Maersk herinstalleerde 4.000 servers en 45.000 pc\'s in 10 dagen; schade tot €256 miljoen.',
      lessonSimpleNl: 'Een hack bij een ander bedrijf kan ook een grote haven stilleggen.',
      lessonDetailedNl: 'Supply-chain-risico\'s vereisen netwerksegmentatie, offline back-ups en noodplannen om handmatig te kunnen doorwerken.',
      sources: ['Tweakers (2017–2018)', 'WEF-verklaring Maersk']
    },
    {
      id: 'pathe-2018',
      title: 'Pathé Nederland — CEO-fraude',
      year: 2018,
      dateLabel: '2018 (bekend november 2018)',
      region: 'NL',
      category: 'ceo-fraude',
      weeks: [1, 5],
      levels: [3, 4],
      mechanism: 'Criminelen deden zich via nepmails voor als het Franse hoofdkantoor met een "strikt geheime overname" en spoedopdracht.',
      impact: '€19,2 miljoen overgemaakt; Nederlandse algemeen directeur en financieel directeur ontslagen.',
      lessonSimpleNl: 'Vraagt een "baas" per mail om snel en stiekem geld? Bel eerst zelf!',
      lessonDetailedNl: 'Geheimhouding + spoed + autoriteit vormen het klassieke CEO-fraudepatroon; verifieer betalingen altijd via een tweede, zelf opgezocht kanaal (4-ogenprincipe).',
      sources: ['Het Parool (nov 2018)', 'NOS (nov 2018)']
    },
    {
      id: 'um-2019',
      title: 'Universiteit Maastricht — Clop Ransomware',
      year: 2019,
      dateLabel: '23 december 2019 (instap oktober 2019)',
      region: 'NL',
      category: 'phishing-ransomware',
      weeks: [1, 4],
      levels: [1, 2, 3, 4],
      mechanism: 'Twee phishingmails geopend in oktober 2019; aanvallers kregen volledige rechten via ongepatchte servers en activeerden Clop-ransomware op 267 Windows-servers.',
      impact: 'Onderwijs lag plat tot 6 jan 2020; UM betaalde €197.000 (~30 bitcoin) losgeld; politie achterhaalde in 2022 deel cryptogeld (>€500.000 door koersstijging).',
      lessonSimpleNl: 'Eén klik op een nepmail kan een hele school dagenlang stilleggen.',
      lessonDetailedNl: 'Phishing in combinatie met achterstallige patches en bereikbare back-ups leidt tot volledige uitval; gelaagde verdediging (updates, MFA, offline back-ups) is onmisbaar.',
      sources: ['Fox-IT', 'Tweakers (feb 2020 & jul 2022)']
    },
    {
      id: 'hof-van-twente-2020',
      title: 'Gemeente Hof van Twente — Ransomware (Welkom2020)',
      year: 2020,
      dateLabel: '1 december 2020',
      region: 'NL',
      category: 'wachtwoorden-ransomware',
      weeks: [2, 4],
      levels: [1, 2, 3, 4],
      mechanism: 'RDP-poort open naar internet met zwak beheerderswachtwoord Welkom2020 zonder MFA; aanvallers vernietigden ook back-ups.',
      impact: 'Heropbouw IT duurde ~2 jaar; >€4 miljoen schade; rechter (mei 2023) en gerechtshof (feb 2025) oordeelden dat de gemeente zelf verantwoordelijk was.',
      lessonSimpleNl: 'Een makkelijk wachtwoord zoals Welkom2020 is zo gekraakt. Gebruik een lange wachtwoordzin en 2FA!',
      lessonDetailedNl: 'Openstaande beheerpoorten (RDP), zwakke wachtwoorden en ontbrekende MFA/offline back-ups zijn funest — en organisaties blijven zelf juridisch aansprakelijk.',
      sources: ['Tweakers (2021–2025)', 'Security.nl']
    },
    {
      id: 'ggd-coronit-2021',
      title: 'GGD CoronIT / HPZone Light — Datalek',
      year: 2021,
      dateLabel: 'Januari 2021 (onthuld 25 jan 2021)',
      region: 'NL',
      category: 'datalek-insider',
      weeks: [2, 5],
      levels: [2, 3, 4],
      mechanism: 'Insider-misbruik: ca. 26.000 medewerkers hadden brede export- en inzagerechten in coronatestsystemen met gegevens van ~6,5–6,7 miljoen Nederlanders.',
      impact: 'Persoonsgegevens (BSN, adres, telefoon) verhandeld via Telegram/Snapchat; meerdere medewerkers gearresteerd; collectieve rechtszaak (Rechtbank Amsterdam jul 2024).',
      lessonSimpleNl: 'Kijk alleen in gegevens die je echt nodig hebt voor je werk. Gegevens van anderen delen is strafbaar.',
      lessonDetailedNl: 'Pas least privilege (minimale rechten), exportbeperkingen en logging toe om klant- en patiëntgegevens onder de AVG te beschermen.',
      sources: ['RTL Nieuws', 'Tweakers', 'Rechtspraak.nl (ECLI:NL:RBAMS:2024:4264)']
    },
    {
      id: 'bakker-logistiek-2021',
      title: 'Bakker Logistiek / Albert Heijn — "Kaas-hack"',
      year: 2021,
      dateLabel: 'April 2021',
      region: 'NL',
      category: 'ransomware-supply-chain',
      weeks: [4],
      levels: [1, 2, 3, 4],
      mechanism: 'Ransomware-aanval bij logistiek dienstverlener Bakker Logistiek (Zeewolde) legde magazijn- en distributiesystemen stil.',
      impact: 'Dagenlang lege kaasschappen bij Albert Heijn door heel Nederland.',
      lessonSimpleNl: 'Een hack bij een magazijn raakt veel winkels. Zelfs de schappen in de supermarkt raken leeg.',
      lessonDetailedNl: 'Digitale uitval bij één schakel in de toeleveringsketen veroorzaakt directe fysieke en logistieke stilstand.',
      sources: ['Tweakers (12 apr 2021)', 'Security.nl']
    },
    {
      id: 'vdl-groep-2021',
      title: 'VDL Groep — Cyberaanval',
      year: 2021,
      dateLabel: '7 oktober 2021',
      region: 'NL',
      category: 'cyberaanval-industrie',
      weeks: [4],
      levels: [2, 3, 4],
      mechanism: 'Cyberaanval op het Eindhovense industrieconcern trof alle 105 werkmaatschappijen.',
      impact: 'Productie stilgelegd/vertraagd (~1 maand herstel); keteneffecten bij o.a. ASML en Philips; Oekraïense politie arresteerde verdachte hacker in juni 2024.',
      lessonSimpleNl: 'Hackers vallen ook fabrieken en techniekbedrijven aan, niet alleen banken.',
      lessonDetailedNl: 'Maakindustrie, techniek en logistiek zijn kritieke doelwitten waar IT-uitval directe gevolgen heeft voor productie en ketenpartners.',
      sources: ['Tweakers (okt–nov 2021, jun 2024)', 'Maakindustrie.nl']
    },
    {
      id: 'mediamarkt-2021',
      title: 'MediaMarkt Benelux — Hive Ransomware',
      year: 2021,
      dateLabel: '8 november 2021',
      region: 'NL',
      category: 'ransomware',
      weeks: [4],
      levels: [1, 2, 3, 4],
      mechanism: 'Hive-ransomware versleutelde kassa- en winkelcomputers in Nederland, België en Luxemburg.',
      impact: 'Klanten konden geen pakketten afhalen of retourneren; medewerkers kregen spoedinstructie om netwerkkabels uit kassa\'s te trekken en niet te herstarten.',
      lessonSimpleNl: 'Zit er een gijzelvirus op een kassa of pc? Trek de internetkabel eruit en bel meteen ICT!',
      lessonDetailedNl: 'Snelle fysieke/netwerk-isolatie op de werkvloer (kabel los, niet herstarten, screenshot als bewijs, ICT melden) beperkt verdere versleuteling.',
      sources: ['Tweakers (nov 2021)', 'RTL Nieuws (nov 2021)']
    },
    {
      id: 'knvb-2023',
      title: 'KNVB — LockBit 3.0 Ransomware',
      year: 2023,
      dateLabel: 'April 2023 (losgeld bevestigd sep 2023)',
      region: 'NL',
      category: 'ransomware-datalek',
      weeks: [4, 5],
      levels: [2, 3, 4],
      mechanism: 'LockBit 3.0 stal 305 GB interne data (potentieel gegevens van 500+ medewerkers en 1,2 mln leden) en dreigde met publicatie (dubbele afpersing).',
      impact: 'KNVB betaalde losgeld om publicatie te voorkomen; LockBit in feb 2024 geraakt door internationale politieactie Operatie Cronos.',
      lessonSimpleNl: 'Hackers stelen ook gegevens en dreigen ze online te zetten. Losgeld betalen geeft geen echte zekerheid.',
      lessonDetailedNl: 'Dubbele afpersing combineert versleuteling met datadiefstal; dataminimalisatie, preventie en melding bij AP/politie zijn essentieel omdat criminelen nooit betrouwbaar zijn.',
      sources: ['Tweakers (apr & sep 2023, feb 2024)', 'Europol']
    },
    {
      id: 'arup-deepfake-2024',
      title: 'Arup (Hongkong) — $25M Deepfake Videocall',
      year: 2024,
      dateLabel: 'Januari 2024 (bevestigd mei 2024)',
      region: 'Wereldwijd',
      category: 'ai-deepfake',
      weeks: [3],
      levels: [2, 3, 4],
      mechanism: 'Financiële medewerker werd uitgenodigd in een groepsvideogesprek waarin zowel de CFO als collega\'s volledig AI-deepfakes waren.',
      impact: 'Medewerker voerde 15 transacties uit ter waarde van HK$200 miljoen (~$25 miljoen / £20 miljoen).',
      lessonSimpleNl: 'Ook een stem of video kan nep zijn door AI. Bel altijd zelf terug op het oude nummer!',
      lessonDetailedNl: 'Live video en stem zijn geen afdoende identiteitsbewijs meer; grote betalingen vereisen onafhankelijke out-of-band verificatie en een 4-ogenprotocol.',
      sources: ['CNN (16 mei 2024)', 'The Guardian', 'Financial Times']
    },
    {
      id: 'politie-m365-2024',
      title: 'Politie Nederland — M365 Datalek',
      year: 2024,
      dateLabel: 'September 2024 (bekend 27 sep 2024)',
      region: 'NL',
      category: 'accountovername-datalek',
      weeks: [2, 5],
      levels: [2, 3, 4],
      mechanism: 'Statelijke actor hackte een politieaccount (Global Address List in Microsoft 365; eerder beveiligingsadvies voor M365 niet volledig uitgevoerd).',
      impact: 'Werkcontactgegevens (namen, e-mail, functies; incidenteel privénummers) van alle ~63.000 politiemedewerkers buitgemaakt.',
      lessonSimpleNl: 'Wordt één account gehackt? Dan kunnen gegevens van veel collega\'s op straat komen.',
      lessonDetailedNl: 'Strikte M365-/MFA-hardening en tijdige opvolging van beveiligingsadviezen zijn noodzakelijk; gelekte adreslijsten verhogen het risico op gerichte phishing en doxing.',
      sources: ['Politie.nl (sep 2024 & mei 2025)', 'Tweede Kamer', 'Tweakers (2024 & jan 2026)']
    },
    {
      id: 'tue-2025',
      title: 'TU Eindhoven — Preventieve Netwerk-Shutdown',
      year: 2025,
      dateLabel: '11 januari 2025',
      region: 'NL',
      category: 'incident-response',
      weeks: [4, 5],
      levels: [2, 3, 4],
      mechanism: 'Verdachte activiteit/cyberaanval in de nacht van 11 jan 2025; TU/e trok preventief de stekker uit het netwerk.',
      impact: '~14.000 studenten & ~4.700 medewerkers ~1 week zonder ICT-systemen (hervat 20 jan 2025), maar grotere datadiefstal/schade voorkomen; crisiscommunicatie verliep via Signal/WhatsApp.',
      lessonSimpleNl: 'Het netwerk snel uitzetten is lastig. Maar zo voorkom je een grotere ramp.',
      lessonDetailedNl: 'Doortastende preventieve isolatie voorkomt scenario\'s zoals UM 2019; elke organisatie heeft out-of-band crisiscommunicatie nodig als e-mail en ELO uitvallen.',
      sources: ['TU/e Leerevaluatie (mei 2025)', 'Tweakers (jan 2025)']
    },
    {
      id: 'clinical-diagnostics-2025',
      title: 'Clinical Diagnostics / Bevolkingsonderzoek NL — Datalek',
      year: 2025,
      dateLabel: 'Juli 2025 (bekend augustus 2025)',
      region: 'NL',
      category: 'datalek-avg',
      weeks: [5],
      levels: [2, 3, 4],
      mechanism: 'Cyberaanval op medisch laboratorium in Rijswijk; IGJ-inspectie (mei 2026) constateerde structurele schendingen van zorgbeveiligingsnorm NEN 7510.',
      impact: 'Gevoelige medische gegevens van honderdduizenden deelnemers aan bevolkingsonderzoek gelekt; OM-onderzoek en achterstanden tot 2028.',
      lessonSimpleNl: 'Medische gegevens zijn extra privé. Bedrijven moeten die heel goed beveiligen.',
      lessonDetailedNl: 'Bijzondere persoonsgegevens (gezondheid) vereisen aantoonbare naleving van AVG en NEN 7510 plus actief ketentoezicht op externe verwerkers.',
      sources: ['Bevolkingsonderzoek NL Jaarverantwoording 2025', 'IGJ-rapport (mei 2026)', 'Tweakers (aug 2025 & sep 2026)']
    },
    {
      id: 'canvas-shinyhunters-2026',
      title: 'Canvas LMS / ShinyHunters — Onderwijsincident',
      year: 2026,
      dateLabel: 'Mei 2026',
      region: 'NL',
      category: 'supply-chain-datalek',
      weeks: [5],
      levels: [1, 2, 3, 4],
      mechanism: 'Hackersgroep ShinyHunters claimde 3,65 TB aan onderwijsdata bij ELO-leverancier Instructure (Canvas).',
      impact: 'Zeven Nederlandse universiteiten en hogescholen ontkoppelden Canvas tijdelijk uit voorzorg — direct merkbaar voor studenten in hun eigen leeromgeving.',
      lessonSimpleNl: 'Zelfs een schoolprogramma zoals Canvas kan doelwit zijn. Gebruik altijd een eigen wachtwoord en 2FA.',
      lessonDetailedNl: 'Leveranciersrisico\'s (SaaS/ELO) raken direct het onderwijsproces; incidentrespons en kritische omgang met inloggegevens en opgeslagen persoonsgegevens blijven essentieel.',
      sources: ['Universiteiten van Nederland (mei 2026)']
    },
    {
      id: 'ahold-delhaize-2026',
      title: 'Ahold Delhaize / Albert Heijn — Cyberincident',
      year: 2026,
      dateLabel: '11–12 oktober 2026',
      region: 'NL',
      category: 'cyberaanval-supply-chain',
      weeks: [4, 5],
      levels: [1, 2, 3, 4],
      mechanism: 'Kwaadwillig cyberincident trof systemen van Ahold Delhaize / Albert Heijn.',
      impact: 'Distributiecentra, apps en thuisbezorging lagen dagenlang stil (hervat rond 23 oktober 2026); geschatte omzetimpact tot €250 miljoen.',
      lessonSimpleNl: 'Een grote cyberaanval raakt het dagelijks leven direct. Apps werken niet en bezorging valt uit.',
      lessonDetailedNl: 'Digitale weerbaarheid en bedrijfscontinuïteit zijn kernrisico\'s in retail en logistiek; geen enkele organisatie is immuun.',
      sources: ['Albert Heijn Mediastatement (okt 2026)']
    },
    {
      id: 'bol-brabantia-phishing',
      title: 'Bol.com & Brabantia — Phishing & Factuurfraude',
      year: null,
      dateLabel: 'Nederland (Veiliginternetten.nl)',
      region: 'NL',
      category: 'phishing-ceo-fraude',
      weeks: [1, 5],
      levels: [2, 3, 4],
      mechanism: 'Oplichters misbruikten phishing en valse betaal-/factuurverzoeken gericht op bekende Nederlandse bedrijven (Bol.com en Brabantia).',
      impact: '€750.000 schade (gedocumenteerd in officiële overheidsfactsheet Veiliginternetten.nl).',
      lessonSimpleNl: 'Ook grote bekende bedrijven kunnen slachtoffer worden van valse rekeningen en nepmails.',
      lessonDetailedNl: 'Controleer wijzigingen van IBAN-nummers en onverwachte facturen altijd via het eigen leveranciersbestand en bel terug op een zelf opgezocht nummer.',
      sources: ['Veiliginternetten.nl — Phishing en Smishing (PDF)']
    },
    {
      id: 'crelan-bank-belgie',
      title: 'Crelan Bank (België) — CEO-fraude',
      year: null,
      dateLabel: 'België / Europa (Veiliginternetten.nl)',
      region: 'EU',
      category: 'ceo-fraude',
      weeks: [1, 5],
      levels: [3, 4],
      mechanism: 'Criminelen misleidden medewerkers van de Belgische bank Crelan via phishing/CEO-fraude met vervalste opdrachten.',
      impact: '€70 miljoen schade.',
      lessonSimpleNl: 'Eén valse mail kan een bedrijf tientallen miljoenen euro\'s kosten.',
      lessonDetailedNl: 'Zelfs financiële instellingen zijn kwetsbaar voor gerichte social engineering zonder strikte functiescheiding en out-of-band betalingsverificatie.',
      sources: ['Veiliginternetten.nl — Phishing en Smishing (PDF)']
    },
    {
      id: 'belastingdienst-phishing',
      title: 'Belastingdienst — Grootschalige Phishing & Smishing',
      year: null,
      dateLabel: 'Doorlopend in Nederland (>160.000 meldingen/jaar)',
      region: 'NL',
      category: 'phishing-smishing',
      weeks: [1, 3],
      levels: [1, 2, 3, 4],
      mechanism: 'Massale nep-sms\'jes en e-mails die ogenschijnlijk van de Belastingdienst komen met spoed, dreiging van beslaglegging of een neppe teruggave.',
      impact: 'De Belastingdienst ontving ruim 160.000 meldingen van burgers in één jaar.',
      lessonSimpleNl: 'De Belastingdienst vraagt nooit via een sms-link om snel te betalen. Ga altijd zelf naar Mijn Belastingdienst.',
      lessonDetailedNl: 'Overheidsnamen worden massaal gespooft vanwege hoog vertrouwen; controleer berichten altijd door zelf in te loggen via het officiële portaal met DigiD.',
      sources: ['Veiliginternetten.nl — Phishing en Smishing (PDF)', 'Kennisoverzicht ROCvA']
    },
    {
      id: 'dnc-hack-vs',
      title: 'Democratisch Comité (DNC, VS) — Spearphishing-hack',
      year: null,
      dateLabel: 'Verenigde Staten (Veiliginternetten.nl)',
      region: 'Wereldwijd',
      category: 'spearphishing',
      weeks: [1, 2],
      levels: [3, 4],
      mechanism: 'Gerichte phishingmail (spearphishing) gericht op medewerkers van het Democratisch Nationaal Comité (DNC) om inloggegevens buit te maken.',
      impact: 'Accountovername en grootschalige diefstal en publicatie van interne e-mails — bewijst dat phishing een veelgebruikte eerste stap is van zowel criminelen als landen.',
      lessonSimpleNl: 'Met één nepmail over je wachtwoord stelen hackers je hele e-mailaccount.',
      lessonDetailedNl: 'Gerichte spearphishing vormt vaak de initiële toegangsweg bij statelijke aanvallen; phishing-bestendige MFA (passkeys/FIDO2) en alerte e-mailcontrole beperken de kans op accountovername.',
      sources: ['Veiliginternetten.nl — Phishing en Smishing (PDF)']
    }
  ];

  var stats = [
    {
      id: 'nvb-bankhelpdesk-2025',
      metric: '€25,8 miljoen',
      label: 'Bankhelpdeskfraude in Nederland (2025)',
      detail: 'Nederlanders verloren in 2025 €25,8 miljoen door bankhelpdeskfraude — een stijging van €3 miljoen ten opzichte van 2024.',
      source: 'Nederlandse Vereniging van Banken (NVB, apr 2026)',
      weeks: [3, 5]
    },
    {
      id: 'whatsapp-fraude-nl',
      metric: '30% benaderd (>€2.000)',
      label: 'WhatsApp- & hulpvraagfraude in Nederland',
      detail: '30% van de Nederlanders is ooit benaderd voor WhatsApp-fraude ("hoi mam"); de gemiddelde schade per slachtoffer bedraagt meer dan €2.000.',
      source: 'Alert Online / Consumentenbond',
      weeks: [3, 5]
    },
    {
      id: 'dtc-phishing-1-op-5',
      metric: '1 op de 5',
      label: 'Medewerkers die voor phishing vallen',
      detail: 'Gemiddeld 1 op de 5 medewerkers op de werkvloer trapt in een phishingmail.',
      source: 'Digital Trust Center (DTC) / Alert Online',
      weeks: [1, 5]
    },
    {
      id: 'alertonline-byod-1-op-4',
      metric: '1 op de 4',
      label: 'Werkgevers met BYOD-beleid',
      detail: 'Slechts 1 op de 4 werkgevers heeft een duidelijk beleid voor werken op privéapparaten (BYOD).',
      source: 'Alert Online Spiekbriefje BYOD',
      weeks: [4, 5]
    },
    {
      id: 'aankoopfraude-piek-2025',
      metric: 'Sterke stijging (2025)',
      label: 'Aankoopfraude & nepwebshops',
      detail: 'Het aantal meldingen van aankoopfraude (vooral via social-media-advertenties rond Black Friday en feestdagen) steeg in 2025 sterk bij de Fraudehelpdesk.',
      source: 'Consumentenbond (feb 2026) / Fraudehelpdesk',
      weeks: [3]
    },
    {
      id: 'belastingdienst-meldingen',
      metric: '>160.000 / jaar',
      label: 'Meldingen nepmails Belastingdienst',
      detail: 'De Belastingdienst ontving in één jaar ruim 160.000 meldingen van burgers over valse sms\'jes en e-mails.',
      source: 'Veiliginternetten.nl (Phishing en Smishing PDF)',
      weeks: [1]
    },
    {
      id: 'halt-hacken-straf',
      metric: 'Max. 2 jr / €20.500',
      label: 'Straf op hacken (computervredebreuk)',
      detail: 'Op inbreken in een computer staat maximaal 2 jaar cel of €20.500 boete (hoger bij stelen/veranderen van data), plus een strafblad en mogelijk geen VOG.',
      source: 'HALT Informatieblad internetcriminaliteit voor jongeren',
      weeks: [2, 5]
    },
    {
      id: 'digcomp-eu-2025',
      metric: '43% / 92% / 30%',
      label: 'Europese digitale & AI-cijfers',
      detail: '43% van de EU-scholieren miste digitale basisvaardigheden (2023); 92% van de EU-werkenden gebruikt digitale technologie en 30% gebruikt AI op het werk (2024–2025).',
      source: 'JRC DigComp 3.0 (2025)',
      weeks: [1, 2, 3, 4, 5]
    }
  ];

  var weeks = [
    {
      week: 1,
      slug: 'phishing',
      title: 'Week 1: Phishing, Smishing, Quishing & Social Engineering',
      shortTitle: 'Phishing & Misleiding',
      subtitle: 'Herken valse mails, sms\'jes, QR-stickers, foutloze AI-phishing en social engineering op school en stage.',
      themeRuleId: 'regel-1',
      themeRule: 'Eerst checken, dan klikken.',
      summaryNl: 'Je oefent actief met het inspecteren van afzenders, URL\'s, QR-codes, gevaarlijke bijlagen, fysieke social engineering en (op N4) SPF/DKIM/DMARC-headers en CEO-fraude.',
      summarySimpleNl: 'Je leert neppe mails, sms\'jes en QR-codes herkennen voordat je klikt.',
      kennisoverzichtThemes: ['4.1', '4.9'],
      sourceModules: [
        'AlertOnline Phishing & Smishing',
        'AlertOnline Social Engineering',
        'AlertOnline Spookfacturen / CEO-fraude',
        'DTC Phishing Bingo (12 tegels)',
        'Veiliginternetten Phishing en Smishing',
        'EBA (gevaarlijke bijlagen .exe/.scr/.zip/.docm/.xlsm)'
      ],
      primaryTopics: [
        'Phishing, smishing & quishing',
        '9 universele Red Flags & NCSC AI-waarschuwing',
        'DTC Phishing Bingo (12 signalen)',
        'Social engineering (digitaal & fysiek op stage)',
        'E-mailheaders (SPF/DKIM/DMARC) & CEO-fraude (N4)'
      ],
      gameMechanicSummary: 'Interactieve laptop-inbox, smartphone sms/WhatsApp, fysieke QR-sticker scanner, tap-to-inspect URL/header loep en DTC Phishing Bingo.',
      digCompCodes: ['CS4.1.06', 'CS4.1.07', 'CS4.2.03', 'CS4.2.06', 'CS4.2.14'],
      mboRaadFocus: '4.1 & 4.2 (Herkennen van misleiding & beschermen van inloggegevens)',
      burgerschapDimensions: ['economisch', 'sociaal-maatschappelijk', 'politiek-juridisch'],
      basisregelIds: ['regel-1', 'regel-2', 'regel-6'],
      redFlagIds: ['rf-1', 'rf-2', 'rf-3', 'rf-4', 'rf-5', 'rf-8', 'rf-9'],
      meldpuntIds: ['check-veiliginternetten', 'fraudehelpdesk', 'politie', 'noodnummer-112', 'eigen-bank', 'veiliginternetten'],
      supportingToolIds: [],
      incidentIds: [
        'belastingdienst-phishing',
        'um-2019',
        'bol-brabantia-phishing',
        'pathe-2018',
        'crelan-bank-belgie',
        'dnc-hack-vs',
        'diginotar-2011'
      ],
      statIds: ['dtc-phishing-1-op-5', 'belastingdienst-meldingen', 'digcomp-eu-2025']
    },
    {
      week: 2,
      slug: 'accounts',
      title: 'Week 2: Accounts, Wachtwoorden, 2FA & KopieID',
      shortTitle: 'Accounts, 2FA & KopieID',
      subtitle: 'Bouw onkraakbare wachtwoordzinnen, stel 2FA veilig in, vergrendel school-pc\'s en scherm BSN af met KopieID.',
      themeRuleId: 'regel-5',
      themeRule: 'Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.',
      summaryNl: 'Je test wachtwoorden in een live kraak-simulator, koppelt 2FA (weet/hebt/bent) en weert 2FA-scams, beveiligt gekaapte accounts via Checkjehack, en maakt een veilige ID-kopie met BSN-afscherming en watermerk.',
      summarySimpleNl: 'Je maakt sterke wachtwoorden, zet 2FA aan en beschermt je ID-kaart.',
      kennisoverzichtThemes: ['4.8', '4.10'],
      sourceModules: [
        'DTC Factsheet Tweefactorauthenticatie (NCSC FS-2015-02)',
        'HALT Informatieblad internetcriminaliteit (school-pc & ID uitlenen / RPS)',
        'Veiliginternetten Basistips (pijler 01)',
        'Rijksoverheid KopieID & CMI'
      ],
      primaryTopics: [
        'Wachtwoordzinnen (≥30 tekens) & wachtwoordmanagers',
        '2FA / MFA (iets wat je weet, hebt of bent) & 2FA-scams blokkeren',
        'Accountovername opschonen (sessies, doorstuurregels, Checkjehack.nl)',
        'Identiteitsfraude voorkomen (nooit ID uitlenen, KopieID, BSN, CMI)',
        'RDP/M365-hardening & least privilege RBAC (N4)'
      ],
      gameMechanicSummary: 'Live Canvas 2D wachtwoord-kraaklab, SVG 2FA-authenticator & scam-blokkade, school-pc vergrendelen en interactieve SVG KopieID-Werkbank.',
      digCompCodes: ['CS4.1.04', 'CS4.1.08', 'CS4.2.01', 'CS4.2.07', 'CS4.2.08', 'CS4.2.09'],
      mboRaadFocus: '4.1 & 4.2 (Accountbeveiliging, 2FA & privacybescherming)',
      burgerschapDimensions: ['politiek-juridisch', 'sociaal-maatschappelijk'],
      basisregelIds: ['regel-1', 'regel-5', 'regel-6'],
      redFlagIds: ['rf-2'],
      meldpuntIds: ['checkjehack', 'cmi', 'politie', 'eigen-bank', 'veiliginternetten'],
      supportingToolIds: ['kopieid'],
      incidentIds: ['hof-van-twente-2020', 'ggd-coronit-2021', 'politie-m365-2024', 'dnc-hack-vs'],
      statIds: ['halt-hacken-straf', 'digcomp-eu-2025']
    },
    {
      week: 3,
      slug: 'fraude-ai',
      title: 'Week 3: Online Fraude, Geldezels, Crypto & AI-Deepfakes',
      shortTitle: 'Online Fraude & AI',
      subtitle: 'Doorzie hulpvraagfraude, bankhelpdesk-scams, nepwebshops, geldezels, nepvacatures, cryptofraude en AI-deepfakes.',
      themeRuleId: 'regel-3',
      themeRule: 'Niet gebeld = geen geld.',
      summaryNl: 'Je toetst live telefoongesprekken en AI-stemklonen, controleert verdachte webshops en Marktplaats-verkopers, herkent geldezel-ronselaars en nepvacatures, en voorkomt address poisoning en deepfake CFO-fraude.',
      summarySimpleNl: 'Je herkent neppe appjes, nepshops, geldezel-trucs en AI-nepstemmen.',
      kennisoverzichtThemes: ['4.2', '4.3', '4.4', '4.6', '4.7', '4.9'],
      sourceModules: [
        'Veiliginternetten Online fraude folder (6 fraudevormen, AnyDesk/TeamViewer, codewoord)',
        'HALT Informatieblad (geldezels: strafblad/VOG, stopheling.nl, hulpvraagfraude)',
        'EBA Factsheet Cryptofraude (7 archetypes, address poisoning, recovery scams, AFM/ESMA)',
        'NVB Bankhelpdeskfraude & Consumentenbond cijfers'
      ],
      primaryTopics: [
        'WhatsApp-/hulpvraagfraude ("hoi mam") & bankhelpdeskfraude (AnyDesk/TeamViewer)',
        'Nepwebshops, Marktplaatsfraude, keurmerken, 13-mnd NAW & Stopheling',
        'Geldezels (witwassen, strafblad, geen VOG) & vacaturefraude ("namens Indeed")',
        'Beleggings- & cryptofraude (rug pull, seed phrase, address poisoning, recovery scams)',
        'AI-voice cloning & deepfake videocalls + 4-ogenprotocol (N3–N4)'
      ],
      gameMechanicSummary: 'Split-screen smartphone met Canvas 2D golfvorm & terugbel-dialpad, forensische webshop/Marktplaats-browser, geldezel/vacature DM-triage en EBA hex/deepfake CFO-verdediging.',
      digCompCodes: ['CS4.1.07', 'CS4.1.10', 'CS4.2.03', 'CS4.2.06', 'CS4.2.14', 'CS4.3.10', 'CS4.3.12'],
      mboRaadFocus: '4.1 & 4.2 (Misleiding, online betalingen & AI-risico\'s)',
      burgerschapDimensions: ['economisch', 'politiek-juridisch', 'sociaal-maatschappelijk', 'vitaal'],
      basisregelIds: ['regel-1', 'regel-2', 'regel-3', 'regel-4', 'regel-5', 'regel-6'],
      redFlagIds: ['rf-1', 'rf-2', 'rf-3', 'rf-4', 'rf-5', 'rf-6', 'rf-7', 'rf-8', 'rf-9'],
      meldpuntIds: [
        'noodnummer-112',
        'eigen-bank',
        'fraudehelpdesk',
        'politie',
        'check-veiliginternetten',
        'politie-checkdeverkoper',
        'stopheling',
        'cmi',
        'meldknop',
        'slachtofferhulp',
        'veiliginternetten'
      ],
      supportingToolIds: ['afm-registers', 'kopieid'],
      incidentIds: ['arup-deepfake-2024', 'belastingdienst-phishing'],
      statIds: ['nvb-bankhelpdesk-2025', 'whatsapp-fraude-nl', 'aankoopfraude-piek-2025', 'digcomp-eu-2025']
    },
    {
      week: 4,
      slug: 'ransomware-netwerk',
      title: 'Week 4: Ransomware, Updates, Netwerken & BYOD',
      shortTitle: 'Ransomware, Wifi & BYOD',
      subtitle: 'Beveilig werkplek, wifi en BYOD-apparaten en stop een live ransomware-uitbraak met netwerkisolatie en 3-2-1 back-ups.',
      themeRuleId: 'regel-6',
      themeRule: 'Twijfel je? Doe het niet.',
      summaryNl: 'Je scant een interactieve werkplek/winkel/trein op wifi-, update-, USB-, clean-desk- en BYOD-risico\'s, en grijpt live in tijdens een ransomware-verspreiding (kabels los, screenshot, geen losgeld, No More Ransom, offline back-up & AVG 72u).',
      summarySimpleNl: 'Je houdt je laptop en wifi veilig. Je stopt een gijzelvirus op tijd.',
      kennisoverzichtThemes: ['4.11'],
      sourceModules: [
        'AlertOnline Spiekbriefje Ransomware (7 stappen, AP 72u, No More Ransom)',
        'AlertOnline Spiekbriefje BYOD (1-op-4 werkgevers)',
        'AlertOnline Spiekbriefje Social Engineering (clean desk, privacyfilter)',
        'Veiliginternetten Basistips (pijlers 03, 04, 05 incl. router/slimme deurbel)',
        'HALT (openbare wifi trein/hotel/café) & Publicroam'
      ],
      primaryTopics: [
        'Openbare wifi, hotspot, VPN & Publicroam',
        'Software-, router- en IoT-updates & 3-2-1 back-upstrategie',
        'BYOD-veiligheid, gevonden USB, schermvergrendeling & privacyfilter',
        'Ransomware-isolatie (kabel los, niet herstarten, screenshot, niet betalen, No More Ransom)',
        'SOC-netwerksegmentatie, out-of-band crisiscommunicatie & AVG 72u (N4)'
      ],
      gameMechanicSummary: 'Interactieve SVG werkplek-/winkel-/trein-scan plus live Canvas 2D ransomware-verspreidingskaart met node-isolatie en herstelacties.',
      digCompCodes: ['CS4.1.04', 'CS4.1.06', 'CS4.1.08', 'CS4.1.11'],
      mboRaadFocus: '4.1 (Beveiligen van apparaten, netwerken & continuïteit)',
      burgerschapDimensions: ['sociaal-maatschappelijk', 'economisch', 'politiek-juridisch'],
      basisregelIds: ['regel-1', 'regel-6'],
      redFlagIds: ['rf-3'],
      meldpuntIds: ['fraudehelpdesk', 'politie', 'eigen-bank', 'veiliginternetten'],
      supportingToolIds: ['nomoreransom', 'publicroam', 'autoriteit-persoonsgegevens'],
      incidentIds: [
        'mediamarkt-2021',
        'bakker-logistiek-2021',
        'ahold-delhaize-2026',
        'vdl-groep-2021',
        'tue-2025',
        'wannacry-2017',
        'notpetya-maersk-2017',
        'um-2019',
        'hof-van-twente-2020',
        'knvb-2023',
        'diginotar-2011'
      ],
      statIds: ['alertonline-byod-1-op-4', 'digcomp-eu-2025']
    },
    {
      week: 5,
      slug: 'crisis-examen',
      title: 'Week 5: Cyber Response Desk, Welzijn & Praktijkexamen (≥80%)',
      shortTitle: 'Response Desk & Examen',
      subtitle: 'Pas het 8-stappenplan, alle 13 meldpunten, sextortion-hulp zonder schaamte en AVG/spookfactuur-checks toe voor je ROCvA Certificaat.',
      themeRuleId: 'regel-6',
      themeRule: 'Eerst schade stoppen, daarna melden — en schaam je nooit.',
      summaryNl: 'In het praktijkexamen los je realistische incidenten op aan de Cyber Response Desk: vaste 8-stappenvolgorde, exacte route naar de 13 meldpunten (incl. zorgvuldige sextortion-hulp via Helpwanted/Zeden/Meldknop/Slachtofferhulp), AVG-dataminimalisatie, spookfactuur-controle en meldcultuur.',
      summarySimpleNl: 'Je oefent de 8 stappen en de juiste hulplijnen. Zo haal je jouw certificaat.',
      kennisoverzichtThemes: ['4.5'],
      sourceModules: [
        'Kennisoverzicht §4.5 Sextortion & zorgregel zonder schaamte',
        'Kennisoverzicht §5 Vast 8-stappenplan & §6 Alle 13 meldpunten',
        'AlertOnline Spookfacturen / CEO-fraude (IBAN-check & 4-ogenprincipe)',
        'AlertOnline Social Engineering (meldcultuur) & Ransomware (AVG 72u AP)',
        'HALT (hacken strafbaar + ChangeYourGame, Meldknop, Slachtofferhulp)',
        'EBA (recovery scams herkennen bij nazorg)'
      ],
      primaryTopics: [
        'Vast 8-stappenplan bij incidenten (eerst schade stoppen, daarna melden)',
        'Alle 13 Nederlandse meldpunten & ondersteunende tools',
        'Sextortion, deepnudes & blufmail (trauma-informed: "Het is niet jouw schuld")',
        'AVG-dataminimalisatie, 72-uursmeldplicht AP & spookfactuur IBAN-controle',
        'Meldcultuur, ethisch hacken (ChangeYourGame) & Praktijkexamen ≥80%'
      ],
      gameMechanicSummary: 'Multi-station Cyber Response Desk: interactieve 8-stappen sequencer, live 13-meldpunten router, sextortion-omstanderhulp, AVG/spookfactuur-audit en ≥80% ROCvA Certificaat.',
      digCompCodes: [
        'CS4.1.11',
        'CS4.2.01',
        'CS4.2.07',
        'CS4.2.08',
        'CS4.2.09',
        'CS4.2.18',
        'CS4.3.10',
        'CS4.3.12',
        'CS4.3.15'
      ],
      mboRaadFocus: '4.1 & 4.2 + DigComp 4.3 Welzijn & Vitaal Burgerschap (Integratie)',
      burgerschapDimensions: ['politiek-juridisch', 'economisch', 'sociaal-maatschappelijk', 'vitaal'],
      basisregelIds: ['regel-1', 'regel-2', 'regel-3', 'regel-4', 'regel-5', 'regel-6'],
      redFlagIds: ['rf-1', 'rf-2', 'rf-6', 'rf-8'],
      meldpuntIds: [
        'fraudehelpdesk',
        'politie',
        'noodnummer-112',
        'eigen-bank',
        'check-veiliginternetten',
        'politie-checkdeverkoper',
        'stopheling',
        'checkjehack',
        'cmi',
        'helpwanted',
        'meldknop',
        'slachtofferhulp',
        'veiliginternetten'
      ],
      supportingToolIds: ['nomoreransom', 'kopieid', 'changeyourgame', 'autoriteit-persoonsgegevens'],
      incidentIds: [
        'knvb-2023',
        'canvas-shinyhunters-2026',
        'clinical-diagnostics-2025',
        'tue-2025',
        'politie-m365-2024',
        'ggd-coronit-2021',
        'pathe-2018',
        'bol-brabantia-phishing',
        'crelan-bank-belgie',
        'ahold-delhaize-2026'
      ],
      statIds: [
        'nvb-bankhelpdesk-2025',
        'whatsapp-fraude-nl',
        'dtc-phishing-1-op-5',
        'alertonline-byod-1-op-4',
        'halt-hacken-straf',
        'digcomp-eu-2025'
      ]
    }
  ];

  var games = [
    // Week 1 — phishing
    {
      id: 'n1-w1',
      level: 1,
      week: 1,
      slug: 'phishing',
      filename: 'n1-w1-phishing.html',
      path: 'games/n1-w1-phishing.html',
      gameTitle: 'Berichten-Check: Nep of Echt?',
      shortSummary: 'Controleer stap voor stap pakket-sms\'jes, mails en QR-codes in eenvoudig Nederlands.',
      estimatedMinutes: 15,
      passThreshold: 80,
      digComp: ['CS4.2.03', 'CS4.2.14'],
      mboRaad: '4.1/4.2 Oriëntatie-A',
      incidentIds: ['belastingdienst-phishing', 'um-2019']
    },
    {
      id: 'n2-w1',
      level: 2,
      week: 1,
      slug: 'phishing',
      filename: 'n2-w1-phishing.html',
      path: 'games/n2-w1-phishing.html',
      gameTitle: 'Phishing, Smishing & QR-Inspector',
      shortSummary: 'Inspecteer links, QR-stickers en verdachte berichten en kies Veilig, Checkjelinkje of Melden.',
      estimatedMinutes: 20,
      passThreshold: 80,
      digComp: ['CS4.1.06', 'CS4.2.03', 'CS4.2.14'],
      mboRaad: '4.1/4.2 Niveau A',
      incidentIds: ['belastingdienst-phishing', 'um-2019', 'bol-brabantia-phishing']
    },
    {
      id: 'n3-w1',
      level: 3,
      week: 1,
      slug: 'phishing',
      filename: 'n3-w1-phishing.html',
      path: 'games/n3-w1-phishing.html',
      gameTitle: 'AI-Phishing & Stage-Balie Detective',
      shortSummary: 'Doorzie foutloze AI-phishingmails, gevaarlijke bijlagen en fysieke social engineering op stage.',
      estimatedMinutes: 25,
      passThreshold: 80,
      digComp: ['CS4.1.06', 'CS4.1.07', 'CS4.2.03', 'CS4.2.14'],
      mboRaad: '4.1/4.2 Niveau B',
      incidentIds: ['um-2019', 'pathe-2018', 'bol-brabantia-phishing', 'dnc-hack-vs']
    },
    {
      id: 'n4-w1',
      level: 4,
      week: 1,
      slug: 'phishing',
      filename: 'n4-w1-phishing.html',
      path: 'games/n4-w1-phishing.html',
      gameTitle: 'E-mailheaders (SPF/DKIM/DMARC) & CEO-Fraude Lab',
      shortSummary: 'Analyseer SMTP-headers (SPF/DKIM/DMARC/Return-Path), stop CEO-fraude en coach een collega.',
      estimatedMinutes: 30,
      passThreshold: 80,
      digComp: ['CS4.1.06', 'CS4.1.07', 'CS4.2.03', 'CS4.2.06', 'CS4.2.14'],
      mboRaad: '4.1/4.2 Niveau B–C',
      incidentIds: ['pathe-2018', 'crelan-bank-belgie', 'um-2019', 'diginotar-2011', 'dnc-hack-vs']
    },

    // Week 2 — accounts
    {
      id: 'n1-w2',
      level: 1,
      week: 2,
      slug: 'accounts',
      filename: 'n1-w2-accounts.html',
      path: 'games/n1-w2-accounts.html',
      gameTitle: 'Wachtwoord-Kluis & School-PC Veilig',
      shortSummary: 'Maak een sterke wachtwoordzin, vergrendel de schoolcomputer en scherm je BSN af.',
      estimatedMinutes: 15,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.2.01'],
      mboRaad: '4.1/4.2 Oriëntatie-A',
      incidentIds: ['hof-van-twente-2020']
    },
    {
      id: 'n2-w2',
      level: 2,
      week: 2,
      slug: 'accounts',
      filename: 'n2-w2-accounts.html',
      path: 'games/n2-w2-accounts.html',
      gameTitle: 'Kraak-Lab, 2FA & KopieID-Werkbank',
      shortSummary: 'Test wachtwoorden in het kraak-lab, koppel 2FA veilig en maak een afgeschermde KopieID.',
      estimatedMinutes: 20,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.2.01', 'CS4.2.08'],
      mboRaad: '4.1/4.2 Niveau A',
      incidentIds: ['hof-van-twente-2020', 'ggd-coronit-2021']
    },
    {
      id: 'n3-w2',
      level: 3,
      week: 2,
      slug: 'accounts',
      filename: 'n3-w2-accounts.html',
      path: 'games/n3-w2-accounts.html',
      gameTitle: 'Account-Herstel, 2FA & KopieID BPV',
      shortSummary: 'Ruim een gekaapt account op (sessies, doorstuurregels, Checkjehack), weiger 2FA-scams en pas KopieID toe.',
      estimatedMinutes: 25,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.1.08', 'CS4.2.07', 'CS4.2.08', 'CS4.2.09'],
      mboRaad: '4.1/4.2 Niveau B',
      incidentIds: ['hof-van-twente-2020', 'ggd-coronit-2021', 'politie-m365-2024']
    },
    {
      id: 'n4-w2',
      level: 4,
      week: 2,
      slug: 'accounts',
      filename: 'n4-w2-accounts.html',
      path: 'games/n4-w2-accounts.html',
      gameTitle: 'IAM-Audit, M365/RDP-Hardening & Least Privilege',
      shortSummary: 'Voer een toegangs- en RBAC-audit uit, sluit open RDP-poorten en hard M365-accounts met MFA.',
      estimatedMinutes: 30,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.1.08', 'CS4.2.07', 'CS4.2.08', 'CS4.2.09'],
      mboRaad: '4.1/4.2 Niveau B–C',
      incidentIds: ['hof-van-twente-2020', 'ggd-coronit-2021', 'politie-m365-2024', 'dnc-hack-vs']
    },

    // Week 3 — fraude-ai
    {
      id: 'n1-w3',
      level: 1,
      week: 3,
      slug: 'fraude-ai',
      filename: 'n1-w3-fraude-ai.html',
      path: 'games/n1-w3-fraude-ai.html',
      gameTitle: 'Niet Gebeld = Geen Geld & Veilige Deal',
      shortSummary: 'Oefen terugbellen bij "hoi mam"-appjes, nepshops herkennen en nee zeggen tegen geldezel-aanbod.',
      estimatedMinutes: 15,
      passThreshold: 80,
      digComp: ['CS4.2.03', 'CS4.2.06'],
      mboRaad: '4.1/4.2 Oriëntatie-A',
      incidentIds: ['belastingdienst-phishing']
    },
    {
      id: 'n2-w3',
      level: 2,
      week: 3,
      slug: 'fraude-ai',
      filename: 'n2-w3-fraude-ai.html',
      path: 'games/n2-w3-fraude-ai.html',
      gameTitle: 'Smartphone-, Webshop- & Geldezel-Check',
      shortSummary: 'Blokkeer neppe bankmedewerkers (AnyDesk), check verkopers met Politie/Stopheling en doorzie geldezel-DM\'s.',
      estimatedMinutes: 20,
      passThreshold: 80,
      digComp: ['CS4.2.03', 'CS4.2.06', 'CS4.2.14', 'CS4.3.12'],
      mboRaad: '4.1/4.2 Niveau A',
      incidentIds: ['arup-deepfake-2024', 'belastingdienst-phishing']
    },
    {
      id: 'n3-w3',
      level: 3,
      week: 3,
      slug: 'fraude-ai',
      filename: 'n3-w3-fraude-ai.html',
      path: 'games/n3-w3-fraude-ai.html',
      gameTitle: 'Voice-Cloning, Nepbaan & Crypto-Scanner',
      shortSummary: 'Herken AI-stemklonen met codewoordcheck, wijs nepvacatures en rug pulls af en check crypto-adressen.',
      estimatedMinutes: 25,
      passThreshold: 80,
      digComp: ['CS4.1.07', 'CS4.1.10', 'CS4.2.06', 'CS4.3.10', 'CS4.3.12'],
      mboRaad: '4.1/4.2 Niveau B',
      incidentIds: ['arup-deepfake-2024']
    },
    {
      id: 'n4-w3',
      level: 4,
      week: 3,
      slug: 'fraude-ai',
      filename: 'n4-w3-fraude-ai.html',
      path: 'games/n4-w3-fraude-ai.html',
      gameTitle: 'Deepfake CFO-Call, Address Poisoning & 4-Ogen-Protocol',
      shortSummary: 'Verdedig tegen een Arup-achtige deepfake CFO-videocall, hex address poisoning en recovery scams.',
      estimatedMinutes: 30,
      passThreshold: 80,
      digComp: ['CS4.1.07', 'CS4.1.10', 'CS4.2.03', 'CS4.2.06', 'CS4.2.14'],
      mboRaad: '4.1/4.2 Niveau B–C',
      incidentIds: ['arup-deepfake-2024']
    },

    // Week 4 — ransomware-netwerk
    {
      id: 'n1-w4',
      level: 1,
      week: 4,
      slug: 'ransomware-netwerk',
      filename: 'n1-w4-ransomware-netwerk.html',
      path: 'games/n1-w4-ransomware-netwerk.html',
      gameTitle: 'Veilige Werkplek, Wifi & Updates',
      shortSummary: 'Kies veilig internet (geen nep-wifi), voer updates uit, laat gevonden USB\'s liggen en maak een back-up.',
      estimatedMinutes: 15,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.1.06'],
      mboRaad: '4.1 Oriëntatie-A',
      incidentIds: ['mediamarkt-2021', 'bakker-logistiek-2021', 'ahold-delhaize-2026']
    },
    {
      id: 'n2-w4',
      level: 2,
      week: 4,
      slug: 'ransomware-netwerk',
      filename: 'n2-w4-ransomware-netwerk.html',
      path: 'games/n2-w4-ransomware-netwerk.html',
      gameTitle: 'Winkel- & Stage-Crisis: Stekker Eruit & Back-up',
      shortSummary: 'Herken onveilige openbare wifi, trek bij ransomware de netwerkkabel los en herstel vanaf back-up.',
      estimatedMinutes: 20,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.1.06', 'CS4.1.08'],
      mboRaad: '4.1 Niveau A',
      incidentIds: ['mediamarkt-2021', 'bakker-logistiek-2021', 'vdl-groep-2021', 'wannacry-2017']
    },
    {
      id: 'n3-w4',
      level: 3,
      week: 4,
      slug: 'ransomware-netwerk',
      filename: 'n3-w4-ransomware-netwerk.html',
      path: 'games/n3-w4-ransomware-netwerk.html',
      gameTitle: 'BYOD-Werkplek, Patch-Lab & Ransomware-Isolatie',
      shortSummary: 'Beveilig BYOD met Publicroam/VPN, patch kwetsbare systemen en isoleer besmette nodes zonder losgeld.',
      estimatedMinutes: 25,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.1.06', 'CS4.1.08'],
      mboRaad: '4.1 Niveau B',
      incidentIds: ['mediamarkt-2021', 'vdl-groep-2021', 'tue-2025', 'wannacry-2017', 'notpetya-maersk-2017']
    },
    {
      id: 'n4-w4',
      level: 4,
      week: 4,
      slug: 'ransomware-netwerk',
      filename: 'n4-w4-ransomware-netwerk.html',
      path: 'games/n4-w4-ransomware-netwerk.html',
      gameTitle: 'SOC Netwerk-Segmentatie, Containment & AVG 72u',
      shortSummary: 'Leid live ransomware-containment, organiseer out-of-band crisiscommunicatie en toets de 72-uurs AP-meldplicht.',
      estimatedMinutes: 30,
      passThreshold: 80,
      digComp: ['CS4.1.04', 'CS4.1.06', 'CS4.1.08', 'CS4.1.11'],
      mboRaad: '4.1 Niveau B–C',
      incidentIds: ['wannacry-2017', 'notpetya-maersk-2017', 'tue-2025', 'ahold-delhaize-2026', 'knvb-2023', 'diginotar-2011']
    },

    // Week 5 — crisis-examen
    {
      id: 'n1-w5',
      level: 1,
      week: 5,
      slug: 'crisis-examen',
      filename: 'n1-w5-crisis-examen.html',
      path: 'games/n1-w5-crisis-examen.html',
      gameTitle: 'Hulp-Balie & Praktijkexamen (Niveau 1)',
      shortSummary: 'Zet de hulpstappen op volgorde, kies de juiste hulplijn zonder schaamte en behaal je ROCvA Certificaat.',
      estimatedMinutes: 20,
      passThreshold: 80,
      digComp: ['CS4.2.07', 'CS4.3.10', 'CS4.3.15'],
      mboRaad: '4.1/4.2 Oriëntatie-A + Welzijn',
      incidentIds: ['canvas-shinyhunters-2026', 'ahold-delhaize-2026']
    },
    {
      id: 'n2-w5',
      level: 2,
      week: 5,
      slug: 'crisis-examen',
      filename: 'n2-w5-crisis-examen.html',
      path: 'games/n2-w5-crisis-examen.html',
      gameTitle: 'Cyber Response Desk & Praktijkexamen (Niveau 2)',
      shortSummary: 'Los realistische meldingen op met het 8-stappenplan en de 13 meldpunten voor je ROCvA Certificaat.',
      estimatedMinutes: 25,
      passThreshold: 80,
      digComp: ['CS4.2.01', 'CS4.2.07', 'CS4.2.08', 'CS4.3.10', 'CS4.3.15'],
      mboRaad: '4.1/4.2 Niveau A + Welzijn',
      incidentIds: ['canvas-shinyhunters-2026', 'knvb-2023', 'bol-brabantia-phishing', 'tue-2025']
    },
    {
      id: 'n3-w5',
      level: 3,
      week: 5,
      slug: 'crisis-examen',
      filename: 'n3-w5-crisis-examen.html',
      path: 'games/n3-w5-crisis-examen.html',
      gameTitle: 'Cyber Response Desk, Welzijn & Praktijkexamen (Niveau 3)',
      shortSummary: 'Combineer 8-stappenplan, meldpunten, sextortion-omstanderhulp, AVG-dataminimalisatie en spookfactuur-checks.',
      estimatedMinutes: 30,
      passThreshold: 80,
      digComp: ['CS4.2.01', 'CS4.2.07', 'CS4.2.08', 'CS4.2.09', 'CS4.3.10', 'CS4.3.12', 'CS4.3.15'],
      mboRaad: '4.1/4.2 Niveau B + Welzijn',
      incidentIds: ['knvb-2023', 'clinical-diagnostics-2025', 'canvas-shinyhunters-2026', 'politie-m365-2024', 'pathe-2018']
    },
    {
      id: 'n4-w5',
      level: 4,
      week: 5,
      slug: 'crisis-examen',
      filename: 'n4-w5-crisis-examen.html',
      path: 'games/n4-w5-crisis-examen.html',
      gameTitle: 'SOC Crisis Command, AVG 72u & Praktijkexamen (Niveau 4)',
      shortSummary: 'Voer volledige incidenttriage uit, beoordeel AVG 72-uurs AP-meldingen, coach collega\'s en haal ≥80%.',
      estimatedMinutes: 35,
      passThreshold: 80,
      digComp: ['CS4.1.11', 'CS4.2.01', 'CS4.2.07', 'CS4.2.08', 'CS4.2.09', 'CS4.2.18', 'CS4.3.10', 'CS4.3.12', 'CS4.3.15'],
      mboRaad: '4.1/4.2 Niveau B–C + Welzijn',
      incidentIds: [
        'knvb-2023',
        'clinical-diagnostics-2025',
        'canvas-shinyhunters-2026',
        'politie-m365-2024',
        'ggd-coronit-2021',
        'crelan-bank-belgie',
        'tue-2025'
      ]
    }
  ];

  var frameworks = {
    mboRaad: {
      title: 'MBO Raad — Digitale vaardigheden in alle mbo-beroepen \'De grote lijn\' (versie 3.1, mei 2026)',
      area: 'Gebied 4: Veiligheid',
      competencies: {
        '4.1': {
          code: '4.1',
          title: 'Beveiligen van apparaten',
          digCompMap: { A: 3, B: 4, C: 5 },
          summary: 'Risico\'s inschatten, apparaten en content beschermen, procedures voor dataveiligheid volgen en bewustzijn van AI-risico\'s.'
        },
        '4.2': {
          code: '4.2',
          title: 'Beschermen van persoonlijke gegevens en privacy',
          digCompMap: { A: 2, B: 3, C: 4 },
          summary: 'Eigen gegevens en gegevens van anderen integer beschermen in eenvoudige, gebruikelijke en onbekende situaties.'
        }
      },
      '4.3Note': '4.3 Bevorderen van welzijn is in MBO Raad 3.1 gemarkeerd als \'nvt\' (privésfeer) en wordt in deze module geborgd via DigComp 3.0 (4.3) en Vitaal burgerschap.',
      levels: {
        A: 'Minder ICT-rijke context; past vaak bij MBO 1–2',
        B: 'Referentieniveau voor de meeste MBO 3–4 studenten',
        C: 'Grotere verantwoordelijkheid, collega\'s begeleiden, beleid/maatregelen voorschrijven (MBO 4 / ICT / leidinggevend)'
      },
      crossCompetencies: [
        '1.2 Evalueren van data/content (incl. AI-gegenereerde content vanaf Niveau B)',
        '2.6 Beheren van de eigen digitale identiteit'
      ]
    },
    digComp: {
      title: 'Europese Commissie / JRC — DigComp 3.0 (5e editie, 2025)',
      area: 'Area 4: Safety, wellbeing and responsible use',
      statements: {
        'CS4.1.04': { code: 'CS4.1.04', aiTag: false, summary: 'Antivirus, schermvergrendeling, sterke wachtwoorden en MFA toepassen.', weeks: [2, 4] },
        'CS4.1.06': { code: 'CS4.1.06', aiTag: false, summary: 'Malware herkennen en voorkomen.', weeks: [1, 4] },
        'CS4.1.07': { code: 'CS4.1.07', aiTag: true, summary: '[AI-E] Begrijpen hoe AI wordt gebruikt bij zowel cyberaanvallen als beveiliging.', weeks: [1, 3] },
        'CS4.1.08': { code: 'CS4.1.08', aiTag: false, summary: 'Beveiliging en updates structureel bijhouden.', weeks: [2, 4] },
        'CS4.1.10': { code: 'CS4.1.10', aiTag: true, summary: '[AI-E] Concrete voorbeelden van AI-aanvallen herkennen, zoals voice cloning en deepfakes.', weeks: [3] },
        'CS4.1.11': { code: 'CS4.1.11', aiTag: false, summary: 'Anderen helpen om apparaten en accounts veilig te houden.', weeks: [4, 5] },
        'CS4.2.01': { code: 'CS4.2.01', aiTag: false, summary: 'Voorzichtig omgaan met eigen persoonsgegevens.', weeks: [2, 5] },
        'CS4.2.03': { code: 'CS4.2.03', aiTag: false, summary: 'Manipulatie en misleiding online herkennen.', weeks: [1, 3] },
        'CS4.2.06': { code: 'CS4.2.06', aiTag: false, summary: 'Veilig online betalen en nepshops of crypto-oplichting herkennen.', weeks: [1, 3] },
        'CS4.2.07': { code: 'CS4.2.07', aiTag: false, summary: 'Ongewenst gedeelde gegevens blokkeren en melden.', weeks: [2, 5] },
        'CS4.2.08': { code: 'CS4.2.08', aiTag: false, summary: 'Reageren op identiteitsdiefstal en ID-bewijs beschermen.', weeks: [2, 5] },
        'CS4.2.09': { code: 'CS4.2.09', aiTag: false, summary: 'Gegevens van kwetsbare anderen en klanten beschermen.', weeks: [2, 5] },
        'CS4.2.14': { code: 'CS4.2.14', aiTag: false, summary: 'Social engineering zoals phishing en baiting herkennen.', weeks: [1, 3] },
        'CS4.2.18': { code: 'CS4.2.18', aiTag: false, summary: 'Anderen ondersteunen bij gegevensbescherming.', weeks: [5] },
        'CS4.3.10': { code: 'CS4.3.10', aiTag: false, summary: 'Schadelijk gedrag of schadelijke content signaleren en melden.', weeks: [3, 5] },
        'CS4.3.12': { code: 'CS4.3.12', aiTag: false, summary: 'Jezelf beschermen en reageren op schadelijk gedrag en misleidend ontwerp.', weeks: [3, 5] },
        'CS4.3.15': { code: 'CS4.3.15', aiTag: false, summary: 'Effectief ingrijpen en hulp organiseren bij online schade of afpersing.', weeks: [5] }
      }
    },
    sbb: {
      K0022: {
        code: 'K0022',
        title: 'Digitale vaardigheden basis',
        levels: [2, 3],
        unit: 'Veiligheidsbewustzijn en privacy',
        topics: ['phishing', 'spam', 'virus', 'ransomware', 'spyware', 'HTTPS', 'DigiD', 'social engineering', 'sterke wachtwoorden', 'spookfacturen']
      },
      K0023: {
        code: 'K0023',
        title: 'Digitale vaardigheden gevorderd',
        levels: [3, 4],
        unit: 'Veiligheidsbewustzijn en privacy (verdieping)',
        topics: ['geavanceerde dreigingen', 'AVG & privacy op de werkvloer', 'BYOD', 'incidentafhandeling', 'collega\'s ondersteunen']
      }
    },
    burgerschap: {
      title: 'Burgerschap (WEB — vier dimensies + instellingsexamen 2027)',
      dimensions: {
        'politiek-juridisch': 'Veiligheid, rechtsstaat, wat strafbaar is (oplichting, witwassen/geldezels, hacken, heling, afpersing), rol van politie en overheid.',
        economisch: 'Kritisch en veilig handelen als consument, nepshops, veilig betalen, budget, social-media-advertenties en arbeidsmarkt/nepvacatures.',
        'sociaal-maatschappelijk': 'Veilig deelnemen aan (online) gemeenschappen, respect, omgangsvormen, niet meewerken aan criminaliteit, meldcultuur.',
        vitaal: 'Online welzijn, omgaan met schaamte en stress na oplichting of sextortion, hulp zoeken en omstandershulp.'
      },
      exam2027: {
        effectiveDate: '2027-08-01',
        summary: 'Vanaf 1 augustus 2027 (schooljaar 2027–2028) gelden nieuwe kwalificatie-eisen burgerschap met een verplicht instellingsexamen. Digitale vraagstukken (privacy, digitale rechten, kritisch omgaan met informatie) komen daarin terug als maatschappelijk thema, niet als vijfde dimensie.'
      }
    }
  };

  var legalFacts = {
    hacken: {
      offense: 'Computervredebreuk (hacken)',
      maxPrison: '2 jaar gevangenisstraf',
      maxFine: '€20.500',
      aggravation: 'Hoger als je gegevens overneemt of verandert',
      collateral: 'Strafblad en mogelijk geen Verklaring omtrent het Gedrag (VOG) — cruciaal voor MBO-stage en werk',
      positiveAlternative: {
        name: 'ChangeYourGame (Politie)',
        domain: 'publicaties.politie.nl/changeyourgame/'
      }
    },
    geldezels: {
      offense: 'Witwassen (rekening, pas, pincode of crypto-wallet uitlenen)',
      appliesAtZeroBalance: true,
      consequences: [
        'Strafblad',
        'Gestolen geld terugbetalen',
        'Bankrekening geblokkeerd',
        'Jarenlang geen nieuwe rekening of lening',
        'Mogelijk geen VOG'
      ]
    },
    identiteitsfraude: {
      offense: 'Identiteitsbewijs (ID-kaart, paspoort, rijbewijs) uitlenen — ook aan vrienden/familie',
      consequences: [
        'Halt-interventie',
        'Boete',
        'Opname in het Register paspoortsignaleringen (RPS): jarenlang geen nieuw paspoort en niet buiten Europa reizen'
      ]
    },
    heling: {
      offense: 'Heling (bewust of voor een te mooie prijs gestolen spullen kopen)',
      checkTool: 'stopheling.nl'
    },
    phishingEnOplichting: {
      note: 'Er is geen aparte Nederlandse "phishingwet"; phishing en smishing worden vervolgd onder onder meer oplichting en verwante cybercrime-artikelen (Veiliginternetten.nl).'
    },
    avgDatalek: {
      deadlineHours: 72,
      authority: 'Autoriteit Persoonsgegevens (AP)',
      trigger: 'Verplichte melding binnen 72 uur wanneer persoonsgegevens door een hack, lek of ransomware zijn blootgesteld of geblokkeerd (Alert Online / AVG).'
    },
    spookfactuur: {
      note: 'Een offerte vermomd als factuur betalen kan juridisch gelden als akkoord op een overeenkomst — controleer altijd de reden en het IBAN tegen de eigen administratie (Alert Online).'
    }
  };

  var careGuidelines = {
    sextortion: {
      coreMessage: 'Het is niet jouw schuld. Niemand mag jou afpersen met echte of met AI gemaakte beelden (deepnudes).',
      zeroShaming: true,
      classroomGuidance: 'Behandel dit thema met zorg: bied een veilige sfeer en een directe route naar hulp, zonder dat studenten persoonlijke ervaringen of details hoeven te delen in de klas.',
      gameplayGuidance: 'Toon nooit expliciete beelden en geef nooit beschuldigende feedback. Gebruik een kalm omstander-/vriend-in-nood- of blufmail-triage-scenario gericht op: niet betalen, niets extra sturen, screenshots bewaren zonder beelden door te sturen, en hulp inschakelen.',
      helplineIds: ['helpwanted', 'politie', 'meldknop', 'slachtofferhulp']
    },
    meldcultuur: {
      coreMessage: 'Schaam je niet: oplichting overkomt heel veel mensen. Op school en stage maakt schaamte plaats voor een open meldcultuur.',
      actionGuidance: 'Wie een fout of verdachte klik meteen meldt bij docent, stagebegeleider of ICT, voorkomt grotere schade.'
    }
  };

  // Lookup indices built internally for fast O(1) read-only helpers
  var incidentById = Object.create(null);
  for (var i = 0; i < incidents.length; i++) {
    incidentById[incidents[i].id.toLowerCase()] = incidents[i];
  }

  var meldpuntById = Object.create(null);
  for (var m = 0; m < meldpunten.length; m++) {
    meldpuntById[meldpunten[m].id] = meldpunten[m];
  }
  for (var s = 0; s < supportingTools.length; s++) {
    meldpuntById[supportingTools[s].id] = supportingTools[s];
  }

  function resolveLevelNum(levelInput) {
    if (typeof levelInput === 'number' && Number.isInteger(levelInput)) {
      return levelInput >= 1 && levelInput <= 4 ? levelInput : null;
    }
    if (typeof levelInput === 'string') {
      var cleaned = levelInput.trim().toLowerCase();
      var match = /^(?:n)?([1-4])$/.exec(cleaned);
      if (match) {
        return parseInt(match[1], 10);
      }
    }
    return null;
  }

  function getWeek(weekOrSlug) {
    if (typeof weekOrSlug === 'number' && Number.isInteger(weekOrSlug)) {
      if (weekOrSlug >= 1 && weekOrSlug <= weeks.length) {
        return weeks[weekOrSlug - 1];
      }
      return null;
    }
    if (typeof weekOrSlug === 'string') {
      var cleaned = weekOrSlug.trim().toLowerCase();
      var numMatch = /^(?:w)?([1-5])$/.exec(cleaned);
      if (numMatch) {
        return weeks[parseInt(numMatch[1], 10) - 1];
      }
      for (var idx = 0; idx < weeks.length; idx++) {
        if (weeks[idx].slug === cleaned) {
          return weeks[idx];
        }
      }
    }
    return null;
  }

  function getLevel(levelInput) {
    var num = resolveLevelNum(levelInput);
    return num ? levels[num] : null;
  }

  function getLevels() {
    return [levels[1], levels[2], levels[3], levels[4]];
  }

  function getIncidentsByIds(ids) {
    if (!Array.isArray(ids)) {
      return [];
    }
    var result = [];
    var seen = Object.create(null);
    for (var idx = 0; idx < ids.length; idx++) {
      var key = typeof ids[idx] === 'string' ? ids[idx].trim().toLowerCase() : '';
      if (key && incidentById[key] && !seen[key]) {
        seen[key] = true;
        result.push(incidentById[key]);
      }
    }
    return result;
  }

  function getIncidentsForWeek(weekOrSlug, levelInput) {
    var wk = getWeek(weekOrSlug);
    if (!wk) {
      return [];
    }
    var levelNum = typeof levelInput !== 'undefined' && levelInput !== null ? resolveLevelNum(levelInput) : null;
    var hasLevelFilter = typeof levelInput !== 'undefined' && levelInput !== null;
    if (hasLevelFilter && !levelNum) {
      return [];
    }
    var result = [];
    for (var idx = 0; idx < incidents.length; idx++) {
      var inc = incidents[idx];
      if (inc.weeks.indexOf(wk.week) !== -1) {
        if (!hasLevelFilter || inc.levels.indexOf(levelNum) !== -1) {
          result.push(inc);
        }
      }
    }
    return result;
  }

  function getGameMeta(levelInput, weekOrSlug) {
    var lvl = resolveLevelNum(levelInput);
    var wk = getWeek(weekOrSlug);
    if (!lvl || !wk) {
      return null;
    }
    for (var idx = 0; idx < games.length; idx++) {
      if (games[idx].level === lvl && games[idx].week === wk.week) {
        return games[idx];
      }
    }
    return null;
  }

  function getGamesForLevel(levelInput) {
    var lvl = resolveLevelNum(levelInput);
    if (!lvl) {
      return [];
    }
    var result = [];
    for (var idx = 0; idx < games.length; idx++) {
      if (games[idx].level === lvl) {
        result.push(games[idx]);
      }
    }
    return result;
  }

  function getMeldpunt(id) {
    if (typeof id !== 'string') {
      return null;
    }
    var key = id.trim().toLowerCase();
    return meldpuntById[key] || null;
  }

  function getStatsForWeek(weekOrSlug) {
    var wk = getWeek(weekOrSlug);
    if (!wk) {
      return [];
    }
    var result = [];
    for (var idx = 0; idx < stats.length; idx++) {
      if (stats[idx].weeks.indexOf(wk.week) !== -1) {
        result.push(stats[idx]);
      }
    }
    return result;
  }

  function getBasisregel(idOrNum) {
    if (typeof idOrNum === 'number' && Number.isInteger(idOrNum)) {
      if (idOrNum >= 1 && idOrNum <= basisregels.length) {
        return basisregels[idOrNum - 1];
      }
      return null;
    }
    if (typeof idOrNum === 'string') {
      var cleaned = idOrNum.trim().toLowerCase();
      var numMatch = /^(?:regel-)?([1-6])$/.exec(cleaned);
      if (numMatch) {
        return basisregels[parseInt(numMatch[1], 10) - 1];
      }
    }
    return null;
  }

  var ROCVA_CURRICULUM = {
    meta: {
      version: '1.0.0',
      institution: 'MBO College Westpoort (ROC van Amsterdam)',
      moduleTitle: 'Cyber Awareness MBO (Niveaus 1–4) — 5-Weekse Praktijkmodule',
      passThreshold: 80,
      contentDate: '2026-12-01',
      pillars: [
        { id: 'herkennen', label: 'Herkennen', summary: 'Je ziet wanneer een bericht, website, telefoontje of vacature verdacht is.' },
        { id: 'voorkomen', label: 'Voorkomen', summary: 'Je klikt niet zomaar, je deelt geen codes of bankgegevens, en je beveiligt je accounts.' },
        { id: 'handelen', label: 'Handelen & Melden', summary: 'Als het toch (bijna) misgaat, weet je wie je belt en waar je het meldt. Je schaamt je niet.' }
      ],
      brand: {
        primaryRed: '#ED1A3B',
        darkAnthracite: '#1B1918',
        surfaceGray: '#F4F5F7'
      }
    },
    levels: levels,
    weeks: weeks,
    games: games,
    basisregels: basisregels,
    redFlagsAiWarning: redFlagsAiWarning,
    redFlags: redFlags,
    dtcPhishingBingo: dtcPhishingBingo,
    incidentPrinciple: incidentPrinciple,
    incidentSteps: incidentSteps,
    meldpunten: meldpunten,
    supportingTools: supportingTools,
    incidents: incidents,
    stats: stats,
    frameworks: frameworks,
    legalFacts: legalFacts,
    careGuidelines: careGuidelines,

    getWeek: getWeek,
    getLevel: getLevel,
    getLevels: getLevels,
    getIncidentsByIds: getIncidentsByIds,
    getIncidentsForWeek: getIncidentsForWeek,
    getGameMeta: getGameMeta,
    getGamesForLevel: getGamesForLevel,
    getMeldpunt: getMeldpunt,
    getStatsForWeek: getStatsForWeek,
    getBasisregel: getBasisregel
  };

  return deepFreeze(ROCVA_CURRICULUM);
});
