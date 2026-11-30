# Comparación de modelos (FASES 5–6)

Comparación de los modelos de la especificación (Dummy, lineal/logística, Random Forest, XGBoost) con **validación cruzada de 5 folds sobre el 80% de desarrollo**. El 20% de test está guardado en `data/processed/splits/` y **no se ha usado**. Los hiperparámetros son fijos y razonables, sin tuning (ver `scripts/entrenar_modelos.py`).

```bash
python scripts/entrenar_modelos.py            # results/tables/modelos/*_cv_resumen.csv y *_cv_folds.csv
```

Fecha: 22/11/2026. Como todos los modelos usan los mismos folds, las diferencias se comparan **fold a fold** (pareadas). La regla de selección es: el mejor promedio en la métrica principal, siempre que gane de forma consistente entre folds. Si no gana consistentemente, se prefiere el modelo más simple o con mejor métrica complementaria.

## 1. Ingreso del hogar (`yautcorh`, CASEN Biobío urbano, 4.712 hogares de desarrollo)

| Modelo | Variante | RMSE train | **RMSE CV** (± sd) | MAE CV | R² CV | sd(pred)/sd(y) |
|---|---|---|---|---|---|---|
| Random Forest | original · peso `expr` | 786.608 | **807.697** ± 366.334 | 314.787 | 0,322 | 0,58 |
| Random Forest | original · sin peso | 750.698 | 811.969 ± 361.823 | 313.925 | 0,313 | 0,57 |
| Ridge | original · sin peso | 864.263 | 819.222 ± 350.701 | 347.590 | 0,296 | 0,56 |
| XGBoost | log1p · peso `expr` | 840.549 | 827.223 ± 369.201 | 323.808 | 0,287 | 0,57 |
| XGBoost | original · sin peso | 626.570 | 856.666 ± 339.054 | 335.802 | 0,217 | 0,67 |
| Dummy | media | 997.075 | 957.971 ± 322.085 | 472.304 | 0,000 | 0 |
| Ridge | log1p · sin peso | 1.578.125 | 1.331.030 ± 726.865 | 426.151 | −1,01 | 1,51 |

Lectura:

- **Todos los modelos razonables superan al baseline en los 5 folds** (Random Forest: −146 mil pesos de RMSE por fold en promedio). Aun así, la capacidad explicativa es modesta: R² ≈ 0,3.
- La desviación entre folds (±350 mil) proviene de unos pocos hogares con ingresos extremos (hasta 38 millones), que dominan el RMSE del fold donde caen. **Random Forest y Ridge no se separan de forma consistente en RMSE** (RF gana 3 de 5 folds, con 1% de diferencia). En MAE, RF es claramente mejor (314 mil vs 348 mil).
- `log1p` no mejora el RMSE en pesos. En Ridge produce predicciones explosivas al retransformar. En los modelos de árboles reduce levemente el MAE.
- El peso `expr` no cambia los resultados de forma consistente.
- XGBoost sin regularización adicional sobreajusta: RMSE train 627 mil vs CV 857 mil.
- **Las predicciones tienen ~57% de la dispersión del ingreso observado.** Es evidencia directa de que una imputación determinista comprimiría la distribución (FASE 8).

## 2. Licencia que habilita automóvil (EOD, ≥17 años, 16.853 personas de desarrollo, CV agrupada por hogar)

| Modelo | Variante | AP train | **AP CV** (± sd) | ROC-AUC | F1 | Precision | Recall | Brier |
|---|---|---|---|---|---|---|---|---|
| XGBoost | sin peso | 0,768 | **0,704** ± 0,013 | 0,837 | 0,660 | 0,584 | 0,760 | 0,148 |
| Random Forest | sin peso | 0,819 | 0,703 ± 0,012 | 0,834 | 0,657 | 0,584 | 0,754 | 0,149 |
| XGBoost | peso EOD compuesto | 0,760 | 0,702 ± 0,014 | 0,836 | 0,659 | 0,582 | 0,761 | 0,149 |
| Logística | sin peso | 0,699 | 0,696 ± 0,011 | 0,830 | 0,655 | 0,568 | 0,776 | 0,151 |
| Logística | sin peso · balanceada | 0,698 | 0,695 ± 0,011 | 0,830 | 0,655 | 0,570 | 0,771 | 0,169 |
| Dummy | prior | 0,314 | 0,314 ± 0,000 | 0,500 | — | — | — | 0,215 |

F1, precision y recall usan un umbral elegido con una CV interna dentro de cada fold de entrenamiento (umbral ≈ 0,32).

Lectura:

- AP de 0,70 frente a 0,31 del baseline.
- **XGBoost supera a la logística en los 5 folds, pero por poco** (+0,009 AP). Random Forest rinde igual que XGBoost con más sobreajuste (AP train 0,82).
- **Ponderar con factores EOD no mejora** (pierde en 4 de 5 folds). Balancear clases tampoco mejora el AP y descalibra las probabilidades (predice 40% más licencias de las observadas).
- **CV agrupada vs no agrupada:** 0,704 vs 0,707. El optimismo por ignorar el hogar es pequeño, pero se mantiene la CV agrupada por rigor.
- Los modelos sin balancear están bien calibrados (prevalencia predicha/observada ≈ 1,00), lo que importa para la imputación.

## 3. Vehículos del hogar 0/1/2+ (EOD, 6.642 hogares de desarrollo)

| Modelo | Variante | Macro-F1 train | **Macro-F1 CV** (± sd) | F1 0 | F1 1 | F1 2+ | Recall 2+ | Precision 2+ | Accuracy |
|---|---|---|---|---|---|---|---|---|---|
| XGBoost | peso EOD · balanceada | 0,644 | **0,504** ± 0,007 | 0,699 | 0,487 | 0,326 | 0,497 | 0,243 | 0,579 |
| Random Forest | sin peso · balanceada | 0,643 | 0,503 ± 0,014 | 0,712 | 0,465 | 0,333 | 0,554 | 0,238 | 0,579 |
| XGBoost | sin peso · balanceada | 0,646 | 0,501 ± 0,009 | 0,704 | 0,473 | 0,326 | 0,519 | 0,238 | 0,577 |
| XGBoost | sin peso | 0,618 | 0,483 ± 0,013 | 0,747 | 0,511 | 0,191 | 0,126 | 0,407 | 0,637 |
| Logística multinomial | sin peso · balanceada | 0,495 | 0,479 ± 0,015 | 0,703 | 0,422 | 0,311 | 0,621 | 0,208 | 0,551 |
| Logística multinomial | sin peso | 0,463 | 0,453 ± 0,014 | 0,755 | 0,523 | 0,082 | 0,045 | 0,459 | 0,645 |
| Dummy | estratificado | 0,331 | 0,340 ± 0,008 | 0,564 | 0,362 | 0,094 | 0,096 | 0,092 | 0,454 |

Lectura:

- **Balancear las clases es lo que más mejora el Macro-F1:** sin balanceo, la clase 2+ casi no se predice (recall 2–13%).
- **XGBoost balanceado supera a la logística balanceada en los 5 folds** (+0,022). Frente a Random Forest balanceado hay empate (diferencia de 0,002). XGBoost tiene menor variabilidad entre folds.
- Aun así, **la clase 2+ sigue siendo difícil**: F1 ≈ 0,33 y precision ≈ 0,24. Los modelos de árboles sobreajustan (Macro-F1 train 0,64 vs CV 0,50), por lo que el tuning con regularización tiene margen.
- Los errores graves (predecir 0 cuando hay 2+, o viceversa) son ~5%.
- **Precaución para imputar:** el balanceo infla la frecuencia predicha de 2+. Para imputar se usarán probabilidades (y su calibración), no la clase de mayor probabilidad.

## 4. Valor potencial del ingreso (M1 informativo)

Aquí se agrega el **tramo de ingreso EOD observado** (todavía no disponible en la población):

| Target | M0 (sin ingreso) | M1 (con tramo observado) | Ganancia |
|---|---|---|---|
| Licencia · XGBoost | AP 0,704 | AP 0,714 | +0,010 |
| Licencia · Logística | AP 0,696 | AP 0,703 | +0,007 |
| Vehículos · XGBoost bal. | Macro-F1 0,501 | Macro-F1 0,514 | +0,013 |
| Vehículos · Logística bal. | Macro-F1 0,479 | Macro-F1 0,503 | +0,024 |

Incluso con el ingreso observado (el mejor caso), la ganancia es pequeña: educación, actividad, edad y comuna ya capturan buena parte de esa información. Con un ingreso **imputado** (R² ≈ 0,3) la ganancia sería menor. Este es un argumento cuantitativo para no depender de la homologación CASEN–EOD del ingreso.

## 5. Selección preliminar

| Target | Candidato | Por qué | Alternativa |
|---|---|---|---|
| Ingreso | **Random Forest, escala original** | Mejor RMSE promedio y MAE claramente menor; el RMSE empata con Ridge | Ridge (más simple, empate en RMSE) |
| Licencia | **XGBoost, sin peso** | Gana a la logística en 5/5 folds y está bien calibrado | Logística (−0,009 AP, interpretable) |
| Vehículos | **XGBoost balanceado** | Gana a la logística en 5/5 folds y tiene menor variabilidad que RF | Random Forest balanceado (empate) |

Pendiente: confirmación del equipo, tuning con Optuna y una única evaluación en test.
