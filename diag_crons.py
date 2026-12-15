# -*- coding: utf-8 -*-
"""Compara la sección 'on:' de los workflows del repo."""
import base64
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

for wf in ("diario.yml", "publicar.yml", "tech.yml"):
    r = requests.get(f"{raiz}/contents/.github/workflows/{wf}", headers=h, timeout=20)
    d = r.json()
    texto = base64.b64decode(d["content"]).decode("utf-8") if "content" in d else ""
    print("=====", wf, "=====")
    for i, linea in enumerate(texto.splitlines()[:16], 1):
        print(f"  {i}: {linea}")
