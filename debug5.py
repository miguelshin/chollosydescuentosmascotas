# -*- coding: utf-8 -*-
"""Busca el marcado de precio dentro de las tarjetas Iskaypet."""
import re
import requests
from bs4 import BeautifulSoup
import finder

H = dict(finder.HEADERS)
r = requests.get("https://www.tiendanimal.es/ofertas", headers=H, timeout=20)
soup = BeautifulSoup(r.text, "html.parser")
card = soup.select_one(".isk-product-card")
html = str(card)

# 1) Contextos de precio dentro de la tarjeta
print("== precios dentro de la tarjeta ==")
for m in re.finditer(r"[\d.,]+\s?€|€\s?[\d.,]+", html):
    i = max(0, m.start() - 250)
    ctx = html[i:m.end() + 60].replace("\n", " ")
    print("  ...", ctx[-320:])
    print("  ---")

# 2) Selectores de clase con 'price' en la tarjeta
print("\n== clases con 'price' ==")
for tag in card.find_all(True):
    for c in tag.get("class", []):
        if "price" in c.lower():
            print(f"  <{tag.name} class='{c}'> -> {tag.get_text(' ', strip=True)[:80]}")

# 3) atributos data-* con precio
print("\n== atributos data con precio ==")
for m in set(re.findall(r'data-[a-z-]*price[a-z-]*="[^"]*"', html)):
    print("  ", m)
