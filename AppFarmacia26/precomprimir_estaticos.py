"""Genera copias .gz de los archivos grandes de Flet durante el build.

Flet comprime ``main.dart.wasm`` (9,3 MB) en la primera petición y guarda la
copia en un directorio temporal. En el plan free de Render (0,1 CPU) esa
compresión tarda varios segundos y la paga el primer visitante tras cada
despliegue o reinicio.

Este script se ejecuta en ``docker build`` y deja los .gz listos para que el
servidor los entregue tal cual, sin gastar CPU en tiempo de ejecución.
"""

from __future__ import annotations

import gzip
import os
import shutil
from pathlib import Path

from flet_web import get_package_web_dir

ARCHIVOS = [
    "main.dart.js",
    "main.dart.wasm",
    "main.dart.mjs",
    "flutter_bootstrap.js",
    "python.js",
    "canvaskit/canvaskit.wasm",
    "canvaskit/canvaskit.js",
    "assets/FontManifest.json",
    "assets/fonts/MaterialIcons-Regular.otf",
    "assets/packages/cupertino_icons/assets/CupertinoIcons.ttf",
]


def main() -> None:
    origen = Path(get_package_web_dir())
    destino = Path(__file__).with_name("_estaticos_gz")
    if destino.exists():
        shutil.rmtree(destino)

    total = 0
    for relativo in ARCHIVOS:
        archivo = origen / relativo
        if not archivo.is_file():
            print(f"[precompresion] omitido (no existe): {relativo}")
            continue
        salida = destino / (relativo + ".gz")
        salida.parent.mkdir(parents=True, exist_ok=True)
        with open(archivo, "rb") as src, open(salida, "wb") as raw:
            with gzip.GzipFile(
                filename="", mode="wb", compresslevel=9, fileobj=raw, mtime=0
            ) as gz:
                shutil.copyfileobj(src, gz)
        ahorro = archivo.stat().st_size - salida.stat().st_size
        total += ahorro
        print(
            f"[precompresion] {relativo}: "
            f"{archivo.stat().st_size / 1024 / 1024:.2f} MB -> "
            f"{salida.stat().st_size / 1024 / 1024:.2f} MB"
        )
    print(f"[precompresion] ahorro total: {total / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
