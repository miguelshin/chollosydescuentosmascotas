# -*- coding: utf-8 -*-
"""Detalle del último build de Pages."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "User-Agent": "x"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

j = requests.get(raiz + "/pages/builds/latest", headers=h, timeout=20).json()
print("status:", j.get("status"))
print("error :", j.get("error"))
print("commit:", str(j.get("commit"))[:10])

p = requests.get(raiz + "/pages", headers=h, timeout=20).json()
print("html_url:", p.get("html_url"))
print("build_type:", p.get("build_type"))
