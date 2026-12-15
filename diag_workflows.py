# -*- coding: utf-8 -*-
"""Estado de todos los workflows del repo."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.get(f"{raiz}/actions/workflows", headers=h, timeout=20).json()
for w in r.get("workflows", []):
    print(f"{w['name']:<24} state={w['state']:<10} {w['path']}")

print("\n-- tech.yml runs (todas las ramas) --")
r = requests.get(f"{raiz}/actions/workflows/tech.yml/runs?per_page=30",
                 headers=h, timeout=20).json()
print("total:", r.get("total_count"))
for x in r.get("workflow_runs", [])[:10]:
    print(x["created_at"], x["event"], x["status"], x.get("conclusion"))
