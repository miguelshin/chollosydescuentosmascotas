# -*- coding: utf-8 -*-
"""Lee la ficha de un producto de Amazon y extrae los datos para Chollometro."""
import re

import finder
from bs4 import BeautifulSoup

URL = ("https://www.amazon.es/CMF-Auriculares-inal%C3%A1mbricos-"
       "Cancelaci%C3%B3n-micr%C3%B3fonos/dp/B0F5B56X84")

r = finder.fetch(URL)
print("HTTP", r.status_code, "| bytes", len(r.content))
html = r.text

if len(r.content) < 100_000:
    print("bloqueado, probando navegador...")
    import browser
    html = browser.fetch_html(URL, esperar="#productTitle")

soup = BeautifulSoup(html, "html.parser")

titulo = soup.select_one("#productTitle")
print("\nTÍTULO:", (titulo.get_text(" ", strip=True) if titulo else None))

for sel, etiqueta in [
    ("span.a-price span.a-offscreen", "precio"),
    ("span.a-price[data-a-strike='true'] span.a-offscreen", "tachado"),
    ("#corePrice_feature_div .a-offscreen", "core"),
]:
    for el in soup.select(sel)[:4]:
        print(f"{etiqueta:9}: {el.get_text(strip=True)}")

for el in soup.select("#corePriceDisplay_desktop_feature_div .a-text-price span.a-offscreen")[:3]:
    print("tachado2 :", el.get_text(strip=True))

valor = soup.select_one("#acrPopover")
print("valoración:", valor.get("title") if valor else None)
opiniones = soup.select_one("#acrCustomerReviewText")
print("opiniones :", opiniones.get_text(strip=True) if opiniones else None)

promo = soup.select_one("#promoPriceBlockMessage, #couponBadge, .promoPriceBlockMessage")
print("promo     :", promo.get_text(" ", strip=True)[:120] if promo else None)

for el in soup.select("#feature-bullets li")[:5]:
    print("  -", el.get_text(" ", strip=True)[:120])
