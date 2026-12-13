# -*- coding: utf-8 -*-
"""Lanza un workflow manualmente: python lanzar_wf.py diario.yml"""
import sys
from pathlib import Path

import requests
import yaml

wf = sys.argv[1] if len(sys.argv) > 1 else "diario.yml"
c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.post(f"{raiz}/actions/workflows/{wf}/dispatches", headers=h,
                  json={"ref": c.get("branch", "main")}, timeout=20)
print(wf, "->", r.status_code)
if r.status_code not in (200, 204):
    print(r.text[:200])
