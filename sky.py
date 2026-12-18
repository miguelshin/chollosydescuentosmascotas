# -*- coding: utf-8 -*-
"""
Cliente ligero para la búsqueda de vuelos ida y vuelta de Skyscanner
(la misma API web que usa su página de resultados).

Se usa para vuelos redondos: Palma en verano y escapadas de Semana Santa.
"""
import json
import threading
import time
import uuid
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

import requests

BASE = Path(__file__).resolve().parent
CACHE = BASE / "data" / "sky_entidades.json"
CABECERAS = {
    "accept": "application/json",
    "accept-language": "es-ES,es;q=0.9",
    "user-agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
    "origin": "https://www.skyscanner.es",
    "referer": "https://www.skyscanner.es/",
}
_LOCK = threading.Lock()
_CACHE = None


def _cache():
    global _CACHE
    if _CACHE is None:
        try:
            _CACHE = json.loads(CACHE.read_text(encoding="utf-8"))
        except Exception:
            _CACHE = {}
    return _CACHE


def _guardar_cache():
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(_cache(), ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


class Cliente:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update(CABECERAS)
        self.s.get("https://www.skyscanner.es/", timeout=25)
        self.view_id = str(uuid.uuid4())
        self.traveller = str(uuid.uuid4())

    def _h(self):
        return {
            "content-type": "application/json",
            "origin": "https://www.skyscanner.es",
            "referer": "https://www.skyscanner.es/",
            "x-skyscanner-channelid": "website",
            "x-skyscanner-currency": "EUR",
            "x-skyscanner-locale": "es-ES",
            "x-skyscanner-market": "ES",
            "x-skyscanner-traveller-context": self.traveller,
            "x-skyscanner-viewid": self.view_id,
        }

    def entidad(self, codigo):
        codigo = (codigo or "").strip().upper()
        if not codigo:
            return None
        with _LOCK:
            c = _cache()
            if codigo in c:
                return c[codigo]
        try:
            url = (f"https://www.skyscanner.es/g/autosuggest-search/api/v1/search-flight/"
                   f"ES/es-ES/{quote(codigo)}?isSearchWeb=true&isSearchApp=true"
                   f"&useFacets=true&language=es-ES")
            r = self.s.get(url, timeout=25)
            lista = r.json() if r.status_code == 200 else []
            elegido = None
            for it in lista:
                if isinstance(it, dict) and str(it.get("PlaceId", "")).upper() == codigo and it.get("GeoId"):
                    elegido = it
                    break
            if not elegido:
                for it in lista:
                    if isinstance(it, dict) and it.get("GeoId") and it.get("PlaceId"):
                        elegido = it
                        break
            if elegido:
                with _LOCK:
                    _cache()[codigo] = str(elegido["GeoId"])
                    _guardar_cache()
                return str(elegido["GeoId"])
        except Exception:
            pass
        return None

    def buscar(self, origen, destino, salida, vuelta, adultos=1):
        """ Ida y vuelta (origen/destino: IATA; salida/vuelta: date).
        Devuelve lista de itinerarios con precio total, escalas y aerolínea."""
        yo, yd = self.entidad(origen), self.entidad(destino)
        if not yo or not yd:
            return []

        def leg(a, b, f):
            return {"legOrigin": {"@type": "entity", "entityId": a},
                    "legDestination": {"@type": "entity", "entityId": b},
                    "dates": {"@type": "date", "year": str(f.year),
                              "month": f"{f.month:02d}", "day": f"{f.day:02d}"}}
        body = {"cabinClass": "ECONOMY", "childAges": [], "adults": adultos,
                "preferDirects": False,
                "legs": [leg(yo, yd, salida), leg(yd, yo, vuelta)]}
        try:
            r = self.s.post("https://www.skyscanner.es/g/radar/api/v2/web-unified-search/",
                            json=body, headers=self._h(), timeout=40)
            if r.status_code != 200:
                return []
            d = r.json()
        except Exception:
            return []
        sid = (d.get("context") or {}).get("sessionId")
        its = (d.get("itineraries") or {}).get("results") or []
        # El POST ya suele traer los primeros resultados (10). El GET de poll
        # puede responder "complete" con 0 resultados: en ese caso NO se pisan
        # los del POST.
        for _ in range(3):
            status = (d.get("context") or {}).get("status")
            istatus = (d.get("itineraries") or {}).get("context", {}).get("status")
            if status == "complete" or istatus == "complete" or not sid:
                break
            time.sleep(1.5)
            try:
                g = self.s.get(
                    f"https://www.skyscanner.es/g/radar/api/v2/web-unified-search/{sid}",
                    headers=self._h(), timeout=40)
                if g.status_code != 200:
                    break
                d = g.json()
                nuevos = (d.get("itineraries") or {}).get("results") or []
                if nuevos:
                    its = nuevos
            except Exception:
                break
        out = []
        for it in its:
            try:
                precio = float((it.get("price") or {}).get("raw") or 0)
            except (TypeError, ValueError):
                continue
            if precio <= 0:
                continue
            legs = it.get("legs") or []
            if len(legs) < 2:
                continue
            directo = all((l.get("stopCount") or 0) == 0 for l in legs)
            aerolinea = None
            try:
                segs = legs[0].get("segments") or []
                if segs:
                    mc = segs[0].get("marketingCarrier") or {}
                    aerolinea = mc.get("name") or mc.get("displayCode")
            except Exception:
                pass
            durs = [_duracion_leg(l) for l in legs]
            out.append({"precio": precio, "directo": directo,
                        "aerolinea": aerolinea,
                        "escalas": sum((l.get("stopCount") or 0) for l in legs),
                        "_durs": [d for d in durs if d > 0],
                        "legs": legs,
                        "url": (f"https://www.skyscanner.es/transport/flights/{origen}/"
                                f"{destino}/{salida:%Y%m%d}/{vuelta:%Y%m%d}/"
                                f"?adults=1&adultsv2=1&cabinclass=economy&children=0"
                                f"&infants=0&rtn=1&preferdirects=false")})
        # duración máxima por trayecto (con escalas): 7 h en cortos, hasta
        # 21 h en largos; se calcula a partir del vuelo directo más corto
        directas = [d for o in out if o["directo"] for d in o["_durs"]]
        todas = [d for o in out for d in o["_durs"]]
        base = min(directas) if directas else (min(todas) if todas else None)
        tope = max_duracion_min(base)
        filtrados = []
        for o in out:
            durs = o.pop("_durs")
            if tope and durs and max(durs) > tope:
                continue
            if durs:
                o["duracion_max"] = max(durs)
            filtrados.append(o)
        filtrados.sort(key=lambda x: x["precio"])
        return filtrados


def mejor(cliente, origen, destino, salida, vuelta):
    """Itinerario más barato (y el más barato directo) para esas fechas."""
    res = cliente.buscar(origen, destino, salida, vuelta)
    if not res:
        return None
    directos = [x for x in res if x["directo"]]
    return {"mejor": res[0], "mejor_directo": directos[0] if directos else None,
            "n": len(res)}


def _duracion_leg(leg):
    """Duración de un tramo en minutos (campo durationMinutes o por horas)."""
    try:
        d = int(leg.get("durationMinutes") or 0)
        if d > 0:
            return d
    except (TypeError, ValueError):
        pass
    try:
        dep, arr = leg.get("departure"), leg.get("arrival")
        def conv(x):
            if isinstance(x, str):
                return datetime.fromisoformat(x)
            return datetime(int(x["year"]), int(x["month"]), int(x["day"]),
                            int(x.get("hour") or 0), int(x.get("minute") or 0))
        return max(0, int((conv(arr) - conv(dep)).total_seconds() // 60))
    except Exception:
        return 0


def max_duracion_min(base_min):
    """Duración máxima por trayecto para un vuelo con escalas.
    - Base corta (Madrid-Londres ~2,5 h): hasta 7 h (mínimo).
    - Base larga (Tokio ~14 h): proporcional, con tope de 21 h.
    - Si ni el mejor trayecto baja de 21 h (p. ej. Polinesia): permite hasta 1,15x.
    """
    if not base_min:
        return None
    if base_min > 1260:
        return int(base_min * 1.15)
    return max(420, min(1260, int(base_min * 1.5)))


def rango_finde(mes, anio=2027):
    """Un jueves→lunes (4 días) y un sábado→sábado (7 días) de cada mes."""
    import calendar
    # findes: segundo viernes y tercer sábado
    dias_viernes = [d for d in range(8, 15) if date(anio, mes, d).weekday() == 4]
    dias_sabado = [d for d in range(8, 17) if date(anio, mes, d).weekday() == 5]
    out = []
    if dias_viernes:
        v = date(anio, mes, dias_viernes[0])
        out.append((v, date.fromordinal(v.toordinal() + 3)))   # viernes→lunes
    if dias_sabado:
        s = date(anio, mes, dias_sabado[0])
        out.append((s, date.fromordinal(s.toordinal() + 7)))   # sábado→sábado
    return out
