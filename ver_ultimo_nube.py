# -*- coding: utf-8 -*-
"""Log del último run de tech.yml."""
import time
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

for _ in range(30):
    runs = requests.get(f"{raiz}/actions/workflows/tech.yml/runs?per_page=1",
                        headers=h, timeout=20).json().get("workflow_runs", [])
    if runs and runs[0]["status"] == "completed":
        break
    time.sleep(10)
run = runs[0]
print("run:", run["created_at"], run["status"], run.get("conclusion"))
jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                    timeout=20).json().get("jobs", [])
if jobs:
    log = requests.get(f"{raiz}/actions/jobs/{jobs[0]['id']}/logs", headers=h,
                       timeout=60).text
    for linea in log.splitlines():
        limpio = linea.split("Z ", 1)[-1].strip()
        if "nube:" in limpio:
            print("  ", limpio.split("nube:", 1)[-1].strip()[:160])
