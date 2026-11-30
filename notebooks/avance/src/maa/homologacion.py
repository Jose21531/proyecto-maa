"""Reglas de homologación Censo 2017 ↔ CASEN 2017 ↔ EOD 2015.

Cada función recodifica una variable de una fuente a una categoría común. Las reglas son
deterministas y se derivan de los diccionarios oficiales (ver docs/especificacion_modelos.md);
no aprenden de los datos, por lo que pueden aplicarse antes del split sin generar leakage.
Los valores no aplica / missing se devuelven como NaN.
"""

import numpy as np
import pandas as pd


def _map(s, mapping):
    return pd.Series(s).map(mapping)


# ---------------------------------------------------------------- educación (7 grupos, CASEN educc)
# educc CASEN: 0 sin educación formal, 1 básica inc., 2 básica comp., 3 media inc.,
# 4 media comp., 5 superior inc., 6 superior comp. Se verificó (22/11/2026) que educc se
# construye desde e6a (nivel) + e6b (último curso aprobado); preescolar y especial = 0.
EDUC7_LABELS = {0: "sin_educ_formal", 1: "basica_inc", 2: "basica_comp", 3: "media_inc",
                4: "media_comp", 5: "superior_inc", 6: "superior_comp"}


def educ7_casen(educc):
    s = pd.Series(educc, dtype="float")
    return s.where(s.between(0, 6))


def educ7_censo(p15, p15a, p13):
    """Reproduce educc con P15 (nivel), P15A (completó el nivel) y P13 (asistencia)."""
    p15, p15a, p13 = (pd.Series(v).reset_index(drop=True) for v in (p15, p15a, p13))
    out = pd.Series(np.nan, index=p15.index)
    comp = p15a == 1
    inc = p15a == 2
    out[p15.between(1, 4)] = 0                      # preescolar y especial
    out[(p15 == 98) & (p13 == 3)] = 0              # nunca asistió
    basica = p15.isin([5, 6])
    out[basica & comp] = 2
    out[basica & inc] = 1
    media = p15.isin([7, 8, 9, 10])
    out[media & comp] = 4
    out[media & inc] = 3
    sup = p15.isin([11, 12])
    out[sup & comp] = 6
    out[sup & inc] = 5
    out[p15.isin([13, 14])] = 6                     # postgrado: superior completa (igual que CASEN)
    return out


# ---------------------------------------------------------------- educación (6 grupos, EOD)
# EOD EscolaridadNivel: 1 prebásica, 2 primaria/básica, 3 secundaria, 4 técnico-profesional,
# 5 univ. incompleto, 6 univ. completo, 7 especial, 8 ninguno. El diccionario no aclara si el 4
# incluye la media técnico-profesional. Evidencia (22/11/2026): asignar la media TP del Censo
# (P15 8, 10) a "media" y solo técnico superior (P15 11) a "tecnica" reduce la distancia de
# variación total EOD–Censo (≥17 años, 6 comunas) de 0,154 a 0,060; además EOD pregunta por
# título solo en niveles 4–6. Se adopta esa regla.
EDUC6_ORDEN = ["sin_educ", "basica", "media", "tecnica", "univ_inc", "univ_comp"]


def educ6_eod(nivel):
    return _map(nivel, {1: "sin_educ", 7: "sin_educ", 8: "sin_educ", 2: "basica", 3: "media",
                        4: "tecnica", 5: "univ_inc", 6: "univ_comp"})


def educ6_censo(p15, p15a, p13):
    p15, p15a, p13 = (pd.Series(v).reset_index(drop=True) for v in (p15, p15a, p13))
    out = pd.Series(np.nan, index=p15.index, dtype="object")
    out[p15.between(1, 4) | ((p15 == 98) & (p13 == 3))] = "sin_educ"
    out[p15.isin([5, 6])] = "basica"
    out[p15.isin([7, 8, 9, 10])] = "media"
    out[p15 == 11] = "tecnica"
    out[(p15 == 12) & (p15a == 2)] = "univ_inc"
    out[((p15 == 12) & (p15a == 1)) | p15.isin([13, 14])] = "univ_comp"
    return out


def educ6_rank(s):
    return pd.Series(s).map({k: i for i, k in enumerate(EDUC6_ORDEN)})


# ---------------------------------------------------------------- actividad
def activ3_casen(activ):
    return _map(activ, {1: "ocupado", 2: "desocupado", 3: "inactivo"})


def activ3_censo(p17):
    s = pd.Series(p17)
    return s.map(lambda v: "ocupado" if v in (1, 2, 3) else "desocupado" if v == 4
                 else "inactivo" if v in (5, 6, 7, 8) else np.nan)


ACTIV6 = {1: "ocupado", 2: "ocupado", 3: "ocupado", 4: "busca_empleo", 5: "estudia",
          6: "quehaceres", 7: "jubilado", 8: "otra"}


def activ6_censo(p17, edad):
    out = _map(p17, ACTIV6).reset_index(drop=True)
    out[pd.Series(edad).reset_index(drop=True) < 15] = "menor15"
    return out


def activ6_eod(df, edad_col="Edad"):
    """Indicadores binarios EOD → una categoría, con precedencia en el orden de P17."""
    reglas = [("ActividadTrabaja", "ocupado"), ("ActividadCesante", "busca_empleo"),
              ("ActividadBuscaTrabajo1Vez", "busca_empleo"), ("ActividadEstudia", "estudia"),
              ("ActividadDuenaCasa", "quehaceres"), ("ActividadJubilado", "jubilado"),
              ("ActividadOtro", "otra")]
    out = pd.Series(np.nan, index=df.index, dtype="object")
    for col, cat in reversed(reglas):  # la última asignación (mayor precedencia) prevalece
        out[df[col] == 1] = cat
    out[df[edad_col] < 15] = "menor15"
    return out


# ---------------------------------------------------------------- parentesco y composición
def parentesco5_censo(p07):
    s = pd.Series(p07)
    return s.map(lambda v: "jefe" if v == 1 else "pareja" if v in (2, 3, 4) else "hijo"
                 if v in (5, 6) else "otro_familiar" if 7 <= v <= 14 else "no_familiar"
                 if v in (15, 16) else np.nan)


def parentesco5_eod(par):
    return _map(par, {1: "jefe", 2: "pareja", 3: "hijo", 4: "otro_familiar", 5: "no_familiar",
                      6: "no_familiar", 7: "no_familiar"})


def parentesco_casen(pco1):
    s = pd.Series(pco1)
    return s.map(lambda v: "jefe" if v == 1 else "pareja" if v in (2, 3) else "hijo"
                 if v in (4, 5, 6) else "otro_familiar" if 7 <= v <= 13 else "no_familiar"
                 if v == 14 else "servicio_domestico" if v == 15 else np.nan)


def tipo_hogar(parentescos):
    """Tipología común derivada de parentesco (no se usa tipohogar ni TIPO_HOGAR)."""
    p = set(parentescos)
    if len(parentescos) == 1:
        return "unipersonal"
    if p & {"otro_familiar", "no_familiar"}:
        return "extenso_otro"
    return "nuclear_biparental" if "pareja" in p else "nuclear_monoparental"


# ---------------------------------------------------------------- vivienda
def vivienda3_censo(p01):
    return _map(p01, {1: "casa", 2: "depto", 3: "otro", 4: "otro", 5: "otro", 6: "otro", 7: "otro"})


def vivienda3_casen(v1):
    return _map(v1, {1: "casa", 2: "casa", 3: "casa", 4: "depto", 5: "depto", 6: "otro", 7: "otro",
                     8: "otro", 9: "otro", 10: "otro"})


def vivienda3_eod(tipo):
    return _map(tipo, {1: "casa", 2: "casa", 3: "depto", 4: "otro"})


def dormitorios_censo(p04):
    s = pd.Series(p04, dtype="float")
    return s.where(s.between(0, 6))


def dormitorios_casen(v27a):
    s = pd.Series(v27a, dtype="float")
    return s.where(s.between(0, 18)).clip(upper=6)


MUROS = {1: "hormigon", 2: "albanileria", 3: "tabique_forrado", 4: "otro_precario",
         5: "otro_precario", 6: "otro_precario"}


def muros_censo(p03a):
    return _map(p03a, MUROS)


def muros_casen(v2):
    return _map(v2, MUROS)


def piso_censo(p03c):
    # 4 = capa de cemento sobre tierra: sin par en CASEN, se asimila a radier.
    return _map(p03c, {1: "revestido", 3: "baldosa", 2: "radier_tierra", 4: "radier_tierra",
                       5: "radier_tierra"})


def piso_casen(v4):
    return _map(v4, {1: "revestido", 2: "revestido", 3: "revestido", 4: "baldosa",
                     5: "radier_tierra", 6: "radier_tierra"})


# ---------------------------------------------------------------- escolaridad y edad
def escolaridad_censo(esc):
    s = pd.Series(esc, dtype="float")
    return s.where(s.between(0, 21))


def escolaridad_casen(esc):
    return pd.Series(esc, dtype="float").clip(upper=21)


def edad_tope(edad):
    return pd.Series(edad, dtype="float").clip(upper=100)
