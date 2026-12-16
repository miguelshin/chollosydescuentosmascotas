# -*- coding: utf-8 -*-
"""
Control previo obligatorio de toda propuesta. Dos preguntas:

  1. Chollometro -> ¿ya está publicada?
     · activa, mismo producto y precio parecido (±5%)  -> duplicado, no se propone
     · activa, mismo producto pero más cara            -> se puede proponer
     · solo ofertas terminadas                         -> se puede repetir
  2. PrecioReal -> ¿es una buena oferta?
     · si está a precio habitual, no se propone
     · si precioreal da otro precio en esa misma tienda, no es fiable

Ninguna propuesta debe enviarse sin pasar por `revisar()`.
"""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import duplicados
import precioreal

BASE = Path(__file__).resolve().parent
REVISIONES = BASE / "data" / "revisiones.json"
CACHE_MIN = 60  # minutos que vale una comprobación reciente


def _clave(url, precio):
    return hashlib.md5(f"{url}|{precio:.2f}".encode()).hexdigest()[:16]


def _leer_cache(clave, max_edad_min):
    if not max_edad_min or not REVISIONES.exists():
        return None
    try:
        datos = json.loads(REVISIONES.read_text(encoding="utf-8"))
        item = datos.get(clave)
        if not item:
            return None
        edad = (datetime.now() - datetime.fromisoformat(item["fecha"])).total_seconds()
        if edad > max_edad_min * 60:
            return None
        res = item["resultado"]
        res["de_cache"] = True
        res["edad_min"] = round(edad / 60, 1)
        return res
    except Exception:
        return None


def _guardar_cache(clave, resultado):
    try:
        datos = {}
        if REVISIONES.exists():
            datos = json.loads(REVISIONES.read_text(encoding="utf-8"))
        datos[clave] = {"fecha": datetime.now().isoformat(timespec="seconds"),
                        "resultado": {k: v for k, v in resultado.items()
                                      if k not in ("de_cache", "edad_min")}}
        # no crecer sin control
        if len(datos) > 500:
            for k in sorted(datos, key=lambda k: datos[k]["fecha"])[:200]:
                datos.pop(k, None)
        REVISIONES.write_text(json.dumps(datos, ensure_ascii=False, indent=1),
                              encoding="utf-8")
    except Exception:
        pass

TIENDAS_URL = {
    "amazon": ("amazon.es", "amazon."),
    "mediamarkt": ("mediamarkt.es",),
    "pccomponentes": ("pccomponentes.com",),
    "game": ("game.es",),
    "miravia": ("miravia.es",),
    "aliexpress": ("aliexpress.",),
    "kiwoko": ("kiwoko.com",),
    "tiendanimal": ("tiendanimal.es",),
    "zooplus": ("zooplus.es",),
}


def tienda_de(url):
    u = (url or "").lower()
    for nombre, pistas in TIENDAS_URL.items():
        if any(p in u for p in pistas):
            return nombre
    return None


def revisar(titulo, url, precio, precio_anterior=None, url_precioreal=None,
            categoria=None, usar_cache_min=0, videojuego=False):
    """
    Devuelve dict:
      ok        -> bool, se puede proponer
      motivos   -> list[str], por qué NO
      notas     -> list[str], contexto honesto
      texto     -> str, resumen legible
      chollometro / precioreal -> datos en bruto

    url_precioreal: ficha concreta (p. ej. la variante de Switch 2). Si no se
    indica, se busca por título y se elige el nombre más parecido.

    categoria: en gaming/tecnología, si precioreal no tiene el producto no se
    propone (no hay forma de saber si el precio es bueno). En mascotas se
    permite sin verificar porque precioreal no cubre ese catálogo.
    """
    precio = float(precio)
    tienda = tienda_de(url)
    clave = _clave(url, precio) + (":juego" if videojuego else "")

    if usar_cache_min:
        guardado = _leer_cache(clave, usar_cache_min)
        if guardado is not None:
            return guardado

    res = {"ok": True, "motivos": [], "notas": [],
           "chollometro": {}, "precioreal": {}, "texto": ""}

    # ---------- 1. ¿Ya está en Chollometro? ----------
    try:
        d = duplicados.revisar(titulo, precio)
    except Exception as e:
        res["ok"] = False
        res["motivos"].append(f"no pude consultar Chollometro ({type(e).__name__}): "
                              "no propongo a ciegas")
        d = None

    if d:
        res["chollometro"] = d
        if d["duplicado"]:
            o = d["duplicado_dato"]
            res["ok"] = False
            res["motivos"].append(
                f"ya está publicada: {o['precio']:.2f} € en {o['tienda'] or '?'} "
                f"({o['estado'] or 'activa'}) → {o['url']}")
        elif d.get("mas_barata"):
            res["notas"].append(
                f"la más barata activa está a {d['mas_barata']['precio']:.2f} €; "
                f"la nuestra es más barata")
        elif d.get("activas"):
            precios = ", ".join(f"{o['precio']:.2f} €"
                                for o in d["activas"][:3])
            res["ok"] = False
            res["motivos"].append(
                f"ya hay ofertas activas de este producto a {precios} y la "
                f"nuestra no es claramente más barata")
        elif d.get("antiguas_permitidas"):
            o = d["antiguas_permitidas"][0]
            res["notas"].append(
                f"hay una oferta activa antigua ({o.get('estado')}) a "
                f"{o['precio']:.2f} € con otro precio: se puede publicar")
        elif d["existe"] and not d["activas"]:
            res["notas"].append("solo hay ofertas terminadas: se puede repetir")
        elif d.get("minimo_historico") and d["minimo_historico"] >= precio * 0.6:
            res["notas"].append(
                f"ya se ha publicado antes (mínimo {d['minimo_historico']:.2f} €)")

    # ---------- 1b. Videojuegos: ¿lleva más de una semana sin estar
    # activo en Chollometro y no hay ninguna oferta activa suya? ----------
    ausente_semana = False
    if d:
        hay_activa = bool(d.get("activas") or d.get("antiguas_permitidas"))
        ult = d.get("ultima_terminada_dias")
        ausente_semana = (not hay_activa) and (ult is None or ult > 7)

    # ---------- 2. ¿Es buena oferta? ----------
    if url_precioreal:
        hallados = [{"nombre": titulo, "url": url_precioreal}]
        elegido = hallados[0]
    else:
        try:
            hallados = precioreal.buscar(titulo, limite=5)
        except Exception as e:
            hallados = []
            res["ok"] = False
            res["motivos"].append(f"precioreal no respondió ({type(e).__name__}): "
                                  "no puedo confirmar que sea buena oferta")

        if hallados:
            palabras = set(re.findall(r"[a-z0-9]{3,}", (titulo or "").lower()))
            elegido = max(hallados, key=lambda p: len(
                palabras & set(re.findall(r"[a-z0-9]{3,}", p["nombre"].lower()))))

    if hallados:
        try:
            v = precioreal.veredicto(
                elegido["url"], precio, tienda,
                relajar_reciente=bool(videojuego and ausente_semana))
        except Exception as e:
            v = {"buena": False, "motivos": [f"error leyendo precioreal: {e}"],
                 "notas": []}
        res["precioreal"] = v
        res["url_precioreal"] = elegido["url"]
        if not v.get("buena"):
            res["ok"] = False
            res["motivos"].extend(v.get("motivos") or ["no es buena oferta"])
        # sin histórico no se puede juzgar si el precio es bueno
        if (categoria and categoria != "mascotas"
                and not (v.get("habitual_90d") or v.get("minimo_2a"))):
            res["ok"] = False
            res["motivos"].append("precioreal no tiene histórico de este producto: "
                                  "no puedo confirmar que sea buena oferta")
        res["notas"].extend(v.get("notas") or [])
        if v.get("en_chollometro") and not (d and d.get("duplicado")):
            res["notas"].append("precioreal lo marca como ya publicado")
    elif res["ok"]:
        if categoria and categoria != "mascotas":
            res["ok"] = False
            res["motivos"].append(
                "precioreal no tiene este producto: no puedo confirmar que sea "
                "buena oferta")
        else:
            res["notas"].append("precioreal no tiene este producto: precio sin verificar")

    res["texto"] = "\n".join([f"❌ {m}" for m in res["motivos"]]
                             + [f"• {n}" for n in res["notas"]])
    _guardar_cache(clave, res)
    return res


def exigir(titulo, url, precio, precio_anterior=None, url_precioreal=None,
           categoria=None):
    """Como revisar(), pero lanza excepción si no es proponible."""
    r = revisar(titulo, url, precio, precio_anterior, url_precioreal, categoria)
    if not r["ok"]:
        raise ValueError("No proponible: " + "; ".join(r["motivos"]))
    return r


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 4:
        print('uso: python revisar.py "titulo" URL precio [precio_anterior]')
        raise SystemExit(1)
    out = revisar(sys.argv[1], sys.argv[2], float(sys.argv[3]),
                  float(sys.argv[4]) if len(sys.argv) > 4 else None)
    print("✅ PROPONIBLE" if out["ok"] else "❌ RECHAZADA")
    print(out["texto"])
    if out["precioreal"]:
        print("---")
        print(precioreal.formatear(out["precioreal"]))
