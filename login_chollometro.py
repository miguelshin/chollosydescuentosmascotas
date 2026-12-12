# -*- coding: utf-8 -*-
"""
1) Abre Chollometro para que inicies sesión (ventana visible).
2) Cuando detecta la sesión, entra en "Comparte" y guarda la estructura del
   formulario en data/formulario.json + captura en data/formulario.png.
3) Cierra el navegador de forma limpia para que la sesión quede guardada.
"""
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PERFIL = Path(__file__).parent / "data" / "perfil_chrome_real"
PERFIL.mkdir(parents=True, exist_ok=True)
SALIDA = Path(__file__).parent / "data"


def logueado(pagina):
    """Hay sesión si no estamos en /login y no se ofrece iniciar sesión."""
    try:
        if "/login" in pagina.url:
            return False
        if pagina.get_by_text("Iniciar sesión o registrarse").count() > 0:
            return False
        if pagina.get_by_text("Inicia sesión", exact=True).count() > 0:
            return False
        return True
    except Exception:
        return False


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(PERFIL), headless=False, locale="es-ES",
        channel="chrome", viewport=None,
        args=["--disable-blink-features=AutomationControlled",
              "--start-maximized",
              "--disable-features=IsolateOrigins,site-per-process"])
    ctx.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        Object.defineProperty(navigator, 'languages', {get: () => ['es-ES','es']});
        Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
        window.chrome = window.chrome || { runtime: {} };
    """)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://www.chollometro.com/login", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)

    # cerrar el aviso de cookies automáticamente
    for texto in ("Aceptar todo", "Aceptar", "Accept", "Acepto", "De acuerdo",
                  "Rechazar todo", "Rechazar", "Configurar"):
        try:
            btn = page.get_by_role("button", name=texto).first
            if btn.is_visible(timeout=800):
                btn.click(timeout=3000)
                print("cookies:", texto)
                page.wait_for_timeout(1200)
                break
        except Exception:
            continue

    print("URL actual:", page.url)
    print("título:", page.title())
    try:
        print("texto:", page.inner_text("body")[:220].replace("\n", " | "))
    except Exception:
        pass
    page.screenshot(path=str(SALIDA / "ventana.png"))
    print("captura: data/ventana.png")

    print("Inicia sesión en la ventana. Esperando hasta 15 minutos...")
    inicio = time.time()
    while time.time() - inicio < 900:
        page.wait_for_timeout(3000)
        if logueado(page):
            print("✅ Sesión detectada")
            break
    else:
        print("⏱ Tiempo agotado sin detectar sesión")
        ctx.close()
        raise SystemExit(1)

    page.wait_for_timeout(1500)
    page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
    page.wait_for_timeout(2000)

    # abrir el formulario desde el botón "Comparte"
    try:
        page.get_by_role("button", name="Comparte").first.click(timeout=8000)
    except Exception:
        try:
            page.get_by_text("Comparte", exact=True).first.click(timeout=8000)
        except Exception as e:
            print("no se pudo pulsar Comparte:", type(e).__name__)
    page.wait_for_timeout(3000)
    print("URL:", page.url)

    campos = page.evaluate("""() => [...document.querySelectorAll(
        'input,textarea,[contenteditable="true"],select')].map(e => ({
            tag:e.tagName, type:e.getAttribute('type'), name:e.getAttribute('name'),
            placeholder:e.getAttribute('placeholder'), id:e.id||null,
            aria:e.getAttribute('aria-label')
        }))""")
    botones = page.eval_on_selector_all(
        "button", "els => els.map(e => (e.textContent||'').trim()).filter(Boolean)")
    textos = page.eval_on_selector_all(
        "label,legend,h1,h2,h3", "els => els.map(e => (e.textContent||'').trim()).filter(Boolean)")

    (SALIDA / "formulario.json").write_text(json.dumps(
        {"url": page.url, "campos": campos, "botones": botones, "textos": textos[:40]},
        ensure_ascii=False, indent=1), encoding="utf-8")
    page.screenshot(path=str(SALIDA / "formulario.png"), full_page=True)

    print("campos:", len(campos), "| botones:", botones[:12])
    print("guardado en data/formulario.json y data/formulario.png")

    ctx.close()
