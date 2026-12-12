# -*- coding: utf-8 -*-
"""Descripción nueva para el Sony (sin condicionar la compra) + imagen."""
import json
from pathlib import Path

texto = (
    "Sony WH-CH720N: cancelación de ruido y 35 horas de batería por 64,90 €\n\n"
    "• Qué es: auriculares de diadema con cancelación activa, unos 35 horas de "
    "batería y conexión simultánea a dos dispositivos.\n"
    "• Por qué es buena oferta: 64,90 € frente a 149,99 € de precio habitual, un "
    "57% menos. Suelen moverse por encima de 70 €, así que este precio es de los "
    "bajos que se ven.\n"
    "• Puntos fuertes: cancelación muy eficaz en transporte y oficina, poco peso "
    "(192 g) y micrófono correcto para llamadas.\n"
    "• Incluye cable de 3,5 mm, así que también sirven con conexión por cable.\n\n"
    "Precio comprobado hoy y puede variar. Si lo ves más caro, espera: suelen volver "
    "a bajar."
)

Path("data/fill_desc.json").write_text(
    json.dumps({"selector": ".tiptap", "valor": texto, "delay": 18},
               ensure_ascii=False), encoding="utf-8")
print("ok", len(texto))
