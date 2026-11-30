"""Cobertura de hogares cautivos por un trazado de transporte público (notebook 05 y visor).

Criterio de cobertura (por área de manzana):
* La **franja** de un trazado tiene un ancho total (diámetro) de 100, 300 o 500 m y la ruta va al centro: se extiende
  50, 150 o 250 m a cada lado, con extremos redondeados (círculo de ese diámetro centrado en la ruta).
* Si la franja cubre un x% del área de una manzana, se considera cubierto el mismo x% de sus hogares, personas y
  hogares cautivos (interpolación areal).
* Las distancias y áreas se calculan en metros (UTM 18S, EPSG:32718).
"""

import io
import json
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely
from pyproj import Transformer

EPSG_METROS = 32718
ANCHOS = (100, 300, 500)                   # ancho total de la franja (m); radio = ancho / 2
_A_M = Transformer.from_crs(4326, EPSG_METROS, always_xy=True)
_A_G = Transformer.from_crs(EPSG_METROS, 4326, always_xy=True)
VARIABLES = ["hogares", "personas", "cautivos_kstar", "cautivos_esperados", "personas_cautivas_kstar"]


def a_metros(lon, lat):
    return _A_M.transform(np.asarray(lon, float), np.asarray(lat, float))


def a_lonlat(x, y):
    return _A_G.transform(np.asarray(x, float), np.asarray(y, float))


def linea_lonlat(geom):
    """Coordenadas lon/lat de una línea o anillo en metros (para dibujar)."""
    xy = shapely.get_coordinates(geom)
    return a_lonlat(xy[:, 0], xy[:, 1])


def a_metros_geom(geom_lonlat):
    return shapely.transform(geom_lonlat, lambda xy: np.c_[a_metros(xy[:, 0], xy[:, 1])])


def franja(geom, ancho):
    """Franja de ancho total `ancho` centrada en la geometría (radio = ancho / 2)."""
    return shapely.buffer(geom, ancho / 2)


# --------------------------------------------------------------------------- manzanas
class Manzanas:
    """Polígonos de manzana (metros) con sus hogares, personas y cautivos (realización k* y valor esperado)."""

    def __init__(self, geoms_m, datos):
        self.geom = np.asarray(geoms_m)
        self.area = shapely.area(self.geom)
        self.datos = datos.reset_index(drop=True)
        self.valores = self.datos[VARIABLES].to_numpy(float)
        self.arbol = shapely.STRtree(self.geom)

    @classmethod
    def desde_archivos(cls, carpeta):
        carpeta = Path(carpeta)
        gj = json.loads((carpeta / "manzanas.geojson").read_text(encoding="utf-8"))
        geoms = shapely.from_geojson([json.dumps(f["geometry"]) for f in gj["features"]])
        base = pd.DataFrame({"MANZENT": [f["properties"]["MANZENT"] for f in gj["features"]],
                             "comuna": [f["properties"]["comuna"] for f in gj["features"]]})
        ind = pd.read_csv(carpeta / "indicadores_manzana.csv", dtype={"MANZENT": str})
        ind["cautivos_esperados"] = ind.pct_cautivos_media / 100 * ind.hogares   # media de las 30 realizaciones
        datos = base.merge(ind[["MANZENT"] + VARIABLES], on="MANZENT", how="left").fillna(0)
        m = cls(a_metros_geom(geoms), datos)
        m.features = gj["features"]                                   # para dibujar en el visor
        return m

    def fraccion(self, poligono):
        """Índices de las manzanas que toca el polígono y fracción de su área que queda dentro."""
        idx = self.arbol.query(poligono, predicate="intersects")
        if len(idx) == 0:
            return idx, np.zeros(0)
        frac = shapely.area(shapely.intersection(self.geom[idx], poligono)) / self.area[idx]
        return idx, np.clip(frac, 0, 1)

    def sumar(self, poligono):
        idx, f = self.fraccion(poligono)
        return dict(zip(VARIABLES, (f[:, None] * self.valores[idx]).sum(0) if len(idx) else np.zeros(len(VARIABLES))))


def cobertura(linea, mz, anchos=ANCHOS, red=None):
    """Hogares, personas y cautivos dentro de la franja de cada ancho (interpolación areal por manzana).

    `red` = {ancho: polígono de la franja de la red actual}; si se entrega, se informan los cautivos **nuevos**: los
    de la parte de la franja que hoy no cubre la red.
    """
    largo_km = linea.length / 1000
    out = {}
    for w in anchos:
        b = franja(linea, w)
        s = mz.sumar(b)
        r = {**s, "indice_cautividad_%": 100 * s["cautivos_kstar"] / s["hogares"] if s["hogares"] else 0.0,
             "cautivos_esperados_por_km": s["cautivos_esperados"] / largo_km if largo_km else 0.0}
        if red is not None:
            n = mz.sumar(shapely.difference(b, red[w]))
            r.update(cautivos_nuevos_kstar=n["cautivos_kstar"], cautivos_nuevos_esperados=n["cautivos_esperados"])
        out[w] = r
    return out


# --------------------------------------------------------------------------- archivos de trazados
def _leer_capas(ruta):
    """Lee todas las capas (carpetas de Google Earth) de un archivo vectorial."""
    capas = [c[0] for c in pyogrio.list_layers(ruta)]
    if ruta.suffix.lower() == ".gpx":
        capas = [c for c in capas if c in ("tracks", "routes")] or capas
    partes = [gpd.read_file(ruta, layer=c) for c in capas]
    partes = [p for p in partes if len(p)]
    if not partes:
        raise ValueError("el archivo no tiene elementos")
    return pd.concat(partes, ignore_index=True)


def leer_trazado(nombre, contenido):
    """Lee las líneas de un KML o KMZ (Google Earth), o de GeoJSON, GPX o shapefile en .zip.

    Devuelve [(nombre, línea en metros)]. Las coordenadas 3D de Google Earth se pasan a 2D.
    """
    sufijo = Path(nombre).suffix.lower()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if sufijo in (".kmz", ".zip"):
            zipfile.ZipFile(io.BytesIO(contenido)).extractall(tmp)
            ruta = next(iter(sorted(tmp.rglob("*.kml"))), None) or next(tmp.rglob("*.shp"))
        else:
            ruta = tmp / f"trazado{sufijo}"
            ruta.write_bytes(contenido)
        gdf = _leer_capas(ruta)
    gdf = gpd.GeoDataFrame(gdf, geometry="geometry", crs=gdf.crs or 4326)
    gdf["geometry"] = shapely.force_2d(gdf.geometry.values)
    gdf = gdf.to_crs(EPSG_METROS).explode(index_parts=False)
    gdf = gdf[gdf.geom_type == "LineString"]
    if gdf.empty:
        raise ValueError("el archivo no contiene líneas (dibuje el recorrido con la herramienta «Ruta» de Google Earth)")
    col = next((c for c in ("Name", "name", "nombre", "NOMBRE", "LINEA") if c in gdf and gdf[c].notna().any()), None)
    base = Path(nombre).stem
    salida = []
    for i, (g, etiqueta) in enumerate(zip(gdf.geometry, gdf[col] if col else [None] * len(gdf))):
        etiqueta = etiqueta if isinstance(etiqueta, str) and etiqueta.strip() else (f"{i + 1}" if len(gdf) > 1 else "")
        salida.append((f"{base} · {etiqueta}" if etiqueta else base, g))
    return salida
