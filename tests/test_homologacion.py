import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from maa import homologacion as h  # noqa: E402


def test_educ7_censo_reproduce_educc():
    p15 = [1, 4, 98, 5, 5, 6, 7, 8, 9, 10, 11, 12, 12, 13, 98]
    p15a = [1, 2, 98, 1, 2, 1, 2, 1, 1, 2, 1, 2, 1, 2, 98]
    p13 = [1, 2, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 98]
    esperado = [0, 0, 0, 2, 1, 2, 3, 4, 4, 3, 6, 5, 6, 6, np.nan]
    np.testing.assert_array_equal(h.educ7_censo(p15, p15a, p13).values, esperado)


def test_educ6_censo_media_tp_es_media():
    out = h.educ6_censo([8, 10, 11, 12, 12, 14], [1, 1, 1, 2, 1, 2], [2] * 6)
    assert list(out) == ["media", "media", "tecnica", "univ_inc", "univ_comp", "univ_comp"]


def test_activ6_eod_precedencia():
    df = pd.DataFrame({"Edad": [30, 20, 70, 10], "ActividadTrabaja": [1, 0, 0, 0],
                       "ActividadCesante": [0, 0, 0, 0], "ActividadBuscaTrabajo1Vez": [0, 0, 0, 0],
                       "ActividadEstudia": [1, 1, 0, 1], "ActividadDuenaCasa": [0, 1, 1, 0],
                       "ActividadJubilado": [0, 0, 1, 0], "ActividadOtro": [0, 0, 0, 0]})
    assert list(h.activ6_eod(df)) == ["ocupado", "estudia", "quehaceres", "menor15"]


def test_activ_censo():
    assert list(h.activ3_censo([1, 3, 4, 7, 98])[:4]) == ["ocupado", "ocupado", "desocupado", "inactivo"]
    assert list(h.activ6_censo([2, 98], [40, 10])) == ["ocupado", "menor15"]


def test_tipo_hogar():
    assert h.tipo_hogar(["jefe"]) == "unipersonal"
    assert h.tipo_hogar(["jefe", "hijo"]) == "nuclear_monoparental"
    assert h.tipo_hogar(["jefe", "pareja", "hijo"]) == "nuclear_biparental"
    assert h.tipo_hogar(["jefe", "pareja", "otro_familiar"]) == "extenso_otro"


def test_vivienda_y_muros_categorias_comunes():
    assert set(h.vivienda3_casen(range(1, 11))) == {"casa", "depto", "otro"}
    assert set(h.vivienda3_censo([1, 2, 5])) == set(h.vivienda3_eod([1, 3, 4]))
    assert list(h.muros_casen([1, 6, 9]).fillna("NA")) == ["hormigon", "otro_precario", "NA"]
    assert list(h.dormitorios_casen([0, 8, 99]).fillna(-1)) == [0, 6, -1]
