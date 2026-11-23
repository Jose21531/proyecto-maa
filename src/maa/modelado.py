"""Arnés de modelado: preprocesamiento en Pipeline, splits reproducibles y CV con métricas por target.

Ninguna función de este módulo lee el conjunto de test: los splits se crean una vez, se guardan y
la evaluación usa solo los índices de desarrollo (80%).
"""

import time

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, f1_score,
                             mean_absolute_error, precision_score, r2_score, recall_score,
                             roc_auc_score, root_mean_squared_error)
from sklearn.model_selection import (KFold, StratifiedGroupKFold, StratifiedKFold, cross_val_predict,
                                     train_test_split)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

from .config import RANDOM_STATE


# ------------------------------------------------------------------ preparación
def preparar_X(df, cats, nums):
    X = pd.DataFrame(index=df.index)
    for c in cats:
        s = df[c].astype("object")
        X[c] = s.where(s.notna() & (s.astype(str) != "<NA>"), np.nan).map(lambda v: v if pd.isna(v) else str(v)).astype(object)
    for c in nums:
        X[c] = df[c].astype(float)
    return X


def preprocesador(cats, nums):
    cat = Pipeline([("imp", SimpleImputer(strategy="constant", fill_value="NA")),
                    ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False))])
    num = Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)), ("esc", StandardScaler())])
    return ColumnTransformer([("cat", cat, cats), ("num", num, nums)])


def pipeline(est, cats, nums, log_target=False):
    p = Pipeline([("pre", preprocesador(cats, nums)), ("model", est)])
    if log_target:
        return TransformedTargetRegressor(regressor=p, func=np.log1p, inverse_func=np.expm1, check_inverse=False)
    return p


# ------------------------------------------------------------------ splits
def split_regresion(y, seed=RANDOM_STATE, test_size=0.2):
    """Estratifica por bins de y: un bin para ceros y deciles para positivos."""
    y = pd.Series(y).reset_index(drop=True)
    bins = pd.Series(0, index=y.index)
    pos = y > 0
    bins[pos] = pd.qcut(y[pos], 10, labels=False, duplicates="drop") + 1
    idx = np.arange(len(y))
    return train_test_split(idx, test_size=test_size, stratify=bins, random_state=seed)


def split_clasificacion(y, groups=None, seed=RANDOM_STATE):
    idx = np.arange(len(y))
    if groups is None:
        return train_test_split(idx, test_size=0.2, stratify=y, random_state=seed)
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    tr, te = next(sgkf.split(idx, y, groups))
    return tr, te


def folds(kind, y, groups=None, n=5, seed=RANDOM_STATE):
    idx = np.arange(len(y))
    if kind == "kfold":
        return list(KFold(n, shuffle=True, random_state=seed).split(idx))
    if kind == "estratificado":
        return list(StratifiedKFold(n, shuffle=True, random_state=seed).split(idx, y))
    if kind == "agrupado":
        return list(StratifiedGroupKFold(n, shuffle=True, random_state=seed).split(idx, y, groups))
    raise ValueError(kind)


# ------------------------------------------------------------------ métricas
def metricas_regresion(y, p, w=None):
    return {"rmse": root_mean_squared_error(y, p, sample_weight=w), "mae": mean_absolute_error(y, p, sample_weight=w),
            "r2": r2_score(y, p, sample_weight=w), "ratio_sd_pred": float(np.std(p) / np.std(y))}


def metricas_binaria(y, prob, thr, w=None):
    pred = (prob >= thr).astype(int)
    return {"ap": average_precision_score(y, prob, sample_weight=w), "roc_auc": roc_auc_score(y, prob, sample_weight=w),
            "brier": brier_score_loss(y, prob, sample_weight=w), "f1": f1_score(y, pred, sample_weight=w, zero_division=0),
            "precision": precision_score(y, pred, sample_weight=w, zero_division=0),
            "recall": recall_score(y, pred, sample_weight=w, zero_division=0),
            "accuracy": accuracy_score(y, pred, sample_weight=w), "umbral": thr,
            "prev_pred_vs_obs": float(prob.mean() / max(y.mean(), 1e-9))}


def metricas_multiclase(y, pred, w=None, clases=(0, 1, 2)):
    f1c = f1_score(y, pred, labels=list(clases), average=None, sample_weight=w, zero_division=0)
    rc = recall_score(y, pred, labels=list(clases), average=None, sample_weight=w, zero_division=0)
    pc = precision_score(y, pred, labels=list(clases), average=None, sample_weight=w, zero_division=0)
    out = {"macro_f1": float(f1c.mean()), "accuracy": accuracy_score(y, pred, sample_weight=w),
           "error_0_vs_2mas": float(np.mean(np.abs(np.asarray(y) - np.asarray(pred)) == 2))}
    for i, c in enumerate(clases):
        out.update({f"f1_{c}": f1c[i], f"recall_{c}": rc[i], f"precision_{c}": pc[i]})
    return out


def umbral_f1(y, prob):
    """Umbral que maximiza F1 sobre predicciones fuera de muestra (de una CV interna del train)."""
    grid = np.linspace(0.05, 0.95, 91)
    f = [f1_score(y, (prob >= t).astype(int), zero_division=0) for t in grid]
    return float(grid[int(np.argmax(f))])


# ------------------------------------------------------------------ evaluación por CV
def _fit(model, X, y, w):
    if w is None:
        return model.fit(X, y)
    return model.fit(X, y, model__sample_weight=w)


def evaluar_cv(model, X, y, splits, tarea, w_fit=None, w_eval=None, balancear=False, groups=None):
    """Devuelve una fila por fold con métricas de train y de validación.

    w_fit: pesos de entrenamiento (None = sin ponderar). w_eval: pesos para métricas ponderadas
    complementarias. balancear: multiplica por pesos de clase balanceados (clasificación).
    """
    filas = []
    y = np.asarray(y)
    for k, (tr, va) in enumerate(splits):
        m = clone(model)
        wf = None if w_fit is None else np.asarray(w_fit, float)[tr]
        if balancear:
            cw = compute_sample_weight("balanced", y[tr])
            wf = cw if wf is None else wf * cw
        if wf is not None:
            wf = wf / wf.mean()
        t0 = time.perf_counter()
        _fit(m, X.iloc[tr], y[tr], wf)
        fit_s = time.perf_counter() - t0
        we = None if w_eval is None else np.asarray(w_eval, float)[va]
        fila = {"fold": k, "fit_s": fit_s, "n_train": len(tr), "n_val": len(va)}
        if tarea == "regresion":
            fila.update({f"train_{a}": b for a, b in metricas_regresion(y[tr], m.predict(X.iloc[tr])).items()})
            pv = m.predict(X.iloc[va])
            fila.update({f"val_{a}": b for a, b in metricas_regresion(y[va], pv).items()})
            fila.update({f"valpond_{a}": b for a, b in metricas_regresion(y[va], pv, we).items()})
        elif tarea == "binaria":
            # umbral elegido con CV interna (3 folds) dentro del fold de entrenamiento
            inner = (StratifiedGroupKFold(3, shuffle=True, random_state=RANDOM_STATE).split(tr, y[tr], np.asarray(groups)[tr])
                     if groups is not None else StratifiedKFold(3, shuffle=True, random_state=RANDOM_STATE).split(tr, y[tr]))
            params = {} if wf is None else {"model__sample_weight": wf}
            oof = cross_val_predict(clone(model), X.iloc[tr], y[tr], cv=list(inner), method="predict_proba", params=params)[:, 1]
            thr = umbral_f1(y[tr], oof)
            fila.update({f"train_{a}": b for a, b in metricas_binaria(y[tr], m.predict_proba(X.iloc[tr])[:, 1], thr).items()})
            pv = m.predict_proba(X.iloc[va])[:, 1]
            fila.update({f"val_{a}": b for a, b in metricas_binaria(y[va], pv, thr).items()})
            fila.update({f"valpond_{a}": b for a, b in metricas_binaria(y[va], pv, thr, we).items()})
        else:
            fila.update({f"train_{a}": b for a, b in metricas_multiclase(y[tr], m.predict(X.iloc[tr])).items()})
            pv = m.predict(X.iloc[va])
            fila.update({f"val_{a}": b for a, b in metricas_multiclase(y[va], pv).items()})
            fila.update({f"valpond_{a}": b for a, b in metricas_multiclase(y[va], pv, we).items()})
        filas.append(fila)
    return pd.DataFrame(filas)


def resumir(det, principal, mayor_es_mejor=True):
    """Agrega folds: media y desviación de cada métrica."""
    claves = ["target", "modelo", "variante"]
    num = [c for c in det.columns if c not in claves + ["fold"] and pd.api.types.is_numeric_dtype(det[c])]
    agg = det.groupby(claves, sort=False)[num].agg(["mean", "std"])
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    agg = agg.reset_index()
    agg["brecha_train_val"] = agg[f"train_{principal}_mean"] - agg[f"val_{principal}_mean"]
    return agg.sort_values(f"val_{principal}_mean", ascending=not mayor_es_mejor)
