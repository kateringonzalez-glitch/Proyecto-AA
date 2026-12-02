# Interfaz y validación del prototipo PAA

La aplicación independiente se inicia desde la raíz del repositorio:

```sh
python -m streamlit run app/streamlit_app.py
```

Mantiene las seis variables de `artifacts/metadata_modelo.json`. El modelo serializado incluye el preprocesamiento y no se vuelve a entrenar al usar la interfaz.

## Entrada y evaluación

- Ingreso manual con nombres comprensibles, unidades y mínimos, máximos y medianas observados en train + validation (6.734 filas). Son referencias, no límites físicos ni restricciones de ingreso.
- Ejemplos históricos: las 1.189 claves de test se unen al dataset original por departamento y fecha de inicio de semana. Se comprueba correspondencia uno a uno, etiquetas válidas y separación entre particiones.
- El archivo `app/demo_examples.parquet` conserva sus cinco ejemplos originales: coinciden de forma única con las primeras cinco filas de test, pero la interfaz permite consultar test completo.
- Sólo las seis variables predictoras llegan a `predict()` y `predict_proba()`. La clase real se consulta después para evaluar; nunca se usa como predictor.
- La evaluación distingue acierto exacto, falso positivo de presencia, falso negativo de presencia, subestimación y sobreestimación. Acertar presencia no implica acertar el nivel. En modo manual no se afirma Correcto/Incorrecto.
- Las clases usan una paleta compartida: Sin detecciones `#6B7280`, Clúster 1 `#2563EB`, Clúster 2 `#F59E0B`, Clúster 3 `#DC2626`. Los perfiles de sensibilidad k=4/k=5 mantienen colores propios, sin equipararlos a los niveles de k=3.

Las etiquetas reales son categorías estadísticas del dataset; FIRMS representa detecciones térmicas y no confirma incendios forestales. La meteorología corresponde a la semana objetivo: el prototipo no demuestra alerta anticipada. Test se reservó durante la selección y luego se consultó en sensibilidad y demostración; no debe reutilizarse para elegir otro modelo.

## Coherencia documental

Las interpretaciones de `Analisis_Puntos_4_6_Plus.ipynb` y `results/analisis_puntos_4_6_plus/interpretaciones.md` se contrastaron con las tablas y matrices persistidas. Los valores verificados son:

| Escenario | F1 macro test | Balanced Accuracy |
|---|---:|---:|
| k=3 | 0,3967 | 0,4137 |
| k=4 | 0,3371 | 0,3636 |
| k=5 | 0,2669 | 0,2836 |

Se corrigieron textos antiguos sin modificar las tablas, el modelo ni los datasets. Para k=3, las predicciones del artefacto reproducen la matriz guardada y las métricas oficiales. Para k=4/k=5, las métricas se verificaron desde sus matrices existentes, sin ajustar modelos.

`src/generar_puntos_4_6_plus.py` genera las interpretaciones desde las tablas y conserva las salidas de las celdas de código sin cambios. La función `make_notebook()` por sí sola no entrena; el flujo completo `main()` sí contiene ajustes de modelos y no es necesario para comprobar esta corrección.

## Pruebas pertinentes

```sh
python -m pytest tests/test_inference.py tests/test_official_artifacts.py tests/test_historical_evaluation.py tests/test_analysis_interpretations.py -q
```

Son 28 casos: inferencia (6), artefactos oficiales (7), evaluación histórica/interfaz (9) y coherencia del análisis (6). Incluyen casos reales de los cinco resultados posibles, ambos modos de entrada, rechazo de etiquetas como predictores, correspondencia con las particiones y regeneración documental sin entrenamiento.

La integración con el dashboard anterior se aloja en `pedrodesouza-code/Proyecto-LIDIA`, bajo `dashboard/main.py`. Su entorno se fija por separado y usa los recursos de este repositorio mediante `PAA_ROOT`; no cambia la metodología ni las métricas oficiales. Las clases predichas permanecen iguales; para probabilidades en paralelo se admite el redondeo de sumas de punto flotante, comprobando además igualdad exacta con un hilo en instancias de prueba.

Verificación de publicación del 22/10/2026: los 28 casos anteriores y la suite completa de 100 casos PAA pasaron sin fallos. No se ejecutó el notebook completo ni entrenamientos para esta comprobación.


La presentación utiliza `class_labels.py` tanto en PAA como en el módulo integrado. `predict`, `predict_proba`, el orden de columnas del modelo y las etiquetas reales de los datasets conservan los identificadores originales. Sólo al renderizar se traduce cada etiqueta; no se ordenan ni recalculan probabilidades. Sin detecciones es la categoría previa de cero, no un clúster; los clústeres positivos siguen el orden ascendente de centroides, sin representar una escala externa de riesgo.

## Contrato de entrada del cierre

La API pública y el dashboard integrado usan el mismo validador. Se requieren
las seis variables de V1. Se rechazan nulos, valores no numéricos o no finitos
en campos numéricos, meses fuera de 1–12 o fraccionarios, departamentos fuera
de los 19 del estudio y todas las columnas prohibidas declaradas en la metadata.
La humedad relativa debe estar entre 0 y 100 %, el viento no puede ser negativo
(m/s, según `config/open_meteo.json`) y la precipitación tampoco (mm).
El pipeline serializado conserva la capacidad técnica del codificador de
manejar una categoría no observada. La API restringe esa entrada al dominio estudiado.

En modo manual, una entrada válida fuera de los mínimos o máximos observados
en train + validation genera una advertencia y conserva la estimación.
El gráfico muestra probabilidades del clasificador sin calibración adicional,
asociadas a los identificadores en `model.classes_`.
