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
