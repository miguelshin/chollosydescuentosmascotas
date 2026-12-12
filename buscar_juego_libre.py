# -*- coding: utf-8 -*-
"""Busca un juego de Switch en AliExpress que NO esté ya en Chollometro."""
import time

import finder
import puente

CONSULTAS = ["nintendo switch juego", "juego nintendo switch fisico",
             "switch game", "nintendo switch fisico", "juegos switch"]

print("esperando al navegador...")
time.sleep(10)

vistos = set()
for q in CONSULTAS:
    slug = q.replace(" ", "-")
    deals, err = finder.buscar_aliexpress(
        {"busqueda": "https://es.aliexpress.com/w/wholesale-{q}.html"}, slug)
    if err:
        print(f"{q}: {err}")
    for d in deals:
        desc = d.get("descuento") or 0
        if desc < 20:
            continue
        t = d["titulo"].lower()
        if "switch" not in t or "fc 27" in t:
            continue
        clave = t[:45]
        if clave in vistos:
            continue
        vistos.add(clave)

        consulta = " ".join(d["titulo"].split()[:4])
        r = puente.enviar("buscar_chollo", q=consulta)
        titulos = [x.get("t", "").lower() for x in (r.get("data") or [])]
        palabras = [w for w in t.split() if len(w) > 3][:3]
        existe = any(all(p in tit for p in palabras) for tit in titulos)

        print(f"{'EXISTE' if existe else 'LIBRE '} -{desc}% {d['precio']:>7.2f} € "
              f"| {d['titulo'][:65]}")
        if not existe:
            print("   URL:", d["url"])
            print("   IMAGEN:", d.get("imagen"))
