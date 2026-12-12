# -*- coding: utf-8 -*-
"""¿Qué señales de descuento da Amazon en las tarjetas?"""
import re
from bs4 import BeautifulSoup
import finder

r = finder.fetch("https://www.amazon.es/s?k=pienso+perro")
soup = BeautifulSoup(r.text, "html.parser")
cards = soup.select('div[data-component-type="s-search-result"]')
print("tarjetas:", len(cards))

senales = {"PVPR": 0, "Ahorra": 0, "porcentaje": 0, "precio_tachado": 0}
for c in cards:
    t = c.get_text(" ", strip=True)
    if "PVPR" in t:
        senales["PVPR"] += 1
    if re.search(r"Ahorra", t):
        senales["Ahorra"] += 1
    if re.search(r"-\d{1,2}\s?%", t):
        senales["porcentaje"] += 1
    if c.select_one(".a-text-price"):
        senales["precio_tachado"] += 1
print(senales)

# ejemplo con texto tachado
for c in cards:
    tv = c.select_one(".a-text-price")
    if tv:
        h2 = c.select_one("h2")
        print("\nej:", (h2.get_text()[:50] if h2 else ""))
        print("   anterior:", tv.get_text(" ", strip=True)[:40])
        act = c.select_one(".a-price .a-offscreen")
        print("   actual:", act.get_text() if act else None)
        txt = c.get_text(" ", strip=True)
        print("   señales:", [x for x in re.findall(r"(?:Ahorra|PVPR)[^.]{0,30}|-\d{1,2}\s?%", txt)][:3])
        break
