# -*- coding: utf-8 -*-
"""Log del paso 'Publicar en el canal' del último run programado."""
import re
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(raiz + "/actions/workflows/chollos.yml/runs?per_page=3",
                    headers=h, timeout=20).json()["workflow_runs"]

for run in runs:
    print(f"\n=== run {run['id']} · {run['created_at'][:16]} · {run['event']} ===")
    jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                        timeout=20).json()["jobs"]
    job = jobs[0]
    log = requests.get(f"{raiz}/actions/jobs/{job['id']}/logs", headers=h,
                       timeout=60).text
    dentro = False
    for linea in log.splitlines():
        limpio = re.sub(r"^\S+Z\s*", "", linea)
        if "Publicar en el canal" in limpio:
            dentro = True
            continue
        if dentro:
            if "Guardar estado" in limpio:
                break
            if limpio.strip():
                print("  ", limpio[:140])
