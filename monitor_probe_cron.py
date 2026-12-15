# -*- coding: utf-8 -*-
"""Espera a ver si GitHub dispara probe_cron.yml por schedule."""
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

print("inicio:", datetime.now(timezone.utc).strftime("%H:%M:%S"), "UTC", flush=True)
vistos = set()
for i in range(40):          # hasta ~20 min
    time.sleep(30)
    try:
        runs = requests.get(f"{raiz}/actions/workflows/probe_cron.yml/runs?per_page=5",
                            headers=h, timeout=20).json().get("workflow_runs", [])
    except Exception as e:
        print("  error consulta:", type(e).__name__, flush=True)
        continue
    for r in runs:
        if r["id"] in vistos:
            continue
        vistos.add(r["id"])
        print("NUEVO RUN:", r["created_at"], r["event"], r["status"],
              r.get("conclusion"), flush=True)
    if any(r["event"] == "schedule" for r in runs):
        print("¡El schedule ha funcionado!", flush=True)
        break
print("fin:", datetime.now(timezone.utc).strftime("%H:%M:%S"), "UTC", flush=True)
