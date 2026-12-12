# -*- coding: utf-8 -*-
"""Espera al último run, tolerando cortes de red."""
import time
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"


def con_reintentos(fn, intentos=5, espera=20):
    for i in range(intentos):
        try:
            return fn()
        except requests.RequestException as e:
            print(f"  red: {type(e).__name__} (reintento {i + 1}/{intentos})")
            time.sleep(espera)
    return None


for intento in range(120):
    r = con_reintentos(lambda: requests.get(
        raiz + "/actions/runs?per_page=1", headers=h, timeout=20))
    if r is None:
        continue
    run = r.json()["workflow_runs"][0]
    if run["status"] == "completed":
        print("RESULTADO:", run["status"], "/", run.get("conclusion"))
        print("inicio:", run["created_at"], "| fin:", run["updated_at"])
        jobs = con_reintentos(lambda: requests.get(
            f"{raiz}/actions/runs/{run['id']}/jobs", headers=h, timeout=20))
        if jobs:
            for job in jobs.json()["jobs"]:
                for st in job.get("steps", []):
                    print(f"  {st['name']}: {st.get('conclusion')}")
        break
    print(f"en curso... ({intento + 1})")
    time.sleep(45)
