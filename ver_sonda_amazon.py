# -*- coding: utf-8 -*-
"""Lanza probe_amazon.yml, espera y muestra las líneas REQ/FINDER/PW."""
import time
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.post(f"{raiz}/actions/workflows/probe_amazon.yml/dispatches", headers=h,
                  json={"ref": c.get("branch", "main")}, timeout=20)
print("dispatch:", r.status_code)
if r.status_code not in (200, 204):
    print(r.text[:200])
    raise SystemExit(1)

run_id = None
for _ in range(30):
    time.sleep(5)
    runs = requests.get(f"{raiz}/actions/workflows/probe_amazon.yml/runs?per_page=1",
                        headers=h, timeout=20).json().get("workflow_runs", [])
    if runs:
        run_id = runs[0]["id"]
        if runs[0]["status"] == "completed":
            break
print("run:", run_id)

job = None
for _ in range(60):
    jobs = requests.get(f"{raiz}/actions/runs/{run_id}/jobs", headers=h,
                        timeout=20).json().get("jobs", [])
    if jobs and jobs[0]["status"] == "completed":
        job = jobs[0]
        break
    time.sleep(5)
if not job:
    print("sin terminar")
    raise SystemExit(0)
print("job:", job["status"], "/", job.get("conclusion"))
log = requests.get(f"{raiz}/actions/jobs/{job['id']}/logs", headers=h,
                   timeout=60).text
for linea in log.splitlines():
    limpio = linea.split("Z ", 1)[-1].strip()
    if limpio.startswith(("REQ ", "FINDER ", "PW ")) or "ERROR" in limpio:
        print("  ", limpio[:170])
