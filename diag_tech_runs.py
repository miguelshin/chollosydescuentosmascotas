# -*- coding: utf-8 -*-
"""Últimos runs de tech.yml con conclusión y líneas 'nube:' del último."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

runs = requests.get(f"{raiz}/actions/workflows/tech.yml/runs?per_page=12",
                    headers=h, timeout=20).json()
lista = runs.get("workflow_runs", [])
print("runs recientes de tech.yml:", len(lista))
for r in lista:
    print(f"  {r['created_at']} | {r['status']:<10} | {str(r.get('conclusion')):<10} "
          f"| {r['event']} | {r['id']}")

if lista:
    run = lista[0]
    jobs = requests.get(f"{raiz}/actions/runs/{run['id']}/jobs", headers=h,
                        timeout=20).json().get("jobs", [])
    for j in jobs:
        print(f"\njob {j['name']}: {j['status']}/{j.get('conclusion')}")
        for st in j.get("steps", []):
            print(f"   - {st['name']}: {st['status']}/{st.get('conclusion')}")
    if jobs:
        log = requests.get(f"{raiz}/actions/jobs/{jobs[0]['id']}/logs",
                           headers=h, timeout=60).text
        print("\n-- líneas nube: / error --")
        for linea in log.splitlines()[-60:]:
            if ("nube:" in linea or "Error" in linea or "error" in linea
                    or "Traceback" in linea):
                print("  ", linea.split("nube:", 1)[-1].strip()[:160])
