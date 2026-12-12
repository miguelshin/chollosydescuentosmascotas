# -*- coding: utf-8 -*-
"""Juegos de Switch en tienda española (PcComponentes) que no estén en Chollometro."""
import time

import finder
import puente

CONSULTAS = ["juego nintendo switch", "nintendo switch juego", "switch juego"]
EXCLUIR = ("consola", "mando", "joy-con", "funda", "cargador", "amiibo",
           "tarjeta micro", "estuche", "pro controller")

time.sleep(6)
vistos = set()
for q in CONSULTAS:
    deals, err = finder.buscar_pccomponentes(
        {"busqueda": "https://www.pccomponentes.com/buscar/?query={q}"}, q)
    if err:
        print(f"{q}: {err}")
    for d in deals:
        t = d["titulo"].lower()
        if "switch" not in t or any(x in t for x in EXCLUIR):
            continue
        desc = d.get("descuento") or 0
        if desc < 20 or d["precio"] > 70:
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

        print(f"{'EXISTE' if existe else 'LIBRE '} -{desc}% {d['precio']:>6.2f} "
              f"(antes {d.get('precio_anterior')}) | {d['titulo'][:58]}")
        if not existe:
            print("   ", d["url"])
