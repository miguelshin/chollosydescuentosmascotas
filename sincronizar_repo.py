# -*- coding: utf-8 -*-
"""Pone el clon local al día con GitHub (sin perder los ficheros locales)."""
from pathlib import Path

import requests
import yaml
from dulwich import porcelain
from dulwich.repo import Repo

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"
remote = requests.get(f"{raiz}/commits/main", headers=h, timeout=20).json()["sha"]
repo = Repo("data/_repo_push")
print("remoto:", remote[:8], "| local:", repo.head().decode()[:8])
porcelain.reset("data/_repo_push", "hard", remote.encode())
print("clon puesto en el remoto:", remote[:8])
