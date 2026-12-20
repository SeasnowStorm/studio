#!/usr/bin/env python3
"""Ouvre l'application (taille iPhone) : aucune erreur, 4 onglets, « Ma liste » mise à jour (fineporn v5 BF16,
plus de modèles vidéo ni d'assistant). Usage : python3 tests/appli.py site/index.html"""
import json, os, sys
from playwright.sync_api import sync_playwright
liste = [{"lien": "https://civitai.red/models/2762538?modelVersionId=3496321", "nom": "fineporn v7"},
         {"lien": "studio:eros", "nom": "10Eros"}, {"lien": "studio:assistant", "nom": "Assistant"},
         {"lien": "studio:joycaption", "nom": "JoyCaption"}]
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.add_init_script("localStorage.setItem('studio-v1', JSON.stringify({liste: %s}))" % json.dumps(liste))
    pg.goto("file://" + os.path.abspath(sys.argv[1])); pg.wait_for_timeout(1500)
    l = [x["lien"] for x in json.loads(pg.evaluate("localStorage.getItem('studio-v1')"))["liste"]]
    onglets = pg.evaluate("[...document.querySelectorAll('nav [data-vue]')].map(b=>b.dataset.vue)")
    ok = not errs and l == ["https://civitai.red/models/2762538?modelVersionId=3378268", "studio:joycaption"]         and onglets == ["creer", "retoucher", "images", "modeles"]
    print("erreurs :", errs); print("liste :", l); print("onglets :", onglets); print("OK" if ok else "ÉCHEC")
    b.close()
    sys.exit(0 if ok else 1)
