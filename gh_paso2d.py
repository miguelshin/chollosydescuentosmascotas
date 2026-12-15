# -*- coding: utf-8 -*-
"""HTML del menú de repositorios para encontrar el elemento clicable."""
import json
import re

import puente

d = puente.enviar("eval", script="""() => {
    const filtro = document.querySelector('#repository-menu-list-filter');
    if (!filtro) return {error: 'sin filtro'};
    let raiz = filtro;
    for (let i = 0; i < 8 && raiz.parentElement; i++) raiz = raiz.parentElement;
    return {html: raiz.innerHTML.slice(0, 3000)};
}""", espera=120)
html = (d.get("data") or {}).get("html") or ""
# quedarse con la parte que contiene el repo
i = html.find("chollosydescuentos")
print(html[max(0, i - 600): i + 500] if i >= 0 else html[:1500])
