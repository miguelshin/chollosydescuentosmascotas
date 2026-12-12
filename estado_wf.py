# -*- coding: utf-8 -*-
"""Estado de las ejecuciones del workflow 'Chollos mascotas'."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.get(raiz + "/actions/workflows/chollos.yml/runs?per_page=5",
                 headers=h, timeout=20)
for run in r.json().get("workflow_runs", []):
    print(f"{run['id']} | {run['status']:<12} | {str(run.get('conclusion')):<8} | "
          f"{run['created_at'][:16]} | evento {run['event']}")
