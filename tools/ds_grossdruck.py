#!/usr/bin/env python3
"""DS-Zeitung in großer Schrift (E70): aus jeder Ausgabe zwei Lesefassungen setzen – „Größere Schrift“ und
„Ganz große Schrift“ –, immer nach demselben Schema. Die App zeigt sie in der Leseansicht zur Auswahl; in der
Übersicht erscheinen sie nicht, weil sie im Unterordner „Große Schrift“ liegen.

Aufruf (lokal, für Verantwortliche; ändert nichts an den Originalen):

  python tools/ds_grossdruck.py alle                       alle Ausgaben im Ordner der DS-Zeitung, denen die Fassungen fehlen
  python tools/ds_grossdruck.py alle --neu                 alle neu setzen (z. B. nach einer Änderung an diesem Werkzeug)
  python tools/ds_grossdruck.py datei <Ausgabe.pdf> --aus <Ordner> [--boegen <Ordner>]   eine Ausgabe zum Ansehen

Der Ordner der DS-Zeitung (Google Drive für den Desktop) steht in tools/ds_grossdruck.lokal.json:
  { "ordner": "H:/Geteilte Ablagen/…/DS-Zeitung" }
Ablage: <Ordner>/Große Schrift/<Stufe>/<Jahr>/<Dateiname der Ausgabe>.pdf – gleicher Dateiname wie das Original.

Das Schema (ausführlich in docs/ENTWICKLUNG.md, Abschnitt „DS-Zeitung in großer Schrift“):
  1. Titelseite und Rückseite bleiben das Original; auf dem Titel werden nur die Seitenzahlen angepasst.
  2. Seite 2 ist ein eigenes Inhaltsverzeichnis; jeder Artikel (Überschrift in Bodoni) beginnt auf einer neuen Seite.
  3. Der Text wird einspaltig neu gesetzt: Fließtext 10 pt → 14 pt bzw. 20 pt, alles andere im selben Verhältnis
     (Tabelle STUFEN). Schriften wie im Original: Gill Sans, Überschriften Bodoni kursiv; Reiter, Signet, Fußzeile.
  4. Lesefolge: Überschriften und Zeilen über die ganze Breite trennen Bänder; darin die Spalten von links nach rechts.
  5. Bilder: Breite × 2,5 bzw. × 3, höchstens Satzbreite; Bildunterschriften bleiben beim Bild.
  6. Tabellen (Zeilen mit Tabulatoren) und Vordrucke (Gitter aus Linien) werden als Tabellen neu gesetzt.
  7. Fremdinhalte (Anzeigen, Faksimiles, Folien, Formulare Dritter – alles in fremden Schriften) bleiben Bilder
     und kommen auf Satzbreite; das Impressum (8 pt) steht am Ende.
  8. Am Schluss prüft das Werkzeug Wort für Wort, dass nichts fehlt oder doppelt ist.

Braucht: pypdfium2, pypdf, reportlab, Pillow und die Schriften Gill Sans MT und Bodoni MT (mit Microsoft Office
installiert; Ordner über --schriften).
"""
import argparse
import collections
import ctypes
import io
import json
import os
import re
import sys
import tempfile
from html import escape, unescape
from pathlib import Path

try:
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    from PIL import Image as PilImage, ImageChops, ImageDraw, ImageFont
    from pypdf import PdfReader, PdfWriter
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, Image, KeepTogether, PageBreak,
                                    PageTemplate, Paragraph, Spacer, Table, TableStyle)
except ImportError as e:  # pragma: no cover
    sys.exit(f'Es fehlt ein Paket ({e.name}): pip install pypdfium2 pypdf reportlab pillow')

ORDNER = 'Große Schrift'
# Die Regel: Maße je Stufe in pt (Original: Fließtext 10, klein 8, Überschrift 32, Unterzeile 18)
STUFEN = {
    'gross': dict(ordner='Größere Schrift', titel='Ausgabe in größerer Schrift', body=14, lead=19.5, h1=29, h1lead=33,
                  h2=18.5, h2lead=22.5, small=11.5, smalllead=15, cap=12, tab=13.5, fuss=9.5, reiter=14, logo=70,
                  rand=50, oben=76, unten=58, bild_max=0.6, bildfaktor=2.5, toc=13.5, form=12.5),
    'ganzgross': dict(ordner='Ganz große Schrift', titel='Ausgabe in ganz großer Schrift', body=20, lead=27, h1=35,
                      h1lead=40, h2=23, h2lead=28, small=15, smalllead=19.5, cap=16, tab=17.5, fuss=11, reiter=15,
                      logo=80, rand=42, oben=78, unten=60, bild_max=0.66, bildfaktor=3.0, toc=15, form=16),
}
SCHRIFTEN = {'Gill': 'GIL_____.TTF', 'Gill-B': 'GILB____.TTF', 'Gill-I': 'GILI____.TTF', 'Gill-BI': 'GILBI___.TTF',
             'Bodoni-I': 'BOD_I.TTF'}
HAUS = ('GillSans', 'Bodoni')  # Schriften der Zeitung; alles andere gilt als Fremdinhalt
DUNKEL = ('#231f20', '#000000', '#000001', '#020202', '')
TEXT = colors.HexColor('#231f20')
GRAU = colors.HexColor('#808285')
HELLGRAU = colors.HexColor('#e3e4e5')
MARKE = re.compile(r'^(•|–|-|\d{1,2}\.|\d{1,2}\)|[a-z]\.|[a-z]\)|\*\)|§\s?\d+[a-z]?)(?=\s)')
HINWEIS = re.compile(r'^\(((?:oben|unten|links|rechts|mitte|Mitte)(?:\s+(?:oben|unten|links|rechts|mitte))*)\)\s*')
INF = float('inf')

# ====================================================================== kleine Helfer


def ist_fett(f):
    return 'Bold' in f or 'Black' in f or 'Heavy' in f


def ist_kursiv(f):
    return 'Italic' in f or 'Ita' in f or 'Oblique' in f


def ohne_tags(h):
    return re.sub(r'<[^>]+>', '', h)


def seg_text(s):
    return ''.join(r['t'] for r in s['runs']).strip()


def ztext(z):
    return ' '.join(t for t in (seg_text(s) for s in z['segs']) if t)


def anteil(z, pruef):
    n = sum(len(r['t'].strip()) for s in z['segs'] for r in s['runs'])
    k = sum(len(r['t'].strip()) for s in z['segs'] for r in s['runs'] if pruef(r['font']))
    return k / n if n else 0


def weiss(z):
    return all(r['color'] == '#ffffff' for s in z['segs'] for r in s['runs'] if r['t'].strip())


def art(z):
    """Rolle einer Zeile nach Schrift und Größe"""
    f, g = z['font'], z['size']
    if f.startswith('Bodoni') and g >= 26:
        return 'h1'
    if f.startswith('Bodoni') and g >= 13:
        return 'bod'
    if g >= 15 and weiss(z):
        return 'rub'  # Rubrik im grauen Kasten („Neues aus den Bünden“)
    if g >= 13:
        return 'gh'
    if g <= 8.6:
        return 'klein'
    return 'p'


def abstand(a, b):
    """Abstand zweier Kästen (x0, oben, x1, unten); 0 bei Überlappung"""
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    return max(dx, dy) if not (dx and dy) else (dx * dx + dy * dy) ** 0.5


def umfassen(kaesten):
    return (min(k[0] for k in kaesten), min(k[1] for k in kaesten), max(k[2] for k in kaesten), max(k[3] for k in kaesten))


def innen(z, box, rand=2):
    mx, my = (z['x0'] + z['x1']) / 2, (z['top'] + z['bot']) / 2
    return box[0] - rand <= mx <= box[2] + rand and box[1] - rand <= my <= box[3] + rand


def zbox(z):
    return (z['x0'], z['top'], z['x1'], z['bot'])


def gruppen(n, verbunden):
    """Zusammenhängende Gruppen der Indizes 0..n-1 (verbunden(i, j) → bool)"""
    eltern = list(range(n))

    def wurzel(i):
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if wurzel(i) != wurzel(j) and verbunden(i, j):
                eltern[wurzel(j)] = wurzel(i)
    out = collections.defaultdict(list)
    for i in range(n):
        out[wurzel(i)].append(i)
    return list(out.values())


def haufen(werte, tol):
    """sortierte Werte zu Stellen zusammenfassen (Abstand ≤ tol)"""
    out = []
    for w in sorted(werte):
        if out and w - out[-1][-1] <= tol:
            out[-1].append(w)
        else:
            out.append([w])
    return [sum(h) / len(h) for h in out]


# ====================================================================== Auslesen


def _schrift(rtp, i):
    buf = ctypes.create_string_buffer(256)
    flags = ctypes.c_int(0)
    n = raw.FPDFText_GetFontInfo(rtp, i, buf, 256, ctypes.byref(flags))
    return (buf.raw[:max(0, n - 1)].decode('latin-1') if n else '').split('+')[-1]


def _farbe(rtp, i):
    r, g, b, a = (ctypes.c_uint() for _ in range(4))
    ok = raw.FPDFText_GetFillColor(rtp, i, ctypes.byref(r), ctypes.byref(g), ctypes.byref(b), ctypes.byref(a))
    return '#%02x%02x%02x' % (r.value, g.value, b.value) if ok else ''


def _zeile(chars):
    """Zeichen einer Zeile → Zeile mit Abschnitten (getrennt durch Lücken > 7 pt, also Tabulatoren) und Läufen je Schrift"""
    echte = [c for c in chars if not c[8] and c[0].strip()]
    if not echte:
        return None
    segs, vorher = [], None
    for c in chars:
        ch, l, top, r, bot, g, font, farbe, gen = c[:9]
        if gen:
            if segs and segs[-1]['runs']:
                segs[-1]['runs'][-1]['t'] += ch
            continue
        if vorher is None or l - vorher[3] > 7.0:
            segs.append({'x0': None, 'x1': None, 'runs': []})
        s = segs[-1]
        if ch.strip():
            s['x0'] = l if s['x0'] is None else min(s['x0'], l)
            s['x1'] = r if s['x1'] is None else max(s['x1'], r)
        runs = s['runs']
        if runs and (runs[-1]['font'], runs[-1]['size'], runs[-1]['color']) == (font, g, farbe):
            runs[-1]['t'] += ch
        else:
            runs.append({'t': ch, 'font': font, 'size': g, 'color': farbe})
        vorher = c
    segs = [s for s in segs if s['x0'] is not None]
    zahl = collections.Counter((c[6], c[5]) for c in echte)
    (font, size), _ = zahl.most_common(1)[0]
    return {'x0': min(s['x0'] for s in segs), 'x1': max(s['x1'] for s in segs), 'top': min(c[2] for c in echte),
            'bot': max(c[4] for c in echte), 'font': font, 'size': size, 'segs': segs}


def seite_lesen(page):
    """Zeilen einer Seite mit Lage, Schrift und Abschnitten"""
    h = page.get_height()
    tp = page.get_textpage()
    rtp = tp.raw
    roh, akt = [], None
    for i in range(tp.count_chars()):
        code = raw.FPDFText_GetUnicode(rtp, i)
        ch = chr(code) if code else ''
        gen = raw.FPDFText_IsGenerated(rtp, i) == 1
        if ch in '\r\n':
            if ch == '\n' and akt:
                roh.append(akt)
                akt = None
            continue
        if not ch:
            continue
        l, b, r, t = tp.get_charbox(i)
        m = raw.FS_MATRIX()
        raw.FPDFText_GetMatrix(rtp, i, ctypes.byref(m))
        g = round(raw.FPDFText_GetFontSize(rtp, i) * (m.c * m.c + m.d * m.d) ** 0.5, 1)
        font = '' if gen else _schrift(rtp, i)
        farbe = '' if gen else _farbe(rtp, i)
        # neue Zeile, wenn die Grundlinie springt (pdfium setzt nicht immer einen Umbruch)
        if akt and not gen:
            letzte = next((c for c in reversed(akt) if not c[8]), None)
            if letzte and abs((h - t) - letzte[2]) > max(3.0, 0.6 * g) and abs((h - b) - letzte[4]) > max(3.0, 0.6 * g):
                roh.append(akt)
                akt = None
        if akt is None:
            akt = []
        lose = raw.FS_RECTF()
        raw.FPDFText_GetLooseCharBox(rtp, i, ctypes.byref(lose))
        # fehlendes Leerzeichen bei sichtbarer Lücke ergänzen (nach den Laufweiten der Schrift)
        if not gen and akt and ch.strip():
            v = akt[-1]
            if v[0].strip() and not v[8] and v[0] != '\x02' and lose.left - v[10] > 0.15 * g and abs((h - b) - v[4]) < g:
                akt.append((' ', v[3], v[2], l, v[4], g, v[6], v[7], True, v[10], lose.left))
        akt.append((ch, l, h - t, r, h - b, g, font, farbe, gen, lose.left, lose.right))
    if akt:
        roh.append(akt)
    return [z for z in (_zeile(c) for c in roh) if z]


def objekte_lesen(page, hoehe):
    """Bilder, Pfade (Linien, Flächen) und eingebettete Formen der obersten Ebene mit ihrem Kasten"""
    bilder, pfade, formen = [], [], []
    for o in page.get_objects(max_depth=1):
        try:
            l, b, r, t = o.get_bounds()
        except Exception:
            continue
        box = (l, hoehe - t, r, hoehe - b)
        if o.type == raw.FPDF_PAGEOBJ_IMAGE:
            bilder.append({'box': box})
        elif o.type == raw.FPDF_PAGEOBJ_FORM:
            formen.append({'box': box})
        elif o.type == raw.FPDF_PAGEOBJ_PATH:
            R, G, B, A = (ctypes.c_uint() for _ in range(4))
            raw.FPDFPageObj_GetFillColor(o.raw, R, G, B, A)
            fuell, strich = ctypes.c_int(), ctypes.c_int()
            raw.FPDFPath_GetDrawMode(o.raw, fuell, strich)
            pfade.append({'box': box, 'fill': (R.value, G.value, B.value) if fuell.value else None, 'strich': bool(strich.value)})
    return bilder, pfade, formen


# ====================================================================== Text → HTML für reportlab


def _esc(t):
    t = t.replace('\u2011', '-').replace('\t', ' ').replace('\u00ad', '')
    return escape(''.join(c for c in t if c == '\x02' or ord(c) >= 32), quote=False)


def lauf_html(z, basis_kursiv=False, segs=None):
    """Läufe einer Zeile als HTML (<b>, <i>, <super>, Farbe); in kursiven Absätzen wird Aufrechtes markiert"""
    teile = []
    for s in (z['segs'] if segs is None else segs):
        st = []
        for r in s['runs']:
            t = r['t']
            h = _esc(t)
            if not t.strip():
                st.append(h)
                continue
            if r['size'] and r['size'] < 0.72 * z['size'] and re.fullmatch(r'[\d*)]+', t.strip()):
                st.append(f'<super>{h.strip()}</super>')
                continue
            f = r['font']
            if ist_fett(f):
                h = f'<b>{h}</b>'
            k = ist_kursiv(f)
            if k and not basis_kursiv:
                h = f'<i>{h}</i>'
            elif basis_kursiv and not k:
                h = f'<font name="Gill">{h}</font>'
            if r['color'] not in DUNKEL and r['color'] != '#ffffff':
                h = f'<font color="{r["color"]}">{h}</font>'
            st.append(h)
        teile.append(''.join(st).strip())
    return ' '.join(t for t in teile if t).replace('</b><b>', '').replace('</i><i>', '')


def verbinden(a, b):
    """Zeilen eines Absatzes zusammenfügen: Trennstrich am Zeilenende (\\x02) entfällt, außer vor Großbuchstaben,
    Ziffern und in Web- und Mailadressen"""
    if not a:
        return b
    a = re.sub(r'\x02\s+((?:</[^>]+>)*)$', '\x02\\1', a.rstrip())
    ra, rb = ohne_tags(a), ohne_tags(b)
    if ra.endswith('\x02'):
        i = a.rfind('\x02')
        wort = ra.split()[-1] if ra.split() else ''
        if rb[:1].isupper() or rb[:1].isdigit() or 'www.' in wort or 'http' in wort or '@' in wort:
            return a[:i] + '-' + a[i + 1:] + b
        return a[:i] + a[i + 1:] + b
    if ra.endswith('@') or ra.endswith('/'):
        return a + b
    if ra.endswith('-') and rb[:1].isalpha() and not re.match(r'(und|oder|bzw|sowie)\b', rb):
        return a + b
    return a + ' ' + b


def fertig(h):
    return re.sub(r' {2,}', ' ', h.replace('\x02', '')).strip()


def zusammen(texte):
    """mehrere Zeilen (reiner Text) zu einem Text, Trennstriche am Zeilenende aufgelöst"""
    out = ''
    for t in texte:
        out = verbinden(out, t)
    return fertig(out)


def woerter(text):
    return [w.lower() for w in re.findall(r'[A-Za-zÄÖÜäöüß]{3,}', text.replace('\x02', '').replace('\u00ad', ''))]


# ====================================================================== Seite zerlegen


class Ausgabe:
    """Eine Ausgabe: Seiten lesen, zerlegen und in Lesefolge bringen"""

    def __init__(self, pfad, tmp):
        self.pfad = str(pfad)
        self.doc = pdfium.PdfDocument(self.pfad)
        self.tmp = tmp
        self.n = len(self.doc)
        self.W, self.H = self.doc[0].get_width(), self.doc[0].get_height()
        self.fuss = ''
        self.logo = None
        self.bildnr = 0
        self._gross = (None, None)
        self.soll = []  # Texte in Lesefolge für die Wortprüfung
        self.titel = self.titelseite()
        self.strom, self.impressum = [], []
        for pn in range(1, self.n - 1):
            self.strom += self.seite(pn)

    # ---------------------------------------------------------- Bilder ausschneiden
    def ausschnitt(self, pn, box, fmt='jpg', beschneiden=False, dpi=300):
        if self._gross[0] != (pn, dpi):
            self._gross = ((pn, dpi), self.doc[pn].render(scale=dpi / 72).to_pil().convert('RGB'))
        img = self._gross[1]
        k = dpi / 72
        b = (max(0, round(box[0] * k)), max(0, round(box[1] * k)), min(img.width, round(box[2] * k)), min(img.height, round(box[3] * k)))
        teil = img.crop(b)
        if beschneiden:  # weiße Ränder weg
            diff = ImageChops.difference(teil, PilImage.new('RGB', teil.size, (255, 255, 255))).convert('L').point(lambda p: 255 if p > 18 else 0)
            bb = diff.getbbox()
            if bb:
                teil = teil.crop((max(0, bb[0] - 8), max(0, bb[1] - 8), min(teil.width, bb[2] + 8), min(teil.height, bb[3] + 8)))
        self.bildnr += 1
        pfad = os.path.join(self.tmp, f'bild_{self.bildnr:03d}.{fmt}')
        if fmt == 'jpg':
            teil.save(pfad, quality=86, optimize=True, progressive=True)
        else:
            teil.save(pfad, optimize=True)
        return {'pfad': pfad, 'b': teil.width, 'h': teil.height, 'pt': teil.width / k}

    # ---------------------------------------------------------- Titelseite
    def titelseite(self):
        """Inhaltskasten des Titels: Einträge (Titel, Seite) und die Zeilen mit „S. …“; dazu der Jahrgang"""
        zs = seite_lesen(self.doc[0])
        jahrgang = next((ztext(z) for z in zs if 'Jahrgang' in ztext(z)), '')
        marken = [z for z in zs if z['size'] >= 9 and re.match(r'^(ab\s+)?S\.\s*\d', ztext(z))]
        eintraege = []
        if marken:
            oben = min(z['top'] for z in marken) - 60
            spalten = haufen([z['x0'] for z in marken], 40)
            for sx in spalten:
                titel = []
                for z in sorted((z for z in zs if abs(z['x0'] - sx) <= 40 and z['top'] > oben and z['size'] < 16), key=lambda z: z['top']):
                    t = ztext(z)
                    if z in marken:
                        eintraege.append({'titel': ' '.join(titel), 'seite': int(re.search(r'\d+', t).group()), 'z': z})
                        titel = []
                    else:
                        titel.append(t)
        return {'jahrgang': jahrgang, 'eintraege': eintraege, 'marken': marken}

    # ---------------------------------------------------------- eine Innenseite
    def seite(self, pn):
        page = self.doc[pn]
        W, H, nr = self.W, self.H, pn + 1
        grau = page.render(scale=1.5, grayscale=True).to_pil()

        def sichtbar(z):  # verdeckter oder beschnittener Text zählt nicht
            b = (max(0, int(z['x0'] * 1.5)), max(0, int(z['top'] * 1.5)), min(grau.width, int(z['x1'] * 1.5) + 1), min(grau.height, int(z['bot'] * 1.5) + 1))
            if b[2] <= b[0] or b[3] <= b[1]:
                return False
            teil = grau.crop(b)
            lo, hi = teil.getextrema()
            if hi - lo < 50:
                return False
            grund = hi if teil.resize((1, 1), PilImage.BOX).getpixel((0, 0)) > (lo + hi) / 2 else lo
            tinte = teil.point(lambda p: 255 if abs(p - grund) > 40 else 0).getbbox()
            return bool(tinte) and tinte[2] - tinte[0] >= 0.5 * teil.width  # nur ein Zipfel sichtbar: verdeckt

        zs = []
        for z in seite_lesen(page):
            mx, my = (z['x0'] + z['x1']) / 2, (z['top'] + z['bot']) / 2
            if not (0 <= mx <= W and 0 <= my <= H):
                continue
            t = ztext(z)
            if z['font'] == 'GillSans-Bold' and t.replace(' ', '').isdigit() and z['top'] < 55 and (z['x0'] < 115 or z['x0'] > W - 115):
                continue  # Seitenzahl im Reiter
            if z['font'].startswith('Bodoni') and z['size'] <= 9 and z['top'] > H - 45:
                self.fuss = self.fuss or t  # Fußzeile „DS 3/2026“
                continue
            if sichtbar(z):
                zs.append(z)
        bilder, pfade, formen = objekte_lesen(page, H)
        # Seitenschmuck: Reiter, Signet, Fußzeile, Schnittlinie
        def reiter(p):
            b, f = p['box'], p['fill']
            return f and abs(f[0] - f[1]) < 12 and 90 < f[0] < 170 and b[1] < 60 and b[3] - b[1] < 22 and (b[0] <= 1 or b[2] >= W - 1)

        pfade = [p for p in pfade if not reiter(p) and p['box'][3] - p['box'][1] < 0.8 * H and p['box'][2] > 0 and p['box'][0] < W and p['box'][3] > 0 and p['box'][1] < H]
        formen = [f for f in formen if not (f['box'][1] > H - 45 and f['box'][3] - f['box'][1] < 14)]
        echte = []
        for b in bilder:
            x0, y0, x1, y1 = b['box']
            if 40 <= x1 - x0 <= 65 and 65 <= y1 - y0 <= 90 and 70 <= y0 <= 90 and (x0 < 100 or x1 > W - 100):
                if not self.logo:
                    self.logo = self.ausschnitt(pn, b['box'], 'png', dpi=600)
                    self._gross = (None, None)
                continue
            if x1 > 0 and x0 < W and y1 > 0 and y0 < H and (x1 - x0) * (y1 - y0) >= 150:
                echte.append(b)
        bilder = echte
        kappen = lambda b: (max(0, b[0]), max(0, b[1]), min(W, b[2]), min(H, b[3]))
        kaesten = []

        # ---- Fremdinhalte: Zeilen in fremden Schriften mit allem, was grafisch dazugehört → ein Bild
        fremd = [z for z in zs if not z['font'].startswith(HAUS)]
        if fremd:
            grafik = [kappen(o['box']) for o in bilder + formen + pfade if (o['box'][2] - o['box'][0]) * (o['box'][3] - o['box'][1]) < 0.92 * W * H]
            teile = [zbox(z) for z in fremd] + grafik
            nf = len(fremd)
            for g in gruppen(len(teile), lambda i, j: abstand(teile[i], teile[j]) <= (14 if i < nf and j < nf else 2)):
                if not any(i < nf for i in g):
                    continue
                box = kappen(umfassen([teile[i] for i in g]))
                kaesten.append({'k': 'kasten', 'art': 'fremd', 'box': box})
            while True:  # Kästen, die sich überdecken, sind ein Fremdinhalt
                paar = next(((i, j) for i in range(len(kaesten)) for j in range(i + 1, len(kaesten)) if abstand(kaesten[i]['box'], kaesten[j]['box']) == 0), None)
                if not paar:
                    break
                kaesten[paar[0]]['box'] = umfassen([kaesten[paar[0]]['box'], kaesten[paar[1]]['box']])
                del kaesten[paar[1]]
        for k in kaesten:
            zs = [z for z in zs if not innen(z, k['box'])]
            bilder = [b for b in bilder if not innen({'x0': b['box'][0], 'x1': b['box'][2], 'top': b['box'][1], 'bot': b['box'][3]}, k['box'])]
            pfade = [p for p in pfade if not innen({'x0': p['box'][0], 'x1': p['box'][2], 'top': p['box'][1], 'bot': p['box'][3]}, k['box'])]

        # ---- Linien: Gitter (Vordrucke, Tabellen) und Schreiblinien
        def linie(p):
            b = p['box']
            w, h = b[2] - b[0], b[3] - b[1]
            return 'h' if h <= 1.6 and w >= 10 else 'v' if w <= 1.6 and h >= 6 else ''

        lin = [p for p in pfade if linie(p)]
        im_gitter = set()
        for g in gruppen(len(lin), lambda i, j: abstand(lin[i]['box'], lin[j]['box']) <= 2.5):
            hs = [lin[i] for i in g if linie(lin[i]) == 'h']
            vs = [lin[i] for i in g if linie(lin[i]) == 'v']
            ys = haufen([(p['box'][1] + p['box'][3]) / 2 for p in hs], 2.5)
            xs = haufen([(p['box'][0] + p['box'][2]) / 2 for p in vs], 2.5)
            if len(ys) < 3 or len(xs) < 2:
                continue
            box = umfassen([lin[i]['box'] for i in g])
            im_gitter.update(id(lin[i]) for i in g)
            drin = [z for z in zs if innen(z, box, 1)]
            zs = [z for z in zs if not innen(z, box, 1)]
            for c in range(len(xs) - 1):
                hinten = [s['x0'] for z in drin for s in z['segs'][1:] if xs[c] + 0.6 * (xs[c + 1] - xs[c]) < s['x0'] < xs[c + 1] - 20]
                if len(hinten) >= 2 and max(hinten) - min(hinten) < 30:
                    xs = sorted(xs + [min(hinten) - 4])
                    break
            rows, grau_zellen = [], []
            for r in range(len(ys) - 1):
                if ys[r + 1] - ys[r] < 4:
                    continue
                zellen = [[] for _ in range(len(xs) - 1)]
                for z in sorted(drin, key=lambda z: z['top']):
                    if not ys[r] <= (z['top'] + z['bot']) / 2 < ys[r + 1]:
                        continue
                    for s in z['segs']:
                        c = max(0, min(len(xs) - 2, sum(1 for x in xs[1:-1] if s['x0'] + 2 >= x)))
                        rechts = s['x0'] > xs[c] + 0.45 * (xs[c + 1] - xs[c])
                        zellen[c].append((lauf_html(z, segs=[s]), rechts))
                        self.soll.append(seg_text(s))
                rows.append([{'html': fertig('<br/>'.join(h for h, _ in zl)), 'rechts': bool(zl) and all(re_ for _, re_ in zl)} for zl in zellen])
                for c in range(len(xs) - 1):
                    probe = grau.crop((int((xs[c] + 1.3) * 1.5), int((ys[r] + 1.5) * 1.5), int((xs[c] + 3.6) * 1.5) + 1, int((ys[r + 1] - 1.5) * 1.5) + 1))
                    if probe.width and probe.height and 150 < probe.resize((1, 1), PilImage.BOX).getpixel((0, 0)) < 240:
                        grau_zellen.append((len(rows) - 1, c))
            if rows:
                kaesten.append({'k': 'kasten', 'art': 'raster', 'box': box, 'rows': rows, 'grau': grau_zellen, 'xs': xs})
        rest_lin = [p for p in lin if id(p) not in im_gitter]
        for z in zs:  # Schreiblinie rechts neben einem Wort auf der Grundlinie: „Ort, Datum ____“
            for s in z['segs']:
                s['linie'] = any(linie(p) == 'h' and p['box'][2] - p['box'][0] >= 30 and z['bot'] - 5 <= p['box'][1] <= z['bot'] + 4
                                 and p['box'][0] >= s['x1'] - 3 and p['box'][0] - s['x1'] < 25 for p in rest_lin)
            z['fuell'] = any(s['linie'] for s in z['segs'])

        # ---- viele kleine Pfade auf engem Raum (QR-Code, Zeichnung) → ein Bild
        klein = [p for p in pfade if id(p) not in im_gitter and (p['box'][2] - p['box'][0]) * (p['box'][3] - p['box'][1]) < 1500]
        if len(klein) >= 25:
            for g in gruppen(len(klein), lambda i, j: abstand(klein[i]['box'], klein[j]['box']) <= 1.5):
                if len(g) >= 25:
                    kaesten.append({'k': 'kasten', 'art': 'bild', 'box': kappen(umfassen([klein[i]['box'] for i in g])), 'fmt': 'png'})

        # ---- Bilder; Text auf einem Bild gehört zum Bild
        for b in sorted(bilder, key=lambda b: -(b['box'][2] - b['box'][0]) * (b['box'][3] - b['box'][1])):
            box = kappen(b['box'])
            if any(k['art'] == 'bild' and abstand(k['box'], box) == 0 and innen({'x0': box[0], 'x1': box[2], 'top': box[1], 'bot': box[3]}, k['box']) for k in kaesten):
                continue  # liegt in einem größeren Bild
            kaesten.append({'k': 'kasten', 'art': 'bild', 'box': box})
        for k in kaesten:
            if k['art'] == 'bild':
                zs = [z for z in zs if not innen(z, k['box'], 0)]

        # ---- Impressum (Seite mit der Zeile „Impressum“): die Spalten in 8 pt kommen ans Ende
        if any(ztext(z) == 'Impressum' for z in zs):
            kanten = spaltenkanten(zs)
            je = collections.defaultdict(list)
            for z in zs:
                je[max([e for e in kanten if e <= z['x0'] + 3] or [kanten[0]])].append(z)
            for e, liste in je.items():
                if sum(1 for z in liste if z['size'] <= 8.6) >= 0.6 * len(liste):
                    self.impressum.append(sorted(liste, key=lambda z: z['top']))
                    zs = [z for z in zs if z not in liste]

        # ---- Bildunterschriften (8 pt kursiv) zum Bild
        bildk = [k for k in kaesten if k['art'] == 'bild']
        klein_k = sorted((z for z in zs if z['size'] <= 8.6 and anteil(z, ist_kursiv) >= 0.95 and not re.match(r'^\d{1,2}\s', ztext(z))), key=lambda z: (round(z['x0'] / 30), z['top']))
        if bildk and klein_k:
            gr = []
            for z in klein_k:
                if gr and abs(z['x0'] - gr[-1][-1]['x0']) < 30 and 0 < z['top'] - gr[-1][-1]['top'] <= 1.45 * 8 and not HINWEIS.match(ztext(z)):
                    gr[-1].append(z)
                else:
                    gr.append([z])
            for g in gr:
                text = ''
                for z in g:
                    text = verbinden(text, lauf_html(z, basis_kursiv=True))
                box = umfassen([zbox(z) for z in g])
                m = HINWEIS.match(ohne_tags(text))
                ziel = None
                if m:  # „(oben rechts) …“: das gemeinte Bild nach seiner Lage auf der Seite
                    w = m.group(1).lower().split()
                    kand = bildk if ('oben' in w or 'unten' in w) else ([k for k in bildk if abstand(k['box'], box) <= 60] or bildk)
                    if 'oben' in w:
                        o = min(k['box'][1] for k in kand)
                        kand = [k for k in kand if k['box'][1] <= o + 40]
                    if 'unten' in w:
                        u = max(k['box'][3] for k in kand)
                        kand = [k for k in kand if k['box'][3] >= u - 40]
                    mitte = lambda k: (k['box'][0] + k['box'][2]) / 2
                    ziel = min(kand, key=mitte) if 'links' in w else max(kand, key=mitte) if 'rechts' in w else min(kand, key=lambda k: abs(mitte(k) - W / 2))
                    text = text[text.index(')') + 1:].strip() if ')' in text else text
                else:
                    nah = min(bildk, key=lambda k: abstand(k['box'], box))
                    ziel = nah if abstand(nah['box'], box) <= 45 else None
                if ziel:
                    ziel['unterschrift'] = (ziel.get('unterschrift', '') + ' ' + fertig(text)).strip()
                    self.soll.append(unescape(ohne_tags(text)))
                    zs = [z for z in zs if z not in g]

        # ---- Lesefolge: Überschriften (Bodoni) trennen Regionen
        kopfz = sorted((z for z in zs if z['font'].startswith('Bodoni') and z['size'] >= 13), key=lambda z: z['top'])
        zs = [z for z in zs if z not in kopfz]
        kgr = []
        for z in kopfz:
            if kgr and z['top'] - kgr[-1][-1]['top'] < 1.5 * max(z['size'], kgr[-1][-1]['size']):
                kgr[-1].append(z)
            else:
                kgr.append([z])
        strom = [{'k': 'seite', 'seite': nr}]
        region = lambda top: sum(1 for g in kgr if g[0]['top'] <= top + 1)
        for r in range(len(kgr) + 1):
            if r:
                g = kgr[r - 1]
                h1 = [z for z in g if art(z) == 'h1']
                if h1:
                    i0, i1 = g.index(h1[0]), g.index(h1[-1])
                    strom.append({'k': 'kopf', 'seite': nr, 'kicker': zusammen(ztext(z) for z in g[:i0]), 'h1': zusammen(ztext(z) for z in g[i0:i1 + 1]),
                                  'h2': zusammen(ztext(z) for z in g[i1 + 1:])})
                else:
                    strom.append({'k': 'sub', 'seite': nr, 'text': zusammen(ztext(z) for z in g)})
                self.soll += [ztext(z) for z in g]
            rz = [z for z in zs if region(z['top']) == r]
            rk = [k for k in kaesten if region(k['box'][1]) == r]
            teil = self.region(rz, rk, nr, pn)
            # kursiver Vorspann direkt über einer Überschrift gehört zum Artikel darunter
            if r < len(kgr) and rz and not rk and len(rz) <= 8 and any(art(z) == 'h1' for z in kgr[r]) \
                    and all(art(z) == 'p' and anteil(z, ist_kursiv) > 0.8 for z in rz) and kgr[r][0]['top'] - max(z['bot'] for z in rz) < 60:
                for it in teil:
                    it['vorspann'] = True
            strom += teil
        for it in strom:
            it.setdefault('seite', nr)
            if it['k'] == 'kasten' and it['art'] in ('bild', 'fremd') and 'pfad' not in it:
                it.update(self.ausschnitt(pn, it['box'], it.get('fmt', 'jpg'), beschneiden=it['art'] == 'fremd' or it.get('fmt') == 'png'))
        return strom

    def region(self, zs, ks, nr, pn):
        """Zeilen und Kästen einer Region in Lesefolge: Zeilen über mehrere Spalten trennen Bänder, darin Spalte für Spalte"""
        if not zs:
            return sorted(ks, key=lambda k: k['box'][1])
        kanten = spaltenkanten(zs)
        rmax = max(z['x1'] for z in zs)
        kante = lambda x0: max([e for e in kanten if e <= x0 + 3] or [kanten[0]])
        rechts = lambda e: kanten[kanten.index(e) + 1] - 6 if kanten.index(e) + 1 < len(kanten) else rmax
        breit = lambda z: any(k > kante(z['x0']) and z['x1'] > k + 4 for k in kanten)
        spmax = {e: max([z['x1'] for z in zs if kante(z['x0']) == e and not breit(z)] or [rechts(e)]) for e in kanten}
        baender = []
        for z in sorted(zs, key=lambda z: z['top']):
            if breit(z):
                if not baender or baender[-1]['art'] != 'breit':
                    baender.append({'art': 'breit', 'top': z['top'], 'sp': {kanten[0]: []}})
                baender[-1]['sp'][kanten[0]].append(z)
            else:
                if not baender or baender[-1]['art'] != 'spalten':
                    baender.append({'art': 'spalten', 'top': z['top'], 'sp': collections.defaultdict(list)})
                baender[-1]['sp'][kante(z['x0'])].append(z)
        for b in baender:
            b['k'] = collections.defaultdict(list)
        for k in sorted(ks, key=lambda k: k['box'][1]):
            bx0, bt, bx1, _ = k['box']
            band = ([b for b in baender if b['top'] <= bt + 1] or baender[:1])[-1]
            if band['art'] == 'breit':
                band['k'][kanten[0]].append((bt, k))
                continue
            ueber = [e for e in kanten if min(bx1, rechts(e)) - max(bx0, e) >= min(0.3 * (rechts(e) - e), 0.5 * (bx1 - bx0))]
            if not ueber:
                ueber = [min(kanten, key=lambda e: abs((e + rechts(e)) / 2 - (bx0 + bx1) / 2))]
            mit = [e for e in ueber if band['sp'].get(e)]
            if mit and all(max(z['top'] for z in band['sp'][e]) <= bt + 2 for e in mit):
                band['k'][mit[-1]].append((INF, k))  # unter allen Spalten, die es überdeckt: danach
            else:
                band['k'][(mit or ueber)[0]].append((bt, k))  # sonst in der ersten Spalte an seiner Höhe
        out = []
        for b in baender:
            for e in sorted(set(b['sp']) | set(b['k'])):
                zl = sorted(b['sp'].get(e, []), key=lambda z: z['top'])
                tabellen_markieren(zl, self)
                cx1 = rmax if b['art'] == 'breit' else spmax.get(e, rmax)
                vor = None
                stueck = []
                for z in zl:
                    ke = kante(z['x0']) if b['art'] == 'breit' else e
                    stueck.append((z['top'], {'k': 'z', 'z': z, 'ein': z['x0'] - ke, 'rest': cx1 - z['x1'], 'weite': max(cx1 - ke, 1),
                                              'erst': vor is None, 'schritt': None if vor is None else z['top'] - vor['top']}))
                    vor = z
                for t, k in b['k'].get(e, []):
                    stueck.append((t, k))
                stueck.sort(key=lambda p: p[0])
                out += [p[1] for p in stueck]
        return out


def spaltenkanten(zs):
    """Linke Kanten der Textspalten: Stellen, an denen mindestens drei Zeilen beginnen. Einzüge und hängende Einzüge
    zählen zur Stelle knapp links davon (deren Zeilen laufen darüber hinweg); Tabellenspalten sind keine Kanten
    (die meisten Zeilen links davon laufen darüber)."""
    stellen = []
    for z in sorted((z for z in zs if z['size'] < 13), key=lambda z: z['x0']):  # Überschriften (oft mittig) zählen nicht
        if stellen and z['x0'] - stellen[-1][0]['x0'] <= 3:
            stellen[-1].append(z)
        else:
            stellen.append([z])
    kand = []
    for st in stellen:
        c = st[0]['x0']
        y0, y1 = min(z['top'] for z in st), max(z['top'] for z in st)

        def innerhalb(k):  # liegt die Stelle mitten in der Spalte k?
            if c - 40 <= k['x'] <= c - 3 and any(z['x1'] > c + 4 for z in k['z']):
                return True  # Einzug, hängender Einzug
            neben = [z for z in k['z'] if y0 - 2 <= z['top'] <= y1 + 2] or k['z']
            return sum(1 for z in neben if z['x1'] > c + 4) >= 0.5 * len(neben)  # z. B. Text, der einem Bild oder dem Reiter ausweicht

        eltern = next((k for k in reversed(kand) if innerhalb(k)), None)
        if eltern:
            eltern['z'] += st
        else:
            kand.append({'x': c, 'z': list(st)})
    gut = []
    for k in kand:
        if len(k['z']) < 3:
            continue
        c = k['x']
        if gut:
            y0, y1 = min(z['top'] for z in k['z']), max(z['top'] for z in k['z'])
            eigene = {id(z) for z in k['z']}
            links = [z for z in zs if z['x0'] < c - 3 and id(z) not in eigene and y0 - 2 <= z['top'] <= y1 + 2]
            if links and sum(1 for z in links if z['x1'] > c + 4) >= 0.5 * len(links):
                continue
        gut.append(c)
    return gut or [min(z['x0'] for z in zs)]  # keine Stelle mit drei Zeilen: eine Spalte


def tabellen_markieren(zl, ausgabe):
    """In einer Spalte: Folgen von Zeilen mit Tabulatoren (mindestens zwei) als Tabelle kennzeichnen"""
    mehr = lambda z: len(z['segs']) >= 2 and art(z) == 'p' and not z.get('fuell') and seg_text(z['segs'][0]) != '•'
    i = 0
    while i < len(zl):
        if not mehr(zl[i]):
            i += 1
            continue
        lauf, j = [zl[i]], i
        folge_x = {round(s['x0']) for s in zl[i]['segs'][1:]}
        while j + 1 < len(zl):
            n = zl[j + 1]
            if n['top'] - zl[j]['top'] > 30 or art(n) != 'p' or n.get('fuell'):
                break
            if mehr(n):
                folge_x |= {round(s['x0']) for s in n['segs'][1:]}
            elif len(n['segs']) == 1 and any(abs(n['x0'] - x) <= 4 for x in folge_x):
                pass  # Fortsetzung in einer hinteren Spalte
            elif len(n['segs']) == 1 and abs(n['x0'] - min(z['x0'] for z in lauf)) <= 4 and j + 2 < len(zl) and mehr(zl[j + 2]) and zl[j + 2]['top'] - n['top'] <= 30:
                pass  # Zeile nur in der ersten Spalte
            else:
                break
            lauf.append(n)
            j += 1
        if sum(1 for z in lauf if mehr(z)) >= 2:
            ausgabe.bildnr += 1
            for z in lauf:
                z['tab'] = ausgabe.bildnr
        i = j + 1


# ====================================================================== Lesefolge → Artikel mit Blöcken


def tabelle_bauen(zeilen):
    """Zeilen mit Abschnitten → Tabelle: Abschnitte, die sich waagerecht überdecken, bilden eine Spalte"""
    segs = [(zi, s) for zi, z in enumerate(zeilen) for s in z['segs']]
    gr = gruppen(len(segs), lambda i, j: segs[i][0] != segs[j][0] and (min(segs[i][1]['x1'], segs[j][1]['x1']) - max(segs[i][1]['x0'], segs[j][1]['x0']) >= 2
                                                                         or abs(segs[i][1]['x0'] - segs[j][1]['x0']) <= 6))
    gr.sort(key=lambda g: min(segs[i][1]['x0'] for i in g))
    spalte = {i: c for c, g in enumerate(gr) for i in g}
    n = len(gr)
    rows = []
    for zi, z in enumerate(zeilen):
        idx = [i for i, (zj, _) in enumerate(segs) if zj == zi]
        cols = [spalte[i] for i in idx]
        fort = len(idx) == 1 and cols[0] >= 1 and rows
        if fort:
            c = cols[0]
            rows[-1]['zellen'][c] = verbinden(rows[-1]['zellen'][c], lauf_html(z))
            continue
        row = {'zellen': [''] * n, 'fett': anteil(z, ist_fett) > 0.9}
        for i in idx:
            c = spalte[i]
            row['zellen'][c] = (row['zellen'][c] + ' ' + lauf_html(z, segs=[segs[i][1]])).strip()
        rows.append(row)
    aus = []
    for c, g in enumerate(gr):
        x0 = [segs[i][1]['x0'] for i in g]
        x1 = [segs[i][1]['x1'] for i in g]
        aus.append('R' if len(g) >= 2 and max(x1) - min(x1) < 2.5 < max(x0) - min(x0) else 'L')
    for r in rows:
        r['zellen'] = [fertig(h) for h in r['zellen']]
    return {'t': 'tabelle', 'rows': rows, 'aus': aus}


def artikel_bauen(ausgabe):
    """Lesefolge → Artikel: Kopf, Absätze, Listen, Tabellen, Bilder, Fußnoten"""
    artikel = []
    st = {'akt': None, 'vz': None, 'warten': [], 'kopfbau': None, 'tab': None, 'seite': 0}
    vom_titel = {e['seite']: e for e in ausgabe.titel['eintraege']}
    kopfseiten = {it['seite'] for it in ausgabe.strom if it['k'] == 'kopf'} | {it['seite'] for it in ausgabe.strom if it['k'] == 'z' and art(it['z']) == 'rub'}

    def neuer(kopf, titel, seite, rubrik=False):
        schluss()
        artikel.append({'kopf': kopf, 'titel': titel, 'bloecke': [], 'noten': [], 'seite': seite, 'rubrik': rubrik})

    def lege(b):
        if not artikel:
            neuer(None, 'Vorab', b.get('seite', 2))
        artikel[-1]['bloecke'].append(b)

    def tab_zu():
        if st['tab']:
            b = tabelle_bauen(st['tab'])
            b['seite'] = st['tabseite']
            st['tab'] = None
            lege(b)

    def schluss():
        tab_zu()
        a = st['akt']
        st['akt'] = None
        if a:
            a['html'] = fertig(a['html'])
            if a.get('marke') and (a.get('haeng') or a['zeilen'] == 1 or a['marke'] == '•'):
                a['t'] = 'li'
                a['html'] = re.sub(r'^((?:<[^>]+>)*)' + re.escape(a['marke']) + r'\s*', r'\1', a['html'], count=1)
            else:
                a.pop('marke', None)
            if a['html']:
                lege(a)
        for k in st['warten']:
            lege(k)
        st['warten'] = []

    def kopf_fertig():
        kb = st['kopfbau']
        st['kopfbau'] = None
        if kb:
            rub, ort, tit = (zusammen(kb[x]) for x in ('rub', 'ort', 'titel'))
            neuer({'rubrik': rub, 'ort': ort, 'titel': tit}, ' '.join(x for x in (ort, tit) if x) or rub, kb['seite'], rubrik=True)

    strom, i, puffer = list(ausgabe.strom), 0, []
    while i < len(strom):
        it = strom[i]
        i += 1
        k = it['k']
        if it.get('vorspann'):  # Vorspann über einer Überschrift: wartet auf den Kopf, außer der vorige Absatz läuft hier weiter
            a = st['akt']
            if not (not puffer and a and a['t'] == 'it' and not ohne_tags(a['html']).rstrip().endswith(('.', '!', '?'))):
                puffer.append(dict(it, vorspann=False))
                continue
        elif puffer:
            ziel = i if k == 'kopf' else i - 1
            strom[ziel:ziel] = puffer
            puffer = []
            if k != 'kopf':
                i -= 1
                continue
        if k == 'seite':
            st['seite'] = it['seite']
            st['frisch'] = True  # noch kein Abschnitt vom Titelblatt auf dieser Seite begonnen
            continue
        # Das Titelblatt nennt diese Seite, aber hier steht kein Artikelkopf: Abschnitt mit dem Titel vom Titelblatt
        e = vom_titel.get(it['seite'])
        if e and st.get('frisch') and it['seite'] not in kopfseiten:
            seite_hat_kasten = any(x['k'] == 'kasten' and x['seite'] == it['seite'] and x['art'] != 'raster' for x in ausgabe.strom)
            if k == 'kasten' or not seite_hat_kasten:
                kopf_fertig()
                neuer({'kicker': '', 'h1': e['titel'], 'h2': ''}, e['titel'], it['seite'])
                ausgabe.soll.append(e['titel'])
                st['frisch'] = False
        if k == 'kopf':
            kopf_fertig()
            kurz = it['kicker'] and len(it['h1']) < 28  # „Anmeldevordruck …: Aktive“
            neuer({'kicker': it['kicker'], 'h1': it['h1'], 'h2': it['h2']}, f"{it['kicker'].rstrip(':')}: {it['h1']}" if kurz else it['h1'], it['seite'])
            st['vz'] = None
            continue
        if k == 'sub':
            kopf_fertig()
            schluss()
            lege({'t': 'sub', 'html': escape(it['text'], quote=False), 'seite': it['seite']})
            st['vz'] = None
            continue
        if k == 'kasten':
            kopf_fertig()
            tab_zu()
            b = dict(it, t=it['art'])
            if st['akt'] and st['akt']['t'] in ('p', 'it'):
                st['warten'].append(b)  # mitten im Absatz: erst nach dem Absatz
            else:
                schluss()
                lege(b)
            continue
        z = it['z']
        typ = art(z)
        text = ztext(z)
        if typ == 'rub':
            if not st['kopfbau'] or st['kopfbau']['ort'] or st['kopfbau']['titel']:
                kopf_fertig()
                schluss()
                st['kopfbau'] = {'rub': [], 'ort': [], 'titel': [], 'seite': it['seite']}
            st['kopfbau']['rub'].append(text)
            ausgabe.soll.append(text)
            continue
        if st['kopfbau'] and typ == 'gh':
            fett = anteil(z, ist_fett) > 0.9
            st['kopfbau']['ort' if fett and not st['kopfbau']['titel'] else 'titel'].append(text)
            ausgabe.soll.append(text)
            continue
        kopf_fertig()
        ausgabe.soll.append(text)
        if z.get('tab'):
            if st['akt']:
                schluss()
            if st['tab'] and st['tab'][-1].get('tab') != z['tab']:
                tab_zu()
            if not st['tab']:
                st['tab'], st['tabseite'] = [], it['seite']
            st['tab'].append(z)
            st['vz'] = it
            continue
        tab_zu()
        if z.get('fuell'):
            schluss()
            lege({'t': 'fuell', 'teile': [(escape(seg_text(s), quote=False), s.get('linie', False)) for s in z['segs']], 'seite': it['seite']})
            st['vz'] = it
            continue
        if typ == 'klein':
            roh = text
            vz = st['vz']
            nah = vz and not it['erst'] and art(vz['z']) == 'klein' and it['schritt'] is not None and it['schritt'] <= 13
            if re.match(r'^(\d{1,2}|\*\)?)\s', roh) and artikel:
                schluss()
                artikel[-1]['noten'].append(lauf_html(z))
                st['note'] = True
            elif nah and st.get('note') and artikel and artikel[-1]['noten']:
                artikel[-1]['noten'][-1] = verbinden(artikel[-1]['noten'][-1], lauf_html(z))
            elif nah and st['akt'] and st['akt']['t'] == 'klein':
                st['akt']['html'] = verbinden(st['akt']['html'], lauf_html(z))
            else:
                schluss()
                st['akt'] = {'t': 'klein', 'html': lauf_html(z), 'seite': it['seite'], 'ausr': 'l', 'zeilen': 1}
                st['note'] = False
            st['vz'] = it
            continue
        st['note'] = False
        kursiv = anteil(z, ist_kursiv) > 0.8
        fett = anteil(z, ist_fett) > 0.9
        ein, rest, weite = it['ein'], it['rest'], it['weite']
        if typ == 'gh':
            t = 'gh'
        else:
            t = 'h3' if fett else 'it' if kursiv else 'p'
        ausr = 'l'
        if ein >= (10 if t in ('gh', 'h3') else 25) and rest >= 10 and abs(ein - rest) <= max(4, 0.06 * weite) and ein + rest >= 0.25 * weite:
            ausr = 'm'
        elif (kursiv and ein >= 25 and rest <= 4) or (ein > 0.45 * weite and rest <= 6):
            ausr = 'r'
        h = lauf_html(z, basis_kursiv=(t == 'it' and ausr == 'l'))
        marke = MARKE.match(text) if t in ('p', 'it') and ausr == 'l' else None
        a, vz = st['akt'], st['vz']
        neu, luecke = False, False
        if a is None or a['t'] not in ('p', 'it', 'h3', 'gh', 'sig') or vz is None:
            neu = True
        else:
            # fette Zeile mitten im Satz ist keine Zwischenüberschrift
            if t == 'h3' and a['t'] in ('p', 'it') and not it['erst'] and it['schritt'] < 16 and not ohne_tags(a['html']).rstrip().endswith(('.', '!', '?', ':')):
                t = a['t']
                h = lauf_html(z, basis_kursiv=(t == 'it'))
            gleich = (t == a['t'] or (a['t'] == 'sig' and t == 'it')) and ausr == a['ausr'] and (t != 'gh' or abs(z['size'] - a['size']) < 1)
            if not it['erst']:
                normal = 1.2 * max(z['size'], vz['z']['size'])
                if it['schritt'] > 1.5 * normal:
                    neu, luecke = True, True
                elif not gleich:
                    neu = True
                elif a.get('haeng'):
                    neu = ein < 4
                elif a.get('marke') and a['zeilen'] == 1 and 4 <= ein <= 40 and not (vz['rest'] > 25 and ohne_tags(a['html']).rstrip().endswith(('.', '!', '?'))):
                    a['haeng'] = True  # Folgezeile eines Listenpunkts (nicht: neuer Absatz nach einer kurzen Zeile mit Gedankenstrich)
                elif a.get('marke') and a['zeilen'] == 1 and 6 <= ein <= 25:
                    neu = True
                elif marke and ein < 4:
                    neu = True
                elif ausr == 'l' and t in ('p', 'it') and 6 <= ein <= 25 and vz['ein'] < 4:
                    neu = True
            else:  # neue Spalte oder Seite: derselbe Absatz geht weiter, wenn nichts dagegen spricht
                ende = ohne_tags(a['html']).rstrip().endswith(('.', '!', '?', ':', '“', '”', '"'))
                if not gleich or (marke and ein < 4):
                    neu = True
                elif a.get('haeng'):
                    neu = ein < 4
                elif ausr == 'l' and t in ('p', 'it') and 6 <= ein <= 25:
                    neu = True
                elif ausr != 'l' or (ende and vz['rest'] > 25):
                    neu = True
        if neu:
            schluss()
            if t == 'it' and ausr == 'r':
                t = 'sig'
                h = lauf_html(z, basis_kursiv=True)
            st['akt'] = {'t': t, 'html': h, 'luecke': luecke, 'ausr': ausr, 'seite': it['seite'], 'zeilen': 1, 'size': z['size'], 'fett': fett}
            if marke:
                st['akt']['marke'] = marke.group(1)
        else:
            if a['t'] == 'sig':
                h = lauf_html(z, basis_kursiv=True)
            a['html'] = a['html'] + '<br/>' + h if a['ausr'] != 'l' else verbinden(a['html'], h)
            a['zeilen'] += 1
        st['vz'] = it
    kopf_fertig()
    schluss()
    # Impressum ans Ende
    if ausgabe.impressum:
        neuer({'kicker': '', 'h1': 'Impressum', 'h2': ''}, 'Impressum', 2)
        ausgabe.soll.append('Impressum')
        for spalte in ausgabe.impressum:
            gruppe, vor = [], None
            for z in spalte + [None]:
                if z is None or (vor is not None and z['top'] - vor['top'] > 14):
                    h = ''
                    for g in gruppe:
                        zh = lauf_html(g)
                        if g['size'] >= 9.5:
                            if ztext(g) != 'Impressum':
                                lege({'t': 'h3', 'html': fertig(zh), 'ausr': 'l', 'seite': 2})
                            continue
                        h = zh if not h else verbinden(h, zh) if ohne_tags(h).endswith('\x02') or ohne_tags(zh)[:1].islower() else h + '<br/>' + zh
                    if h:
                        lege({'t': 'klein', 'html': fertig(h), 'seite': 2})
                    gruppe = []
                if z is not None:
                    gruppe.append(z)
                    if ztext(z) != 'Impressum':
                        ausgabe.soll.append(ztext(z))
                    vor = z
    return [a for a in artikel if a['bloecke'] or a['kopf']]


# ====================================================================== Setzen


class Absatz(Paragraph):
    """Absatz, der sich die Seite des Originals merkt (für die Seitenzahlen auf dem Titel)"""

    def split(self, aw, ah):
        teile = super().split(aw, ah)
        if teile:
            teile[0]._quelle = getattr(self, '_quelle', None)
        return teile


class Satz:
    def __init__(self, ausgabe, artikel, stufe, schriften):
        self.a, self.artikel, self.V = ausgabe, artikel, STUFEN[stufe]
        V = self.V
        for name, datei in SCHRIFTEN.items():
            pfad = os.path.join(schriften, datei)
            if not os.path.exists(pfad):
                sys.exit(f'Schrift fehlt: {pfad} (Gill Sans MT und Bodoni MT kommen mit Microsoft Office; Ordner mit --schriften angeben)')
            pdfmetrics.registerFont(TTFont(name, pfad))
        pdfmetrics.registerFontFamily('Gill', normal='Gill', bold='Gill-B', italic='Gill-I', boldItalic='Gill-BI')
        pdfmetrics.registerFontFamily('Bodoni-I', normal='Bodoni-I', bold='Bodoni-I', italic='Bodoni-I', boldItalic='Bodoni-I')
        self.W, self.H = ausgabe.W, ausgabe.H
        self.FW = self.W - 2 * V['rand']
        self.FH = self.H - V['oben'] - V['unten']

        def stil(name, **kw):
            basis = dict(fontName='Gill', fontSize=V['body'], leading=V['lead'], textColor=TEXT, alignment=TA_LEFT)
            basis.update(kw)
            return ParagraphStyle(name, **basis)

        b, l = V['body'], V['lead']
        self.S = {
            'p': stil('p'), 'p_ind': stil('p_ind', firstLineIndent=1.1 * b), 'p_gap': stil('p_gap', spaceBefore=0.55 * l),
            'it': stil('it', fontName='Gill-I'), 'it_ind': stil('it_ind', fontName='Gill-I', firstLineIndent=1.1 * b),
            'it_gap': stil('it_gap', fontName='Gill-I', spaceBefore=0.55 * l),
            'h1': stil('h1', fontName='Bodoni-I', fontSize=V['h1'], leading=V['h1lead']),
            'h2': stil('h2', fontName='Bodoni-I', fontSize=V['h2'], leading=V['h2lead'], spaceBefore=0.25 * V['h2lead']),
            'kicker': stil('kicker', fontName='Bodoni-I', fontSize=V['h2'], leading=V['h2lead']),
            'rubrik': stil('rubrik', fontName='Gill-I', fontSize=V['h2'], leading=V['h2lead'], textColor=GRAU),
            'ort': stil('ort', fontName='Gill-B', fontSize=1.25 * V['h2'], leading=1.25 * V['h2lead'], spaceBefore=0.15 * V['h2lead']),
            'rtitel': stil('rtitel', fontSize=V['h2'], leading=V['h2lead'], spaceBefore=0.15 * V['h2lead']),
            'sub': stil('sub', fontName='Bodoni-I', fontSize=V['h2'], leading=V['h2lead'], spaceBefore=0.9 * l, spaceAfter=0.25 * l),
            'h3': stil('h3', fontName='Gill-B', spaceBefore=0.75 * l, spaceAfter=0.1 * l),
            'li': stil('li', leftIndent=1.9 * b, bulletIndent=0.2 * b, spaceBefore=0.25 * l),
            'sig': stil('sig', fontName='Gill-I', alignment=TA_RIGHT, spaceBefore=0.9 * l),
            'rechts': stil('rechts', alignment=TA_RIGHT, spaceBefore=0.5 * l),
            'mitte': stil('mitte', alignment=TA_CENTER, spaceBefore=0.6 * l, spaceAfter=0.2 * l),
            'gh': stil('gh', fontSize=1.2 * b, leading=1.2 * l, spaceBefore=0.6 * l, spaceAfter=0.2 * l),
            'ghg': stil('ghg', fontSize=V['h1'], leading=V['h1lead'], spaceBefore=0.6 * l, spaceAfter=0.3 * l),
            'klein': stil('klein', fontSize=V['small'], leading=V['smalllead'], spaceBefore=0.55 * V['smalllead']),
            'note': stil('note', fontSize=V['small'], leading=V['smalllead'], leftIndent=1.3 * V['small'], firstLineIndent=-1.3 * V['small'], spaceBefore=0.3 * V['smalllead']),
            'cap': stil('cap', fontName='Gill-I', fontSize=V['cap'], leading=V['cap'] * 1.3, alignment=TA_CENTER, spaceBefore=4),
            'zelle': stil('zelle', fontSize=V['tab'], leading=V['tab'] * 1.28),
            'zelle_r': stil('zelle_r', fontSize=V['tab'], leading=V['tab'] * 1.28, alignment=TA_RIGHT),
            'toc': stil('toc', fontSize=V['toc'], leading=V['toc'] * 1.25),
            'toc_nr': stil('toc_nr', fontName='Gill-B', fontSize=V['toc'], leading=V['toc'] * 1.25, textColor=colors.white),
            'form': stil('form', fontSize=V['form'], leading=V['form'] * 1.22),
            'form_r': stil('form_r', fontSize=V['form'], leading=V['form'] * 1.22, alignment=TA_RIGHT),
            'formtext': stil('formtext', fontSize=V['form'], leading=V['form'] * 1.3, spaceBefore=0.45 * V['form']),
            'hinweis': stil('hinweis', fontName='Gill-I', fontSize=V['small'], leading=V['smalllead'], spaceAfter=0.8 * l),
        }

    # ---------------------------------------------------------- Bausteine
    def absatz(self, html, stil, seite=None, **kw):
        p = Absatz(html, self.S[stil] if isinstance(stil, str) else stil, **kw)
        p._quelle = seite
        return p

    def kopf(self, a, nr):
        k, S, V = a['kopf'], self.S, self.V
        if a['rubrik']:
            teile = [(escape(k[x], quote=False), S[s]) for x, s in (('rubrik', 'rubrik'), ('ort', 'ort'), ('titel', 'rtitel')) if k[x]]
            return ArtikelKopf(self, teile, nr, a['seite'], logo=False)
        teile = [(escape(k[x], quote=False), S[s]) for x, s in (('kicker', 'kicker'), ('h1', 'h1'), ('h2', 'h2')) if k[x]]
        return ArtikelKopf(self, teile, nr, a['seite'], logo=bool(self.a.logo))

    def bild(self, b):
        V = self.V
        fremd = b['t'] == 'fremd'
        breite = min(self.FW, b['pt'] * V['bildfaktor'])
        hoehe = breite * b['h'] / b['b']
        grenze = self.FH * (0.94 if fremd else V['bild_max']) - (1.5 * V['cap'] * 2 if b.get('unterschrift') else 0)
        if hoehe > grenze:
            breite, hoehe = breite * grenze / hoehe, grenze
        img = Image(b['pfad'], width=breite, height=hoehe)
        img.hAlign = 'CENTER'
        img._quelle = b.get('seite')
        teile = [Spacer(1, 0.5 * V['lead']), img]
        if b.get('unterschrift'):
            teile.append(Paragraph(b['unterschrift'], self.S['cap']))
        teile.append(Spacer(1, 0.4 * V['lead']))
        return KeepTogether(teile)

    def tabelle(self, b):
        V, S, FW = self.V, self.S, self.FW
        rows, n, f = b['rows'], len(b['aus']), V['tab']

        def weite(h, fett):
            t = ohne_tags(h.replace('<br/>', '\n'))
            return max((pdfmetrics.stringWidth(x, 'Gill-B' if fett else 'Gill', f) for x in t.split('\n')), default=0)

        nat = [max(weite(r['zellen'][j], r['fett']) for r in rows) + 0.9 * f for j in range(n)]
        if sum(nat) <= FW:
            w = nat
        else:  # schmale Spalten behalten ihre Breite, die breiten teilen sich den Rest und brechen um
            fest = 0.8 * FW / n
            rest = FW - sum(x for x in nat if x <= fest)
            gross = sum(x for x in nat if x > fest) or 1
            w = [x if x <= fest else rest * x / gross for x in nat]
        daten = []
        for r in rows:
            daten.append([Paragraph(f'<b>{c}</b>' if r['fett'] and c else c, S['zelle_r' if b['aus'][j] == 'R' else 'zelle']) for j, c in enumerate(r['zellen'])])
        t = Table(daten, colWidths=w, hAlign='LEFT')
        t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0.5 * f),
                               ('TOPPADDING', (0, 0), (-1, -1), 0.15 * f), ('BOTTOMPADDING', (0, 0), (-1, -1), 0.25 * f)]))
        t._quelle = b.get('seite')
        kern = [Spacer(1, 0.35 * V['lead']), t]
        return [KeepTogether(kern) if len(rows) <= 12 else kern[0], *([] if len(rows) <= 12 else [t]), Spacer(1, 0.35 * V['lead'])]

    def raster(self, b):
        V, S = self.V, self.S
        xs, FW, n = b['xs'], self.FW, len(b['xs']) - 1
        # Spaltenbreiten: so breit wie der längste Eintrag; was übrig bleibt, bekommen die Spalten mit leeren Feldern zum Ausfüllen
        nat = [max((pdfmetrics.stringWidth(x, 'Gill-B', V['form']) for r in b['rows'] for x in ohne_tags(r[j]['html'].replace('<br/>', '\n')).split('\n')), default=0) + V['tab'] for j in range(n)]
        leer = [any(not r[j]['html'] for r in b['rows']) for j in range(n)]
        mind = [min(0.22 * FW, 1.2 * FW * (xs[j + 1] - xs[j]) / (xs[-1] - xs[0])) if leer[j] else 0 for j in range(n)]
        bedarf = [max(nat[j], mind[j]) for j in range(n)]
        if sum(bedarf) > FW:
            fest = sum(mind[j] for j in range(n) if leer[j] and nat[j] <= mind[j])
            rest = sum(bedarf[j] for j in range(n) if not (leer[j] and nat[j] <= mind[j])) or 1
            w = [bedarf[j] if (leer[j] and nat[j] <= mind[j]) else (FW - fest) * bedarf[j] / rest for j in range(n)]
        else:
            ziel = [j for j in range(n) if leer[j]] or list(range(n))
            w = [bedarf[j] + ((FW - sum(bedarf)) / len(ziel) if j in ziel else 0) for j in range(n)]
        # keine Spalte schmaler als ihr längstes Wort (sonst bricht es mitten im Wort um); die breiteste gibt ab
        wort = [max((pdfmetrics.stringWidth(x, 'Gill-B', V['form']) for r in b['rows'] for x in ohne_tags(r[j]['html'].replace('<br/>', ' ')).split()), default=0) + V['tab'] for j in range(n)]
        for j in range(n):
            if w[j] < wort[j]:
                geber = max(range(n), key=lambda k: w[k] - wort[k])
                gabe = min(wort[j] - w[j], max(0, w[geber] - wort[geber]))
                w[j] += gabe
                w[geber] -= gabe
        daten = [[Paragraph(c['html'], S['form_r' if c['rechts'] else 'form']) for c in r] for r in b['rows']]
        t = Table(daten, colWidths=w)
        pad = 0.11 * V['tab']
        stile = [('GRID', (0, 0), (-1, -1), 0.7, TEXT), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (-1, -1), 0.35 * V['tab']),
                 ('RIGHTPADDING', (0, 0), (-1, -1), 0.45 * V['tab']), ('TOPPADDING', (0, 0), (-1, -1), pad), ('BOTTOMPADDING', (0, 0), (-1, -1), pad + 1)]
        stile += [('BACKGROUND', (c, r), (c, r), HELLGRAU) for r, c in b['grau']]
        t.setStyle(TableStyle(stile))
        t._quelle = b.get('seite')
        return [Spacer(1, 0.3 * V['lead']), t, Spacer(1, 0.3 * V['lead'])]

    def bloecke(self, a):
        S, V = self.S, self.V
        fl, vor = [], 'kopf' if a['kopf'] else 'anfang'
        nach_raster = False  # Text unter einem Vordruck in dessen Schriftgröße, damit der Vordruck möglichst auf einer Seite bleibt
        for b in a['bloecke']:
            t, seite = b['t'], b.get('seite')
            nach_raster = nach_raster or t == 'raster'
            if t in ('p', 'it') and nach_raster and b.get('ausr') == 'l':
                fl.append(self.absatz(f'<i>{b["html"]}</i>' if t == 'it' else b['html'], 'formtext', seite))
            elif t in ('p', 'it'):
                if b.get('ausr') == 'm':
                    fl.append(self.absatz(f'<i>{b["html"]}</i>' if t == 'it' else b['html'], 'mitte', seite))
                elif b.get('ausr') == 'r':
                    fl.append(self.absatz(b['html'], 'rechts', seite))
                else:
                    st = t if vor in ('kopf', 'h3', 'sub', 'anfang') else t + '_gap' if (b.get('luecke') or vor not in ('p', 'it')) else t + '_ind'
                    fl.append(self.absatz(b['html'], st, seite))
            elif t == 'sig':
                p = self.absatz(b['html'], 'sig', seite)
                if fl and isinstance(fl[-1], Paragraph):
                    fl[-1] = KeepTogether([fl[-1], p])
                else:
                    fl.append(p)
            elif t == 'h3':
                st = S['h3'] if b.get('ausr') != 'm' else ParagraphStyle('h3m', parent=S['h3'], alignment=TA_CENTER)
                fl.append(self.absatz(b['html'], st, seite))
            elif t == 'gh':
                basis = S['ghg'] if b['size'] >= 22 else S['gh']
                st = ParagraphStyle('ghx', parent=basis, alignment={'m': TA_CENTER, 'r': TA_RIGHT}.get(b.get('ausr'), TA_LEFT))
                fl.append(self.absatz(b['html'], st, seite))
            elif t in ('sub', 'klein'):
                fl.append(self.absatz(b['html'], t, seite))
            elif t == 'li':
                fl.append(self.absatz(b['html'], 'li', seite, bulletText=b.get('marke', '•')))
            elif t in ('bild', 'fremd'):
                fl.append(self.bild(b))
            elif t == 'tabelle':
                fl += self.tabelle(b)
            elif t == 'raster':
                fl += self.raster(b)
            elif t == 'fuell':
                fl.append(Fuellzeile(self, b['teile'], seite))
            vor = t
        if a['noten']:
            fl += [Spacer(1, 0.6 * V['lead']), Linie(self)]
            for n in a['noten']:
                fl.append(Paragraph(re.sub(r'^((?:<[^>]+>)*)(\d{1,2}|\*\)?)\s*', r'\1<super>\2</super>&nbsp;', fertig(n), count=1), S['note']))
        return fl

    def inhalt(self, seiten):
        S, V = self.S, self.V
        kopf = ArtikelKopf(self, [('Inhalt', S['h1'])], None, None, logo=bool(self.a.logo))
        fl = [kopf, Paragraph(escape(' · '.join(x for x in (self.a.titel['jahrgang'], V['titel']) if x), quote=False), S['hinweis'])]
        daten, stile = [], []
        nb = 4.7 * V['toc'] + 8
        for i, a in enumerate(self.artikel):
            daten.append([Paragraph(escape(a['titel'], quote=False), S['toc']), Paragraph(f'S. {seiten.get(i, 0)}', S['toc_nr'])])
            stile.append(('BACKGROUND', (1, i), (1, i), GRAU))
        t = Table(daten, colWidths=[self.FW - nb - 10, nb], hAlign='LEFT')
        t.setStyle(TableStyle(stile + [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (0, -1), 0), ('LEFTPADDING', (1, 0), (1, -1), 6),
                                       ('TOPPADDING', (0, 0), (-1, -1), 0.16 * V['toc']), ('BOTTOMPADDING', (0, 0), (-1, -1), 0.24 * V['toc']),
                                       ('LINEBELOW', (0, 0), (0, -1), 0.4, HELLGRAU)]))
        return fl + [t]

    def schmuck(self, c, doc):
        V, W, H = self.V, self.W, self.H
        n = c.getPageNumber() + 1
        c.saveState()
        c.setFillColor(GRAU)
        ungerade = n % 2 == 1
        c.rect(485 if ungerade else 0, H - 49, 110.3, 15.5, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont('Gill-B', V['reiter'])
        if ungerade:
            c.drawRightString(W - 42, H - 46.2, str(n))
        else:
            c.drawString(42, H - 46.2, str(n))
        c.setFillColor(TEXT)
        c.setFont('Bodoni-I', V['fuss'])
        if ungerade:
            c.drawString(42, 24, self.a.fuss)
        else:
            c.drawRightString(W - 42, 24, self.a.fuss)
        c.restoreState()

    def bauen(self, seiten):
        V = self.V
        satz = self
        puffer = io.BytesIO()

        class Dok(BaseDocTemplate):
            def afterFlowable(self, f):
                if isinstance(f, ArtikelKopf) and f.nr is not None:
                    self.artikelseiten.setdefault(f.nr, self.page + 1)
                q = getattr(f, '_quelle', None)
                if q:
                    self.quellen.setdefault(q, self.page + 1)

        doc = Dok(puffer, pagesize=(self.W, self.H), leftMargin=V['rand'], rightMargin=V['rand'], topMargin=V['oben'], bottomMargin=V['unten'],
                  title=f'DS-Zeitung {self.a.fuss.replace("DS ", "")} – {V["titel"]}', author='Deutsche Sängerschaft')
        doc.artikelseiten, doc.quellen = {}, {}
        rahmen = Frame(V['rand'], V['unten'], self.FW, self.FH, id='text', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc.addPageTemplates([PageTemplate(id='seite', frames=[rahmen], onPage=self.schmuck)])
        fl = self.inhalt(seiten)
        for i, a in enumerate(self.artikel):
            if a['rubrik'] and i and self.artikel[i - 1]['rubrik']:
                fl += [CondPageBreak(0.45 * self.FH), Spacer(1, 1.2 * V['lead'])]  # kurze Berichte einer Rubrik dürfen sich eine Seite teilen
            else:
                fl.append(PageBreak())
            if a['kopf']:
                fl.append(self.kopf(a, i))
            else:
                fl.append(ArtikelKopf(self, [], i, a['seite'], logo=False))
            fl += self.bloecke(a)
        doc.build(fl)
        return puffer.getvalue(), doc.artikelseiten, doc.quellen


class ArtikelKopf(Flowable):
    """Überschriften eines Artikels mit dem DS-Signet an der Außenseite (ungerade Seiten rechts, gerade links)"""

    def __init__(self, satz, teile, nr, quelle, logo=True):
        super().__init__()
        self.s, self.teile, self.nr, self._quelle = satz, teile, nr, quelle
        self.logo = satz.a.logo if logo else None
        self.lh = satz.V['logo'] if self.logo else 0
        self.lw = self.lh * self.logo['b'] / self.logo['h'] if self.logo else 0

    def wrap(self, aw, ah):
        V = self.s.V
        self.aw = aw
        tw = aw - (self.lw + 0.5 * V['body'] if self.logo else 0)
        self.ps, self.hs = [], []
        for i, (h, st) in enumerate(self.teile):
            p = Paragraph(h, st)
            _, hh = p.wrap(tw, 10000)
            self.ps.append(p)
            self.hs.append(hh + (st.spaceBefore if i else 0))
        self.height = (max(self.lh, sum(self.hs)) + 0.9 * V['lead']) if self.teile else 0
        return aw, self.height

    def draw(self):
        V = self.s.V
        ungerade = (self.canv.getPageNumber() + 1) % 2 == 1
        x = 0 if (ungerade or not self.logo) else self.lw + 0.5 * V['body']
        if self.logo:
            self.canv.drawImage(self.logo['pfad'], self.aw - self.lw if ungerade else 0, self.height - self.lh, self.lw, self.lh, mask='auto')
        y = self.height
        for p, h in zip(self.ps, self.hs):
            y -= h
            p.drawOn(self.canv, x, y)


class Fuellzeile(Flowable):
    """Zeile zum Ausfüllen: „Ort, Datum ______  Unterschrift ______“"""

    def __init__(self, satz, teile, quelle):
        super().__init__()
        self.s, self.teile, self._quelle = satz, teile, quelle

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 1.7 * self.s.V['lead']

    def draw(self):
        V, c = self.s.V, self.canv
        f = V['form']
        c.setFont('Gill', f)
        c.setFillColor(TEXT)
        c.setStrokeColor(TEXT)
        c.setLineWidth(0.7)
        texte = [ohne_tags(t) for t, _ in self.teile]
        wt = [pdfmetrics.stringWidth(t, 'Gill', f) for t in texte]
        linien = sum(1 for _, l in self.teile if l)
        frei = max(20, (self.aw - sum(wt) - 12 * len(texte)) / max(1, linien))
        x, y = 0, 0.45 * V['lead']
        for (t, l), w in zip(self.teile, wt):
            c.drawString(x, y, ohne_tags(t).replace('&amp;', '&'))
            x += w + 5
            if l:
                c.line(x, y - 2, min(self.aw, x + frei), y - 2)
                x += frei + 7


class Linie(Flowable):
    def __init__(self, satz):
        super().__init__()
        self.s = satz

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 0.6 * self.s.V['smalllead']

    def draw(self):
        self.canv.setStrokeColor(TEXT)
        self.canv.setLineWidth(0.6)
        self.canv.line(0, 0.4 * self.s.V['smalllead'], self.aw * 0.3, 0.4 * self.s.V['smalllead'])


# ====================================================================== Ausgabe schreiben und prüfen


def setzen(quelle, ziel, stufe, schriften, boegen=None):
    """Eine Ausgabe in einer Stufe setzen; gibt den Prüfbericht zurück"""
    with tempfile.TemporaryDirectory() as tmp:
        a = Ausgabe(quelle, tmp)
        artikel = artikel_bauen(a)
        satz = Satz(a, artikel, stufe, schriften)
        _, seiten, _ = satz.bauen({})
        inhalt_pdf, seiten2, quellen = satz.bauen(seiten)
        if seiten != seiten2:  # das Inhaltsverzeichnis brauchte eine Seite mehr
            inhalt_pdf, seiten2, quellen = satz.bauen(seiten2)
        seiten = seiten2
        letzte = len(PdfReader(io.BytesIO(inhalt_pdf)).pages) + 1

        def neu(alt):  # Seite des Originals → Seite, auf der ihr Inhalt jetzt beginnt
            kand = [quellen[q] for q in sorted(quellen) if q >= alt]
            return kand[0] if kand else letzte

        # Titelseite: Seitenzahlen im Inhaltskasten überschreiben, sonst unverändert
        bild = a.doc[0].render(scale=2).to_pil().convert('RGB')
        ueber = io.BytesIO()
        c = rl_canvas.Canvas(ueber, pagesize=(a.W, a.H))
        for z in a.titel['marken']:
            t = ztext(z)
            zahlen = [int(x) for x in re.findall(r'\d+', t)]
            if not zahlen:
                continue
            start = neu(zahlen[0])
            ersatz = f'S. {start}'
            if len(zahlen) > 1:
                ende = max(start, neu(zahlen[1] + 1) - 1)
                ersatz = f'S. {start}–{ende}' if ende > start else ersatz
            if t.startswith('ab'):
                ersatz = 'ab ' + ersatz
            px = bild.getpixel((min(bild.width - 1, int((z['x1'] + 14) * 2)), int((z['top'] + 4) * 2)))
            c.setFillColorRGB(*[v / 255 for v in px])
            c.rect(z['x0'] - 1.5, a.H - z['bot'] - 3, (z['x1'] - z['x0']) + 4, z['bot'] - z['top'] + 5.5, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont('Gill-B', z['size'])
            c.drawString(z['x0'], a.H - z['bot'] + 0.3, ersatz)
        c.save()
        leser = PdfReader(a.pfad)
        aus = PdfWriter()
        aus.add_page(leser.pages[0])
        if a.titel['marken']:
            aus.pages[0].merge_page(PdfReader(io.BytesIO(ueber.getvalue())).pages[0])
        for p in PdfReader(io.BytesIO(inhalt_pdf)).pages:
            aus.add_page(p)
        aus.add_page(leser.pages[-1])
        aus.add_metadata({'/Title': f'DS-Zeitung {a.fuss.replace("DS ", "")} – {satz.V["titel"]}', '/Author': 'Deutsche Sängerschaft'})
        aus.add_outline_item(title='Titelseite', page_number=0)
        aus.add_outline_item(title='Inhalt', page_number=1)
        for i, art_ in enumerate(artikel):
            if i in seiten:
                aus.add_outline_item(title=art_['titel'], page_number=seiten[i] - 1)
        aus.add_outline_item(title='Rückseite', page_number=len(aus.pages) - 1)
        os.makedirs(os.path.dirname(os.path.abspath(ziel)), exist_ok=True)
        with open(ziel, 'wb') as f:
            aus.write(f)
        # Prüfung: jedes Wort des neu gesetzten Textes muss genauso oft vorkommen wie im Original
        soll = collections.Counter()
        text = ''
        for t in a.soll:
            text = verbinden(text, t)
        soll.update(woerter(text))
        soll.update(woerter(a.titel['jahrgang'] + ' ' + satz.V['titel']))
        for art_ in artikel:  # Titel stehen zusätzlich im Inhaltsverzeichnis
            soll.update(woerter(art_['titel']))
        soll.update(woerter('Inhalt'))
        ist = collections.Counter()
        fertig_doc = pdfium.PdfDocument(ziel)
        for pn in range(1, len(fertig_doc) - 1):
            ist.update(woerter(fertig_doc[pn].get_textpage().get_text_range()))
        fehlt = {w: soll[w] - ist[w] for w in soll if soll[w] > ist[w]}
        mehr = {w: ist[w] - soll[w] for w in ist if ist[w] > soll[w]}
        n = len(fertig_doc)
        if boegen:
            uebersicht(fertig_doc, boegen)
        return {'seiten': n, 'artikel': [(seiten.get(i), x['titel']) for i, x in enumerate(artikel)], 'fehlt': fehlt, 'mehr': mehr, 'woerter': sum(soll.values())}


def uebersicht(doc, ordner):
    """Übersichtsbögen (4 × 3 Seiten) zum Durchsehen"""
    os.makedirs(ordner, exist_ok=True)
    try:
        schrift = ImageFont.truetype('arial.ttf', 18)
    except OSError:
        schrift = ImageFont.load_default()
    bw, bh = 300, 400
    for b in range(0, len(doc), 12):
        bogen = PilImage.new('RGB', (4 * bw, 3 * (bh + 24)), (40, 40, 40))
        d = ImageDraw.Draw(bogen)
        for j in range(12):
            if b + j >= len(doc):
                break
            img = doc[b + j].render(scale=0.6).to_pil()
            img.thumbnail((bw - 6, bh - 6))
            x, y = (j % 4) * bw, (j // 4) * (bh + 24)
            bogen.paste(img, (x + 3, y + 24))
            d.text((x + 6, y + 2), f'S. {b + j + 1}', fill=(255, 255, 255), font=schrift)
        bogen.save(os.path.join(ordner, f'bogen_{b // 12 + 1}.jpg'), quality=85)


def bericht(name, stufe, r):
    print(f'{name} · {STUFEN[stufe]["ordner"]}: {r["seiten"]} Seiten, {len(r["artikel"])} Artikel, {r["woerter"]} Wörter geprüft')
    if r['fehlt'] or r['mehr']:
        print('  ACHTUNG – fehlt:', dict(sorted(r['fehlt'].items(), key=lambda x: -x[1])[:25]))
        print('            zu viel:', dict(sorted(r['mehr'].items(), key=lambda x: -x[1])[:25]))
    else:
        print('  Wortprüfung: nichts fehlt, nichts doppelt')


def jahr_von(name):
    m = re.search(r'(?:^|\D)((?:19|20)\d{2})(?!\d)', name)
    return m.group(1) if m else 'Ohne Jahr'


def main():
    ap = argparse.ArgumentParser(description='DS-Zeitung in großer Schrift setzen (E70)')
    sub = ap.add_subparsers(dest='befehl', required=True)
    for b in ('alle', 'datei'):
        p = sub.add_parser(b)
        p.add_argument('--schriften', default='C:/Windows/Fonts', help='Ordner mit Gill Sans MT und Bodoni MT')
        p.add_argument('--stufe', choices=list(STUFEN), help='nur diese Stufe')
        p.add_argument('--boegen', help='Ordner für Übersichtsbögen zum Durchsehen')
        p.add_argument('--artikel', action='store_true', help='Artikelliste mit Seiten ausgeben')
        if b == 'alle':
            p.add_argument('--ordner', help='Ordner der DS-Zeitung (sonst aus tools/ds_grossdruck.lokal.json)')
            p.add_argument('--neu', action='store_true', help='auch vorhandene Fassungen neu setzen')
        else:
            p.add_argument('pdf')
            p.add_argument('--aus', required=True, help='Zielordner')
    args = ap.parse_args()
    stufen = [args.stufe] if args.stufe else list(STUFEN)
    if args.befehl == 'datei':
        auftraege = [(Path(args.pdf), Path(args.aus) / STUFEN[s]['ordner'] / Path(args.pdf).name, s) for s in stufen]
    else:
        ordner = args.ordner
        if not ordner:
            lokal = Path(__file__).with_name('ds_grossdruck.lokal.json')
            if not lokal.exists():
                sys.exit(f'Ordner der DS-Zeitung fehlt: --ordner angeben oder {lokal.name} anlegen ({{"ordner": "H:/…/DS-Zeitung"}})')
            ordner = json.loads(lokal.read_text(encoding='utf-8'))['ordner']
        ordner = Path(ordner)
        quellen = sorted(p for p in list(ordner.glob('*.pdf')) + list(ordner.glob('*/*.pdf')) if ORDNER not in p.parts)
        auftraege = []
        for q in quellen:
            for s in stufen:
                ziel = ordner / ORDNER / STUFEN[s]['ordner'] / jahr_von(q.name) / q.name
                if args.neu or not ziel.exists() or ziel.stat().st_mtime < q.stat().st_mtime:
                    auftraege.append((q, ziel, s))
        if not auftraege:
            print('Alle Ausgaben haben beide Fassungen.')
    fehler = 0
    for quelle, ziel, s in auftraege:
        boegen = os.path.join(args.boegen, quelle.stem, s) if args.boegen else None
        r = setzen(quelle, str(ziel), s, args.schriften, boegen)
        bericht(quelle.name, s, r)
        if args.artikel:
            for seite, titel in r['artikel']:
                print(f'    S. {seite}: {titel}')
        fehler += bool(r['fehlt'] or r['mehr'])
    sys.exit(1 if fehler else 0)


if __name__ == '__main__':
    main()
