#!/usr/bin/env python3
"""Erzeugt die Druckvorlage für die SauerSong+-Karten aus der Songliste in index.html.

    pip install reportlab
    python3 tools/karten_pdf.py karten.pdf              # alle Karten
    python3 tools/karten_pdf.py karten.pdf --von 181 --bis 246

Die Karten stoßen ohne Zwischenraum aneinander und reichen bis zum Blattrand.
Bei 3 x 5 Karten je A4-Blatt sind das 6 gerade Schnitte ohne Verschnitt.
Seiten wechseln sich ab: Vorderseite (QR-Code), Rückseite (Jahr, Titel, Interpret).
Drucken: A4 hoch, 100 % (nicht anpassen), beidseitig, über die lange Kante spiegeln.
"""
import argparse
import re
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

WURZEL = Path(__file__).resolve().parent.parent
APP_URL = "https://phildah2.github.io/hitster/?card="
SPALTEN, ZEILEN = 3, 5
B, H = A4[0] / SPALTEN, A4[1] / ZEILEN
RAND = 7 * mm  # Drucker lassen am Blattrand meist rund 5 mm frei
QR = 40 * mm

SCHRIFTEN = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
]


def lade_schriften():
    for normal, fett in SCHRIFTEN:
        if Path(normal).exists() and Path(fett).exists():
            pdfmetrics.registerFont(TTFont("Normal", normal))
            pdfmetrics.registerFont(TTFont("Fett", fett))
            return
    raise SystemExit("Keine passende Schrift gefunden, bitte SCHRIFTEN ergänzen.")


def lade_songs():
    html = (WURZEL / "index.html").read_text(encoding="utf-8")
    liste = html[html.index("const SONGS = ["):]
    liste = liste[:liste.index("\n];")]
    muster = re.compile(r'\{\s*id:(\d+),\s*year:(\d{4}),\s*title:"([^"]*)",\s*artist:"([^"]*)"')
    songs = [(int(i), j, t, a) for i, j, t, a in muster.findall(liste)]
    if len(songs) != liste.count("spotify:"):
        raise SystemExit("Nicht alle Songs in index.html konnten gelesen werden.")
    return songs


def umbrechen(text, schrift, groesse, breite):
    zeilen = [""]
    for wort in text.split():
        probe = (zeilen[-1] + " " + wort).strip()
        if zeilen[-1] and pdfmetrics.stringWidth(probe, schrift, groesse) > breite:
            zeilen.append(wort)
        else:
            zeilen[-1] = probe
    return zeilen


def einpassen(text, schrift, groesse, breite, max_zeilen):
    """Größte Schrift, bei der der Text in höchstens max_zeilen passt."""
    while True:
        zeilen = umbrechen(text, schrift, groesse, breite)
        passt = all(pdfmetrics.stringWidth(z, schrift, groesse) <= breite for z in zeilen)
        if (passt and len(zeilen) <= max_zeilen) or groesse <= 7:
            return zeilen, groesse
        groesse -= 0.5


def vorderseite(c, x, y, song):
    code = QrCodeWidget(APP_URL + str(song[0]), barLevel="M", barBorder=0)
    x0, y0, x1, y1 = code.getBounds()
    bild = Drawing(QR, QR, transform=[QR / (x1 - x0), 0, 0, QR / (y1 - y0), 0, 0])
    bild.add(code)
    renderPDF.draw(bild, c, x + (B - QR) / 2, y + (H - QR) / 2)


def rueckseite(c, x, y, song):
    nummer, jahr, titel, interpret = song
    mitte, breite = x + B / 2, B - 2 * RAND
    c.setFont("Fett", 54)
    c.drawCentredString(mitte, y + H / 2 - 5 * mm, jahr)
    zeilen, g = einpassen(interpret, "Fett", 13, breite, 2)
    c.setFont("Fett", g)
    for i, z in enumerate(reversed(zeilen)):
        c.drawCentredString(mitte, y + H - RAND - g * 0.8 - (len(zeilen) - 1 - i) * g * 1.15, z)
    zeilen, g = einpassen(titel, "Normal", 13, breite, 2)
    c.setFont("Normal", g)
    for i, z in enumerate(zeilen):
        c.drawCentredString(mitte, y + RAND + 4 * mm + (len(zeilen) - 1 - i) * g * 1.15, z)
    c.setFont("Normal", 6)
    c.setFillGray(0.45)
    c.drawRightString(x + B - RAND, y + RAND - 0.5 * mm, str(nummer))
    c.setFillGray(0)


def schnittlinien(c):
    c.setStrokeGray(0.6)
    c.setLineWidth(0.3)
    for s in range(1, SPALTEN):
        c.line(s * B, 0, s * B, A4[1])
    for z in range(1, ZEILEN):
        c.line(0, z * H, A4[0], z * H)


def erzeuge(songs, ziel):
    lade_schriften()
    c = canvas.Canvas(str(ziel), pagesize=A4)
    c.setTitle("SauerSong+ Karten")
    c.setViewerPreference("PrintScaling", "None")
    c.setViewerPreference("Duplex", "DuplexFlipLongEdge")
    je_blatt = SPALTEN * ZEILEN
    for start in range(0, len(songs), je_blatt):
        blatt = songs[start:start + je_blatt]
        schnittlinien(c)
        for i, song in enumerate(blatt):
            z, s = divmod(i, SPALTEN)
            vorderseite(c, s * B, A4[1] - (z + 1) * H, song)
        c.showPage()
        for i, song in enumerate(blatt):
            z, s = divmod(i, SPALTEN)
            # gespiegelt, damit die Rückseite nach dem Wenden hinter ihrem QR-Code liegt
            rueckseite(c, (SPALTEN - 1 - s) * B, A4[1] - (z + 1) * H, song)
        c.showPage()
    c.save()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Druckvorlage für SauerSong+-Karten")
    p.add_argument("ziel", type=Path)
    p.add_argument("--von", type=int, default=1)
    p.add_argument("--bis", type=int, default=999)
    a = p.parse_args()
    auswahl = [s for s in lade_songs() if a.von <= s[0] <= a.bis]
    if not auswahl:
        raise SystemExit("Keine Karten in diesem Bereich.")
    erzeuge(auswahl, a.ziel)
    print(f"{len(auswahl)} Karten auf {-(-len(auswahl) // (SPALTEN * ZEILEN))} Blatt: {a.ziel}")
