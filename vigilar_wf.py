# -*- coding: utf-8 -*-
"""Espera al run del workflow 'Chollos mascotas' (no Pages) y resume el resultado."""
import time
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"


def pedir(url, **kw):
    for _ in range(5):
        try:
            return requests.get(url, headers=h, timeout=25, **kw)
        except requests.RequestException:
            time.sleep(15)
    return None


for intento in range(90):
    r = pedir(raiz + "/actions/workflows/chollos.yml/runs?per_page=1")
    if r is None:
        continue
    run = r.json()["workflow_runs"][0]
    if run["status"] == "completed":
        print("RESULTADO:", run["status"], "/", run.get("conclusion"))
        print("inicio:", run["created_at"], "| fin:", run["updated_at"])
        jobs = pedir(f"{raiz}/actions/runs/{run['id']}/jobs")
        if jobs:
            for job in jobs.json()["jobs"]:
                for st in job.get("steps", []):
                    print(f"  {st['name']}: {st.get('conclusion')}")
        break
    time.sleep(40)
else:
    print("sigue en curso tras 60 minutos")
