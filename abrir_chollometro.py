# -*- coding: utf-8 -*-
"""
Abre Chromium (ventana visible) con un perfil propio para iniciar sesión en
Chollometro y mantenerla guardada.

Uso:
    python abrir_chollometro.py
Deja la ventana abierta hasta que pulses Ctrl+C en la consola.
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PERFIL = Path(__file__).parent / "data" / "perfil_chrome"
PERFIL.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    contexto = p.chromium.launch_persistent_context(
        user_data_dir=str(PERFIL),
        headless=False,
        locale="es-ES",
        viewport={"width": 1280, "height": 900},
        args=["--disable-blink-features=AutomationControlled",
              "--start-maximized"],
    )
    pagina = contexto.pages[0] if contexto.pages else contexto.new_page()
    pagina.goto("https://www.chollometro.com/login", wait_until="domcontentloaded")

    print("Ventana abierta. Inicia sesión en Chollometro.")
    print("Cuando estés dentro, avísame en el chat (deja la ventana abierta).")

    # mantiene la ventana viva hasta Ctrl+C
    try:
        while True:
            time.sleep(5)
            try:
                logueado = "Inicia sesión" not in pagina.inner_text("body")[:2000]
            except Exception:
                logueado = False
            if logueado:
                print("Sesión detectada ✅  (ventana abierta)")
                pagina.wait_for_timeout(3000)
    except KeyboardInterrupt:
        print("Cerrando...")
    finally:
        contexto.close()
