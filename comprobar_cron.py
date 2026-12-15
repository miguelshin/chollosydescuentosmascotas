# -*- coding: utf-8 -*-
"""Espera a las 12:41 y comprueba si el cronjob disparó tech.yml."""
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

objetivo = datetime.now().replace(hour=12, minute=41, second=0, microsecond=0)
if datetime.now() < objetivo:
    time.sleep((objetivo - datetime.now()).total_seconds())
print("hora:", datetime.now().strftime("%H:%M:%S"))

runs = requests.get(f"{raiz}/actions/workflows/tech.yml/runs?per_page=4",
                    headers=h, timeout=20).json().get("workflow_runs", [])
for x in runs:
    print(x["created_at"], x["event"], x["status"], x.get("conclusion"))

# log del último run (si es de las 12:40)
if runs:
    run = runs[0]
    jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                        timeout=20).json().get("jobs", [])
    if jobs:
        log = requests.get(f"{raiz}/actions/jobs/{jobs[0]['id']}/logs", headers=h,
                           timeout=60).text
        for linea in log.splitlines():
            limpio = linea.split("Z ", 1)[-1].strip()
            if "nube:" in limpio:
                print("  ", limpio.split("nube:", 1)[-1].strip()[:150])
