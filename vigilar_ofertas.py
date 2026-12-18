# -*- coding: utf-8 -*-
"""
Vigilante de ofertas de tecnología/gaming.

Cada X minutos busca en precioreal (que cubre MediaMarkt, PcComponentes, GAME,
Miravia, AliExpress, El Corte Inglés, Carrefour, Amazon y Fnac), verifica el
precio en la tienda y propone por Telegram solo lo que pasa el control:
  - no está ya en Chollometro
  - es buena oferta (precio habitual / mínimo de 2 años)

Límites para no convertirse en spam:
  - busca cada 20 minutos
  - como mucho 1 propuesta cada 20 minutos
  - de 23:00 a 07:00 no envía nada
  - el mismo producto no se repite en 7 días
  - si acabas de recibir una propuesta, espera

Uso:
    python vigilar_ofertas.py            # bucle
    python vigilar_ofertas.py --una      # una sola pasada (prueba)
"""
import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

import ofertas_tech
import proponer
import revisar

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "data" / "vigilancia.json"
PROPUESTA = BASE / "data" / "propuesta.json"
LOG = BASE / "data" / "vigilancia.log"
BLOQUEO = BASE / "data" / "pasada.lock"
PARAR = BASE / "data" / "parar_pasada"

INTERVALO = 20 * 60       # entre búsquedas
MIN_ENTRE = 20 * 60       # entre propuestas
ESPERA_TRAS_PROPUESTA = MIN_ENTRE / 3600   # horas de espera si acabas de recibir una
DIAS_REPETIR = 1          # re-chequear y volver a proponer al menos una vez al día
SILENCIO_DESDE = 23       # hora a la que deja de enviar
SILENCIO_HASTA = 7        # hora a la que vuelve a enviar
MIN_PCT = 12
PAGINAS = 2
MAX_EVALUAR = 300         # sin tope práctico: se envían todas las que pasen el filtro
PAGINA_MAX = 12           # las páginas profundas tienen muy pocos productos; se rota 1-12


def log(msg):
    linea = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(linea, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def cargar_estado():
    if ESTADO.exists():
        try:
            return json.loads(ESTADO.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"propuestas": {}, "ultima": None}


def guardar_estado(e):
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def _fecha(txt):
    try:
        return datetime.fromisoformat(txt)
    except (TypeError, ValueError):
        return None


def hay_propuesta_reciente(horas=2):
    """Si acabas de recibir una propuesta, no mandamos otra enseguida."""
    if not PROPUESTA.exists():
        return False
    try:
        d = json.loads(PROPUESTA.read_text(encoding="utf-8"))
    except Exception:
        return False
    f = _fecha(d.get("fecha"))
    return bool(f and datetime.now() - f < timedelta(hours=horas))


def puede_empezar(estado):
    """Solo se envía si la última propuesta fue hace >= 20 min."""
    ultima = _fecha(estado.get("ultima"))
    if ultima and datetime.now() - ultima < timedelta(seconds=MIN_ENTRE):
        return False
    return not hay_propuesta_reciente(MIN_ENTRE / 3600)


def repetido(estado, oid):
    f = _fecha(estado.get("propuestas", {}).get(oid))
    return bool(f and datetime.now() - f < timedelta(days=DIAS_REPETIR))


def en_silencio(ahora=None):
    """De 23:00 a 06:59 no se envía nada."""
    h = (ahora or datetime.now()).hour
    return h >= SILENCIO_DESDE or h < SILENCIO_HASTA


def avisar(token, chat, texto):
    """Mensaje informativo al chat privado (buscando / nada encontrado)."""
    for intento in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                              json={"chat_id": chat, "text": texto,
                                    "disable_web_page_preview": True},
                              timeout=20)
            if r.status_code == 200:
                return True
            log(f"avisar: HTTP {r.status_code}")
        except Exception as e:
            log(f"no pude avisar ({type(e).__name__}), intento {intento + 1}")
        time.sleep(2 + intento)
    return False


def pasada(token, chat):
    if en_silencio():
        log(f"horario nocturno ({SILENCIO_DESDE}:00-{SILENCIO_HASTA}:00): no envío")
        return False
    estado = cargar_estado()
    if not puede_empezar(estado):
        log("última propuesta hace menos de 20 min: esta pasada no envío")
        return False
    desde = int(estado.get("pagina") or 1)
    avisar(token, chat, f"🔎 Buscando ofertas… ({datetime.now():%H:%M})")
    try:
        cands = ofertas_tech.descubrir(MIN_PCT, PAGINAS, desde)
    except Exception as e:
        log(f"descubrir falló: {type(e).__name__}")
        return False
    log(f"pasada (páginas {desde}-{desde + PAGINAS - 1}): {len(cands)} candidatos")
    JUEGOS = {"videojuegos", "juegos-de-nintendo-switch", "juegos-ps5", "juegos-ps4",
              "juegos-xbox", "mandos", "accesorios-gaming", "accesorios-gaming-para-pc",
              "consolas", "consolas-portatiles", "accesorios-playstation",
              "accesorios-para-nintendo"}
    cands.sort(key=lambda p: (0 if p.get("categoria") in JUEGOS else 1,
                              -(p.get("pct") or 0)))
    estado["pagina"] = (desde + PAGINAS) if desde + PAGINAS <= PAGINA_MAX else 1
    guardar_estado(estado)

    enviadas = 0
    interrumpida = False
    for cand in cands[:MAX_EVALUAR]:
        if PARAR.exists():
            interrumpida = True
            log("pasada interrumpida para atender una publicación")
            break
        try:
            v = ofertas_tech.evaluar(cand)
        except Exception as e:
            log(f"evaluar {cand['nombre'][:40]}: {type(e).__name__}")
            continue
        if not v or v.get("error"):
            continue

        oid = hashlib.md5(v["url_tienda"].encode()).hexdigest()[:12]
        if repetido(estado, oid):
            log(f"repetida hace menos de {DIAS_REPETIR} días: {v['nombre'][:40]}")
            continue

        try:
            chk = revisar.revisar(v["nombre"], v["url_tienda"],
                                  v["tienda_precio"], v["tienda_anterior"],
                                  url_precioreal=v["ficha"], categoria="gaming",
                                  videojuego=(cand.get("categoria") in JUEGOS))
        except Exception as e:
            log(f"revisar {v['nombre'][:40]}: {type(e).__name__}")
            continue

        if not chk["ok"]:
            log(f"descartada {v['nombre'][:40]}: "
                + "; ".join(chk["motivos"])[:110])
            continue

        d = {
            "id": oid,
            "tienda": v["tienda"],
            "titulo": v["nombre"],
            "url": v["url_tienda"],
            "precio": v["tienda_precio"],
            "precio_anterior": v["tienda_anterior"],
            "categoria": "gaming",
            "videojuego": cand.get("categoria") in JUEGOS,
            "envio_gratis": v.get("envio_gratis"),
            "imagen": v.get("imagen"),
            "fecha": datetime.now().isoformat(timespec="seconds"),
        }
        proponer.enviar(d, chk, token, chat)
        estado["propuestas"][oid] = datetime.now().isoformat(timespec="seconds")
        estado["ultima"] = datetime.now().isoformat(timespec="seconds")
        guardar_estado(estado)
        enviadas += 1
        log(f"propuesta enviada: {v['tienda']} {v['tienda_precio']:.2f} € "
            f"{v['nombre'][:50]}")

    if interrumpida:
        log(f"pasada interrumpida ({enviadas} propuestas enviadas antes)")
        return enviadas > 0
    log(f"{enviadas} propuestas enviadas en esta pasada")
    if enviadas == 0:
        avisar(token, chat, "— No se encontró nada que pase el filtro.")
    return enviadas > 0


def tomar_bloqueo():
    """Evita dos pasadas a la vez (Chrome tiene una sola pestaña)."""
    try:
        if BLOQUEO.exists() and time.time() - BLOQUEO.stat().st_mtime < 900:
            return False
        BLOQUEO.write_text(str(os.getpid()), encoding="utf-8")
        return True
    except Exception:
        return False


def soltar_bloqueo():
    try:
        if BLOQUEO.exists() and BLOQUEO.read_text(encoding="utf-8").strip() == str(os.getpid()):
            BLOQUEO.unlink()
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--una", action="store_true", help="una sola pasada")
    args = ap.parse_args()

    if args.una and not tomar_bloqueo():
        log("ya hay una pasada en marcha: salgo")
        return
    if args.una:
        try:
            PARAR.unlink(missing_ok=True)
        except Exception:
            pass

    token, chat = proponer.cargar_cfg()
    log(f"vigilante iniciado (cada {INTERVALO // 60} min, máx. 1 propuesta/"
        f"{MIN_ENTRE // 60} min, silencio {SILENCIO_DESDE}:00-{SILENCIO_HASTA}:00)")
    try:
        while True:
            try:
                pasada(token, chat)
            except Exception as e:
                log(f"error en la pasada: {type(e).__name__}: {e}")
            if args.una:
                return
            log(f"fin de pasada; duermo {INTERVALO // 60} min")
            time.sleep(INTERVALO)
    finally:
        if args.una:
            soltar_bloqueo()


if __name__ == "__main__":
    main()
