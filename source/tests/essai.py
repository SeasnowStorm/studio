#!/usr/bin/env python3
"""Essais sans carte graphique : inventaire, réglages et graphes ComfyUI de Créer et Retoucher (fineporn v5 et
modules), existence des nœuds dans ComfyUI v0.39.2 et les extensions livrées, et absence de restes des onglets
retirés. Usage : python3 tests/essai.py /chemin/vers/ComfyUI-v0.39.2"""
import json
import os
import re
import struct
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
POD = os.path.join(ICI, "..", "pod")
COMFY_REF = sys.argv[1] if len(sys.argv) > 1 else None

tmp = tempfile.mkdtemp(prefix="studio-essai-")
os.environ.update(STUDIO_TEST="1", STUDIO_SILENCE="1", STUDIO_MODELS=os.path.join(tmp, "models"),
                  STUDIO_GPU_CC=os.environ.get("ESSAI_CC", "12.0"), STUDIO_GPU_VRAM=os.environ.get("ESSAI_VRAM", "97887"))


def faux(rel, dtype="F8_E4M3"):
    chemin = os.path.join(tmp, "models", rel)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    entete = json.dumps({"__metadata__": {}, "w": {"dtype": dtype, "shape": [1], "data_offsets": [0, 1]}}).encode()
    with open(chemin, "wb") as f:
        f.write(struct.pack("<Q", len(entete)) + entete + b"\0")
        f.truncate(120 * 1024 ** 2)   # fichier creux : Studio ignore les modèles de moins de 100 Mo


faux("diffusion_models/krea-2/finepornV5_bf16.safetensors", "BF16")
faux("text_encoders/qwen3vl_4b_bf16.safetensors", "BF16")
faux("vae/qwen_image_vae.safetensors", "BF16")
for n in ("krea2_identity_edit_v2", "krea2_general_edit_v2", "krea2_identity_edit_v1_2", "krea2_anypaint_rank32",
          "krea2_turbo_sda_v1.0_comfy"):
    faux(f"loras/krea-2/{n}.safetensors", "BF16")

sys.path.insert(0, POD)
import studio  # noqa: E402
import builtins  # noqa: E402
_print = builtins.print


def print(*a, **k):  # noqa: A001
    k.setdefault("file", sys.__stdout__)
    _print(*a, **k)



ok = echecs = 0
sys.excepthook = lambda t, v, tb: __import__("traceback").print_exception(t, v, tb, file=sys.__stdout__)


def verifie(cond, quoi):
    global ok, echecs
    if cond:
        ok += 1
        print("OK  ", quoi)
    else:
        echecs += 1
        print("ÉCHEC", quoi)


inv = studio.inventaire()
fp = next((m for m in inv["principaux"] if "fineporn" in m["rel"].lower()), None)
verifie(fp is not None, "fineporn v5 détecté comme modèle principal")
if fp is None:
    print(json.dumps({k: [m["rel"] for m in inv[k]] for k in ("principaux", "autres")}, indent=1))
    print("\n".join(" ".join(x) for x in list(studio._JOURNAL)[-15:]))
d = fp["defauts"]
verifie((d["sampler"], d["scheduler"], d["steps"], d["cfg"]) == ("euler", "simple", 8, 1.0),
        f"réglages fineporn v5 = euler / simple / 8 / CFG 1 ({d['sampler']}/{d['scheduler']}/{d['steps']}/{d['cfg']})")
verifie(fp["famille"] == "krea2", "fineporn reconnu comme modèle Krea 2")
verifie(not studio.composants_manquants("krea2"), "encodeur de texte et VAE de Krea 2 trouvés")
ad = inv["adaptateurs"]
verifie({"identite", "general", "identite12", "anypaint"} <= set(ad), f"modules de retouche détectés ({sorted(ad)})")
verifie(inv.get("partiels") == {"n": 0, "go": 0} and "disque" in inv, "téléchargements interrompus et disque signalés")
verifie(not any(k in studio.OPS for k in ("converser", "installer_assistant", "conversation_recue")),
        "plus aucune opération de conversation")

graphes = {}
graphes["créer"] = studio.op_generer({"reglages": {"modele": fp["rel"], "sda": True}, "prompts": ["a woman in a loft"],
                                      "graines": [1], "apercu": True})["graphe"]
studio.IMPORTS["src"] = {"fichier": "src.png", "largeur": 1024, "hauteur": 1024}
studio.IMPORTS["ref"] = {"fichier": "ref.png", "largeur": 768, "hauteur": 1024}
base = {"modele": fp["rel"], "source": "src", "tout": True}
graphes["retoucher classique"] = studio.op_retoucher({"reglages": dict(base), "prompts": ["x"], "graines": [2], "apercu": True})["graphe"]
graphes["anypaint"] = studio.op_retoucher({"reglages": dict(base, anypaint=True, marges={"droite": 256}, sampler="euler", scheduler="simple", steps=8),
                                           "prompts": ["x"], "graines": [3], "apercu": True})["graphe"]
graphes["identity V2 + personne"] = studio.op_retoucher({"reglages": dict(base, identite=True, version_identite="v2", ressemblance=2,
                                                        references=["ref"], placement="auto", sampler="euler", scheduler="simple", steps=8),
                                                        "prompts": ["x"], "graines": [4], "apercu": True})["graphe"]
graphes["identity v1.2"] = studio.op_retoucher({"reglages": dict(base, identite=True, version_identite="v1.2", ressemblance=4),
                                               "prompts": ["x"], "graines": [5], "apercu": True})["graphe"]
graphes["general"] = studio.op_retoucher({"reglages": dict(base, general=True, ressemblance=4, sampler="euler", scheduler="simple"),
                                         "prompts": ["x"], "graines": [6], "apercu": True})["graphe"]


def noeuds(g, classe):
    return [n["inputs"] for n in g.values() if n["class_type"] == classe]


def loras(g):
    return [n["inputs"].get("lora_name", "") for n in g.values() if "lora_name" in n["inputs"]]


ks = (noeuds(graphes["créer"], "KSampler") or noeuds(graphes["créer"], "KSamplerAdvanced"))
verifie(ks and ks[0]["sampler_name"] == "euler" and ks[0]["scheduler"] == "simple" and ks[0]["steps"] == 8 and ks[0]["cfg"] == 1.0,
        "Créer : graphe fineporn v5 avec euler / simple / 8 étapes / CFG 1")
verifie(any("sda" in x for x in loras(graphes["créer"])), "Créer : LoRA de variété SDA ajouté")
for nom in ("retoucher classique", "anypaint", "identity V2 + personne", "identity v1.2", "general"):
    g = graphes[nom]
    verifie(any("finepornV5_bf16" in json.dumps(n["inputs"]) for n in g.values()), f"{nom} : modèle de base fineporn v5")
verifie(any("anypaint" in x for x in loras(graphes["anypaint"])), "AnyPaint : son LoRA")
pt = noeuds(graphes["identity V2 + personne"], "Krea2EditModelPatch")
verifie(pt and pt[0]["ref_boost"] == 2 and pt[0]["ref_position"] == "beside (right of target)" and "source_image_b" in pt[0],
        "Identity V2 : ressemblance 2, personne placée « à côté »")
verifie(any("identity_edit_v2" in x for x in loras(graphes["identity V2 + personne"])), "Identity V2 : son LoRA")
pt = noeuds(graphes["identity v1.2"], "Krea2EditModelPatch")
verifie(pt and "ref_position" not in pt[0] and any("v1_2" in x for x in loras(graphes["identity v1.2"])), "Identity v1.2 : réglages d'origine")
pt = noeuds(graphes["general"], "Krea2EditModelPatch")
verifie(pt and pt[0]["ref_boost"] == 4 and "source_image_b" not in pt[0] and any("general_edit_v2" in x for x in loras(graphes["general"])),
        "General Edit : fidélité 4, sans référence, son LoRA")

# nœuds : tous connus de ComfyUI v0.39.2 ou des extensions livrées
if COMFY_REF:
    textes = []
    for racine in (COMFY_REF, os.path.join(POD, "extensions")):
        for dp, _, fs in os.walk(racine):
            for f in fs:
                if f.endswith(".py"):
                    with open(os.path.join(dp, f), encoding="utf-8", errors="ignore") as h:
                        textes.append(h.read())
    tout = "\n".join(textes)
    classes = sorted({n["class_type"] for g in graphes.values() for n in g.values()})
    absents = [c for c in classes if not re.search(rf'(class {c}\b|"{c}"|node_id="{c}")', tout)]
    verifie(not absents, f"{len(classes)} types de nœuds présents dans ComfyUI v0.39.2 / extensions (absents : {absents})")

# confidentialité : graphes sans chemin vers le disque persistant pour les images privées
verifie(not any("/workspace" in json.dumps(g) for g in graphes.values()), "graphes : aucune image privée vers /workspace")
print(f"\n{ok} OK, {echecs} échec(s)")
sys.exit(1 if echecs else 0)
