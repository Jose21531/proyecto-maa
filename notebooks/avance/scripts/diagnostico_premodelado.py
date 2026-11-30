"""Análisis descriptivo previo al modelado: solo preguntas que cambian decisiones de modelado.

Uso:  python scripts/diagnostico_premodelado.py   (requiere scripts/construir_datasets.py)
Salidas: results/tables/premodelado/*.csv
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from maa import config as cfg
from maa.soporte import auc_dominio, tabla_soporte, wshare

T = cfg.TAB_PREMODELADO
T.mkdir(parents=True, exist_ok=True)
pd.set_option("display.width", 200, "display.max_columns", 30)

ING_CAT = ["x_sexo_jefe", "x_educ_jefe", "x_activ_jefe", "x_tipo_hogar", "x_tipo_vivienda", "x_muros", "x_piso"]
ING_NUM = ["x_edad_jefe", "x_esc_jefe", "x_tamano_hogar", "x_n_menores15", "x_n_15a64", "x_n_65mas",
           "x_n_ocupados", "x_dormitorios"]
LIC_CAT = ["x_sexo", "x_parentesco", "x_educ", "x_activ", "x_tipo_hogar", "x_tipo_vivienda", "x_comuna", "x_educ_max"]
LIC_NUM = ["x_edad", "x_tamano_hogar", "x_n_menores18", "x_n_18a64", "x_n_65mas", "x_n_ocupados"]
VEH_CAT = ["x_sexo_jefe", "x_educ_jefe", "x_activ_jefe", "x_educ_max", "x_tipo_hogar", "x_tipo_vivienda", "x_comuna"]
VEH_NUM = ["x_edad_jefe", "x_tamano_hogar", "x_n_menores18", "x_n_18a64", "x_n_65mas", "x_n_ocupados"]
SEIS = [str(k) for k in cfg.COMUNAS_SINTETICA]


def wmean(x, w):
    return float(np.average(x, weights=w))


def guardar(df, nombre):
    df.to_csv(T / f"{nombre}.csv", index=False)
    print(f"\n=== {nombre}\n{df.to_string(index=False, float_format=lambda v: f'{v:,.3f}')}")


ing = pd.read_parquet(cfg.MODELADO / "casen_ingreso.parquet")
lic = pd.read_parquet(cfg.MODELADO / "eod_licencia.parquet")
veh = pd.read_parquet(cfg.MODELADO / "eod_vehiculos.parquet")
a_ing = pd.read_parquet(cfg.APLICACION / "censo_hogares_ingreso.parquet")
a_per = pd.read_parquet(cfg.APLICACION / "censo_personas_eod.parquet")
a_hog = pd.read_parquet(cfg.APLICACION / "censo_hogares_eod.parquet")

# ------------------------------------------------------------------ 1. soporte común por variable
rows = []
for nombre, tr in [("CASEN Biobío", ing), ("CASEN Biobío urbano", ing[ing.area == 1])]:
    t = tabla_soporte(tr, a_ing, ING_CAT, ING_NUM, tr.w_expr)
    rows.append(t.assign(target="ingreso", entrenamiento=nombre))
lic17, a_per17 = lic[lic.x_edad >= 17], a_per[a_per.x_edad >= 17]
for nombre, tr in [("EOD 10 comunas", lic17), ("EOD 6 comunas", lic17[lic17.x_comuna.isin(SEIS)])]:
    rows.append(tabla_soporte(tr, a_per17, LIC_CAT, LIC_NUM, tr.w_persona_comp).assign(target="licencia", entrenamiento=nombre))
for nombre, tr in [("EOD 10 comunas", veh), ("EOD 6 comunas", veh[veh.x_comuna.isin(SEIS)])]:
    rows.append(tabla_soporte(tr, a_hog, VEH_CAT, VEH_NUM, tr.w_hogar_comp).assign(target="vehiculos", entrenamiento=nombre))
sop = pd.concat(rows)
cols = ["target", "entrenamiento", "variable", "tipo", "tvd", "smd", "categorias_raras_en_train",
        "pct_aplicacion_en_categorias_raras", "pct_aplicacion_fuera_p0.5_p99.5_train", "pct_na_train", "pct_na_aplicacion"]
guardar(sop[cols], "soporte_por_variable")

# distribuciones categóricas lado a lado (para las variables con mayor TVD)
det = []
for tgt, tr, ap, w, cats in [("ingreso", ing, a_ing, ing.w_expr, ING_CAT),
                              ("licencia", lic17[lic17.x_comuna.isin(SEIS)], a_per17, None, LIC_CAT),
                              ("vehiculos", veh[veh.x_comuna.isin(SEIS)], a_hog, None, VEH_CAT)]:
    if tgt != "ingreso":
        w = tr.w_persona_comp if tgt == "licencia" else tr.w_hogar_comp
    for c in cats:
        st, sa = wshare(tr[c], w), wshare(ap[c])
        d = pd.DataFrame({"pct_entrenamiento_pond": 100 * st, "pct_aplicacion": 100 * sa}).fillna(0)
        det.append(d.reset_index(names="categoria").assign(target=tgt, variable=c))
det = pd.concat(det)[["target", "variable", "categoria", "pct_entrenamiento_pond", "pct_aplicacion"]]
det.to_csv(T / "soporte_distribuciones.csv", index=False)

# ------------------------------------------------------------------ 2. clasificador de dominio
auc = []
for tgt, nombre, tr, ap, cats, nums in [
        ("ingreso", "CASEN Biobío", ing, a_ing, ING_CAT, ING_NUM),
        ("ingreso", "CASEN Biobío urbano", ing[ing.area == 1], a_ing, ING_CAT, ING_NUM),
        ("licencia", "EOD 6 comunas (≥17)", lic17[lic17.x_comuna.isin(SEIS)], a_per17, [c for c in LIC_CAT if c != "x_comuna"], LIC_NUM),
        ("vehiculos", "EOD 6 comunas", veh[veh.x_comuna.isin(SEIS)], a_hog, [c for c in VEH_CAT if c != "x_comuna"], VEH_NUM)]:
    m, s = auc_dominio(tr, ap, cats, nums)
    auc.append({"target": tgt, "entrenamiento": nombre, "auc_encuesta_vs_censo": m, "auc_sd": s, "n_train": len(tr)})
guardar(pd.DataFrame(auc), "soporte_auc_dominio")

# ------------------------------------------------------------------ 3. señal de los predictores (ponderado)
def perfil(df, by, fn, w):
    return df.groupby(by, dropna=False).apply(lambda g: pd.Series({"n": len(g), **fn(g, w(g))}), include_groups=False).reset_index()

def ing_fn(g, w):
    o = np.argsort(g.yautcorh.values); cw = np.cumsum(w.values[o]) / w.sum()
    return {"mediana_pond": float(g.yautcorh.values[o][np.searchsorted(cw, 0.5)]), "media_pond": wmean(g.yautcorh, w),
            "pct_ceros_pond": 100 * wmean(g.yautcorh.eq(0), w)}
for v in ["x_n_ocupados", "x_activ_jefe", "x_educ_jefe", "x_tipo_vivienda", "x_tipo_hogar", "area"]:
    t = perfil(ing.assign(x_n_ocupados=ing.x_n_ocupados.clip(upper=4)), v, ing_fn, lambda g: g.w_expr)
    guardar(t, f"senal_ingreso_{v.replace('x_', '')}")

lic_fn = lambda g, w: {"pct_lic_cualquiera_pond": 100 * wmean(g.lic_cualquiera, w), "pct_lic_auto_pond": 100 * wmean(g.lic_auto, w)}
lic_e = lic.assign(edad_grupo=pd.cut(lic.x_edad, [0, 17, 18, 25, 35, 45, 55, 65, 75, 101], right=False))
for v in ["edad_grupo", "x_sexo", "x_educ", "x_activ", "x_parentesco", "x_comuna", "tramo_ingreso_eod", "muestra"]:
    guardar(perfil(lic_e[lic_e.x_edad >= 17] if v != "edad_grupo" else lic_e, v, lic_fn, lambda g: g.w_persona_comp),
            f"senal_licencia_{v.replace('x_', '')}")

def veh_fn(g, w):
    return {f"pct_{k}_pond": 100 * wmean(g.veh_clase.eq(i), w) for i, k in enumerate(["0", "1", "2mas"])}
for v in ["x_tamano_hogar", "x_n_ocupados", "x_educ_max", "x_comuna", "x_tipo_vivienda", "tramo_ingreso_eod", "muestra"]:
    vv = veh.assign(x_tamano_hogar=veh.x_tamano_hogar.clip(upper=6), x_n_ocupados=veh.x_n_ocupados.clip(upper=4))
    guardar(perfil(vv, v, veh_fn, lambda g: g.w_hogar_comp), f"senal_vehiculos_{v.replace('x_', '')}")

# ------------------------------------------------------------------ 4. definición de licencia
cod = pd.crosstab(lic_e.edad_grupo, lic_e.lic_codigo).reset_index()
cod.columns = ["edad_grupo"] + [f"codigo_{c}" for c in cod.columns[1:]]
guardar(cod, "licencia_codigo_por_edad")

# ------------------------------------------------------------------ 5. dependencia intrahogar (licencia, adultos)
ad = lic[lic.x_edad >= 18]
g = ad.groupby("Folio").lic_cualquiera.agg(["size", "sum"])
g = g[g["size"] >= 2]
p = ad.lic_cualquiera.mean()
# probabilidad de que otro adulto del mismo hogar tenga licencia, dado que uno la tiene
pares_si = (g["sum"] * (g["sum"] - 1)).sum() / (g["sum"] * (g["size"] - 1)).sum()
guardar(pd.DataFrame([{"hogares_con_2+_adultos": len(g), "prevalencia_adultos": p,
                       "P(otro adulto con licencia | uno con licencia)": pares_si,
                       "hogares_homogeneos_pct": 100 * ((g["sum"] == 0) | (g["sum"] == g["size"])).mean()}]),
        "licencia_dependencia_intrahogar")

# ------------------------------------------------------------------ 6. hogares con ingreso cero
z = ing.assign(cero=ing.yautcorh.eq(0))
guardar(perfil(z, "cero", lambda g, w: {"pct_jefe_inactivo": 100 * wmean(g.x_activ_jefe.eq("inactivo"), w),
                                       "edad_jefe_media": wmean(g.x_edad_jefe, w),
                                       "pct_sin_ocupados": 100 * wmean(g.x_n_ocupados.eq(0), w),
                                       "tamano_medio": wmean(g.x_tamano_hogar, w)}, lambda g: g.w_expr), "ingreso_ceros_perfil")

# ------------------------------------------------------------------ 7. perfiles repetidos (determinismo)
rep = []
for nombre, df, cols_ in [("censo_hogares_ingreso", a_ing, ING_CAT + ING_NUM), ("casen_ingreso", ing, ING_CAT + ING_NUM)]:
    vc = df.groupby(cols_, dropna=False).size()
    rep.append({"tabla": nombre, "filas": len(df), "perfiles_distintos": len(vc),
                "pct_filas_en_perfiles_repetidos": 100 * vc[vc > 1].sum() / len(df), "max_repeticiones": int(vc.max())})
guardar(pd.DataFrame(rep), "perfiles_repetidos_ingreso")

# ------------------------------------------------------------------ 8. colinealidad educación
guardar(ing.groupby("x_educ_jefe").x_esc_jefe.describe()[["count", "mean", "min", "max"]].reset_index(), "colinealidad_esc_educ")
