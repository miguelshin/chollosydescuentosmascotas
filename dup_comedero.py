# -*- coding: utf-8 -*-
"""Comprueba en Chollometro un comedero automático de AliExpress."""
import time

import puente

time.sleep(4)
for q in ("comedero automatico gato", "comedero automatico mascotas"):
    r = puente.enviar("buscar_chollo", q=q)
    filas = r.get("data") or []
    print(f"\n== {q} ({len(filas)}) ==")
    for f in filas[:6]:
        print("   ", f["t"][:85])
