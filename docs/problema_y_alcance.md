# Problema, usuario, alcance e incertidumbre

Documento autocontenido que fija **qué problema resuelve el proyecto, para quién, con qué producto** y cómo se distingue lo observado de lo sintético y de lo imputado. Incorpora las observaciones docentes de la presentación de avance. La especificación de los tres modelos está en [especificacion_modelos.md](especificacion_modelos.md); la compatibilidad de variables en [homologacion_variables.md](homologacion_variables.md).

Última revisión: 22/11/2026. Las cifras citadas provienen de los notebooks `01–03` o de comprobaciones reproducibles indicadas en cada punto.

---

## 1. Problema

La población sintética del Gran Concepción de Moreno (2021) representa **personas, hogares y su localización**, pero conserva solo siete atributos por persona: zona censal, llaves de vivienda/hogar/persona, parentesco, sexo y edad.

Los **modelos basados en actividades** tratan los viajes como demanda derivada de actividades (trabajar, estudiar, comprar, trámites, cuidado, ocio, actividades del hogar). Para representar qué agenda puede tener una persona y con qué recursos se mueve, necesitan atributos que hoy la población no contiene:

| Atributo | Qué representa en un modelo de actividades | Disponibilidad |
|---|---|---|
| Nivel educacional, escolaridad, situación laboral | Actividades obligatorias (estudio, trabajo) y restricciones horarias | Observado en Censo 2017; se recupera por llave |
| Tamaño, composición del hogar, vivienda | Roles, tareas de cuidado y recursos compartidos | Observado o derivable desde Censo |
| **Ingreso del hogar** | Restricción presupuestaria | No existe en Censo → **ML desde CASEN 2017** |
| **Licencia de conducir** | Posibilidad individual de conducir | No existe en Censo → **ML desde EOD 2015** |
| **Número de vehículos del hogar** | Recurso de movilidad, compartido entre integrantes | No existe en Censo → **ML desde EOD 2015** |

**Problema:** la población sintética existente carece de los atributos socioeconómicos y de movilidad necesarios para usarla como insumo de modelos de actividades y movilidad.

## 2. Usuarios

| Usuario | Necesidad | Qué usa del proyecto |
|---|---|---|
| **Principal:** investigadores y modeladores de transporte/movilidad (por ejemplo, equipos que desarrollan microsimuladores basados en actividades para el Gran Concepción) | Una población individual y de hogares con atributos que condicionan actividades y alternativas de transporte, con procedencia e incertidumbre explícitas | Tablas de personas y hogares enriquecidas, diccionario, metadatos de procedencia y pipeline reproducible para regenerarlas o extenderlas |
| **Secundario:** analistas e investigadores que deben inspeccionar la población | Revisar la distribución espacial y socioeconómica y evaluar si es coherente antes de usarla | Herramienta BI con indicadores, comparaciones por comuna/grupo e indicadores de calidad |

## 3. Producto y límites

| Elemento | Rol |
|---|---|
| **Población sintética enriquecida** (personas y hogares) | **Producto principal** |
| Pipeline de integración, homologación, modelado, imputación y validación | Producto que garantiza reproducibilidad y mantenimiento |
| Diccionario y metadatos de procedencia por variable | Parte del producto: indica el grado de certeza de cada atributo |
| Herramienta BI | **Interfaz** para explorar, validar y comunicar el producto principal; no es el fin del proyecto |
| Microsimulación de actividades/movilidad | **Uso posterior, fuera del alcance** |

## 4. Observaciones de la presentación de avance y respuesta

| Observación docente | Respuesta del proyecto | Dónde se documenta |
|---|---|---|
| ¿Por qué partir de una población ya sintética y agregar estimaciones, en vez de estimar todo conjuntamente? Riesgo de **acumular fuentes de error** | Se justifica con evidencia en §5: los atributos de cada registro son respuestas censales reales y lo sintético es solo la localización dentro de la zona. Los modelos no usan esa localización sintética como predictor, así que su incertidumbre no entra a las imputaciones. La incertidumbre que sí se agrega se separa por capas (§6) y se marca por variable (§7). | §5–§7 |
| No se entendió **para qué** se enriquece, **quién** lo usa ni **cuál** es el problema | Problema, usuario y producto quedan explícitos en §1–§3 y se repiten en el README | §1–§3, README |
| Se entendían los targets, pero no **qué modelos** ni **qué predictores** | Especificación por target con unidad, universo, predictores candidatos y su fuente, equivalencia encuesta↔Censo, transformación, baseline, candidatos, métrica, split y CV | [especificacion_modelos.md](especificacion_modelos.md) |

## 5. Por qué se parte de la población de Moreno (2021)

### 5.1 Qué es sintético y qué no lo es

La población de Moreno no fabrica personas: toma los **registros del Censo 2017** de las zonas censales urbanas cubiertas y **asigna cada hogar completo a una manzana de su zona** mediante un MILP. El MILP usa una variable binaria `x_ij = 1` si el hogar `i` va a la manzana `j`, una sola manzana por hogar dentro de la zona y holguras que minimizan el desajuste respecto de los controles marginales censales de cada manzana (sexo, grupos etarios, tipo de vivienda). Luego, por GIS, cada hogar recibe un punto dentro de su manzana y sus integrantes heredan esa coordenada.

Comprobaciones reproducibles (notebook 01 y control del 22/11/2026):

| Hecho verificado | Valor |
|---|---|
| Personas sintéticas enlazadas por llave con Censo | 721.364 / 721.364 (100%) |
| Coincidencia exacta de parentesco, sexo y edad con Censo | 721.364 / 721.364 |
| Personas del Censo en las 231 zonas cubiertas | 721.824; la sintética contiene 721.364 (99,94%). Las 460 restantes están en 159 hogares que la sintética no incluye |
| Cobertura respecto de las 6 comunas completas | 721.364 de 732.209 personas censadas; quedan fuera 54 zonas, incluida el área rural (7.400 personas) |
| Unidades de la llave de hogar | 236.549 = **236.156 hogares particulares** (`TIPO_OPERATIVO=1`) + **393 unidades de viviendas colectivas** (`TIPO_OPERATIVO=8`, «no es hogar»), con 9.480 personas `P07=17` |

**Consecuencia:** los atributos individuales y de hogar de la población (y todos los que se recuperen desde Censo) son **respuestas censales observadas**. La componente sintética es la **localización dentro de la zona** (`ID_MANZENT` y coordenadas). No es un domicilio real.

### 5.2 Por qué no reconstruir todo conjuntamente

1. **El problema de este proyecto es distinto.** Moreno resuelve una etapa previa: generar y localizar la población. Este proyecto la **enriquece** para un uso nuevo. Reproducir la síntesis espacial no aporta al problema planteado y multiplica el alcance.
2. **Una síntesis conjunta no elimina la incertidumbre que preocupa.** Ingreso, licencia y vehículos no se observan en el Censo para ningún registro. Cualquier método conjunto (por ejemplo, síntesis desde CASEN y EOD con ajuste a marginales censales) igual tendría que transferir información de encuestas muestrales a la población censal. Necesitaría la misma homologación de conceptos y enfrentaría el mismo cambio de dominio.
3. **El enriquecimiento ocurre a nivel de registro censal, no de localización.** Como los predictores provienen de respuestas censales reales y no de la manzana o coordenada sintética, el modelo produce lo mismo sobre los microdatos censales con o sin la capa espacial de Moreno. Esa capa puede reemplazarse en el futuro sin rehacer las imputaciones.
4. **Costo reconocido.** La base ya contiene incertidumbre espacial (holguras del MILP, punto aleatorio dentro de la manzana) y una cobertura incompleta (§5.1). Las imputaciones agregan otra capa. Ambas se documentan por separado (§6) y no se presentan con el mismo grado de certeza (§7).

## 6. Capas de incertidumbre y cómo se manejan

| Capa | Origen | Afecta a | Control y documentación |
|---|---|---|---|
| C0. Error de respuesta censal | Declaración en el Censo 2017 | Atributos observados | Se acepta como dato oficial. Los códigos 98/99 se marcan como no aplica/missing, no se recodifican como valores válidos |
| C1. Localización sintética | MILP + punto GIS de Moreno | `ID_MANZENT`, coordenadas | No se usa como predictor de ningún modelo. Se advierte en BI y diccionario. Los indicadores imputados se reportan por comuna o zona, no por manzana |
| C2. Cobertura de la base | Zonas urbanas cubiertas; 460 personas y 393 unidades colectivas | Población de aplicación | Se declara el universo: hogares particulares de 231 zonas urbanas. Las unidades colectivas se marcan y quedan fuera de los modelos de hogar (§8) |
| C3. Homologación | Conceptos, categorías y universos distintos entre Censo, CASEN y EOD | Predictores | Cada predictor tiene un estado de verificación ([especificacion_modelos.md](especificacion_modelos.md)). Se descarta lo no homologable y se diagnostica soporte común antes de entrenar |
| C4. Error del modelo | Capacidad predictiva limitada | Ingreso, licencia, vehículos | Métricas fuera de muestra: CV en train y test final reservado. Se informa si no supera al baseline |
| C5. Cambio de dominio | Encuesta (región Biobío / 10 comunas, 2015 o 2017) → Censo de 6 comunas | Imputaciones | Diagnóstico de soporte común (FASE 4) y validación distribucional posterior |
| C6. Variabilidad de imputación | Una predicción determinista comprime la dispersión | Ingreso, sobre todo | Separar predicción e imputación. El componente estocástico se evalúa después, y no se fija ahora. Si se adopta, conservar la semilla y, de ser posible, varias realizaciones para medir la variabilidad entre ellas |
| C7. Propagación entre modelos | El ingreso imputado puede ser predictor de licencia/vehículos | Modelos EOD | Comparar modelos EOD sin ingreso y con tramo homologado. Documentar la sensibilidad. No usarlo si la homologación conceptual o monetaria no es defendible |

**Principio:** cada capa se documenta donde nace, y ninguna cifra imputada se presenta como observada.

## 7. Procedencia de variables

Cada variable del producto llevará una **clase de procedencia**. La tabla final se materializará como metadatos versionados en la FASE 2, por ejemplo `data/metadata/procedencia_variables.csv`, con estas columnas:

| Campo | Contenido |
|---|---|
| `variable` | Nombre en la tabla enriquecida |
| `unidad` | persona / hogar / vivienda |
| `procedencia` | Una de las clases siguientes |
| `fuente` | Archivo y variable de origen (p. ej. `Censo2017.P15`, `CASEN2017.yautcorh`) |
| `regla` | Llave de enlace, fórmula de derivación o identificador de modelo |
| `modelo_id` / `version` | Solo para `imputada_ml`: modelo, versión del pipeline, semilla y fecha |
| `codigos_especiales` | Tratamiento de no aplica / missing |
| `nota_certeza` | Advertencia de interpretación |

| Clase | Definición | Ejemplos | Grado de certeza |
|---|---|---|---|
| `censal_base` | Atributo ya presente en la población de Moreno e idéntico al Censo (verificado) | `PARENTESCO`, `SEXO`, `EDAD`, llaves | Dato censal observado |
| `sintetica_asignada` | Resultado del MILP/GIS de Moreno | `ID_MANZENT`, coordenadas | Asignación de modelo; no es domicilio |
| `censal_enlazada` | Recuperada en este proyecto por llave desde los microdatos censales | `P15`, `P15A`, `ESCOLARIDAD`, `P17`, `P18`, `P01`, `P03A–C`, `P04`, `TIPO_HOGAR` | Dato censal observado |
| `derivada` | Función determinista y documentada de variables observadas | Tamaño del hogar, comuna, atributos de jefatura, grupos educacionales | Tan cierta como sus insumos, sujeta a la regla |
| `imputada_ml` | Predicción o realización de un modelo entrenado en encuesta | Ingreso, licencia, vehículos | Estimación con error. Se acompaña de métricas del modelo |

En la tabla de datos, las variables imputadas llevarán un sufijo o prefijo explícito (por ejemplo `ing_hogar_imp`) para no confundirlas con atributos observados.

## 8. Población de aplicación y universos

| Elemento | Regla propuesta | Justificación | Estado |
|---|---|---|---|
| Hogares para ingreso y vehículos | Solo hogares particulares (`TIPO_OPERATIVO=1`, 236.156) | CASEN y EOD encuestan hogares particulares. Las 393 unidades colectivas no son hogares según Censo | Propuesta; confirmar en FASE 2 |
| Personas para licencia | Personas de hogares particulares; universo de edad por decidir (todas las edades vs ≥17/≥18) | EOD tiene 6 personas de 17 años con licencia; la edad legal general es 18 | Decisión abierta |
| Personas en viviendas colectivas (9.480) | Conservar en la población, con atributos censales, y sin imputaciones de hogar; marcadas `fuera_universo_modelo` | No pertenecen al universo de las encuestas de entrenamiento | Propuesta |
| Geografía | Ingreso: sin geografía como predictor. EOD: comuna como candidata; zona solo con concordancia validada; manzana nunca | CASEN es representativa a nivel regional. La manzana es sintética | Vigente |
