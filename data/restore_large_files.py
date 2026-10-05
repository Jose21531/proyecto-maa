"""Reconstruye los archivos de datos grandes después de clonar el repositorio."""

from pathlib import Path
import gzip
import hashlib
import os
import shutil


ROOT = Path(__file__).resolve().parent
PERSONAS_GZ = ROOT / "Censo/csv-personas-censo-2017/microdato_censo2017-personas/Microdato_Censo2017-Personas.csv.gz"
PERSONAS_SHA256 = "e64194628fde3362f1ecd30ca60f3fc4e15cdb4e5de3c9de7f585c399d1aa8aa"
ORIGINAL_SIZES = {
    "Casen/casen_2017.dta/casen_2017.dta": 594605092,
    "Censo/csv-hogares-censo-2017/microdato_censo2017-hogares/Microdato_Censo2017-Hogares.csv": 194343312,
    "Censo/csv-personas-censo-2017/microdato_censo2017-personas/Microdato_Censo2017-Personas.csv": 2631578367,
    "Censo/csv-viviendas-censo-2017/microdato_censo2017-viviendas/Microdato_Censo2017-Viviendas.csv": 379973627,
    "Synthetic Population - Concepción/personas_geo_v1.dbf": 104598070,
}


def rebuild_personas_archive():
    parts = sorted(PERSONAS_GZ.parent.glob(PERSONAS_GZ.name + ".part*"))
    if len(parts) != 4:
        raise ValueError(f"Se esperaban 4 partes del Censo; se encontraron {len(parts)}")
    if not PERSONAS_GZ.exists():
        temp = Path(str(PERSONAS_GZ) + ".restore.tmp")
        with temp.open("wb") as output:
            for part in parts:
                with part.open("rb") as source:
                    shutil.copyfileobj(source, output, 1024 * 1024)
        os.replace(temp, PERSONAS_GZ)
    digest = hashlib.sha256()
    with PERSONAS_GZ.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != PERSONAS_SHA256:
        raise ValueError("El archivo comprimido de personas no coincide con el SHA-256 esperado")
    print("Censo personas: partes unidas y verificadas")


def restore_one(relative_path, expected_size):
    original = ROOT / relative_path
    if original.exists():
        if original.stat().st_size != expected_size:
            raise ValueError(f"Tamaño inesperado: {original}")
        print(f"Ya existe: {relative_path}")
        return
    archive = Path(str(original) + ".gz")
    temp = Path(str(original) + ".restore.tmp")
    with gzip.open(archive, "rb") as source, temp.open("wb") as output:
        shutil.copyfileobj(source, output, 1024 * 1024)
    if temp.stat().st_size != expected_size:
        temp.unlink()
        raise ValueError(f"Tamaño reconstruido inesperado: {relative_path}")
    os.replace(temp, original)
    print(f"Restaurado: {relative_path}")


if __name__ == "__main__":
    rebuild_personas_archive()
    for path, size in ORIGINAL_SIZES.items():
        restore_one(path, size)
