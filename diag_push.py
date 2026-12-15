# -*- coding: utf-8 -*-
"""Rebobina el clon local hasta el main real de GitHub y vuelve a subir."""
from pathlib import Path

import requests
import yaml
from dulwich import porcelain
from dulwich.repo import Repo

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

remote = requests.get(f"{raiz}/commits/main", headers=h, timeout=20).json()["sha"]
print("main en GitHub:", remote[:8])

repo = Repo("data/_repo_push")
head = repo.head()
print("HEAD local:", head[:8].decode(), "| remoto:", remote[:8])
if head != remote.encode():
    porcelain.reset("data/_repo_push", "hard", remote.encode())
    print("clon rebobinado a", remote[:8])
