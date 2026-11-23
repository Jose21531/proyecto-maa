# Plan de trabajo

## Alcance y estado

La auditoría descriptiva de población sintética, Censo 2017, CASEN 2017 y EOD Gran Concepción 2015 está cerrada. Los resultados están en [hallazgos_avance.md](hallazgos_avance.md) y [homologacion_variables.md](homologacion_variables.md). Después de la presentación de avance (22/11/2026) se incorporaron las observaciones docentes:

- problema, usuario, producto, justificación de partir de Moreno (2021), capas de incertidumbre y procedencia de variables → [problema_y_alcance.md](problema_y_alcance.md);
- modelos, predictores, métricas, split y CV por target → [especificacion_modelos.md](especificacion_modelos.md);
- plan técnico de las FASES 2–5 → [sección final de este documento](#plan-técnico-detallado-fases-25).

La integración, el modelado y la imputación son etapas **futuras**: aún no se crea una población ampliada ni se entrena un modelo.

| Fase | Contenido | Estado al 22/11/2026 |
|---|---|---|
| 0 | Auditoría del repositorio y reproducibilidad | Hecha |
| 1 | Feedback docente, problema/usuario, especificación de modelos | Hecha (documentación) |
| 2 | Enriquecimiento directo Censo | Planificada |
| 3 | Datasets de modelado | Planificada |
| 4 | Soporte común y transferibilidad | Planificada |
| 5 | Split, baselines y CV | Planificada |
| 6–7 | Modelos candidatos y tuning (Optuna) | Pendiente |
| 8–9 | Imputación y validación distribucional | Pendiente |
| 10 | Producto versionado y BI | Pendiente |

## Arquitectura conceptual final

El diagrama separa **fuentes de datos**, **aprendizaje con targets observados** y **aplicación sobre la población sintética**. Una flecha hacia un modelo indica datos de entrenamiento homologados; una flecha hacia una imputación indica los hogares/personas sintéticos a los que se aplicará un modelo validado. La homologación del ingreso EOD se resuelve antes de usarlo como predictor de licencia o vehículos.

```mermaid
flowchart TD
    S["Población sintética base<br/>edad, sexo, parentesco y localización asignada"]
    C["Censo 2017<br/>personas, hogares y viviendas"]
    CAS["CASEN 2017<br/>yautcorh observado por hogar"]
    EOD["EOD 2015<br/>licencia, vehículos y tramo neto observado"]

    S --> J["Enlace por llaves: educación, escolaridad,<br/>actividad, tamaño y vivienda"]
    C --> J
    J --> VI["Validación de integración<br/>cobertura, cardinalidad, códigos y coherencia"]
    VI --> A["Población sintética ampliada"]

    CAS --> HC["Homologación de predictores CASEN ↔ Censo"]
    C --> HC
    HC --> MI["Modelo de ingreso · hogar"]
    MI --> VP1["Validación predictiva de ingreso"]
    VP1 --> II["Imputación de ingreso al hogar<br/>componente estocástico por diseñar"]
    A --> II
    II --> VD1["Validación distribucional de ingreso"]
    VD1 --> AI["Población ampliada + ingreso imputado"]

    CAS --> HI["Homologación de ingreso 2017 ↔ EOD 2015<br/>concepto, IPC y límites de tramos"]
    EOD --> HI
    AI --> T["Transformación eventual del ingreso<br/>continuo a tramo EOD"]
    HI --> T

    EOD --> HE["Homologación de predictores EOD ↔ Censo"]
    C --> HE
    HI --> HE
    HE --> ML["Modelo de licencia · persona"]
    HE --> MV["Modelo de vehículos · hogar"]
    ML --> VPL["Validación predictiva de licencia"]
    MV --> VPV["Validación predictiva de vehículos"]
    VPL --> IL["Imputación de licencia · persona"]
    VPV --> IV["Imputación de vehículos · hogar"]
    T --> IL
    T --> IV
    IL --> VDF["Validación distribucional conjunta"]
    IV --> VDF
    VDF --> PE["Población sintética enriquecida"]
    PE --> BI["Herramienta BI · producto del proyecto"]
    PE --> MS["Insumo para microsimulación futura<br/>fuera del alcance actual"]
```

`yautcorh` se estima primero porque su valor imputado **podría** ser predictor de los modelos EOD. Estos se entrenarían con el ingreso observado en la EOD, sujeto a homologación conceptual y monetaria; en la población se aplicarían después de imputar ingreso. Si esa homologación no resulta defendible, el uso del ingreso como predictor EOD deberá revisarse. La microsimulación completa no es un entregable del proyecto.

## 1. Población sintética base y enlace censal · auditado

- Verificar unidad de cada shapefile, columnas, llaves y cobertura.
- Separar 721.364 personas, 236.549 hogares identificados en personas y 256.016 filas de viviendas.
- Comprobar vínculos directos Censo–sintética de persona, hogar y vivienda, duplicados y coherencia de atributos comunes.
- Tratar `ID_MANZENT` y puntos como asignaciones sintéticas; no como domicilios verdaderos.
- Documentar variables recuperables antes de ampliar permanentemente las tablas.

## 2. Homologación conceptual y EDA · auditado, sujeto a revisión

- CASEN: usar preliminarmente `yautcorh` (ingreso autónomo corregido del hogar), una fila por `folio`; describir ceros, extremos y relaciones con variables compartibles con Censo. Usar `expr`, verificado constante por hogar y etiquetado como factor regional, para lectura poblacional ponderada, además de la muestra sin ponderar. No usar ubicación como predictor de ingreso.
- EOD: describir licencia, número original de vehículos, clases, pesos y cobertura. Conservar los seis menores de 18 con licencia en el diagnóstico y estudiar explícitamente el universo adulto. Distinguir disponibilidad de cantidad; usar 0/1/2+ solo como agrupación exploratoria.
- Estudiar `TramoIngresoHogar` como feature candidata de EOD para licencia y vehículos. Su concepto de «ingreso familiar neto» y sus umbrales mensuales nominales de 2015 no equivalen automáticamente a `yautcorh` 2017. Confirmar componentes, obtener IPC oficial para períodos comparables y convertir umbrales EOD a pesos 2017 **antes** de crear un tramo a partir del ingreso imputado; no se implementa aún.
- Verificar que CASEN/EOD y Censo midan el mismo concepto, universo y nivel antes de declarar una variable homologable.
- Evaluar comuna como nivel territorial compartido con EOD. Para zonas EOD se requiere una concordancia espacial documentada y evaluación de la incertidumbre; no usar manzana.
- Revisar con docentes las decisiones aún abiertas de target, pesos, universos y validación.

### Factores de expansión: uso actual y decisión futura

En el EDA, **sin ponderación** cada hogar o persona encuestada influye por igual: los conteos y cifras resultantes describen la **muestra observada**. **Con ponderación**, una observación influye según la cantidad de hogares o personas que representa: las estadísticas describen la **población representada** por el diseño de la encuesta. CASEN usa `expr` una vez por hogar en el análisis de ingreso; EOD usa `FEH*FCHTH` para hogares y `FEP*FCTH*FCSE` para personas. El factor de expansión **no es una feature predictora**.

En Machine Learning quedan dos objetivos de ajuste posibles: dar igual influencia a los registros de entrenamiento para ajustar bien la muestra observada, o usar `sample_weight` para dar más influencia a quienes representan más población. Ninguna alternativa es automáticamente mejor. **En la etapa de modelado se evaluará si los factores de expansión deben utilizarse únicamente para análisis y validación poblacional o también como pesos de entrenamiento (`sample_weight`), ya que ambas alternativas corresponden a objetivos de ajuste diferentes.**

## 3. Integración y enriquecimiento directo Censo · etapa posterior

Los atributos censales seleccionados **se recuperan por las llaves auditadas; no se imputan con ML**. El enlace directo tiene cobertura de 100% en las unidades verificadas, pero una versión ampliada nueva deberá pasar controles de integración antes de usarse.

- Priorizar edad, sexo, parentesco, nivel educacional, `ESCOLARIDAD` observada, situación laboral, tamaño del hogar, tipo de vivienda y comuna; luego evaluar rama de actividad, dormitorios, materialidad y tipo/composición de hogar. Asistencia educativa es secundaria y origen del agua no es prioridad actual.
- Conservar nivel educacional ordinal y años de escolaridad numéricos como atributos distintos. Incorporar `P17` como atributo de microsimulación aunque su uso predictivo dependa de una homologación laboral parcial; aplicar `P18` solo al universo pertinente.
- Unir personas con `ID_ZONA_LOC + NVIV + NHOGAR + PERSONAN`; hogares con los tres primeros; viviendas con zona y `NVIV`.
- Excluir o marcar códigos de no aplica/missing según el diccionario específico.
- Verificar cardinalidad, coherencia y cobertura después de cada unión.
- Validar cobertura del join, duplicados de llave, correspondencia persona/hogar/vivienda, códigos especiales y rangos o categorías válidos.
- Generar una versión nueva de la población ampliada, preservando `data/` raw.

## 4. Modelado ML · etapa posterior

El modelado aprenderá relaciones entre predictores homologables y targets **observados**: CASEN para ingreso de hogar; EOD para licencia de persona y vehículos de hogar. Esta fase no asigna todavía valores a la población completa.

- Definir targets y universo: `yautcorh` continuo de hogar, licencia binaria de persona y número/tramo de vehículos de hogar. La agrupación 0/1/2+ y el universo adulto de licencia siguen sujetos a validación.
- Separar entrenamiento/prueba antes de aprender transformaciones; encapsular imputación, codificación y escalado dentro de pipelines y folds de validación cruzada.
- Elegir baselines, familias de modelos y métricas según tipo de target, desbalance, costo de errores y compatibilidad de variables. Evitar fuga de información entre personas del mismo hogar, entre variables derivadas del target y en el ingreso que pasará de la primera imputación a los modelos EOD.
- **Propuesta preliminar para consulta docente, sin ejecutar Optuna:** ingreso continuo → regresión, objetivo RMSE; informar MAE y R². Licencia binaria desbalanceada → objetivo Average Precision; informar F1, precision, recall y matriz de confusión; accuracy secundaria. Vehículos 0/1/2+ si se confirma → objetivo Macro-F1, con F1/precision/recall por clase y matriz de confusión; accuracy secundaria. Macro-F1 figura en bibliografía complementaria y se consultará su pertinencia con el equipo docente.
- Estudiar importancia de variables y estabilidad sin interpretar como causalidad. Realizar tuning solo después de establecer baselines y diseño de validación.

## 5. Imputación · etapa posterior

Una vez seleccionados y validados los modelos, se aplicarán sobre la **población sintética ampliada**: ingreso a cada hogar, licencia a cada persona y vehículos a cada hogar. El ingreso de hogar debe estar disponible y homologado con el tramo EOD antes de usarlo como feature de los otros dos modelos.

- Imputar atributos en la unidad correcta y agregar coherentemente al nivel hogar/persona. Para ingreso, una predicción puramente determinista `ŷ=f(X)` da el mismo valor a hogares con X idénticas y puede comprimir la dispersión. Diseñar posteriormente modelo predictivo → distribución condicional → componente estocástico → ingreso imputado → validación distribucional; el mecanismo exacto sigue abierto.
- Comparar ingreso imputado continuo con el tramo EOD solo después de homologar concepto y umbrales temporales; documentar la pérdida de resolución por discretización y el posible cambio de distribución entre ingreso observado e imputado.
- El mecanismo estocástico exacto para ingreso sigue pendiente; ninguna imputación de esta clase se ha implementado.

## 6. Tres validaciones distintas · etapas futuras

| Validación | Momento y pregunta | Comprobaciones previstas |
|---|---|---|
| **Integración** | Después del enlace Censo: ¿se unieron bien los atributos observados? | Cobertura, cardinalidad, duplicados, coherencia entre persona/hogar/vivienda, códigos especiales y valores válidos. |
| **Predictiva** | Antes de imputar toda la población: ¿generaliza el modelo a observaciones no usadas para entrenar? | Ingreso: RMSE, MAE, R². Licencia: Average Precision, F1, precision, recall y matriz de confusión. Vehículos: Macro-F1 si se adopta 0/1/2+, métricas por clase y matriz de confusión. Separación train/test y validación cruzada se diseñarán en esa etapa. |
| **Distribucional** | Después de imputar: ¿la población enriquecida conserva una estructura estadística razonable frente a las fuentes observadas? | Comparar distribuciones marginales y relaciones conjuntas; especificar universo, ponderación y soporte de cada comparación. |

En **ingreso**, revisar distribución completa, ceros, media, mediana, percentiles, dispersión e ingreso según educación y tamaño del hogar. En **licencia**, proporción total y diferencias por edad, sexo e ingreso; comuna solo si es defendible. En **vehículos**, distribución original y eventual 0/1/2+, hogares con vehículo y relaciones con ingreso y tamaño del hogar; comuna si hay soporte suficiente. Calibrar solo con criterios y datos adecuados.

La validación distribucional complementa la predictiva: errores individuales razonables pueden coexistir con una población imputada demasiado homogénea o con relaciones poco realistas. Para ingreso, esto vuelve esencial comprobar la variabilidad que preserve el futuro componente estocástico.

## 7. Población enriquecida y BI · producto; microsimulación · uso futuro

- Versionar personas y hogares enriquecidos con metadatos de procedencia y diccionario.
- Construir una herramienta BI como **interfaz** para explorar, validar y comunicar la población enriquecida.
- El producto principal es la población sintética enriquecida; la BI es su interfaz. La población podrá servir de insumo para microsimulación de actividades y movilidad en un trabajo posterior. Construir dicha microsimulación queda fuera del alcance actual.

## Decisiones abiertas

Reglas completas de corrección de `yautcorh` y concepto neto EOD; equivalencia temporal/IPC y cortes de tramo; transformación log y tratamiento de ceros; universo de licencia (edad y definición «cualquier licencia» vs «habilita automóvil»); categorías finales de vehículos; Macro-F1 como objetivo propuesto a validar con docentes; factores de expansión solo en análisis/validación o también como `sample_weight` (incluido el reescalado LAB/FDS de la EOD); predictores definitivos y recodificación laboral; universo CASEN Biobío completo vs urbano; entrenamiento EOD con 10 vs 6 comunas; diseño estocástico del ingreso; uso de ubicación EOD por comuna o zona; estrategia de calibración; discriminador real vs imputado. El detalle de cómo se cerrará cada una está en [especificacion_modelos.md §6](especificacion_modelos.md#6-decisiones-abiertas-vinculadas-a-esta-especificación).

---

## Plan técnico detallado FASES 2–5

Redactado el 22/11/2026, después de la auditoría del repositorio. Ninguna de estas fases está implementada.

### Hallazgos de la auditoría que condicionan el plan

| Hallazgo | Evidencia | Consecuencia |
|---|---|---|
| Las 236.549 «unidades hogar» incluyen 393 viviendas colectivas (`TIPO_OPERATIVO=8`, 9.480 personas `P07=17`) | Cruce población sintética × hogares Censo | Los modelos de hogar se aplican a 236.156 hogares particulares; las unidades colectivas se marcan |
| La EOD tiene dos muestras disjuntas de hogares (LAB 6.924; FDS 1.379), y cada una expande a la población completa | Folios sin intersección; suma `FEH*FCHTH` ≈ 296.517 (LAB) y 283.326 (FDS) | Las proporciones agregadas del EDA promedian dos estimaciones del mismo universo. Para `sample_weight` hay que reescalar cada submuestra |
| `requirements.txt` fija versiones (numpy 1.24, pandas 2.0) sin ruedas para Python 3.14, y `fiona` no compila en Windows/3.14 sin GDAL | Instalación fallida en `.venv` | Código nuevo lee shapefiles con `pyogrio`. Actualizar requisitos y declarar la versión de Python |
| Los notebooks 01–03 se ejecutan sin errores con pandas 3 / numpy 2 (con lector `pyogrio`) | Re-ejecución del 22/11/2026: CSV idénticos salvo ruido de punto flotante y cuantiles ponderados interpolados (< 0,1%) | Las cifras documentadas siguen siendo válidas. No se reescriben los resultados EDA |
| Copia local `CASEN/` en la raíz, sin seguimiento (572 MB) | `git status` | Excluida de Git; no forma parte del pipeline |

### FASE 2 — Enriquecimiento directo Censo

**2.0 Entorno.** Declarar la versión de Python. Actualizar `requirements.txt` agregando `pyogrio`, `pyarrow`, `scikit-learn`, `xgboost`, `optuna` y `pytest`, y reemplazando `fiona`. Verificar que los notebooks 01–03 sigan ejecutando.

**2.1 Estructura de código** (funciones reutilizables, notebooks solo para reporte):

| Archivo | Responsabilidad |
|---|---|
| `src/maa/config.py` | Rutas, semilla, comunas objetivo, códigos especiales por variable |
| `src/maa/io_fuentes.py` | Lectores: sintética (`pyogrio`, sin geometría cuando no se necesite), Censo por bloques filtrando `ID_ZONA_LOC` de las 231 zonas, CASEN (`read_stata` con columnas seleccionadas), EOD por hoja |
| `src/maa/homologacion.py` | Reglas de recodificación como diccionarios con referencia al diccionario oficial; una función por concepto común, aplicable a encuesta y a Censo |
| `src/maa/censo.py` | Joins persona/hogar/vivienda y variables derivadas |
| `src/maa/calidad.py` | Validadores reutilizables: filas, unicidad de llave, cobertura, cardinalidad, tabla de códigos especiales |
| `scripts/enriquecer_censo.py` | Ejecuta la FASE 2 de punta a punta |
| `tests/` | Pruebas `pytest` de reglas de recodificación y joins sobre datos mínimos |

**2.2 Variables a incorporar** (todas `censal_enlazada` o `derivada`):

- Persona: `P15`, `P15A`, `ESCOLARIDAD`, `P17`, `P18` (solo universo aplicable), `P13` (opcional), `P14` (curso, para depurar nivel).
- Hogar: `TIPO_HOGAR`, `TIPO_OPERATIVO`; derivadas `tamano_hogar` (excluye `P07=16`), conteos por edad, n° de ocupados, atributos de jefatura, `comuna`.
- Vivienda: `P01`, `P02`, `P03A`, `P03B`, `P03C`, `P04`, `CANT_HOG`, `CANT_PER`; `P05` no se prioriza.
- Se conservan los códigos originales y se agregan columnas recodificadas (`*_grp`) e indicadores `*_na` (no aplica) y `*_miss` (missing).

**2.3 Validación de integración** (después de cada join, registrada en tabla):

| Control | Criterio esperado |
|---|---|
| Filas | Personas 721.364; hogares 236.549 (236.156 particulares + 393 colectivos); viviendas 256.016 |
| Unicidad de llave | 0 duplicados por unidad |
| Cobertura | 100% de registros sintéticos con fila censal |
| Cardinalidad | persona→hogar m:1; hogar→vivienda m:1; personas por hogar = tamaño derivado |
| Coherencia | `P07/P08/P09` = `PARENTESCO/SEXO/EDAD`; una sola jefatura por hogar particular; 25.225 viviendas sin hogar quedan marcadas |
| Códigos especiales | Conteo por variable de 98/99 (0/11 en `P01`) y del universo no aplica esperado |

**2.4 Salidas.** `data/processed/poblacion_ampliada/{personas,hogares,viviendas}.parquet`, `data/metadata/procedencia_variables.csv`, `results/tables/calidad/censo_integracion.csv` y un reporte breve `docs/reporte_calidad_censo.md`. **Versionado:** pendiente de decisión del equipo (§ Decisiones de versionado). Por defecto, `data/processed/` se regenera con el script y queda fuera de Git.

### FASE 3 — Datasets de modelado

Tres tablas separadas, construidas con **las mismas funciones de homologación** que se aplican a la población Censo (`censo_features_hogar`, `censo_features_persona`) para garantizar codificación idéntica entre entrenamiento y aplicación.

| Dataset | Unidad / llave | Contenido |
|---|---|---|
| `casen_ingreso.parquet` | Hogar / `folio` | `yautcorh`; `expr`, `varstrat`, `varunit`, `area` (solo para pesos, diseño o filtros); predictores `x_*`; flags de missing; códigos originales para auditoría |
| `eod_licencia.parquet` | Persona / `Folio`+`ordenpersona` | Código original de licencia y target binario base; `FEP*FCTH*FCSE`; `muestra` LAB/FDS; peso reescalado; `Folio` como grupo; predictores `x_*` |
| `eod_vehiculos.parquet` | Hogar / `Folio` | `NumeroVehiculos` original y clase 0/1/2+; `FEH*FCHTH`; `muestra`; peso reescalado; predictores `x_*` |

Controles: una fila por unidad; ninguna columna de peso o diseño entre las `x_*` (aserción automática); conjuntos de categorías iguales entre encuesta y Censo para cada predictor; universo explícito (edad ≥15 donde corresponda).

### FASE 4 — Soporte común y transferibilidad

Pregunta única: **¿el modelo se aplicará sobre perfiles que observó durante el entrenamiento?**

| Comparación | Entrenamiento (ponderado) | Aplicación |
|---|---|---|
| Ingreso | CASEN Biobío y, por separado, Biobío urbano | 236.156 hogares particulares de la población |
| Licencia / vehículos | EOD 6 comunas y EOD 10 comunas | Personas / hogares de la población en las 6 comunas |

Diagnósticos, por predictor homologado:

1. Categorías presentes en aplicación y ausentes o raras (< 30 casos) en entrenamiento, con n° de unidades afectadas.
2. Rango numérico: proporción de la aplicación fuera del intervalo [p0,5; p99,5] de entrenamiento.
3. Diferencia de distribución: distancia de variación total (categóricas) y diferencia estandarizada de medias (numéricas).
4. Diagnóstico multivariado acotado: clasificador encuesta vs Censo con los mismos predictores. La distribución de su probabilidad identifica perfiles de baja superposición; si el AUC es alto, hay extrapolación.

Salidas: `results/tables/soporte/*.csv` y `docs/riesgos_transferencia.md` (tabla de riesgos con variable, evidencia, magnitud y acción: mantener, agrupar o descartar).

### FASE 5 — Split, baselines y CV

1. Crear y **guardar** los splits 80/20 (`data/processed/splits/<target>_test_ids.csv`) con la estrategia de [especificacion_modelos.md](especificacion_modelos.md). No volver a leer el test hasta el modelo final.
2. Arnés común de evaluación (`src/maa/evaluacion.py`): `cross_validate` con `return_train_score=True`, métricas por target, semillas fijas y registro de tiempos.
3. Experimentos mínimos por target (hiperparámetros por defecto, sin Optuna):

| Target | Experimentos |
|---|---|
| Ingreso | Dummy (media, mediana); Ridge en escala original vs `log1p`; RandomForest; XGBoost; con y sin `sample_weight=expr` |
| Licencia (M0, sin ingreso) | Dummy; Logística; RandomForest; XGBoost; CV agrupada por `Folio` vs no agrupada (una vez, para medir optimismo); con y sin peso reescalado |
| Vehículos 0/1/2+ (M0) | Dummy; Logística multinomial; RandomForest; XGBoost; con y sin pesos por clase |

4. Tablas `results/tables/modelos/<target>_cv.csv` con: modelo, variante, métrica principal en train, media y desviación en CV, métricas secundarias y tiempo de ajuste. Se informa explícitamente si un modelo no supera al baseline.
5. Detención para revisión antes de FASE 6–7.

### Decisiones de versionado pendientes

- Si `data/processed/` (población ampliada en parquet, decenas de MB estimados) se versiona en Git o se regenera desde el script.
- Si la copia local `CASEN/` de la raíz se elimina. Sus `.dta` son idénticos por SHA-256 a `data/Casen/`; los libros de códigos difieren en bytes. Ya está excluida de Git.
