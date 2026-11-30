# Especificación de los modelos de Machine Learning

Este documento define, para cada atributo que requiere ML, **qué se modela, con qué datos, con qué predictores y cómo se valida**. Es un diseño: **ningún modelo ha sido entrenado** y ningún predictor queda declarado como definitivo. Un predictor entra al modelo solo si supera la homologación conceptual y el diagnóstico de soporte común de la FASE 4.

Contexto del problema y de la procedencia de variables: [problema_y_alcance.md](problema_y_alcance.md). Detalle de definiciones por fuente: [homologacion_variables.md](homologacion_variables.md).

Última revisión: 22/11/2026.

## 0. Convenciones comunes

### Estado de verificación de cada predictor

| Código | Significado |
|---|---|
| **V** | Definición, universo y categorías **verificados** en diccionarios oficiales como comparables, con una regla de recodificación sin ambigüedad. Falta solo el diagnóstico de soporte común (FASE 4) |
| **H** | **Homologación propuesta** con regla explícita, pero con pérdida de detalle o ambigüedad documentada. Requiere verificación empírica antes de usarse |
| **C** | **Condicional** a una decisión abierta (p. ej., IPC y concepto del ingreso EOD) |
| **D** | **Descartado**: sin equivalente en Censo, deriva del target (leakage), es ubicación no permitida o es un factor de expansión |

Fuentes normativas consultadas: libro de códigos CASEN 2017 (`data/Casen/Libro_de_codigos_Casen_2017.xlsx`), etiquetas oficiales de los microdatos Censo 2017 (`data/Censo/*/etiquetas_*.csv` y «Léame»), hoja `Diccionario` de `BD_EOD_GranConcepcion.xlsx` e Informe 3 EOD.

### Reglas que aplican a los tres modelos

- **Split First:** 80% desarrollo / 20% test, separado **antes** de cualquier ajuste. Semilla fija `RANDOM_STATE = 2026` y los identificadores del test se guardan en disco. El test se usa **una sola vez** con el modelo final.
- **Pipelines:** imputación, codificación (`OneHotEncoder(handle_unknown="ignore")`) y escalado dentro de `Pipeline`/`ColumnTransformer`, ajustados solo en cada fold de entrenamiento. Las recodificaciones de homologación son **reglas deterministas fijadas desde los diccionarios**: no aprenden de los datos y pueden aplicarse antes del split.
- **Orden:** baseline trivial → modelo simple/interpretable → 1–2 modelos no lineales → (recién entonces) Optuna. Optuna optimiza la métrica principal de cada target usando CV sobre el 80%.
- **Factor de expansión:** **nunca es predictor.** Se separan tres usos: (i) descriptivo, ya usado en EDA; (ii) `sample_weight` de entrenamiento, que se evalúa como experimento controlado con el mismo split y los mismos folds (sin peso vs con peso); (iii) métricas ponderadas para leer el desempeño a nivel poblacional, que se reportan junto a las no ponderadas.
- **Sobreajuste:** cada tabla de resultados muestra train, media ± desviación de CV y, al final, test. Si test sale mucho mejor que train, se investiga leakage o un error de partición.
- **Interpretación:** la importancia de variables (permutación, SHAP) describe al modelo, no relaciones causales.
- **Modelos candidatos:** se limitan a los trabajados en el curso (`Dummy*`, regresión lineal/logística, `RandomForest`, `XGBoost`), disponibles en el entorno. Ver justificación en §4.

---

## 1. Ingreso del hogar (CASEN 2017 → hogares Censo)

| Campo | Contenido |
|---|---|
| Target | `yautcorh`: ingreso autónomo del hogar corregido (hoja «Ing Cepal»), continuo ≥ 0, mensual en pesos 2017. 248 ceros en 7.177 hogares de Biobío (2,59% ponderado) |
| Unidad | Hogar: una fila por `folio` |
| Fuente entrenamiento | CASEN 2017, región del Biobío (`region=8`, codificación de 16 regiones, sin Ñuble), **solo `area=1` (urbano): 5.891 hogares**. Decisión del equipo del 22/11/2026, tras el diagnóstico de soporte ([diagnostico_premodelado.md](diagnostico_premodelado.md) #5) |
| Población aplicación | 236.156 hogares particulares de la población sintética (`TIPO_OPERATIVO=1`); se excluyen las 393 unidades colectivas |
| Predictores candidatos | Tabla 1.1 |
| Predictores descartados | Tabla 1.2 |
| Homologación requerida | Jefatura (`pco1=1` ↔ `P07=1`), grupos educacionales `educc` ↔ `P15+P15A`, condición de actividad `activ` ↔ `P17`, tipo de vivienda `v1` ↔ `P01`, dormitorios `v27a` ↔ `P04` (tope 6+), materiales, tamaño de hogar sin servicio doméstico |
| Baseline | `DummyRegressor(strategy="mean")`; también se reporta `median` por la asimetría |
| Modelos candidatos | (a) Regresión lineal con regularización ligera (`Ridge`) sobre predictores codificados, como modelo simple e interpretable; (b) `RandomForestRegressor`; (c) `XGBRegressor` |
| Métrica principal | **RMSE en pesos** (escala original), calculado tras retransformar si se entrena en log |
| Métricas secundarias | MAE y R² en pesos. Si se usa `log1p`: RMSE en escala log (informativa). Al diagnosticar: error por tramo de ingreso y varianza de la predicción frente a la del target observado |
| Split | 80/20 aleatorio **estratificado por bins de `yautcorh`** (p. ej. deciles con un bin propio para ceros), para que test contenga ceros y cola alta |
| CV | `KFold(n_splits=5, shuffle=True)` sobre el 80%. Se evalúa `RepeatedKFold` (5×2) si la desviación entre folds es alta por la cola. No hay agrupamiento intrahogar porque cada fila es un hogar |
| Riesgos de leakage | Componentes y derivados del ingreso (`ytoth`, `ytotcorh`, `ytrabajocorh`, `ysubh`, deciles/quintiles `dau`, `qaut`) se excluyen de X. Los conteos de hogar se derivan de personas del mismo `folio`, sin usar información de otros hogares |
| Peso muestral | `expr` (factor regional, constante por `folio`). Experimento: entrenamiento sin peso vs `sample_weight=expr`; métricas ponderadas y no ponderadas |
| Transformaciones | Candidata: `log1p(yautcorh)` con `TransformedTargetRegressor`; se compara con escala original usando la misma métrica en pesos. La retransformación `expm1` estima una mediana condicional, no la media, por lo que se evaluará una corrección de sesgo (p. ej., *smearing*). Ceros: se conservan; tratamiento final abierto (p. ej., modelo en dos partes cero/positivo como alternativa a evaluar) |
| Riesgos de transferencia | CASEN es representativa a nivel regional, no de las 6 comunas. Biobío incluye áreas rurales y comunas no metropolitanas. Diferencias de categorías (educación, actividad) entre encuesta y Censo. La predicción determinista comprime la dispersión (ver FASE 8) |

### Tabla 1.1 — Predictores candidatos de ingreso

Atributos de jefatura: persona con `pco1=1` (CASEN) y `P07=1` (Censo). Agregados de hogar: calculados sobre los integrantes del mismo hogar.

| Predictor | Nivel | CASEN | Censo | Regla común propuesta | Universo | Estado | Nota |
|---|---|---|---|---|---|---|---|
| Sexo jefatura | Hogar (jefatura) | `sexo` | `P08` | 1 hombre, 2 mujer en ambas | Todos | **V** | Misma codificación |
| Edad jefatura | Hogar (jefatura) | `edad` | `P09` | Años; tope 100 en ambas | Todos | **V** | Censo codifica 100 y más en el extremo |
| Años de escolaridad jefatura | Hogar (jefatura) | `esc` (0–22, edad ≥15) | `ESCOLARIDAD` | Años; códigos especiales Censo → missing | ≥15 años | **V** | Verificar rango y códigos de `ESCOLARIDAD` en FASE 2 |
| Nivel educacional jefatura | Hogar (jefatura) | `educc` (0–6, 99) | `P15` + `P15A` | 7 grupos: sin educación formal / básica inc. / básica comp. / media inc. / media comp. / superior inc. / superior comp. | ≥15 | **V** | (22/11) Verificado: `educc` = `e6a` + `e6b`; la misma regla se reproduce con `P15` + `P15A` (preescolar y especial = sin educación formal; postgrado = superior completa). Alta colinealidad con escolaridad: comparar usar una, la otra o ambas |
| Condición de actividad jefatura | Hogar (jefatura) | `activ` (1 ocupado, 2 desocupado, 3 inactivo) | `P17` | Ocupado = `P17` 1–3; desocupado = 4; inactivo = 5–8 | ≥15 | **H** | `activ` usa criterios de medición de empleo de la encuesta; `P17` es una respuesta única sobre la semana anterior. Comparar distribuciones |
| N° de ocupados del hogar | Hogar | conteo `activ=1` por `folio` | conteo `P17∈{1,2,3}` | Entero | Integrantes ≥15 | **H** | Hipótesis fuerte de poder predictivo (perceptores). Depende de la regla anterior |
| Tamaño del hogar | Hogar | `numper` (excluye servicio doméstico puertas adentro) | conteo por llave de hogar excluyendo `P07=16` | Entero | Hogares particulares | **V** | Misma exclusión del servicio doméstico en ambas fuentes |
| Composición por edad | Hogar | conteos desde `edad` | conteos desde `P09` | N° de menores de 15, de 15–64 y de ≥65 | Todos | **V** | Derivados de edad, misma regla |
| Tipo de hogar | Hogar | derivar desde `pco1` | derivar desde `P07` | Unipersonal / nuclear / extenso o compuesto (a precisar) | Hogares particulares | **H** | **No** usar `tipohogar` (CASEN, 6 clases) ni `TIPO_HOGAR` (Censo, 7 clases) directamente: tipologías distintas (§1.2) |
| Tipo de vivienda | Vivienda | `v1` (1–10) | `P01` (1–11) | Casa (`v1` 1–3 ↔ `P01` 1) / departamento (4–5 ↔ 2) / otro | Viviendas particulares | **H** | Categorías claras; se pierde detalle de casa pareada y ascensor |
| Dormitorios | Vivienda | `v27a` (0–18) | `P04` (0–5, 6 = 6 o más) | Entero con tope 6+ | Viviendas particulares | **H** | Confirmar en el cuestionario que ambas cuentan piezas de uso exclusivo como dormitorio |
| Material de muros | Vivienda | `v2` (1–6, 9) | `P03A` (1–6, 98/99) | Mismas 6 categorías; agrupar las precarias si son escasas | Viviendas particulares | **V** | Categorías prácticamente idénticas |
| Material de piso | Vivienda | `v4` (1–6, 9) | `P03C` (1–5, 98/99) | Revestido (`v4` 1–3 ↔ `P03C` 1) / baldosa cemento (4 ↔ 3) / radier (5 ↔ 2) / tierra (6 ↔ 5) | Viviendas particulares | **H** | `P03C=4` (capa de cemento sobre tierra) no tiene par en CASEN. Prioridad baja |
| Rama de actividad jefatura | Hogar (jefatura ocupada) | `rama4_sub_rev3` y agregados | `P18` (A–U) | Secciones CIIU agregadas | Jefatura ocupada | **H** | Segunda prioridad: solo existe para ocupados; evaluar después del set principal |

### Tabla 1.2 — Descartados para ingreso

| Variable | Motivo |
|---|---|
| `region`, `comuna`, zona, manzana, coordenadas | No se usa geografía como predictor de ingreso: CASEN no es representativa bajo el nivel regional y la manzana es sintética |
| `expr`, `varstrat`, `varunit` | Factor de expansión y variables de diseño: no son features |
| `ytoth`, `ytotcorh`, `ytrabajocorh`, `ysubh`, `yaimcorh`, `dau`, `qaut` | Componentes o derivados del ingreso: leakage |
| `v13` (tenencia de la vivienda) | Sin equivalente en el microdato censal |
| `o15` (categoría ocupacional) | Sin equivalente en Censo 2017 |
| `tipohogar` / `TIPO_HOGAR` como variable directa | Tipologías distintas: CASEN = unipersonal, nuclear mono/biparental, extenso mono/biparental, censal; Censo = unipersonal, nuclear monoparental, nuclear biparental sin/con hijos, compuesto, extenso, sin núcleo. Se reemplaza por una tipología derivada de parentesco |

---

## 2. Licencia de conducir (EOD 2015 → personas Censo)

| Campo | Contenido |
|---|---|
| Target | **Licencia que habilita a conducir automóvil** (decisión del equipo, 22/11/2026): `TenenciaLicenciaConducir` ∈ {1 profesional A, 2 clase B} = Sí; el resto = No. Códigos observados: 1 = 732; 2 = 5.874; 3 motos C = 47; 4 D/E = 42; 5 FF.AA. = 21; 6 No = 19.612. Frente a «cualquier licencia» la diferencia es de ~0,5 puntos |
| Unidad | Persona |
| Fuente entrenamiento | EOD 2015, hojas `PERS_LAB` (21.899) + `PERS_FDS` (4.429): 26.328 personas en 8.303 hogares de 10 comunas. LAB y FDS son **muestras disjuntas** de hogares |
| Población aplicación | Personas de **≥17 años** de hogares particulares de la población sintética (decisión del equipo; en Chile la clase B puede obtenerse desde los 17 con autorización). Menores de 17 → «No» por regla. Entrenamiento con las **10 comunas EOD** y comuna como predictor (21.067 personas ≥17) |
| Predictores candidatos | Tabla 2.1 |
| Predictores descartados | Tabla 2.2 |
| Homologación requerida | Parentesco (7 ↔ 19 categorías), nivel educacional EOD (8) ↔ `P15+P15A`, indicadores binarios de actividad EOD ↔ `P17`, tipo de vivienda, tamaño del hogar, comuna nombre → código |
| Baseline | `DummyClassifier(strategy="prior")` (AP = prevalencia) y `strategy="stratified"` |
| Modelos candidatos | (a) `LogisticRegression` (interpretable; `class_weight` None vs `"balanced"`); (b) `RandomForestClassifier`; (c) `XGBClassifier` (`scale_pos_weight` a evaluar) |
| Métrica principal | **Average Precision** (clase Sí) |
| Métricas secundarias | F1, precision, recall y matriz de confusión con umbral elegido en CV dentro del 80%; accuracy secundaria. Para la futura imputación: calibración de probabilidades (curva de calibración / Brier) como diagnóstico complementario, propuesta del equipo |
| Split | 80/20 **agrupado por hogar (`Folio`)** y estratificado por la clase (`StratifiedGroupKFold` usado como partidor), para que ningún hogar quede en train y test a la vez |
| CV | `StratifiedGroupKFold(n_splits=5)` por `Folio` sobre el 80%. Para cuantificar el efecto del agrupamiento se compara una vez contra `StratifiedKFold` no agrupado y se documenta la diferencia. La decisión se basa en esa evidencia |
| Riesgos de leakage | Integrantes del mismo hogar comparten tamaño, vivienda, comuna, ingreso y vehículos. Las variables de viajes y uso de modos (`FreqPrivado`, `RealizoViaje`, modos) dependen de la licencia y no existen en Censo. `NumeroVehiculos` es otro target imputado: no entra inicialmente |
| Peso muestral | `FEP*FCTH*FCSE` (persona). **LAB y FDS expanden cada una a la población completa** (pesos de hogar: ~296.517 LAB y ~283.326 FDS). Si se usan como `sample_weight`, hay que reescalar cada submuestra (p. ej., a la mitad de su total) o usar solo LAB. Experimento controlado sin peso vs con peso |
| Transformaciones | Edad numérica (además de tramos, si la relación no lineal lo requiere, en el modelo lineal); OHE de categorías; indicadores de missing |
| Riesgos de transferencia | 2015 → 2017: el perfil edad–licencia se supone estable. Hay 10 comunas en EOD y 6 en la población. Incluye área rural EOD vs zonas urbanas. Ingreso observado en EOD vs ingreso imputado en aplicación (si se usa). Universo de edad |

### Tabla 2.1 — Predictores candidatos de licencia

| Predictor | Nivel | EOD | Censo | Regla común propuesta | Universo | Estado | Nota |
|---|---|---|---|---|---|---|---|
| Edad | Persona | `Edad` | `P09` | Años | Universo por definir | **V** | Diferencia de 2 años de referencia (cohortes) |
| Sexo | Persona | `Sexo` (1 M, 2 F) | `P08` (1 H, 2 M) | Mismo código | Todos | **V** | — |
| Parentesco | Persona | `Parentesco` (1–7) | `P07` (1–16) | Jefatura (1↔1) / cónyuge-pareja (2↔2–4) / hijo (3↔5–6) / otro familiar (4↔7–14) / no familiar y servicio doméstico (5–7↔15–16) | Hogares particulares | **H** | EOD «pensionista» se agrupa con no familiar |
| Nivel educacional | Persona | `EscolaridadNivel` (1–8) | `P15` + `P15A` | Ninguno-preescolar-especial / básica / media (C-H y TP) / técnica superior / universitaria incompleta / universitaria completa | ≥ edad escolar | **H** | (22/11) EOD «4. Técnico-profesional» se interpreta como técnico superior: asignar la media TP del Censo (`P15` 8, 10) a «media» reduce la distancia EOD–Censo de 0,154 a 0,060 ([diagnostico_premodelado.md](diagnostico_premodelado.md) #2) |
| Situación laboral | Persona | `ActividadTrabaja`, `ActividadCesante`, `ActividadBuscaTrabajo1Vez`, `ActividadEstudia`, `ActividadDuenaCasa`, `ActividadJubilado`, `ActividadOtro` (binarias) | `P17` | Ocupado (`P17` 1–3) / busca empleo (4) / estudia (5) / quehaceres (6) / jubilado (7) / otra (8). Precedencia EOD según el orden de `P17`: trabaja > cesante o busca > estudia > quehaceres > jubilado > otro | ≥15 | **H** | `P17` admite una sola respuesta y EOD admite varias: la regla de precedencia es una hipótesis a comparar empíricamente |
| Tamaño del hogar | Hogar | `TamanoFamiliar` / conteo de personas por `Folio` | conteo por llave de hogar | Entero | Hogares particulares | **H** | Verificar que `TamanoFamiliar` coincida con el conteo de `PERS_*` |
| Composición por edad | Hogar | conteos desde `Edad` | conteos desde `P09` | N° menores de 18, 18–64, ≥65 | Todos | **V** | — |
| N° de ocupados del hogar | Hogar | conteo de ocupados | conteo `P17∈{1,2,3}` | Entero | ≥15 | **H** | Depende de la regla de situación laboral |
| Tipo de vivienda | Hogar/vivienda | `TipoVivienda` (1 casa, 2 casa en condominio, 3 depto, 4 otro) | `P01` | Casa (1–2 ↔ 1) / depto (3 ↔ 2) / otro | Viviendas particulares | **H** | — |
| Comuna | Hogar | `DireccionComuna` (nombre) | `COMUNA` (código) | Nombre → código oficial; 6 comunas en aplicación | Hogares | **V** | Decidir si se entrena con 10 comunas (más datos) o solo con 6 |
| Tramo de ingreso del hogar | Hogar | `TramoIngresoHogar` (1–3; 9 sin etiqueta) | Derivado del ingreso imputado | Tramo con umbrales 2015 actualizados por IPC oficial | Hogares | **C** | Ver §5: solo si la compatibilidad conceptual y monetaria es defendible |

### Tabla 2.2 — Descartados para licencia

| Variable | Motivo |
|---|---|
| Años de escolaridad | EOD no tiene años directos. Derivarlos de `EscolaridadNivel`/`EscolaridadCurso` no está validado |
| `Zona_Hogar`, `Sector_Hogar`, manzana | Sin concordancia validada con zonas censales. La manzana es sintética |
| `ActividadEconomica`, `OcupacionPrincipal` | Existen en EOD (8 y 9 categorías) pero son demasiado gruesas o sin par directo en `P18`. Pospuestas, no prioritarias |
| `NumeroVehiculos`, `DisponibilidadVehiculo`, `TramoVehiculo` | Otro target / circularidad entre imputaciones |
| Variables de viajes y frecuencias de modo | Consecuencia de la licencia y no existen en Censo |
| `TenenciaTNE`, `TenenciaTarjetaAdultoMayor`, `SituacionVivienda`, ingresos personales | Sin equivalente en Censo |
| `FEP`, `FCTH`, `FCSE`, `FEP*FCTH*FCSE` | Factores de expansión |

---

## 3. Número de vehículos del hogar (EOD 2015 → hogares Censo)

| Campo | Contenido |
|---|---|
| Target | `NumeroVehiculos` (0–5, por hogar). Formulación candidata: **0 / 1 / 2+**, con 7,19% ponderado en 2+. Alternativas a documentar: binaria ≥1 o conteo. La variable original se conserva |
| Unidad | Hogar: una fila por `Folio` |
| Fuente entrenamiento | EOD 2015 `HOGAR_LAB` (6.924) + `HOGAR_FDS` (1.379) = 8.303 hogares disjuntos, 10 comunas |
| Población aplicación | 236.156 hogares particulares de la población sintética |
| Predictores candidatos | Tabla 3.1 |
| Predictores descartados | Tabla 3.2 |
| Homologación requerida | Igual que licencia para jefatura, tamaño, vivienda y comuna; agregados de personas del hogar |
| Baseline | `DummyClassifier(strategy="most_frequent")` y `"stratified"` |
| Modelos candidatos | (a) `LogisticRegression` multinomial (interpretable); (b) `RandomForestClassifier`; (c) `XGBClassifier` multiclase. `class_weight` / pesos por clase a evaluar por el desbalance de 2+ |
| Métrica principal | **Macro-F1**: propuesta. No fue desarrollada en clases; se justifica porque pondera por igual la clase minoritaria 2+ y queda como consulta docente |
| Métricas secundarias | Precision, recall y F1 por clase; matriz de confusión; accuracy secundaria. Como el target es ordinal, se revisa además la proporción de errores entre clases no adyacentes (0↔2+) |
| Split | 80/20 estratificado por clase 0/1/2+. No requiere agrupamiento: una fila por hogar |
| CV | `StratifiedKFold(n_splits=5, shuffle=True)` sobre el 80%. Con solo ~510 hogares 2+ en desarrollo, se vigila la desviación de F1 de esa clase entre folds |
| Riesgos de leakage | `TramoVehiculo` y `DisponibilidadVehiculo` derivan del target. Licencias del hogar = otro target |
| Peso muestral | `FEH*FCHTH` (hogar). Mismo problema LAB/FDS que en licencia: cada submuestra expande a la población completa. Experimento sin peso vs con peso reescalado |
| Transformaciones | Agrupación 0/1/2+ (regla determinista); OHE; conteos de hogar |
| Riesgos de transferencia | Motorización 2015 vs 2017 (el parque crece). 10 vs 6 comunas. Baja frecuencia de 2+. Ingreso observado vs imputado si se usa |

### Tabla 3.1 — Predictores candidatos de vehículos

| Predictor | Nivel | EOD | Censo | Regla común propuesta | Estado | Nota |
|---|---|---|---|---|---|---|
| Tamaño del hogar | Hogar | `TamanoFamiliar` / conteo `PERS_*` | conteo por llave | Entero | **H** | Igual que en licencia |
| Composición por edad | Hogar | conteos desde `Edad` | conteos desde `P09` | N° menores de 18, 18–64, ≥65 | **V** | Los adultos pueden conducir y los menores no |
| Sexo y edad de la jefatura | Hogar | `Sexo`, `Edad` con `Parentesco=1` | `P08`, `P09` con `P07=1` | Mismos códigos | **V** | — |
| Nivel educacional de la jefatura | Hogar | `EscolaridadNivel` | `P15`+`P15A` | Grupos de la Tabla 2.1 | **H** | Misma ambigüedad «técnico-profesional» |
| Máximo nivel educacional del hogar | Hogar | máximo sobre integrantes | máximo sobre integrantes | Grupos ordinales | **H** | Alternativa a la jefatura |
| N° de ocupados del hogar | Hogar | conteo de ocupados | conteo `P17∈{1,2,3}` | Entero | **H** | Regla de precedencia de actividad |
| Tipo de vivienda | Vivienda | `TipoVivienda` | `P01` | Casa / depto / otro | **H** | — |
| Comuna | Hogar | `DireccionComuna` | `COMUNA` | Código oficial | **V** | Entrenamiento con 10 vs 6 comunas a decidir |
| N° de estudiantes | Hogar | `NumeroEstudiantes` | conteo de `P13=1` (asiste) | Entero | **H** | Opcional; verificar definición de estudiante en EOD |
| Tramo de ingreso del hogar | Hogar | `TramoIngresoHogar` | Derivado del ingreso imputado | Tramo homologado | **C** | Ver §5 |

### Tabla 3.2 — Descartados para vehículos

| Variable | Motivo |
|---|---|
| `TramoVehiculo`, `DisponibilidadVehiculo` | Derivados del target o casi equivalentes |
| Licencias en el hogar | Otro target imputado (circularidad) |
| `SituacionVivienda`, `Dividendo`, `Arriendo`, `CuentasInternet`, `VisionBicicleta`, `IntegranteCapRed` | Sin equivalente en Censo |
| Dormitorios, materialidad | No existen en EOD |
| `Zona_Hogar`, `Sector_Hogar`, manzana | Sin concordancia validada / sintética |
| `FEH`, `FCHTH`, `FEH*FCHTH` | Factores de expansión |

---

## 4. Por qué estos modelos

| Modelo | Por qué se incluye |
|---|---|
| `DummyRegressor` / `DummyClassifier` | Referencia mínima: cualquier modelo útil debe superarlo. En AP, el dummy fija el piso en la prevalencia |
| `Ridge` / `LogisticRegression` | Modelo simple e interpretable trabajado en el curso. Si un modelo no lineal no lo supera claramente, se prefiere este |
| `RandomForestClassifier/Regressor` | No lineal, captura interacciones (p. ej., edad × situación laboral) con poco preprocesamiento. Trabajado en el curso. Tiende a sobreajustar en train: obliga a vigilar la brecha train–CV |
| `XGBRegressor/Classifier` | Boosting trabajado en el curso; suele rendir bien en datos tabulares y luego se ajusta con Optuna |

No se incluyen más familias: con 7.177 hogares (CASEN Biobío) y 8.303 hogares / 26.328 personas (EOD), el cuello de botella son la homologación y la transferencia, no la capacidad del modelo. LightGBM y CatBoost no están instalados ni fueron vistos en el curso.

## 5. Dependencia ingreso → modelos EOD

Flujo previsto: Censo → población ampliada → modelo CASEN → ingreso imputado por hogar → (si es defendible) tramo EOD homologado → predictor de licencia y vehículos.

| Problema | Estado | Requisito antes de usar el tramo |
|---|---|---|
| A. Compatibilidad conceptual | EOD mide ingreso familiar **neto** mensual por tramos; CASEN `yautcorh` es autónomo **corregido**. No demostrada | Documentar componentes del ingreso EOD (Informe 3 / metodología) y decidir si la diferencia es tolerable. Si no, no usar |
| B. Compatibilidad temporal/monetaria | Umbrales nominales 2015 (400.000 y 1.200.000; inclusividad difiere entre diccionario e Informe 3) | Serie IPC oficial (INE) con fuentes y períodos explícitos para llevar umbrales al período de referencia de CASEN 2017. **No se inventa un factor** |
| C. Desfase de entrenamiento y aplicación | Entrenamiento con tramo observado EOD; aplicación con tramo derivado de un ingreso imputado | Diagnóstico de soporte común del tramo derivado vs observado. Sensibilidad usando varias realizaciones del ingreso si existe imputación estocástica |

**Diseño experimental:** para licencia y vehículos se entrenan siempre dos variantes, **M0 sin ingreso** y **M1 con tramo homologado**. Si M1 no mejora de forma consistente en CV, o si A/B no se resuelven, se adopta M0. El código 9 de `TramoIngresoHogar` (240 hogares, sin etiqueta) se trata como missing con indicador.

## 6. Decisiones abiertas vinculadas a esta especificación

| Decisión | Cómo se cerrará |
|---|---|
| `log1p` para ingreso y tratamiento de ceros | Experimento en CV con métrica en pesos (FASE 5) |
| ~~Universo CASEN: Biobío completo vs urbano~~ | **Cerrada 22/11:** Biobío urbano |
| `sample_weight` (CASEN `expr`; EOD reescalado LAB/FDS) | Experimento controlado (FASE 5) |
| ~~Definición del target de licencia y universo de edad~~ | **Cerrada 22/11:** habilita automóvil (A o B), ≥17 años |
| 0/1/2+ y Macro-F1 para vehículos | Consulta docente + desempeño por clase |
| Split agrupado por hogar en licencia | Comparación agrupado vs no agrupado (FASE 5) |
| Regla de precedencia de actividad EOD y grupos educacionales | Comparación de distribuciones (FASE 4) |
| ~~Entrenar EOD con 10 o 6 comunas~~ | **Cerrada 22/11:** 10 comunas con comuna como predictor |
| Uso del ingreso imputado en EOD | §5 |
| Predictores definitivos | Soporte común + ablación en CV; nunca sobre test |
