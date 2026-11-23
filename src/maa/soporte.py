"""Diagnósticos de soporte común entre datos de entrenamiento (encuesta) y de aplicación (Censo)."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier


def wshare(s, w=None):
    s = s.astype("object").where(s.notna(), "NA")
    w = pd.Series(1.0, index=s.index) if w is None else pd.Series(np.asarray(w, float), index=s.index)
    return w.groupby(s).sum() / w.sum()


def wquantile(x, w, qs):
    x = np.asarray(x, float)
    w = np.ones_like(x) if w is None else np.asarray(w, float)
    m = ~np.isnan(x)
    x, w = x[m], w[m]
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(qs, cw, x)


def soporte_variable(train, app, col, w_train=None, tipo="cat", min_casos=30):
    """Compara una variable entre entrenamiento (ponderado) y aplicación (enumeración completa)."""
    if tipo == "cat":
        st, sa = wshare(train[col], w_train), wshare(app[col])
        cats = st.index.union(sa.index)
        st, sa = st.reindex(cats, fill_value=0), sa.reindex(cats, fill_value=0)
        n_train = train[col].astype("object").where(train[col].notna(), "NA").value_counts().reindex(cats, fill_value=0)
        raras = [c for c in cats if n_train[c] < min_casos and sa[c] > 0]
        return {"variable": col, "tipo": tipo, "tvd": 0.5 * float(np.abs(st - sa).sum()),
                "categorias_raras_en_train": ";".join(map(str, raras)),
                "pct_aplicacion_en_categorias_raras": float(100 * sa[raras].sum()),
                "pct_na_train": float(100 * train[col].isna().mean()),
                "pct_na_aplicacion": float(100 * app[col].isna().mean())}
    xt, xa = train[col].astype(float), app[col].astype(float)
    lo, hi = wquantile(xt, w_train, [0.005, 0.995])
    mt = np.average(xt.dropna(), weights=None if w_train is None else np.asarray(w_train)[xt.notna().values])
    sd = np.sqrt((xt.var() + xa.var()) / 2)
    return {"variable": col, "tipo": tipo, "media_train_pond": mt, "media_aplicacion": xa.mean(),
            "smd": (xa.mean() - mt) / sd if sd > 0 else 0.0,
            "pct_aplicacion_fuera_p0.5_p99.5_train": float(100 * ((xa < lo) | (xa > hi)).mean()),
            "pct_na_train": float(100 * xt.isna().mean()), "pct_na_aplicacion": float(100 * xa.isna().mean())}


def tabla_soporte(train, app, cats, nums, w_train=None):
    filas = [soporte_variable(train, app, c, w_train, "cat") for c in cats]
    filas += [soporte_variable(train, app, c, w_train, "num") for c in nums]
    return pd.DataFrame(filas)


def auc_dominio(train, app, cats, nums, n_app=20000, seed=2026):
    """AUC de un clasificador encuesta (0) vs aplicación (1). ~0,5 = perfiles indistinguibles."""
    a = app.sample(min(n_app, len(app)), random_state=seed)
    X = pd.concat([train[cats + nums], a[cats + nums]], ignore_index=True)
    y = np.r_[np.zeros(len(train)), np.ones(len(a))]
    for c in cats:
        X[c] = X[c].astype("object").where(X[c].notna(), "NA").astype(str)
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cats),
                             ("n", SimpleImputer(strategy="median"), nums)])
    model = Pipeline([("pre", pre), ("m", XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05,
                                                         subsample=0.8, eval_metric="logloss",
                                                         random_state=seed, n_jobs=-1))])
    cv = StratifiedKFold(5, shuffle=True, random_state=seed)
    s = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
    return float(s.mean()), float(s.std())
