# -*- coding: utf-8 -*-
"""Descubre la URL de publicación de Chollometro y sus enlaces internos."""
import re

import finder

r = finder.fetch("https://www.chollometro.com/")
print("HTTP", r.status_code, len(r.content))
if r.status_code == 200:
    links = set(re.findall(r'href="([^"]+)"', r.text))
    claves = ("nuevo", "publicar", "submit", "nueva-oferta", "nuevo-hilo",
              "publicar-oferta", "chollos/nuevo")
    for l in sorted(links):
        if any(k in l.lower() for k in claves):
            print("  ", l)
    print("\nprimeros enlaces del menú:")
    for l in sorted(links)[:20]:
        print("  ", l[:90])
