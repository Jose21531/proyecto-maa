# Datos del proyecto

Solo están los datos que usa el flujo final (`notebooks/01` a `05`).

| Carpeta | Contenido | Lo usa |
|---|---|---|
| `CASEN/` | CASEN 2017 (`casen_2017.dta`), archivo complementario de provincia y comuna, y libros de códigos | notebook 01 |
| `CENSO/` | Microdatos del Censo 2017 de personas, hogares y viviendas; identificación geográfica (`microdato_censo2017-geografia.csv`); manzanas y entidades (`censo2017_manzanas (2).csv`); y el recorte de la cartografía de manzanas del INE a las 6 comunas (`cartografia_ine/manzanas_gran_concepcion.gpkg`) | notebooks 01 y 05 |
| `EOD/` | Base de la Encuesta Origen-Destino del Gran Concepción 2015 (`BD_EOD_GranConcepcion.xlsx`) | notebooks 01 y 04 |
| `EOD/catastro/` | Catastro de transporte público de la EOD 2015: trazados de taxibuses por línea (`taxibuses_trazados_individuales/`), capa total de trazados (solo para la tabla de operadores), estaciones de Biotrén y trazados de taxicolectivos | notebook 05 |
| `POBLACION_SINTETICA/` | Población sintética de Moreno (2021): viviendas (`hogares_geo_v1`) y personas (`personas_geo_v1`) con su manzana y punto | notebook 01 |
| `procesados/` | Tablas intermedias que genera el flujo (no versionadas) | notebooks 01–04 |

## Archivos grandes

GitHub no acepta archivos de más de 100 MB. Esos archivos se guardan comprimidos y el de personas del Censo se divide
además en cuatro partes. Después de clonar el repositorio, se reconstruyen con:

```bash
python data/restore_large_files.py
```

El script une las cuatro partes del Censo, verifica su SHA-256 y descomprime cinco archivos: CASEN 2017, hogares,
personas y viviendas del Censo, y la tabla de personas de la población sintética. Los originales reconstruidos están
excluidos de Git para no duplicarlos.

## Cartografía del INE

El notebook 01 usa el recorte `CENSO/cartografia_ine/manzanas_gran_concepcion.gpkg` (versionado). Si falta, lo genera
desde `microdatos_manzana.zip` (cartografía nacional del INE, 91 MB, no versionada), que descarga del sitio de geodatos
abiertos del INE si no está en la carpeta.

## Datos retirados

Los archivos de la EOD que el flujo no usa (informes 1 y 2, mediciones de tránsito, calles, zonificación y otros
catastros), las etiquetas del Censo y los proyectos de QGIS de la población sintética se retiraron de la versión
actual. Siguen disponibles en el historial de Git (commits anteriores al 30/11/2026). El informe 3 de la EOD y el
diccionario del Censo están en `docs/`.
