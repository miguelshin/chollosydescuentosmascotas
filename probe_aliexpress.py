# -*- coding: utf-8 -*-
"""Sonda de AliExpress: ¿se puede leer el buscador?"""
import re

import finder

urls = [
    "https://es.aliexpress.com/w/wholesale-pienso-perro.html",
    "https://es.aliexpress.com/wholesale?SearchText=pienso+perro",
    "https://www.aliexpress.com/w/wholesale-dog-food.html",
]

for u in urls:
    try:
        r = finder.fetch(u, timeout=25)
        txt = r.text
        print(f"\n{u[:60]} -> HTTP {r.status_code} · {len(r.content)} bytes")
        for marca in ("captcha", "punish", "slide", "robot"):
            if marca in txt.lower():
                print("  contiene:", marca)
        precios = len(re.findall(r"\d+[.,]\d{2}\s*€", txt))
        print("  precios en HTML:", precios)
        print("  ¿__INIT_DATA__?", "_dida_config_" in txt or "__INIT_DATA__" in txt)
    except Exception as e:
        print(f"{u[:60]} -> ERROR {type(e).__name__}")
