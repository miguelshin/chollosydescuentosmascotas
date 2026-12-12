# -*- coding: utf-8 -*-
"""Descubre el formulario de publicación de Chollometro (con sesión guardada)."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

PERFIL = Path(__file__).parent / "data" / "perfil_chrome"

with sync_playwright() as p:
    contexto = p.chromium.launch_persistent_context(
        user_data_dir=str(PERFIL), headless=False, locale="es-ES",
        viewport={"width": 1280, "height": 950},
        args=["--disable-blink-features=AutomationControlled"])
    pagina = contexto.pages[0] if contexto.pages else contexto.new_page()

    pagina.goto("https://www.chollometro.com/", wait_until="domcontentloaded")
    pagina.wait_for_timeout(2500)

    texto = pagina.inner_text("body")[:400]
    print("¿logueado?", "Inicia sesión" not in texto)
    print("primer texto:", texto.replace("\n", " | ")[:200])

    # enlaces candidatos a publicar
    enlaces = pagina.eval_on_selector_all(
        "a", "els => els.map(e => ({t:(e.textContent||'').trim(), h:e.getAttribute('href')}))")
    cand = [e for e in enlaces if e["h"] and any(
        k in (e["h"] or "").lower() for k in ("nuevo", "publicar", "comparte", "submit"))]
    print("\nenlaces candidatos:")
    for e in cand[:10]:
        print("  ", e["h"], "|", e["t"][:30])

    if cand:
        pagina.goto("https://www.chollometro.com" + cand[0]["h"] if cand[0]["h"].startswith("/")
                    else cand[0]["h"], wait_until="domcontentloaded")
        pagina.wait_for_timeout(2500)
        print("\nURL formulario:", pagina.url)

        campos = pagina.evaluate("""() => {
            const out = [];
            document.querySelectorAll('input,textarea,[contenteditable="true"],select').forEach(e => {
                out.push({
                    tag: e.tagName,
                    type: e.getAttribute('type'),
                    name: e.getAttribute('name'),
                    placeholder: e.getAttribute('placeholder'),
                    id: e.id || null,
                });
            });
            return out.slice(0, 30);
        }""")
        print("\ncampos:")
        for c in campos:
            print("  ", json.dumps(c, ensure_ascii=False))

        botones = pagina.eval_on_selector_all(
            "button", "els => els.map(e => (e.textContent||'').trim()).filter(Boolean)")
        print("\nbotones:", botones[:15])

    contexto.close()
