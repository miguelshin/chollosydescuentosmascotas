# -*- coding: utf-8 -*-
"""Cambia GitHub Pages para servir desde /docs y comprueba el resultado."""
import time
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
gh = cfg["github"]
h = {"Authorization": f"Bearer {gh['token']}",
     "Accept": "application/vnd.github+json",
     "X-GitHub-Api-Version": "2022-11-28"}
raiz = f"https://api.github.com/repos/{gh['owner']}/{gh['repo']}"

r = requests.put(f"{raiz}/pages", headers=h,
                 json={"source": {"branch": gh.get("branch", "main"),
                                  "path": "/docs"}}, timeout=30)
print("Pages:", r.status_code, r.text[:200])

if r.status_code in (200, 201, 204):
    base = f"https://{gh['owner'].lower()}.github.io/{gh['repo']}/"
    for i in range(12):
        time.sleep(10)
        try:
            rr = requests.get(base, timeout=20)
            print(f"  intento {i + 1}: HTTP {rr.status_code} · {len(rr.content)} bytes")
            if rr.status_code == 200 and "MASCOTAS" in rr.text.upper():
                print("  ✅ sirviendo el blog nuevo")
                break
        except Exception as e:
            print(f"  intento {i + 1}: {type(e).__name__}")
