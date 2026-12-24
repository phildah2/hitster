#!/usr/bin/env python3
"""Ersetzt die Songliste in index.html durch eine CSV (Spalten jahr, titel, interpret, spotify_id).

    python3 tools/songs_einbauen.py songs.csv

Die Nummern werden gemischt vergeben (bei gleicher CSV immer gleich). Die App zeigt
beim Abspielen die Kartennummer; nach Jahr sortiert würde sie die Lösung verraten.
Nach jeder Änderung an der CSV gelten neue Nummern, dann alle Karten neu drucken.
"""
import csv
import json
import random
import re
import sys
from pathlib import Path

INDEX = Path(__file__).resolve().parent.parent / "index.html"


def lade(pfad):
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        zeilen = [{k.strip(): (v or "").strip() for k, v in z.items() if k} for z in csv.DictReader(f)]
    fehler, ids = [], {}
    for nr, z in enumerate(zeilen, 1):
        if not re.fullmatch(r"(19|20)\d\d", z["jahr"]):
            fehler.append(f"Zeile {nr + 1}: Jahr {z['jahr']!r}")
        if not re.fullmatch(r"[A-Za-z0-9]{22}", z["spotify_id"]):
            fehler.append(f"Zeile {nr + 1}: Spotify-ID {z['spotify_id']!r}")
        if not z["titel"] or not z["interpret"]:
            fehler.append(f"Zeile {nr + 1}: Titel oder Interpret fehlt")
        if z["spotify_id"] in ids:
            fehler.append(f"Zeile {nr + 1}: gleiche Spotify-ID wie Zeile {ids[z['spotify_id']] + 1}")
        ids.setdefault(z["spotify_id"], nr)
    if not 1 <= len(zeilen) <= 999:
        fehler.append(f"{len(zeilen)} Songs, erlaubt sind 1 bis 999")
    if fehler:
        raise SystemExit("\n".join(fehler))
    return zeilen


def main():
    songs = lade(sys.argv[1])
    random.Random(1).shuffle(songs)
    text = lambda s: json.dumps(s.replace('"', "'"), ensure_ascii=False)
    neu = "const SONGS = [\n" + "".join(
        f'  {{ id:{nr}, year:{z["jahr"]}, title:{text(z["titel"])}, artist:{text(z["interpret"])}, '
        f'spotify:"{z["spotify_id"]}" }},\n' for nr, z in enumerate(songs, 1)) + "];"
    html = INDEX.read_text(encoding="utf-8")
    html, n = re.subn(r"const SONGS = \[\n.*?\n\];", lambda _: neu, html, flags=re.S)
    if n != 1:
        raise SystemExit("Songliste in index.html nicht gefunden.")
    zahl = str(len(songs))
    for muster in (r"(Erweiterungsset &middot; )\d+( Karten)", r'(id="manualInput" min="1" max=")\d+(")',
                   r'(class="playing-total">von )\d+(<)', r"(<h2[^>]*>Alle )\d+( Songs)"):
        html, n = re.subn(muster, lambda m: m[1] + zahl + m[2], html)
        if n != 1:
            raise SystemExit(f"Stelle nicht gefunden: {muster}")
    INDEX.write_text(html, encoding="utf-8")
    print(f"{zahl} Songs eingebaut")


if __name__ == "__main__":
    main()
