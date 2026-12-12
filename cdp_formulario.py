# -*- coding: utf-8 -*-
"""Conecta al Chrome abierto, abre "Comparte" e inspecciona el formulario."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

SALIDA = Path(__file__).parent / "data"

with sync_playwright() as p:
    nav = p.chromium.connect_over_cdp("http://localhost:9222")
    ctx = nav.contexts[0]
    page = next((pg for pg in ctx.pages if "chollometro" in pg.url), ctx.pages[-1])

    page.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    print("logueado:", page.get_by_text("Inicia sesión", exact=True).count() == 0)

    # abrir formulario
    abierto = False
    for intento in ("button:has-text('Comparte')", "a:has-text('Comparte')",
                    "text=Comparte"):
        try:
            el = page.locator(intento).first
            if el.is_visible(timeout=1500):
                el.click(timeout=4000)
                abierto = True
                print("click:", intento)
                break
        except Exception:
            continue
    page.wait_for_timeout(2500)
    print("URL:", page.url)

    campos = page.evaluate("""() => [...document.querySelectorAll(
        'input,textarea,[contenteditable="true"],select')].map(e => ({
            tag:e.tagName, type:e.getAttribute('type'), name:e.getAttribute('name'),
            placeholder:e.getAttribute('placeholder'), id:e.id||null,
            aria:e.getAttribute('aria-label'),
            clase:(e.className||'').toString().slice(0,60)
        }))""")
    botones = page.eval_on_selector_all(
        "button", "els => els.map(e => (e.textContent||'').trim()).filter(Boolean)")
    etiquetas = page.eval_on_selector_all(
        "label,h1,h2,h3", "els => els.map(e => (e.textContent||'').trim()).filter(Boolean)")

    print("\nCAMPOS:")
    for c in campos:
        print("  ", json.dumps(c, ensure_ascii=False))
    print("\nBOTONES:", botones[:15])
    print("ETIQUETAS:", etiquetas[:15])

    (SALIDA / "formulario.json").write_text(json.dumps(
        {"url": page.url, "campos": campos, "botones": botones,
         "etiquetas": etiquetas}, ensure_ascii=False, indent=1), encoding="utf-8")
    page.screenshot(path=str(SALIDA / "formulario.png"), full_page=True)
    print("\ncaptura: data/formulario.png")
