# -*- coding: utf-8 -*-
"""Busca el precio tachado (precio habitual) en Kiwoko: tarjeta y ficha."""
import re

import finder
from bs4 import BeautifulSoup

# --- tarjeta de la página de promociones ---
r = finder.fetch("https://www.kiwoko.com/promociones")
soup = BeautifulSoup(r.text, "html.parser")
cards = soup.select(".isk-product-card")
print(f"tarjetas: {len(cards)}")

for card in cards[:3]:
    print("\n--- tarjeta:", card.get("data-product-name", "")[:60])
    bloque = card.select_one(".isk-product-card__prices")
    if bloque:
        print("  texto precios:", re.sub(r"\s+", " ", bloque.get_text(" ", strip=True))[:200])
    for el in card.select('[class*="old"], [class*="before"], del, s, [class*="strike"]'):
        print(f"  tachado <{el.name} class={el.get('class')}>:", el.get_text(" ", strip=True)[:60])
    for el in card.select('[data-old-price], [data-price-old], [data-pvp]'):
        print("  attr:", el.attrs)

# --- ficha de un producto con descuento directo ---
url = ("https://www.kiwoko.com/perros/comida-para-perros/pienso-seco-para-perros/"
       "pienso-natural/true-origins-wild-adult-pacific-salmon-pienso-para-perros/"
       "TRU70953_M.html")
r = finder.fetch(url)
soup = BeautifulSoup(r.text, "html.parser")
print("\n=== ficha producto ===")
for pat in ["precio habitual", "precio anterior", "pvp", "antes"]:
    for m in re.finditer(pat, soup.get_text(" ", strip=True), re.I):
        i = max(0, m.start() - 80)
        print(f"  [{pat}]", re.sub(r"\s+", " ", soup.get_text(" ", strip=True)[i:m.end() + 120]))
        break
for el in soup.select("del, s, [class*='old-price'], [class*='price-old'], [class*='strike']"):
    print(f"  tachado <{el.name} class={el.get('class')}>:", el.get_text(" ", strip=True)[:60])
