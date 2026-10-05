# Datos del proyecto

Las carpetas `Casen`, `Censo`, `Synthetic Population - Concepción` y `EOD GRAN CCP FINAL` contienen las fuentes del proyecto. Los archivos que superan o rozan el límite de tamaño de GitHub se almacenan comprimidos. El archivo de personas del Censo se divide además en cuatro partes, cada una menor de 100 MiB.

Después de clonar el repositorio, reconstruye los cinco archivos originales con:

```bash
python data/restore_large_files.py
```

El script une las cuatro partes del Censo, verifica su SHA-256 y descomprime los archivos. Los originales reconstruidos están excluidos de Git para evitar duplicarlos. Los archivos de bloqueo de SIG y los metadatos `__MACOSX` también están excluidos.
