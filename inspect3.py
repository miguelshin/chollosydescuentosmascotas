# -*- coding: utf-8 -*-
"""Vuelca el JSON-LD crudo (recortado) de kiwoko, tiendanimal y zooplus."""
import json
from bs4 import BeautifulSoup

for name in ["kiwoko", "tiendanimal", "zooplus"]:
    with open(f"data/samples/{name}.html", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    print(f"\n===== {name} =====")
    for i, b in enumerate(soup.find_all("script", type="application/ld+json")[:2]):
        txt = (b.string or "").strip()
        print(f"-- bloque {i} ({len(txt)} chars) --")
        print(txt[:1200])
