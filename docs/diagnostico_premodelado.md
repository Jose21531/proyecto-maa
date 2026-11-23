# Diagnóstico previo al modelado

Análisis descriptivo acotado a preguntas que cambian decisiones de modelado. No repite el EDA del avance. Reproducible con:

```bash
python scripts/construir_datasets.py      # tablas homologadas (data/processed/, no versionado)
python scripts/diagnostico_premodelado.py # tablas en results/tables/premodelado/
```

Fecha: 22/11/2026.

## 1. Construcción de las tablas

`control_construccion.csv` registra 23 controles. Todos pasan:

- 721.364 personas sintéticas enlazadas al Censo, con atributos idénticos.
- 236.156 hogares particulares, todos con jefatura.
- 9.480 personas en unidades colectivas, fuera del universo de los modelos.
- En CASEN, el tamaño de hogar derivado coincide con `numper` en los 7.177 hogares.
- Ninguna tabla tiene pesos entre los predictores.

| Tabla | Unidad | Filas |
|---|---|---|
| `casen_ingreso` | Hogar CASEN Biobío | 7.177 (5.891 urbanos) |
| `eod_licencia` | Persona EOD | 26.328 (21.067 de ≥17 años) |
| `eod_vehiculos` | Hogar EOD | 8.303 |
| `censo_hogares_ingreso` / `censo_hogares_eod` | Hogar particular de la población | 236.156 |
| `censo_personas_eod` | Persona de hogar particular | 711.884 |

## 2. Hallazgos y decisión que motivan

| # | Hallazgo | Evidencia (archivo) | Decisión / implicancia |
|---|---|---|---|
| 1 | CASEN `educc` se construye exactamente con `e6a` (nivel) + `e6b` (último curso); preescolar y especial = «sin educación formal». El Censo tiene el equivalente `P15` + `P15A` | Tabla cruzada `e6a × e6b × educc` | Nivel educacional CASEN↔Censo pasa de **H a V**: misma regla en ambas fuentes (`homologacion.educ7_censo`) |
| 2 | Con la regla inicial, EOD tenía 13% «técnica» vs 24% en Censo, y 42% «media» vs 30% | `soporte_distribuciones.csv` | Los encuestados EOD con media técnico-profesional responden «secundario». Se reasigna la media TP del Censo (`P15` 8, 10) a «media». La distancia EOD–Censo baja de **0,154 a 0,060** y el AUC de dominio de 0,71 a 0,67 |
| 3 | No hay categorías de aplicación ausentes en entrenamiento, y menos de 2% de la aplicación cae fuera del rango p0,5–p99,5 de entrenamiento | `soporte_por_variable.csv` | Hay **soporte común**: los modelos no extrapolan a perfiles nunca vistos |
| 4 | Aun así, un clasificador distingue encuesta vs Censo con **AUC 0,67–0,74** | `soporte_auc_dominio.csv` | **Cambio de composición moderado**: en el Censo hay más jefas de hogar (43% vs 33–38%), más universitarios, más muros de hormigón/albañilería y menos quehaceres del hogar (EOD 2015). Se documenta como riesgo de transferencia (C5) y se revisará en la validación distribucional |
| 5 | Los hogares rurales de CASEN Biobío tienen ingreso menor (mediana $340 mil vs $529 mil urbanos). El perfil urbano se parece más a la población (AUC 0,713 vs 0,741) | `senal_ingreso_area.csv`, `soporte_auc_dominio.csv` | **Decisión del equipo: entrenar ingreso con Biobío urbano** (5.891 hogares) |
| 6 | El n° de ocupados del hogar es la señal más fuerte de ingreso: mediana $188 mil con 0 ocupados, $784 mil con 2 y $1,04 millones con 3 | `senal_ingreso_n_ocupados.csv` | Confirma el valor de homologar la condición de actividad |
| 7 | Los hogares con ingreso 0 tienen jefatura inactiva en 87% de los casos, 95% sin ocupados, jefatura de 63 años en promedio y 1,8 integrantes | `ingreso_ceros_perfil.csv` | Los ceros son parcialmente predecibles. Un modelo en dos partes queda como alternativa futura |
| 8 | La licencia depende fuertemente de la comuna (18% Lota, 42% San Pedro de la Paz), de la edad (pico de 49% a los 35–44 años), del sexo (49% hombres vs 18% mujeres) y de la educación (68% universitaria completa) | `senal_licencia_*.csv` | Predictores con señal clara. **Decisión del equipo: entrenar con las 10 comunas EOD con comuna como predictor** |
| 9 | Licencia por código: entre 17 años, 6 de 356 la tienen (todas clase B). «Cualquier licencia» y «habilita auto (A o B)» difieren en ~0,5 puntos | `licencia_codigo_por_edad.csv` | **Decisión del equipo: target = licencia que habilita a conducir automóvil (A o B), universo ≥17 años**. Menores de 17 → «No» por regla |
| 10 | Si un adulto tiene licencia, la probabilidad de que otro adulto del mismo hogar la tenga es 43%, contra una prevalencia de 32% | `licencia_dependencia_intrahogar.csv` | Split y CV **agrupados por hogar** para licencia |
| 11 | LAB y FDS tienen la misma tasa de licencia (32,3% vs 32,4%) y distribución de vehículos similar (2+: 7,9% vs 6,4%) | `senal_*_muestra.csv` | Es razonable combinar las submuestras, con pesos compuestos reescalados por tamaño de muestra |
| 12 | El código 9 de `TramoIngresoHogar` («sin etiqueta») se comporta como ingreso medio-alto: 46% con licencia y 10% con 2+ vehículos | `senal_*_tramo_ingreso_eod.csv` | Si se usa el tramo, el código 9 no puede tratarse como «bajo»; va como categoría propia |
| 13 | 32% de los hogares de la población comparte el perfil exacto de predictores de ingreso con otro hogar (hasta 43 repeticiones) | `perfiles_repetidos_ingreso.csv` | Una imputación determinista asignaría ingresos idénticos a esos hogares. Refuerza el componente estocástico (FASE 8) |
| 14 | Años de escolaridad y nivel educacional de la jefatura están casi anidados (p. ej., media completa = 12–13 años) | `colinealidad_esc_educ.csv` | Se mantienen ambos en la comparación inicial; la importancia de variables dirá si sobra uno |

## 3. Riesgos de transferencia actualizados

| Riesgo | Magnitud observada | Acción |
|---|---|---|
| Composición encuesta ≠ población (C5) | AUC de dominio 0,67–0,74 | Validación distribucional post-imputación. Si persiste, evaluar ponderación por importancia (*importance weighting*) |
| Jefatura femenina subrepresentada en encuestas | 33–38% vs 43% Censo | Puede reflejar el cambio 2015→2017 y criterios de declaración. Vigilar el efecto de `x_sexo_jefe` |
| Muros: CASEN Biobío tiene más tabique (42%) que la población urbana (22%) | TVD 0,15–0,20 | Diferencia real regional, no de definición (categorías idénticas) |
| Dormitorios: 2,8% sin dato en la población | — | Imputación dentro del pipeline con indicador de faltante |
