# -*- coding: utf-8 -*-
"""Pasos y conclusiones de los últimos runs programados."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

for run in requests.get(raiz + "/actions/workflows/chollos.yml/runs?per_page=3",
                        headers=h, timeout=20).json()["workflow_runs"]:
    print(f"\nrun {run['id']} · {run['created_at'][:16]} · {run['event']}")
    job = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                       timeout=20).json()["jobs"][0]
    for st in job["steps"]:
        print(f"   {st['name']}: {st['status']}/{st.get('conclusion')}")
