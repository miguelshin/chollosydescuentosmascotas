# -*- coding: utf-8 -*-
"""Verifica en producción que todas las ofertas de Amazon tienen su tag."""
import json
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
gh = cfg["github"]
base = f"https://{gh['owner'].lower()}.github.io/{gh['repo']}"

ofertas = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
amz = [d for d in ofertas if d["tienda"] == "amazon" and d.get("categoria") == "mascotas"]

ok = con_tag = sin_pagina = 0
fallos = []
for d in amz:
    url = f"{base}/oferta/{d['id']}.html"
    try:
        r = requests.get(url, timeout=20)
    except Exception:
        fallos.append((d["id"], "timeout"))
        continue
    if r.status_code != 200:
        sin_pagina += 1
        fallos.append((d["id"], f"HTTP {r.status_code}"))
        continue
    ok += 1
    if "chollosydes08-21" in r.text:
        con_tag += 1
    else:
        fallos.append((d["id"], "sin tag"))

print(f"Ofertas de Amazon (mascotas): {len(amz)}")
print(f"Páginas accesibles: {ok} · con tu tag: {con_tag} · sin página: {sin_pagina}")
for f in fallos[:8]:
    print("  ", f)
