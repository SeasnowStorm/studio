#!/usr/bin/env python3
"""Ouvre l'application (taille iPhone) : aucune erreur, 4 onglets, « Ma liste » mise à jour (fineporn v5 BF16,
plus de modèles vidéo ni d'assistant). Usage : python3 tests/appli.py site/index.html"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
liste = [{"lien": "https://civitai.red/models/2762538?modelVersionId=3496321", "nom": "fineporn v7"},
         {"lien": "studio:eros", "nom": "10Eros"}, {"lien": "studio:assistant", "nom": "Assistant"},
         {"lien": "studio:joycaption", "nom": "JoyCaption"}]
# servi en http://127.0.0.1 comme le vrai site (https), pas en file://
dossier = os.path.dirname(os.path.abspath(sys.argv[1]))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=dossier))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/{os.path.basename(sys.argv[1])}"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.add_init_script("localStorage.getItem('studio-v1') || localStorage.setItem('studio-v1', JSON.stringify({liste: %s}))" % json.dumps(liste))
    pg.goto(URL); pg.wait_for_timeout(1500)
    l = [x["lien"] for x in json.loads(pg.evaluate("localStorage.getItem('studio-v1')"))["liste"]]
    onglets = pg.evaluate("[...document.querySelectorAll('nav [data-vue]')].map(b=>b.dataset.vue)")
    ok = not errs and l == ["https://civitai.red/models/2762538?modelVersionId=3378268", "studio:joycaption"]         and onglets == ["creer", "retoucher", "images", "modeles"]
    print("erreurs :", errs); print("liste :", l); print("onglets :", onglets); print("OK" if ok else "ÉCHEC")
    # « Remettre les réglages par défaut » : réglages effacés, clés, clé Studio et liste gardées (nouvelle page, état préparé)
    etat = {"liste": liste[:1], "form": {"steps": 12, "scheduler": "beta"}, "retouche": {"steps": 12}, "cles": {"civitai": "x"}, "cleStudio": "cle"}
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("localStorage.getItem('essai-seme') || (localStorage.setItem('studio-v1', %s), localStorage.setItem('essai-seme', '1'))" % json.dumps(json.dumps(etat)))
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(2000)
    pg.wait_for_function("!!document.getElementById('btn-reglages-defaut').onclick", timeout=15000)
    pg.evaluate("document.getElementById('btn-reglages-defaut').click()")
    pg.wait_for_function("document.getElementById('dialogue').open", timeout=5000)
    pg.evaluate("document.getElementById('d-oui').click()")
    pg.wait_for_timeout(3000)
    s2 = json.loads(pg.evaluate("localStorage.getItem('studio-v1')"))
    ok2 = not (s2.get("form") or {}).get("steps") == 12 and s2.get("cles", {}).get("civitai") == "x" and s2.get("cleStudio") == "cle" \
        and len(s2.get("liste", [])) == 1 and not errs
    print("réinitialisation :", "OK" if ok2 else "ÉCHEC", {k: s2.get(k) for k in ("form", "retouche", "cles", "cleStudio")}, len(s2.get("liste", [])), errs)
    ok = ok and ok2
    b.close()
    sys.exit(0 if ok else 1)
