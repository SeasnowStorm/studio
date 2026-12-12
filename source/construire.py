#!/usr/bin/env python3
"""Assemble le site à publier (dossier site/) : application + paquet du Pod vérifié par SHA-256.
(Reconstruit à partir du site publié : même contenu et même ordre que les paquets précédents.)"""
import gzip
import hashlib
import io
import os
import shutil
import tarfile

ICI = os.path.dirname(os.path.abspath(__file__))
POD = ["studio.py", "civitai.py", "installer_comfy.sh", "lancer_comfy.sh", "demarrer_pod.sh", "comfy_prive.py"]
SITE = os.path.join(ICI, "site")


def extensions():
    racine = os.path.join(ICI, "pod", "extensions")
    noms = ["extensions/SHA256SUMS", "extensions/SOURCES.txt"]
    for d in sorted(os.listdir(racine)):
        if os.path.isdir(os.path.join(racine, d)):
            noms += sorted(f"extensions/{d}/{f}" for f in os.listdir(os.path.join(racine, d)) if not f.endswith(".pyc") and f != "__pycache__")
    return noms


def paquet():
    brut = io.BytesIO()
    with tarfile.open(fileobj=brut, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for nom in POD + extensions():
            with open(os.path.join(ICI, "pod", nom), "rb") as f:
                donnees = f.read().replace(b"\r\n", b"\n")
            info = tarfile.TarInfo(nom)
            info.size, info.mtime, info.mode = len(donnees), 0, 0o755 if nom.endswith(".sh") else 0o644
            info.uid = info.gid = 0
            tar.addfile(info, io.BytesIO(donnees))
    sortie = io.BytesIO()
    with gzip.GzipFile(fileobj=sortie, mode="wb", mtime=0) as gz:
        gz.write(brut.getvalue())
    return sortie.getvalue()


def main():
    shutil.rmtree(SITE, ignore_errors=True)
    os.makedirs(SITE)
    p = paquet()
    sha = hashlib.sha256(p).hexdigest()
    nom = f"pod-{sha[:12]}.tgz"
    with open(os.path.join(SITE, nom), "wb") as f:
        f.write(p)
    with open(os.path.join(SITE, "paquet.txt"), "w") as f:
        f.write(f"{nom} {sha}\n")
    with open(os.path.join(ICI, "app", "index.html"), encoding="utf-8") as f:
        html = f.read().replace("__PAQUET_FICHIER__", nom).replace("__PAQUET_SHA__", sha)
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    for n in ("manifest.webmanifest", "icone-180.png", "icone-192.png", "icone-512.png", "manrope.woff", "manrope-OFL.txt"):
        shutil.copy(os.path.join(ICI, "app", n), SITE)
    print(nom, sha)


if __name__ == "__main__":
    main()
