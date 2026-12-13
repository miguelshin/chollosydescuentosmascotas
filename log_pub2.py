# -*- coding: utf-8 -*-
"""Extrae del log las líneas alrededor de 'publicar_diario'."""
import re
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

run = requests.get(raiz + "/actions/workflows/chollos.yml/runs?per_page=1",
                   headers=h, timeout=20).json()["workflow_runs"][0]
job = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                   timeout=20).json()["jobs"][0]
log = requests.get(f"{raiz}/actions/jobs/{job['id']}/logs", headers=h, timeout=60).text
lineas = [re.sub(r"^\S+Z\s*", "", l) for l in log.splitlines()]

for i, l in enumerate(lineas):
    if "publicar_diario" in l or "Publicado" in l or "Sin ofertas" in l or "canal" in l.lower():
        for j in range(max(0, i - 2), min(len(lineas), i + 6)):
            print(lineas[j][:150])
        print("---")
