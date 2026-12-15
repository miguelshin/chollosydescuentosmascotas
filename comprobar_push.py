# -*- coding: utf-8 -*-
"""Comprueba si el clon local va por delante de GitHub y lo empuja."""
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
local = repo.head().decode()
print("remoto:", remote[:8], "| local:", local[:8])
if local != remote:
    url = f"https://x-access-token:{c['token']}@github.com/{c['owner']}/{c['repo']}.git"
    res = porcelain.push("data/_repo_push", url, b"refs/heads/main")
    print("push:", str(res)[:160])
else:
    print("al día")
