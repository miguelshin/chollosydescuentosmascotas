# -*- coding: utf-8 -*-
"""Prepara el cupón de True Origins (2ª unidad al 50% en Kiwoko)."""
import json
from pathlib import Path

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
x = next(o for o in d if o["tienda"] == "kiwoko"
         and "True Origins Wild Adult Pacific Salm" in o["titulo"])

Path("data/cupon_link.json").write_text(
    json.dumps({"url": x["url"]}, ensure_ascii=False), encoding="utf-8")
print("url:", x["url"])
print("titulo:", x["titulo"])
