# -*- coding: utf-8 -*-
"""
Sube el proyecto al repositorio usando git real (dulwich), sin instalar git.

Estructura destino:
    /*.py, requirements.txt, data/, docs/, .github/

Uso: python push_git.py
"""
import shutil
from pathlib import Path

import yaml
from dulwich import porcelain

BASE = Path(__file__).parent
CLON = BASE / "data" / "_repo_push"

OBSOLETOS = ["index.html", "acerca.html", "afiliados.html", "contacto.html",
             "privacidad.html", "robots.txt", "sitemap.xml", "COMO-PUBLICAR.md",
             "oferta", "assets", "oferta22"]


def cfg():
    c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    g = c["github"]
    url = f"https://x-access-token:{g['token']}@github.com/{g['owner']}/{g['repo']}.git"
    return g, url


def copiar(origen: Path, destino: Path):
    if destino.exists():
        if destino.is_dir():
            shutil.rmtree(destino)
        else:
            destino.unlink()
    if origen.is_dir():
        shutil.copytree(origen, destino)
    else:
        shutil.copy2(origen, destino)


def main():
    g, url = cfg()
    if not CLON.exists():
        print("clonando...")
        porcelain.clone(url, str(CLON))
    else:
        try:
            porcelain.pull(str(CLON), url, b"refs/heads/main")
        except Exception:
            pass

    # limpiar obsoletos
    for nombre in OBSOLETOS:
        p = CLON / nombre
        if p.exists():
            shutil.rmtree(p) if p.is_dir() else p.unlink()

    # quitar scripts que ya no forman parte del proyecto
    for f in CLON.glob("*.py"):
        f.unlink()

    # copiar scripts y config
    for f in BASE.glob("*.py"):
        copiar(f, CLON / f.name)
    copiar(BASE / "requirements.txt", CLON / "requirements.txt")
    for doc in ("RESUMEN.md", "CHECKLIST.md"):
        if (BASE / doc).exists():
            copiar(BASE / doc, CLON / doc)

    # data (solo archivos, sin perfiles de navegador ni clones)
    destino_data = CLON / "data"
    destino_data.mkdir(exist_ok=True)
    for f in (BASE / "data").glob("*"):
        if f.is_file() and f.name not in ("cdp_cmd.json", "cdp_result.json"):
            copiar(f, destino_data / f.name)

    # docs y workflow
    copiar(BASE / "docs", CLON / "docs")
    copiar(BASE / ".github", CLON / ".github")

    print("añadiendo cambios...")
    porcelain.add(str(CLON), paths=["."])
    estado = porcelain.status(str(CLON))
    total = (len(estado.staged) + len(estado.unstaged)
             + len(estado.untracked))
    if total == 0:
        print("nada que subir")
        return

    print(f"archivos con cambios: {total}")
    porcelain.commit(str(CLON),
                     message=b"Automatizacion: scripts, datos y blog en docs",
                     author=b"chollos-bot <bot@users.noreply.github.com>")
    print("subiendo...")
    porcelain.push(str(CLON), url, b"refs/heads/main")
    print("✅ subido")


if __name__ == "__main__":
    main()
