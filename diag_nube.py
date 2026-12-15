# -*- coding: utf-8 -*-
"""Últimos runs de todos los workflows y log del job tech_nube."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(f"{raiz}/actions/runs?per_page=15", headers=h, timeout=20).json()
for x in runs.get("workflow_runs", []):
    print(f"{x['created_at']} | {x['name'][:22]:<22} | {x['event']:<16} | "
          f"{x['status']:<10} | {x.get('conclusion')}")

# último run de publicar.yml con el job tech_nube
r = requests.get(f"{raiz}/actions/workflows/publicar.yml/runs?per_page=5",
                 headers=h, timeout=20).json().get("workflow_runs", [])
for run in r[:3]:
    jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                        timeout=20).json().get("jobs", [])
    print("\npublicar run", run["id"], run["created_at"], run["event"], run.get("conclusion"))
    for j in jobs:
        print("  job:", j["name"], j["status"], j.get("conclusion"))
        if j["name"] == "tech_nube":
            log = requests.get(f"{raiz}/actions/jobs/{j['id']}/logs", headers=h,
                               timeout=60).text
            for linea in log.splitlines()[-40:]:
                if "nube:" in linea or "Error" in linea or "error" in linea or "Traceback" in linea:
                    print("     ", linea.split("nube:", 1)[-1].strip()[:150])
