"""FASES 5–6: split, baselines y comparación de modelos candidatos con validación cruzada.

Uso:  python scripts/entrenar_modelos.py [ingreso|licencia|vehiculos ...]
- Crea (una vez) y guarda los splits 80/20 en data/processed/splits/. El 20% de test NO se usa aquí.
- Hiperparámetros fijos y razonables, sin tuning (Optuna queda para la FASE 7).
Salidas: results/tables/modelos/<target>_cv_resumen.csv y <target>_cv_folds.csv
"""

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from xgboost import XGBClassifier, XGBRegressor

from maa import config as cfg
from maa import modelado as md

RS = cfg.RANDOM_STATE
cfg.SPLITS.mkdir(parents=True, exist_ok=True)
cfg.TAB_MODELOS.mkdir(parents=True, exist_ok=True)

EDUC7 = {0.0: "0_sin_educ", 1.0: "1_basica_inc", 2.0: "2_basica_comp", 3.0: "3_media_inc", 4.0: "4_media_comp",
         5.0: "5_superior_inc", 6.0: "6_superior_comp"}


def rf_reg():
    return RandomForestRegressor(n_estimators=500, min_samples_leaf=5, max_features=0.5, n_jobs=-1, random_state=RS)


def xgb_reg():
    return XGBRegressor(n_estimators=500, learning_rate=0.05, max_depth=4, subsample=0.8, colsample_bytree=0.8,
                        min_child_weight=5, n_jobs=-1, random_state=RS)


def rf_clf():
    return RandomForestClassifier(n_estimators=500, min_samples_leaf=5, max_features="sqrt", n_jobs=-1, random_state=RS)


def xgb_clf(**kw):
    return XGBClassifier(n_estimators=500, learning_rate=0.05, max_depth=4, subsample=0.8, colsample_bytree=0.8,
                         min_child_weight=5, n_jobs=-1, random_state=RS, eval_metric="logloss", **kw)


def guardar_split(nombre, ids_test):
    pd.DataFrame({"id": ids_test}).to_csv(cfg.SPLITS / f"{nombre}_test_ids.csv", index=False)


def leer_o_crear_split(nombre, ids, crear):
    f = cfg.SPLITS / f"{nombre}_test_ids.csv"
    if f.exists():
        test = set(pd.read_csv(f).id.astype(str))
    else:
        tr, te = crear()
        test = set(ids.iloc[te].astype(str))
        guardar_split(nombre, sorted(test))
    es_test = ids.astype(str).isin(test).values
    return np.where(~es_test)[0], np.where(es_test)[0]


def correr(target, experimentos, X, y, splits, tarea, principal, mayor_mejor, w_eval, groups=None):
    det = []
    for nombre, variante, model, w_fit, bal, spl in experimentos:
        print(f"  {nombre:<22} {variante:<34}", end="", flush=True)
        d = md.evaluar_cv(model, X, y, spl or splits, tarea, w_fit=w_fit, w_eval=w_eval, balancear=bal, groups=groups)
        d.insert(0, "variante", variante); d.insert(0, "modelo", nombre); d.insert(0, "target", target)
        det.append(d)
        print(f" val_{principal} = {d[f'val_{principal}'].mean():.4f} ± {d[f'val_{principal}'].std():.4f}"
              f"  (train {d[f'train_{principal}'].mean():.4f})")
    det = pd.concat(det, ignore_index=True)
    res = md.resumir(det, principal, mayor_mejor)
    det.to_csv(cfg.TAB_MODELOS / f"{target}_cv_folds.csv", index=False)
    res.to_csv(cfg.TAB_MODELOS / f"{target}_cv_resumen.csv", index=False)
    return res


# ====================================================================== INGRESO
def ingreso():
    print("\n### INGRESO · CASEN Biobío urbano · yautcorh")
    df = pd.read_parquet(cfg.MODELADO / "casen_ingreso.parquet")
    df = df[df.area == 1].reset_index(drop=True)
    df["x_educ_jefe"] = df.x_educ_jefe.map(EDUC7)
    cats = ["x_sexo_jefe", "x_educ_jefe", "x_activ_jefe", "x_tipo_hogar", "x_tipo_vivienda", "x_muros", "x_piso"]
    nums = ["x_edad_jefe", "x_esc_jefe", "x_tamano_hogar", "x_n_menores15", "x_n_15a64", "x_n_65mas",
            "x_n_ocupados", "x_dormitorios"]
    tr, te = leer_o_crear_split("ingreso", df.folio, lambda: md.split_regresion(df.yautcorh))
    print(f"  desarrollo {len(tr)} hogares · test reservado {len(te)}")
    d = df.iloc[tr].reset_index(drop=True)
    X, y, w = md.preparar_X(d, cats, nums), d.yautcorh.values, d.w_expr.values
    splits = md.folds("kfold", y)
    P = lambda est, log=False: md.pipeline(est, cats, nums, log)
    exps = [("Dummy media", "original", P(DummyRegressor(strategy="mean")), None, False, None),
            ("Dummy mediana", "original", P(DummyRegressor(strategy="median")), None, False, None)]
    for peso_nombre, wf in [("sin peso", None), ("peso expr", w)]:
        for log in (False, True):
            esc = "log1p" if log else "original"
            exps += [("Ridge", f"{esc} · {peso_nombre}", P(Ridge(alpha=1.0), log), wf, False, None),
                     ("Random Forest", f"{esc} · {peso_nombre}", P(rf_reg(), log), wf, False, None),
                     ("XGBoost", f"{esc} · {peso_nombre}", P(xgb_reg(), log), wf, False, None)]
    return correr("ingreso", exps, X, y, splits, "regresion", "rmse", False, w)


# ====================================================================== LICENCIA
def licencia():
    print("\n### LICENCIA · EOD 10 comunas · ≥17 años · habilita auto (A o B)")
    df = pd.read_parquet(cfg.MODELADO / "eod_licencia.parquet")
    df = df[df.x_edad >= 17].reset_index(drop=True)
    df["pid"] = df.Folio.astype(str) + "-" + df.orden.astype(str)
    cats = ["x_sexo", "x_parentesco", "x_educ", "x_activ", "x_tipo_hogar", "x_tipo_vivienda", "x_comuna", "x_educ_max"]
    nums = ["x_edad", "x_tamano_hogar", "x_n_menores18", "x_n_18a64", "x_n_65mas", "x_n_ocupados"]
    tr, te = leer_o_crear_split("licencia", df.pid, lambda: md.split_clasificacion(df.lic_auto.values, df.Folio.values))
    assert not set(df.Folio.iloc[tr]) & set(df.Folio.iloc[te]), "hogares compartidos entre train y test"
    print(f"  desarrollo {len(tr)} personas · test reservado {len(te)} (sin hogares compartidos)")
    d = df.iloc[tr].reset_index(drop=True)
    X, y, w, g = md.preparar_X(d, cats, nums), d.lic_auto.values, d.w_persona_comp.values, d.Folio.values
    sp_g = md.folds("agrupado", y, g)
    sp_ng = md.folds("estratificado", y)
    P = lambda est, c=cats: md.pipeline(est, c, nums)
    logit = lambda **k: LogisticRegression(max_iter=3000, C=1.0, **k)
    exps = [("Dummy", "prior", P(DummyClassifier(strategy="prior")), None, False, None)]
    for peso_nombre, wf in [("sin peso", None), ("peso EOD compuesto", w)]:
        exps += [("Logística", peso_nombre, P(logit()), wf, False, None),
                 ("Logística", f"{peso_nombre} · balanceada", P(logit()), wf, True, None),
                 ("Random Forest", peso_nombre, P(rf_clf()), wf, False, None),
                 ("XGBoost", peso_nombre, P(xgb_clf()), wf, False, None)]
    # sensibilidad: CV no agrupada (mide el optimismo de ignorar el hogar)
    exps += [("Logística", "sin peso · CV NO agrupada", P(logit()), None, False, sp_ng),
             ("XGBoost", "sin peso · CV NO agrupada", P(xgb_clf()), None, False, sp_ng)]
    # informativo: ¿cuánto aportaría el tramo de ingreso EOD observado? (aún no aplicable a la población)
    Xm1 = X.assign(tramo=d.tramo_ingreso_eod.astype(str).values)
    res = correr("licencia", exps, X, y, sp_g, "binaria", "ap", True, w, groups=g)
    print("  -- M1 informativo (tramo de ingreso EOD observado)")
    res_m1 = correr("licencia_m1_informativo",
                    [("Logística", "M1 · sin peso", P(logit(), cats + ["tramo"]), None, False, None),
                     ("XGBoost", "M1 · sin peso", P(xgb_clf(), cats + ["tramo"]), None, False, None)],
                    Xm1, y, sp_g, "binaria", "ap", True, w, groups=g)
    return res, res_m1


# ====================================================================== VEHÍCULOS
def vehiculos():
    print("\n### VEHÍCULOS · EOD 10 comunas · 0/1/2+")
    df = pd.read_parquet(cfg.MODELADO / "eod_vehiculos.parquet").reset_index(drop=True)
    cats = ["x_sexo_jefe", "x_educ_jefe", "x_activ_jefe", "x_educ_max", "x_tipo_hogar", "x_tipo_vivienda", "x_comuna"]
    nums = ["x_edad_jefe", "x_tamano_hogar", "x_n_menores18", "x_n_18a64", "x_n_65mas", "x_n_ocupados"]
    tr, te = leer_o_crear_split("vehiculos", df.Folio, lambda: md.split_clasificacion(df.veh_clase.values))
    print(f"  desarrollo {len(tr)} hogares · test reservado {len(te)}")
    d = df.iloc[tr].reset_index(drop=True)
    X, y, w = md.preparar_X(d, cats, nums), d.veh_clase.values, d.w_hogar_comp.values
    sp = md.folds("estratificado", y)
    P = lambda est, c=cats: md.pipeline(est, c, nums)
    logit = lambda: LogisticRegression(max_iter=3000, C=1.0)
    exps = [("Dummy", "más frecuente", P(DummyClassifier(strategy="most_frequent")), None, False, None),
            ("Dummy", "estratificado", P(DummyClassifier(strategy="stratified", random_state=RS)), None, False, None)]
    for peso_nombre, wf in [("sin peso", None), ("peso EOD compuesto", w)]:
        for bal in (False, True):
            v = f"{peso_nombre}{' · balanceada' if bal else ''}"
            exps += [("Logística multinomial", v, P(logit()), wf, bal, None),
                     ("Random Forest", v, P(rf_clf()), wf, bal, None),
                     ("XGBoost", v, P(xgb_clf(objective="multi:softprob")), wf, bal, None)]
    res = correr("vehiculos", exps, X, y, sp, "multiclase", "macro_f1", True, w)
    print("  -- M1 informativo (tramo de ingreso EOD observado)")
    Xm1 = X.assign(tramo=d.tramo_ingreso_eod.astype(str).values)
    res_m1 = correr("vehiculos_m1_informativo",
                    [("Logística multinomial", "M1 · sin peso · balanceada", P(logit(), cats + ["tramo"]), None, True, None),
                     ("XGBoost", "M1 · sin peso · balanceada", P(xgb_clf(objective="multi:softprob"), cats + ["tramo"]), None, True, None)],
                    Xm1, y, sp, "multiclase", "macro_f1", True, w)
    return res, res_m1


if __name__ == "__main__":
    objetivos = sys.argv[1:] or ["ingreso", "licencia", "vehiculos"]
    for t in objetivos:
        {"ingreso": ingreso, "licencia": licencia, "vehiculos": vehiculos}[t]()
