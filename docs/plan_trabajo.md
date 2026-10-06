# Plan de trabajo

## Alcance y estado

La auditoría descriptiva de población sintética, Censo 2017, CASEN 2017 y EOD Gran Concepción 2015 está cerrada para preparar la presentación. Los resultados están en [hallazgos_avance.md](hallazgos_avance.md) y [homologacion_variables.md](homologacion_variables.md). La integración, el modelado y la imputación descritos abajo son etapas futuras: aún no se modifican las bases originales ni se entrena un modelo.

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

- Versionar personas y hogares enriquecidos con metadatos y diccionario.
- Construir una herramienta BI para explorar indicadores validados.
- Entregar la población sintética enriquecida y la herramienta BI como productos del proyecto. La población podrá servir de insumo para microsimulación de actividades y movilidad en un trabajo posterior; construir dicha microsimulación queda fuera del alcance actual.

## Decisiones abiertas

Reglas completas de corrección de `yautcorh` y concepto neto EOD; equivalencia temporal/IPC y cortes de tramo; transformación log y tratamiento de ceros; universo de licencia; categorías finales de vehículos; Macro-F1 como objetivo propuesto a validar con docentes; factores de expansión solo en análisis/validación o también como `sample_weight`; predictores definitivos y recodificación laboral; diseño estocástico del ingreso; uso de ubicación EOD por comuna o zona; estrategia de calibración. Se mantienen sin cambio los targets, niveles y métricas preliminares ya documentados.
