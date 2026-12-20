#!/usr/bin/env bash
# Publie le site construit sur le dépôt GitHub Pages (SeasnowStorm/studio), avec une copie des sources
# (dossier source/, rien de secret) pour pouvoir les retrouver si l'espace de travail de Claude est remplacé.
# L'utilisateur a autorisé la suppression automatique de l'ancien paquet du Pod (le précédent est gardé).
set -euo pipefail
cd "$(dirname "$0")"
DEPOT=/home/claude/studio
python3 construire.py >/dev/null
python3 -m py_compile pod/studio.py pod/civitai.py pod/comfy_prive.py || { echo "ARRÊT : Python invalide"; exit 1; }
for f in pod/*.sh; do bash -n "$f" || { echo "ARRÊT : $f invalide"; exit 1; }; done
python3 - <<'PY' || { echo "ARRÊT : script de l'application invalide"; exit 1; }
import re, subprocess, tempfile
s = open("site/index.html", encoding="utf-8").read()
js = re.findall(r"<script>(.*?)</script>", s, re.S)[-1]
with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f: f.write(js)
subprocess.run(["node", "--check", f.name], check=True)
PY
(cd pod/extensions && sha256sum -c --quiet SHA256SUMS) || { echo "ARRÊT : empreintes des extensions"; exit 1; }
# essais sans carte graphique (graphes, réglages, nœuds de ComfyUI v0.39.2)
[ -d /home/claude/comfy-ref ] || git clone -q --depth 1 --branch v0.39.2 https://github.com/Comfy-Org/ComfyUI /home/claude/comfy-ref
timeout 300 python3 tests/essai.py /home/claude/comfy-ref >/dev/null || { echo "ARRÊT : tests/essai.py a échoué"; exit 1; }
timeout 120 python3 tests/appli.py site/index.html >/dev/null || { echo "ARRÊT : tests/appli.py a échoué"; exit 1; }
git -C "$DEPOT" pull -q --rebase origin main
NOUVEAU=$(cut -d' ' -f1 site/paquet.txt)
PRECEDENT=$(cut -d' ' -f1 "$DEPOT/paquet.txt" 2>/dev/null || true)
cp site/* "$DEPOT"/
for f in "$DEPOT"/pod-*.tgz; do
  b=$(basename "$f")
  [ "$b" = "$NOUVEAU" ] || [ "$b" = "$PRECEDENT" ] || { git -C "$DEPOT" rm -q "$b" 2>/dev/null || rm -f "$f"; echo "supprimé : $b"; }
done
rm -rf "$DEPOT/source"; mkdir -p "$DEPOT/source"
cp -r construire.py publier.sh app tests "$DEPOT/source/"
cd "$DEPOT"
git add -A
if git diff --cached --quiet; then echo "Rien à publier."; exit 0; fi
git status --short | grep -v "^A  source/" | head -20
git commit -q -m "${1:-Mise à jour du site}

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01TGkD3RBaVduGAfdcp75QoB"
git push -q origin main
git log --oneline -1
