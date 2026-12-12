# -*- coding: utf-8 -*-
"""Diagnóstico del endpoint de árboles de GitHub."""
import base64
import json
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
gh = cfg["github"]
h = {"Authorization": f"Bearer {gh['token']}",
     "Accept": "application/vnd.github+json",
     "X-GitHub-Api-Version": "2022-11-28"}
raiz = f"https://api.github.com/repos/{gh['owner']}/{gh['repo']}"

r = requests.get(f"{raiz}/git/ref/heads/main", headers=h, timeout=20)
print("ref:", r.status_code)
head = r.json()["object"]["sha"]
r = requests.get(f"{raiz}/git/commits/{head}", headers=h, timeout=20)
print("commit:", r.status_code)
base = r.json()["tree"]["sha"]
print("base_tree:", base[:12])

# blob de prueba
r = requests.post(f"{raiz}/git/blobs", headers=h,
                  json={"content": base64.b64encode(b"prueba").decode(),
                        "encoding": "base64"}, timeout=20)
print("blob:", r.status_code)
sha = r.json().get("sha")

# árbol mínimo
payload = {"base_tree": base, "tree": [
    {"path": "_prueba_tree.txt", "mode": "100644", "type": "blob", "sha": sha}]}
r = requests.post(f"{raiz}/git/trees", headers=h, json=payload, timeout=30)
print("tree:", r.status_code, r.text[:250])

# árbol con una eliminación
payload2 = {"base_tree": base, "tree": [
    {"path": "README.md", "mode": "100644", "type": "blob", "sha": None}]}
r = requests.post(f"{raiz}/git/trees", headers=h, json=payload2, timeout=30)
print("tree con borrado:", r.status_code, r.text[:250])
