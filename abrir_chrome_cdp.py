# -*- coding: utf-8 -*-
"""
Abre Chrome con perfil propio y depuración remota (puerto 9222).
No navega ni cierra: se queda abierto hasta que lo cierres tú.

Con esto, otro script puede conectarse a ESA ventana ya logueada.

Uso: python abrir_chrome_cdp.py
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PERFIL = Path(__file__).parent / "data" / "perfil_chrome_cdp"
PERFIL.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(PERFIL),
        headless=False,
        channel="chrome",
        viewport=None,
        args=[
            "--remote-debugging-port=9222",
            "--disable-blink-features=AutomationControlled",
            "--start-maximized",
        ],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        page.goto("https://www.chollometro.com/login", wait_until="domcontentloaded")
    except Exception:
        pass
    print("Chrome abierto con CDP en 9222. Inicia sesión tranquilamente.")
    print("NO cierres la ventana. Cuando estés dentro, avisa en el chat.")
    while True:
        time.sleep(10)
