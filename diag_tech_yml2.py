# -*- coding: utf-8 -*-
"""Muestra el tech.yml real de GitHub, línea a línea."""
import base64
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.get(f"{raiz}/contents/.github/workflows/tech.yml", headers=h, timeout=20)
d = r.json()
texto = base64.b64decode(d["content"]).decode("utf-8")
print("sha:", d.get("sha"))
for i, l in enumerate(texto.splitlines()[:14], 1):
    print(f"{i:>2}: {l!r}")

runs = requests.get(f"{raiz}/actions/workflows/tech.yml/runs?per_page=5",
                    headers=h, timeout=20).json()
print("\nruns:", runs.get("total_count"))
for x in runs.get("workflow_runs", [])[:5]:
    print("  ", x["created_at"], x["event"], x.get("conclusion"))
