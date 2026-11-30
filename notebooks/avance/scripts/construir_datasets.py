"""Construye las tablas de modelado (CASEN, EOD) y de aplicación (población Censo/sintética).

Uso:  python scripts/construir_datasets.py
Salidas (no versionadas, regenerables): data/processed/{modelado,aplicacion}/*.parquet
Control de calidad: results/tables/premodelado/control_construccion.csv
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from maa import config as cfg
from maa import features, fuentes

controles = []


def control(nombre, valor, esperado=None):
    ok = None if esperado is None else bool(valor == esperado)
    controles.append({"control": nombre, "valor": valor, "esperado": esperado, "ok": ok})
    print(f"{'OK ' if ok else '-- ' if ok is None else 'ERR'} {nombre}: {valor}" + (f" (esperado {esperado})" if esperado is not None else ""))
    if ok is False:
        raise AssertionError(nombre)


def main():
    for d in (cfg.MODELADO, cfg.APLICACION, cfg.TAB_PREMODELADO):
        d.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- población Censo/sintética
    syn = fuentes.sintetica_personas()
    zonas = set(syn.ID_ZONA_LOC)
    control("personas sintéticas", len(syn), 721364)
    pc = fuentes.censo_personas(zonas)
    hc = fuentes.censo_hogares(zonas)
    vc = fuentes.censo_viviendas(zonas)
    kp = ["ID_ZONA_LOC", "NVIV", "NHOGAR", "PERSONAN"]
    p = syn[kp + ["PARENTESCO", "SEXO", "EDAD"]].merge(pc, on=kp, how="left", validate="1:1")
    control("personas sintéticas sin fila censal", int(p.P07.isna().sum()), 0)
    control("parentesco/sexo/edad distintos al Censo",
            int(((p.PARENTESCO != p.P07) | (p.SEXO != p.P08) | (p.EDAD != p.P09)).sum()), 0)
    p = p.merge(hc, on=["ID_ZONA_LOC", "NVIV", "NHOGAR"], how="left", validate="m:1")
    control("unidades hogar", int(p[["ID_ZONA_LOC", "NVIV", "NHOGAR"]].drop_duplicates().shape[0]), 236549)
    part = p[p.TIPO_OPERATIVO == 1]
    control("hogares particulares", int(part[["ID_ZONA_LOC", "NVIV", "NHOGAR"]].drop_duplicates().shape[0]), 236156)
    control("personas en hogares particulares", len(part))
    control("personas en unidades colectivas (fuera del universo de modelos)", int((p.TIPO_OPERATIVO != 1).sum()), 9480)

    hog_ing = features.hogares_ingreso_censo(part, vc)
    control("filas aplicación ingreso (hogares)", len(hog_ing), 236156)
    control("hogares sin jefatura", int(236156 - len(hog_ing)), 0)
    hog_ing.to_parquet(cfg.APLICACION / "censo_hogares_ingreso.parquet", index=False)

    per_eod, hog_eod = features.tablas_censo_eod(part, vc)
    control("filas aplicación licencia (personas)", len(per_eod), len(part))
    control("filas aplicación vehículos (hogares)", len(hog_eod), 236156)
    per_eod.to_parquet(cfg.APLICACION / "censo_personas_eod.parquet", index=False)
    hog_eod.to_parquet(cfg.APLICACION / "censo_hogares_eod.parquet", index=False)

    # ---------------------------------------------------------------- CASEN
    c = fuentes.casen_personas()
    control("personas CASEN Biobío", len(c), 21532)
    ing = features.hogares_ingreso_casen(c)
    control("hogares CASEN Biobío", len(ing), 7177)
    control("tamaño derivado = numper CASEN", int((ing.x_tamano_hogar == ing.numper_casen).sum()), 7177)
    ing = ing.drop(columns="numper_casen")
    ing.to_parquet(cfg.MODELADO / "casen_ingreso.parquet", index=False)

    # ---------------------------------------------------------------- EOD
    H, P = fuentes.eod()
    lic, veh = features.tablas_eod(H, P)
    control("personas EOD", len(lic), 26328)
    control("hogares EOD", len(veh), 8303)
    control("hogares EOD sin comuna homologada", int((veh.x_comuna == "<NA>").sum()), 0)
    lic.to_parquet(cfg.MODELADO / "eod_licencia.parquet", index=False)
    veh.to_parquet(cfg.MODELADO / "eod_vehiculos.parquet", index=False)

    for nombre, df in [("casen_ingreso", ing), ("eod_licencia", lic), ("eod_vehiculos", veh),
                       ("censo_hogares_ingreso", hog_ing), ("censo_personas_eod", per_eod),
                       ("censo_hogares_eod", hog_eod)]:
        bad = [c for c in df.columns if c.startswith("x_") and ("w_" in c or "expr" in c or "FE" in c)]
        control(f"{nombre}: pesos entre predictores", len(bad), 0)

    pd.DataFrame(controles).to_csv(cfg.TAB_PREMODELADO / "control_construccion.csv", index=False)


if __name__ == "__main__":
    main()
