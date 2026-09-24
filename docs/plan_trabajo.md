# Plan de trabajo

## 1. Definición del problema

### Objetivo
Delimitar el problema de investigación y los atributos que se buscará
incorporar a la población sintética.

### Actividades
- Revisar la población sintética existente.
- Identificar variables actualmente disponibles.
- Identificar variables adicionales requeridas para microsimulación.
- Definir fuentes de información.

### Resultado esperado
Definición del problema, pregunta de investigación y alcance del proyecto.

---

## 2. Auditoría de la población sintética

### Objetivo
Comprender la estructura de las bases de hogares y personas generadas
por Moreno (2021).

### Actividades
- Revisar identificadores.
- Analizar variables disponibles.
- Verificar posibilidad de vinculación con microdatos del Censo.
- Documentar diferencias entre población sintética y fuentes originales.

### Resultado esperado
Diccionario de variables y estrategia de vinculación de datos.

---

## 3. ETL y homologación

### Fuentes preliminares
- Censo 2017.
- CASEN 2017.
- EOD Gran Concepción 2015.
- Población sintética.
- GIS / OpenStreetMap.

### Actividades
- Limpieza.
- Transformación.
- Homologación de variables.
- Construcción de bases de entrenamiento.

---

## 4. Enriquecimiento directo desde Censo

Incorporar atributos disponibles en los microdatos censales que actualmente
no están presentes en la población sintética.

Variables potenciales:

- nivel educacional;
- asistencia a educación;
- situación laboral;
- actividad económica;
- características adicionales del hogar y vivienda.

---

## 5. Modelos de Machine Learning

### 5.1 Ingreso del hogar

Baseline:
- Random Forest utilizado por Carreño (2025).

Modelos a evaluar:
- Random Forest;
- Gradient Boosting;
- XGBoost / CatBoost;
- modelos de regresión como referencia.

### 5.2 Vehículos

Evaluar:
- regresión logística;
- Poisson;
- Random Forest;
- modelos de boosting.

### 5.3 Licencia de conducir

Evaluar primero la disponibilidad y compatibilidad de fuentes.

---

## 6. Calibración poblacional

Evaluar si las predicciones individuales reproducen adecuadamente
las distribuciones observadas en las fuentes originales.

Potenciales métodos:

- calibración de probabilidades;
- raking;
- IPF / IPU;
- muestreo restringido.

---

## 7. Validación

Evaluar el proyecto en dos niveles:

### Modelos predictivos
- MAE.
- RMSE.
- R².
- Accuracy / Precision / Recall / F1 según corresponda.

### Población sintética
- distribuciones marginales;
- distribuciones conjuntas;
- diferencias por comuna;
- coherencia espacial.

---

## 8. Población sintética enriquecida

Generar una nueva versión de las bases:

- personas enriquecidas;
- hogares enriquecidos.

Estas constituirán el principal producto de datos del proyecto.

---

## 9. Prototipo de visualización

Desarrollar una aplicación interactiva, preliminarmente mediante Streamlit,
que permita:

- explorar la población;
- filtrar agentes;
- visualizar indicadores;
- visualizar información geográfica;
- analizar resultados de los modelos;
- descargar resultados.

---

## 10. Extensión: movilidad

Si el avance del proyecto lo permite, evaluar:

- propensión a realizar viajes;
- propósito del viaje;
- zonas de destino;
- visualización de flujos origen-destino.

Esta etapa se considera una extensión y no forma parte del MVP inicial.