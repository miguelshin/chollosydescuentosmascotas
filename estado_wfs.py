# -*- coding: utf-8 -*-
"""Estado de los dos workflows nuevos."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

for wf in ("diario.yml", "publicar.yml"):
    r = requests.get(f"{raiz}/actions/workflows/{wf}/runs?per_page=4",
                     headers=h, timeout=20).json()
    print(f"== {wf}")
    for run in r.get("workflow_runs", []):
        print(f"   {run['created_at'][:16]}  {run['status']:<10} "
              f"{str(run.get('conclusion'))}")
