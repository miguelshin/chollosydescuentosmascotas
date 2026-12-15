# -*- coding: utf-8 -*-
"""Comprueba sesión GitHub y estructura de la página de nuevo token."""
import json
import re

import puente

r = puente.enviar("html_url",
                  url="https://github.com/settings/personal-access-tokens/new",
                  espera_ms=6000, scroll=True, espera=180)
d = r.get("data") or {}
print("ok:", r.get("ok"), "| final url:", (d.get("url") or "")[:100])
html = d.get("html") or ""
print("titulo:", (re.search(r"<title[^>]*>(.*?)</title>", html, re.S) or [None, ""])[1][:80])

info = puente.enviar("eval", script="""() => {
    const textos = [...document.querySelectorAll('label,h1,h2,h3,legend,strong')]
        .map(e => (e.textContent||'').trim()).filter(t => t && t.length < 70);
    const inputs = [...document.querySelectorAll('input,select,textarea')]
        .map(e => ({tag: e.tagName, type: e.type, name: e.name, id: e.id,
                    ph: e.placeholder || null, aria: e.getAttribute('aria-label'),
                    val: (e.type === 'checkbox' || e.type === 'radio') ? e.checked : null}));
    const botones = [...document.querySelectorAll('button')]
        .map(b => ({t: (b.textContent||'').trim().slice(0, 40), type: b.type}));
    return {textos: [...new Set(textos)].slice(0, 40), inputs: inputs.slice(0, 40),
            botones: botones.slice(0, 25)};
}""", espera=120)
print(json.dumps(info.get("data"), ensure_ascii=False, indent=1)[:3500])
