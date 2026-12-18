# -*- coding: utf-8 -*-
"""
Escucha los botones del mensaje de propuesta y publica en Chollometro.

- ✅ Publicar  -> re-verifica precio y duplicado, y publica (cupón u oferta)
- ⏭ Otra      -> propone la siguiente
- ❌ Descartar -> marca la oferta como descartada

Uso: python bot_listener.py   (dejar en segundo plano)
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import yaml

import chollometro
import finder
import proponer
import puente
import revisar

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
PROPUESTA = BASE / "data" / "propuesta.json"
OFFSET = BASE / "data" / "tg_offset.json"
BUSQUEDA = BASE / "data" / "ultima_busqueda.json"
VUELOS_ESTADO = BASE / "data" / "vuelos_estado.json"
GRATIS_ESTADO = BASE / "data" / "gratis_estado.json"
LOG = BASE / "data" / "listener.log"
INTERVALO_BUSQUEDA = 20 * 60
INTERVALO_VUELOS = 4 * 60 * 60
INTERVALO_GRATIS = 2 * 60 * 60
HORA_INICIO = 7
HORA_FIN = 23
PASADA = {"proc": None}
VUELOS = {"proc": None, "intento": 0.0}
GRATIS = {"proc": None, "intento": 0.0}
_ENERGIA = {"ac": None, "ultimo": 0.0}


def _log(msg):
    linea = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def _en_corriente():
    """True si el portátil está enchufado a la corriente."""
    try:
        import ctypes

        class _SPS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte),
                        ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte),
                        ("Reserved1", ctypes.c_ubyte),
                        ("BatteryLifeTime", ctypes.c_ulong),
                        ("BatteryFullLifeTime", ctypes.c_ulong)]

        st = _SPS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            return st.ACLineStatus == 1
    except Exception:
        pass
    return True


def mantener_despierto():
    """Con el cargador puesto, impide que el portátil entre en suspensión
    moderna (S0) por inactividad: si no, al apagarse la pantalla el bot deja
    de recibir los botones. Desenchufado se suelta para no gastar batería."""
    if sys.platform != "win32":
        return
    ahora = time.time()
    if ahora - _ENERGIA["ultimo"] < 20:
        return
    _ENERGIA["ultimo"] = ahora
    ac = _en_corriente()
    try:
        import ctypes
        ES_CONTINUOUS = 0x80000000
        ES_SYSTEM_REQUIRED = 0x00000001
        ES_DISPLAY_REQUIRED = 0x00000002
        flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED if ac else 0)
        r = ctypes.windll.kernel32.SetThreadExecutionState(flags)
        if _ENERGIA["ac"] != ac:
            _ENERGIA["ac"] = ac
            _log(f"mantener despierto: {'activado (enchufado)' if ac else 'soltado (batería)'}"
                 f" -> {r}")
    except Exception as e:
        _log(f"mantener despierto: error {type(e).__name__}")


def _pasada_en_marcha():
    p = PASADA.get("proc")
    return p is not None and p.poll() is None


def parar_pasada():
    """Corta la búsqueda en segundo plano para atender una publicación."""
    p = PASADA.get("proc")
    if p is None or p.poll() is not None:
        PASADA["proc"] = None
        return
    flag = BASE / "data" / "parar_pasada"
    try:
        flag.write_text("1", encoding="utf-8")
    except Exception:
        pass
    try:
        p.wait(timeout=4)
    except Exception:
        try:
            p.terminate()
            p.wait(timeout=5)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
    # si murió con algún bloqueo cogido, soltarlo
    for nombre in ("cdp_lock", "pasada.lock"):
        try:
            f = BASE / "data" / nombre
            if f.exists() and f.read_text(encoding="utf-8").strip() == str(p.pid):
                f.unlink()
        except Exception:
            pass
    try:
        flag.unlink(missing_ok=True)
    except Exception:
        pass
    PASADA["proc"] = None


def quizas_buscar():
    """Lanza una pasada cada 20 min (07:00-23:00) en segundo plano, para
    seguir atendiendo los botones mientras busca."""
    if _pasada_en_marcha():
        return
    ahora = datetime.now()
    if not (HORA_INICIO <= ahora.hour < HORA_FIN):
        return
    ultima = None
    if BUSQUEDA.exists():
        try:
            ultima = datetime.fromisoformat(
                json.loads(BUSQUEDA.read_text(encoding="utf-8"))["fecha"])
        except Exception:
            ultima = None
    if ultima and (ahora - ultima).total_seconds() < INTERVALO_BUSQUEDA:
        return
    BUSQUEDA.write_text(json.dumps({"fecha": ahora.isoformat(timespec="seconds")}),
                        encoding="utf-8")
    try:
        PASADA["proc"] = subprocess.Popen(
            [sys.executable, str(BASE / "vigilar_ofertas.py"), "--una"],
            cwd=str(BASE), stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
    except Exception:
        PASADA["proc"] = None


def quizas_vuelos():
    """Lanza cada 4 h (07:00-23:00) la búsqueda de vuelos baratos en
    Skyscanner (Madrid y Málaga) en segundo plano."""
    p = VUELOS.get("proc")
    if p is not None and p.poll() is None:
        return
    ahora = datetime.now()
    if not (HORA_INICIO <= ahora.hour < HORA_FIN):
        return
    if time.time() - VUELOS.get("intento", 0.0) < 600:
        return
    ultimo = None
    if VUELOS_ESTADO.exists():
        try:
            ultimo = datetime.fromisoformat(
                json.loads(VUELOS_ESTADO.read_text(encoding="utf-8")).get("ultimo"))
        except Exception:
            ultimo = None
    if ultimo and (ahora - ultimo).total_seconds() < INTERVALO_VUELOS:
        return
    VUELOS["intento"] = time.time()
    try:
        VUELOS["proc"] = subprocess.Popen(
            [sys.executable, str(BASE / "vuelos.py")], cwd=str(BASE),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _log("vuelos: búsqueda en Skyscanner lanzada")
    except Exception as e:
        VUELOS["proc"] = None
        _log(f"vuelos: no se pudo lanzar ({type(e).__name__})")


def quizas_gratis():
    """Cada 2 h (07:00-23:00) busca juegos gratis nuevos en Epic y Steam."""
    p = GRATIS.get("proc")
    if p is not None and p.poll() is None:
        return
    ahora = datetime.now()
    if not (HORA_INICIO <= ahora.hour < HORA_FIN):
        return
    if time.time() - GRATIS.get("intento", 0.0) < 600:
        return
    ultimo = None
    if GRATIS_ESTADO.exists():
        try:
            ultimo = datetime.fromisoformat(
                json.loads(GRATIS_ESTADO.read_text(encoding="utf-8")).get("ultimo"))
        except Exception:
            ultimo = None
    if ultimo and (ahora - ultimo).total_seconds() < INTERVALO_GRATIS:
        return
    GRATIS["intento"] = time.time()
    try:
        GRATIS["proc"] = subprocess.Popen(
            [sys.executable, str(BASE / "gratis.py")], cwd=str(BASE),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _log("gratis: búsqueda de juegos gratis lanzada")
    except Exception as e:
        GRATIS["proc"] = None
        _log(f"gratis: no se pudo lanzar ({type(e).__name__})")


def cfg():
    c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = c["telegram"]
    return tg["bot_token"].strip(), str(tg["chat_id"]).strip()


def api(token, metodo, **datos):
    if metodo == "sendMessage":
        _log("mensaje: " + str(datos.get("text", ""))[:140].replace("\n", " "))
    return requests.post(f"https://api.telegram.org/bot{token}/{metodo}",
                         json=datos, timeout=30)


def cargar_ofertas():
    return json.loads(PENDING.read_text(encoding="utf-8"))


def guardar_ofertas(ofertas):
    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")


def descargar_pending_github():
    """Trae data/pending.json del repo (para propuestas creadas en Actions)."""
    try:
        c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))["github"]
        url = (f"https://raw.githubusercontent.com/{c['owner']}/{c['repo']}/"
               f"{c.get('branch', 'main')}/data/pending.json")
        r = requests.get(url, timeout=20)
        if r.status_code == 200:
            PENDING.write_text(r.text, encoding="utf-8")
            print("pending sincronizado desde GitHub")
    except Exception as e:
        print("no se pudo sincronizar:", type(e).__name__)


def _es_videojuego(d):
    """¿La oferta es un videojuego? Se guarda al proponerla; si no, se deduce."""
    if d.get("videojuego") is not None:
        return bool(d.get("videojuego"))
    t = (d.get("titulo") or "").lower()
    return any(x in t for x in ("nintendo switch", "switch 2", "ps5", "ps4",
                                "playstation", "xbox", "nintendo", "videojuego",
                                "juego para"))


MOTIVOS = {
    "ya_existe_mismo_precio": "hay una oferta activa al mismo precio en Chollometro",
    "duplicada": "Chollometro la detecta como duplicada",
    "listo": "llegué al final del formulario pero no pude confirmar el envío",
    "error": "error durante el formulario de publicación",
}


def imagen_oferta(d):
    """Imagen por defecto de la ficha de la tienda (si no viene guardada)."""
    if d.get("imagen"):
        return d["imagen"]
    try:
        import tiendas
        if (d.get("tienda") or "").lower() in tiendas.NAVEGADOR:
            _, html = tiendas.abrir(d["url"], espera_ms=3000)
        else:
            html = finder.fetch(d["url"], timeout=25).text
        return tiendas.imagen_de(html, d["url"])
    except Exception:
        return None


def verificar_y_publicar(token, chat, oferta_id):
    ofertas = cargar_ofertas()
    d = next((o for o in ofertas if o["id"] == oferta_id), None)
    if not d:
        descargar_pending_github()
        ofertas = cargar_ofertas()
        d = next((o for o in ofertas if o["id"] == oferta_id), None)
    if not d:
        api(token, "sendMessage", chat_id=chat, text="No encuentro esa oferta.")
        return
    if d.get("chollometro") or d.get("estado") == "publicada":
        api(token, "sendMessage", chat_id=chat,
            text=f"Esa oferta ya está marcada como publicada; no hago nada.\n{d['titulo'][:80]}")
        return

    # 1) sigue existiendo la página y el precio. Primero por HTTP; si la
    #    tienda bloquea la petición (Fnac, Amazon...), con el Chrome del worker,
    #    igual que hace el buscador.
    precio = None
    for intento in range(2):
        try:
            precio, _ = finder.precio_actual(d["url"])
        except Exception:
            precio = None
        if not precio:
            try:
                import tiendas
                final, html = tiendas.abrir(d["url"], espera_ms=3000)
                limpia = tiendas.limpiar(final)
                precio = (tiendas.precio_html(limpia or "", html)
                          or tiendas.precio_html(final or "", html))
            except Exception:
                precio = None
        if precio:
            break
        time.sleep(2)
    _log(f"precio comprobado {d['id']}: {precio} (guardado {d['precio']})")
    if not precio:
        api(token, "sendMessage", chat_id=chat,
            text="⚠️ No he podido comprobar el precio. No publico.")
        return
    if abs(precio - float(d["precio"])) > 0.01:
        # el precio cambió: se revisa con el precio real
        d["precio"] = precio

    # 2) control: si la comprobación es reciente (misma URL y precio) se
    #    reutiliza; si no, se repite entera (duplicado + buena oferta)
    try:
        chk = revisar.revisar(d["titulo"], d["url"], float(d["precio"]),
                              d.get("precio_anterior"),
                              categoria=d.get("categoria"),
                              usar_cache_min=revisar.CACHE_MIN,
                              videojuego=_es_videojuego(d))
    except Exception as e:
        api(token, "sendMessage", chat_id=chat,
            text=f"⚠️ No puedo comprobar duplicados ({type(e).__name__}). No publico.")
        return

    if not chk["ok"]:
        api(token, "sendMessage", chat_id=chat,
            text="⛔ No la publico:\n" + chk["texto"][:400])
        return

    # 3) publicar
    img = imagen_oferta(d)
    if d.get("promo"):
        m = re.search(r"(\d{1,2})\s*%", d["promo"])
        pct = int(m.group(1)) if m else 20
        unidad = d["precio"]
        par = round(unidad + unidad * (1 - pct / 100), 2)
        antes = round(unidad * 2, 2)
        cand = {
            "url": chollometro.url_limpia(d["url"]),
            "titulo": (f"{chollometro.limpiar(d['titulo'])[:70]} "
                       f"{d.get('formato') or ''} (2 uds.) por "
                       f"{chollometro.eur(par)} €").strip(),
            "actual": chollometro.eur(par),
            "habitual": chollometro.eur(antes),
            "descripcion": descripcion_cupon(d),
            "imagen": img,
        }
        res = puente.enviar("flujo_auto", candidatos=[cand], publicar=True,
                            dup_confirmado=True)
    else:
        habitual = d.get("precio_habitual") or d.get("precio_anterior")
        cand = {
            "url": chollometro.url_limpia(d["url"]),
            # solo el nombre del producto (sin precio ni tienda), como pide Chollometro
            "titulo": d["titulo"][:125],
            "actual": chollometro.eur(d["precio"]),
            "habitual": chollometro.eur(habitual) if habitual else "",
            "descripcion": d.get("descripcion") or chollometro.descripcion(d),
            "imagen": img,
        }
        res = puente.enviar("flujo_auto", candidatos=[cand], publicar=True,
                            dup_confirmado=True)

    ok = res.get("ok")
    datos = res.get("data")
    detalle = datos[0] if isinstance(datos, list) and datos else (datos or {})
    enviado = bool(ok and detalle.get("estado") == "enviado")
    url_oferta = detalle.get("url_oferta")

    if enviado:
        d["chollometro"] = True
        guardar_ofertas(ofertas)
        aviso = ("✅ Publicada y enviada a moderación"
                 if detalle.get("moderacion") else "✅ Publicada")
        texto = f"{aviso}:\n{d['titulo'][:80]}"
        if url_oferta:
            texto += f"\n\n🔗 {url_oferta}"
        api(token, "sendMessage", chat_id=chat, text=texto)
    else:
        estado = detalle.get("estado")
        motivo = (MOTIVOS.get(estado) or detalle.get("texto")
                  or res.get("error") or f"sin confirmación ({estado})")
        if estado == "duplicada" and detalle.get("precio_previo"):
            motivo = (f"ya hay una oferta parecida a "
                      f"{detalle['precio_previo']:.2f} € ({detalle.get('fecha') or '?'}) "
                      f"y no somos claramente más baratos")
        api(token, "sendMessage", chat_id=chat,
            text=f"⚠️ No puedo confirmar la publicación.\n{motivo[:300]}")


def detalles_nombre(d):
    try:
        import detalles
        info = detalles.analizar(d["titulo"])
        if info.get("marca"):
            return info["marca"]
    except Exception:
        pass
    return d["titulo"][:30]


def _par_txt(d):
    try:
        import chollometro
        ahora, _antes, _ = chollometro.precio_par(d)
        if ahora:
            return f"2 uds. {chollometro.eur(ahora)} €"
    except Exception:
        pass
    return "2 uds. con descuento"


def descripcion_cupon(d):
    marca = detalles_nombre(d)
    partes = [
        f"Promoción vigente en {d['tienda'].capitalize()}: {d['promo']} en {marca}.",
        "No hay código: el descuento se aplica solo al añadir la segunda unidad "
        "en el carrito.",
    ]

    try:
        import chollometro
        ahora, antes, pct = chollometro.precio_par(d)
        if ahora and antes:
            partes.append(
                f"Cuentas claras: dos unidades salen por "
                f"{chollometro.eur(ahora)} € frente a {chollometro.eur(antes)} € "
                f"({pct}% de ahorro real).")
    except Exception:
        pass

    partes.append("Se puede combinar entre referencias de la misma marca, así que "
                  "sirve para mezclar sabores o formatos.")
    partes.append("Consejo: comprueba en el carrito que aparece el descuento antes "
                  "de pagar, porque no se muestra en la ficha del producto.")
    partes.append("Precio y promoción comprobados al publicar; pueden cambiar.")
    return "\n\n".join(f"• {p}" if i else p for i, p in enumerate(partes))


def main():
    token, chat = cfg()
    offset = 0
    if OFFSET.exists():
        try:
            offset = json.loads(OFFSET.read_text(encoding="utf-8")).get("offset", 0)
        except Exception:
            pass

    print("escuchando botones...")
    _log(f"listener iniciado (PID {os.getpid()})")
    mantener_despierto()
    t_ultimo = time.time()
    while True:
        quizas_buscar()
        quizas_vuelos()
        quizas_gratis()
        mantener_despierto()
        ahora = time.time()
        if ahora - t_ultimo > 90:
            _log(f"reanudado tras pausa de {int(ahora - t_ultimo)} s (posible suspensión)")
        t_ultimo = ahora
        try:
            # sondeo corto (sin long-poll): si el PC se suspende no queda una
            # conexión abierta que pueda perder la pulsación al despertar
            r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates",
                             params={"offset": offset, "timeout": 0}, timeout=15)
            datos = r.json()
        except Exception as e:
            _log(f"getUpdates error: {type(e).__name__}")
            time.sleep(2)
            continue

        updates = datos.get("result", [])
        for upd in updates:
            offset = upd["update_id"] + 1
            OFFSET.write_text(json.dumps({"offset": offset}), encoding="utf-8")

            cq = upd.get("callback_query")
            if not cq:
                m = upd.get("message") or {}
                _log(f"update {upd['update_id']}: mensaje '{str(m.get('text') or '')[:60]}'")
                continue
            data = cq.get("data", "")
            _log(f"update {upd['update_id']}: botón '{data}'")
            try:
                api(token, "answerCallbackQuery", callback_query_id=cq["id"])
            except Exception:
                pass

            if data.startswith("pub:"):
                api(token, "sendMessage", chat_id=chat,
                    text="Comprobando precio y duplicados...")
                parar_pasada()
                verificar_y_publicar(token, chat, data.split(":", 1)[1])
            elif data == "otra":
                proponer.main()
            elif data.startswith("skip:"):
                oid = data.split(":", 1)[1]
                ofertas = cargar_ofertas()
                for o in ofertas:
                    if o["id"] == oid:
                        o["estado"] = "descartada"
                guardar_ofertas(ofertas)
                api(token, "sendMessage", chat_id=chat, text="Descartada.")

        if not updates:
            time.sleep(1.5)


if __name__ == "__main__":
    main()
