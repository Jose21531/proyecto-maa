"""Visor de cautividad del transporte público · Gran Concepción.

Pensado para planificadores de recorridos: filtros horizontales, un solo indicador en el mapa y foco en
(1) dónde viven los hogares cautivos y (2) cuántos cubre un recorrido.

Ejecutar desde la raíz del repositorio:
    streamlit run app/app_visor.py

Lee solo los insumos livianos de results/final/visor/ (notebooks 04 y 05) y dos tablas de
results/final/tablas/.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import shapely
import streamlit as st

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
import rutas  # noqa: E402

VISOR = APP.parent / "results" / "final" / "visor"
RES = VISOR.parent

st.set_page_config(page_title="Cautividad del transporte público · Gran Concepción", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown("""<style>
.block-container {padding-top: 1.6rem; padding-bottom: 1rem;}
[data-testid="stMetricValue"] {font-size: 1.7rem;}
div[data-testid="stTabs"] button p {font-size: 1.02rem;}
</style>""", unsafe_allow_html=True)


def nombre_propio(s):
    """«PEDRO DE VALDIVIA» → «Pedro de Valdivia»."""
    if not isinstance(s, str):
        return s
    t = s.title()
    return re.sub(r"\b(De|Del|La|Las|Los|Y|El)\b", lambda m: m.group(0).lower() if m.start() else m.group(0), t)


def fmt(n):
    return f"{n:,.0f}".replace(",", ".")


# --------------------------------------------------------------------------- datos
@st.cache_data
def cargar():
    nombres = pd.read_csv(VISOR / "nombres_territorio.csv", dtype={"MANZENT": str})
    nombres["distrito_nombre"] = nombres.distrito_nombre.str.upper().map(nombre_propio)
    nombres["zona_nombre"] = nombres.distrito_nombre + " · zona " + nombres.ZONA_CENSA.astype(str)
    nombres["manzana_nombre"] = nombres.zona_nombre + " · mz. " + nombres.MANZENT.str[-3:].str.lstrip("0")
    # nombre de cada zona censal: el de la mayoría de sus manzanas (único dentro de la comuna)
    zn = nombres.groupby("ID_ZONA_LOC").agg(nombre=("zona_nombre", lambda s: s.mode().iloc[0]),
                                            comuna=("comuna", "first")).reset_index()
    dup = zn.duplicated("nombre", keep=False)                      # mismo distrito y n.º de zona: se añade A, B, …
    letra = zn[dup].sort_values("ID_ZONA_LOC").groupby("nombre").cumcount().map(lambda i: " " + "ABCDEFGH"[i])
    zn.loc[letra.index, "nombre"] += letra

    zona = pd.read_csv(VISOR / "indicadores_zona.csv").merge(zn, on="ID_ZONA_LOC", how="left")
    zona["lugar"] = zona.nombre
    manz = pd.read_csv(VISOR / "indicadores_manzana.csv", dtype={"MANZENT": str}).merge(
        nombres[["MANZENT", "comuna", "ID_ZONA_LOC", "manzana_nombre"]].rename(columns={"manzana_nombre": "nombre"}),
        on="MANZENT", how="left")
    manz["lugar"] = manz.ID_ZONA_LOC.map(zn.set_index("ID_ZONA_LOC").nombre)   # en la tabla: solo distrito y zona
    gj_zona = json.loads((VISOR / "zonas.geojson").read_text(encoding="utf-8"))
    gj_manz = json.loads((VISOR / "manzanas.geojson").read_text(encoding="utf-8"))
    comuna = pd.read_csv(VISOR / "indicadores_comuna.csv")
    resumen = json.loads((RES / "resumen_pipeline.json").read_text(encoding="utf-8"))
    return {"Zona censal": (zona, gj_zona, "ID_ZONA_LOC"), "Manzana": (manz, gj_manz, "MANZENT")}, comuna, resumen


@st.cache_resource
def cargar_rutas():
    mz = rutas.Manzanas.desde_archivos(VISOR)
    gj = json.loads((VISOR / "red_txbus.geojson").read_text(encoding="utf-8"))
    trazados = {f["properties"]["trazado"]: np.asarray(f["geometry"]["coordinates"]) for f in gj["features"]}
    red = {int(a): shapely.from_wkb(g) for a, g in pd.read_parquet(VISOR / "red_actual_franjas.parquet").values}
    bio = pd.read_csv(VISOR / "estaciones_biotren.csv")
    existentes = pd.read_csv(RES / "tablas" / "05_trazados_existentes.csv")
    cob_red = pd.read_csv(RES / "tablas" / "05_cobertura_red_actual.csv")
    return mz, trazados, red, bio, existentes, cob_red


NIVELES, ind_comuna, resumen = cargar()
TODAS = "Todas las comunas"
ESCALA_PCT_MAX = 40          # % de cautivos: escala de color fija 0–40% (las zonas van de 3% a 34%)

# --------------------------------------------------------------------------- encabezado y filtros
st.markdown("## Hogares cautivos del transporte público · Gran Concepción")
st.caption("Un hogar es **cautivo** si tiene ingreso bajo, no tiene auto y ningún adulto tiene licencia de conducir: "
           "depende del transporte público. Estimación para 2017 sobre la población sintética de Moreno (2021).")

f1, f2, f4, _ = st.columns([1.3, 1, 1, 1.3])
comuna_sel = f1.selectbox("Comuna", [TODAS] + sorted(ind_comuna.comuna))
nivel = f2.selectbox("Ver por", list(NIVELES), help="Zona censal: barrios de ~1.000 hogares (recomendado). "
                                                    "Manzana: más detalle, pero con más ruido estadístico.")
min_hog = f4.selectbox("Ocultar unidades con menos de", [0, 10, 30, 100],
                       index=1 if nivel == "Manzana" else 0,
                       format_func=lambda v: "no ocultar" if v == 0 else f"{v} hogares",
                       help="En unidades con pocos hogares el porcentaje es inestable (1 cautivo en 3 hogares = 33%). "
                            "Las unidades ocultas quedan en blanco en el mapa. La manzana típica tiene 22 hogares.")

comunas = list(ind_comuna.comuna) if comuna_sel == TODAS else [comuna_sel]
c = ind_comuna[ind_comuna.comuna.isin(comunas)]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Hogares", fmt(c.hogares.sum()))
k2.metric("Hogares cautivos", fmt(c.cautivos_kstar.sum()))
k3.metric("% de hogares cautivos", f"{100 * c.cautivos_kstar.sum() / c.hogares.sum():.1f}%",
          help=f"Entre {(c.pct_min * c.hogares).sum() / c.hogares.sum():.1f}% y "
               f"{(c.pct_max * c.hogares).sum() / c.hogares.sum():.1f}% en las 30 simulaciones.")
pers = NIVELES["Zona censal"][0]
k4.metric("Personas en hogares cautivos", fmt(pers[pers.comuna.isin(comunas)].personas_cautivas_kstar.sum()))

tab_mapa, tab_rutas, tab_metodo = st.tabs(["Dónde están", "Evaluar un recorrido", "Sobre los datos"])

# --------------------------------------------------------------------------- 1. dónde están
with tab_mapa:
    datos, geojson, clave = NIVELES[nivel]
    d = datos[datos.comuna.isin(comunas) & (datos.hogares >= max(min_hog, 1))]
    top = d.sort_values("cautivos_kstar", ascending=False).reset_index(drop=True)   # todas; se ordena en la tabla
    # fila elegida en «Dónde priorizar» (la tabla se dibuja después, a la derecha; su selección queda en session_state)
    clave_tabla = f"prioridad_{nivel}_{comuna_sel}_{min_hog}"      # nueva tabla (sin selección) si cambian los filtros
    sel = st.session_state.get(clave_tabla)
    filas_sel = list(sel.selection.rows) if sel is not None else []
    elegido = top.iloc[filas_sel[0]] if filas_sel and filas_sel[0] < len(top) else None
    col_mapa, col_lista = st.columns([2.2, 1])
    with col_mapa:
        fig = px.choropleth_map(
            d, geojson=geojson, locations=clave, featureidkey=f"properties.{clave}", color="pct_cautivos_kstar",
            color_continuous_scale="YlOrRd", map_style="carto-positron", opacity=0.75,
            range_color=(0, ESCALA_PCT_MAX),                         # misma escala por zona y por manzana
            zoom=10.4 if comuna_sel == TODAS else 11.6,
            center={"lat": -36.80, "lon": -73.06} if comuna_sel == TODAS else None,
            hover_name="nombre",
            hover_data={clave: False, "comuna": True, "hogares": True, "cautivos_kstar": True,
                        "pct_cautivos_kstar": ":.1f", "personas_cautivas_kstar": True},
            labels={"cautivos_kstar": "hogares cautivos", "pct_cautivos_kstar": "% cautivos",
                    "personas_cautivas_kstar": "personas en hogares cautivos", "hogares": "hogares"})
        if comuna_sel != TODAS and len(d):
            ids = set(d[clave].astype(str))
            pts = np.vstack([np.asarray(shapely.get_coordinates(shapely.from_geojson(json.dumps(f["geometry"]))))
                             for f in geojson["features"] if str(f["properties"][clave]) in ids])
            fig.update_layout(map_center={"lon": float(pts[:, 0].mean()), "lat": float(pts[:, 1].mean())})
        if elegido is not None:                                   # resaltar la unidad elegida y acercarse a ella
            feat = next(f for f in geojson["features"] if str(f["properties"][clave]) == str(elegido[clave]))
            g = shapely.from_geojson(json.dumps(feat["geometry"]))
            lo, la = [], []
            for anillo in shapely.get_exterior_ring(shapely.get_parts(g)):
                xy = shapely.get_coordinates(anillo)
                lo += list(xy[:, 0]) + [None]
                la += list(xy[:, 1]) + [None]
            fig.add_trace(go.Scattermap(lon=lo, lat=la, mode="lines", line=dict(width=4, color="#1d3557"),
                                        name=elegido["nombre"], hoverinfo="name", showlegend=False))
            c0 = shapely.centroid(g)
            fig.update_layout(map_center={"lon": c0.x, "lat": c0.y}, map_zoom=13.6 if nivel == "Zona censal" else 15.5)
        marcas = list(range(0, ESCALA_PCT_MAX + 1, 10))
        fig.update_layout(height=600, margin=dict(l=0, r=0, t=0, b=0),
                          coloraxis_colorbar=dict(title="% de hogares<br>cautivos", thickness=12, len=0.6, tickvals=marcas,
                                                  ticktext=[f"{v}%" for v in marcas[:-1]] + [f"{ESCALA_PCT_MAX}% o más"]))
        st.plotly_chart(fig, width="stretch")
    with col_lista:
        st.markdown(f"**Dónde priorizar** · {fmt(len(top))} {'zonas' if nivel == 'Zona censal' else 'manzanas'}")
        cols_top = ["lugar", "cautivos_kstar", "pct_cautivos_kstar"] + (["comuna"] if comuna_sel == TODAS else [])
        st.dataframe(top[cols_top]
                     .rename(columns={"cautivos_kstar": "hogares cautivos",
                                      "pct_cautivos_kstar": "%"}),
                     hide_index=True, width="stretch", height=480, key=clave_tabla,
                     on_select="rerun", selection_mode="single-row",
                     column_config={"%": st.column_config.NumberColumn(format="%.1f%%"),
                                    "hogares cautivos": st.column_config.NumberColumn(format="%d")})
        st.download_button("Descargar tabla (CSV)",
                           d[["nombre", "comuna", "hogares", "cautivos_kstar", "pct_cautivos_kstar", "personas",
                              "personas_cautivas_kstar"]].to_csv(index=False).encode("utf-8"),
                           file_name=f"cautivos_{nivel.split()[0].lower()}.csv", width="stretch")

# --------------------------------------------------------------------------- 2. evaluar un recorrido
COLORES_ALT = ["#7b2cbf", "#f4a261", "#0077b6", "#2b9348", "#d00000", "#6c757d"]

with tab_rutas:
    mz, trazados, red, bio, existentes, cob_red = cargar_rutas()
    ss = st.session_state
    ss.setdefault("comparar", {})
    st.caption("Cuántos hogares cautivos quedan dentro de una **franja centrada en el recorrido**. Si la franja cubre "
               "parte de una manzana, se cuenta esa misma parte de sus hogares cautivos.")
    r1, r2, r3 = st.columns([1.2, 2, 1])
    fuente = r1.selectbox("Recorrido", ["Red 2015 (taxibuses)", "Propuesto (archivo KML de Google Earth)"])
    ancho = r3.selectbox("Ancho de la franja", rutas.ANCHOS, index=1,
                         format_func=lambda v: f"{v} m ({v // 2} m a cada lado)")
    linea, nombre_def, origen = None, "", ""
    if fuente.startswith("Red"):
        orden = existentes.sort_values(f"cautivos_kstar_{ancho}", ascending=False)
        info = orden.set_index("trazado")
        nombre_def = r2.selectbox("Línea y sentido (de más a menos hogares cautivos cubiertos)", list(orden.trazado),
                                  format_func=lambda t: f"{t} · {info.descripcion[t]} · {info.empresa[t]}")
        xy = trazados[nombre_def]
        linea = shapely.LineString(np.c_[rutas.a_metros(xy[:, 0], xy[:, 1])])
        origen = "red 2015"
    else:
        archivo = r2.file_uploader("Archivo KML o KMZ", type=["kml", "kmz"], label_visibility="visible",
                                   help="En Google Earth: «Agregar ruta», dibuje el recorrido y luego clic derecho → "
                                        "«Guardar lugar como…».")
        if archivo is not None:
            try:
                leidas = rutas.leer_trazado(archivo.name, archivo.getvalue())
                i = 0 if len(leidas) == 1 else r2.selectbox("Ruta del archivo", range(len(leidas)),
                                                            format_func=lambda j: leidas[j][0])
                nombre_def, linea = leidas[i]
                origen = "propuesto"
            except Exception as e:                         # archivo ilegible o sin líneas
                r2.error(f"No se pudo leer el archivo: {e}")

    if linea is None:
        st.info("Suba un archivo KML o KMZ con el recorrido propuesto.")
    else:
        m = rutas.cobertura(linea, mz, (ancho,))[ancho]
        km = linea.length / 1000
        a1, a2, a3, a4, a5 = st.columns([1, 1, 1, 1, 1.1])
        a1.metric("Hogares cautivos cubiertos", fmt(m["cautivos_kstar"]),
                  help=f"Hogares cautivos dentro de la franja de {ancho} m (de {fmt(m['hogares'])} hogares en la franja).")
        a2.metric("Personas en esos hogares", fmt(m["personas_cautivas_kstar"]))
        a3.metric("Hogares cautivos por km", fmt(m["cautivos_kstar"] / km),
                  help="Eficiencia del recorrido: permite comparar recorridos de distinto largo.")
        a4.metric("Largo", f"{km:.1f} km")
        with a5:
            st.write("")
            if st.button("➕ Agregar a la comparación", width="stretch"):
                if any(shapely.from_wkb(a["wkb"]).equals(linea) for a in ss.comparar.values()):
                    st.toast("Ese recorrido ya está en la comparación.")
                else:
                    nom, k = nombre_def, 2
                    while nom in ss.comparar:
                        nom, k = f"{nombre_def} ({k})", k + 1
                    ss.comparar[nom] = {"wkb": shapely.to_wkb(linea), "origen": origen}

        zona = rutas.franja(linea, ancho)
        idx, f = mz.fraccion(zona)
        cub = mz.datos.iloc[idx].assign(cubiertos=f * mz.datos.cautivos_kstar.to_numpy()[idx], pct_area=100 * f)
        cub["pct"] = np.where(cub.hogares > 0, 100 * cub.cautivos_kstar / cub.hogares.where(cub.hogares > 0), np.nan)
        marcas = list(range(0, ESCALA_PCT_MAX + 1, 10))
        fig = go.Figure(go.Choroplethmap(          # manzanas de la franja coloreadas igual que el mapa principal
            geojson={"type": "FeatureCollection", "features": [mz.features[i] for i in idx]},
            locations=cub.MANZENT, featureidkey="properties.MANZENT", z=cub.pct, colorscale="YlOrRd",
            zmin=0, zmax=ESCALA_PCT_MAX, marker_opacity=0.7, marker_line_width=0, name="manzanas",
            colorbar=dict(title="% de hogares<br>cautivos", thickness=10, len=0.55, tickvals=marcas,
                          ticktext=[f"{v}%" for v in marcas[:-1]] + [f"{ESCALA_PCT_MAX}% o más"]),
            customdata=np.c_[cub.pct_area, cub.cubiertos],
            hovertemplate="%{z:.0f}% de hogares cautivos<br>%{customdata[0]:.0f}% de la manzana dentro de la franja"
                          "<br>%{customdata[1]:.1f} hogares cautivos cubiertos<extra></extra>"))
        lo, la = [], []
        for xy in trazados.values():
            lo += list(xy[:, 0]) + [None]
            la += list(xy[:, 1]) + [None]
        fig.add_trace(go.Scattermap(lon=lo, lat=la, mode="lines", name="red 2015", hoverinfo="skip",
                                    line=dict(width=1, color="#2a9d8f"), opacity=0.4))
        fig.add_trace(go.Scattermap(lon=bio.lon, lat=bio.lat, mode="markers", name="Biotrén", text=bio.estacion,
                                    hoverinfo="text", marker=dict(size=8, color="#264653")))
        for i, (nom, alt) in enumerate(ss.comparar.items()):
            lx, ly = rutas.linea_lonlat(shapely.from_wkb(alt["wkb"]))
            fig.add_trace(go.Scattermap(lon=lx, lat=ly, mode="lines", name=nom, hoverinfo="name",
                                        line=dict(width=2.5, color=COLORES_ALT[i % len(COLORES_ALT)])))
        for p in shapely.get_parts(zona):
            lx, ly = rutas.linea_lonlat(shapely.get_exterior_ring(p))
            fig.add_trace(go.Scattermap(lon=lx, lat=ly, mode="lines", line=dict(width=1.2, color="#e76f51"),
                                        hoverinfo="skip", showlegend=False))
        lx, ly = rutas.linea_lonlat(linea)
        fig.add_trace(go.Scattermap(lon=lx, lat=ly, mode="lines", name=nombre_def, hoverinfo="skip",
                                    line=dict(width=4, color="#1d3557")))
        ext = max(max(lx) - min(lx), max(ly) - min(ly))
        fig.update_layout(map=dict(style="carto-positron", zoom=float(np.clip(12.6 - np.log2(ext / 0.03 + 1e-9), 10, 15)),
                                   center={"lon": float((min(lx) + max(lx)) / 2), "lat": float((min(ly) + max(ly)) / 2)}),
                          height=560, margin=dict(l=0, r=0, t=0, b=0), uirevision=nombre_def,
                          legend=dict(bgcolor="rgba(255,255,255,0.85)", font=dict(color="#222", size=11), x=0, y=1))
        st.plotly_chart(fig, width="stretch")

    if ss.comparar:
        st.markdown("**Comparación de recorridos**")
        filas = []
        for nom, alt in ss.comparar.items():
            g = shapely.from_wkb(alt["wkb"])
            for w, v in rutas.cobertura(g, mz).items():
                filas.append({"recorrido": nom, "franja": f"{w} m", "largo km": g.length / 1000,
                              "hogares cautivos": v["cautivos_kstar"],
                              "cautivos por km": v["cautivos_kstar"] / (g.length / 1000)})
        comp = pd.DataFrame(filas)
        orden_w = [f"{w} m" for w in rutas.ANCHOS]
        total = comp.pivot(index="recorrido", columns="franja", values="hogares cautivos")[orden_w]
        porkm = comp.pivot(index="recorrido", columns="franja", values="cautivos por km")[orden_w]
        tabla = (comp.groupby("recorrido")["largo km"].first().to_frame()
                 .join(total.add_prefix("cautivos · ")).join(porkm.add_prefix("por km · "))
                 .sort_values(f"por km · {ancho} m", ascending=False))
        st.dataframe(tabla, width="stretch",
                     column_config={"largo km": st.column_config.NumberColumn("largo (km)", format="%.1f")}
                     | {c: st.column_config.NumberColumn(c, format="%.0f", help="Hogares cautivos en la franja")
                        for c in tabla.columns if c.startswith("cautivos")}
                     | {c: st.column_config.NumberColumn(c, format="%.0f", help="Hogares cautivos por km de recorrido")
                        for c in tabla.columns if c.startswith("por km")})
        st.caption("«cautivos» = hogares cautivos dentro de la franja; «por km» = esos hogares divididos por el largo del "
                   "recorrido, para comparar recorridos de distinto largo. Ordenado por hogares cautivos por km.")
        g1, g2 = st.columns(2)
        for col, y, titulo in ((g1, "hogares cautivos", "Hogares cautivos cubiertos"),
                               (g2, "cautivos por km", "Hogares cautivos por km")):
            figc = px.bar(comp, x="recorrido", y=y, color="franja", barmode="group", height=280, title=titulo,
                          color_discrete_sequence=["#f4a261", "#e76f51", "#9d0208"])
            figc.update_layout(margin=dict(l=0, r=0, t=36, b=0), xaxis_title=None, yaxis_title=None,
                               legend_title=None, title_font_size=14)
            col.plotly_chart(figc, width="stretch", config={"displayModeBar": False})
        b1, b2, _ = st.columns([1, 1, 2])
        if b1.button("Vaciar comparación"):
            ss.comparar = {}
            st.rerun()
        b2.download_button("Descargar (CSV)", comp.round(1).to_csv(index=False).encode("utf-8"),
                           file_name="comparacion_recorridos.csv")

    with st.expander("Cobertura de la red 2015 completa por comuna"):
        t = cob_red.pivot(index="comuna", columns="ancho_m", values="pct_cautivos_cubiertos_kstar")
        t.columns = [f"franja {w} m" for w in t.columns]
        st.dataframe(t, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="%.0f%%") for c in t.columns})
        st.caption("% de los hogares cautivos de cada comuna que quedan dentro de la franja de algún recorrido de "
                   "taxibús o estación de Biotrén (2015).")

# --------------------------------------------------------------------------- 3. sobre los datos
with tab_metodo:
    st.markdown(f"""
**Qué muestra.** Cuántos hogares de las 6 comunas urbanas del Gran Concepción (Concepción, Talcahuano, Hualpén,
San Pedro de la Paz, Chiguayante y Penco) son **cautivos del transporte público**: ingreso bajo, sin auto y sin
adultos con licencia de conducir.

**De dónde sale.** El Censo 2017 no pregunta ingreso, autos ni licencia. Esos datos se estimaron para cada hogar con
modelos entrenados en la **CASEN 2017** (ingreso) y la **Encuesta Origen-Destino 2015** (autos y licencia), y se
validaron contra los intervalos de confianza de esas encuestas. El resultado es una de 30 simulaciones (la que mejor
reproduce las encuestas); entre las 30, el % de cautivos del área varía entre
{(ind_comuna.pct_min * ind_comuna.hogares).sum() / ind_comuna.hogares.sum():.1f}% y
{(ind_comuna.pct_max * ind_comuna.hogares).sum() / ind_comuna.hogares.sum():.1f}%.
""")
