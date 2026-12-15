# -*- coding: utf-8 -*-
"""Qué versión de tech.yml hay en GitHub y cuándo se actualizó."""
import base64
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

repo = requests.get(raiz, headers=h, timeout=20).json()
print("default branch:", repo.get("default_branch"), "| private:", repo.get("private"))

r = requests.get(f"{raiz}/contents/.github/workflows/tech.yml", headers=h, timeout=20)
print("status:", r.status_code)
d = r.json()
if "content" in d:
    texto = base64.b64decode(d["content"]).decode("utf-8")
    print("sha:", d.get("sha"))
    print(texto[:800])
else:
    print(d)

runs = requests.get(f"{raiz}/actions/runs?per_page=5", headers=h, timeout=20).json()
for x in runs.get("workflow_runs", []):
    print("run:", x["name"], "|", x["event"], "|", x["created_at"], "|", x.get("conclusion"))
