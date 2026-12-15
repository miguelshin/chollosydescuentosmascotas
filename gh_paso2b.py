# -*- coding: utf-8 -*-
"""Inspecciona el menú de repositorios tras filtrar."""
import json

import puente

d = puente.enviar("eval", script="""() => {
    const filtro = document.querySelector('#repository-menu-list-filter');
    const cont = filtro ? filtro.closest('div[class*="Overlay"], div, dialog') : null;
    let raiz = filtro;
    for (let i = 0; i < 8 && raiz.parentElement; i++) raiz = raiz.parentElement;
    const checks = [...document.querySelectorAll('input[type=checkbox]')]
        .map(e => ({val: e.value, checked: e.checked, id: e.id,
                    texto: (e.closest('label')?.textContent || e.parentElement?.textContent || '').trim().slice(0, 80)}));
    return {texto_raiz: (raiz.innerText || '').slice(0, 900), checks: checks.slice(0, 10)};
}""", espera=120)
print(json.dumps(d.get("data"), ensure_ascii=False, indent=1)[:2500])
