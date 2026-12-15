# -*- coding: utf-8 -*-
"""Log completo del job tech_nube del último publicar.yml."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.get(f"{raiz}/actions/workflows/publicar.yml/runs?per_page=3",
                 headers=h, timeout=20).json().get("workflow_runs", [])
run = r[0]
jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                    timeout=20).json().get("jobs", [])
for j in jobs:
    if j["name"] != "tech_nube":
        continue
    log = requests.get(f"{raiz}/actions/jobs/{j['id']}/logs", headers=h, timeout=60).text
    print("job", j["id"], j["status"], j.get("conclusion"), "| bytes:", len(log))
    for linea in log.splitlines():
        limpio = linea.split("Z ", 1)[-1]
        if ("nube:" in limpio or "Python" in limpio and "nube" in limpio
                or "Traceback" in limpio or "Error" in limpio):
            print("  ", limpio.strip()[:170])
