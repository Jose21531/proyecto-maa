# Hallazgos para presentación de avance

> **Nota 22/11/2026.** Este documento es el registro de la presentación de avance y se conserva como tal. Desde entonces:
> - Las observaciones docentes, el problema y el usuario están en [problema_y_alcance.md](problema_y_alcance.md); la especificación de modelos en [especificacion_modelos.md](especificacion_modelos.md).
> - Los «236.549 hogares» incluyen 393 viviendas colectivas: los hogares particulares son 236.156.
> - Las cifras EOD ponderadas de abajo combinan las submuestras LAB y FDS, cada una de las cuales expande a la población completa. Las **proporciones** siguen siendo interpretables como promedio de dos estimaciones del mismo universo; los **totales** expandidos no deben sumarse.

**Estado:** auditoría descriptiva completada; sin modelado ni alteración de bases raw. Los tres notebooks regeneran las tablas de `results/tables/eda/` y figuras de `results/figures/eda/`. La matriz detallada está en [homologacion_variables.md](homologacion_variables.md).

Las figuras `casen_ingreso_*` de la primera iteración (`ytoth`) se conservan y regeneran en una sección de archivo del notebook 02; las figuras `casen_yautcorh_*` son las vigentes para el avance.

## 1. Población sintética y Censo

- **721.364 personas y 236.549 hogares ocupados** identificados desde la tabla de personas. `hogares_geo_v1.shp` contiene **256.016 viviendas**, de las cuales 25.225 no tienen hogar/personas; el nombre del archivo no indica su unidad real.
- **Seis comunas:** Concepción, Chiguayante, Penco, San Pedro de la Paz, Talcahuano y Hualpén; **231 zonas censales**. La distribución comunal está en `results/tables/eda/poblacion_cobertura_comunal.csv`.
- Actualmente se conservan en personas: `ID_ZONA_LO`, `NVIV`, `NHOGAR`, `PERSONAN`, parentesco, sexo y edad. En viviendas: zona, manzana/entidad asignada, `NVIV`, conteos por sexo y edades y señales `CASA/DEPTO`.
- El enlace con microdatos censales fue **100%** en personas, hogares y viviendas sintéticas, sin duplicados de llave. Parentesco, sexo y edad coinciden en 721.364/721.364 personas. **Core para incorporación directa:** nivel educacional (`P15`/`P15A`) y años de escolaridad observados (`ESCOLARIDAD`) como atributos distintos, situación laboral (`P17`), tamaño del hogar derivado, tipo de vivienda (`P01`), además de edad, sexo, parentesco y comuna ya disponibles o derivables. **Segunda prioridad:** rama de actividad (`P18`, solo universo pertinente), dormitorios (`P04`), materialidad (`P03A`–`P03C`) y composición/tipo de hogar (`TIPO_HOGAR`). Asistencia (`P13`) es opcional; origen del agua (`P05`) no se prioriza. Códigos especiales deben tratarse por variable.
- Existen puntos para personas/viviendas y `ID_MANZENT` en viviendas. Los 6.608 códigos asignados están en el catastro censal agregado (6.611 manzanas en esas zonas), que tiene supresión `*` y no ubica personas. No hay polígonos censales en `data/Censo/`. **Manzana y puntos son asignaciones sintéticas de Moreno (2021), no direcciones observadas.** La [figura de distribución](../results/figures/eda/poblacion_distribucion_sintetica.png) lleva esta advertencia.

## 2. CASEN 2017 e ingreso

- **216.439 personas y 70.948 hogares** nacionales; **21.532 personas y 7.177 hogares** en Biobío. El análisis de ingreso usa una fila por `folio`, evitando contar un hogar varias veces.
- **Target preliminar:** `yautcorh`, que el libro CASEN llama **ingreso autónomo del hogar corregido**, monto continuo a nivel hogar. La identidad `ytotcorh = yautcorh + ysubh + yaimcorh` se verifica en 70.948 hogares; por ello la variable elegida no suma subsidios monetarios ni alquiler imputado al total corregido. Busca aproximar la generación propia de ingresos. Las reglas exactas de corrección y la periodicidad comparable con EOD aún requieren documentación. Deciles/quintiles son derivados ordinales, no predictores.
- En **7.177 hogares de Biobío**, `yautcorh` tiene **0 missing, 248 ceros y 0 negativos**; mínimo 0, p1 0, p5 33.066, p25 250.000, mediana **450.000**, media **656.047**, p75 787.167, p95 1.812.000, p99 3.491.200, máximo **38.463.668**, desviación estándar **1.041.175** y asimetría **17,09** (sin ponderar). La [distribución original y log1p](../results/figures/eda/casen_yautcorh_distribucion.png) muestra cola derecha; log queda como hipótesis, no decisión.
- Con `expr` (factor regional, constante por hogar), la **mediana ponderada es 500.000**, media **734.945**, p5 **66.679**, p95 **2.085.612**, p99 **4.417.188**, desviación estándar **1.015.886**, asimetría **11,36** y ceros ponderados **2,59%**. Los conteos sin ponderar describen la muestra; las cifras ponderadas estiman los hogares regionales cubiertos. No se calculan intervalos de confianza del diseño muestral.
- La [mediana ponderada por educación de la jefatura](../results/figures/eda/casen_yautcorh_educacion.png) va de **229.726** sin educación a **1.027.541** con superior completa. Spearman sin ponderar con años de escolaridad de jefatura es **0,430** y con tamaño del hogar **0,396**. Son asociaciones descriptivas, no causalidad. Un hogar mayor puede reunir más perceptores: ingreso total del hogar no mide bienestar per cápita. No se usa geografía como feature ni se infiere ingreso por manzana.

## 3. EOD 2015: licencia y vehículos

- **26.328 personas, 8.303 hogares y 47.580 viajes** en LAB+FDS; las llaves de hogar/persona son únicas y las personas enlazan con hogares.
- `TenenciaLicenciaConducir` codifica 1–5 como clases de licencia y 6 como “No”; no se observaron missing o “No aplica” separados. **6.716 Sí / 19.612 No** en todas las edades; muestra **25,51% / 74,49%**, ponderado **26,04% / 73,96%**. Entre ≥18: **6.710/20.711 Sí (32,40% muestra; 32,88% ponderado)**. El gráfico [Sí/No ponderado](../results/figures/eda/eod_licencia_balance.png) usa todas las edades; [edad/sexo](../results/figures/eda/eod_licencia_edad_sexo.png) usa adultos. **Seis personas de 17 años** tienen código 2 (licencia B), documentadas sin excluirlas silenciosamente. La clase Sí es minoritaria; accuracy sola sería engañosa.
- `NumeroVehiculos` es cantidad declarada **por hogar**. En muestra: 0 = **4.695**, 1 = **2.971**, 2 = **557**, 3 = **64**, 4 = **14**, 5 = **2**. Ponderado por `FEH*FCHTH`: **0: 55,70%; 1: 37,11%; 2: 6,41%; 3: 0,64%; 4: 0,12%; 5: 0,01%**. El grupo **exploratorio** 2+ reúne **637 hogares (7,67% muestra; 7,19% ponderado)**. [Distribución original](../results/figures/eda/eod_vehiculos_distribucion.png) y [0/1/2+](../results/figures/eda/eod_vehiculos_agrupado_012plus.png) permiten discutir una futura multiclase desbalanceada; no se fija la agrupación. Cantidad, disponibilidad y propiedad no son equivalentes.
- `DisponibilidadVehiculo` tiene **292 missing** y **28 discordancias observadas** respecto a cantidad. La disponibilidad de ≥1 vehículo aumenta de **19,1%** en hogares de una persona a **70,1%** en hogares de cuatro (muestra).
- La EOD cubre **diez comunas** y registra `Zona_Hogar`: 289 códigos observados, todos presentes en 372 polígonos de `zonificacion.shp`. Ocho hogares de la zona 1263 declaran Concepción, mientras el polígono indica Chiguayante. No hay llave censal equivalente ni concordancia validada. **Comuna** es el cruce territorial defendible por ahora, restringido a las seis comunas sintéticas; usar zona requeriría una superposición documentada y evaluar incertidumbre y diferencia de años. Manzana no es compatible.
- `TramoIngresoHogar` EOD es **ingreso familiar neto mensual**: 1 bajo (aprox. hasta $400.000), 2 medio ($400.001–$1.200.000), 3 alto (desde aprox. $1.200.001). En muestra hay **4.340 / 3.082 / 641** hogares; ponderado **52,99% / 36,32% / 7,44%**. Otros **240 hogares** tienen código 9 (**3,25% ponderado**), sin etiqueta verificada en el diccionario. El diccionario y el Informe 3 difieren en la **inclusividad exacta** de $400.000 y $1.200.001; los componentes de «neto» y cómo se obtuvo el monto tampoco se precisan. Entre tramos válidos, hogares con ≥1 vehículo pasan de **31,58%** ponderado en bajo a **84,68%** en alto; asociación descriptiva. CASEN `yautcorh` es autónomo corregido continuo de 2017, por lo que ambos ingresos **no son equivalentes por definición ni año**.
- En personas EOD de todas las edades con tramo 1/2/3, la proporción ponderada con licencia pasa de **19,95%** (tramo bajo) a **51,33%** (alto). Esta asociación refuerza evaluar ingreso como feature para licencia, con control futuro por edad y otras variables; no demuestra efecto causal.

## 4. Homologación y principales dificultades

- **CASEN–Censo:** sexo, edad y jefatura son cruces relativamente directos; nivel educacional (`educc/e6a` ↔ `P15/P15A`) y años de escolaridad (`esc` ↔ `ESCOLARIDAD`) se mantienen separados. Situación laboral (`activ` ↔ `P17`), rama, tamaño de hogar, dormitorios, tipo/materiales de vivienda y composición requieren igualar concepto, códigos y universo. `v13` (tenencia de vivienda) no aparece directamente en el microdato censal revisado. Componentes y derivados del ingreso quedan fuera de predictores.
- **EOD–Censo:** sexo y edad son los cruces más directos; parentesco, educación, trabajo, tamaño y tipo de vivienda requieren categorías/universos comunes. No hay años de escolaridad ni rama/materialidad/dormitorios EOD directamente verificados. `DireccionComuna` puede normalizarse a códigos; `Zona_Hogar` no equivale a `ID_ZONA_LOC`. Ingreso del hogar es feature candidata para licencia y vehículos **solo** después de homologar definición y año.
- Deben resolverse códigos especiales censales `98/99`, niveles persona/hogar/vivienda, año 2015 frente a 2017, topes de edad y diferencias entre encuesta y censo. La vinculación directa con Censo no implica homologación automática con CASEN/EOD.

### EDA → implicancia metodológica posterior

| Evidencia descriptiva | Implicancia por evaluar |
|---|---|
| `yautcorh` continuo y con fuerte cola derecha | Regresión preliminar; evaluar log y errores en pesos, sin imponer transformación |
| 248 hogares con ingreso cero | Definir tratamiento de cero antes de cualquier log |
| Licencia Sí 26,04% ponderado | Clasificación binaria desbalanceada; Average Precision y F1, accuracy secundaria |
| Vehículos 2+ 7,19% ponderado | Evaluar 0/1/2+ y Macro-F1; vigilar desempeño de la clase escasa |
| EOD 2015 neto por tramos vs CASEN 2017 autónomo continuo | Confirmar compatibilidad conceptual; actualizar umbrales 2015 a pesos 2017 con IPC oficial |
| EOD solo conserva tramos de hogar | La discretización del ingreso imputado perdería resolución y puede desplazar hogares cerca de cortes |
| Predicción determinista para X idénticas | Diseñar imputación estocástica y validar la distribución, no solo error promedio |
| Categorías CASEN/Censo/EOD distintas | Recodificar por definición, universo y período; no por parecido de códigos |

El flujo candidato es CASEN → ingreso continuo imputado → homologación conceptual y monetaria → eventual tramo EOD → licencia y vehículos. Falta una serie IPC oficial apropiada en el repositorio, por lo que **no** se han convertido límites. El ingreso EOD observado como feature durante entrenamiento y el ingreso CASEN imputado durante aplicación podrían tener distribuciones distintas; se deberá probar esa transferencia.

La imputación final de ingreso **no debería ser puramente determinista**: `ŷ=f(X)` repite ingresos para hogares con características equivalentes y puede comprimir la varianza. El diseño futuro será modelo predictivo → distribución condicional → componente estocástico → ingreso imputado → validación distribucional; el algoritmo concreto queda abierto. Antecedentes metodológicos previos reportan para una imputación determinista con Random Forest un ajuste alto en entrenamiento, caída fuerte fuera de muestra y pérdida de variabilidad al transferir ingresos. Son un riesgo a controlar, **no resultados propios**. Se compararán baselines, validación cruzada, selección de variables, regularización, alternativas de modelo y eventualmente Optuna, además de verificar distribuciones.

### Métricas preliminares para consultar

| Target posible | Formulación / objetivo de Optuna propuesto | Evidencia complementaria |
|---|---|---|
| `yautcorh` continuo | Regresión / **RMSE** | MAE y R²; revisar error en escala original si se usa log |
| Licencia Sí/No | Binaria desbalanceada / **Average Precision** | F1, precision, recall, matriz de confusión; accuracy secundaria |
| Vehículos 0/1/2+ si se adopta | Multiclase desbalanceada / **Macro-F1** | F1, precision y recall por clase, matriz de confusión; accuracy secundaria |

Macro-F1 está en bibliografía complementaria del curso, pero no fue desarrollado explícitamente en clases; se plantea como propuesta para el equipo docente. Ninguna métrica se ha usado para entrenar o seleccionar modelos en esta etapa.

### Procesos, validaciones y factores de expansión

| Proceso futuro | Unidad y salida | Validación correspondiente |
|---|---|---|
| Enlace directo Censo–población sintética | Personas, hogares y viviendas con atributos **observados**, sin ML | **Integración:** cobertura, cardinalidad, duplicados, códigos especiales, valores válidos y coherencia entre unidades |
| Modelado CASEN y EOD | Modelos de ingreso (hogar), licencia (persona) y vehículos (hogar) entrenados con targets observados y predictores homologados | **Predictiva:** generalización fuera de entrenamiento con las métricas propuestas arriba |
| Imputación sobre población ampliada | Ingreso y vehículos a hogares; licencia a personas; ingreso precede a los modelos EOD si resulta utilizable | **Distribucional:** estructura de la población enriquecida frente a las fuentes observadas |

La validación distribucional examinará ingreso completo (ceros, centro, percentiles, dispersión, educación y tamaño de hogar), licencia (total, edad, sexo, ingreso y eventualmente comuna) y vehículos (distribución 0/1/2+, hogares con vehículo, ingreso, tamaño y eventualmente comuna). Complementa las métricas predictivas: un modelo puede generalizar razonablemente por registro y producir una población demasiado homogénea.

En el EDA, las **cifras ponderadas** con los factores CASEN/EOD describen la población representada; los **conteos y cifras sin ponderar** describen la muestra observada. Sin ponderación cada registro influye igual; con ponderación influye según cuánta población representa. El factor de expansión **no es predictor**. En modelado se decidirá si usarlo solo en análisis/validación poblacional o también como `sample_weight` durante entrenamiento; dar igual peso a la muestra y ajustar para la población representada son objetivos diferentes, sin una opción automáticamente superior.

## 5. Decisiones que siguen abiertas

1. Detalle de corrección/periodicidad de `yautcorh`; definición operativa de «neto» EOD y código 9; fuente IPC y períodos para actualizar umbrales 2015→2017.
2. Transformación log, ceros y extremos dentro de la regresión de ingreso ya adoptada preliminarmente.
3. Regla técnica de elegibilidad de licencia y categorías finales de vehículos, incluido 0/1/2+.
4. Macro-F1 como objetivo propuesto a confirmar; diseño de evaluación por hogar y uso de pesos solo en análisis/validación o también en entrenamiento.
5. Estrategia exacta de imputación estocástica y validación distribucional; transferencia de ingreso CASEN a EOD sin falsa equivalencia.
6. Variables definitivas y recodificación laboral; uso posterior de comuna/zona EOD, modelos a comparar y calibración.

## 6. Preguntas recomendadas para los profesores

1. Para vehículos 0/1/2+, ¿consideran apropiado **Macro-F1** como función objetivo de Optuna?
2. Para preservar heterogeneidad en el ingreso, ¿qué estrategia recomiendan para incorporar un componente estocástico desde una predicción o distribución condicional?
3. Además de las métricas predictivas individuales, ¿qué validaciones distribucionales priorizarían para evaluar una población sintética enriquecida?

La elegibilidad de licencia, la definición y actualización monetaria del ingreso EOD, la concordancia espacial y el posible `sample_weight` siguen como **tareas técnicas del proyecto**; no son preguntas principales para el equipo docente.

## Selección recomendada de gráficos para las diapositivas

1. [Distribución espacial sintética](../results/figures/eda/poblacion_distribucion_sintetica.png): muestra cobertura y obliga a aclarar que la localización de manzana es asignada por el modelo.
2. [Ingreso `yautcorh`, original y log1p](../results/figures/eda/casen_yautcorh_distribucion.png): evidencia cola derecha, ceros y por qué se estudiará una transformación.
3. [Ingreso según educación de jefatura](../results/figures/eda/casen_yautcorh_educacion.png): motiva homologar nivel educacional y escolaridad con Censo, sin afirmación causal.
4. [Licencia Sí/No ponderada](../results/figures/eda/eod_licencia_balance.png): hace visible el desbalance y justifica métricas centradas en Sí.
5. [Vehículos: original y 0/1/2+](../results/figures/eda/eod_vehiculos_distribucion.png): demuestra la rareza de 2+ y permite discutir el costo de agrupar.

La [licencia por edad/sexo adulto](../results/figures/eda/eod_licencia_edad_sexo.png) queda como apoyo si se discute universo y la [agrupación 0/1/2+ aislada](../results/figures/eda/eod_vehiculos_agrupado_012plus.png) como apoyo para métricas multiclase. El gráfico de ingreso según tamaño es complementario, porque ingreso total del hogar no mide bienestar por integrante.
