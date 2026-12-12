# -*- coding: utf-8 -*-
"""Comprueba estructura del repo, Pages y workflows."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "User-Agent": "chk"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.get(raiz + "/contents/", headers=h, timeout=20)
print("raíz:", sorted(x["name"] for x in r.json()))

p = requests.get(raiz + "/pages", headers=h, timeout=20)
if p.status_code == 200:
    j = p.json()
    print("pages:", j.get("status"), "| source:", j.get("source"))

w = requests.get(raiz + "/actions/workflows", headers=h, timeout=20)
print("workflows:", [(x["name"], x["state"]) for x in w.json().get("workflows", [])])

l = requests.get(raiz + "/commits?per_page=2", headers=h, timeout=20)
for c2 in l.json():
    print("commit:", c2["sha"][:8], c2["commit"]["message"][:50])
