# -*- coding: utf-8 -*-
"""Estado del despliegue de GitHub Pages y comprobación local vs remoto."""
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
gh = cfg["github"]
h = {"Authorization": f"Bearer {gh['token']}", "User-Agent": "check"}
raiz = f"https://api.github.com/repos/{gh['owner']}/{gh['repo']}"

r = requests.get(f"{raiz}/pages", headers=h, timeout=20)
print("pages:", r.status_code, r.json().get("status") if r.status_code == 200 else r.text[:120])

r = requests.get(f"{raiz}/pages/builds/latest", headers=h, timeout=20)
if r.status_code == 200:
    b = r.json()
    print("último build:", b.get("status"), "| commit:", b.get("commit"), "| error:", b.get("error"))
else:
    print("builds:", r.status_code, r.text[:120])

# local
p = Path("site/oferta/e5e0d128c2cf.html")
if p.exists():
    print("local lleva el tag:", "chollosydes08-21" in p.read_text(encoding="utf-8"))

# remoto
url = f"https://{gh['owner'].lower()}.github.io/{gh['repo']}/oferta/e5e0d128c2cf.html"
rr = requests.get(url, timeout=20)
print("remoto HTTP:", rr.status_code, "| lleva el tag:", "chollosydes08-21" in rr.text)
