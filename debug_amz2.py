# -*- coding: utf-8 -*-
"""Probar selectores de precio tachado correcto en Amazon."""
import re
from bs4 import BeautifulSoup
import finder

r = finder.fetch("https://www.amazon.es/s?k=pienso+perro")
soup = BeautifulSoup(r.text, "html.parser")
cards = soup.select('div[data-component-type="s-search-result"]')

ok = 0
for c in cards:
    strike = c.select_one('span.a-price[data-a-strike="true"] .a-offscreen')
    actual = c.select_one('span.a-price:not([data-a-strike]) .a-offscreen')
    a = finder.to_float(actual.get_text()) if actual else None
    b = finder.to_float(strike.get_text()) if strike else None
    if a and b and b > a:
        ok += 1
        if ok <= 6:
            h2 = c.select_one("h2")
            dto = round((1 - a / b) * 100)
            print(f"{a:>7}€ (antes {b:>7}€) -{dto:>2}% | {(h2.get_text()[:55] if h2 else '')}")
print(f"\ncon descuento real: {ok}/{len(cards)}")
