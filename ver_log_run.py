# -*- coding: utf-8 -*-
"""Muestra el fragmento del log donde falló el guardado."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

RUN = 49003928566
jobs = requests.get(f"{raiz}/actions/runs/{RUN}/jobs", headers=h, timeout=20).json()
job = jobs["jobs"][0]
log = requests.get(f"{raiz}/actions/jobs/{job['id']}/logs", headers=h, timeout=60).text

lineas = log.splitlines()
idx = [i for i, l in enumerate(lineas) if "Guardar estado" in l]
inicio = idx[0] if idx else max(0, len(lineas) - 60)
for l in lineas[inicio: inicio + 45]:
    print(l[:180])
