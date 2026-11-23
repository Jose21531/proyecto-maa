"""Construcción de tablas de modelado (encuestas) y de aplicación (población Censo/sintética).

Regla central: cada predictor `x_*` se calcula con la misma definición en la encuesta y en la
población donde se aplicará el modelo. Las columnas de peso (`w_*`), diseño y targets nunca
llevan prefijo `x_`.
"""

import numpy as np
import pandas as pd

from . import homologacion as h
from .config import COMUNA_EOD_A_CODIGO


def _conteos_edad(df, hogar, edad, cortes, nombres):
    grp = pd.cut(df[edad], bins=cortes, labels=nombres, right=False)
    t = pd.crosstab(df[hogar], grp)
    return t.reindex(columns=nombres, fill_value=0).add_prefix("x_n_")


def _tipo_hogar(df, hogar, par):
    return df.groupby(hogar)[par].agg(lambda s: h.tipo_hogar(list(s))).rename("x_tipo_hogar")


# ======================================================================== INGRESO (CASEN ↔ Censo)
def hogares_ingreso_casen(c):
    """c: personas CASEN (códigos numéricos) de la región de interés."""
    c = c.copy()
    c["par"] = h.parentesco_casen(c.pco1).values
    miembros = c[c.par != "servicio_domestico"]          # numper excluye SDPA
    jefe = c[c.pco1 == 1].drop_duplicates("folio").set_index("folio")
    out = pd.DataFrame(index=jefe.index)
    out["yautcorh"] = jefe.yautcorh
    out["w_expr"] = jefe.expr
    out["area"] = jefe.area
    out["varstrat"], out["varunit"] = jefe.varstrat, jefe.varunit
    out["x_sexo_jefe"] = jefe.sexo.astype("Int64").astype(str)
    out["x_edad_jefe"] = h.edad_tope(jefe.edad).values
    out["x_esc_jefe"] = h.escolaridad_casen(jefe.esc).values
    out["x_educ_jefe"] = h.educ7_casen(jefe.educc).values
    out["x_activ_jefe"] = h.activ3_casen(jefe.activ).values
    out["x_tamano_hogar"] = miembros.groupby("folio").size()
    out = out.join(_conteos_edad(miembros, "folio", "edad", [0, 15, 65, 200], ["menores15", "15a64", "65mas"]))
    out["x_n_ocupados"] = miembros.assign(o=miembros.activ.eq(1)).groupby("folio").o.sum()
    out = out.join(_tipo_hogar(miembros, "folio", "par"))
    out["x_tipo_vivienda"] = h.vivienda3_casen(jefe.v1).values
    out["x_dormitorios"] = h.dormitorios_casen(jefe.v27a).values
    out["x_muros"] = h.muros_casen(jefe.v2).values
    out["x_piso"] = h.piso_casen(jefe.v4).values
    out["numper_casen"] = jefe.numper  # control: debe igualar x_tamano_hogar
    return out.reset_index()


def hogares_ingreso_censo(p, v):
    """p: personas censales de hogares particulares; v: viviendas censales."""
    p = p.copy()
    key = ["ID_ZONA_LOC", "NVIV", "NHOGAR"]
    p["hid"] = p[key].astype(str).agg("-".join, axis=1)
    p["par"] = h.parentesco5_censo(p.P07).values
    miembros = p[p.P07 != 16]
    jefe = p[p.P07 == 1].drop_duplicates("hid").set_index("hid")
    out = pd.DataFrame(index=jefe.index)
    for k in key + ["COMUNA"]:
        out[k] = jefe[k]
    out["x_sexo_jefe"] = jefe.P08.astype(str)
    out["x_edad_jefe"] = h.edad_tope(jefe.P09).values
    out["x_esc_jefe"] = h.escolaridad_censo(jefe.ESCOLARIDAD).values
    out["x_educ_jefe"] = h.educ7_censo(jefe.P15, jefe.P15A, jefe.P13).values
    out["x_activ_jefe"] = h.activ3_censo(jefe.P17).values
    out["x_tamano_hogar"] = miembros.groupby("hid").size()
    out = out.join(_conteos_edad(miembros, "hid", "P09", [0, 15, 65, 200], ["menores15", "15a64", "65mas"]))
    out["x_n_ocupados"] = miembros.assign(o=miembros.P17.isin([1, 2, 3])).groupby("hid").o.sum()
    out = out.join(_tipo_hogar(miembros, "hid", "par"))
    vv = v.set_index(["ID_ZONA_LOC", "NVIV"])
    vj = vv.reindex(pd.MultiIndex.from_frame(jefe[["ID_ZONA_LOC", "NVIV"]]))
    out["x_tipo_vivienda"] = h.vivienda3_censo(vj.P01).values
    out["x_dormitorios"] = h.dormitorios_censo(vj.P04).values
    out["x_muros"] = h.muros_censo(vj.P03A).values
    out["x_piso"] = h.piso_censo(vj.P03C).values
    return out.reset_index()


# ======================================================================== EOD ↔ Censo
def _pers_eod_base(P):
    P = P.copy()
    P["x_edad"] = h.edad_tope(P.Edad).values
    P["x_sexo"] = P.Sexo.astype(int).astype(str)
    P["x_parentesco"] = h.parentesco5_eod(P.Parentesco).values
    P["x_educ"] = h.educ6_eod(P.EscolaridadNivel).values
    P["x_activ"] = h.activ6_eod(P).values
    P["servicio_dom"] = P.Parentesco.eq(7)
    return P


def _pers_censo_base(p):
    p = p.copy()
    p["x_edad"] = h.edad_tope(p.P09).values
    p["x_sexo"] = p.P08.astype(str)
    p["x_parentesco"] = h.parentesco5_censo(p.P07).values
    p["x_educ"] = h.educ6_censo(p.P15, p.P15A, p.P13).values
    p["x_activ"] = h.activ6_censo(p.P17, p.P09).values
    p["servicio_dom"] = p.P07.eq(16)
    return p


def _hogar_eod_comun(P, hid, vivienda, comuna):
    """Variables de hogar comunes a licencia y vehículos (mismo código para EOD y Censo)."""
    miembros = P[~P.servicio_dom]
    jefes = P[P.x_parentesco == "jefe"].sort_values([hid, "orden"]).drop_duplicates(hid)
    sin_jefe = set(P[hid]) - set(jefes[hid])
    jefes = pd.concat([jefes, P[P[hid].isin(sin_jefe)].sort_values([hid, "orden"]).drop_duplicates(hid)])
    jefes = jefes.set_index(hid)
    out = pd.DataFrame(index=pd.Index(sorted(P[hid].unique()), name=hid))
    out["x_tamano_hogar"] = miembros.groupby(hid).size()
    out = out.join(_conteos_edad(miembros, hid, "x_edad", [0, 18, 65, 200], ["menores18", "18a64", "65mas"]))
    out["x_n_ocupados"] = miembros.assign(o=miembros.x_activ.eq("ocupado")).groupby(hid).o.sum()
    out = out.join(_tipo_hogar(miembros, hid, "x_parentesco"))
    out["x_sexo_jefe"] = jefes.x_sexo
    out["x_edad_jefe"] = jefes.x_edad
    out["x_educ_jefe"] = jefes.x_educ
    out["x_activ_jefe"] = jefes.x_activ
    rk = h.educ6_rank(miembros.x_educ)
    mx = rk.groupby(miembros[hid].values).max()
    out["x_educ_max"] = mx.reindex(out.index).map(dict(enumerate(h.EDUC6_ORDEN)))
    out["x_tipo_vivienda"] = vivienda.reindex(out.index)
    out["x_comuna"] = comuna.reindex(out.index).astype("Int64").astype(str)
    out["x_tamano_hogar"] = out.x_tamano_hogar.fillna(0)
    return out


def tablas_eod(H, P):
    """Devuelve (personas_licencia, hogares_vehiculos) desde hojas EOD LAB+FDS concatenadas."""
    P = _pers_eod_base(P).rename(columns={"ordenpersona": "orden"})
    Hi = H.set_index("Folio")
    viv = h.vivienda3_eod(Hi.TipoVivienda)
    viv.index = Hi.index
    com = Hi.DireccionComuna.str.strip().str.upper().map(COMUNA_EOD_A_CODIGO)
    hog = _hogar_eod_comun(P, "Folio", viv, com)

    # pesos compuestos: cada submuestra (LAB/FDS) expande a toda la población; se reescala
    # por su participación en la muestra para combinarlas (estimador compuesto).
    n = H.muestra.value_counts()
    share = H.muestra.map(n / n.sum()).values
    Hi = Hi.assign(w_hogar=H["FEH*FCHTH"].values, w_hogar_comp=H["FEH*FCHTH"].values * share)

    veh = hog.copy()
    veh["muestra"] = Hi.muestra
    veh["veh_n"] = Hi.NumeroVehiculos
    veh["veh_clase"] = Hi.NumeroVehiculos.clip(upper=2).astype(int)
    veh["tramo_ingreso_eod"] = Hi.TramoIngresoHogar
    veh["w_hogar"], veh["w_hogar_comp"] = Hi.w_hogar, Hi.w_hogar_comp
    veh = veh.reset_index()

    np_ = P.muestra.value_counts()
    lic = P.merge(hog.drop(columns=["x_sexo_jefe", "x_edad_jefe", "x_educ_jefe", "x_activ_jefe"]),
                  left_on="Folio", right_index=True, how="left")
    lic["lic_codigo"] = lic.TenenciaLicenciaConducir
    lic["lic_cualquiera"] = lic.lic_codigo.between(1, 5).astype(int)
    lic["lic_auto"] = lic.lic_codigo.isin([1, 2]).astype(int)
    lic["tramo_ingreso_eod"] = lic.Folio.map(Hi.TramoIngresoHogar)
    lic["w_persona"] = lic["FEP*FCTH*FCSE"]
    lic["w_persona_comp"] = lic.w_persona * lic.muestra.map(np_ / np_.sum())
    keep = ["Folio", "orden", "muestra", "lic_codigo", "lic_cualquiera", "lic_auto",
            "tramo_ingreso_eod", "w_persona", "w_persona_comp"]
    lic = lic[keep + [c for c in lic.columns if c.startswith("x_")]]
    return lic, veh


def tablas_censo_eod(p, v):
    """Misma construcción que tablas_eod, sobre personas de hogares particulares del Censo."""
    p = _pers_censo_base(p).rename(columns={"PERSONAN": "orden"})
    p["hid"] = p[["ID_ZONA_LOC", "NVIV", "NHOGAR"]].astype(str).agg("-".join, axis=1)
    first = p.drop_duplicates("hid").set_index("hid")
    vv = v.set_index(["ID_ZONA_LOC", "NVIV"])
    viv = h.vivienda3_censo(vv.reindex(pd.MultiIndex.from_frame(first[["ID_ZONA_LOC", "NVIV"]])).P01)
    viv.index = first.index
    hog = _hogar_eod_comun(p, "hid", viv, first.COMUNA)
    per = p.merge(hog.drop(columns=["x_sexo_jefe", "x_edad_jefe", "x_educ_jefe", "x_activ_jefe"]),
                  left_on="hid", right_index=True, how="left")
    keys = ["hid", "ID_ZONA_LOC", "NVIV", "NHOGAR", "orden"]
    per = per[keys + [c for c in per.columns if c.startswith("x_")]]
    return per, hog.reset_index()
