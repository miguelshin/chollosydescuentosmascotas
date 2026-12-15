# -*- coding: utf-8 -*-
"""Sincroniza el clon local con GitHub: pull y reset al main remoto."""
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
url = f"https://x-access-token:{c['token']}@github.com/{c['owner']}/{c['repo']}.git"

try:
    res = porcelain.pull("data/_repo_push", url, b"refs/heads/main")
    print("pull:", str(res)[:120])
except Exception as e:
    print("pull aviso:", type(e).__name__, str(e)[:120])

repo = Repo("data/_repo_push")
print("remoto:", remote[:8], "| local:", repo.head().decode()[:8])
try:
    porcelain.reset("data/_repo_push", "hard", remote.encode())
    print("clon puesto en el remoto:", remote[:8])
except Exception as e:
    print("reset falló:", type(e).__name__, str(e)[:120])
