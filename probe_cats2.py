# -*- coding: utf-8 -*-
"""Busca categorías de precioreal para juegos de mesa, bebidas y pañales."""
import re

import finder

r = finder.fetch("https://www.precioreal.com/comparador/categorias", timeout=30)
cats = sorted(set(re.findall(r'href="(/comparador/categorias/[a-z0-9-]+)"', r.text)))
print("total:", len(cats))
for c in cats:
    if any(w in c for w in ("mesa", "cerveza", "refresco", "panal", "pañal", "bebida",
                            "aliment", "pa-", "cafe", "agua", "zumo", "limpieza",
                            "higiene", "bebe", "bebé", "infantil", "juguete")):
        print("  *", c)
