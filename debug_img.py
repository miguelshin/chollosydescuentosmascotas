# -*- coding: utf-8 -*-
"""Comprobar de dónde sacar la imagen en cada tienda."""
import finder
from bs4 import BeautifulSoup

# Amazon
r = finder.fetch("https://www.amazon.es/s?k=pienso+perro")
soup = BeautifulSoup(r.text, "html.parser")
c = soup.select_one('div[data-component-type="s-search-result"]')
if c:
    img = c.select_one("img.s-image")
    print("amazon:", img.get("src")[:100] if img else None)

# MediaMarkt
r = finder.fetch("https://www.mediamarkt.es/es/search.html?query=freidora%20aire")
soup = BeautifulSoup(r.text, "html.parser")
a = soup.select_one('a[href*="/es/product/"]')
nodo = a
for _ in range(8):
    nodo = nodo.parent
    if nodo is None:
        break
    img = nodo.select_one("img")
    if img and img.get("src"):
        print("mediamarkt:", img.get("src")[:100])
        break

# Iskaypet
r = finder.fetch("https://www.tiendanimal.es/ofertas")
soup = BeautifulSoup(r.text, "html.parser")
c = soup.select_one(".isk-product-card")
if c:
    img = c.select_one("img")
    print("iskaypet attrs:", {k: str(v)[:70] for k, v in img.attrs.items()} if img else None)

# PcComponentes
import browser
html = browser.fetch_html("https://www.pccomponentes.com/buscar/?query=freidora+aire",
                          esperar="a[data-product-name]")
soup = BeautifulSoup(html, "html.parser")
a = soup.select_one("a[data-product-name]")
nodo = a
for _ in range(6):
    nodo = nodo.parent
    if nodo is None:
        break
    img = nodo.select_one("img")
    if img and (img.get("src") or img.get("data-src")):
        print("pccomponentes:", (img.get("src") or img.get("data-src"))[:100])
        break
