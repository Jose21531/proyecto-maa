# Matriz de homologación de variables

Esta matriz separa el **enlace directo** Censo–población sintética de la **comparación conceptual** entre encuestas y Censo. Se construyó revisando los esquemas, registros y diccionarios locales; no constituye una selección final de predictores. Las tablas reproducibles están en `results/tables/eda/` y los cálculos en los tres notebooks `notebooks/01–03`.

> **Actualización 22/11/2026.** La selección de predictores por modelo, con su estado de verificación (V/H/C/D), está en [especificacion_modelos.md](especificacion_modelos.md). La revisión de diccionarios de esa fecha agregó cuatro precisiones a esta matriz:
> 1. 393 de las 236.549 unidades hogar son viviendas colectivas (`TIPO_OPERATIVO=8`).
> 2. CASEN tiene `tipohogar`, con una tipología distinta de `TIPO_HOGAR`.
> 3. La EOD sí tiene `ActividadEconomica` y `OcupacionPrincipal`, aunque con categorías gruesas; su nivel «técnico-profesional» es ambiguo.
> 4. Las submuestras EOD LAB y FDS son disjuntas y cada una expande a la población completa.
>
> Las filas afectadas están marcadas con «(22/11)».

## A. Censo 2017 ↔ población sintética: incorporación directa posible

La población sintética comparte llaves con los microdatos censales. El enlace comprobado fue **721.364/721.364 personas, 236.549/236.549 hogares y 256.016/256.016 viviendas (100% en cada unidad)**, sin duplicados en las llaves censales seleccionadas. `PARENTESCO=P07`, `SEXO=P08` y `EDAD=P09` en las 721.364 personas. La llave de persona es `ID_ZONA_LO/ID_ZONA_LOC + NVIV + NHOGAR + PERSONAN`; hogar usa los tres primeros componentes; vivienda usa zona y `NVIV`. `INDICES` no es llave censal.

El archivo `hogares_geo_v1.shp` representa **viviendas**, no hogares: no contiene `NHOGAR` y 25.225 de sus 256.016 filas tienen `CANT_HOG=0` en Censo. Los hogares se identifican en el archivo de personas. (22/11) De las 236.549 unidades hogar, **236.156 son hogares particulares** (`TIPO_OPERATIVO=1`) y **393 son viviendas colectivas** (`TIPO_OPERATIVO=8`, «no es hogar»), con 9.480 personas `P07=17`. Los modelos de hogar se aplicarán solo a hogares particulares. Los códigos `98`, `99` y equivalentes requieren revisión por variable; “recuperable” expresa vínculo de registro, no que toda respuesta sea válida.

| Variable Censo | Nivel persona/hogar | Disponible actualmente en población sintética | Recuperable | Potencial utilidad | Observaciones |
|---|---|---|---|---|---|
| `P07`, `P08`, `P09` | Persona | Sí: `PARENTESCO`, `SEXO`, `EDAD` | Sí, 100% | Estructura y demografía; predictores comparables | Concordancia exacta comprobada |
| `P10`, `P11`, `P12` | Persona | No | Sí, 100% por llave | Residencia habitual, movilidad residencial y origen | No equivalen a coordenada observada |
| `P13` | Persona | No | Sí, 100% por llave | Asistencia educativa; predictor candidato | Distinguir sí, no, nunca, no aplica y missing |
| `P14`, `P15`, `P15A`, `ESCOLARIDAD` | Persona | No | Sí, 100% por llave | Curso, nivel, finalización, años de educación | Universos y códigos especiales distintos |
| `P17` | Persona | No | Sí, 100% por llave | Situación laboral; predictor candidato | Pregunta sobre semana anterior; 136.055 registros con 98 |
| `P18` | Persona | No | Sí, 100% por llave | Rama de actividad económica | Mayormente no aplica; solo universo pertinente |
| `P16`, `P19`, `P20` | Persona | No | Sí, 100% por llave | Caracterización adicional | Relevancia y universos específicos por evaluar |
| `TIPO_HOGAR` | Hogar | No | Sí, 100% por llave | Estructura y composición | Comparar con estructura derivada de personas |
| `TIPO_OPERATIVO` | Hogar | No | Sí, 100% por llave | Delimitar hogares particulares | Variable de filtro, no predictor automático |
| `P01` | Vivienda | Parcial: `CASA`, `DEPTO` | Sí, 100% por llave | Tipo de vivienda; predictor candidato | Censo conserva tipos más finos; excluir viviendas sin hogar cuando corresponda |
| `P02`, `CANT_HOG`, `CANT_PER` | Vivienda | No | Sí, 100% por llave | Ocupación y composición de vivienda | `CANT_PER` no es siempre tamaño de hogar |
| `P03A`, `P03B`, `P03C`, `P04`, `P05` | Vivienda | No | Sí, 100% por llave | Materiales, dormitorios y agua | Tratamiento de no aplica; compatibilidad externa por comprobar |

**Geografía:** `ID_ZONA_LO` corresponde a `ID_ZONA_LOC` y permite recuperar comuna. `ID_MANZENT` y las coordenadas de los shapefiles se obtuvieron de la asignación y geolocalización **sintética** de Moreno (2021). Los 6.608 códigos de manzana asignados existen en el catastro censal agregado de las 231 zonas (6.611 filas); este catastro incluye celdas `*` suprimidas y no ubica hogares individuales. El microdato de personas/hogares no trae su manzana o dirección verdadera. No se halló polígono censal en `data/Censo/`. La cobertura observada es Concepción, Chiguayante, Penco, San Pedro de la Paz, Talcahuano y Hualpén, aunque el área metropolitana y la EOD abarcan más comunas.


### Priorización de incorporación censal

Todas las variables propuestas se recuperan por las llaves ya verificadas; su valor válido depende del universo y de los códigos especiales. `ESCOLARIDAD` existe **directamente** en el microdato censal y se prefiere a una reconstrucción aproximada. Nivel educacional y años de escolaridad miden dimensiones diferentes y se conservarán ambos en la evaluación futura.

| Variable | Nivel | Código Censo | Ya disponible | Uso microsimulación | Uso ML potencial | Prioridad |
|---|---|---|---|---|---|---|
| Edad | Persona | `P09` | Sí, `EDAD` | Ciclo de vida y actividades | CASEN y EOD, con tope de edad | Core |
| Sexo | Persona | `P08` | Sí, `SEXO` | Caracterización demográfica | CASEN y EOD | Core |
| Parentesco / jefatura | Persona | `P07` | Sí, `PARENTESCO` | Estructura familiar | Jefatura y composición derivada | Core |
| Nivel educacional más alto | Persona | `P15`, complemento `P15A` | No | Actividades de estudio y trabajo | CASEN/EOD, recodificación ordinal | Core |
| Años de escolaridad | Persona | `ESCOLARIDAD` | No | Capital educativo | CASEN `esc`; EOD requiere derivación validada | Core |
| Situación laboral | Persona | `P17` | No | Actividad y restricciones horarias | CASEN/EOD, solo homologación parcial | Core |
| Tamaño del hogar | Hogar | Conteo por `ID_ZONA_LOC+NVIV+NHOGAR` | No como campo | Composición y recursos | CASEN/EOD, igualar universo | Core |
| Tipo de vivienda | Vivienda | `P01` | Parcial: `CASA`/`DEPTO` | Contexto residencial | CASEN/EOD, agregar clases | Core |
| Comuna / zona censal | Hogar/vivienda | `COMUNA`, `ID_ZONA_LOC` | Zona sí; comuna derivable | Cobertura territorial | Comuna EOD candidata; CASEN ingreso sin geografía | Core |
| Rama de actividad | Persona ocupada | `P18` | No | Perfil ocupacional | CASEN condicional; EOD sin equivalente comprobado | Segunda prioridad |
| Dormitorios | Vivienda | `P04` | No | Capacidad residencial | CASEN `v27a`, definición por revisar | Segunda prioridad |
| Materialidad | Vivienda | `P03A`, `P03B`, `P03C` | No | Calidad del entorno habitacional | CASEN muros/piso; EOD no comprobado | Segunda prioridad |
| Tipo/composición de hogar | Hogar | `TIPO_HOGAR`; parentescos `P07` | No | Estructura y roles | Derivados CASEN/EOD sujetos a universo | Segunda prioridad |
| Asistencia educativa | Persona | `P13` | No | Actividad escolar | CASEN/EOD, universo y categorías distintos | Opcional |
| Origen del agua | Vivienda | `P05` | No | Contexto residencial eventual | Baja prioridad actual | Opcional |

`P17` pregunta por actividad en una semana de referencia; CASEN `activ` y los indicadores EOD de trabajo/estudio no replican exactamente pregunta, categorías ni universo. Una posible clasificación común (ocupado, desocupado/busca empleo, estudiante, jubilado/pensionado, inactivo/quehaceres/otro) es **hipótesis de recodificación**, no equivalencia aprobada. `P17` puede incorporarse como atributo útil para microsimulación aun si se descarta como feature. `P18` se interpreta solo para el universo ocupacional aplicable.

## B. CASEN 2017 ↔ Censo 2017: ingreso

CASEN contiene 216.439 personas y 70.948 hogares (`folio`); en Biobío, 21.532 personas y 7.177 hogares. El ingreso del hogar se repite por integrante y se resume tras deduplicar `folio`. La hoja **Ing Cepal** del libro de códigos etiqueta `yautcorh` como «Ingreso autónomo del hogar corregido». Es el **target preliminar continuo** y difiere del ingreso total: se verificó `ytotcorh = yautcorh + ysubh + yaimcorh` en todos los hogares. Su selección busca representar generación de ingresos del hogar sin subsidios monetarios ni alquiler imputado; la documentación disponible no detalla aquí todas las reglas de corrección. `expr` es factor regional, constante dentro de `folio`, empleado una vez por hogar en los descriptivos ponderados. No se usa geografía como predictor.

| Concepto | Variable fuente | Variable Censo | Nivel | Codificación fuente | Codificación Censo | Transformación necesaria | Compatible | Rol | Observaciones |
|---|---|---|---|---|---|---|---|---|---|
| Ingreso autónomo corregido | `yautcorh` | Ausente | Hogar | Continua, ≥0; 248 ceros en Biobío | No existe | Imputación futura al hogar | No directo | target | Concepto elegido preliminarmente; no es ingreso neto EOD |
| Otros ingresos hogar | `ytoth`, `ytotcorh`, `ymonecorh` | Ausentes | Hogar | Montos continuos de composición distinta | No existe | Solo referencia descriptiva | No | no utilizable | No mezclar targets ni incluirlos como X de `yautcorh` |
| Decil/quintil autónomo | `dau`, `qaut` | Ausente | Hogar | 1–10 / 1–5, ordinal derivada | No existe | No usar como predictor del ingreso | No | no utilizable | Derivados del propio ingreso; riesgo de leakage |
| Sexo | `sexo` | `P08` | Persona | 1 hombre, 2 mujer | 1 hombre, 2 mujer | Elegir persona referente, p. ej. jefatura | Sí, condicionado | predictor candidato | Misma codificación; nivel hogar requiere agregación |
| Edad | `edad` | `P09` | Persona | Años; 0–117 en diccionario | Años; 100 top coded | Elegir jefatura; considerar tope censal | Sí, condicionado | predictor candidato | Evitar equiparar >100 a edad exacta |
| Jefatura | `pco1=1` | `P07=1` | Persona/hogar | Jefe(a)=1 | Jefe/a=1 | Filtrar una jefatura por hogar | Sí | predictor candidato | Resto de parentescos no comparte categorías |
| Educación: años | `esc` | `ESCOLARIDAD` | Persona | Años, edad ≥15 | Años, 98/99 especiales | Restringir universo y comparar topes | Parcial | predictor candidato | Usar atributo de jefatura o agregado del hogar |
| Educación: nivel | `e6a`/`educc` | `P15`, `P15A` | Persona | 17 niveles / agregado 0–6, 99 | P15 1–14, 98/99 | Tabla de grupos comunes; revisar completitud | Parcial | predictor candidato | No igualar códigos por número |
| Rama de actividad | `rama4_sub_rev3` y agregados | `P18` | Persona ocupada | Clasificación económica detallada CASEN | Rama censal agregada, no aplica fuera de ocupados | Comparar clasificaciones y universo antes de agregar | Parcial | predictor candidato | No disponible para todos los integrantes |
| Asistencia educativa | `e3`/`asiste` | `P13` | Persona | Sí/no | Sí/no/nunca, 98/99 | Universo aplicable y “nunca” separado | Parcial | predictor candidato | `asiste` es derivada |
| Actividad laboral | `activ` | `P17` | Persona | 1 ocupado, 2 desocupado, 3 inactivo; missing | Ocho situaciones, 98/99 | Agrupar solo tras comparar criterios | Parcial | predictor candidato | No equivalencia exacta de pregunta/período |
| Tamaño de hogar | `numper` | Conteo `P07`/`NHOGAR` | Hogar | Personas, excluye SDPA | Conteo de personas por llave | Definir mismo universo de residentes | Parcial | predictor candidato | No usar `CANT_PER` de vivienda como sustituto automático |
| Tipo vivienda | `v1` | `P01` | Vivienda/hogar | Casa aislada/pareada, depto con/sin ascensor, otros | Casa, departamento, otros | Agregar a casa/depto/otro | Parcial | predictor candidato | Categorías residuales y hogares compartidos |
| Dormitorios | `v27a` | `P04` | Vivienda | Número de dormitorios | Número de dormitorios con especiales | Comparar definición de pieza y no aplica | Parcial | predictor candidato | Código CASEN verificado en hoja V del libro |
| Material muros/piso | `v2`, `v4` | `P03A`, `P03C` | Vivienda | Códigos propios CASEN | Códigos propios Censo | Mapa de materiales comunes, no por número | Parcial | predictor candidato | Revisar categorías y missing |
| Tipo/composición de hogar | `pco1` y miembros por `folio`; `tipohogar` | `TIPO_HOGAR`/`P07` | Hogar/personas | Relación con jefatura; `tipohogar`: unipersonal, nuclear mono/biparental, extenso mono/biparental, censal | Tipo censal (unipersonal, nuclear monoparental, biparental sin/con hijos, compuesto, extenso, sin núcleo) / parentesco | Derivar composición desde parentesco con mismo universo; **no** cruzar `tipohogar` con `TIPO_HOGAR` (22/11) | Parcial | predictor candidato | Validar hogares múltiples en una vivienda |
| Tenencia vivienda | `v13` | Ausente en microdato censal revisado | Hogar | Propia/arriendo/otros | No existe | Ninguna validada | No | no utilizable | No confundir con ocupación `P02` |
| Componentes/derivados del ingreso | `yauth`, `ysubh`, `yaimh`, `yaimcorh`, deciles | Ausentes | Hogar | Montos y tramos derivados | No existe | Excluir de X para `yautcorh` | No | no utilizable | Contaminación del target y ausencia en Censo |
| Región y expansión | `region`, `expr` | `REGION`; factor ausente | Persona/hogar | Código territorial; peso | Código territorial | `expr` se usa hoy en descriptivos; `sample_weight` futuro por evaluar | No como X | no utilizable | Ubicación excluida del modelo de ingreso; el peso no es feature |

## C. EOD 2015 ↔ Censo 2017: licencia y vehículos

Las hojas LAB/FDS reúnen 26.328 personas y 8.303 hogares distintos. `TenenciaLicenciaConducir`: 1–5 = alguna clase de licencia, 6 = No; no se observaron missing ni “No aplica” como código aparte. `NumeroVehiculos` registra 0–5 por hogar; no demuestra propiedad, tipo de automóvil ni acceso exclusivo. `TramoVehiculo` ya es una categoría derivada 0/1/2/3+ y no reemplaza la distribución original.

| Concepto | Variable fuente | Variable Censo | Nivel | Codificación fuente | Codificación Censo | Transformación necesaria | Compatible | Rol | Observaciones |
|---|---|---|---|---|---|---|---|---|---|
| Licencia | `TenenciaLicenciaConducir` | Ausente | Persona | 1–5 tipos; 6 No | No existe | Agregar 1–5 a Sí solo si se define target binario | No directo | target | 6 menores de 18 con 1–5; revisar universo |
| Vehículos | `NumeroVehiculos` | Ausente | Hogar | Entero observado 0–5 | No existe | Eventual 0/1/2+ por evaluar | No directo | target | 637 hogares tienen ≥2 (7,7%) |
| Disponibilidad | `DisponibilidadVehiculo` | Ausente | Hogar | 1 Sí, 2 No, 292 missing | No existe | No sustituir a cantidad sin resolver discordancias | No directo | no utilizable | 28 respuestas observadas discrepan entre disponibilidad y cantidad |
| Tramo vehículos | `TramoVehiculo` | Ausente | Hogar | 0/1/2/3+ derivada | No existe | No usar como predictor del número | No | no utilizable | Filtraría información del target |
| Sexo | `Sexo` | `P08` | Persona | 1 masculino, 2 femenino | 1 hombre, 2 mujer | Normalizar etiquetas | Sí | predictor candidato | Misma partición observada |
| Edad | `Edad` | `P09` | Persona | Años | Años; 100 y más top coded | Revisar topes y universo de licencia | Sí, condicionado | predictor candidato | Edad de elegibilidad por definir |
| Parentesco/jefatura | `Parentesco` | `P07` | Persona | 1 jefe, 2 pareja, 3 hijo, 4+ otros | 1 jefe, 2 cónyuge, 3–4 pareja, 5–6 hijos, etc. | Recodificación por grupos | Parcial | predictor candidato | Códigos diferentes; agrupación pierde detalle |
| Nivel y curso | `EscolaridadNivel`, `EscolaridadCurso` | `P15`, `P14` | Persona | 1–8 nivel EOD, curso | 1–14 nivel, 0–8 curso, especiales | Tabla conceptual de niveles | Parcial | predictor candidato | No equivalencia numérica directa. (22/11) EOD «4. Técnico-profesional» se interpreta como técnico superior (`P15` 11). La media TP del Censo (`P15` 8, 10) va a «media»: la distancia EOD–Censo baja de 0,154 a 0,060 ([diagnostico_premodelado.md](diagnostico_premodelado.md)) |
| Años de escolaridad | No hay campo directo verificado; `EscolaridadNivel` + `EscolaridadCurso` | `ESCOLARIDAD` | Persona | Nivel y curso, no años directos | Años numéricos observados | Solo derivar años si tabla de equivalencia y universo son defendibles | No comprobada | predictor candidato | Condicionado a una derivación validada; no suponer que curso equivale a años totales |
| Trabajo | `ActividadTrabaja` | `P17` | Persona | 0 No, 1 Sí | 1–3 trabajo/empleo; otros estados | Comparar referencia temporal y definir trabajo | Parcial | predictor candidato | (22/11) EOD tiene siete indicadores binarios no excluyentes (`ActividadTrabaja`, `Cesante`, `BuscaTrabajo1Vez`, `Estudia`, `DuenaCasa`, `Jubilado`, `Otro`). `P17` admite una respuesta: se propone una regla de precedencia en el orden de `P17` |
| Estudio | `ActividadEstudia` | `P13`/`P17` | Persona | Indicador EOD de estudio | Asistencia y situación de semana anterior | Alinear universo y período | Parcial | predictor candidato | No equiparar estudiar con inactividad laboral |
| Rama de actividad | (22/11) `ActividadEconomica` (8 grupos: industria, comercio, salud, educación, servicios, habitacional, sector público, otro); `OcupacionPrincipal` (9 categorías de ocupación) | `P18` | Persona ocupada | Grupos gruesos EOD | Rama censal A–U | Correspondencia aproximada con secciones CIIU, no validada | Parcial, gruesa | no prioritaria | Útil como atributo censal aunque no entre a EOD |
| Tamaño familiar | `TamanoFamiliar` | Conteo por `NHOGAR` | Hogar | Entero | Derivado de personas | Igualar universo de integrantes | Parcial | predictor candidato | Revisar personas en viviendas colectivas |
| Tipo vivienda | `TipoVivienda` | `P01` | Vivienda/hogar | 1 casa, 2 casa condominio, 3 depto, 4 otro | 1 casa, 2 depto, 3–10 otros | Agregar a casa/depto/otro | Parcial | predictor candidato | Casa en condominio sigue siendo casa |
| Dormitorios/materialidad | No se verificaron campos equivalentes en hogar EOD | `P04`, `P03A`–`P03C` | Vivienda | No comprobada | Número/materiales | Ninguna validada | No comprobada | no utilizable | Incorporables desde Censo para microsimulación |
| Composición de hogar | `Parentesco` y `TamanoFamiliar` | `P07`, `TIPO_HOGAR` | Hogar/personas | Parentesco y tamaño EOD | Parentesco y tipo censal | Derivar grupos comunes y validar universos | Parcial | predictor candidato | No igualar `TamanoFamiliar` con tipo de hogar |
| Comuna hogar | `DireccionComuna` | `COMUNA` | Hogar | Nombre, 10 comunas | Código, 6 comunas en sintética | Normalizar nombre→código; restringir cobertura | Sí, condicionado | predictor candidato | Nivel espacial defendible; evaluar uso posterior solo EOD |
| Zona EOD | `Zona_Hogar` | `ID_ZONA_LOC` | Hogar | 289 códigos observados; polígonos `ZONA` | 231 zonas censales sintéticas | Concordancia/intersección documentada | No comprobada | no utilizable | Códigos distintos y años 2015/2017 |
| Distrito/manzana | No se verificó equivalente en tablas EOD de hogar/persona | `DC`/`ID_MANZENT` asignada | Hogar | Sin llave comparable | Distrito censal; manzana sintética | No procede hoy | No | no utilizable | No asumir precisión de manzana EOD |
| Ingreso familiar EOD | `TramoIngresoHogar` | Ausente; futuro `yautcorh` imputado | Hogar | 1 bajo, 2 medio, 3 alto; 9 sin etiqueta verificada | No existe | Homologar concepto, año y umbrales antes de recodificar | Condicional | predictor candidato | Candidato para licencia/vehículos; EOD solo conserva tramo neto mensual |
| Factores | `FEH*FCHTH`, `FEP*FCTH*FCSE` | Ausentes | Hogar/persona | Pesos positivos | No existe | Usar hoy en descriptivos según unidad; `sample_weight` futuro por evaluar | No como X | no utilizable | Los factores no son features. (22/11) LAB (6.924 hogares) y FDS (1.379) son muestras disjuntas y cada una expande a la población completa (≈296.517 y ≈283.326 hogares). Para usar los factores como pesos de entrenamiento hay que reescalarlos por submuestra |

### Regla territorial y de validación futura

Comuna es el cruce territorial verificable entre Censo/sintética y EOD, con cobertura desigual. La cartografía EOD contiene 372 polígonos y cubre los 289 códigos `Zona_Hogar` observados. Un control interno encuentra 8 hogares de `Zona_Hogar=1263` declarados en Concepción mientras el polígono indica Chiguayante; esa discordancia debe resolverse antes de usar una concordancia espacial. No se encontró concordancia directa entre `ZONA` de la EOD e `ID_ZONA_LOC` censal en los archivos revisados. Una superposición geográfica requeriría armonizar CRS (SIRGAS 2000 geográfico frente a WGS84/UTM 19S), delimitar polígonos/zonas censales y evaluar áreas fronterizas; los puntos sintéticos no permiten recuperar el domicilio real. Ninguna variable de manzana se incorpora al futuro predictor EOD en esta etapa.

Para modelar más adelante: separar entrenamiento y prueba antes de ajustar transformaciones; incorporar codificación/imputación en pipelines y validación cruzada; comparar métricas acordes al desbalance y justificar importancia de variables. Esas etapas no se implementan aquí.

## D. Homologación de ingreso CASEN 2017 ↔ EOD 2015

| Dimensión | CASEN `yautcorh` | EOD `TramoIngresoHogar` | Estado / acción |
|---|---|---|---|
| Concepto | Ingreso **autónomo corregido del hogar**; excluye subsidios monetarios y alquiler imputado del total corregido | **Ingreso familiar neto**; el libro y el Informe 3 no detallan componentes, descuentos ni mecanismo exacto de obtención | Equivalencia conceptual **no demostrada**; solicitar definición operativa antes de transportar valores |
| Unidad/universo | Monto continuo por `folio`, deduplicado a hogar; encuesta regional | Tramo por `Folio` de hogar EOD; `MontoIngresoPersonal` e `IngresoPersonal` son de persona | Mantener nivel hogar; no sumar montos individuales como sustituto automático |
| Categorías | Pesos continuos, incluso cero | 1: bajo hasta aprox. $400.000 mensuales; 2: medio $400.001–$1.200.000; 3: alto desde aprox. $1.200.001; 9: presente sin etiqueta verificada | Tratar 9 como no interpretable. El diccionario dice «inferior a 400.000» y «superior a 1.200.001», mientras el Informe 3 §12.4.3 tabula 0–400.000, 400.001–1.200.000 y 1.200.001 o más. Resolver inclusividad exacta antes de recodificar ingresos continuos |
| Año/moneda | Pesos de CASEN 2017; periodicidad específica del agregado a confirmar | Umbrales nominales mensuales de EOD 2015 | **No aplicar** límites de 2015 directamente sobre ingresos expresados en pesos 2017 |
| Transformación futura | Ingreso continuo imputado con incertidumbre | Tramo observado | Si se confirma compatibilidad: límites EOD $2015 → actualizar por IPC oficial al período comparable → límites en $2017 → asignar tramo; no implementado porque falta serie IPC apropiada en el repositorio |
| Resolución | Conserva variación dentro del tramo | Solo 3 grupos interpretados | La conversión continuo→tramo pierde información y puede amplificar errores cerca de los cortes |

El flujo hipotético es CASEN → modelo de ingreso → ingreso continuo imputado → homologación conceptual y temporal → posible tramo EOD → modelos EOD de licencia y vehículos. Entrenar con ingreso observado EOD y aplicar después ingreso imputado genera un posible cambio de distribución que deberá verificarse. Para EOD, comuna es feature geográfica candidata tras normalización y restricción a la cobertura sintética; zona necesita concordancia validada y manzana no tiene resolución comparable. Ingreso CASEN permanece sin geografía como predictor.

## Anexo técnico: variables para la presentación

Esta tabla resume códigos **observados en los datos o documentados en los diccionarios locales**. Las categorías resumidas no constituyen todavía una recodificación común. Los códigos especiales deben tratarse según la fuente y el universo antes de integrar o modelar.

| Variable | Nivel | Fuente | Código original | Tipo | Valores/categorías resumidas | Uso |
|---|---|---|---|---|---|---|
| Edad | Persona | Censo / sintética | `P09` / `EDAD` | Numérica | Años; Censo codifica 100 y más en el extremo | Existente; ciclo de vida y predictor candidato |
| Sexo | Persona | Censo / sintética | `P08` / `SEXO` | Categórica | 1 hombre, 2 mujer | Existente; demografía y predictor candidato |
| Parentesco | Persona | Censo / sintética | `P07` / `PARENTESCO` | Categórica | 1 jefatura; 2–19 otras relaciones, servicio doméstico y personas fuera de hogares particulares | Existente; estructura del hogar |
| Nivel educacional | Persona | Censo | `P15`, complemento `P15A` | Categórica ordinal por nivel | `P15` 1–14: desde educación inicial a doctorado, incluye sistema antiguo; 98/99 especiales | Integración directa; posible predictor tras homologación |
| Escolaridad | Persona | Censo | `ESCOLARIDAD` | Numérica | Años de estudio observados; códigos especiales por depurar | Integración directa; distinto de nivel educacional |
| Situación laboral | Persona | Censo | `P17` | Categórica | 1–3 trabajo/empleo; 4 búsqueda; 5 estudio; 6 quehaceres; 7 jubilación/pensión/rentas; 8 otra; 98/99 especiales | Integración directa; microsimulación, predictor condicionado |
| Tamaño del hogar | Hogar | Censo / sintética | Conteo por `ID_ZONA_LOC+NVIV+NHOGAR` | Numérica derivada | Personas por llave de hogar; no confundir con `CANT_PER` de vivienda | Integración derivada; composición y predictor candidato |
| Tipo de vivienda | Vivienda | Censo / sintética parcial | `P01` / `CASA`, `DEPTO` | Categórica | 1 casa, 2 departamento, 3–10 otros tipos/operativos; 0/11 especiales | Integración directa; contexto residencial |
| Comuna | Hogar/vivienda | Censo / sintética | `COMUNA` derivada desde `ID_ZONA_LOC` | Categórica territorial | Seis comunas cubiertas por la sintética | Cobertura; candidata solo para EOD |
| Rama de actividad | Persona con universo aplicable | Censo | `P18` | Categórica | Letras A–U; Z no declarada; 98/99 especiales | Integración directa de segunda prioridad; posible predictor CASEN |
| Dormitorios | Vivienda | Censo | `P04` | Ordinal de conteo | 0–5 piezas; 6 = seis o más; 98/99 especiales | Integración directa de segunda prioridad |
| Materialidad | Vivienda | Censo | `P03A`, `P03B`, `P03C` | Categórica | Material de muros, techo y piso; códigos propios por componente | Integración directa de segunda prioridad |
| Tipo/composición de hogar | Hogar / personas | Censo | `TIPO_HOGAR`; `P07` para composición | Categórica / derivada | 1 unipersonal, 2–4 nucleares, 5 compuesto, 6 extenso, 7 sin núcleo; 98 no aplica | Integración directa o derivación validada |
| Ingreso autónomo corregido | Hogar | CASEN 2017 | `yautcorh` | Numérica continua | Monto no negativo; 248 ceros entre 7.177 hogares de Biobío | Target preliminar de regresión; imputación futura al hogar |
| Licencia de conducir | Persona | EOD 2015 | `TenenciaLicenciaConducir` | Categórica | 1–5 clases de licencia; 6 no | Target binario futuro (1–5 sí, 6 no) |
| Número de vehículos | Hogar | EOD 2015 | `NumeroVehiculos` | Conteo | Valores observados 0–5; 0/1/2+ solo agrupación exploratoria | Target futuro de hogar |
| Tramo de ingreso familiar neto | Hogar | EOD 2015 | `TramoIngresoHogar` | Ordinal con código no definido | 1 bajo, 2 medio, 3 alto; 9 sin etiqueta verificada; cortes nominales 2015 con extremos ambiguos | Predictor EOD candidato solo tras homologación conceptual/monetaria |
