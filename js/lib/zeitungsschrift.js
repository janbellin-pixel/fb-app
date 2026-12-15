// Schriftgröße der Zeitung in der Leseansicht (E70): Original oder eine neu gesetzte Fassung in großer Schrift.
// Die Wahl gilt je Gerät für alle Ausgaben (localStorage); ohne eigene Wahl öffnet immer das Original –
// auch wenn die Schrift der App groß gestellt ist.
import { local } from './store.js';
import { GROSSDRUCK } from '../backend/common.js';

const KEY = 'fb.zeitung.schrift';
export const ORIGINAL = 'normal';
const STUFEN = [ORIGINAL, ...GROSSDRUCK.stufen.map((s) => s.key)];

/** Gewählte Stufe: 'normal' (Original), 'gross' oder 'ganzgross' */
export function gewaehlt() {
  const s = local.get(KEY, '');
  return STUFEN.includes(s) ? s : ORIGINAL;
}

export function waehle(stufe) {
  if (STUFEN.includes(stufe)) local.set(KEY, stufe);
}

/** Stufen, die es für diese Ausgabe gibt – das Original zuerst */
export function stufenVon(issue) {
  return [{ key: ORIGINAL, label: 'Original' }, ...GROSSDRUCK.stufen.filter((s) => issue?.schrift?.[s.key]).map((s) => ({ key: s.key, label: s.label }))];
}

/** Stufe, in der die Ausgabe geöffnet wird: die gewählte, sonst die nächstkleinere vorhandene */
export function stufeFuer(issue, wunsch = gewaehlt()) {
  for (let i = STUFEN.indexOf(wunsch); i > 0; i--) if (issue?.schrift?.[STUFEN[i]]) return STUFEN[i];
  return ORIGINAL;
}

/** Datei der Ausgabe in der passenden Stufe (das Original, wenn es keine Fassung gibt) */
export function fassung(issue, wunsch = gewaehlt()) {
  const s = stufeFuer(issue, wunsch);
  return s === ORIGINAL ? issue : issue.schrift[s];
}
