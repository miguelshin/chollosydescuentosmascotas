# -*- coding: utf-8 -*-
"""Estado de las últimas ejecuciones del workflow."""
import time
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

for intento in range(10):
    r = requests.get(raiz + "/actions/runs?per_page=3", headers=h, timeout=20)
    runs = r.json().get("workflow_runs", [])
    if not runs:
        print("sin ejecuciones")
        break
    print(f"--- comprobación {intento + 1} ---")
    for run in runs[:2]:
        print(f"  {run['name']}: {run['status']} / {run.get('conclusion')} "
              f"(evento {run['event']}) {run['created_at'][:16]}")
    if runs[0]["status"] == "completed":
        break
    time.sleep(20)
