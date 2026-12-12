# -*- coding: utf-8 -*-
"""Resumen de lo que hizo el último run correcto."""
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

claves = ("ofertas nuevas", "resumen enviado", "Enviados", "publicado en",
          "Publicado", "Vigentes", "descartadas", "guardado", "Actualizar")
for linea in log.splitlines():
    limpio = re.sub(r"^\S+Z\s*", "", linea)
    if any(k.lower() in limpio.lower() for k in claves):
        print(limpio[:160])
