# -*- coding: utf-8 -*-
"""
Capa opcional de IA para redactar la descripción de cada oferta.

Usa una API compatible con OpenAI (OpenAI, DeepSeek, OpenRouter, Groq, o
Gemini en su endpoint compatible). Se configura en config.yaml:

    ia:
      api_key: "sk-..."
      base_url: "https://api.deepseek.com/v1"
      modelo: "deepseek-chat"

o con las variables de entorno IA_API_KEY / IA_BASE_URL / IA_MODELO.

Si no hay clave o la llamada falla, devuelve None y el pipeline usa la
plantilla de respaldo (proponer.descripcion_gaming).
"""
import os
from pathlib import Path

import requests
import yaml

BASE = Path(__file__).resolve().parent

SISTEMA = (
    "Eres un aficionado que comparte un chollo en Chollometro. Escribe en español "
    "de España, cercano y con chispa, pero sin fingir compras ni experiencias "
    "propias (nada de 'acabo de fichar', 'me he pillado', 'he comprado' o 'lo tengo "
    "en casa'). Entre 3 y 4 frases (máximo 75 palabras), ordenadas y fáciles de "
    "leer.\n"
    "1) Empieza contando qué es el producto y para quién puede ser interesante, "
    "con algún detalle útil que aparezca en el título o en los datos (gama, 5G, "
    "capacidad, tamaño, número de jugadores...). Si no hay datos, no inventes.\n"
    "2) Destaca la rebaja si es gorda: si 'rebaja_pct' es 30 o más, dilo con "
    "gancho ('casi un 40% menos', 'a mitad de precio', 'se queda un 35% más "
    "barato'). Si es su mínimo histórico, menciónalo.\n"
    "3) Explica por qué merece la pena (precio frente al habitual, ahorro, envío "
    "gratis si consta).\n"
    "No inventes características que no consten: no afirmes edición física, "
    "idiomas, medidas ni compatibilidades si no se indican; si es un código de "
    "descarga, dilo. Sin listas ni emojis. No repitas el título tal cual ni metas "
    "precios en la primera frase. No uses frases tibias del tipo 'tampoco hay "
    "mucha diferencia', 'no es para todos' o 'si te lo puedes permitir'. Termina "
    "con una invitación breve a aprovechar la oferta."
)

_prohibidas = ("tampoco hay mucha diferencia", "no es para todos",
               "si te lo puedes permitir")


def config():
    cfg = {}
    try:
        datos = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8")) or {}
        cfg = datos.get("ia") or {}
    except Exception:
        cfg = {}
    key = (os.environ.get("IA_API_KEY") or cfg.get("api_key") or "").strip()
    base = (os.environ.get("IA_BASE_URL") or cfg.get("base_url")
            or "https://api.openai.com/v1").rstrip("/")
    modelo = (os.environ.get("IA_MODELO") or cfg.get("modelo")
              or cfg.get("model") or "gpt-4o-mini")
    return key, base, modelo


def disponible():
    return bool(config()[0])


def descripcion(titulo, datos):
    """Devuelve una descripción nueva generada por IA, o None si no se puede."""
    key, base, modelo = config()
    if not key:
        return None
    usuario = (
        f"Producto: {titulo}\n"
        f"Precio actual: {datos.get('precio')} €\n"
        f"Precio habitual: {datos.get('habitual')} €\n"
        f"Rebaja sobre el habitual: {datos.get('rebaja_pct')} %\n"
        f"Ahorro: {datos.get('ahorro')} €\n"
        f"Mínimo de los últimos 2 años: {datos.get('minimo')} €\n"
        f"Tienda: {datos.get('tienda')}\n"
        f"Envío gratis: {'sí' if datos.get('envio_gratis') else 'no'}\n"
        f"Formato digital (código de descarga): {'sí' if datos.get('digital') else 'no'}\n"
        f"Tipo: {datos.get('tipo') or 'tecnología'}"
    )
    try:
        import time as _time
        r = None
        for intento in range(3):
            r = requests.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {key}",
                         "Content-Type": "application/json"},
                json={"model": modelo, "temperature": 0.6, "max_tokens": 220,
                      "messages": [{"role": "system", "content": SISTEMA},
                                   {"role": "user", "content": usuario}]},
                timeout=40)
            if r.status_code == 200:
                break
            if r.status_code in (429, 500, 503):
                _time.sleep(2 + 2 * intento)
                continue
            break
        if r is None or r.status_code != 200:
            print(f"ia: HTTP {r.status_code if r is not None else '?'}", flush=True)
            return None
        texto = (r.json()["choices"][0]["message"]["content"] or "").strip()
    except Exception as e:
        print(f"ia: error {type(e).__name__}: {str(e)[:100]}", flush=True)
        return None
    if not texto or len(texto) > 700:
        print(f"ia: descartada (longitud {len(texto)})", flush=True)
        return None
    bajo = texto.lower()
    if any(p in bajo for p in _prohibidas):
        print("ia: descartada (frase no permitida)", flush=True)
        return None
    # seguridad: si es código, la descripción tiene que decirlo
    if datos.get("digital") and not any(x in bajo for x in
                                        ("código", "codigo", "digital", "descarga")):
        texto += " Ojo: es un código de descarga, no un cartucho."
    return texto
