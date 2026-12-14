// Gemeinsame Datenstrukturen und Hilfen für Demo- und Google-Modus
import { config } from '../config.js';
import { norm } from '../lib/text.js';
import { parseFlexibleDate, isoDate, isoLocal } from '../lib/dates.js';

/* ---------------------------------------------------------- Tabellenblätter */
export const SHEETS = {
  news: 'News',
  addresses: 'Adressen',
};

export const NEWS_SCHEMA = [
  { key: 'id', label: 'ID', required: true },
  { key: 'datum', label: 'Datum' },
  { key: 'titel', label: 'Titel', required: true },
  { key: 'text', label: 'Text' },
  { key: 'bild', label: 'Bild' },
  { key: 'kategorie', label: 'Kategorie' },
  { key: 'angeheftet', label: 'Angeheftet' },
  { key: 'autorEmail', label: 'Autor (E-Mail)' },
  { key: 'autorName', label: 'Autor (Name)' },
  { key: 'geloescht', label: 'Gelöscht' },
];

/** Kopfzeilen der Tabellen, die die Einrichtung anlegt */
export const SHEET_HEADERS = {
  [SHEETS.news]: NEWS_SCHEMA.map((f) => f.label),
  [SHEETS.addresses]: ['Nachname', 'Vorname', 'Kneipname', 'Status', 'Straße', 'PLZ', 'Ort', 'Land', 'Telefon',
    'Mobil', 'E-Mail', 'Geburtstag', 'Rezeption', 'Beruf'],
};

export const truthy = (v) => v === true || /^(ja|x|true|wahr|1|yes)$/i.test(String(v).trim());

/* ---------------------------------------------------------- Mitglieder */
// Selbst gepflegte Profilangaben (eigene Datei im eigenen Drive). Bewusst getrennt vom Adressverzeichnis,
// das der Schriftwart pflegt – siehe docs/ENTSCHEIDUNGEN.md.
export const PROFILE_FIELDS = ['kneipname', 'status', 'rezeption', 'studium', 'taetigkeit', 'wohnort', 'aemter', 'ueberMich',
  'angebot', 'telefon', 'instagram', 'linkedin'];

/** Höchstlänge je Profilfeld (Zeichen) */
export const PROFILE_MAX = { ueberMich: 1500, angebot: 1000 };

export function sortMembers(list) {
  return list.slice().sort((a, b) => norm(lastName(a.name)).localeCompare(norm(lastName(b.name))) || norm(a.name).localeCompare(norm(b.name)));
}

/* ---------------------------------------------------------- Galerie (E59) */

const jahrZahl = (s) => { const n = Number(s); return n >= 1800 && n <= 2200 ? n : 0; };

/**
 * Datum eines Albums aus dem Ordnernamen – „2026-06-15 Stiftungsfest“, „2026-06 Stiftungsfest“, „2003 Harzwanderung“,
 * auch nur „1961“ – sonst aus dem letzten Jahresordner im Pfad („Chronik/1963/Stiftungsfest“, „Bundesdias/1963“).
 * name = Titel ohne das Datum; jahr 0 = kein Datum (Sammlungen wie „Haus“); ausPfad = Jahr kam aus dem Pfad.
 */
export function albumDate(album) {
  const title = String(album?.title || '').trim();
  const m = title.match(/^(\d{4})(?:[-_.](\d{1,2})(?:[-_.](\d{1,2}))?)?(?:\s+(.+))?$/);
  if (m && jahrZahl(m[1])) {
    const monat = m[2] && +m[2] >= 1 && +m[2] <= 12 ? +m[2] : 0;
    const tag = monat && m[3] && +m[3] >= 1 && +m[3] <= 31 ? +m[3] : 0;
    return { jahr: +m[1], monat, tag, name: m[4] || title, ausPfad: false };
  }
  const jahre = (album?.path || []).map((s) => jahrZahl(String(s).trim())).filter(Boolean);
  const jahr = jahre.length ? jahre[jahre.length - 1] : 0;
  return { jahr, monat: 0, tag: 0, name: title, ausPfad: !!jahr };
}

/** Alben mit Datum zuerst (neueste oben, innerhalb eines Tages nach Name), danach die ohne Datum alphabetisch */
export function sortAlbums(albums) {
  const key = (a) => {
    const d = albumDate(a);
    return d.jahr ? `${d.jahr}-${String(d.monat).padStart(2, '0')}-${String(d.tag).padStart(2, '0')}` : '';
  };
  const name = (a) => [...(a.path || []), a.title].join(' ');
  return albums.slice().sort((a, b) => {
    const ka = key(a);
    const kb = key(b);
    if (ka !== kb) return kb.localeCompare(ka);
    return name(a).localeCompare(name(b), 'de', { numeric: true });
  });
}

export function lastName(name) {
  const parts = String(name || '').trim().split(/\s+/);
  return parts[parts.length - 1] || '';
}

/* ---------------------------------------------------------- Termine */
export function guessCategory(title) {
  const t = norm(title);
  const rules = [
    [/kneipe|kommers|krambambuli/, 'Kneipe'],
    [/convent|\bcc\b|\bahc\b|generalversammlung|mitgliederversammlung/, 'Convent'],
    [/vortrag|referat|seminar|lesung|diskussion/, 'Vortrag'],
    [/fux|fuchs/, 'Fuxenstunde'],
    [/stammtisch/, 'Stammtisch'],
    [/sport|turnier|wander|kanu|kegel|ausflug|exkursion|huette|fahrt|spieleabend/, 'Sport & Freizeit'],
    [/arbeitseinsatz|hausputz|putz|renovier|garten|hausbau/, 'Haus'],
    [/stiftungsfest|ball|empfang|feier|fest|gottesdienst|jubilaeum/, 'Fest'],
  ];
  for (const [re, cat] of rules) if (re.test(t)) return cat;
  return 'Sonstiges';
}

/**
 * Zusatzangaben, die man direkt in Google Kalender in die Terminbeschreibung schreibt (je eine eigene Zeile):
 *   „Kategorie: Kneipe“ · „Kleidung: Vollcouleur“ · „Pflichttermin“ (oder „Pflicht: ja“)
 * Liefert die Angaben und die Beschreibung ohne diese Zeilen.
 */
export function parseEventMeta(text) {
  const meta = { kategorie: '', kleidung: '', pflicht: false };
  const known = (config.terminKategorien || []).map((k) => k.name);
  const rest = [];
  for (const line of String(text || '').split('\n')) {
    let m = line.match(/^\s*(?:kategorie|art)\s*:\s*(.+?)\s*$/i);
    const kat = m && known.find((n) => norm(n) === norm(m[1]));
    if (kat) { meta.kategorie = kat; continue; }
    m = line.match(/^\s*(?:kleidung|kleiderordnung|dresscode)\s*:\s*(.+?)\s*$/i);
    if (m) { meta.kleidung = m[1]; continue; }
    if (/^\s*pflicht(?:termin|veranstaltung)?\s*(?::\s*(?:ja|x|1)\s*)?[.!]?\s*$/i.test(line)) { meta.pflicht = true; continue; }
    rest.push(line);
  }
  return { ...meta, text: rest.join('\n').trim() };
}

const STATUS_ORDER = { accepted: 0, tentative: 1, declined: 2, needsAction: 3 };

/** Teilnehmerliste auswerten: Gruppen nach Antwort, Zählung inkl. Gäste */
export function summarizeAttendees(attendees) {
  const groups = { accepted: [], tentative: [], declined: [], needsAction: [] };
  for (const a of attendees) (groups[a.status] || groups.needsAction).push(a);
  for (const k of Object.keys(groups)) groups[k].sort((a, b) => norm(a.name || a.email).localeCompare(norm(b.name || b.email)));
  const guests = groups.accepted.reduce((n, a) => n + (Number(a.guests) || 0), 0);
  return {
    groups,
    yes: groups.accepted.length,
    maybe: groups.tentative.length,
    no: groups.declined.length,
    open: groups.needsAction.length,
    guests,
    total: groups.accepted.length + guests,
  };
}

export function sortAttendees(list) {
  return list.slice().sort((a, b) => (STATUS_ORDER[a.status] ?? 9) - (STATUS_ORDER[b.status] ?? 9));
}

/** Link zur App aus der Terminbeschreibung entfernen (wird separat angezeigt) */
export function stripAppLink(text) {
  return String(text || '')
    .replace(/\n*[—–-]{1,3}\s*\n?Zu-\s*\/?\s*Absage[^\n]*\n?\s*https?:\/\/\S+#\/termin\/\S+/gi, '')
    .replace(/\n*Zu-\s*\/?\s*Absage[^\n]*?:?\s*https?:\/\/\S+#\/termin\/\S+/gi, '')
    .replace(/\n*https?:\/\/\S+#\/termin\/\S+/g, '')
    .trim();
}

export function appLinkBlock(link) {
  return `\n\n—\nZu-/Absage und wer kommt – in der Mitglieder-App:\n${link}`;
}

/* ---------------------------------------------------------- Zeitung */
/**
 * Zeitungen als PDF-Archiv: Bundesbote (E11) und DS-Zeitung der Deutschen Sängerschaft (E38).
 * ordner = Schlüssel in config.js, prefix = Ablage der geladenen PDFs auf dem Gerät (Cache „fb-zeitung“).
 */
export const ZEITUNGEN = {
  bundesbote: { ordner: 'zeitungOrdnerId', name: 'Der Ordner des Bundesboten', prefix: 'zeitung' },
  ds: { ordner: 'dsZeitungOrdnerId', name: 'Der Ordner der DS-Zeitung', prefix: 'ds-zeitung' },
};

/**
 * Fassungen in großer Schrift (E70): Unterordner „Große Schrift/<Stufe>/<Jahr>/<Dateiname wie das Original>“ im Ordner
 * der Zeitung, erzeugt mit tools/ds_grossdruck.py. In der Übersicht erscheinen sie nicht; die Leseansicht bietet sie an.
 */
export const GROSSDRUCK = {
  ordner: 'Große Schrift',
  stufen: [
    { key: 'gross', ordner: 'Größere Schrift', label: 'Größer' },
    { key: 'ganzgross', ordner: 'Ganz große Schrift', label: 'Ganz groß' },
  ],
};
const ordnerKey = (s) => norm(s).replace(/[^a-z]/g, '');
export const istGrossdruckOrdner = (name) => ordnerKey(name) === ordnerKey(GROSSDRUCK.ordner);
/** Stufe einer Datei nach ihrem Ordner („Größere Schrift/2026“ → 'gross'), sonst '' */
export const grossdruckStufe = (path = []) => GROSSDRUCK.stufen.find((s) => (path || []).some((p) => ordnerKey(p) === ordnerKey(s.ordner)))?.key || '';

/** Fassungen den Ausgaben zuordnen (issue.schrift = { gross, ganzgross }): gleiche Ausgabe nach Jahr und Nummer, sonst gleicher Dateiname */
export function grossdruckZuordnen(issues, files, quelle) {
  const key = (i) => (i.year && i.nr ? `${i.year}-${i.nr}-${i.tag || 0}` : `n:${String(i.name).toLowerCase()}`);
  const by = new Map(issues.map((i) => [key(i), i]));
  for (const f of files || []) {
    const stufe = grossdruckStufe(f.path);
    if (!stufe) continue;
    const v = { ...issueFromFile(f), quelle, stufe };
    const issue = by.get(key(v)) || issues.find((i) => String(i.name).toLowerCase() === String(v.name).toLowerCase());
    if (!issue) continue;
    const alt = issue.schrift?.[stufe];
    if (alt && String(alt.modified) >= String(v.modified)) continue; // doppelt abgelegt: die neuere zählt
    issue.schrift = { ...(issue.schrift || {}), [stufe]: v };
  }
  return issues;
}

const JAHR = '((?:19|20)\\d{2})';
const MONATE = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];
const MONAT_RE = /(?:^|[^a-zäöüß])(jan(?:uar)?|feb(?:ruar)?|mär(?:z)?|maerz|apr(?:il)?|mai|jun(?:i)?|jul(?:i)?|aug(?:ust)?|sep(?:t(?:ember)?)?|okt(?:ober)?|nov(?:ember)?|dez(?:ember)?|frühjahr|frühling|fruehjahr|fruehling|sommer|herbst|winter)(?![a-zäöüß])/gi;
const JAHRESZEIT = { frühjahr: 3, frühling: 3, fruehjahr: 3, fruehling: 3, sommer: 6, herbst: 9, winter: 12 };
const monatsNummer = (w) => JAHRESZEIT[w] || (w === 'maerz' ? 3 : MONATE.findIndex((m) => m.toLowerCase().startsWith(w)) + 1);
const gueltig = (y, mo, d) => y >= 1900 && y <= 2099 && mo >= 1 && mo <= 12 && d >= 1 && d <= new Date(Date.UTC(y, mo, 0)).getUTCDate();
const jahr2 = (yy) => (yy <= (new Date().getFullYear() % 100) + 1 ? 2000 + yy : 1900 + yy);

/** Vollständiges Datum im Dateinamen, bei mehreren das letzte: „2025-11-26“, „26.11.2025“, „26.11.25“, „20251126“, „26112025“ */
export function datumAusName(name) {
  const s = String(name || '').replace(/\.pdf$/i, '').replace(/_/g, ' ');
  const found = [];
  const add = (re, ymd) => {
    for (const m of s.matchAll(re)) {
      const [y, mo, d] = ymd(m);
      if (gueltig(y, mo, d)) found.push({ i: m.index, y, mo, d });
    }
  };
  add(new RegExp(`(?:^|\\D)${JAHR}[-. ](\\d{1,2})[-. ](\\d{1,2})(?!\\d)`, 'g'), (m) => [+m[1], +m[2], +m[3]]);
  add(new RegExp(`(?:^|\\D)(\\d{1,2})[-. ](\\d{1,2})[-. ]${JAHR}(?!\\d)`, 'g'), (m) => [+m[3], +m[2], +m[1]]);
  add(/(?:^|\D)(\d{1,2})[-.](\d{1,2})[-.](\d{2})(?!\d)/g, (m) => [jahr2(+m[3]), +m[2], +m[1]]);
  add(new RegExp(`(?:^|\\D)${JAHR}(\\d{2})(\\d{2})(?!\\d)`, 'g'), (m) => [+m[1], +m[2], +m[3]]);
  add(new RegExp(`(?:^|\\D)(\\d{2})(\\d{2})${JAHR}(?!\\d)`, 'g'), (m) => [+m[3], +m[2], +m[1]]);
  return found.sort((a, b) => b.i - a.i)[0] || null;
}

/**
 * Jahr und Nummer einer Ausgabe – allein aus dem Dateinamen (E39), fehlt das Jahr, aus dem Jahresordner (f.path):
 * Datum („… 26.11.2025“, dann zählt auch der Tag), „2026-2 …“, „… 2-2026“, „…_2026_02“, „… 202602“,
 * „Nr. 2“ / „Heft 2“ / „Ausgabe 2“, „März 2026“, „Herbst 2026“.
 * „2025-26“ ist ein Studienjahr („WiSe 2025-26“), keine Nummer. wort = Monat bzw. Jahreszeit für die Anzeige.
 */
export function ausgabeAusName(name, path = []) {
  const s = String(name || '').replace(/\.pdf$/i, '').replace(/_/g, ' ');
  const d = datumAusName(s);
  if (d) return { year: d.y, nr: d.mo, tag: d.d, wort: '' };
  for (const m of s.matchAll(new RegExp(`(?:^|\\D)${JAHR}\\s*[-./ ]\\s*(\\d{1,2})(?!\\d)`, 'g'))) {
    if (+m[2] !== (+m[1] + 1) % 100) return { year: +m[1], nr: +m[2], wort: '' };
  }
  let m = s.match(new RegExp(`(?:^|\\D)${JAHR}(0[1-9]|1[0-2])(?!\\d)`));
  if (m) return { year: +m[1], nr: +m[2], wort: '' };
  m = s.match(new RegExp(`(?:^|\\D)(\\d{1,2})\\s*[-./ ]\\s*${JAHR}(?!\\d)`));
  if (m) return { year: +m[2], nr: +m[1], wort: '' };
  const y = s.match(new RegExp(`(?:^|\\D)${JAHR}(?!\\d)`));
  const fromPath = [...(path || [])].reverse().map((p) => String(p).match(/(?:^|\D)((?:19|20)\d{2})(?!\d)/)?.[1]).find(Boolean);
  const year = y ? +y[1] : fromPath ? +fromPath : null;
  const n = s.match(/(?:^|[^a-zäöüß])(?:nr|no|nummer|ausgabe|heft)\.?\s*(\d{1,4})(?!\d)/i);
  if (n && +n[1] !== year) return { year, nr: +n[1], wort: '' };
  if (y) {
    for (const w of s.matchAll(MONAT_RE)) {
      if (Math.abs(w.index - y.index) > 14) continue;
      const lw = w[1].toLowerCase();
      const nr = monatsNummer(lw);
      return { year, nr, wort: JAHRESZEIT[lw] ? w[1][0].toUpperCase() + w[1].slice(1) : MONATE[nr - 1] };
    }
  }
  return { year, nr: null, wort: '' };
}

/** "2026-2 Bundesbote SoSe 2026.pdf" → Jahr, Nummer, Titel; andere Namen siehe ausgabeAusName() */
export function issueFromFile(f) {
  const base = String(f.name || '').replace(/\.pdf$/i, '');
  const lead = base.match(/^(\d{4})[-_ .](\d{1,2})\s*[-_ ]?\s*(.*)$/);
  const { year, nr, tag = 0, wort } = ausgabeAusName(base, f.path);
  const title = (lead?.[3] || base).replace(/[_]+/g, ' ').trim();
  const zwei = (n) => String(n).padStart(2, '0');
  return {
    id: f.id,
    name: f.name,
    title: f.description?.trim() || title,
    ausgabe: tag ? `${zwei(tag)}.${zwei(nr)}.${year}`
      : year && nr ? (wort ? `${wort} ${year}` : `Ausgabe ${nr}/${year}`) : year ? String(year) : nr ? `Ausgabe ${nr}` : '',
    year,
    nr,
    tag,
    zahlen: (base.match(/\d+/g) || []).map(Number),
    date: f.createdTime || f.modifiedTime || '',
    modified: f.modifiedTime || '',
    size: Number(f.size) || 0,
    thumbnail: f.thumbnailLink || '',
    webViewLink: f.webViewLink || '',
    version: f.md5Checksum || f.modifiedTime || '',
    url: f.url || '',
  };
}

const nachName = new Intl.Collator('de', { numeric: true, sensitivity: 'base' });

/** größere Zahlen im Namen zuerst (Zahl für Zahl von vorn) */
function nachZahlen(a = [], b = []) {
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const d = (b[i] ?? -1) - (a[i] ?? -1);
    if (d) return d;
  }
  return 0;
}

/**
 * Neueste zuerst: Jahr, Nummer bzw. Monat und Tag aus dem Namen; sonst die Zahlen im Namen („… 10“ vor „… 9“),
 * dann der Name selbst. Das Upload-Datum zählt nur bei gleichem Namen (E39).
 */
export function sortIssues(list) {
  return list.slice().sort((a, b) => ((b.year || 0) - (a.year || 0)) || ((b.nr || 0) - (a.nr || 0)) || ((b.tag || 0) - (a.tag || 0))
    || nachZahlen(a.zahlen, b.zahlen) || nachName.compare(String(b.name), String(a.name)) || String(b.date).localeCompare(String(a.date)));
}

/* ---------------------------------------------------------- Liedermappe */
/** Dateien, die die Liedermappe anzeigen kann: PDFs und Bilder, die jeder Browser kennt */
export const SONG_TYPES = ['application/pdf', 'image/jpeg', 'image/png', 'image/webp', 'image/gif'];
export const isSongFile = (f) => SONG_TYPES.includes(f?.mimeType);

/**
 * Lied aus einer Datei der Liedermappe: „012 Gaudeamus igitur.pdf“ → Nummer „12“, Titel „Gaudeamus igitur“.
 * Ebenso „12 - Titel“, „12. Titel“, „Nr. 12 Titel“ und „Titel (Nr. 12)“; ohne Nummer zählt der Titel.
 * Unterordner ergeben die Rubrik („Kommerslieder“, „Volkslieder › Wanderlieder“, siehe f.path).
 */
export function songFromFile(f) {
  const base = String(f.name || '').replace(/\.[a-z0-9]{2,4}$/i, '').replace(/_+/g, ' ').replace(/\s+/g, ' ').trim();
  let nr = '';
  let title = base;
  const lead = base.match(/^(?:nr\.?\s*)?0*(\d{1,4}[a-z]?)(?:\s*[-–—.:)]\s*|\s+)(\S.*)$/i);
  const tail = !lead && base.match(/^(.*?\S)\s*[-–—(,]?\s*nr\.?\s*0*(\d{1,4}[a-z]?)\)?$/i);
  if (lead) [, nr, title] = lead;
  else if (tail) [, title, nr] = tail;
  nr = nr.toLowerCase();
  return {
    id: f.id,
    name: f.name,
    title: title.trim() || base || 'Ohne Titel',
    nr,
    num: nr ? parseInt(nr, 10) : null,
    category: (f.path || []).join(' › '),
    info: String(f.description || '').trim(),
    mimeType: f.mimeType || '',
    kind: String(f.mimeType || '').startsWith('image/') ? 'image' : 'pdf',
    size: Number(f.size) || 0,
    modified: f.modifiedTime || '',
    version: f.md5Checksum || f.modifiedTime || '',
    webViewLink: f.webViewLink || '',
    url: f.url || '',
  };
}

/**
 * Nach Rubriken gliedern? Nur wenn es Rubriken gibt und die Nummern nicht schon durch die ganze
 * Mappe laufen (z. B. wenn jede Rubrik wieder bei 1 anfängt oder es gar keine Nummern gibt).
 */
export function songsGrouped(list) {
  if (!list.some((s) => s.category)) return false;
  const numbered = list.filter((s) => s.nr);
  return !numbered.length || new Set(numbered.map((s) => s.nr)).size < numbered.length;
}

const collator = new Intl.Collator('de', { numeric: true, sensitivity: 'base' });
const byNumber = (a, b) => (a.num == null ? (b.num == null ? 0 : 1) : b.num == null ? -1 : a.num - b.num);

/** Reihenfolge der Liedermappe: nach Nummer (Lieder ohne Nummer danach, nach Titel), ggf. je Rubrik */
export function sortSongs(list) {
  const grouped = songsGrouped(list);
  return list.slice().sort((a, b) => (grouped ? collator.compare(a.category, b.category) : 0)
    || byNumber(a, b) || collator.compare(a.nr, b.nr)
    || (a.nr || b.nr ? 0 : collator.compare(a.category, b.category))
    || collator.compare(a.title, b.title));
}

/* ---------------------------------------------------------- Adressen */
const ADDRESS_FIELDS = [
  { key: 'vorname', names: ['Vorname', 'Rufname', 'First name'] },
  { key: 'nachname', names: ['Nachname', 'Familienname', 'Last name', 'Zuname'] },
  { key: 'name', names: ['Name', 'Vollständiger Name', 'Mitglied'] },
  { key: 'titel', names: ['Titel', 'Akad. Titel', 'Anrede'] },
  { key: 'kneipname', names: ['Kneipname', 'Vulgo', 'v/o', 'Biername', 'Couleurname'] },
  { key: 'status', names: ['Status', 'Mitgliedsstatus', 'Stand'] },
  { key: 'strasse', names: ['Straße', 'Strasse', 'Adresse', 'Anschrift', 'Straße und Hausnummer', 'Straße/Nr.', 'Straße Nr.'] },
  { key: 'hausnummer', names: ['Hausnummer', 'Hausnr', 'Hausnr.', 'Haus-Nr.'] },
  { key: 'plzOrt', names: ['PLZ Ort', 'PLZ/Ort', 'PLZ und Ort', 'PLZ, Ort'] },
  { key: 'plz', names: ['PLZ', 'Postleitzahl'] },
  { key: 'ort', names: ['Ort', 'Wohnort', 'Stadt'] },
  { key: 'land', names: ['Land', 'Staat'] },
  { key: 'telefon', names: ['Telefon', 'Tel', 'Tel.', 'Festnetz', 'Telefon privat'] },
  { key: 'mobil', names: ['Mobil', 'Handy', 'Mobiltelefon', 'Mobilnummer'] },
  { key: 'email', names: ['E-Mail', 'Email', 'Mail', 'E-Mail-Adresse'] },
  { key: 'geburtstag', names: ['Geburtstag', 'Geburtsdatum', 'Geb.', 'Geboren'] },
  { key: 'rezeption', names: ['Rezeption', 'Aufnahme', 'Eintritt', 'Rezipiert'] },
  { key: 'beruf', names: ['Beruf', 'Studium', 'Studium/Beruf', 'Tätigkeit'] },
];

const keyOf = (s) => norm(s).replace(/[^a-z0-9]/g, '');

function mapHeader(header) {
  const map = {};
  const used = new Set();
  for (const f of ADDRESS_FIELDS) {
    const wanted = f.names.map(keyOf);
    const idx = header.findIndex((h, i) => !used.has(i) && wanted.includes(keyOf(h)));
    if (idx >= 0) { map[f.key] = idx; used.add(idx); }
  }
  return { map, used };
}

/** Kopfzeile finden: die erste der ersten zehn Zeilen mit mindestens zwei bekannten Spaltennamen (sonst Zeile 1) */
function findHeaderRow(rows) {
  for (let i = 0; i < Math.min(rows.length, 10); i++) {
    const header = (rows[i] || []).map((h) => String(h ?? '').trim());
    if (Object.keys(mapHeader(header).map).length >= 2) return i;
  }
  return 0;
}

/**
 * Welches Tabellenblatt ist das Adressverzeichnis? config.adressenBlatt (falls eingetragen),
 * sonst „Adressen“, sonst das erste Blatt. Ein eingetragenes, aber fehlendes Blatt ist ein Fehler –
 * die App zeigt dann lieber nichts als womöglich ein falsches Blatt.
 */
export function addressTab(meta) {
  const tabs = (meta.sheets || []).map((s) => s.properties.title);
  const wanted = String(config.adressenBlatt || '').trim();
  if (wanted) {
    if (!tabs.includes(wanted)) throw Object.assign(new Error(`Tabellenblatt „${wanted}“ gibt es im Adressverzeichnis nicht (vorhanden: ${tabs.join(', ')})`), { code: 'not_configured' });
    return wanted;
  }
  return tabs.includes(SHEETS.addresses) ? SHEETS.addresses : tabs[0];
}

/** Spaltennamen, die auf vertrauliche Inhalte hindeuten (Hinweis in der Einrichtung) */
const SENSITIVE = /iban|\bbic\b|bank|konto|beitrag|zahlung|lastschrift|sepa|mandat|schulden|mahnung|passwort|kennwort|steuer|versicherung|gesundheit|krank|religion|konfession|austritt|ausschluss|bemerkung|notiz|\bintern(e|es|er)?\b|vertraulich/;

/** Freie Tabellenstruktur auf bekannte Felder abbilden; Unbekanntes landet in extras */
/** Nur akademische Titel („Dr.“, „Prof. Dr.“); eine Anrede wie „Herr“ oder „Frau“ fällt weg */
export function akadTitel(v) {
  return String(v || '').replace(/(^|\s)(herrn?|frau|hr\.|fr\.)(?=\s|$)/gi, ' ').replace(/\s+/g, ' ').trim();
}

export function addressesFromRows(rows) {
  const headerRow = findHeaderRow(rows);
  const header = (rows[headerRow] || []).map((h) => String(h ?? '').trim());
  const { map, used } = mapHeader(header);
  const items = [];
  rows.slice(headerRow + 1).forEach((r, i) => {
    const get = (k) => (map[k] >= 0 ? String(r[map[k]] ?? '').trim() : '');
    if (!r.some((v) => String(v ?? '').trim())) return;
    let vorname = get('vorname');
    let nachname = get('nachname');
    let name = get('name');
    // Nur „Name“ ohne Vor-/Nachname: „Müller, Hans“ oder „Hans Müller“
    if (!vorname && !nachname && name) {
      const comma = name.match(/^([^,]+),\s*(.+)$/);
      if (comma) {
        nachname = comma[1].trim();
        vorname = comma[2].trim();
        name = `${vorname} ${nachname}`;
      } else {
        const parts = name.split(/\s+/);
        nachname = parts.pop();
        vorname = parts.join(' ');
      }
    }
    // „Name“ neben „Vorname“ ohne „Nachname“ meint den Nachnamen (Spalten „Name | Vorname“)
    if (vorname && name && !nachname) {
      if (norm(name).startsWith(`${norm(vorname)} `)) nachname = name.slice(vorname.length).trim();
      else { nachname = name; name = ''; }
    }
    const titel = akadTitel(get('titel'));
    if (!name) name = [titel, vorname, nachname].filter(Boolean).join(' ');
    let plz = get('plz');
    let ort = get('ort');
    const plzOrt = get('plzOrt').match(/^(?:D-)?(\d{4,5})\s+(.+)$/i);
    if (plzOrt && !plz && !ort) {
      plz = plzOrt[1];
      ort = plzOrt[2].trim();
    } else if (!ort && get('plzOrt')) {
      ort = get('plzOrt');
    }
    const strasse = [get('strasse'), get('hausnummer')].filter(Boolean).join(' ');
    const bday = parseFlexibleDate(map.geburtstag >= 0 ? r[map.geburtstag] : '');
    const extras = [];
    header.forEach((h, idx) => {
      if (used.has(idx) || !h) return;
      const v = String(r[idx] ?? '').trim();
      if (v) extras.push({ label: h, value: v });
    });
    items.push({
      id: `r${headerRow + i + 2}`,
      name,
      vorname,
      nachname,
      titel,
      kneipname: get('kneipname'),
      status: get('status'),
      strasse,
      plz,
      ort,
      land: get('land'),
      telefon: get('telefon'),
      mobil: get('mobil'),
      email: get('email').toLowerCase(),
      geburtstag: bday ? isoDate(bday) : '',
      geburtstagText: map.geburtstag >= 0 ? String(r[map.geburtstag] ?? '') : '',
      rezeption: get('rezeption'),
      beruf: get('beruf'),
      extras,
    });
  });
  items.sort((a, b) => norm(a.nachname || a.name).localeCompare(norm(b.nachname || b.name)) || norm(a.vorname).localeCompare(norm(b.vorname)));
  // für die Prüfung in der Einrichtung: welche Spalten erkannt wurden und was zusätzlich angezeigt wird
  const mapped = Object.entries(map).sort((a, b) => a[1] - b[1]).map(([key, idx]) => ({ key, label: header[idx] }));
  const unmapped = header.filter((h, idx) => h && !used.has(idx));
  return {
    items, header, headerRow, mapped, unmapped,
    sensitive: unmapped.filter((h) => SENSITIVE.test(norm(h))),
    hasBirthdays: map.geburtstag >= 0, hasStatus: map.status >= 0,
    hasName: map.name >= 0 || map.nachname >= 0 || map.vorname >= 0,
  };
}

/* ---------------------------------------------------------- Forum */
/* ================================================================ Anhänge (E56): Dokumente an News und Forumsbeiträgen */

export const ANHANG_MAX = 5; // je Beitrag
export const ANHANG_MAX_MB = 15; // je Datei
/** Erlaubte Dateitypen (MIME → Kurzname): Dokumente und Bilder, nichts Ausführbares */
export const ANHANG_TYPEN = {
  'application/pdf': 'PDF',
  'image/jpeg': 'Bild', 'image/png': 'Bild', 'image/webp': 'Bild', 'image/gif': 'Bild', 'image/heic': 'Bild',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'Word', 'application/msword': 'Word',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'Excel', 'application/vnd.ms-excel': 'Excel',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'PowerPoint', 'application/vnd.ms-powerpoint': 'PowerPoint',
  'application/vnd.oasis.opendocument.text': 'Text', 'application/vnd.oasis.opendocument.spreadsheet': 'Tabelle', 'application/vnd.oasis.opendocument.presentation': 'Präsentation',
  'text/plain': 'Text', 'text/csv': 'Tabelle',
};
/** Dateiendung → MIME, falls der Browser keinen Typ liefert (z. B. Android bei .docx) */
const ANHANG_ENDUNGEN = {
  pdf: 'application/pdf', jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', gif: 'image/gif', heic: 'image/heic',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', doc: 'application/msword',
  xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', xls: 'application/vnd.ms-excel',
  pptx: 'application/vnd.openxmlformats-officedocument.presentationml.presentation', ppt: 'application/vnd.ms-powerpoint',
  odt: 'application/vnd.oasis.opendocument.text', ods: 'application/vnd.oasis.opendocument.spreadsheet', odp: 'application/vnd.oasis.opendocument.presentation',
  txt: 'text/plain', csv: 'text/csv',
};
export const ANHANG_ACCEPT = Object.keys(ANHANG_ENDUNGEN).map((e) => `.${e}`).join(',');

/** MIME einer Datei zum Anhängen: aus dem Typ des Browsers, sonst aus der Endung; '' = nicht erlaubt */
export function anhangMime(file) {
  const typ = String(file?.type || '').toLowerCase().split(';')[0].trim();
  if (ANHANG_TYPEN[typ]) return typ;
  const endung = String(file?.name || '').toLowerCase().match(/\.([a-z0-9]{2,5})$/)?.[1] || '';
  return (!typ || typ === 'application/octet-stream') && ANHANG_ENDUNGEN[endung] ? ANHANG_ENDUNGEN[endung] : '';
}

/** Datei fürs Anhängen prüfen (Anzahl, Typ, Größe) – liefert den MIME-Typ oder wirft eine verständliche Meldung */
export function anhangPruefen(file, vorhandene = 0) {
  if (vorhandene >= ANHANG_MAX) throw new Error(`Höchstens ${ANHANG_MAX} Anhänge je Beitrag.`);
  const mime = anhangMime(file);
  if (!mime) throw new Error(`„${file?.name || 'Datei'}“ geht nicht – erlaubt sind PDF, Bilder und Office-Dokumente (Word, Excel, PowerPoint, OpenDocument, Text).`);
  if (!(file.size > 0)) throw new Error(`„${file.name}“ ist leer.`);
  if (file.size > ANHANG_MAX_MB * 1024 * 1024) throw new Error(`„${file.name}“ ist zu groß (höchstens ${ANHANG_MAX_MB} MB).`);
  return mime;
}

/** Anhänge aus gespeicherten Daten: nur vollständige Einträge { id, name, mime, groesse }, höchstens ANHANG_MAX */
export function anhaengeAus(list) {
  return (Array.isArray(list) ? list : [])
    .filter((a) => a && typeof a === 'object' && /^[-\w]{4,}$/.test(String(a.id || '')) && String(a.name || '').trim())
    .slice(0, ANHANG_MAX)
    .map((a) => ({ id: String(a.id), name: String(a.name).trim().slice(0, 100), mime: String(a.mime || ''), groesse: Number(a.groesse) > 0 ? Number(a.groesse) : 0 }));
}

export const anhangArt = (mime) => ANHANG_TYPEN[mime] || 'Datei';
/** Zeigt die App selbst an (Leseansicht): PDF und gängige Bilder */
export const anhangLesbar = (mime) => mime === 'application/pdf' || /^image\/(jpeg|png|webp|gif)$/.test(String(mime || ''));

export function groesseText(bytes) {
  const n = Number(bytes) || 0;
  if (n >= 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1).replace('.', ',')} MB`;
  if (n >= 1024) return `${Math.round(n / 1024)} KB`;
  return n ? `${n} B` : '';
}

export function buildForum(threadRows, postRows) {
  const posts = postRows
    .filter((p) => p.id && p.themaId && !truthy(p.geloescht))
    .map((p) => ({
      id: String(p.id),
      threadId: String(p.themaId),
      authorEmail: String(p.autorEmail || '').toLowerCase(),
      authorName: String(p.autorName || ''),
      created: String(p.erstellt || ''),
      text: String(p.text || ''),
      edited: String(p.bearbeitet || ''),
      anhaenge: anhaengeAus(p.anhaenge),
      _row: p._row,
    }))
    .sort((a, b) => a.created.localeCompare(b.created));
  const byThread = new Map();
  for (const p of posts) {
    if (!byThread.has(p.threadId)) byThread.set(p.threadId, []);
    byThread.get(p.threadId).push(p);
  }
  const threads = threadRows
    .filter((t) => t.id && !truthy(t.geloescht))
    .map((t) => {
      const ps = byThread.get(String(t.id)) || [];
      const last = ps[ps.length - 1];
      return {
        id: String(t.id),
        category: String(t.kategorie || 'Allgemeines'),
        title: String(t.titel || '(ohne Titel)'),
        authorEmail: String(t.autorEmail || '').toLowerCase(),
        authorName: String(t.autorName || ''),
        created: String(t.erstellt || ''),
        pinned: truthy(t.angeheftet),
        closed: truthy(t.geschlossen),
        replies: Math.max(0, ps.length - 1),
        postCount: ps.length,
        lastActivity: last?.created || String(t.erstellt || ''),
        lastAuthor: last?.authorName || '',
        firstText: ps[0]?.text || '',
        _row: t._row,
      };
    })
    .sort((a, b) => (b.pinned - a.pinned) || b.lastActivity.localeCompare(a.lastActivity));
  return { threads, posts };
}

/* ---------------------------------------------------------- News */
export function newsFromRows(rows) {
  const items = rows
    .filter((r) => r.titel && !truthy(r.geloescht))
    .map((r) => ({
      // ohne eigene ID: Zeilennummer (die Redaktion muss die Spalte nicht ausfüllen)
      id: String(r.id || `zeile-${r._row}`),
      // Google liefert Datumszellen je nach Tabelle als „16.10.2026“ – einheitlich als ISO-Text speichern
      date: (() => { const d = parseFlexibleDate(r.datum); return d ? isoLocal(d) : String(r.datum || ''); })(),
      title: String(r.titel),
      text: String(r.text || ''),
      image: String(r.bild || ''),
      category: String(r.kategorie || ''),
      pinned: truthy(r.angeheftet),
      authorEmail: String(r.autorEmail || '').toLowerCase(),
      authorName: String(r.autorName || ''),
      _row: r._row,
      source: 'sheet',
    }));
  return sortNews(items);
}

/** Angeheftete zuerst, sonst neueste zuerst */
export function sortNews(list) {
  return list.slice().sort((a, b) => (b.pinned - a.pinned) || String(b.date).localeCompare(String(a.date)));
}

export function eventCategories() {
  return (config.terminKategorien || []).map((c) => c.name);
}
