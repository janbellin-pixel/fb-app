/**
 * Frankonia-Brunonia – Vorstände als Admins der Mitglieder-App (E72)
 * ==================================================================
 *
 * Wozu?
 *   Die Mitglieder bestimmter Google-Gruppen (z. B. aktivenvorstand@… und altherrenvorstand@…) sollen in der
 *   Mitglieder-App dieselben Rechte haben wie die eingetragenen Admins: News schreiben, Abbestellungen der
 *   Papierpost und Einwilligungen einsehen, die Einrichtungsseite mit ihren Prüfungen öffnen.
 *
 *   Die App selbst kann nicht auslesen, wer zu einer Google-Gruppe gehört – dafür bräuchte sie eine weitere
 *   Berechtigung bei jedem Mitglied. Dieses Skript übernimmt das: Es liest stündlich die Mitglieder der Gruppen,
 *   die in der privaten Konfiguration unter „adminGruppen.adressen“ stehen, und trägt sie dort unter
 *   „adminGruppen.mitglieder“ ein. Wechselt der Vorstand, genügt es also, die Google-Gruppe zu ändern.
 *   Wer ausscheidet, steht danach mit dem Zeitpunkt unter „adminGruppen.ehemalige“: Admin ist das Konto dann
 *   nicht mehr, aber seine News aus der Amtszeit bleiben in der App stehen.
 *
 *   Das Skript läuft im Konto, dem die private Konfiguration (config_private.json) gehört. Es ändert NUR diese
 *   eine Datei und darin NUR den Eintrag „adminGruppen“ (mitglieder, ehemalige, stand); alles andere bleibt, wie es ist.
 *   Es legt nichts an und löscht nichts. Lässt sich eine Gruppe gerade nicht lesen, bleibt ihr letzter Stand.
 *   Die Mitglieder-App selbst bleibt dabei nur lesend; die Mitglieder brauchen keine neuen Rechte.
 *
 * Einrichtung (einmalig, ca. 5 Minuten, im Konto, dem config_private.json gehört):
 *   1. In der App unter Einrichtung › Optionen › „Gruppen mit Admin-Rechten“ die Gruppen eintragen und
 *      „Einstellungen in Google Drive speichern“ (oder in config_private.json: "adminGruppen": { "adressen": […] }).
 *   2. https://script.google.com → „Neues Projekt“ (eigenes Projekt, nicht zusammen mit anderen Skripten)
 *      → diesen Code einfügen.
 *   3. Projekteinstellungen (Zahnrad) → „Manifestdatei „appsscript.json“ im Editor anzeigen“ anhaken, im Editor
 *      appsscript.json öffnen und den Inhalt von Vorstand.appsscript.json einfügen (Zeitzone, nötige Rechte:
 *      Drive, Google Groups lesen, Auslöser).
 *   4. Unten in EINSTELLUNGEN die ID der privaten Konfiguration eintragen (steht in config.js der App unter
 *      privateConfigId).
 *   5. Oben die Funktion „einrichten“ auswählen und ▶ Ausführen klicken, Berechtigungen bestätigen. Das legt den
 *      stündlichen Auslöser an und gleicht sofort ab.
 *   Ausprobieren: „abgleichen“ von Hand ausführen – das Ausführungsprotokoll nennt je Gruppe die Anzahl der Konten.
 *   Das Konto muss die Mitgliederlisten der Gruppen sehen dürfen (Inhaber oder Manager der Gruppe, oder die Gruppe
 *   zeigt ihre Mitglieder allen in der Organisation).
 *
 * Abschalten: Funktion „abschalten“ ausführen. Die zuletzt eingetragenen Konten bleiben dann Admins, bis die Gruppe
 * in der Einrichtung der App (oder in config_private.json unter adminGruppen.adressen) gestrichen wird.
 */

const EINSTELLUNGEN = {
  // Drive-ID der privaten Konfiguration (config_private.json) – steht in config.js der App unter privateConfigId
  konfigurationId: 'HIER_ID_DER_PRIVATEN_KONFIGURATION',
  // Mehr Konten je Gruppe übernimmt das Skript nicht (Schutz, falls versehentlich eine große Gruppe eingetragen wird)
  hoechstens: 30,
  // Untergruppen bis zu dieser Tiefe mitzählen (0 = nur direkte Mitglieder)
  untergruppen: 2,
  // Ändert sich nichts, wird „stand“ trotzdem alle so viele Stunden erneuert – daran sieht die App, dass das Skript läuft
  lebenszeichenStunden: 24,
  // So lange bleiben ausgeschiedene Konten vermerkt (damit ihre früheren News stehen bleiben)
  ehemaligeJahre: 10,
};

/* ======================================================================= Ablauf */

/** Einmalig ausführen: stündlichen Auslöser anlegen und gleich abgleichen (steht vorn, damit der Editor sie vorauswählt) */
function einrichten() {
  const datei = konfigDatei_(); // prüft ID, Zugriff und Inhaber schon jetzt
  abschalten();
  ScriptApp.newTrigger('abgleichen').timeBased().everyHours(1).create();
  console.log('Stündlicher Auslöser angelegt. Private Konfiguration: „' + datei.getName() + '“.');
  abgleichen();
}

/** Hauptfunktion – stündlich vom Auslöser aufgerufen: Mitglieder der Admin-Gruppen in die private Konfiguration eintragen */
function abgleichen() {
  const sperre = LockService.getScriptLock();
  if (!sperre.tryLock(10000)) {
    console.warn('Ein anderer Durchlauf ist noch nicht fertig – übersprungen.');
    return;
  }
  try {
    const datei = konfigDatei_();
    const konfig = konfigLesen_(datei);
    const alt = konfig.adminGruppen && typeof konfig.adminGruppen === 'object' && !Array.isArray(konfig.adminGruppen) ? konfig.adminGruppen : {};
    const adressen = adressListe_(alt.adressen);
    if (!adressen.length) {
      console.log('In der privaten Konfiguration stehen keine Gruppen unter adminGruppen.adressen – nichts zu tun.');
      return;
    }
    const domain = domainVon_(Session.getEffectiveUser().getEmail());
    const neu = mitgliederAllerGruppen_(adressen, alt.mitglieder, domain);
    const vorher = alleGruppen_(alt.mitglieder);
    const geaendert = JSON.stringify(vorher) !== JSON.stringify(neu);
    const alter = Date.now() - (Date.parse(alt.stand || '') || 0);
    if (!geaendert && alter < EINSTELLUNGEN.lebenszeichenStunden * 3600000) {
      console.log('Keine Änderung in den Gruppen.');
      return;
    }
    const jetzt = new Date();
    konfig.adminGruppen = Object.assign({}, alt, {
      adressen: alt.adressen,
      mitglieder: neu,
      ehemalige: ehemalige_(alt.ehemalige, vorher, neu, konfig.admins, jetzt),
      stand: jetzt.toISOString(),
    });
    konfigSchreiben_(datei, konfig);
    console.log(geaendert ? 'Geänderte Mitglieder in die private Konfiguration eingetragen.' : 'Keine Änderung – nur den Stand erneuert.');
  } finally {
    sperre.releaseLock();
  }
}

/** Auslöser entfernen (die eingetragenen Konten bleiben in der Konfiguration stehen) */
function abschalten() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'abgleichen') ScriptApp.deleteTrigger(t);
  });
}

/* ======================================================================= Gruppen lesen */

/**
 * Je Gruppe die Konten (klein, sortiert, ohne Doppelte, nur aus der eigenen Domain). Lässt sich eine Gruppe nicht
 * lesen oder ist sie größer als erlaubt, bleibt ihr bisheriger Stand – so verliert bei einer Störung niemand die Rechte,
 * und eine versehentlich eingetragene große Gruppe macht nicht alle zu Admins.
 */
function mitgliederAllerGruppen_(adressen, bisher, domain) {
  const alt = nurGruppen_(bisher, adressen);
  const neu = {};
  adressen.forEach(function (adresse) {
    try {
      const konten = eigeneDomain_(mitglieder_(adresse, 0, {}), domain);
      if (konten.length > EINSTELLUNGEN.hoechstens) {
        console.warn('Gruppe ' + (adressen.indexOf(adresse) + 1) + ' hat ' + konten.length + ' Konten – mehr als erlaubt (' + EINSTELLUNGEN.hoechstens + '). Nicht übernommen; ist es die richtige Gruppe?');
        neu[adresse] = alt[adresse] || [];
        return;
      }
      neu[adresse] = konten;
      console.log('Gruppe ' + (adressen.indexOf(adresse) + 1) + ': ' + konten.length + ' Konto/Konten.');
    } catch (e) {
      console.warn('Gruppe ' + (adressen.indexOf(adresse) + 1) + ' ließ sich nicht lesen (gibt es sie, und darf dieses Konto ihre Mitglieder sehen?) – der bisherige Stand bleibt. ' + fehlerText_(e));
      neu[adresse] = alt[adresse] || [];
    }
  });
  return neu;
}

/** Direkte Mitglieder einer Gruppe und die ihrer Untergruppen (bis EINSTELLUNGEN.untergruppen tief) */
function mitglieder_(adresse, tiefe, gesehen) {
  const key = String(adresse).toLowerCase();
  if (gesehen[key]) return [];
  gesehen[key] = true;
  const gruppe = GroupsApp.getGroupByEmail(adresse);
  let liste = gruppe.getUsers().map(function (u) { return u.getEmail(); });
  if (tiefe < EINSTELLUNGEN.untergruppen) {
    gruppe.getGroups().forEach(function (g) {
      liste = liste.concat(mitglieder_(g.getEmail(), tiefe + 1, gesehen));
    });
  }
  return liste;
}

/** Nur Konten der eigenen Domain – klein geschrieben, ohne Doppelte, sortiert */
function eigeneDomain_(liste, domain) {
  const raus = {};
  (liste || []).forEach(function (e) {
    const email = String(e || '').trim().toLowerCase();
    if (email && domainVon_(email) === domain) raus[email] = true;
  });
  return Object.keys(raus).sort();
}

function domainVon_(email) {
  return String(email || '').toLowerCase().split('@')[1] || '';
}

/** adminGruppen.adressen als Liste gültiger, klein geschriebener Adressen */
function adressListe_(v) {
  return (Array.isArray(v) ? v : []).map(function (a) { return String(a || '').trim().toLowerCase(); })
    .filter(function (a, i, alle) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(a) && alle.indexOf(a) === i; });
}

/** Der bisherige Eintrag „mitglieder“ mit allen Gruppen (Schlüssel und Konten klein, Listen sortiert) */
function alleGruppen_(mitglieder) {
  const raus = {};
  Object.keys(mitglieder && typeof mitglieder === 'object' && !Array.isArray(mitglieder) ? mitglieder : {}).forEach(function (k) {
    raus[String(k).trim().toLowerCase()] = (Array.isArray(mitglieder[k]) ? mitglieder[k] : []).map(function (e) { return String(e).trim().toLowerCase(); }).sort();
  });
  return raus;
}

/** Aus dem bisherigen Eintrag nur die Gruppen, die noch unter „adressen“ stehen */
function nurGruppen_(mitglieder, adressen) {
  const alt = alleGruppen_(mitglieder);
  const raus = {};
  adressen.forEach(function (a) { raus[a] = alt[a] || []; });
  return raus;
}

/**
 * Ausgeschiedene Konten mit Zeitpunkt (Konto → ISO-Zeit): Wer bisher in einer Gruppe stand und jetzt in keiner mehr,
 * kommt mit „jetzt“ dazu; wer wieder Mitglied oder eingetragener Admin ist, fällt heraus; sehr alte Einträge verfallen.
 */
function ehemalige_(bisher, vorher, neu, admins, jetzt) {
  const konten = function (gruppen) {
    const set = {};
    Object.keys(gruppen).forEach(function (g) { gruppen[g].forEach(function (e) { set[e] = true; }); });
    return set;
  };
  const warDrin = konten(vorher);
  const istDrin = konten(neu);
  (admins || []).forEach(function (e) { istDrin[String(e).trim().toLowerCase()] = true; });
  const grenze = jetzt.getTime() - EINSTELLUNGEN.ehemaligeJahre * 365 * 86400000;
  const raus = {};
  Object.keys(bisher && typeof bisher === 'object' && !Array.isArray(bisher) ? bisher : {}).forEach(function (k) {
    const e = String(k).trim().toLowerCase();
    const t = Date.parse(String(bisher[k] || ''));
    if (e && !istDrin[e] && t > grenze) raus[e] = new Date(t).toISOString();
  });
  Object.keys(warDrin).forEach(function (e) {
    if (!istDrin[e]) raus[e] = jetzt.toISOString();
  });
  const sortiert = {};
  Object.keys(raus).sort().forEach(function (e) { sortiert[e] = raus[e]; });
  return sortiert;
}

/* ======================================================================= Private Konfiguration */

/** Die Datei der privaten Konfiguration – sie muss dem Konto gehören, in dem das Skript läuft */
function konfigDatei_() {
  const id = String(EINSTELLUNGEN.konfigurationId || '').trim();
  if (!/^[\w-]{10,}$/.test(id) || /^HIER_/.test(id)) {
    throw new Error('Bitte oben in EINSTELLUNGEN bei konfigurationId die ID der privaten Konfiguration eintragen (privateConfigId aus config.js der App).');
  }
  const datei = DriveApp.getFileById(id);
  const ich = String(Session.getEffectiveUser().getEmail() || '').toLowerCase();
  const inhaber = datei.getOwner() ? String(datei.getOwner().getEmail() || '').toLowerCase() : '';
  if (!inhaber || inhaber !== ich) {
    throw new Error('Die private Konfiguration gehört einem anderen Konto. Das Skript ändert nur die Datei des eigenen Kontos – bitte dort einrichten.');
  }
  return datei;
}

function konfigLesen_(datei) {
  const text = datei.getBlob().getDataAsString('UTF-8').replace(/^﻿/, '');
  let konfig = null;
  try {
    konfig = JSON.parse(text);
  } catch (e) {
    throw new Error('Die private Konfiguration ist kein gültiges JSON – nichts geändert. ' + fehlerText_(e));
  }
  if (!konfig || typeof konfig !== 'object' || Array.isArray(konfig) || !Array.isArray(konfig.admins) || !konfig.admins.length) {
    throw new Error('Die Datei sieht nicht wie die private Konfiguration der App aus („admins“ fehlt) – nichts geändert.');
  }
  return konfig;
}

/** Zurückschreiben in dieselbe Datei (gleiche ID). Vorher prüfen, dass sich außer „adminGruppen“ nichts geändert hat. */
function konfigSchreiben_(datei, konfig) {
  const vorher = konfigLesen_(datei);
  const ohne = function (o) {
    const k = Object.assign({}, o);
    delete k.adminGruppen;
    return JSON.stringify(k);
  };
  if (ohne(vorher) !== ohne(konfig)) {
    throw new Error('Die private Konfiguration wurde gerade von anderer Stelle geändert – dieser Durchlauf schreibt nichts, der nächste gleicht neu ab.');
  }
  datei.setContent(JSON.stringify(konfig, null, 2) + '\n');
}

function fehlerText_(e) {
  // keine Adressen ins Protokoll
  return String((e && e.message) || e).replace(/[^\s@<>"']+@[^\s@<>"']+/g, '…');
}
