# -*- coding: utf-8 -*-
"""Lanza una pasada completa ahora mismo, aunque esté en horario nocturno."""
import proponer
import vigilar_ofertas as v

v.en_silencio = lambda *a, **k: False   # el usuario lo ha pedido expresamente
if not v.tomar_bloqueo():
    print("ya hay una pasada en marcha")
    raise SystemExit(0)
try:
    token, chat = proponer.cargar_cfg()
    v.pasada(token, chat)
finally:
    v.soltar_bloqueo()
