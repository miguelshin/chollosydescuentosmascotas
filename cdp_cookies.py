# -*- coding: utf-8 -*-
"""Conecta al Chrome abierto (CDP 9222) y acepta el aviso de cookies."""
from pathlib import Path

from playwright.sync_api import sync_playwright

SALIDA = Path(__file__).parent / "data"

with sync_playwright() as p:
    navegador = p.chromium.connect_over_cdp("http://localhost:9222")
    contexto = navegador.contexts[0]
    paginas = contexto.pages
    print("pestañas:", [pg.url[:70] for pg in paginas])

    page = next((pg for pg in paginas if "chollometro" in pg.url), paginas[-1])
    print("usando:", page.url[:80])

    aceptado = False
    for texto in ("Aceptar todo", "Aceptar", "Accept", "Acepto", "De acuerdo",
                  "Aceptar y continuar"):
        try:
            btn = page.get_by_role("button", name=texto).first
            if btn.is_visible(timeout=1000):
                btn.click(timeout=3000)
                print("click en:", texto)
                aceptado = True
                page.wait_for_timeout(1200)
                break
        except Exception:
            continue
    if not aceptado:
        # a veces es un enlace o div
        try:
            page.get_by_text("Aceptar todo", exact=False).first.click(timeout=2500)
            print("click por texto")
            aceptado = True
        except Exception:
            print("no encontré el botón de cookies")

    page.wait_for_timeout(1500)
    page.screenshot(path=str(SALIDA / "tras_cookies.png"))
    print("captura: data/tras_cookies.png")
    try:
        print("texto:", page.inner_text("body")[:200].replace("\n", " | "))
    except Exception:
        pass
