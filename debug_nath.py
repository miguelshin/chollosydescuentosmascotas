# -*- coding: utf-8 -*-
"""Inspecciona las variantes y promociones de una ficha de Kiwoko."""
import json
import re
from pathlib import Path

import finder
from bs4 import BeautifulSoup

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
x = next(o for o in d if o["tienda"] == "kiwoko"
         and "Nath Adult Sterilised Pollo" in o["titulo"])
print("URL:", x["url"][:100])
print("precio guardado:", x["precio"], "| formato:", x.get("formato"), "| promo:", x.get("promo"))

r = finder.fetch(x["url"])
soup = BeautifulSoup(r.text, "html.parser")

print("\n== aria-labels con tamaño ==")
for el in soup.select("[aria-label]"):
    aria = el.get("aria-label") or ""
    if re.search(r"\d\s*(kg|g)\b", aria) and "€" in aria:
        print("  ", aria[:160])
