// Testlauf: Vorstand-Skript (apps-script/Vorstand.gs, E72) mit nachgebauten Google-Diensten
// (GroupsApp, DriveApp, ScriptApp, Session, LockService). Nichts geht ins Netz.
const out = document.getElementById('out');
const results = [];
let current = '';
function section(name) {
  current = name;
  out.insertAdjacentHTML('beforeend', `<h2>${name}</h2>`);
}
function check(cond, label, detail = '') {
  results.push({ ok: !!cond, label: `${current}: ${label}`, detail });
  out.insertAdjacentHTML('beforeend', `<div class="${cond ? 'ok' : 'fail'}">${cond ? '✓' : '✗'} ${label}${detail && !cond ? ` – <code>${String(detail).replace(/</g, '&lt;')}</code>` : ''}</div>`);
}
async function step(label, fn) {
  try {
    return await fn();
  } catch (e) {
    console.error(e);
    check(false, label, e.stack || e.message || e);
    return undefined;
  }
}

if (!['127.0.0.1', 'localhost'].includes(location.hostname)) {
  document.body.textContent = 'Diese Testseite läuft nur lokal.';
  throw new Error('Nur lokal');
}

/* ------------------------------------------------------------ nachgebaute Welt */

const KONTO = 'admin@beispiel.de';
const AKTIVE = 'aktivenvorstand@beispiel.de';
const AHV = 'altherrenvorstand@beispiel.de';
const welt = {
  konto: KONTO,
  inhaber: KONTO,
  text: '',
  geschrieben: [],
  gelesen: 0,
  ausloeser: [],
  gruppen: {},
  gruppenAbrufe: [],
  warnungen: [],
  protokoll: [],
  // wird beim nächsten Lesen der Datei einmal ausgeführt (z. B. Änderung von anderer Stelle)
  beimLesen: null,
};
const setze = (konfig) => { welt.text = `${JSON.stringify(konfig, null, 2)}\n`; welt.geschrieben.length = 0; };
const konfig = () => JSON.parse(welt.text);
const START = {
  _hinweis: 'Anmerkung bleibt stehen',
  admins: [KONTO],
  redaktion: [],
  kalenderId: 'kalender@group.calendar.google.com',
  adminGruppen: { adressen: [AKTIVE, 'Altherrenvorstand@Beispiel.de'] },
  links: [{ titel: 'Wiki', url: 'https://wiki.beispiel.de/' }],
};
const gruppe = (adresse) => {
  welt.gruppenAbrufe.push(adresse);
  const g = welt.gruppen[String(adresse).toLowerCase()];
  if (!g) throw new Error(`Gruppe ${adresse} nicht gefunden oder kein Zugriff`);
  return {
    getEmail: () => adresse,
    getUsers: () => (g.konten || []).map((e) => ({ getEmail: () => e })),
    getGroups: () => (g.gruppen || []).map((a) => ({ getEmail: () => a })),
  };
};

Object.assign(window, {
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
  Session: { getEffectiveUser: () => ({ getEmail: () => welt.konto }) },
  ScriptApp: {
    newTrigger: (name) => ({ timeBased: () => ({ everyHours: (n) => ({ create: () => welt.ausloeser.push({ name, n }) }) }) }),
    getProjectTriggers: () => welt.ausloeser.map((t) => ({ getHandlerFunction: () => t.name, t })),
    deleteTrigger: (x) => { welt.ausloeser = welt.ausloeser.filter((t) => t !== x.t); },
  },
  DriveApp: {
    getFileById: (id) => {
      if (id !== 'konfig-id-0123456789') throw new Error(`Datei nicht gefunden: ${id}`);
      return {
        getName: () => 'config_private.json',
        getOwner: () => (welt.inhaber ? { getEmail: () => welt.inhaber } : null),
        getBlob: () => ({
          getDataAsString: () => {
            welt.gelesen += 1;
            const text = welt.text;
            if (welt.beimLesen) { const f = welt.beimLesen; welt.beimLesen = null; f(); }
            return text;
          },
        }),
        setContent: (text) => { welt.geschrieben.push(text); welt.text = text; },
      };
    },
  },
  GroupsApp: { getGroupByEmail: gruppe },
});
const warnAlt = console.warn;
const logAlt = console.log;
console.warn = (...a) => { welt.warnungen.push(a.join(' ')); warnAlt(...a); };
console.log = (...a) => { welt.protokoll.push(a.join(' ')); logAlt(...a); };

/** Vorstand.gs als normales Skript laden – seine Funktionen sind dann global */
async function ladeSkript() {
  const text = await (await fetch('../apps-script/Vorstand.gs', { cache: 'no-store' })).text();
  const url = URL.createObjectURL(new Blob([text], { type: 'text/javascript' }));
  let fehler = null;
  const merken = (e) => { fehler = e.error || e.message; };
  window.addEventListener('error', merken);
  await new Promise((ok, fail) => {
    const s = document.createElement('script');
    s.src = url;
    s.onload = ok;
    s.onerror = () => fail(new Error('Vorstand.gs nicht geladen'));
    document.head.append(s);
  });
  window.removeEventListener('error', merken);
  if (fehler) throw fehler;
  return text;
}
const wirft = (fn) => { try { fn(); return ''; } catch (e) { return e.message || String(e); } };

/* ------------------------------------------------------------ Prüfungen */

await step('Skript laden', async () => {
  section('Skript und Manifest');
  const text = await ladeSkript();
  check(typeof einrichten === 'function' && typeof abgleichen === 'function' && typeof abschalten === 'function', 'Vorstand.gs geladen: einrichten, abgleichen, abschalten');
  const manifest = await (await fetch('../apps-script/Vorstand.appsscript.json', { cache: 'no-store' })).json();
  const scopes = manifest.oauthScopes || [];
  check(scopes.length === 4 && scopes.includes('https://www.googleapis.com/auth/drive') && scopes.includes('https://www.googleapis.com/auth/groups')
    && scopes.includes('https://www.googleapis.com/auth/script.scriptapp') && scopes.includes('https://www.googleapis.com/auth/userinfo.email'),
    'Manifest: Drive (die eigene Konfiguration ändern), Google Groups lesen, Auslöser, eigenes Konto – sonst nichts', JSON.stringify(scopes));
  check(!/\b(setTrashed|removeFile|createFile|setName|setSharing|addEditor|addViewer|MailApp|GmailApp|SpreadsheetApp|CalendarApp|UrlFetchApp|addMember|removeMember)\b/.test(text),
    'Skript legt nichts an, löscht nichts, gibt nichts frei, verschickt nichts und ändert keine Gruppe');
  check((text.match(/setContent\(/g) || []).length === 1, 'genau eine schreibende Stelle (setContent der privaten Konfiguration)');
});

await step('Einrichten', async () => {
  section('Einrichten und Schutz der Datei');
  welt.gruppen[AKTIVE] = { konten: ['Senior@Beispiel.de', 'consenior@beispiel.de', 'gast@anderswo.de'] };
  welt.gruppen[AHV] = { konten: ['vorsitz@beispiel.de'], gruppen: ['kasse@beispiel.de'] };
  welt.gruppen['kasse@beispiel.de'] = { konten: ['kasse1@beispiel.de', 'vorsitz@beispiel.de'], gruppen: [AHV] };
  setze(START);
  const f0 = wirft(() => einrichten());
  check(/konfigurationId/.test(f0) && !welt.ausloeser.length && !welt.geschrieben.length, 'ohne eingetragene ID: verständlicher Fehler, kein Auslöser, nichts geschrieben', f0);
  EINSTELLUNGEN.konfigurationId = 'konfig-id-0123456789';
  welt.inhaber = 'jemand@beispiel.de';
  const f1 = wirft(() => einrichten());
  check(/anderen Konto/.test(f1) && !welt.ausloeser.length && !welt.geschrieben.length, 'Datei gehört einem anderen Konto: Fehler, nichts geschrieben (auch nicht als Bearbeiter)', f1);
  welt.inhaber = KONTO;
  einrichten();
  check(welt.ausloeser.length === 1 && welt.ausloeser[0].name === 'abgleichen' && welt.ausloeser[0].n === 1, 'einrichten: ein stündlicher Auslöser für „abgleichen“', JSON.stringify(welt.ausloeser));
  einrichten();
  check(welt.ausloeser.length === 1, 'erneutes Einrichten legt keinen zweiten Auslöser an');
});

await step('Abgleichen', async () => {
  section('Mitglieder eintragen');
  const k = konfig();
  const m = k.adminGruppen?.mitglieder || {};
  check(JSON.stringify(m[AKTIVE]) === JSON.stringify(['consenior@beispiel.de', 'senior@beispiel.de']),
    'Aktivenvorstand: Konten klein geschrieben und sortiert, Konto einer fremden Domain zählt nicht', JSON.stringify(m));
  check(JSON.stringify(m[AHV]) === JSON.stringify(['kasse1@beispiel.de', 'vorsitz@beispiel.de']),
    'Altherrenvorstand: Untergruppe mitgezählt, Doppelte nur einmal, kein Kreislauf bei verschachtelten Gruppen', JSON.stringify(m));
  check(Object.keys(m).join() === `${AKTIVE},${AHV}` && /^\d{4}-\d\d-\d\dT/.test(k.adminGruppen.stand), 'Schlüssel = Gruppenadressen in kleiner Schreibweise, „stand“ gesetzt', JSON.stringify(k.adminGruppen));
  const ohne = (o) => { const c = { ...o }; delete c.adminGruppen; return JSON.stringify(c); };
  check(ohne(k) === ohne(START) && JSON.stringify(k.adminGruppen.adressen) === JSON.stringify(START.adminGruppen.adressen) && Object.keys(k).join() === Object.keys(START).join(),
    'alles andere in der Datei bleibt unverändert (Admins, Anmerkungen, Reihenfolge, eingetragene Gruppenadressen)', welt.text);
  check(welt.geschrieben.length === 1 && welt.text.endsWith('}\n'), 'ein Schreibvorgang in dieselbe Datei');

  welt.geschrieben.length = 0;
  abgleichen();
  check(!welt.geschrieben.length, 'unverändert: nichts geschrieben');

  // Vorstandswechsel: die Google-Gruppe ändert sich, sonst nichts
  welt.gruppen[AKTIVE] = { konten: ['neuer-senior@beispiel.de', 'consenior@beispiel.de'] };
  abgleichen();
  check(welt.geschrieben.length === 1 && JSON.stringify(konfig().adminGruppen.mitglieder[AKTIVE]) === JSON.stringify(['consenior@beispiel.de', 'neuer-senior@beispiel.de'])
    && konfig().adminGruppen.mitglieder[AHV].length === 2, 'Vorstandswechsel: neues Mitglied drin, ausgeschiedenes raus, andere Gruppe unberührt', JSON.stringify(konfig().adminGruppen));
  const eh = konfig().adminGruppen.ehemalige || {};
  check(Object.keys(eh).join() === 'senior@beispiel.de' && Math.abs(Date.parse(eh['senior@beispiel.de']) - Date.now()) < 60000,
    'ausgeschiedenes Konto steht mit dem Zeitpunkt unter „ehemalige“ (seine früheren News bleiben in der App)', JSON.stringify(eh));

  // wieder im Vorstand: Vermerk fällt weg; eingetragene Admins und sehr alte Vermerke stehen nicht unter „ehemalige“
  const mitAlt = konfig();
  mitAlt.adminGruppen.ehemalige = { 'senior@beispiel.de': eh['senior@beispiel.de'], 'uralt@beispiel.de': '2010-01-01T00:00:00.000Z', 'frueher@beispiel.de': '2025-04-01T00:00:00.000Z' };
  mitAlt.adminGruppen.mitglieder[AHV] = [...mitAlt.adminGruppen.mitglieder[AHV], KONTO];
  setze(mitAlt);
  welt.gruppen[AKTIVE] = { konten: ['neuer-senior@beispiel.de', 'consenior@beispiel.de', 'senior@beispiel.de'] };
  abgleichen();
  check(Object.keys(konfig().adminGruppen.ehemalige).join() === 'frueher@beispiel.de' && konfig().adminGruppen.ehemalige['frueher@beispiel.de'] === '2025-04-01T00:00:00.000Z',
    'wieder Mitglied: Vermerk entfernt; eingetragener Admin, der eine Gruppe verlässt, und sehr alte Vermerke zählen nicht; ältere Vermerke behalten ihren Zeitpunkt', JSON.stringify(konfig().adminGruppen.ehemalige));
  welt.gruppen[AKTIVE] = { konten: ['neuer-senior@beispiel.de', 'consenior@beispiel.de'] };
  abgleichen();

  // Lebenszeichen: nach Ablauf der Frist wird nur der Stand erneuert
  const alt = konfig();
  alt.adminGruppen.stand = new Date(Date.now() - 25 * 3600000).toISOString();
  setze(alt);
  abgleichen();
  check(welt.geschrieben.length === 1 && JSON.stringify(konfig().adminGruppen.mitglieder) === JSON.stringify(alt.adminGruppen.mitglieder)
    && Date.parse(konfig().adminGruppen.stand) > Date.now() - 60000, 'nach 24 Stunden ohne Änderung: nur „stand“ erneuert (Lebenszeichen)', JSON.stringify(konfig().adminGruppen));
});

await step('Störungen', async () => {
  section('Störungen und Schutz');
  // Gruppe nicht lesbar: bisheriger Stand bleibt
  const vorher = konfig().adminGruppen.mitglieder[AKTIVE];
  const gemerkt = welt.gruppen[AKTIVE];
  delete welt.gruppen[AKTIVE];
  welt.gruppen[AHV] = { konten: ['vorsitz@beispiel.de'] };
  welt.warnungen.length = 0;
  welt.geschrieben.length = 0;
  abgleichen();
  check(JSON.stringify(konfig().adminGruppen.mitglieder[AKTIVE]) === JSON.stringify(vorher) && konfig().adminGruppen.mitglieder[AHV].join() === 'vorsitz@beispiel.de'
    && welt.warnungen.some((w) => /ließ sich nicht lesen/.test(w)), 'Gruppe nicht lesbar: ihr bisheriger Stand bleibt, die andere wird abgeglichen, Warnung im Protokoll', JSON.stringify(konfig().adminGruppen));
  welt.gruppen[AKTIVE] = gemerkt;

  // versehentlich eine große Gruppe eingetragen
  welt.gruppen[AKTIVE] = { konten: Array.from({ length: 31 }, (_, i) => `mitglied${i}@beispiel.de`) };
  welt.warnungen.length = 0;
  abgleichen();
  check(JSON.stringify(konfig().adminGruppen.mitglieder[AKTIVE]) === JSON.stringify(vorher) && welt.warnungen.some((w) => /mehr als erlaubt/.test(w)),
    'Gruppe größer als erlaubt (30): nicht übernommen, Warnung', String(konfig().adminGruppen.mitglieder[AKTIVE].length));
  welt.gruppen[AKTIVE] = gemerkt;

  // Datei ändert sich während des Durchlaufs von anderer Stelle (z. B. Einrichtung der App)
  welt.gruppen[AHV] = { konten: ['vorsitz@beispiel.de', 'schrift@beispiel.de'] };
  welt.geschrieben.length = 0;
  welt.beimLesen = () => { const k = konfig(); k.kalenderId = 'neu@group.calendar.google.com'; welt.text = `${JSON.stringify(k, null, 2)}\n`; };
  const f2 = wirft(() => abgleichen());
  check(/von anderer Stelle geändert/.test(f2) && !welt.geschrieben.length && konfig().kalenderId === 'neu@group.calendar.google.com',
    'Datei zwischenzeitlich geändert: dieser Durchlauf schreibt nichts, die fremde Änderung bleibt', f2);
  abgleichen();
  check(welt.geschrieben.length === 1 && konfig().kalenderId === 'neu@group.calendar.google.com' && konfig().adminGruppen.mitglieder[AHV].length === 2, 'nächster Durchlauf gleicht auf dem neuen Stand ab');

  // kaputte Datei bzw. fremde Datei
  const gut = welt.text;
  welt.text = '{ "admins": ["a@beispiel.de"], ';
  welt.geschrieben.length = 0;
  const f3 = wirft(() => abgleichen());
  welt.text = '{ "irgendwas": true }';
  const f4 = wirft(() => abgleichen());
  check(/kein gültiges JSON/.test(f3) && /sieht nicht wie die private Konfiguration/.test(f4) && !welt.geschrieben.length, 'ungültiges JSON bzw. Datei ohne „admins“: Fehler, nichts geschrieben', `${f3} | ${f4}`);
  welt.text = gut;

  // keine Gruppen eingetragen
  const leer = konfig();
  delete leer.adminGruppen;
  setze(leer);
  welt.gruppenAbrufe.length = 0;
  abgleichen();
  check(!welt.geschrieben.length && !welt.gruppenAbrufe.length && !('adminGruppen' in konfig()), 'keine Gruppen eingetragen: nichts gelesen, nichts geschrieben');
  // Gruppe gestrichen: ihre Konten verschwinden beim nächsten Abgleich
  setze({ ...START, adminGruppen: { adressen: [AHV], mitglieder: { [AKTIVE]: ['senior@beispiel.de'], [AHV]: [] }, stand: '' } });
  abgleichen();
  check(Object.keys(konfig().adminGruppen.mitglieder).join() === AHV && 'senior@beispiel.de' in konfig().adminGruppen.ehemalige,
    'gestrichene Gruppe: ihre Konten sind nach dem Abgleich keine Mitglieder mehr und als ausgeschieden vermerkt', JSON.stringify(konfig().adminGruppen));

  abschalten();
  check(welt.ausloeser.length === 0, 'abschalten: Auslöser weg');
  check(welt.protokoll.length > 3 && !welt.protokoll.concat(welt.warnungen).some((p) => /@/.test(p)), 'Protokoll nennt Anzahlen, keine Adressen', welt.protokoll.concat(welt.warnungen).filter((p) => /@/.test(p)).join(' | '));
});

console.warn = warnAlt;
console.log = logAlt;
const failed = results.filter((r) => !r.ok);
const summary = `${results.length - failed.length}/${results.length} Prüfungen bestanden`;
document.getElementById('summary').textContent = summary;
document.getElementById('summary').className = failed.length ? 'fail' : 'ok';
window.__testResult = { summary, failed };
