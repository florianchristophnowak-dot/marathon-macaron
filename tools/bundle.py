#!/usr/bin/env python3
"""Baut die Einzeldatei-Versionen und die Vorlage fuer den HTML-Export.

    python3 tools/bundle.py

1. assets/eleve-vorlage.js
   Die komplette Schueler-App als EINE HTML-Datei, verpackt als JavaScript-
   Zeichenkette. Das Atelier setzt beim Export „Schueler-App als HTML" nur noch
   das Quiz hinein. (Ein <script src> funktioniert auch per file:// – ein
   fetch() der Assets wuerde dort am Browser scheitern.)

2. einzeldatei/index.html, lehrer.html, eleve.html
   Dieselben Seiten mit CSS und JavaScript direkt im HTML. Sie laufen allein,
   ohne den Ordner assets/ – zum Weitergeben per Mail, Stick oder Lernplattform.
   Wer nur lehrer.html ohne assets/ oeffnet, sieht sonst bloss ungestylten Text.

Nach jeder Aenderung an assets/ oder den HTML-Seiten neu ausfuehren;
node tools/test.js meldet, wenn die Vorlage veraltet ist.
Es werden keine Pakete gebraucht, nur die Python-Standardbibliothek.
"""

from pathlib import Path
import json
import re
import sys

WURZEL = Path(__file__).resolve().parent.parent
ZIEL = WURZEL / "einzeldatei"
VORLAGE = WURZEL / "assets" / "eleve-vorlage.js"
SEITEN = ["index.html", "lehrer.html", "eleve.html"]

LINK = re.compile(r'[ \t]*<link rel="stylesheet" href="(?P<pfad>[^"]+)">\n?')
SKRIPT = re.compile(r'[ \t]*<script src="(?P<pfad>[^"]+)"></script>\n?')


def lies(pfad: Path) -> str:
    if not pfad.exists():
        sys.exit(f"Fehlt: {pfad.relative_to(WURZEL)}")
    return pfad.read_text(encoding="utf-8")


def einbetten(seite: str) -> str:
    quelle = lies(WURZEL / seite)

    def css(treffer: re.Match) -> str:
        inhalt = lies(WURZEL / treffer.group("pfad"))
        return f"  <style>\n{inhalt}\n  </style>\n"

    def js(treffer: re.Match) -> str:
        inhalt = lies(WURZEL / treffer.group("pfad"))
        # Ein </script> im Code wuerde das Skript vorzeitig beenden.
        inhalt = inhalt.replace("</script", "<\\/script")
        return f"  <script>\n{inhalt}\n  </script>\n"

    fertig = LINK.sub(lambda t: css(t), quelle)
    fertig = SKRIPT.sub(lambda t: js(t), fertig)
    # Links zwischen den Seiten bleiben gueltig: alle liegen im selben Ordner.
    return fertig


def vorlage_js(eleve_html: str) -> str:
    # JSON ist gueltiges JavaScript; "<" maskiert, damit kein </script> entsteht,
    # wenn die Vorlage ihrerseits in lehrer.html eingebettet wird.
    zeichenkette = json.dumps(eleve_html, ensure_ascii=False)
    zeichenkette = zeichenkette.replace("<", "\\u003c")
    zeichenkette = zeichenkette.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return (
        "/* Automatisch erzeugt von tools/bundle.py – nicht von Hand bearbeiten.\n"
        "   Die gebuendelte Schueler-App (eleve.html) fuer den HTML-Export im Atelier. */\n"
        f"window.MACARON_ELEVE_VORLAGE = {zeichenkette};\n"
    )


def main() -> None:
    # Zuerst die Schueler-App, denn lehrer.html bettet die Vorlage ein.
    eleve = einbetten("eleve.html")
    VORLAGE.write_text(vorlage_js(eleve), encoding="utf-8")
    print(f"{VORLAGE.relative_to(WURZEL)} – {round(VORLAGE.stat().st_size / 1024)} KB")

    ZIEL.mkdir(exist_ok=True)
    for seite in SEITEN:
        ergebnis = eleve if seite == "eleve.html" else einbetten(seite)
        ausgabe = ZIEL / seite
        ausgabe.write_text(ergebnis, encoding="utf-8")
        groesse = round(len(ergebnis.encode("utf-8")) / 1024)
        print(f"{ausgabe.relative_to(WURZEL)} – {groesse} KB")
    print("\nFertig. Die Dateien in einzeldatei/ laufen einzeln, ohne den Ordner assets/.")


if __name__ == "__main__":
    main()
