# Proyecto semestral · Machine Learning y Business Intelligence

**Integrantes:** Rayen Muñoz y José Luis Erices.

## Propósito

Enriquecer una población sintética georreferenciada construida por Moreno (2021) con Censo 2017 y atributos estimados con CASEN 2017 y EOD 2015. **El producto del proyecto es la población sintética enriquecida y una herramienta BI**; podrá utilizarse después como insumo de microsimulación de actividades y movilidad. El avance actual cierra la auditoría descriptiva y la arquitectura conceptual; todavía no integra atributos ni entrena modelos.

La población sintética requiere atributos de personas y hogares para representar restricciones y decisiones cotidianas. Educación, actividad, ingreso del hogar, licencia y vehículos pueden afectar actividades y opciones de transporte. En el futuro, una población enriquecida podría apoyar la evaluación de escenarios de transporte y planificación urbana. Esas aplicaciones no forman parte de esta auditoría.

## Fuentes y cobertura verificada

| Fuente | Unidad y contenido comprobados |
|---|---|
| Población sintética | 721.364 personas; 236.549 hogares identificados desde personas; 256.016 filas de viviendas en `hogares_geo_v1.shp`. Cubre Concepción, Chiguayante, Penco, San Pedro de la Paz, Talcahuano y Hualpén. |
| Censo 2017 | Microdatos de personas, hogares y viviendas con llaves compartidas. Enlace de 100% de los registros sintéticos en cada unidad; las variables adicionales todavía no se incorporan. |
| CASEN 2017 | 216.439 personas y 70.948 hogares a nivel nacional; 21.532 personas y 7.177 hogares en Biobío. `yautcorh` es el target preliminar de ingreso autónomo corregido del hogar. |
| EOD Gran Concepción 2015 | 26.328 personas y 8.303 hogares en hojas LAB/FDS. Se investigan licencia de conducir y número declarado de vehículos por hogar. Incluye diez comunas. |

Los shapefiles sintéticos contienen puntos y el de viviendas contiene `ID_MANZENT`. La manzana y los puntos fueron **asignados por el modelo de síntesis**; no son el domicilio censal observado. La EOD dispone de polígonos de zonas propios, pero todavía no existe una concordancia censal–EOD validada. Comuna es el nivel territorial común comprobado para estudiar EOD. La ubicación no se considera predictor de ingreso CASEN.

## Arquitectura del proyecto

1. **Población sintética base + Censo 2017:** recuperar por llaves educación, escolaridad, actividad y atributos de hogar/vivienda; validar la integración. Estas variables observadas no se imputan con ML.
2. **CASEN 2017 ↔ Censo:** homologar predictores, modelar y validar predictivamente `yautcorh`; después imputar ingreso al **hogar** con una estrategia estocástica aún por diseñar y validar su distribución.
3. **Ingreso CASEN/Censo 2017 ↔ EOD 2015:** comprobar definición y actualizar monetariamente los límites del tramo EOD antes de utilizar el ingreso imputado como predictor. La equivalencia aún no está demostrada.
4. **EOD 2015 ↔ Censo:** homologar predictores, modelar y validar licencia y vehículos; después imputar licencia a **personas** y vehículos a **hogares**, y validar las distribuciones de la población resultante.
5. **Producto:** población enriquecida y herramienta BI. La microsimulación completa es un uso futuro fuera del alcance actual.

El [pipeline final con dependencias y las tres validaciones](docs/plan_trabajo.md#arquitectura-conceptual-final) está en el plan de trabajo. Los factores de expansión se usan hoy para cifras descriptivas ponderadas; su eventual uso como `sample_weight` en entrenamiento queda por evaluar. No son predictores.

## Avance reproducible

Ejecutar, desde el repositorio o desde `notebooks/`, en este orden:

1. [Auditoría sintética y Censo](notebooks/01_auditoria_poblacion_sintetica.ipynb).
2. [EDA CASEN](notebooks/02_eda_casen.ipynb).
3. [EDA EOD](notebooks/03_eda_eod.ipynb).

Los cuadernos leen exclusivamente `data/` y regeneran las tablas CSV y figuras PNG en `results/tables/eda/` y `results/figures/eda/`. Si faltan archivos grandes tras clonar, seguir [data/README.md](data/README.md) para reconstruirlos. Las dependencias de Python están en `requirements.txt`.

Para resultados y límites: [hallazgos del avance](docs/hallazgos_avance.md). Para definiciones y compatibilidad: [matriz de homologación](docs/homologacion_variables.md). El [plan de trabajo](docs/plan_trabajo.md) distingue las etapas pendientes.

**Pregunta preliminar:** ¿Cómo enriquecer esta población sintética mediante integración directa con Censo 2017 e imputación de ingreso, licencia y vehículos a partir de CASEN 2017 y EOD 2015 homologadas, comprobando la calidad de los enlaces, la generalización predictiva y la coherencia distribucional para su posterior uso en microsimulación?
