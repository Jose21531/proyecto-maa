# Trabajo final · Cautividad del transporte público en el Gran Concepción

**Integrantes:** Rayen Muñoz y José Luis Erices · Machine Learning y Business Intelligence 2026-1, Universidad de Concepción.

Este directorio contiene el flujo completo del trabajo final: desde los microdatos crudos hasta el visor Streamlit. Las etapas son cuatro notebooks secuenciales y una aplicación, y cada notebook lee solo lo que produjo el anterior.

## 1. Problema, usuarios y solución

**Necesidad.** Los planificadores de transporte público (SECTRA, Gobierno Regional del Biobío, Seremi/MTT) necesitan saber **dónde viven los hogares que dependen del transporte colectivo**, para priorizar recorridos, frecuencias o infraestructura. Ese dato no existe a escala fina:

* el **Censo 2017** cubre a toda la población, pero no pregunta ingreso, vehículos ni licencia de conducir;
* la **CASEN 2017** mide ingreso, pero no es representativa bajo el nivel comunal;
* la **EOD Gran Concepción 2015** mide vehículos y licencias, pero es una muestra de ~6 mil hogares en estas comunas.

**Pregunta.** ¿Dónde se concentran, a nivel de zona censal, los hogares **cautivos del transporte público** (ingreso bajo, sin automóvil y sin adultos con licencia), y con qué grado de certeza?

**Solución.** Se enriquece la población censal (los registros reales del Censo 2017 de las zonas urbanas de 6 comunas, tal como los ordena la población sintética de Moreno, 2021) con tres atributos aprendidos de las encuestas. La imputación es **estocástica y encadenada**: se generan 30 poblaciones Monte Carlo, se validan contra los intervalos de confianza de las encuestas y se elige la mejor. El resultado se explora en un visor territorial.

| Usuario | Uso | Pestaña del visor |
|---|---|---|
| Planificador de transporte (SECTRA, GORE, Seremi/MTT) | Priorizar territorios con más hogares cautivos | Mapa y priorización |
| Analista o investigador de movilidad | Usar la población enriquecida como insumo de modelos (p. ej. microsimulación) | Descarga de indicadores; `resultados/poblacion_enriquecida/` |
| Equipo técnico / evaluador | Revisar la calidad de la imputación | Técnica · Monte Carlo y validación |

## 2. Arquitectura BI/BA

```mermaid
flowchart LR
    subgraph Fuentes
        C["Censo 2017<br/>personas, hogares, viviendas"]
        S["Población de Moreno (2021)<br/>llaves de 721 mil personas"]
        CA["CASEN 2017<br/>ingreso del hogar"]
        E["EOD 2015<br/>vehículos y licencias"]
        G["Cartografía INE<br/>manzanas Censo 2017"]
    end
    subgraph "01 · ETL y homologación"
        H["Filtro urbano 6 comunas<br/>reglas comunes de predictores<br/>puente IPC 2015→2017"]
        L["Localización aleatoria<br/>vivienda → manzana INE"]
    end
    subgraph "02 · Modelos (5-fold CV)"
        M["Dummy · Cubo empírico · KDE · XGBoost+Optuna<br/>× ingreso, vehículos, licencia hogar, licencia persona"]
    end
    subgraph "03 · Monte Carlo"
        MC["30 realizaciones encadenadas<br/>A ingreso → B vehículos → C1 licencia hogar → C2 licencia persona"]
    end
    subgraph "04 · Validación"
        V["IC de diseño complejo (samplics)<br/>admisibilidad · RMSE cruzado · batería 1D/2D/3D"]
    end
    P[("Población enriquecida k*<br/>+ indicadores territoriales")]
    APP["app_visor.py<br/>Streamlit"]
    S --> H; C --> H; CA --> H; E --> H; G --> L; C --> L
    H --> M --> MC --> V --> P --> APP
    L --> P
```

## 3. Cómo ejecutar

Requisitos: Python 3.14 y las dependencias de `requirements.txt` en el entorno `.venv` del repositorio. Si faltan los archivos grandes tras clonar, primero se reconstruyen con `python data/restore_large_files.py`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Ejecutar los notebooks en orden (desde la raíz del repo; también pueden abrirse y correrse en Jupyter/VS Code):

```powershell
.\.venv\Scripts\jupyter.exe execute --inplace Final\01_etl_homologacion.ipynb Final\02_modelos_5cv.ipynb Final\03_montecarlo_encadenado.ipynb Final\04_validacion_ic_cruces.ipynb
```

Abrir el visor:

```powershell
.\.venv\Scripts\streamlit.exe run Final\app_visor.py
```

El visor solo necesita `Final/resultados/visor/`, que está versionado; puede abrirse sin volver a correr el pipeline.

| Carpeta | Contenido | ¿Versionada? |
|---|---|---|
| `Final/*.ipynb`, `app_visor.py` | Código del flujo | Sí |
| `Final/datos/` | Tablas intermedias (parquet) y realizaciones Monte Carlo | No (regenerable) |
| `Final/modelos/` | Modelos ganadores entrenados (joblib) | No (regenerable) |
| `Final/resultados/tablas`, `figuras` | Resultados de cada etapa | Sí |
| `Final/resultados/poblacion_enriquecida/` | Producto: hogares y personas con atributos imputados (k*) y procedencia de cada variable | Sí |
| `Final/resultados/visor/` | Insumos livianos del visor | Sí |
| `data/Censo/cartografia_ine/manzanas_gran_concepcion.gpkg` | Recorte de la cartografía oficial de manzanas del INE | Sí |

## 4. Etapas y decisiones metodológicas

### Etapa 01 · ETL, filtrado y homologación (`01_etl_homologacion.ipynb`)

| Decisión | Justificación |
|---|---|
| Universo: zonas urbanas (`AREA=1`) de Concepción, Talcahuano, Hualpén, San Pedro de la Paz, Chiguayante y Penco; solo hogares particulares | Evita mezclar dinámicas rurales o interurbanas. CASEN y EOD encuestan hogares particulares |
| La población de Moreno se usa solo como lista de llaves | Sus personas son registros reales del Censo (enlace y coincidencia del 100%, verificados); los atributos se recuperan de los microdatos censales |
| Predictores de hogar: tamaño, tipo de vivienda, n.º de ocupados, educación máxima, tramo de edad y sexo de la jefatura. De persona: tramo de edad, sexo, educación, actividad y parentesco (más el tramo de ingreso y los vehículos del hogar en los modelos de licencia) | Variables que existen con definición comparable en Censo, CASEN y EOD. **Una sola función** las construye para las tres fuentes |
| Educación común en 5 niveles; la media técnico-profesional va con la media | La EOD no distingue si el nivel técnico está completo; agrupar así reduce la distancia EOD–Censo (0,154 → 0,060, diagnóstico del 22/11) |
| La manzana y las coordenadas no son predictores | Son sintéticas: usarlas agregaría ruido sintético sobre sintético |
| Puente IPC: umbrales EOD 2015 (400 mil y 1,2 millones) × 1,068 → 427.200 y 1.281.600 pesos de 2017, aplicados a `yautcorh` de CASEN | El target de ingreso queda en las mismas categorías que el tramo EOD con que se entrenan vehículos y licencia |
| Licencia = habilita a conducir automóvil (clase A profesional o B); universo ≥ 18 años | Es la licencia relevante para la decisión auto vs. transporte público |
| Localización para el visor: manzana INE sorteada dentro de la zona (∝ viviendas censadas) y punto uniforme en ella; los hogares de una vivienda comparten punto | No depende de la asignación del MILP de Moreno y usa solo información oficial del Censo |

### Etapa 02 · Modelos con 5-fold CV (`02_modelos_5cv.ipynb`)

| Decisión | Justificación |
|---|---|
| Misma familia de 4 modelos para los 4 targets (ingreso, vehículos y licencia en dos etapas): Dummy (prior), cubo empírico, KDE generativo y XGBoost + Optuna | Coherencia: se comparan contra un piso sin información, un modelo discreto clásico, su versión suavizada y el ensamble de referencia en datos tabulares |
| 5-fold CV sobre el 100% de cada encuesta, sin test set | En imputación el target no se observa en la población; la validación real es la del notebook 04 (indicación docente, 26/11) |
| Folds agrupados por hogar en licencia | Las personas de un mismo hogar no pueden quedar en entrenamiento y validación a la vez |
| KDE con θ elegido por log-loss de CV | Con categorías *one-hot*, θ → 0 equivale al cubo empírico y θ → ∞ al baseline: θ regula cuánto se suaviza el cubo |
| Optuna (TPE, 60 ensayos) con la métrica principal y control de bordes del espacio | Recomendación docente: un óptimo en el borde indica un rango de búsqueda estrecho |
| Métrica principal: log-loss (ingreso), F1-macro (vehículos) y Average Precision (licencia en el hogar y por persona) | Ingreso: calidad de las probabilidades que se sortean. Vehículos: castiga ignorar la clase 2+. Licencia: clase minoritaria (~35%) |
| Sin re-balanceo de clases; F1 con regla de decisión balanceada `argmax p/π`; umbral de licencia con `TunedThresholdClassifierCV` | El Monte Carlo sortea desde `predict_proba`: re-balancear inflaría vehículos 2+ y licencias en la población |
| El ganador de cada target se elige por CV y se guarda para el Monte Carlo | La elección queda trazada en los datos y no fijada de antemano |

### Etapa 03 · Monte Carlo encadenado (`03_montecarlo_encadenado.ipynb`)

| Decisión | Justificación |
|---|---|
| 30 realizaciones con semilla `k` | Imputación estocástica (no `argmax`) y reproducible; cada realización es una réplica independiente |
| Cadena A → B → C1 → C2: la licencia se condiciona al tramo (A) **y a los vehículos sorteados (B)** | Vehículos y licencia dependen del ingreso sorteado, y la licencia depende de si el hogar tiene auto |
| Licencia en dos etapas: **C1** (hogar) sortea si hay algún adulto con licencia; **C2** (persona, entrenado con todos los adultos) sortea quiénes, solo en hogares con C1 = sí, repitiendo el sorteo hasta que haya al menos uno (muestreo por rechazo). Es un modelo *hurdle* | Un modelo solo por persona sortea a los adultos de un hogar como independientes y reparte mal las licencias: en la población dejaba 13% de los hogares con auto sin licencia (EOD: 6,8%) y la tasa total quedaba 0,5 pp sobre el IC de la EOD. Entrenar C2 solo con hogares con licencia y además truncar condicionaba dos veces: en la EOD predecía 6,8% más licencias, mientras que el *hurdle* reproduce el total (+0,4%) |
| Sin regla D de corrección (decisión del 27/11) | La regla determinista de la metodología original («si hay auto, alguien debe tener licencia») forzaba licencias en ~15% de los hogares e inflaba la tasa en ~6 pp. La coherencia auto–licencia se valida en el cruce *Vehículos × Licencia en el hogar* |
| Verificación: probabilidades válidas, reproducibilidad, ley de los grandes números y % de hogares con auto y sin licencia | Distingue *verificación* (el código hace lo que se diseñó) de *validación* (se parece a la realidad) |
| IC t-Student entre réplicas y número de réplicas necesario `R*` | Dimensiona el error Monte Carlo de cada indicador, como en el análisis de réplicas de simulación |

### Etapa 04 · Validación multinivel (`04_validacion_ic_cruces.ipynb`)

| Decisión | Justificación |
|---|---|
| IC 95% con diseño complejo (`samplics`, linealización de Taylor). CASEN: `varstrat`, `varunit`, `expc`. EOD: estrato comunal, conglomerado hogar, factor compuesto LAB/FDS | Los IC de encuestas complejas no se calculan como si la muestra fuera aleatoria simple (indicación docente) |
| Admisible = los marginales 1D (ingreso, vehículos, licencia) caen en el IC. Si ninguna realización es admisible, se prioriza el máximo de celdas 1D dentro del IC y luego el RMSE cruzado | Filtro mínimo de calidad agregada, con una regla explícita de respaldo para que la selección no quede indefinida |
| k* = mínimo RMSE cruzado sobre Comuna × Ingreso e Ingreso × Vehículos | Los cruces son lo más importante: una buena marginal puede esconder una mala relación entre variables |
| Batería 1D / 2D / 3D con cobertura del IC y RMSE (incluye *Vehículos × Licencia en el hogar*, agregada al eliminar la regla D) | Verifica la segregación territorial, la prima educativa, la brecha de género, la curva de motorización, la coherencia auto–licencia y sus interacciones |
| Índice de cautividad por zona, distrito y manzana, con rango entre las 30 realizaciones | El visor muestra la estimación y también su incertidumbre |

## 5. Resultados principales

Cifras de la corrida final (Optuna con 60 ensayos; semillas `k = 1…30`). Las tablas completas están en `Final/resultados/tablas/`.

**5.1 Modelos (5-fold CV sobre el 100% de cada encuesta).** XGBoost + Optuna gana en los cuatro targets y supera al baseline en 5/5 folds. El KDE generativo (θ* = 0,5 en todos los targets) es el segundo mejor y casi empata en licencia de hogar.

| Target (fuente, n) | Métrica | Dummy | Cubo | KDE | XGBoost | Folds ganados vs KDE |
|---|---|---|---|---|---|---|
| Ingreso (CASEN, 2.920) | log_loss ↓ | 1,011 | 0,857 | 0,754 | **0,707** | 5/5 |
| Vehículos (EOD, 5.893) | F1 macro ↑ | 0,228 | 0,453 | 0,484 | **0,513** | 5/5 |
| Licencia hogar · C1 (EOD, 5.892) | AP ↑ | 0,580 | 0,855 | 0,931 | **0,935** | 4/5 |
| Licencia persona · C2 (EOD, 14.957) | AP ↑ | 0,348 | 0,751 | 0,808 | **0,818** | 5/5 |

Ningún hiperparámetro quedó en el borde del espacio, salvo `colsample_bytree = 0,40` en ingreso. Ese límite es razonable: con 6 predictores equivale a usar 2–3 variables por árbol. El cubo empírico deja entre 10% y 26% de celdas sin muestra en validación, lo que explica su peor desempeño.

**5.2 Monte Carlo (30 realizaciones).** El análisis de réplicas (IC t-Student) muestra que bastan R ≤ 9 realizaciones para estimar cada proporción con un error de ±0,1 pp; las 30 usadas sobran. La variabilidad entre realizaciones es baja (S ≈ 0,06–0,12 pp).

**5.3 Validación con IC de las encuestas (k\* = 20).**

| Marginal 1D | Encuesta (IC 95%) | Sintética k\* | ¿En IC? |
|---|---|---|---|
| Ingreso bajo / medio / alto | 39,8 [35,5–44,4] / 44,0 [41,1–47,0] / 16,2 [12,2–21,1] | 37,5 / 45,0 / 17,5 | Sí |
| Hogares con 0 / 1 / 2+ autos | 52,6 [51,2–54,1] / 38,7 [37,3–40,2] / 8,7 [7,9–9,5] | 51,6 / 39,0 / 9,4 | Sí |
| Adultos con licencia | 35,1 [34,0–36,1] | 36,8 | **No (+0,7 pp)** |

Ninguna de las 30 realizaciones cumple los 7 IC 1D: todas fallan solo en licencia, que queda entre 36,8% y 37,1%. Se aplicó la regla de respaldo: k\* = 20 tiene 6/7 celdas dentro del IC y el menor RMSE cruzado (4,64 pp).

| Batería k\* | Celdas | Cobertura IC | RMSE (pp) |
|---|---|---|---|
| Comuna × Ingreso | 18 | 89% | 5,1 |
| Educación jefatura × Ingreso | 15 | 73% | 4,3 |
| Ingreso × Vehículos | 9 | 33% | 4,2 |
| Sexo × Licencia | 2 | 50% | 2,7 |
| Vehículos × Licencia en el hogar | 3 | 0% | 2,1 |
| Tamaño × Ocupados × Ingreso | 63 | 94% | 12,7* |
| Sexo × Edad × Licencia | 14 | 64% | 3,2 |
| Comuna × Ingreso × Vehículos | 54 | 69% | 6,6 |

\* El RMSE se infla por celdas con muy poca muestra en la encuesta (error máximo de 68 pp en una celda casi vacía); la cobertura del IC es alta.

**Lectura.** La segregación territorial del ingreso (Comuna × Ingreso) y la composición del hogar se reproducen bien. La curva de motorización por ingreso (Ingreso × Vehículos) es más plana que en la EOD, y la licencia queda +0,7 pp sobre el IC. Ambos efectos tienen el mismo origen: la población hereda la distribución de ingreso de la CASEN 2017 (40/44/16), que tiene menos hogares de tramo bajo que la EOD 2015 (51/36/9). Los modelos de autos y licencia, entrenados en la EOD, reciben entonces hogares “más ricos” de lo que vieron. En hogares con auto, el 8,3% queda sin adultos con licencia (EOD: 6,8%).

Una corrida previa con 30 ensayos de Optuna dejó la licencia dentro del IC (36,0%), pero con un modelo de ingreso peor (log_loss 0,716) y un cruce Ingreso × Vehículos mucho peor (RMSE 10,7 pp, cobertura 11%). Se prefiere la corrida de 60 ensayos porque mejora el CV y los cruces, que son lo prioritario, a cambio de un desvío pequeño y explicado en un marginal.

**5.4 Índice de cautividad.** 21,6% de los hogares urbanos son cautivos en k\* (media de las 30 realizaciones: 21,5%).

| Comuna | Hogares | % cautivos k\* | Rango 30 realizaciones | % tramo bajo | % sin auto |
|---|---|---|---|---|---|
| Penco | 14.450 | **24,2** | 23,7–25,0 | 41,1 | 54,1 |
| Talcahuano | 47.178 | 22,9 | 22,4–22,9 | 39,1 | 52,4 |
| Hualpén | 28.897 | 22,1 | 21,6–22,5 | 38,2 | 52,7 |
| Concepción | 76.964 | 21,7 | 21,4–21,9 | 37,8 | 52,2 |
| Chiguayante | 26.755 | 20,7 | 20,3–21,0 | 36,0 | 50,4 |
| San Pedro de la Paz | 41.912 | 19,3 | 18,6–19,4 | 34,3 | 48,7 |

A escala fina la heterogeneidad es mayor: entre zonas censales la mediana es 23,4% y el máximo 33,6%; entre distritos el máximo es 29,8%. Ese es el nivel útil para priorizar y el que muestra el visor. A nivel de manzana el indicador es ruidoso, porque muchas manzanas tienen pocos hogares; por eso el visor filtra por un mínimo de hogares.

**5.5 Limitaciones.** (1) Desfase de ingreso entre la EOD 2015 y la CASEN 2017, aun con el puente IPC (descrito arriba). (2) El diseño de la EOD se aproxima con estrato = comuna y conglomerado = hogar. (3) La motorización cambió entre 2015 y 2017 y no se corrige. (4) La localización dentro de la zona es aleatoria (∝ viviendas por manzana): sirve para visualizar, no es una ubicación real. Como trabajo futuro se puede evaluar recalibrar el ingreso hacia la EOD o modelar la licencia completamente a nivel de hogar.

## 6. Manejo de riesgos de datos

| Riesgo | Efecto | Mitigación |
|---|---|---|
| Privacidad y secreto estadístico | Riesgo de reidentificar hogares | Se usan solo microdatos anonimizados publicados por el INE, el Ministerio de Desarrollo Social y SECTRA. Los puntos del visor son aleatorios dentro de la zona censal y no son domicilios. El nivel de reporte con información real es la zona |
| Homologación imperfecta (educación, actividad, tipo de vivienda) | El modelo se aplica en una población definida algo distinta | Reglas explícitas y únicas para las tres fuentes; distancia de variación total por predictor (`01_soporte_tvd.csv`) |
| Desfase de ingreso EOD 2015 vs. CASEN 2017 (definición neta vs. autónoma y declaración) | Con el puente IPC, la EOD tiene más hogares en tramo bajo (51%) que CASEN (40%) | Se documenta y se mide en el cruce Ingreso × Vehículos. Es la principal limitación para encadenar los modelos |
| Cambio temporal 2015 → 2017 (motorización) | Vehículos y licencias pueden estar subestimados para 2017 | Se informa en el visor; actualizable con una nueva EOD |
| Diseño muestral EOD no publicado | Los IC de la EOD son una aproximación | Supuesto explícito: estrato comunal y hogar como conglomerado |
| Error de modelo y variabilidad Monte Carlo | Los atributos son estimaciones | Métricas de CV frente al baseline, 30 realizaciones y rango por territorio en el visor; procedencia de cada variable (`procedencia_variables.csv`) |
| Uso indebido (leer la imputación como un dato observado) | Decisiones sobre hogares individuales | El producto está pensado para análisis agregado y lo advierte en el visor; las variables imputadas llevan el sufijo `_imp` |

## 7. Mantenibilidad

* Etapas desacopladas: cada notebook lee las salidas del anterior desde `Final/datos/` y escribe las suyas. Los parámetros (comunas, factor IPC, umbrales, edad mínima, número de realizaciones, semillas, ensayos de Optuna) están al inicio de cada notebook.
* **Actualizar los datos** (p. ej. Censo 2024 o una nueva CASEN/EOD): basta con adaptar la lectura y las reglas de homologación del notebook 01. Los notebooks 02–04 y el visor no cambian, porque trabajan sobre las variables comunes.
* Controles automáticos: la ETL se detiene si falla un control de cobertura o de enlace (`01_controles_etl.csv`), y el Monte Carlo verifica su propio código antes de validar.
* Todo el flujo es reproducible: semillas fijas (2026 para la ETL y los modelos; `k` para cada realización).

## 8. Historial de versiones

| Versión | Fecha | Cambios y decisiones |
|---|---|---|
| v0.1 | 31/08/2026 | Estructura del repositorio y definición inicial del problema |
| v0.2 | 23/09/2026 | Incorporación de la memoria de Moreno (2021), README, plan de trabajo y bitácora |
| v0.3 | 05–06/10/2026 | Datos comprimidos (Censo, CASEN, EOD, población sintética) y auditoría EDA |
| v0.4 | 22/11/2026 | Respuesta al feedback del avance: problema/usuario, especificación de modelos, reglas de homologación, diagnóstico de soporte y comparación preliminar de modelos (ingreso como regresión) |
| v1.0 | 27/11/2026 | **Trabajo final (`Final/`).** Metodología definitiva: ingreso como **tramos** (puente IPC), familia de 4 modelos con 5-fold CV sobre el 100% de las encuestas, Monte Carlo encadenado de 30 realizaciones, validación con IC de diseño complejo y cruces 2D/3D, cartografía INE, índice de cautividad y visor Streamlit |

Cambios de v0.4 a v1.0 y sus motivos:

* **Ingreso continuo → tramos.** El profesor recomendó tratar el ingreso como categórico. Además, los modelos EOD necesitan el tramo como predictor.
* **Sin test set.** En imputación el target no se observa en la población; la validación pasa a ser distribucional (IC y cruces).
* **CASEN: Biobío urbano → 6 comunas urbanas; EOD: 10 → 6 comunas.** Así entrenamiento y aplicación comparten el mismo universo.
* **Licencia: ≥17 → ≥18 años.** Es la edad general para obtener la licencia clase B.
* **Imputación estocástica** en lugar de la clase más probable, para conservar la variabilidad de la población.
* **Licencia condicionada a los vehículos del hogar, en dos etapas (hogar → persona) y sin regla D** (27/11). La regla determinista forzaba demasiadas licencias. Un modelo solo por persona repartía mal las licencias entre los hogares. Agregar los autos como predictor sube la Average Precision por persona de 0,73 a 0,82.

## 9. Fuentes

* INE (2018). *Microdatos Censo de Población y Vivienda 2017* (personas, hogares, viviendas y manzanas) y *Cartografía Censo 2017, microdatos de manzana* (geodatos abiertos, `microdatos_manzana.zip`).
* Ministerio de Desarrollo Social y Familia (2018). *Encuesta CASEN 2017* y su archivo complementario de provincia y comuna.
* SECTRA (2015). *Encuesta Origen-Destino de Viajes del Gran Concepción 2015*.
* Moreno, D. (2021). *Población sintética georreferenciada del Gran Concepción* (memoria de título, `docs/`).
* Bibliotecas: scikit-learn, XGBoost, Optuna, samplics, geopandas, Streamlit y Plotly.
