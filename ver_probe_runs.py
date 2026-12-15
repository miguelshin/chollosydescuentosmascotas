# -*- coding: utf-8 -*-
"""Runs recientes de probe_cron.yml y tech.yml."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

for wf in ("probe_cron.yml", "tech.yml"):
    try:
        r = requests.get(f"{raiz}/actions/workflows/{wf}/runs?per_page=6",
                         headers=h, timeout=20).json()
        print(wf, "| total:", r.get("total_count"))
        for x in r.get("workflow_runs", [])[:6]:
            print("  ", x["created_at"], x["event"], x["status"], x.get("conclusion"))
    except Exception as e:
        print(wf, "ERROR", type(e).__name__)
