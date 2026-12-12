# -*- coding: utf-8 -*-
"""Descarga el log del último job fallido y muestra el final."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(raiz + "/actions/runs?per_page=1", headers=h, timeout=20).json()
run = runs["workflow_runs"][0]
jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h, timeout=20).json()
job = jobs["jobs"][0]

r = requests.get(f"{raiz}/actions/jobs/{job['id']}/logs", headers=h, timeout=60)
print("log HTTP", r.status_code, "| bytes", len(r.content))
texto = r.text
lineas = texto.splitlines()
print("líneas:", len(lineas))
print("\n---- últimas 40 ----")
for l in lineas[-40:]:
    print(l[:200])
