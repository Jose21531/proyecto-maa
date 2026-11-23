"""Rutas, semillas y constantes compartidas del proyecto."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW_SINTETICA = next(DATA.glob("Synthetic Population*"))
RAW_CENSO = DATA / "Censo"
RAW_CASEN = DATA / "Casen" / "casen_2017.dta" / "casen_2017.dta"
RAW_EOD = DATA / "EOD GRAN CCP FINAL" / "Base de Datos" / "BD_EOD_GranConcepcion.xlsx"

PROCESSED = DATA / "processed"
MODELADO = PROCESSED / "modelado"
APLICACION = PROCESSED / "aplicacion"
SPLITS = PROCESSED / "splits"

RESULTS = ROOT / "results"
TAB_PREMODELADO = RESULTS / "tables" / "premodelado"
FIG_PREMODELADO = RESULTS / "figures" / "premodelado"
TAB_MODELOS = RESULTS / "tables" / "modelos"
FIG_MODELOS = RESULTS / "figures" / "modelos"

RANDOM_STATE = 2026
TEST_SIZE = 0.20

# Códigos oficiales de comuna (Censo 2017). Las 6 primeras forman la población sintética.
COMUNAS_SINTETICA = {8101: "Concepción", 8103: "Chiguayante", 8107: "Penco",
                     8108: "San Pedro de la Paz", 8110: "Talcahuano", 8112: "Hualpén"}
COMUNA_EOD_A_CODIGO = {
    "CONCEPCION": 8101, "CORONEL": 8102, "CHIGUAYANTE": 8103, "HUALQUI": 8105,
    "LOTA": 8106, "PENCO": 8107, "SAN PEDRO DE LA PAZ": 8108, "TALCAHUANO": 8110,
    "TOME": 8111, "HUALPEN": 8112,
}
REGION_BIOBIO_CASEN = 8  # codificación de 16 regiones (sin Ñuble)
