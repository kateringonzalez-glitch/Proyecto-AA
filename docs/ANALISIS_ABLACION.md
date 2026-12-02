# Ablación de contexto y meteorología en validación

## Protocolo y reproducción

El análisis complementario se realizó después de la selección original de Random Forest V1. Se ajustaron tres modelos nuevos con las 5.546 observaciones del train oficial y se evaluaron con las 1.188 observaciones de validation. La variante Contexto usa departamento y mes, Meteorología usa las cuatro variables semanales de V1 y V1 completo combina ambos grupos. El Dummy predice la clase más frecuente de train.

Se conservaron codificación one-hot con categorías desconocidas ignoradas y paso directo de las variables meteorológicas. Los tres bosques usaron 500 árboles, `min_samples_leaf=5`, `max_depth=None`, `max_features="sqrt"`, `class_weight="balanced_subsample"`, `random_state=42` y `n_jobs=-1`. Se mantuvo el orden de filas de los notebooks originales para conservar las muestras generadas por bootstrap bajo la misma semilla.

El script lee las claves de train y validation, además de las columnas necesarias del Parquet supervisado y el CSV histórico de selección. La ejecución se limita a train y validation, sin leer las claves de test. Los modelos nuevos permanecen en memoria y las salidas se guardan en un directorio propio. Las predicciones conservan los identificadores internos y su traducción visible.

Desde la raíz del repositorio, con el entorno de la [guía de instalación](../README.md):

```sh
MPLBACKEND=Agg python -m experimentos.analisis_ablacion_contexto_meteorologia --output /ruta/nueva/ablacion
```

El destino debe ser nuevo. La [metadata de ejecución](../results/analisis_ablacion/metadata.json) registra las versiones, los hiperparámetros, las variables, los conteos y los SHA-256 de las entradas. Antes de guardar, el script compara las 18 métricas de V1 y las 18 del Dummy con sus filas históricas usando tolerancia absoluta de `1e-12` y tolerancia relativa cero. Esa tolerancia cubre redondeo binario y los últimos dígitos del CSV, varios órdenes de magnitud por debajo del cambio mínimo de Accuracy correspondiente a una fila de validation.

## Texto propuesto para el informe

### Metodología · al final de la sección 3.5.11

> Como análisis complementario posterior a la selección, se realizó una ablación de V1 con tres configuraciones de Random Forest: contexto (departamento y mes), meteorología (las cuatro variables semanales) y V1 completo. Se mantuvieron el preprocesamiento correspondiente a cada tipo de variable y los hiperparámetros seleccionados originalmente para V1. Se ajustó cada pipeline con las 5.546 filas de train y se evaluó con las 1.188 filas de validation. Se incluyó un Dummy mayoritario ajustado sobre el mismo train. Se verificó la reproducción del resultado histórico de V1 antes de interpretar la comparación.

### Resultados · subsección complementaria después de la comparación de variantes

> En validación, contexto y meteorología por separado superaron al Dummy en F1 macro y Balanced Accuracy. Con V1 completo, el F1 macro aumentó 0,0815 frente a contexto y 0,0808 frente a meteorología. Balanced Accuracy aumentó 0,0550 y 0,0985, respectivamente. El Dummy obtuvo la mayor Accuracy por predecir siempre la categoría mayoritaria. Su recall fue cero en las tres clases positivas.

**Tabla. Desempeño de la ablación en validation**

| Configuración | Variables | Accuracy | Balanced Accuracy | F1 macro | F1 weighted | Precision macro | Recall macro |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dummy | 0 | 0,6271 | 0,2500 | 0,1927 | 0,4834 | 0,1568 | 0,2500 |
| Contexto | 2 | 0,4310 | 0,3708 | 0,3237 | 0,4733 | 0,3333 | 0,3708 |
| Meteorología | 4 | 0,5261 | 0,3273 | 0,3244 | 0,5262 | 0,3225 | 0,3273 |
| V1 completo | 6 | 0,5749 | 0,4257 | 0,4052 | 0,5793 | 0,3966 | 0,4257 |

**Tabla. Diferencias absolutas en la escala de las métricas, con dirección**

| Comparación | Δ F1 macro | Δ Balanced Accuracy |
|---|---:|---:|
| V1 completo − Contexto | +0,0815 | +0,0550 |
| V1 completo − Meteorología | +0,0808 | +0,0985 |
| Meteorología − Contexto | +0,0007 | −0,0435 |

La magnitud de la última brecha de Balanced Accuracy es 0,0435 a favor de Contexto. Los CSV conservan las cifras con precisión completa.

**Figura. Ablación de contexto y meteorología en validación.** F1 macro y Balanced Accuracy del Dummy y las tres variantes de Random Forest, medidos sobre las mismas 1.188 filas de validation. La escala vertical común va de 0 a 1. [PNG a 300 dpi](../results/analisis_ablacion/comparacion_validation.png) · [SVG vectorial](../results/analisis_ablacion/comparacion_validation.svg)

### Discusión · después de la importancia por permutación

> Contexto y meteorología alcanzaron F1 macro similares, con perfiles de error diferentes. Contexto recuperó más casos de Clúster 3 (30 de 68 frente a 12 con meteorología), mientras meteorología recuperó más semanas Sin detecciones (535 de 745 frente a 383). V1 obtuvo el mayor F1 entre los tres bosques en las cuatro clases. La mejora individual más grande frente a contexto se observó en Sin detecciones (+0,1386 de F1) y frente a meteorología en Clúster 3 (+0,1520). El análisis complementa la importancia por permutación de V1, que identificó a mes, departamento y humedad entre las variables de mayor aporte en el modelo conjunto. La ablación compara modelos con grupos de variables distintos, mientras la permutación mide la sensibilidad de un modelo ya ajustado.
>
> Los resultados se limitan al validation histórico y a hiperparámetros seleccionados para V1, aplicados sin optimización individual de los subconjuntos. El target se construyó retrospectivamente con todo el período y la partición fue aleatoria. Las diferencias describen desempeño predictivo bajo este protocolo. Su significación estadística, interpretación causal y capacidad de generalización temporal quedan sin establecer.

### Conclusión adicional

> En la validación histórica, la combinación de contexto y meteorología mejoró F1 macro y Balanced Accuracy frente a cada grupo por separado bajo la configuración de Random Forest evaluada. Se conservó la solución oficial congelada.

## Resultados por clase

Cada celda presenta precisión, recall y F1, en ese orden.

| Clase (soporte) | Dummy | Contexto | Meteorología | V1 completo |
|---|---|---|---|---|
| Sin detecciones (745) | 0,6271 / 1,0000 / 0,7708 | 0,7753 / 0,5141 / 0,6182 | 0,7210 / 0,7181 / 0,7196 | 0,7705 / 0,7436 / 0,7568 |
| Clúster 1 (185) | 0,0000 / 0,0000 / 0,0000 | 0,2286 / 0,2595 / 0,2430 | 0,1718 / 0,1514 / 0,1609 | 0,2771 / 0,2486 / 0,2621 |
| Clúster 2 (190) | 0,0000 / 0,0000 / 0,0000 | 0,1917 / 0,2684 / 0,2237 | 0,2451 / 0,2632 / 0,2538 | 0,2888 / 0,2842 / 0,2865 |
| Clúster 3 (68) | 0,0000 / 0,0000 / 0,0000 | 0,1376 / 0,4412 / 0,2098 | 0,1519 / 0,1765 / 0,1633 | 0,2500 / 0,4265 / 0,3152 |

El modelo de contexto asignó Clúster 3 a 108 semanas Sin detecciones. En V1 ese error bajó a 38. El recall de Clúster 3 fue ligeramente mayor con contexto que con V1, 30 frente a 29 aciertos. V1 ganó en precisión para esa clase de 0,1376 a 0,2500.

## Evidencia de integridad

Antes y después de la ejecución se compararon los SHA-256 por ruta de los 632 archivos preexistentes bajo `artifacts/`, `data/`, `config/` y `results/`. Las dos listas son idénticas y su SHA-256 común es `362990665040b0321e8346bcb3e8a5dbc79b735fdcd7df692c00aca571c66a20`. Las ocho entradas del [manifiesto oficial](HASHES_ARTEFACTOS_OFICIALES.sha256) coinciden. La [tabla de predicciones](../results/analisis_ablacion/predicciones_validation.csv) permite las comprobaciones posteriores por clave. La [matriz de cada variante](../results/analisis_ablacion/matrices_confusion.csv) se presenta con filas reales y columnas estimadas.


Comprobaciones del 02/12/2026 con Python 3.14.10 y scikit-learn 1.8.0:

- PAA, `python -m pytest -q -ra -p no:cacheprovider`: 140 aprobadas.
- LIDIA, con `PAA_ROOT` definido, `python -m pytest -q -ra -p no:cacheprovider tests/test_unified_dashboard.py -k 'not live_lidia'`: 14 aprobadas, cinco pruebas SQL reales deseleccionadas.
- Comprobación independiente del CSV: las 1.188 claves coinciden con validation, las etiquetas coinciden con el target y las cuatro matrices y sus métricas se reproducen desde las predicciones guardadas.
