# -*- coding: utf-8 -*-
"""Comprueba que la descripción del cupón incluye la aclaración."""
import puente

r = puente.enviar("eval", script="JSON.stringify({noCodigo: document.body.innerText.includes('No hay código'), unidades: document.body.innerText.includes('dos unidades salen por')})")
print(r.get("data"))
