# Proyecto semestral · Machine Learning y Business Intelligence

> **Trabajo final (27/11/2026): ver [Final/README.md](Final/README.md).** Contiene el flujo completo (ETL → modelos → Monte Carlo → validación) y el visor Streamlit del Índice de Cautividad del Transporte Público. Lo que sigue documenta las etapas previas (auditoría, EDA y especificación).

**Integrantes:** Rayen Muñoz y José Luis Erices.

## Problema, usuario y producto

**Problema.** La población sintética georreferenciada del Gran Concepción de Moreno (2021) representa personas, hogares y su localización, pero solo con edad, sexo y parentesco. Los modelos basados en actividades, en cambio, necesitan atributos que condicionan agendas y alternativas de movilidad: educación y situación laboral (actividades obligatorias), ingreso del hogar (restricción económica), licencia de conducir (posibilidad de conducir) y vehículos del hogar (recurso de movilidad compartido).

**Usuario principal.** Investigadores y modeladores de transporte/movilidad que necesitan una población individual y de hogares más completa como insumo de futuros modelos de actividades o microsimulación. **Usuario secundario:** analistas que inspeccionan la distribución espacial y socioeconómica de la población enriquecida y evalúan su coherencia.

**Producto principal: la población sintética enriquecida** (personas y hogares) con:

- atributos **observados** recuperados por llave desde Censo 2017;
- **ingreso del hogar** estimado con ML desde CASEN 2017;
- **licencia de conducir** y **número de vehículos** estimados con ML desde EOD Gran Concepción 2015;
- metadatos de procedencia que distinguen lo observado, lo sintético, lo derivado y lo imputado.

Lo acompañan un pipeline reproducible de integración, homologación, modelado, imputación y validación, y una **herramienta BI como interfaz** para explorar y comunicar el producto. La BI no es el fin del proyecto. La microsimulación de actividades/movilidad es un uso posterior, **fuera del alcance**.

**Por qué partir de Moreno (2021).** Sus personas y hogares son registros reales del Censo 2017 (enlace y coincidencia de atributos del 100%). Lo único sintético es la localización: la manzana y el punto asignados dentro de la zona censal. Este proyecto no reproduce esa etapa: enriquece los registros. Los modelos no usan la localización sintética como predictor. La incertidumbre heredada y la agregada se documentan por capas en [problema_y_alcance.md](docs/problema_y_alcance.md).

**Estado (22/11/2026).** Auditoría descriptiva y diseño cerrados; especificación de modelos documentada. **Todavía no se integran atributos censales ni se entrena ningún modelo.**

## Fuentes y cobertura verificada

| Fuente | Unidad y contenido comprobados |
|---|---|
| Población sintética | 721.364 personas; 236.549 unidades hogar identificadas desde personas (236.156 hogares particulares + 393 viviendas colectivas); 256.016 filas de viviendas en `hogares_geo_v1.shp`. 231 zonas censales urbanas de Concepción, Chiguayante, Penco, San Pedro de la Paz, Talcahuano y Hualpén. |
| Censo 2017 | Microdatos de personas, hogares y viviendas con llaves compartidas. Enlace de 100% de los registros sintéticos en cada unidad; las variables adicionales todavía no se incorporan. |
| CASEN 2017 | 216.439 personas y 70.948 hogares a nivel nacional; 21.532 personas y 7.177 hogares en Biobío. `yautcorh` es el target preliminar de ingreso autónomo corregido del hogar. |
| EOD Gran Concepción 2015 | 26.328 personas y 8.303 hogares en hojas LAB/FDS. Se investigan licencia de conducir y número declarado de vehículos por hogar. Incluye diez comunas. |

Los shapefiles sintéticos contienen puntos y el de viviendas contiene `ID_MANZENT`. La manzana y los puntos fueron **asignados por el modelo de síntesis**; no son el domicilio censal observado. La EOD dispone de polígonos de zonas propios, pero todavía no existe una concordancia censal–EOD validada. Comuna es el nivel territorial común comprobado para estudiar EOD. La ubicación no se considera predictor de ingreso CASEN.

## Arquitectura del proyecto

1. **Población sintética base + Censo 2017:** recuperar por llaves educación, escolaridad, actividad y atributos de hogar/vivienda; validar la integración. Estas variables observadas no se imputan con ML.
2. **CASEN 2017 ↔ Censo:** homologar predictores, modelar y validar predictivamente `yautcorh`; después imputar ingreso al **hogar** con una estrategia estocástica aún por diseñar y validar su distribución.
3. **Ingreso CASEN/Censo 2017 ↔ EOD 2015:** comprobar definición y actualizar monetariamente los límites del tramo EOD antes de utilizar el ingreso imputado como predictor. La equivalencia aún no está demostrada.
4. **EOD 2015 ↔ Censo:** homologar predictores, modelar y validar licencia y vehículos; después imputar licencia a **personas** y vehículos a **hogares**, y validar las distribuciones de la población resultante.
5. **Producto:** población enriquecida con metadatos de procedencia; herramienta BI como interfaz de exploración. La microsimulación completa es un uso futuro fuera del alcance actual.

Los modelos, sus predictores candidatos (con estado de verificación), métricas, split y validación cruzada están en [especificacion_modelos.md](docs/especificacion_modelos.md).

El [pipeline final con dependencias y las tres validaciones](docs/plan_trabajo.md#arquitectura-conceptual-final) está en el plan de trabajo. Los factores de expansión se usan hoy para cifras descriptivas ponderadas; su eventual uso como `sample_weight` en entrenamiento queda por evaluar. No son predictores.

## Avance reproducible

Ejecutar, desde el repositorio o desde `notebooks/`, en este orden:

1. [Auditoría sintética y Censo](notebooks/01_auditoria_poblacion_sintetica.ipynb).
2. [EDA CASEN](notebooks/02_eda_casen.ipynb).
3. [EDA EOD](notebooks/03_eda_eod.ipynb).

Los cuadernos leen exclusivamente `data/` y regeneran las tablas CSV y figuras PNG en `results/tables/eda/` y `results/figures/eda/`. Si faltan archivos grandes tras clonar, seguir [data/README.md](data/README.md) para reconstruirlos. Las dependencias de Python están en `requirements.txt`.

**Nota de entorno (22/11/2026).** Las versiones fijadas en `requirements.txt` (numpy 1.24, pandas 2.0, fiona 1.10) no se instalan en Python 3.14, y `fiona` requiere GDAL en Windows. Los tres notebooks se re-ejecutaron sin errores con pandas 3 / numpy 2 leyendo los shapefiles con `pyogrio`. Las tablas resultaron iguales salvo ruido numérico (< 0,1% en cuantiles ponderados interpolados). La actualización de requisitos está planificada al inicio de la FASE 2.

## Documentación

| Documento | Contenido |
|---|---|
| [problema_y_alcance.md](docs/problema_y_alcance.md) | Problema, usuarios, producto, respuesta al feedback docente, justificación de Moreno, capas de incertidumbre, procedencia de variables, universos |
| [especificacion_modelos.md](docs/especificacion_modelos.md) | Ficha por target: unidad, universo, predictores candidatos/descartados, baseline, modelos, métricas, split, CV, pesos, riesgos |
| [homologacion_variables.md](docs/homologacion_variables.md) | Matriz de compatibilidad Censo–CASEN–EOD por variable |
| [hallazgos_avance.md](docs/hallazgos_avance.md) | Resultados descriptivos de la presentación de avance |
| [plan_trabajo.md](docs/plan_trabajo.md) | Arquitectura, fases, estado y plan técnico de FASES 2–5 |
| [bitacora.md](docs/bitacora.md) | Registro fechado de avances y decisiones |

**Pregunta preliminar:** ¿Cómo enriquecer esta población sintética mediante integración directa con Censo 2017 e imputación de ingreso, licencia y vehículos a partir de CASEN 2017 y EOD 2015 homologadas, comprobando la calidad de los enlaces, la generalización predictiva y la coherencia distribucional para su posterior uso en microsimulación?
