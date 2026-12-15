# -*- coding: utf-8 -*-
"""Commits que tocan tech.yml."""
from pathlib import Path

import requests
import yaml

c = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))["github"]
h = {"Authorization": f"Bearer {c['token']}", "Accept": "application/vnd.github+json",
     "User-Agent": "chollos"}
raiz = f"https://api.github.com/repos/{c['owner']}/{c['repo']}"

r = requests.get(f"{raiz}/commits", params={"path": ".github/workflows/tech.yml",
                                            "per_page": 10}, headers=h, timeout=20)
for x in r.json():
    print(x["commit"]["committer"]["date"], "|", x["commit"]["message"][:60])
