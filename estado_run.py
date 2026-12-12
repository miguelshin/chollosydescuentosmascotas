# -*- coding: utf-8 -*-
"""Estado detallado del último run: pasos y duración."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(raiz + "/actions/runs?per_page=1", headers=h, timeout=20).json()
run = runs["workflow_runs"][0]
print("run:", run["id"], "|", run["status"], "/", run.get("conclusion"))
print("iniciado:", run["created_at"], "| actualizado:", run["updated_at"])

jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs",
                    headers=h, timeout=20).json().get("jobs", [])
for job in jobs:
    print(f"\njob: {job['name']} · {job['status']} / {job.get('conclusion')}")
    for st in job.get("steps", []):
        print(f"   - {st['name']}: {st['status']} / {st.get('conclusion')}")
