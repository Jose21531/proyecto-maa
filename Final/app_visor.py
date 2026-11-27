"""Visor territorial de cautividad del transporte público · Gran Concepción.

Ejecutar desde la raíz del repositorio:
    streamlit run Final/app_visor.py

Lee solo los insumos livianos de Final/resultados/visor/ que genera el notebook 04.
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

VISOR = Path(__file__).resolve().parent / "resultados" / "visor"
RES = VISOR.parent

st.set_page_config(page_title="Visor de cautividad · Gran Concepción", layout="wide")

# --------------------------------------------------------------------------- datos
NIVELES = {  # nivel → (archivo de indicadores, geojson, clave de unión)
    "Zona censal": ("indicadores_zona.csv", "zonas.geojson", "ID_ZONA_LOC"),
    "Distrito censal": ("indicadores_distrito.csv", "distritos.geojson", "distrito"),
    "Manzana (solo visualización)": ("indicadores_manzana.csv", "manzanas.geojson", "MANZENT"),
}
INDICADORES = {
    "pct_cautivos_kstar": "% hogares cautivos (realización óptima k*)",
    "pct_cautivos_media": "% hogares cautivos (media de 30 realizaciones)",
    "cautivos_kstar": "N.º de hogares cautivos (k*)",
    "pct_tramo_bajo": "% hogares en tramo de ingreso bajo",
    "pct_sin_auto": "% hogares sin automóvil",
    "pct_adultos_con_licencia": "% adultos con licencia",
}


@st.cache_data
def cargar_nivel(nivel):
    archivo, geo, clave = NIVELES[nivel]
    df = pd.read_csv(VISOR / archivo, dtype={"MANZENT": str, "distrito": str})
    gj = json.loads((VISOR / geo).read_text(encoding="utf-8"))
    comuna_de = {f["properties"][clave]: f["properties"]["comuna"] for f in gj["features"]}
    df["comuna"] = df[clave].map(comuna_de)
    return df, gj, clave


@st.cache_data
def cargar_general():
    resumen = json.loads((RES / "resumen_pipeline.json").read_text(encoding="utf-8"))
    comuna = pd.read_csv(VISOR / "indicadores_comuna.csv")
    v1 = pd.read_csv(VISOR / "validacion_1d.csv", dtype={"nivel": str})
    sel = pd.read_csv(VISOR / "seleccion_realizaciones.csv")
    bat = pd.read_csv(VISOR / "bateria_kstar.csv", dtype={"nivel": str})
    res_bat = pd.read_csv(VISOR / "resumen_bateria.csv")
    puntos = pd.read_parquet(VISOR / "hogares_puntos.parquet")
    return resumen, comuna, v1, sel, bat, res_bat, puntos


resumen, ind_comuna, val1d, sel, bateria, res_bateria, puntos = cargar_general()

# --------------------------------------------------------------------------- barra lateral
st.sidebar.title("Filtros")
nivel = st.sidebar.radio("Nivel territorial", list(NIVELES))
datos, geojson, clave = cargar_nivel(nivel)
comunas = sorted(datos.comuna.dropna().unique())
elegidas = st.sidebar.multiselect("Comunas", comunas, default=comunas)
indicador = st.sidebar.selectbox("Indicador del mapa", list(INDICADORES), format_func=INDICADORES.get)
min_hog = st.sidebar.slider("Mínimo de hogares por unidad", 1, 200, 30 if nivel.startswith("Manzana") else 1,
                            help="Oculta unidades muy pequeñas, donde el porcentaje es inestable.")
ver_puntos = st.sidebar.checkbox("Mostrar hogares cautivos (puntos, k*)", value=False)
st.sidebar.caption("Los puntos y las manzanas son una localización aleatoria dentro de la zona censal observada: "
                   "sirven para visualizar, no son domicilios.")

d = datos[datos.comuna.isin(elegidas) & (datos.hogares >= min_hog)]

# --------------------------------------------------------------------------- encabezado
st.title("Cautividad del transporte público · Gran Concepción")
st.markdown("Población sintética enriquecida con **ingreso (CASEN 2017)**, **vehículos** y **licencia de conducir "
            "(EOD 2015)**, imputados con 30 realizaciones Monte Carlo. Un hogar es **cautivo** si está en el tramo de "
            "ingreso bajo, no tiene automóvil y ningún adulto tiene licencia: depende del transporte público.")

c_sel = ind_comuna[ind_comuna.comuna.isin(elegidas)]
hog_tot = int(c_sel.hogares.sum())
caut = int(c_sel.cautivos_kstar.sum())
pct_min = (c_sel.pct_min * c_sel.hogares).sum() / hog_tot
pct_max = (c_sel.pct_max * c_sel.hogares).sum() / hog_tot
k1, k2, k3, k4 = st.columns(4)
k1.metric("Hogares", f"{hog_tot:,}".replace(",", "."))
k2.metric("Hogares cautivos (k*)", f"{caut:,}".replace(",", "."))
k3.metric("% cautivos (k*)", f"{100 * caut / hog_tot:.1f}%")
k4.metric("Rango en 30 realizaciones", f"{pct_min:.1f}% – {pct_max:.1f}%")

tab_mapa, tab_comunas, tab_tecnica, tab_acerca = st.tabs(
    ["Mapa y priorización", "Perfil comunal", "Técnica · Monte Carlo y validación", "Acerca del método"])

# --------------------------------------------------------------------------- mapa
with tab_mapa:
    col_mapa, col_rank = st.columns([3, 2])
    with col_mapa:
        fig = px.choropleth_map(
            d, geojson=geojson, locations=clave, featureidkey=f"properties.{clave}", color=indicador,
            color_continuous_scale="YlOrRd", map_style="carto-positron", zoom=10.3,
            center={"lat": -36.80, "lon": -73.06}, opacity=0.75,
            hover_data={"comuna": True, "hogares": True, "cautivos_kstar": True, "pct_cautivos_kstar": ":.1f",
                        "pct_min": ":.1f", "pct_max": ":.1f"},
            labels={indicador: INDICADORES[indicador].split("(")[0], "cautivos_kstar": "cautivos k*",
                    "pct_cautivos_kstar": "% cautivos k*", "pct_min": "% mín. 30 real.", "pct_max": "% máx. 30 real."})
        if ver_puntos:
            p = puntos[puntos.cautivo_imp & puntos.comuna.isin(elegidas)]
            p = p.sample(min(len(p), 15000), random_state=1)
            fig.add_trace(go.Scattermap(lat=p.lat, lon=p.lon, mode="markers", name="hogar cautivo",
                                        marker=dict(size=3, color="#1d3557"), hoverinfo="skip"))
        fig.update_layout(height=640, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)
    with col_rank:
        st.subheader("Priorización")
        st.caption("Unidades con más hogares cautivos (k*). El rango muestra la variación entre las 30 realizaciones.")
        top = d.sort_values("cautivos_kstar", ascending=False).head(20)
        st.dataframe(top[[clave, "comuna", "hogares", "cautivos_kstar", "pct_cautivos_kstar", "pct_min", "pct_max"]]
                     .rename(columns={clave: nivel.split(" (")[0], "cautivos_kstar": "cautivos",
                                      "pct_cautivos_kstar": "% k*", "pct_min": "% mín", "pct_max": "% máx"}),
                     hide_index=True, use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.1f") for c in ["% k*", "% mín", "% máx"]})
        st.download_button("Descargar indicadores (CSV)", d.to_csv(index=False).encode("utf-8"),
                           file_name=f"indicadores_{clave}.csv")

# --------------------------------------------------------------------------- comunas
with tab_comunas:
    c = ind_comuna[ind_comuna.comuna.isin(elegidas)].sort_values("pct_cautivos_kstar")
    fig = go.Figure(go.Bar(x=c.pct_cautivos_media, y=c.comuna, orientation="h", marker_color="#e76f51",
                           error_x=dict(type="data", symmetric=False, array=c.pct_max - c.pct_cautivos_media,
                                        arrayminus=c.pct_cautivos_media - c.pct_min)))
    fig.update_layout(title="% de hogares cautivos por comuna (media y rango de 30 realizaciones)",
                      xaxis_title="%", height=380)
    st.plotly_chart(fig, use_container_width=True)
    largo = c.melt(id_vars="comuna", value_vars=["pct_tramo_bajo", "pct_sin_auto", "pct_adultos_con_licencia"],
                   var_name="indicador", value_name="%")
    largo["indicador"] = largo.indicador.map(INDICADORES)
    st.plotly_chart(px.bar(largo, x="comuna", y="%", color="indicador", barmode="group", height=420),
                    use_container_width=True)

# --------------------------------------------------------------------------- técnica
with tab_tecnica:
    st.markdown(f"**Realización óptima:** k* = {resumen['k_optima']} · {resumen['criterio']}.")
    st.subheader("Marginales 1D: 30 realizaciones frente al IC 95% de las encuestas")
    v = val1d.assign(etiqueta=val1d.tabla + " · " + val1d.nivel.astype(str))
    fig = go.Figure()
    for i, (e, g) in enumerate(v.groupby("etiqueta", sort=False)):
        fig.add_shape(type="rect", x0=i - 0.35, x1=i + 0.35, y0=100 * g.lci.iloc[0], y1=100 * g.uci.iloc[0],
                      fillcolor="rgba(42,157,143,0.25)", line_width=0)
        fig.add_trace(go.Scatter(x=[i - 0.35, i + 0.35], y=[100 * g.enc.iloc[0]] * 2, mode="lines",
                                 line=dict(color="#2a9d8f"), showlegend=(i == 0), name="encuesta (estimación)"))
        fig.add_trace(go.Scatter(x=i + (g.k - 15.5) / 45, y=100 * g.sint, mode="markers", marker=dict(color="grey", size=5),
                                 showlegend=(i == 0), name="realizaciones", text=g.k, hovertemplate="k=%{text}: %{y:.2f}%"))
        gk = g[g.k == resumen["k_optima"]]
        fig.add_trace(go.Scatter(x=[i], y=100 * gk.sint, mode="markers", marker=dict(color="#e76f51", size=12, symbol="diamond"),
                                 showlegend=(i == 0), name="k*"))
    fig.update_layout(xaxis=dict(tickvals=list(range(v.etiqueta.nunique())), ticktext=list(v.etiqueta.unique())),
                      yaxis_title="%", height=450)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Selección de la realización")
        st.dataframe(sel.sort_values("rmse_cruzado").round(3), hide_index=True, use_container_width=True, height=320)
    with c2:
        st.subheader("Batería estructural (k*)")
        st.dataframe(res_bateria, hide_index=True, use_container_width=True, height=320)

    st.subheader("Cruces 2D y 3D: sintético (k*) frente a encuesta")
    tabla = st.selectbox("Tabla", [t for t in bateria.tabla.unique() if t not in ("Ingreso", "Vehículos", "Licencia")])
    b = bateria[bateria.tabla == tabla].copy()
    b["en IC"] = b.dentro_ic.map({True: "dentro del IC", False: "fuera del IC"})
    fig = px.scatter(b, x=100 * b.enc, y=100 * b.sint, color="en IC", hover_data=["dominio", "nivel", "n_muestra"],
                     error_x=100 * (b.uci - b.enc), error_x_minus=100 * (b.enc - b.lci),
                     color_discrete_map={"dentro del IC": "#2a9d8f", "fuera del IC": "#e76f51"},
                     labels={"x": "% encuesta (IC 95%)", "y": "% sintético k*"})
    lim = 100 * max(b.uci.max(), b.sint.max()) * 1.05
    fig.add_shape(type="line", x0=0, y0=0, x1=lim, y1=lim, line=dict(dash="dash", color="black", width=1))
    fig.update_layout(height=480)
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------------------------------- acerca
with tab_acerca:
    st.markdown("""
**Usuarios:** planificadores de transporte público (SECTRA, GORE Biobío, Seremi/MTT) e investigadores de movilidad.

**Pregunta que responde:** ¿dónde se concentran los hogares que dependen del transporte público
(bajos ingresos, sin auto y sin licencia), y con qué certeza?

**Flujo (carpeta `Final/`):**
1. `01_etl_homologacion.ipynb`: filtro urbano de las 6 comunas, homologación Censo–CASEN–EOD, puente IPC y localización de viviendas.
2. `02_modelos_5cv.ipynb`: Dummy, cubo empírico, KDE y XGBoost+Optuna con 5-fold CV para cada target.
3. `03_montecarlo_encadenado.ipynb`: 30 realizaciones encadenadas (ingreso → vehículos → licencia del hogar → licencia de cada adulto).
4. `04_validacion_ic_cruces.ipynb`: IC de diseño complejo, admisibilidad, selección de k* y batería 1D/2D/3D.
5. `app_visor.py`: este visor.

**Advertencias de uso:**
* Ingreso, vehículos y licencia son **estimaciones**, no datos observados. Use los rangos entre realizaciones.
* El nivel con información real es la **zona censal**. Las manzanas y los puntos son una localización aleatoria
  dentro de la zona (proporcional a las viviendas censadas en cada manzana) y sirven solo para visualizar.
* Los modelos de vehículos y licencia se entrenan con la EOD 2015; la motorización pudo crecer hacia 2017.
""")
