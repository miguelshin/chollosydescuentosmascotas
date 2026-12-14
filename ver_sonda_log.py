# -*- coding: utf-8 -*-
"""Muestra el log del run de la sonda."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(f"{raiz}/actions/workflows/probe_nube.yml/runs?per_page=1",
                    headers=h, timeout=20).json().get("workflow_runs", [])
run = runs[0]
print("run:", run["id"], run["status"], run.get("conclusion"))
jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                    timeout=20).json().get("jobs", [])
job = jobs[0]
r = requests.get(f"{raiz}/actions/jobs/{job['id']}/logs", headers=h, timeout=60)
print("log bytes:", len(r.content), "| status:", r.status_code)
texto = r.text
print(texto[-3000:])
