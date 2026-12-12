# -*- coding: utf-8 -*-
"""Muestra los pasos del run actual del workflow de chollos."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(raiz + "/actions/workflows/chollos.yml/runs?per_page=1",
                    headers=h, timeout=20).json()
run = runs["workflow_runs"][0]
print("run:", run["id"], "|", run["status"], "/", run.get("conclusion"))
print("inicio:", run["created_at"], "| evento:", run["event"])
jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h, timeout=20).json()
for job in jobs["jobs"]:
    print("job:", job["name"])
    for st in job.get("steps", []):
        print(f"   {st['name']}: {st['status']} / {st.get('conclusion')}")
