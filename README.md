# Población enriquecida y cautividad del transporte público · Gran Concepción

**Integrantes:** Rayen Muñoz y José Luis Erices · Machine Learning y Business Intelligence 2026-1, Universidad de Concepción.

Este repositorio enriquece la población sintética del Gran Concepción (Moreno, 2021) con **ingreso del hogar, vehículos y
licencia de conducir**, que el Censo 2017 no pregunta. Esos atributos se aprenden de la **CASEN 2017** y de la **Encuesta
Origen-Destino (EOD) 2015** con modelos de machine learning, se imputan con 30 simulaciones Monte Carlo y se validan
contra los intervalos de confianza de las encuestas. Con la población enriquecida se calcula el **índice de cautividad
del transporte público** (hogares de ingreso bajo, sin auto y sin adultos con licencia) por zona censal y manzana, y un
visor permite medir **cuántos hogares cautivos cubre un recorrido de transporte público**.

> **Resultado principal:** el 21,6% de los hogares urbanos de las 6 comunas (51.063 de 236.156) son cautivos del
> transporte público. La red de taxibuses y Biotrén de 2015 deja fuera de una franja de 300 m a unos 12.600 de ellos.
>
> **Ver el resultado sin instalar nada:** el visor está publicado en
> **[cautividad-gran-concepcion.streamlit.app](https://cautividad-gran-concepcion.streamlit.app/)**. También se puede abrir
> localmente con `streamlit run app/app_visor.py` (los insumos del visor están versionados).

## Contenido

1. [Problema, usuarios y pregunta](#1-problema-usuarios-y-pregunta)
2. [Flujo del proyecto](#2-flujo-del-proyecto)
3. [Cómo reproducirlo](#3-cómo-reproducirlo)
4. [Estructura del repositorio](#4-estructura-del-repositorio)
5. [Etapas y decisiones](#5-etapas-y-decisiones)
6. [Resultados](#6-resultados)
7. [Visor](#7-visor)
8. [Limitaciones y riesgos](#8-limitaciones-y-riesgos)
9. [Historial y documentación](#9-historial-y-documentación)
10. [Fuentes](#10-fuentes)

## 1. Problema, usuarios y pregunta

Los planificadores de transporte público (SECTRA, Gobierno Regional del Biobío, Seremi/MTT) necesitan saber **dónde
viven los hogares que dependen del transporte colectivo** para priorizar recorridos, frecuencias o infraestructura. Ese
dato no existe a escala fina:

* el **Censo 2017** cubre a toda la población, pero no pregunta ingreso, vehículos ni licencia;
* la **CASEN 2017** mide ingreso, pero no es representativa bajo el nivel comunal;
* la **EOD 2015** mide vehículos y licencias, pero es una muestra de unos 6 mil hogares en estas comunas.

La población sintética de Moreno (2021) contiene los **registros reales del Censo 2017** de las zonas urbanas de
Concepción, Talcahuano, Hualpén, San Pedro de la Paz, Chiguayante y Penco (721.364 personas, 236.156 hogares
particulares), cada uno ubicado en una manzana. Lo único sintético es esa ubicación dentro de la zona censal.

**Pregunta.** ¿Dónde se concentran, a nivel de zona censal y manzana, los hogares **cautivos del transporte público**,
con qué grado de certeza, y cuántos de ellos cubre un recorrido de transporte público?

| Usuario | Uso | Dónde |
|---|---|---|
| Planificador de transporte | Ver dónde se concentran los hogares cautivos y priorizar territorios | Visor · *Dónde están* |
| Planificador de transporte | Medir cuántos hogares cautivos cubre un recorrido 2015 o uno propuesto (KML de Google Earth) | Visor · *Evaluar un recorrido* |
| Investigador de movilidad | Usar la población enriquecida como insumo (p. ej. microsimulación) | `results/final/poblacion_enriquecida/` |
| Evaluador técnico | Revisar la calidad de los modelos y de la imputación | Notebooks 02–04 y `results/final/tablas/` |

## 2. Flujo del proyecto

Cada notebook lee solo lo que produjo el anterior. Los números indican el orden de ejecución.

```mermaid
flowchart TD
    subgraph FUENTES["data/ · fuentes"]
        direction LR
        CE["CENSO 2017<br/>personas, hogares,<br/>viviendas y manzanas"]
        PS["POBLACION_SINTETICA<br/>Moreno 2021:<br/>llaves y ubicación"]
        CA["CASEN 2017<br/>ingreso del hogar"]
        EO["EOD 2015<br/>vehículos, licencias<br/>y red de transporte"]
    end
    N1["<b>01 · ETL y homologación</b><br/>filtro urbano de 6 comunas · mismas reglas de variables<br/>en Censo, CASEN y EOD · puente IPC 2015→2017<br/>→ tablas comunes y manzana de cada vivienda"]
    N2["<b>02 · Modelos con validación cruzada de 5 folds</b><br/>Dummy · Cubo empírico · KDE · XGBoost + Optuna<br/>para ingreso, vehículos y licencia (hogar y persona)<br/>→ modelo ganador de cada target"]
    N3["<b>03 · Monte Carlo encadenado</b><br/>30 poblaciones completas:<br/>ingreso → vehículos → licencia del hogar → licencia de cada adulto"]
    N4["<b>04 · Validación con las encuestas</b><br/>IC de diseño complejo (Korn–Graubard) · cruces 1D, 2D y 3D<br/>→ realización elegida k* e índice de cautividad"]
    P[("<b>results/final/</b><br/>población enriquecida<br/>e indicadores por territorio")]
    N5["<b>05 · Red de transporte 2015 y cobertura</b><br/>taxibuses y Biotrén · franjas de 100, 300 y 500 m<br/>· interpolación por área de manzana"]
    V["<b>app/app_visor.py</b><br/>visor Streamlit para planificadores"]
    FUENTES --> N1 --> N2 --> N3 --> N4 --> P --> N5 --> V
```

| Etapa | Pregunta que responde | Entrada | Salida principal |
|---|---|---|---|
| [01 · ETL](notebooks/01_etl_homologacion.ipynb) | ¿Cómo dejar las tres fuentes con las mismas variables? | `data/` | `data/procesados/*.parquet` (no versionado) |
| [02 · Modelos](notebooks/02_modelos_5cv.ipynb) | ¿Qué modelo predice mejor cada atributo? | tablas de CASEN y EOD | modelos ganadores y métricas de CV |
| [03 · Monte Carlo](notebooks/03_montecarlo_encadenado.ipynb) | ¿Cómo imputar sin perder la variabilidad? | modelos + población censal | 30 poblaciones imputadas |
| [04 · Validación](notebooks/04_validacion_ic_cruces.ipynb) | ¿La población imputada reproduce las encuestas? | 30 poblaciones + IC de las encuestas | k\*, población enriquecida, índice de cautividad |
| [05 · Red y cobertura](notebooks/05_red_cobertura_rutas.ipynb) | ¿Cuántos cautivos cubre cada recorrido? | población enriquecida + catastro EOD | cobertura de la red 2015 e insumos del visor |
| [Visor](app/app_visor.py) | ¿Dónde están los cautivos y cuántos cubre un recorrido? | `results/final/visor/` | aplicación Streamlit |

## 3. Cómo reproducirlo

Requisitos: Python 3.14 (probado en Windows). Los archivos de datos de más de 100 MB están en GitHub comprimidos y
partidos; el primer paso los reconstruye.

```powershell
git clone https://github.com/Jose21531/proyecto-maa.git
cd proyecto-maa
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe data\restore_large_files.py
```

Ejecutar los notebooks en orden, desde la raíz del repositorio (también pueden abrirse en Jupyter o VS Code). El
notebook 02 tarda alrededor de una hora por la búsqueda de Optuna:

```powershell
.\.venv\Scripts\jupyter.exe execute --inplace notebooks\01_etl_homologacion.ipynb notebooks\02_modelos_5cv.ipynb notebooks\03_montecarlo_encadenado.ipynb notebooks\04_validacion_ic_cruces.ipynb notebooks\05_red_cobertura_rutas.ipynb
```

Abrir el visor localmente (la versión publicada está en
[cautividad-gran-concepcion.streamlit.app](https://cautividad-gran-concepcion.streamlit.app/)):

```powershell
.\.venv\Scripts\streamlit.exe run app\app_visor.py
```

Todo es reproducible: semilla 2026 para la ETL y los modelos, y semilla `k` para cada realización Monte Carlo.

## 4. Estructura del repositorio

```text
proyecto-maa/
├── app/                         visor y módulos propios
│   ├── app_visor.py             visor Streamlit (entrega final)
│   ├── rutas.py                 cobertura de recorridos y lectura de KML/KMZ
│   └── clasificadores.py        cubo empírico y KDE generativo (interfaz scikit-learn)
├── data/                        fuentes (ver data/README.md)
│   ├── CASEN/                   CASEN 2017 y libros de códigos
│   ├── CENSO/                   microdatos del Censo 2017 y recorte de la cartografía de manzanas del INE
│   ├── EOD/                     base de la EOD 2015 y catastro de taxibuses, Biotrén y taxicolectivos
│   ├── POBLACION_SINTETICA/     población sintética de Moreno (2021)
│   ├── restore_large_files.py   reconstruye los archivos grandes después de clonar
│   └── procesados/              tablas intermedias del flujo (se generan; no versionadas)
├── docs/                        memoria de Moreno, informe de la EOD, diccionario del Censo, bitácora y plan de trabajo
│   └── avance/                  documentos de la entrega de avance
├── notebooks/                   flujo final, en orden (01 → 05)
│   └── avance/                  notebooks, scripts y pruebas de la entrega de avance
├── results/
│   ├── figures/eda/, tables/    resultados del avance (EDA, diagnóstico y modelos preliminares)
│   └── final/                   resultados del trabajo final
│       ├── tablas/, figuras/    salidas de los notebooks 01–05
│       ├── poblacion_enriquecida/   producto: hogares y personas con atributos imputados
│       ├── visor/               insumos livianos del visor
│       └── modelos/             modelos entrenados (se generan; no versionados)
├── requirements.txt
└── README.md
```

## 5. Etapas y decisiones

### 01 · ETL, filtrado y homologación

* **Universo:** zonas urbanas de las 6 comunas y solo hogares particulares, como en CASEN y EOD.
* **La población de Moreno se usa como lista de llaves.** Sus personas son registros reales del Censo (enlace y
  coincidencia del 100%, verificados); los atributos se recuperan de los microdatos censales.
* **Ubicación:** cada vivienda queda en la manzana INE y el punto que le asignó Moreno (2021). Esa asignación respeta los
  totales censales por manzana: las personas por manzana correlacionan 0,98 con el conteo del INE y los totales
  coinciden (721.364 frente a 721.370). La ubicación no es predictor de ningún modelo.
* **Predictores comunes**, construidos con una sola función para las tres fuentes:

| Grupo | Variables y categorías |
|---|---|
| X_hogar | tamaño del hogar (1…6+), tipo de vivienda (casa, departamento, otro), personas ocupadas (0, 1, 2, 3+), educación máxima del hogar (5 niveles), tramo de edad de la jefatura (<30 … 75+) y sexo de la jefatura |
| X_persona | tramo de edad (18–24 … 75+), sexo, educación (5 niveles), situación de actividad (ocupado, desocupado, estudiante, quehaceres, jubilado, otro) y parentesco con la jefatura |
| tramo y vehículos | tramo de ingreso del hogar (bajo, medio, alto) y autos del hogar (0, 1, 2+), que se usan como predictores de los modelos que vienen después en la cadena |

* **Puente IPC:** los umbrales de ingreso de la EOD 2015 (400 mil y 1,2 millones de pesos) se llevan a pesos de 2017
  (× 1,068) y con ellos se clasifica el ingreso autónomo corregido (`yautcorh`) de la CASEN.
* **Licencia:** la que habilita a conducir automóvil (clase B o A profesional), en personas de 18 años o más.
* **Controles automáticos:** la ETL se detiene si falla un enlace o una cobertura
  ([`01_controles_etl.csv`](results/final/tablas/01_controles_etl.csv)).

### 02 · Modelos con validación cruzada

* **La misma familia de 4 modelos para los 4 targets:** Dummy (piso sin información), cubo empírico (frecuencia en cada
  combinación de predictores), KDE generativo (suaviza el cubo con celdas parecidas; su ancho θ se elige por CV) y
  XGBoost + Optuna (60 ensayos, con control de que el óptimo no quede en el borde del rango).
* **5-fold CV sobre el 100% de cada encuesta, sin test set:** en la población el target no se observa, así que la
  validación final es la del notebook 04. En licencia los folds se agrupan por hogar.
* **Métricas:**

| Target | Fuente | Métrica de selección | Se reporta también |
|---|---|---|---|
| Tramo de ingreso | CASEN | log-loss | **RPS** (métrica ordinal) y F1-macro |
| Vehículos (0/1/2+) | EOD | F1-macro | **RPS** y log-loss |
| Licencia del hogar (C1) | EOD | Average Precision | ROC-AUC y log-loss |
| Licencia de la persona (C2) | EOD | Average Precision | ROC-AUC y log-loss |

  El **RPS** (*ranked probability score*) compara probabilidades acumuladas y castiga más asignar probabilidad a un
  tramo lejano del observado (p. ej. «alto» cuando el hogar es «bajo»); 0 es perfecto.
* **Sin re-balanceo de clases:** el Monte Carlo sortea desde `predict_proba`, y re-balancear inflaría las clases
  minoritarias en la población. F1 se calcula con la regla balanceada `argmax p/π`.

### 03 · Monte Carlo encadenado

* **30 realizaciones**, cada una con su semilla: se sortea desde las probabilidades (no la clase más probable) para
  conservar la variabilidad de la población.
* **Cadena:** A ingreso → B vehículos (dado el ingreso sorteado) → C1 ¿algún adulto con licencia? (dados ingreso y
  vehículos) → C2 ¿quién? (solo en hogares con C1 = sí, repitiendo el sorteo hasta que haya al menos uno). C1 + C2 forman
  un modelo *hurdle*, que reparte las licencias dentro del hogar mejor que un modelo solo por persona.
* **Verificación** del código (probabilidades válidas, reproducibilidad, ley de los grandes números) y **análisis de
  réplicas** con IC t-Student entre realizaciones.

### 04 · Validación con los intervalos de confianza de las encuestas

* **IC al 95% con diseño muestral complejo:** proporción y error estándar de Taylor (`samplics`) e intervalo de
  **Korn–Graubard** (Clopper–Pearson con el tamaño de muestra efectivo del diseño). Es la versión de diseño complejo de
  la «regla del 3»: no se degenera en celdas sin casos.
  * CASEN: estratos `varstrat`, conglomerados `varunit`, factor `expc`.
  * EOD: diseño del informe de SECTRA: estrato comuna × tipo de manzana (hasta 100 / más de 100 viviendas) y manzana
    como conglomerado (`Folio // 10`), con el factor compuesto de las muestras de día laboral y fin de semana.
* **Elección de la realización k\*:** primero, el máximo de marginales 1D (ingreso, vehículos, licencia) dentro del IC;
  luego, el menor error cuadrático medio (RMSE) en los cruces *Comuna × Ingreso* e *Ingreso × Vehículos*.
* **Batería de cruces 1D, 2D y 3D** (segregación territorial, prima educativa, brecha de género, curva de motorización,
  coherencia auto–licencia) con cobertura del IC y RMSE.
* **Producto:** la población de la realización k\* con la procedencia de cada variable
  ([`procedencia_variables.csv`](results/final/poblacion_enriquecida/procedencia_variables.csv)) e indicadores por
  comuna, distrito, zona y manzana con el rango de las 30 realizaciones.

### 05 · Red de transporte 2015 y cobertura

* **Red actual:** 134 trazados de 78 líneas de taxibuses licitados y las estaciones de Biotrén del catastro de la EOD
  2015. Los trazados se leen de los archivos individuales por línea, porque en la capa total del catastro las etiquetas
  de línea están corridas respecto de las geometrías.
* **Cobertura:** franja de 100, 300 o 500 m de **ancho total con la ruta al centro** (50, 150 o 250 m a cada lado). Si la
  franja cubre un x% del área de una manzana, se cuenta el x% de sus hogares cautivos (interpolación areal).
* **Recorridos evaluables:** cualquiera de la red 2015 o uno propuesto en KML/KMZ de Google Earth; quien lo dibuja
  respeta los sentidos de tránsito.

## 6. Resultados

Las tablas completas están en [`results/final/tablas/`](results/final/tablas/) y las figuras en
[`results/final/figuras/`](results/final/figuras/).

**Modelos (5-fold CV).** XGBoost + Optuna gana en los cuatro targets; el KDE generativo es el segundo mejor.

| Target (n) | Métrica | Dummy | Cubo | KDE | XGBoost |
|---|---|---|---|---|---|
| Ingreso (CASEN, 2.920) | log-loss ↓ | 1,011 | 0,857 | 0,754 | **0,707** |
| Ingreso | RPS ↓ | 0,183 | 0,141 | 0,124 | **0,115** |
| Vehículos (EOD, 5.893) | F1-macro ↑ | 0,228 | 0,453 | 0,484 | **0,513** |
| Vehículos | RPS ↓ | 0,165 | 0,152 | 0,134 | **0,133** |
| Licencia hogar · C1 (EOD, 5.892) | AP ↑ | 0,580 | 0,855 | 0,931 | **0,935** |
| Licencia persona · C2 (EOD, 14.957) | AP ↑ | 0,348 | 0,751 | 0,808 | **0,818** |

**Validación (realización k\* = 20).**

| Marginal | Encuesta (IC 95%) | Población k\* | ¿En el IC? |
|---|---|---|---|
| Ingreso bajo / medio / alto | 39,8 [35,4–44,5] / 44,0 [41,0–47,0] / 16,2 [12,0–21,1] | 37,5 / 45,0 / 17,5 | Sí |
| Hogares con 0 / 1 / 2+ autos | 52,6 [50,9–54,3] / 38,7 [37,2–40,3] / 8,7 [7,8–9,6] | 51,6 / 39,0 / 9,4 | Sí |
| Adultos con licencia | 35,1 [33,8–36,3] | 36,8 | No (+0,5 pp) |

| Cruce (k\*) | Celdas | Cobertura del IC | RMSE (pp) |
|---|---|---|---|
| Comuna × Ingreso | 18 | 94% | 5,1 |
| Educación de la jefatura × Ingreso | 15 | 73% | 4,3 |
| Ingreso × Vehículos | 9 | 33% | 4,2 |
| Sexo × Licencia | 2 | 50% | 2,7 |
| Vehículos × Licencia en el hogar | 3 | 0% | 2,1 |
| Tamaño × Ocupados × Ingreso | 63 | 100% | 12,7 |
| Sexo × Edad × Licencia | 14 | 71% | 3,2 |
| Comuna × Ingreso × Vehículos | 54 | 70% | 6,6 |

La segregación territorial del ingreso y la composición del hogar se reproducen bien. La curva de motorización por
ingreso es más plana que en la EOD y la licencia queda 0,5 pp sobre su IC; ambos efectos vienen de que la población
hereda la distribución de ingreso de la CASEN 2017 (40/44/16), con menos hogares de tramo bajo que la EOD 2015 (51/36/9).
Ninguna de las 30 realizaciones cumple los 7 marginales; todas fallan solo en licencia.

**Índice de cautividad.** 21,6% de los hogares (k\*; entre 21,4% y 21,7% en las 30 realizaciones, media 21,5% con
IC 95% de 21,50%–21,55%).

| Comuna | Hogares | % cautivos | Rango 30 realizaciones |
|---|---|---|---|
| Penco | 14.450 | **24,2** | 23,7–25,0 |
| Talcahuano | 47.178 | 22,9 | 22,4–22,9 |
| Hualpén | 28.897 | 22,1 | 21,6–22,5 |
| Concepción | 76.964 | 21,7 | 21,4–21,9 |
| Chiguayante | 26.755 | 20,7 | 20,3–21,0 |
| San Pedro de la Paz | 41.912 | 19,3 | 18,6–19,4 |

Entre zonas censales el índice va de 3,5% a 33,6% (mediana 23,4%): esa es la escala útil para priorizar.

**Cobertura de la red 2015.** La franja de 100 m cubre al 38,3% de los hogares cautivos, la de 300 m al 75,2% y la de
500 m al 88,6%. Con 300 m, Penco (67,0%) y Chiguayante (69,3%) son las comunas peor cubiertas y Hualpén la mejor (91,3%).

## 7. Visor

**En línea:** [cautividad-gran-concepcion.streamlit.app](https://cautividad-gran-concepcion.streamlit.app/) (Streamlit
Community Cloud; instala solo las librerías de `app/requirements.txt`).

`app/app_visor.py` tiene tres pestañas, con filtros de comuna, nivel territorial (zona censal o manzana) y tamaño mínimo
de las unidades:

* **Dónde están:** mapa del % de hogares cautivos (escala fija de 0% a 40%, igual por zona y por manzana) y la lista de
  zonas o manzanas, ordenable por hogares cautivos o por %; al elegir una fila, el mapa la resalta.
* **Evaluar un recorrido:** elige un recorrido de la red 2015 o sube uno en KML/KMZ, y muestra los hogares cautivos en
  la franja de 100, 300 o 500 m, las personas que viven en ellos y los hogares cautivos por km. Varios recorridos se
  pueden comparar en una tabla y en gráficos.
* **Sobre los datos:** qué significa «cautivo» y de dónde salen las cifras.

## 8. Limitaciones y riesgos

| Tema | Efecto | Cómo se maneja |
|---|---|---|
| Desfase de ingreso EOD 2015 vs. CASEN 2017 | La EOD tiene más hogares de tramo bajo (51%) que la CASEN (40%) | Se documenta y se mide en el cruce *Ingreso × Vehículos* |
| Cambio de la motorización 2015 → 2017 | Vehículos y licencias pueden estar subestimados | Se informa; actualizable con una nueva EOD |
| Variables de diseño de la EOD ausentes en la base | Los IC podrían subestimar la varianza | Diseño reconstruido desde el informe de SECTRA; el tipo de manzana se infiere de los hogares encuestados |
| Ubicación sintética de las viviendas | La manzana y el punto no son domicilios reales | Se usa la de Moreno (respeta los totales por manzana); la escala más confiable es la zona censal |
| Cobertura en línea recta | No es distancia de caminata ni revisa sentidos de tránsito | Se informa en el visor |
| Uso indebido de la imputación | Leer una estimación como dato de un hogar concreto | Producto para análisis agregado; las variables imputadas llevan el sufijo `_imp` |
| Privacidad | Riesgo de reidentificar hogares | Solo microdatos anonimizados publicados por INE, MDSF y SECTRA |

## 9. Historial y documentación

| Versión | Fecha | Cambios |
|---|---|---|
| v0.1–v0.3 | 31/08–06/10/2026 | Estructura del repositorio, problema, fuentes comprimidas y auditoría EDA |
| v0.4 | 22/11/2026 | Entrega de avance: especificación de modelos, homologación y diagnóstico (`notebooks/avance/`, `docs/avance/`) |
| v1.0 | 27/11/2026 | Trabajo final: ingreso por tramos, 4 modelos con 5-fold CV, Monte Carlo de 30 realizaciones, validación con IC y visor |
| v1.1 | 29/11/2026 | Ubicación de Moreno, IC de Korn–Graubard, diseño real de la EOD, notebook 05 de cobertura y visor para planificadores |
| v1.2 | 30/11/2026 | Repositorio reorganizado (`app/`, `data/` por fuente, `results/final/`), RPS en el notebook 02 y trazados de taxibuses corregidos |

El detalle de cada decisión está en la [bitácora](docs/bitacora.md); el plan original en el
[plan de trabajo](docs/plan_trabajo.md).

| Documento | Contenido |
|---|---|
| [Memoria de Moreno (2021)](docs/Memoria%20de%20T%C3%ADtulo%20-%20Daniel%20Moreno.pdf) | Construcción de la población sintética georreferenciada |
| [Informe de avance 3 de la EOD](docs/EOD_GranConcepcion_2015_Informe_Avance_3.pdf) | Diseño muestral, factores de expansión y correcciones de la EOD 2015 |
| [Diccionario del Censo 2017](docs/MANUAL_Censo2017_dict_variables.pdf) | Variables de los microdatos censales |
| [Bitácora](docs/bitacora.md) · [Plan de trabajo](docs/plan_trabajo.md) | Registro fechado de avances y decisiones; plan del proyecto |
| [`docs/avance/`](docs/avance/) | Problema y alcance, homologación, especificación de modelos y hallazgos de la entrega de avance |

## 10. Fuentes

* INE (2018). *Microdatos del Censo de Población y Vivienda 2017* y *Cartografía Censo 2017, microdatos de manzana*.
* Ministerio de Desarrollo Social y Familia (2018). *Encuesta CASEN 2017* y su archivo de provincia y comuna.
* SECTRA (2015). *Encuesta Origen-Destino de Viajes del Gran Concepción 2015* y su catastro de transporte público.
* Moreno, D. (2021). *Población sintética georreferenciada del Gran Concepción*. Memoria de título.
* Korn, E. L. y Graubard, B. I. (1998). Confidence intervals for proportions with small expected number of positive
  counts estimated from survey data. *Survey Methodology*, 24(2), 193–201.
* Bibliotecas: scikit-learn, XGBoost, Optuna, samplics, geopandas, shapely, Streamlit y Plotly.
