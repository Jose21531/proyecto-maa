# Proyecto Semestral — ML y BI

## Descripción

Repositorio correspondiente al proyecto semestral de la asignatura
**MACHINE LEARNING Y BUSINESS INTELLIGENCE**.

## Integrantes

- Rayen Muñoz
- José Luis Erices

## Estructura del repositorio

- `data/`: bases de datos utilizadas en el proyecto.
- `notebooks/`: análisis, exploración y desarrollo de modelos.
- `src/`: funciones y código reutilizable.
- `docs/`: documentación adicional.
- `results/`: resultados, gráficos y métricas obtenidas.

---

## Descripción

El proyecto busca desarrollar un pipeline reproducible para enriquecer una población sintética georreferenciada del Gran Concepción con nuevos atributos socioeconómicos y de movilidad, utilizando integración de distintas fuentes de datos, técnicas de Machine Learning y métodos de validación estadística.

La población sintética base corresponde al trabajo desarrollado por Moreno (2021), construido a partir de información del Censo 2017 y georreferenciado a nivel de hogares e individuos.

El proyecto busca generar una base más completa que pueda ser utilizada posteriormente como input para modelos de actividades, movilidad y microsimulación.

---

## Problema

La población sintética disponible permite representar hogares e individuos georreferenciados del Gran Concepción, pero contiene un conjunto limitado de atributos.

Para aplicaciones posteriores de microsimulación de actividades y transporte se requieren características adicionales de los agentes, como:

- nivel educacional;
- situación laboral;
- ingreso del hogar;
- posesión y cantidad de vehículos;
- licencia de conducir;
- variables asociadas a movilidad.

Parte de estas variables se encuentra disponible directamente en fuentes como el Censo, mientras que otras deben ser estimadas mediante integración de fuentes externas y modelos estadísticos o de Machine Learning.

---

## Pregunta de investigación

**¿Cómo enriquecer una población sintética georreferenciada del Gran Concepción con atributos socioeconómicos y de movilidad no disponibles directamente en el Censo, mediante integración de fuentes y modelos de Machine Learning, preservando su coherencia estadística y espacial para su posterior uso en microsimulación de actividades?**

---

## Solución propuesta

Desarrollar un pipeline de datos que permita:

1. Procesar y homologar información proveniente de distintas fuentes.
2. Recuperar desde el Censo variables disponibles que actualmente no forman parte de la población sintética.
3. Entrenar y comparar modelos de Machine Learning para estimar atributos no observados directamente.
4. Incorporar las predicciones a hogares e individuos sintéticos.
5. Evaluar y calibrar la coherencia estadística de la población enriquecida.
6. Generar una herramienta interactiva para visualizar, validar y explorar los resultados.

---

## Fuentes de datos

Inicialmente se consideran:

- **Censo 2017:** características demográficas, educacionales, laborales, de hogares y viviendas.
- **CASEN 2017:** información socioeconómica, especialmente ingreso de los hogares.
- **Encuesta Origen-Destino Gran Concepción 2015:** variables de movilidad, vehículos y otras características relacionadas con los desplazamientos.
- **Población sintética georreferenciada:** desarrollada por Moreno (2021).
- **Información GIS / OpenStreetMap:** potencialmente utilizada para la representación espacial y etapas posteriores de movilidad.

Las fuentes definitivas y las variables utilizadas serán documentadas durante el desarrollo.

---

## Arquitectura preliminar

La arquitectura propuesta integra distintas fuentes de información con la
población sintética existente, incorporando posteriormente modelos de
Machine Learning, calibración y validación.

```text
                 FUENTES
 ┌────────────┬────────────┬────────────┬──────────────┐
 │ Censo 2017 │ CASEN 2017 │  EOD 2015  │  GIS / OSM   │
 └─────┬──────┴─────┬──────┴─────┬──────┴──────┬───────┘
       │            │            │             │
       └────────────┴──── ETL / HOMOLOGACIÓN ──┘
                             │
                             ▼
                    Población sintética
                      Moreno (2021)
                             │
                  ┌──────────▼──────────┐
                  │ Enriquecimiento     │
                  │ directo desde Censo │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │ Modelos ML          │
                  │                     │
                  │ • ingreso           │
                  │ • vehículos         │
                  │ • licencia          │
                  │ • movilidad         │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │ Calibración         │
                  │ poblacional         │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │ Validación          │
                  │ estadística / GIS   │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │ Población sintética │
                  │ enriquecida v2      │
                  └──────────┬──────────┘
                             │
                             ▼
                             │
                    ┌────────▼─────────┐
                    │ Población        │
                    │ enriquecida v2   │
                    └────────┬─────────┘
                             │
                ┌────────────┴────────────┐
                │                         │
                ▼                         ▼
        ┌───────────────┐        ┌─────────────────┐
        │ Visualización │        │ Extensión       │
        │ / Aplicación  │        │ movilidad       │
        └───────────────┘        │                 │
                                 │ • realiza viaje │
                                 │ • propósito     │
                                 │ • destino       │
                                 └─────────────────┘

```

## Plan de trabajo

El desarrollo del proyecto se organiza en distintas etapas, desde la
auditoría y preparación de los datos hasta el entrenamiento de modelos,
validación y desarrollo del prototipo final.

El plan de trabajo detallado se encuentra en:

[`docs/plan_trabajo.md`](docs/plan_trabajo.md)