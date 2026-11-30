"""Lectores de las fuentes raw (solo lectura; nunca modifican data/)."""

import pandas as pd
import pyogrio

from . import config as cfg

CENSO_PERS = cfg.RAW_CENSO / "csv-personas-censo-2017/microdato_censo2017-personas/Microdato_Censo2017-Personas.csv"
CENSO_HOG = cfg.RAW_CENSO / "csv-hogares-censo-2017/microdato_censo2017-hogares/Microdato_Censo2017-Hogares.csv"
CENSO_VIV = cfg.RAW_CENSO / "csv-viviendas-censo-2017/microdato_censo2017-viviendas/Microdato_Censo2017-Viviendas.csv"


def sintetica_personas():
    df = pyogrio.read_dataframe(cfg.RAW_SINTETICA / "personas_geo_v1.shp", read_geometry=False)
    df = df.rename(columns={"ID_ZONA_LO": "ID_ZONA_LOC"})
    for c in ["ID_ZONA_LOC", "NVIV", "NHOGAR", "PERSONAN", "PARENTESCO", "SEXO", "EDAD"]:
        df[c] = df[c].astype("int64")
    return df


def _csv_filtrado(path, cols, zonas, chunksize=2_000_000):
    partes = [ch[ch.ID_ZONA_LOC.isin(zonas)]
              for ch in pd.read_csv(path, sep=";", usecols=cols, chunksize=chunksize)]
    return pd.concat(partes, ignore_index=True)


def censo_personas(zonas):
    cols = ["COMUNA", "ID_ZONA_LOC", "NVIV", "NHOGAR", "PERSONAN", "P07", "P08", "P09", "P13",
            "P14", "P15", "P15A", "P17", "P18", "ESCOLARIDAD"]
    return _csv_filtrado(CENSO_PERS, cols, zonas)


def censo_hogares(zonas):
    return _csv_filtrado(CENSO_HOG, ["ID_ZONA_LOC", "NVIV", "NHOGAR", "TIPO_HOGAR", "TIPO_OPERATIVO"], zonas)


def censo_viviendas(zonas):
    cols = ["ID_ZONA_LOC", "NVIV", "P01", "P02", "P03A", "P03B", "P03C", "P04", "CANT_HOG", "CANT_PER"]
    return _csv_filtrado(CENSO_VIV, cols, zonas)


def casen_personas(region=cfg.REGION_BIOBIO_CASEN):
    cols = ["folio", "o", "region", "area", "pco1", "sexo", "edad", "esc", "educc", "activ", "numper",
            "v1", "v27a", "v2", "v4", "expr", "yautcorh", "varstrat", "varunit"]
    c = pd.read_stata(cfg.RAW_CASEN, columns=cols, convert_categoricals=False)
    return c[c.region == region].reset_index(drop=True)


def eod():
    hc = ["Folio", "DireccionComuna", "TamanoFamiliar", "TipoVivienda", "NumeroVehiculos",
          "TramoIngresoHogar", "FEH*FCHTH"]
    pc = ["Folio", "ordenpersona", "Sexo", "Parentesco", "Edad", "TenenciaLicenciaConducir",
          "EscolaridadNivel", "ActividadTrabaja", "ActividadEstudia", "ActividadJubilado",
          "ActividadDuenaCasa", "ActividadBuscaTrabajo1Vez", "ActividadCesante", "ActividadOtro",
          "FEP*FCTH*FCSE"]
    H = pd.concat([pd.read_excel(cfg.RAW_EOD, "HOGAR_LAB", usecols=hc).assign(muestra="LAB"),
                   pd.read_excel(cfg.RAW_EOD, "HOGAR_FDS", usecols=hc).assign(muestra="FDS")],
                  ignore_index=True)
    P = pd.concat([pd.read_excel(cfg.RAW_EOD, "PERS_LAB", usecols=pc).assign(muestra="LAB"),
                   pd.read_excel(cfg.RAW_EOD, "PERS_FDS", usecols=pc).assign(muestra="FDS")],
                  ignore_index=True)
    return H, P
