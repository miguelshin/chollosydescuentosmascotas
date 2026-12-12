# -*- coding: utf-8 -*-
"""Ver texto crudo de los elementos de precio de MediaMarkt."""
from bs4 import BeautifulSoup
import finder

r = finder.fetch("https://www.mediamarkt.es/es/search.html?query=robot%20aspirador")
soup = BeautifulSoup(r.text, "html.parser")

h3s = soup.select('h3[data-test="product-list-item-link_mp"]')
print("h3 tarjetas:", len(h3s))

precios = soup.select('[data-test="cofr-price mms-price"]')
print("precios:", len(precios))
for p in precios[:6]:
    print("  precio crudo:", repr(p.get_text(" ", strip=True))[:120])

strikes = soup.select('[data-test*="strike-price"]')
print("strikes:", len(strikes))
for s in strikes[:6]:
    print("  strike crudo:", repr(s.get_text(" ", strip=True))[:120], "| test=", s.get("data-test"))

# ¿Cuántos bloques tienen precio sin h3?
print("\n-- recuento de enlaces a producto --")
print(len(soup.select('a[href*="/es/product/"]')))
