# -*- coding: utf-8 -*-
"""Depuración rápida: ¿qué devuelven Amazon y las woo en este momento?"""
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

# Amazon
r = requests.get("https://www.amazon.es/s?k=robot+aspirador", headers=HEADERS, timeout=20)
soup = BeautifulSoup(r.text, "html.parser")
cards = soup.select('div[data-component-type="s-search-result"]')
print(f"AMAZON: HTTP {r.status_code} | cards={len(cards)} | "
      f"'captcha'={'captcha' in r.text.lower()} | len={len(r.content)}")
if cards:
    c = cards[0]
    h2 = c.select_one("h2")
    p = c.select_one(".a-price .a-offscreen")
    print("  ejemplo:", (h2.get_text()[:60] if h2 else None), "|", (p.get_text() if p else None))

# Woo
for name, url in [
    ("tiendanimal", "https://www.tiendanimal.es/?s=pienso"),
    ("kiwoko", "https://www.kiwoko.com/?s=pienso"),
    ("barakaldo", "https://barakaldotiendaveterinaria.es/?s=pienso"),
]:
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")
        lis = soup.select("li.product, ul.products li")
        precios = soup.select(".price")
        print(f"{name}: HTTP {r.status_code} | li.product={len(lis)} | .price={len(precios)} | len={len(r.content)}")
        if lis:
            t = lis[0].select_one(".woocommerce-loop-product__title, h2, .product-title")
            p = lis[0].select_one(".price")
            print("   ej:", (t.get_text()[:50] if t else None), "|", (p.get_text() if p else None))
        elif precios:
            print("   (hay .price pero no li.product) ej:", precios[0].get_text()[:80])
    except Exception as e:
        print(f"{name}: ERROR {type(e).__name__}: {e}")
