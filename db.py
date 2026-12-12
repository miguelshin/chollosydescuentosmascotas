# -*- coding: utf-8 -*-
"""
Base de datos local (SQLite) para:
  - historial de precios  -> detectar mínimos históricos
  - cupones               -> aplicarlos automáticamente al publicar
  - registro de publicaciones

Uso rápido:
    python db.py stats
    python db.py cupon kiwoko "PEPE10" "10% en pienso"
"""
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
RUTA = BASE / "data" / "chollos.db"


def conectar():
    RUTA.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(RUTA)
    con.row_factory = sqlite3.Row
    con.executescript("""
    CREATE TABLE IF NOT EXISTS precios (
        oferta_id TEXT NOT NULL,
        tienda    TEXT,
        titulo    TEXT,
        precio    REAL NOT NULL,
        fecha     TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_precios_id ON precios(oferta_id);

    CREATE TABLE IF NOT EXISTS cupones (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        tienda      TEXT NOT NULL,
        codigo      TEXT NOT NULL,
        descripcion TEXT,
        caduca      TEXT,
        activo      INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS publicaciones (
        oferta_id TEXT PRIMARY KEY,
        tienda    TEXT,
        titulo    TEXT,
        precio    REAL,
        descuento INTEGER,
        canal     TEXT,
        fecha     TEXT NOT NULL
    );
    """)
    return con


def registrar_precio(oferta):
    """Guarda la observación de precio y devuelve (minimo_previo, es_minimo)."""
    con = conectar()
    previos = [r["precio"] for r in con.execute(
        "SELECT precio FROM precios WHERE oferta_id = ?", (oferta["id"],))]
    con.execute("INSERT INTO precios VALUES (?,?,?,?,?)",
                (oferta["id"], oferta.get("tienda"), oferta.get("titulo"),
                 oferta["precio"], datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()
    if not previos:
        return None, False
    minimo = min(previos)
    # solo es "mínimo histórico" si hay al menos 2 observaciones previas
    es_minimo = len(previos) >= 2 and oferta["precio"] <= minimo
    return minimo, es_minimo


def minimo(oferta_id):
    con = conectar()
    r = con.execute("SELECT MIN(precio) AS m, COUNT(*) AS n FROM precios "
                    "WHERE oferta_id = ?", (oferta_id,)).fetchone()
    con.close()
    return r["m"], r["n"]


def cupon_para(tienda, titulo=""):
    """Cupón activo de esa tienda (el más reciente)."""
    con = conectar()
    filas = con.execute(
        "SELECT * FROM cupones WHERE activo = 1 AND lower(tienda) = lower(?) "
        "ORDER BY id DESC", (tienda,)).fetchall()
    con.close()
    hoy = datetime.now().date().isoformat()
    for f in filas:
        if not f["caduca"] or f["caduca"] >= hoy:
            return dict(f)
    return None


def registrar_publicacion(oferta, canal):
    con = conectar()
    con.execute("INSERT OR REPLACE INTO publicaciones VALUES (?,?,?,?,?,?,?)",
                (oferta["id"], oferta.get("tienda"), oferta.get("titulo"),
                 oferta.get("precio"), oferta.get("descuento"), canal,
                 datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()


def stats():
    con = conectar()
    print("Productos con historial:", con.execute(
        "SELECT COUNT(DISTINCT oferta_id) FROM precios").fetchone()[0])
    print("Observaciones de precio:", con.execute(
        "SELECT COUNT(*) FROM precios").fetchone()[0])
    print("Cupones activos:", con.execute(
        "SELECT COUNT(*) FROM cupones WHERE activo=1").fetchone()[0])
    print("Publicaciones:", con.execute(
        "SELECT COUNT(*) FROM publicaciones").fetchone()[0])
    print("\nÚltimas publicaciones:")
    for r in con.execute("SELECT fecha, tienda, descuento, titulo FROM publicaciones "
                         "ORDER BY fecha DESC LIMIT 8"):
        print(f"  {r['fecha'][:16]} {r['tienda']:<12} -{r['descuento']}% "
              f"{r['titulo'][:55]}")
    con.close()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        stats()
    elif len(sys.argv) > 3 and sys.argv[1] == "cupon":
        con = conectar()
        con.execute("INSERT INTO cupones (tienda, codigo, descripcion, caduca) "
                    "VALUES (?,?,?,?)",
                    (sys.argv[2], sys.argv[3],
                     sys.argv[4] if len(sys.argv) > 4 else "",
                     sys.argv[5] if len(sys.argv) > 5 else None))
        con.commit()
        con.close()
        print("Cupón guardado.")
    else:
        print(__doc__)
