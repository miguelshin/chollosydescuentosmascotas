# -*- coding: utf-8 -*-
"""Ver qué estructura de enlaces de producto tienen tiendanimal y kiwoko."""
import re
import requests
from bs4 import BeautifulSoup
import finder

H = dict(finder.HEADERS)
for name, url in [("tiendanimal", "https://www.tiendanimal.es/?s=pienso"),
                  ("kiwoko", "https://www.kiwoko.com/?s=pienso")]:
    r = requests.get(url, headers=H, timeout=20)
    soup = BeautifulSoup(r.text, "html.parser")
    hrefs = [a.get("href", "") for a in soup.find_all("a", href=True)]
    # frecuencia de "patrón de primer segmento"
    segs = {}
    for h in hrefs:
        m = re.match(r"https?://[^/]+(/[^/?#]+)", h)
        if m:
            segs[m.group(1)] = segs.get(m.group(1), 0) + 1
    top = sorted(segs.items(), key=lambda x: -x[1])[:12]
    print(f"\n== {name} == enlaces={len(hrefs)}")
    for s, n in top:
        print(f"   {s:35} {n}")
    # ¿hay texto de precio en el HTML?
    euros = re.findall(r"[\d.,]+\s?€", r.text)
    print("   precios en texto:", len(euros), euros[:5])
    # tarjetas: mira clases que contengan 'product' o 'item'
    classes = {}
    for tag in soup.find_all(True):
        for c in tag.get("class", []):
            if re.search(r"product|item|card|articulo", c, re.I):
                classes[c] = classes.get(c, 0) + 1
    print("   clases tipo producto:", sorted(classes.items(), key=lambda x: -x[1])[:10])
