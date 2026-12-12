# -*- coding: utf-8 -*-
"""Inspección detallada de la ficha de Kiwoko: precios, promos y unidades."""
import re

import finder
from bs4 import BeautifulSoup

url = ("https://www.kiwoko.com/perros/comida-para-perros/pienso-seco-para-perros/"
       "pienso-natural/true-origins-wild-adult-pacific-salmon-pienso-para-perros/"
       "TRU70953_M.html")

r = finder.fetch(url)
soup = BeautifulSoup(r.text, "html.parser")
texto = soup.get_text(" ", strip=True)
texto_limpio = re.sub(r"\s+", " ", texto)

print("=== frases clave ===")
for frase in ["2ª unidad", "2ª ud", "segunda unidad", "2x1", "3x2", "2x3",
              "suscripción", "suscripcion", "recuerda", "ahorra", "descuento",
              "oferta", "pack", "unidad"]:
    for m in re.finditer(frase, texto_limpio, re.I):
        ini = max(0, m.start() - 90)
        print(f"  [{frase}] ...{texto_limpio[ini:m.end() + 110]}...")
        break

print("\n=== bloque de precio principal ===")
for sel in ['.product-price', '[class*="product-price"]', '[class*="price"]']:
    for el in soup.select(sel)[:4]:
        print(f"  {sel}: {el.get_text(' ', strip=True)[:120]!r}")

print("\n=== JSON-LD Product ===")
import json
for b in soup.find_all("script", type="application/ld+json"):
    try:
        d = json.loads(b.string or "")
    except Exception:
        continue
    for it in (d if isinstance(d, list) else [d]):
        if isinstance(it, dict) and it.get("@type") in ("Product", "Offer"):
            print("  nombre:", str(it.get("name"))[:70])
            of = it.get("offers")
            if isinstance(of, list):
                for o in of:
                    print("   offer:", o.get("price"), o.get("priceCurrency"),
                          "|", str(o.get("priceSpecification"))[:120])
            elif of:
                print("   offers:", json.dumps(of)[:300])

print("\n=== precios con su contexto en la ficha ===")
for m in list(re.finditer(r"\d+[.,]\d{2}\s*€", texto_limpio))[:10]:
    ini = max(0, m.start() - 70)
    print("  ...", texto_limpio[ini:m.end() + 40])
