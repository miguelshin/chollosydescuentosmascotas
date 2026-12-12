# -*- coding: utf-8 -*-
"""Busca juegos concretos de Switch en AliExpress y comprueba duplicados."""
import time

import finder
import puente

JUEGOS = ["mario kart switch", "zelda switch", "pokemon switch",
          "mario party switch", "super mario wonder switch",
          "animal crossing switch"]

CLAVES = ("mario", "zelda", "pokemon", "animal crossing", "kirby", "metroid",
          "splatoon", "donkey kong", "luigi")

time.sleep(8)
vistos = set()
for q in JUEGOS:
    deals, err = finder.buscar_aliexpress(
        {"busqueda": "https://es.aliexpress.com/w/wholesale-{q}.html"},
        q.replace(" ", "-"))
    if err:
        print(f"{q}: {err}")
    for d in deals:
        t = d["titulo"].lower()
        if "switch" not in t or not any(k in t for k in CLAVES):
            continue
        desc = d.get("descuento") or 0
        if desc < 15:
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
              f"| {d['titulo'][:60]}")
        if not existe:
            print("   ", d["url"])
