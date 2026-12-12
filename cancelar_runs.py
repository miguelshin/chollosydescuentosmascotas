# -*- coding: utf-8 -*-
"""Cancela el último run en curso."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(raiz + "/actions/runs?per_page=5", headers=h, timeout=20).json()
for run in runs["workflow_runs"]:
    if run["status"] in ("in_progress", "queued"):
        r = requests.post(f"{raiz}/actions/runs/{run['id']}/cancel",
                          headers=h, timeout=20)
        print(f"cancelando {run['id']} ({run['status']}): HTTP {r.status_code}")
