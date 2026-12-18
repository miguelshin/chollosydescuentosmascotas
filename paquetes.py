# -*- coding: utf-8 -*-
"""
Paquetes vuelo + hotel reales de Skyscanner (misma búsqueda que su web).
Devuelve hoteles concretos con precio total del paquete y proveedor
(Logitravel, Expedia, Trip.com, lastminute.com, Sembo...).
"""
import json
import re
import time
import uuid

import requests

import sky

BASE_URL = "https://www.skyscanner.es/g/fetch-service/api/search/v1"
CABECERAS = {
    "accept": "application/json",
    "accept-language": "es-ES,es;q=0.9",
    "content-type": "application/json",
    "origin": "https://www.skyscanner.es",
    "referer": "https://www.skyscanner.es/",
    "user-agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
}
ESTRELLAS = {"STARS_ONE_STAR": 1, "STARS_TWO_STAR": 2, "STARS_THREE_STAR": 3,
             "STARS_FOUR_STAR": 4, "STARS_FIVE_STAR": 5}
COMIDAS = {
    "HOTEL_MEAL_PLAN_NOT_INCLUDED": "solo alojamiento",
    "HOTEL_MEAL_PLAN_BREAKFAST": "desayuno incluido",
    "HOTEL_MEAL_PLAN_HALF_BOARD": "media pensión",
    "HOTEL_MEAL_PLAN_FULL_BOARD": "pensión completa",
    "HOTEL_MEAL_PLAN_ALL_INCLUSIVE": "todo incluido",
    "HOTEL_MEAL_PLAN_SELF_CATERING": "apartamento",
}


def _leg(yo, yd, fecha):
    return {"origin": {"location": {"entityId": yo}},
            "destination": {"location": {"entityId": yd}},
            "departure": {"specificity": "DATE_SPECIFICITY_DAY",
                          "dateTime": {"year": fecha.year, "month": fecha.month,
                                       "day": fecha.day}}}


def _duracion_leg(leg):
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
                from datetime import datetime
                return datetime.fromisoformat(x)
            from datetime import datetime
            return datetime(int(x["year"]), int(x["month"]), int(x["day"]),
                            int(x.get("hour") or 0), int(x.get("minute") or 0))
        return max(0, int((conv(arr) - conv(dep)).total_seconds() // 60))
    except Exception:
        return 0


def _precio(be):
    total = ((be.get("price") or {}).get("total") or {})
    try:
        val = float(total.get("amount"))
    except (TypeError, ValueError):
        return None
    if str(total.get("unit") or "").endswith("CENTI"):
        val /= 100.0
    return val


def buscar(origen, destino, salida, vuelta, adultos=1):
    """Busca paquetes reales vuelo+hotel y devuelve lista de hoteles concretos
    (uno por hotel, con su mejor precio total)."""
    cli = sky.Cliente()
    yo, yd = cli.entidad(origen), cli.entidad(destino)
    if not yo or not yd:
        return []
    s = requests.Session()
    s.headers.update(CABECERAS)
    try:
        s.get("https://www.skyscanner.es/", timeout=25)
    except Exception:
        pass
    body = {"searchDefinition": {
        "requestContext": {
            "culture": {"currencyCode": "EUR", "market": "ES", "locale": "es-ES"},
            "consent": {"infoConsentGiven": False, "advertsConsentGiven": False},
            "attributes": {"source.platform": "WEB",
                           "source.channel_id": "packages-website",
                           "source.device_type": "web",
                           "tracking.trusted_funnel_id": str(uuid.uuid4())},
        },
        "intent": {
            "transport": [_leg(yo, yd, salida), _leg(yd, yo, vuelta)],
            "travellers": [{} for _ in range(max(1, adultos))],
        },
        "queries": [{"queryId": "packages", "fetchOptions": {"requestAll": True},
                     "packagesScope": {}}],
        "enrichments": {
            "agent": {"names": True},
            "carrier": {"names": True, "airlineIds": True},
            "geo": {"names": True, "iataCodes": True, "districtNames": True,
                    "cityNames": True},
            "hotel": {"accommodationType": True, "address": True, "chainGroup": True,
                      "reviewSummary": True, "stars": True},
        },
    }}
    try:
        r = s.post(BASE_URL, json=body, timeout=45)
        if r.status_code != 200:
            return []
        d = r.json()
    except Exception:
        return []
    # la búsqueda de paquetes es asíncrona: si hay cursor, seguir preguntando
    for _ in range(8):
        try:
            rs = d.get("resultSets") or []
            if not rs:
                break
            succ = rs[0].get("success") or {}
            pp = succ.get("pollingProgress") or {}
            agentes = pp.get("agents") or []
            if agentes and all(a.get("progressStatus") == "PROGRESS_STATUS_COMPLETED"
                               for a in agentes):
                break
            fr = succ.get("fetchResponse") or {}
            cur = (fr.get("intermediateResults") or {}).get("pollingCursor")
            if not cur:
                break
            time.sleep(1.2)
            g = s.post(BASE_URL, json={"searchContinuation": {"resultSetCursors": [cur]}},
                       timeout=45)
            if g.status_code != 200:
                break
            d = g.json()
        except Exception:
            break
    try:
        pool = d.get("resultsPool") or {}
        enr = d.get("enrichmentData") or {}
        geo = (enr.get("geo") or {}).get("geoEntities") or {}
        hoteles = (enr.get("hotel") or {}).get("hotels") or {}
        agentes = (enr.get("agent") or {}).get("agents") or {}
        filas = {}
        # duración máxima por trayecto, calculada con el vuelo directo más
        # corto de los paquetes (o el más corto disponible si no hay directo)
        directas, todas_durs = [], []
        for v in pool.values():
            its0 = ((v or {}).get("packageBookableItinerary") or {}).get("itinerary") or {}
            legs0 = ((its0.get("transportItinerary") or {}).get("legs") or [])
            durs0 = [d for d in (_duracion_leg(l) for l in legs0) if d > 0]
            if not durs0:
                continue
            todas_durs.extend(durs0)
            if all(len(l.get("segments") or []) <= 1 for l in legs0):
                directas.extend(durs0)
        base = min(directas) if directas else (min(todas_durs) if todas_durs else None)
        tope = sky.max_duracion_min(base)
        for clave, v in pool.items():
            it = (v or {}).get("packageBookableItinerary") or {}
            its = it.get("itinerary") or {}
            legs = ((its.get("transportItinerary") or {}).get("legs") or [])
            durs = [d for d in (_duracion_leg(l) for l in legs) if d > 0]
            if tope and durs and max(durs) > tope:
                continue
            hi = (its.get("hotelItineraries") or [{}])[0]
            h_id = ((hi.get("location") or {}).get("entityId"))
            if not h_id:
                continue
            ginfo = geo.get(h_id) or {}
            nombre = ginfo.get("name")
            if not nombre:
                continue
            hinfo = hoteles.get(h_id) or {}
            estrellas = ESTRELLAS.get(hinfo.get("stars"), 0)
            resumen = hinfo.get("reviewSummary") or {}
            score = resumen.get("score")
            opiniones = resumen.get("reviewCount")
            tipo = hinfo.get("accommodationType") or ""
            mejor = None
            meal = None
            for opt in it.get("bookableOptions") or []:
                for be in opt.get("bookableElements") or []:
                    pr = _precio(be)
                    if pr is None:
                        continue
                    if mejor is None or pr < mejor[0]:
                        ag = agentes.get(be.get("agentId"), {}).get("name")
                        try:
                            meal = (((be.get("fareDetails") or {}).get("packageFareDetails") or {})
                                    .get("hotelFareDetails") or {}).get("hotelMealPlan")
                        except Exception:
                            meal = None
                        mejor = (pr, ag)
            if not mejor:
                continue
            escalas = sum(max(0, len(l.get("segments") or []) - 1) for l in legs)
            fila = {
                "hotel": nombre, "hotel_id": h_id, "estrellas": estrellas,
                "score": score, "opiniones": opiniones,
                "tipo": tipo, "precio": mejor[0], "agente": mejor[1],
                "comida": COMIDAS.get(meal, meal), "escalas": escalas,
                "noches": max(1, (vuelta - salida).days),
            }
            viejo = filas.get(nombre)
            if viejo is None or fila["precio"] < viejo["precio"]:
                filas[nombre] = fila
        out = sorted(filas.values(), key=lambda x: x["precio"])
        # anotar el más barato de cada categoría útil
        for fila in out:
            fila["es_hostal"] = ("HOSTEL" in (fila.get("tipo") or "")
                                 or "albergue" in fila["hotel"].lower())
        return out
    except Exception:
        return []


def mejor(lista):
    """Elige un paquete con HOTEL concreto: mínimo 3 estrellas, nunca albergues,
    hostales ni apartamentos. Si no hay ninguno válido, devuelve None."""
    if not lista:
        return None
    validos = [x for x in lista
               if x.get("estrellas", 0) >= 3
               and not x.get("es_hostal")
               and ("HOTEL" in (x.get("tipo") or "") or "RESORT" in (x.get("tipo") or ""))]
    if not validos:
        return None
    # entre los hoteles 3★+ válidos, preferir los bien valorados (>=3.5)
    buenos = [x for x in validos if (x.get("score") or 0) >= 3.5]
    return min(buenos or validos, key=lambda x: x["precio"])


def url(origen, destino, salida, vuelta):
    return (f"https://www.skyscanner.es/paquetes-vacaciones/"
            f"{origen}/{destino}/{salida.isoformat()}/{vuelta.isoformat()}"
            f"?adultsv2=1&sort=CHEAPEST")
