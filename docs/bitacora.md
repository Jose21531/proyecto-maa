# Bitácora del proyecto

## 31/08/2026

### Avances
- Creación inicial del repositorio.
- Definición preliminar de la línea de trabajo en población sintética.
- Revisión de posibles fuentes: Censo, CASEN y EOD.

### Decisiones
- Trabajar sobre la población sintética desarrollada por Moreno (2021).
- Explorar incorporación de nuevas variables socioeconómicas y de movilidad.

### Pendientes
- Revisar literatura.
- Analizar variables disponibles.
- Delimitar el alcance del proyecto.

---

## 23/09/2026

### Avances
- Revisión de la memoria de Moreno (2021) y de antecedentes metodológicos.
- Definición preliminar del problema y pregunta de investigación.
- Diseño inicial de la arquitectura del proyecto.
- Creación de `docs/plan_trabajo.md`.

### Decisiones
- Separar variables recuperables directamente desde Censo de aquellas que requieren estimación mediante ML.
- Considerar ingreso, vehículos y licencia de conducir como variables de enriquecimiento.
- Mantener movilidad como una posible extensión del proyecto.
- Considerar una aplicación interactiva como prototipo final.

### Pendientes
- Validar el alcance con el profesor.
- Revisar disponibilidad de datos para licencia de conducir.
- Definir modelos y métricas definitivas.

---

## 05/10/2026

### Avances
- Incorporación de las fuentes al repositorio y primera auditoría reproducible de población sintética, Censo, CASEN y EOD; creación de notebooks, tablas y figuras descriptivas.
- Comprobación del enlace directo Censo–población sintética y distinción entre hogares y viviendas del shapefile.
- Primera matriz de homologación y documentación de cobertura, llaves, variables y límites espaciales.

### Decisiones
- Separar el enriquecimiento censal directo de los atributos que requerirán modelos ML.
- Mantener la manzana asignada sintéticamente fuera de los predictores EOD; estudiar comuna como nivel compartido.

### Pendientes
- Precisar el target de ingreso, los factores de expansión, los tramos EOD y las métricas futuras.

---

## 06/10/2026

### Avances
- Segunda revisión descriptiva: `yautcorh` quedó como target preliminar de ingreso autónomo corregido del hogar; CASEN se resumió a nivel hogar con cifras ponderadas y de muestra, distribución de ingreso y relación con educación.
- EOD: licencia Sí/No ponderada, seis registros de 17 años documentados, vehículos originales y agrupación exploratoria 0/1/2+; revisión de `TramoIngresoHogar` y de la necesidad de homologar concepto y pesos 2015–2017 antes de usar ingreso en EOD.
- Matriz refinada y anexo de variables: nivel educacional separado de años de escolaridad; propuesta de incorporar situación laboral y otros atributos censales.
- Arquitectura cerrada para presentación: integración Censo, modelado, imputación y validaciones de integración, predictiva y distribucional. Ingreso CASEN precede a licencia y vehículos si resulta predictor EOD compatible.

### Decisiones
- Productos del proyecto: población sintética enriquecida y herramienta BI; microsimulación de actividades/movilidad como uso futuro.
- Métricas preliminares: RMSE para ingreso, Average Precision para licencia y Macro-F1 propuesto para vehículos 0/1/2+.
- Los factores de expansión se usan hoy en descriptivos; evaluar después si también corresponden como `sample_weight`. La imputación de ingreso deberá preservar heterogeneidad mediante una estrategia estocástica aún por diseñar.

### Pendientes
- Construir la presentación de avance; después, validar con docentes Macro-F1, la estrategia estocástica y las prioridades de validación distribucional.

---

## 22/11/2026

### Avances
- **FASE 0, auditoría del repositorio.** La copia de trabajo estaba 6 commits atrás de `origin/main`; se actualizó por *fast-forward* a `cac8d47`. Se reconstruyeron los archivos grandes con `data/restore_large_files.py` y se re-ejecutaron los notebooks 01–03 en un entorno nuevo (Python 3.14, pandas 3, numpy 2, lectura de shapefiles con `pyogrio`): sin errores, tablas iguales salvo ruido numérico. No se modificaron resultados EDA ni datos raw.
- Nuevos hallazgos verificados:
  - 393 de las 236.549 unidades hogar son viviendas colectivas (`TIPO_OPERATIVO=8`, 9.480 personas `P07=17`).
  - La población de Moreno contiene el 99,94% de las personas censadas en sus 231 zonas urbanas.
  - EOD LAB (6.924 hogares) y FDS (1.379) son muestras disjuntas que expanden cada una a la población completa.
  - CASEN `tipohogar` no equivale a `TIPO_HOGAR`.
  - La EOD tiene siete indicadores de actividad no excluyentes y un nivel «técnico-profesional» ambiguo.
  - La licencia EOD distingue clases (B = 5.874; motos C = 47).
- **FASE 1, observaciones de la presentación de avance.** Se creó `docs/problema_y_alcance.md`: problema, usuarios, producto, BI como interfaz, justificación de Moreno, capas de incertidumbre y procedencia de variables. Se creó `docs/especificacion_modelos.md`, con fichas por target y predictores con estado V/H/C/D. Se agregó al plan de trabajo un plan técnico de FASES 2–5 y se actualizaron README y la matriz de homologación.

### Decisiones
- Los atributos individuales de la población son registros censales observados; solo la localización intra-zona es sintética. Los modelos no usarán esa localización como predictor.
- Clases de procedencia: `censal_base`, `sintetica_asignada`, `censal_enlazada`, `derivada`, `imputada_ml`.
- Propuesta (a confirmar en FASE 2): aplicar los modelos de hogar solo a hogares particulares.
- Modelos candidatos acotados a los del curso: Dummy, Ridge/Logística, RandomForest, XGBoost. Optuna solo después de los baselines.
- Licencia y vehículos se evaluarán siempre con y sin ingreso homologado (M0/M1).
- La copia local `CASEN/` de la raíz queda excluida de Git.

### Pendientes
- Revisión del equipo de FASE 0–1 antes de implementar FASE 2.
- Decidir versionado de `data/processed/` y eliminación de la copia `CASEN/`.
- Actualizar `requirements.txt` y la versión de Python (inicio de FASE 2).
- Consultas docentes vigentes: Macro-F1, estrategia estocástica del ingreso y validaciones distribucionales prioritarias.

## 27/11/2026

### Avances
- **Trabajo final en `Final/`**: cuatro notebooks secuenciales (`01_etl_homologacion`, `02_modelos_5cv`, `03_montecarlo_encadenado`, `04_validacion_ic_cruces`) y el visor `app_visor.py` (Streamlit). Implementan la metodología definitiva: familia de 4 modelos (Dummy, cubo empírico, KDE y XGBoost + Optuna), 30 realizaciones Monte Carlo y validación con IC de diseño complejo (`samplics`). Detalle en `Final/README.md`.
- Cartografía oficial de manzanas del INE (Censo 2017) recortada a las 6 comunas (`data/Censo/cartografia_ine/`). Calzan 6.608 de 6.611 manzanas de las 231 zonas.
- Se actualizó `requirements.txt` al entorno real (Python 3.14, pandas 3, optuna, samplics, streamlit, plotly).

### Decisiones
- Ingreso como **3 tramos EOD**: umbrales 2015 × 1,068 (IPC) aplicados a `yautcorh`. Con ese puente, CASEN queda en 40/44/16% y la EOD declara 51/36/9%. El desfase se documenta como limitación.
- Índice de cautividad: hogar en **tramo bajo**, sin automóvil y sin adultos con licencia.
- **Sin test set**: 5-fold CV sobre el 100% de cada encuesta (indicación docente del 26/11). La validación final es distribucional.
- Universo de entrenamiento: CASEN y EOD restringidas a las 6 comunas (urbano en CASEN); licencia ≥ 18 años.
- Localización para el visor: manzana INE sorteada dentro de la zona (∝ viviendas censadas) y punto uniforme; los hogares de una vivienda comparten punto. No se usa la manzana de Moreno.
- **Licencia condicionada a los vehículos del hogar y eliminación de la regla D.** Al sortear la licencia sin conocer los autos, la regla D forzaba licencias en ~15% de los hogares (en la EOD, solo el 6,8% de los hogares con auto no tiene licencia).
- **Licencia en dos etapas (C1 hogar → C2 persona).** Aun condicionando a los autos, el modelo por persona sortea a los adultos de un hogar como independientes. Con él, 13,4% de los hogares con auto quedaba sin licencia, la tasa total (36,6%) superaba el IC de la EOD [34,0–36,1] y ninguna realización resultaba admisible. C1 sortea si el hogar tiene algún adulto con licencia; C2 sortea quiénes, con muestreo por rechazo (modelo *hurdle*). C2 se entrena con todos los adultos. Una primera versión lo entrenaba solo con hogares con licencia, lo que condicionaba dos veces y llevaba la tasa a 38,8%; verificado en la EOD: +6,8% de licencias frente a +0,4% del *hurdle*.
- Rangos de Optuna ampliados donde el óptimo tocaba el borde (`learning_rate` ≤ 0,8, `n_estimators` ≤ 3000, `max_depth` ≤ 12, `min_child_weight` ≤ 200, `reg_lambda` ≤ 300) y **60 ensayos**: con 30 ensayos en el espacio ampliado, el buscador no convergía (log_loss de ingreso 0,716 frente a 0,707). Profundidad 1 y `subsample` = 1 se tratan como límites naturales.
- Entrenamiento sin re-balanceo de clases (el Monte Carlo sortea desde `predict_proba`). F1 con regla de decisión balanceada y umbral de licencia con `TunedThresholdClassifierCV`.

### Resultados finales (corrida con 60 ensayos)
- XGBoost + Optuna gana en los 4 targets (ingreso log_loss 0,707; autos F1 macro 0,513; licencia hogar AP 0,935; licencia persona AP 0,818).
- 0/30 realizaciones admisibles: todas cumplen los IC de ingreso y vehículos, pero la licencia queda en 36,8–37,1% frente al IC de la EOD [34,0–36,1]. Se aplica la regla de respaldo (máximo de celdas 1D en el IC y luego RMSE cruzado) → k* = 20.
- Frente a la corrida de 30 ensayos (licencia dentro del IC), mejora fuertemente el cruce Ingreso × Vehículos (RMSE 10,7 → 4,2 pp). Se prefiere esta corrida porque prioriza los cruces.
- Hogares cautivos: 21,6% (k*). Por comuna, de 19,3% (San Pedro de la Paz) a 24,2% (Penco); por zona censal, hasta 33,6%.


## 29/11/2026

### Avances
- **Diseño muestral de la EOD revisado** en el Informe de Avance N.º 3 de SECTRA (sección 7.5): muestra bietápica con estrato comuna × tipo de manzana (hasta 100 / más de 100 viviendas) y manzana como conglomerado. La manzana se obtiene del folio (`Folio // 10`).
- **Notebook 05** (`05_red_cobertura_rutas.ipynb`) y módulo `rutas.py`: cobertura de hogares cautivos por la red de taxibuses y Biotrén 2015 y por recorridos propuestos.
- **Visor para planificadores**: filtros horizontales, un solo indicador (% de hogares cautivos con escala fija 0–40%), lista ordenable con resaltado en el mapa y pestaña para evaluar recorridos (red 2015 o KML/KMZ de Google Earth) con comparación de hogares cautivos totales y por km.
- Experimentos aparte, sin cambiar el flujo: (1) entrenar, ajustar Optuna y elegir modelos con las métricas ponderadas por los factores de expansión no mejora la CV (diferencias ≤ 0,003) y aleja más la licencia de su IC; (2) el diseño real de la EOD ensancha sus IC hasta 21% sin cambiar k*.

### Decisiones
- **Ubicación de Moreno (2021)** en lugar del sorteo propio de manzana: el objetivo es enriquecer su población. Sus personas por manzana correlacionan 0,98 con el conteo del INE.
- **IC de Korn–Graubard** (Clopper–Pearson con n efectivo del diseño) en todas las celdas: es la versión de diseño complejo de la regla del 3 y evita los IC degenerados de Taylor cuando p̂ = 0 o 1. k* y el índice de cautividad no cambian.
- **Diseño real de la EOD** en los IC (estrato comuna × tipo de manzana, conglomerado manzana). La licencia sigue fuera del IC, pero por 0,5 pp en vez de 0,7.
- **No se usan las métricas ponderadas** para Optuna ni para elegir modelos.
- **Cobertura** = franja de 100, 300 o 500 m de ancho total con la ruta al centro e interpolación areal por manzana. Se descartó generar rutas automáticas sobre la red vial: el catastro de calles no trae el sentido de tránsito.
- **Trazados de taxibuses** desde los archivos individuales por línea: la capa total del catastro tiene las etiquetas de línea corridas respecto de las geometrías (detectado al revisar la línea 24MF, San Remo).

## 30/11/2026

### Avances
- **Repositorio reorganizado:** visor y módulos en `app/`; datos por fuente en `data/CASEN`, `data/CENSO`, `data/EOD` y `data/POBLACION_SINTETICA`; notebooks finales en `notebooks/` y los del avance en `notebooks/avance/`; resultados finales en `results/final/`; documentos del avance en `docs/avance/`. La carpeta `Final/` desaparece y su README se integra al README principal.
- Los datos que el flujo no usa se retiraron de la versión actual (siguen en el historial de Git).
- **RPS** (*ranked probability score*) reportado para los targets ordinales (ingreso y vehículos) en el notebook 02, junto con la tabla de predictores X_hogar y X_persona. La selección de modelos no cambia.

### Decisiones
- El visor de la entrega final es el simplificado para planificadores (`app/app_visor.py`). El visor anterior queda en el historial de Git.
