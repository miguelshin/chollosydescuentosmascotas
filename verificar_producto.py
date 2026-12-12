# -*- coding: utf-8 -*-
"""Comprueba el precio actual de un producto en Kiwoko."""
import re

import finder
from bs4 import BeautifulSoup

url = ("https://www.kiwoko.com/perros/comida-para-perros/pienso-seco-para-perros/"
       "pienso-natural/true-origins-wild-adult-pacific-salmon-pienso-para-perros/"
       "TRU70953_M.html")

r = finder.fetch(url)
print("HTTP", r.status_code, "| bytes", len(r.content))
if r.status_code != 200:
    raise SystemExit

soup = BeautifulSoup(r.text, "html.parser")

# precio con descuento y precio anterior
for sel in ['[data-min-price]', '[itemprop="price"]', '.price', '[class*="price"]']:
    els = soup.select(sel)[:5]
    for el in els:
        txt = el.get_text(" ", strip=True)[:60]
        mp = el.get("data-min-price") or el.get("content")
        if txt or mp:
            print(f"  {sel:22} {txt!r}  attr={mp}")

# mensajes de disponibilidad
texto = soup.get_text(" ", strip=True).lower()
for frase in ["agotado", "no disponible", "sin stock", "añadir a la cesta",
              "comprar", "oferta", "descuento"]:
    if frase in texto:
        print(f"  contiene: {frase}")
