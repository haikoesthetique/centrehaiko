#!/usr/bin/env python3
"""Remet automatiquement la pop-up « Diagnostic de peau offert » sur centrehaiko.com.

Netlify lance ce script à CHAQUE publication (voir netlify.toml), juste avant de
mettre le site en ligne. Même si le dossier « site » est remplacé par un nouvel
export Claude Design, la pop-up est donc toujours remise en place.

Ce qu'il fait :
  1. copie popup-diagnostic.js et l'image de la pop-up dans le dossier « site » ;
  2. ajoute la ligne <script src="/popup-diagnostic.js" defer></script> à toutes
     les pages HTML qui ne l'ont pas encore, sauf les pages exclues.

Pour changer la pop-up : remplacer l'image ou modifier popup-diagnostic.js dans
ce dossier « _popup ». Pour l'arrêter : mettre ACTIVE = False ci-dessous.
Le script peut être relancé autant de fois qu'on veut (il n'ajoute jamais la ligne deux fois).
"""
import re
import shutil
import sys
from pathlib import Path

ACTIVE = True
PAGES_EXCLUES = {"noel-infinity-core.html"}  # pages sans pop-up
SCRIPT = "popup-diagnostic.js"
IMAGE = "popup-diagnostic-peau-offert.webp"
BALISE = f'<script src="/{SCRIPT}" defer></script>'

ici = Path(__file__).resolve().parent
site = Path(sys.argv[1]) if len(sys.argv) > 1 else ici.parent / "site"


def main():
    pages = [p for p in site.rglob("*.html")]
    if not ACTIVE:
        # Pop-up désactivée : on retire la ligne partout.
        for p in pages:
            t = p.read_text(encoding="utf-8")
            if BALISE in t:
                p.write_text(t.replace("\n" + BALISE, "").replace(BALISE, ""), encoding="utf-8")
        print("Pop-up désactivée.")
        return

    (site / "images").mkdir(exist_ok=True)
    shutil.copyfile(ici / SCRIPT, site / SCRIPT)
    shutil.copyfile(ici / IMAGE, site / "images" / IMAGE)

    ajoutees = 0
    for p in pages:
        t = p.read_text(encoding="utf-8")
        exclue = p.name in PAGES_EXCLUES
        if exclue:
            if BALISE in t:
                p.write_text(t.replace("\n" + BALISE, "").replace(BALISE, ""), encoding="utf-8")
            continue
        if BALISE in t:
            continue
        # Juste après site.js si présent, sinon juste avant </body>, sinon avant </head>.
        m = re.search(r'<script[^>]*src="/site\.js"[^>]*></script>', t)
        if m:
            t = t[:m.end()] + "\n" + BALISE + t[m.end():]
        elif "</body>" in t:
            t = t.replace("</body>", BALISE + "\n</body>", 1)
        elif "</head>" in t:
            t = t.replace("</head>", BALISE + "\n</head>", 1)
        else:
            continue
        p.write_text(t, encoding="utf-8")
        ajoutees += 1
    print(f"Pop-up : {len(pages)} pages vérifiées, ligne ajoutée sur {ajoutees}.")


if __name__ == "__main__":
    main()
