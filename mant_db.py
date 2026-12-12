# -*- coding: utf-8 -*-
"""Utilidades de mantenimiento de la BD."""
import sqlite3
import sys
from pathlib import Path

con = sqlite3.connect(Path(__file__).parent / "data" / "chollos.db")

if len(sys.argv) > 1 and sys.argv[1] == "borrar-cupon":
    codigo = sys.argv[2]
    con.execute("DELETE FROM cupones WHERE codigo = ?", (codigo,))
    con.commit()
    print(f"Cupón {codigo} eliminado")
elif len(sys.argv) > 1 and sys.argv[1] == "listar-cupones":
    for r in con.execute("SELECT id, tienda, codigo, descripcion, caduca, activo "
                         "FROM cupones"):
        print(r)
else:
    print("uso: python mant_db.py listar-cupones | borrar-cupon CODIGO")
con.close()
