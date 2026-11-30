"""Clasificadores propios del trabajo final (niveles 1 y 2 de la familia de modelos).

Están en un módulo, y no dentro del notebook 02, para que los modelos guardados con joblib
puedan cargarse en el notebook 03 (pickle necesita importar la clase por su nombre).
Ambos siguen la interfaz de scikit-learn: fit / predict_proba / predict.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.neighbors import KernelDensity
from sklearn.preprocessing import OneHotEncoder


class CuboEmpirico(ClassifierMixin, BaseEstimator):
    """Cubo de contingencia (category analysis): P(y | celda) con la frecuencia observada en la celda.

    La celda es la combinación completa de categorías de X. El pseudo-conteo m suaviza hacia la
    distribución global; una celda sin muestra recibe directamente la distribución global.
    """

    def __init__(self, m=1.0):
        self.m = m

    def fit(self, X, y):
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        self.prior_ = np.array([(y == c).mean() for c in self.classes_])
        celda = pd.DataFrame(X).astype(str).agg("|".join, axis=1).to_numpy()
        self.tabla_ = pd.crosstab(celda, y).reindex(columns=self.classes_, fill_value=0)
        return self

    def predict_proba(self, X):
        celda = pd.DataFrame(X).astype(str).agg("|".join, axis=1).to_numpy()
        n = self.tabla_.reindex(celda).to_numpy(float)          # NaN = celda sin muestra
        self.frac_celdas_vacias_ = float(np.isnan(n[:, 0]).mean())
        n = np.nan_to_num(n)
        return (n + self.m * self.prior_) / (n.sum(1, keepdims=True) + self.m)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(1)]


class KDEClasificador(ClassifierMixin, BaseEstimator):
    """Clasificador generativo: p(x | y=k) con KDE gaussiano y regla de Bayes P(k|x) ∝ π_k p(x|k).

    Las categorías se codifican one-hot y se escalan por 1/√2, de modo que la distancia² entre dos
    registros es el número d de variables en que difieren y el kernel vale exp(-d / 2θ²).
    θ → 0 reproduce el cubo empírico; θ → ∞ reproduce el baseline (prior).
    """

    def __init__(self, bandwidth=1.0):
        self.bandwidth = bandwidth

    def fit(self, X, y):
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        self.ohe_ = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(X)
        Z = self.ohe_.transform(X) / np.sqrt(2)
        self.log_prior_ = np.log([(y == c).mean() for c in self.classes_])
        self.kde_ = []
        for c in self.classes_:
            celdas, n = np.unique(Z[y == c], axis=0, return_counts=True)   # celdas únicas y frecuencia
            self.kde_.append(KernelDensity(kernel="gaussian", bandwidth=self.bandwidth)
                             .fit(celdas, sample_weight=n))
        return self

    def predict_proba(self, X):
        Z = self.ohe_.transform(X) / np.sqrt(2)
        U, inv = np.unique(Z, axis=0, return_inverse=True)            # cada celda se evalúa una vez
        log_post = np.column_stack([kde.score_samples(U) for kde in self.kde_]) + self.log_prior_
        p = np.exp(log_post - log_post.max(1, keepdims=True))
        return (p / p.sum(1, keepdims=True))[inv.ravel()]

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(1)]
