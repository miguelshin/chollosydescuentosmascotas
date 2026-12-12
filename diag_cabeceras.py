# -*- coding: utf-8 -*-
"""Muestra las cabeceras que devuelve GitHub al intentar escribir."""
import base64
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
gh = cfg["github"]
h = {"Authorization": f"Bearer {gh['token']}",
     "Accept": "application/vnd.github+json", "User-Agent": "diag"}

url = f"https://api.github.com/repos/{gh['owner']}/{gh['repo']}/contents/_diag.txt"
r = requests.put(url, headers=h, timeout=20,
                 json={"message": "x", "content": base64.b64encode(b"x").decode()})

print("status:", r.status_code)
for k, v in r.headers.items():
    kl = k.lower()
    if any(x in kl for x in ("perm", "scope", "oauth", "accepted", "request-id")):
        print(f"{k}: {v}")

# qué token ve GitHub
me = requests.get("https://api.github.com/user", headers=h, timeout=20)
print("\nx-oauth-scopes:", me.headers.get("x-oauth-scopes", "(ninguno)"))
print("token type:", "clásico" if gh["token"].startswith("ghp_") else "fine-grained")
