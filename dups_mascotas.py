# -*- coding: utf-8 -*-
"""Comprueba duplicados de varios productos de mascotas en Chollometro."""
import time

import puente

CONSULTAS = ["furminator perros", "arena catit natural", "frontline pipetas perros",
             "fuente agua gatos", "cama perro grande"]

time.sleep(6)
for q in CONSULTAS:
    r = puente.enviar("buscar_chollo", q=q)
    if not r.get("ok"):
        print(f"{q}: error {r.get('error')}")
        continue
    filas = r.get("data") or []
    print(f"\n== {q} ({len(filas)} resultados) ==")
    for f in filas[:4]:
        print("   ", f["t"][:80])
