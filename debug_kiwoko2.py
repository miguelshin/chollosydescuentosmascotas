# -*- coding: utf-8 -*-
"""Inspecciona la ficha de un producto Kiwoko con descuento directo."""
import re

import finder
from bs4 import BeautifulSoup

# 1. localizar una tarjeta con descuento directo
r = finder.fetch("https://www.kiwoko.com/promociones")
soup = BeautifulSoup(r.text, "html.parser")

elegido = None
for card in soup.select(".isk-product-card"):
    badge = card.select_one(".isk-badge[data-label-content]")
    if not badge:
        continue
    etiqueta = badge.get("data-label-content", "")
    if "2ª" in etiqueta or "pack" in etiqueta.lower():
        continue
    if re.search(r"-\d{1,2}\s*%", etiqueta):
        elegido = (card.get("data-url"), card.get("data-product-name"),
                   card.select_one("[data-min-price]").get("data-min-price"), etiqueta)
        break

print("producto:", elegido[1][:60] if elegido else None)
print("precio tarjeta:", elegido[2] if elegido else None, "| badge:", elegido[3] if elegido else None)

if not elegido:
    raise SystemExit

# 2. ficha
r = finder.fetch(elegido[0])
html = r.text
soup = BeautifulSoup(html, "html.parser")
precio = elegido[2]

print("\n-- contextos del precio en la ficha --")
for m in list(re.finditer(re.escape(precio), html))[:6]:
    frag = html[max(0, m.start() - 500):m.start() + 300]
    frag = re.sub(r"\s+", " ", frag)
    print("  ...", frag[-500:][:400])
    print("  ---")

print("\n-- elementos con clase que sugiera precio anterior --")
for el in soup.select("[class*='old'], [class*='before'], [class*='strike'], del, s, [data-price-old]"):
    t = el.get_text(" ", strip=True)[:40]
    if t:
        print(f"  <{el.name} {el.get('class')}> {t!r}")
