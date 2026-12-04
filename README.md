# PAA 2026 — Clasificación de niveles de actividad FIRMS en Uruguay

Proyecto de Aprendizaje Automático que clasifica el nivel semanal de actividad FIRMS para cada uno de los 19 departamentos de Uruguay. La unidad de análisis es `departamento–semana`, el período objetivo es 2018–2025 y las fuentes principales son las detecciones satelitales FIRMS y la meteorología de Open-Meteo.

El proyecto incluye la preparación del panel, construcción reproducible del target multiclase, comparación de modelos y representaciones de variables, un Pipeline entrenado para inferencia y un prototipo funcional en Streamlit.

> FIRMS registra focos de calor o anomalías térmicas. Una detección FIRMS no confirma por sí sola un incendio forestal.

## Relación con el Proyecto de Ingeniería de Datos

El PAA continúa el PID [Proyecto-LIDIA](https://github.com/pedrodesouza-code/Proyecto-LIDIA). Reutiliza el antecedente regional de detecciones FIRMS y el dashboard Streamlit de LIDIA como entorno de integración. La extracción homogénea Open-Meteo, el panel de modelado, el target estadístico, la comparación supervisada, el artefacto Random Forest V1 y el módulo de inferencia se desarrollaron para el PAA. El paquete de inferencia independiente contiene los recursos necesarios para ejecutarse.

La comprobación de cierre usó PAA `796b9d1` y LIDIA `88132e3`. La revisión mínima de PAA para el módulo integrado es `7c5ec46edb6bd184385de3d2bf0364529840a7b3`. Estos identificadores corresponden a las revisiones comprobadas localmente. Los enlaces definitivos se fijan con el paquete institucional.

## Objetivo

Clasificar el nivel semanal de actividad FIRMS de cada departamento utilizando contexto espacial y temporal junto con variables meteorológicas. El resultado es una estimación contemporánea de actividad FIRMS, no una predicción directa de incendios ni un pronóstico anticipado: las variables meteorológicas corresponden a la misma semana objetivo.

Las categorías `Sin detecciones`, `Clúster 1`, `Clúster 2` y `Clúster 3` son clases estadísticas internas. No constituyen niveles oficiales de riesgo. Los clústeres positivos se numeran según el orden ascendente de sus centroides. `Sin detecciones` es una categoría definida previamente para conteo cero y no un clúster de K-Means.

La nomenclatura visible se traduce desde los identificadores originales mediante `src/class_labels.py`; el modelo, los códigos, los datasets y las particiones conservan su contrato original. Para actualizar las figuras sin ajustar modelos: `python -m src.refresh_presentation`. Ver [informe de la corrección](docs/CORRECCION_NOMENCLATURA.md).

## Flujo metodológico

```text
FIRMS
  ↓
panel departamento–semana
  ↓
ceros separados + log1p y K-Means sobre semanas positivas
  ↓
nivel_actividad_firms
  ↓
dataset supervisado
  ↓
experimentación V1–V4
  ↓
Random Forest V1
  ↓
Pipeline serializado
  ↓
inferencia y Streamlit
```

## Target

Las semanas sin detecciones se conservan explícitamente. Sobre las observaciones positivas se aplica K-Means con `k=3` a `log1p(cantidad_detecciones)` y se ordenan los centroides para asignar nombres interpretables:

| Clase | Cantidad de detecciones | Observaciones |
|---|---:|---:|
| Sin detecciones | 0 | 4.967 |
| Clúster 1 | 1 | 1.237 |
| Clúster 2 | 2–4 | 1.266 |
| Clúster 3 | 5–173 | 453 |

Estas clases son una discretización estadística de actividad FIRMS, no categorías naturales ni niveles confirmados de riesgo de incendio.

K-Means fue ajustado sobre todas las observaciones positivas del período histórico objetivo 2018–2025, antes del split supervisado. Esto mantiene una única definición descriptiva del target, pero permite que su discretización conozca la distribución de validation y test; se documenta como limitación metodológica.

La separación entre ceros y conteos positivos sigue solamente una lógica conceptual semejante a la de los modelos *hurdle*: el proyecto no ajusta un modelo *hurdle* ni un modelo de conteo inflado en ceros. La transformación `log1p` reduce la influencia de la cola derecha antes de aplicar K-Means. La solución `k=3` equilibra separación, tamaño de los grupos e interpretabilidad; no fue elegida por maximizar mecánicamente Silhouette, cuyo máximo entre `k=2` y `k=5` aparece en `k=5`.

## Variables del modelo final

Después de comparar V1–V4, la solución seleccionada utiliza:

- `departamento`
- `mes`
- `temperature_2m_max_mean_weekly`
- `relative_humidity_2m_min_mean_weekly`
- `wind_speed_10m_max_mean_weekly`
- `precipitation_sum_weekly`

`cantidad_detecciones` de la semana objetivo **no se utiliza como predictor**. Las variantes con antecedentes FIRMS no mejoraron el mejor resultado de Random Forest, por lo que el modelo final utiliza V1.

## Experimentación

Se compararon cuatro familias:

- `DummyClassifier`, como línea base mayoritaria;
- Regresión Logística;
- Random Forest;
- HistGradientBoosting.

Cada modelo aplicable se evaluó con:

- V1: contexto + meteorología;
- V2: V1 + lags FIRMS;
- V3: V1 + históricos FIRMS agregados;
- V4: todas las variables permitidas.

Las particiones se construyeron mediante un split **aleatorio estratificado**, con `random_state=42`: 5.546 filas de train, 1.188 de validation y 1.189 de test. No es un corte temporal ni una evaluación de extrapolación estricta hacia años futuros.

Mejores resultados de validation:

| Modelo | Variante | F1 macro | Balanced Accuracy |
|---|---:|---:|---:|
| DummyClassifier | — | 0,1927 | 0,2500 |
| Regresión Logística | V3 | 0,3641 | 0,4229 |
| Random Forest | V1 | **0,4052** | **0,4257** |
| HistGradientBoosting | V3 | 0,3565 | 0,3505 |

Las 21 configuraciones ejecutadas están en [`results/experimentos_entregable3.csv`](results/experimentos_entregable3.csv).

## Solución seleccionada

La solución final es **Random Forest + V1**, con:

- `n_estimators=500`;
- `min_samples_leaf=5`;
- `max_depth=None`;
- `max_features="sqrt"`;
- `class_weight="balanced_subsample"`;
- `random_state=42`.

Fue seleccionada antes de consultar test por su mayor F1 macro y Balanced Accuracy en validation, su mejora frente al baseline y su menor dependencia operacional al no requerir antecedentes FIRMS.

## Evaluación final

Después de congelar modelo, variables e hiperparámetros, se entrenó con train + validation y se realizó la evaluación principal sobre test. La sensibilidad y la demostración consultaron después las mismas claves.

| Métrica | Test |
|---|---:|
| Accuracy | 0,5559 |
| Balanced Accuracy | 0,4137 |
| Precision macro | 0,3886 |
| Recall macro | 0,4137 |
| F1 macro | 0,3967 |
| F1 weighted | 0,5720 |

El Dummy obtuvo un F1 macro aproximado de 0,1926 en el mismo test. No se prioriza Accuracy porque `Sin detecciones` es mayoritaria y esa métrica puede ocultar diferencias importantes entre clases.

El análisis posterior de sensibilidad `k=3/k=4/k=5` reutiliza test para estudiar qué ocurre al fragmentar las clases positivas, pero no se utilizó para seleccionar nuevamente el modelo ni sus hiperparámetros. La metadata conserva dos bloques. Las métricas de validation proceden de la selección con ajuste en train. Las métricas de test corresponden al Pipeline serializado, ajustado con train + validation.

## Limitaciones

- FIRMS no equivale a un incendio confirmado.
- El target surge de una discretización estadística del conteo.
- `Clúster 1` continúa siendo una clase difícil de distinguir y `Clúster 3` es minoritaria.
- Persisten confusiones entre niveles, incluidas algunas no adyacentes.
- La meteorología corresponde a la semana objetivo; un uso anticipado requeriría pronósticos equivalentes disponibles al momento de inferencia.
- K-Means fue ajustado sobre los positivos de todo 2018–2025 y no exclusivamente sobre train.
- El split supervisado es aleatorio estratificado; semanas cercanas de un mismo departamento pueden pertenecer a particiones diferentes.
- Las features FIRMS históricas se construyeron antes del split; la solución final V1 no las utiliza.
- El análisis de sensibilidad `k=3/k=4/k=5` se realizó después de seleccionar el modelo y volvió a consultar test. No modifica las métricas oficiales, pero test no debe reutilizarse para nuevas decisiones.
- Las importancias predictivas no deben interpretarse como relaciones causales.
- El prototipo tiene alcance TRL 5 y no es un sistema productivo.

## Estructura del repositorio

```text
PAA/
├── app/
│   ├── demo_examples.parquet
│   └── streamlit_app.py
├── archive/
│   ├── README.md
│   ├── analisis_antiguos/
│   ├── clasificacion_binaria/
│   ├── clustering_meteorologico/
│   ├── entregable2/
│   ├── fuentes_lidia_no_utilizadas/
│   └── nesterov/
├── artifacts/
│   ├── metadata_modelo.json
│   └── modelo_final.joblib
├── config/
├── data/
├── experimentos/
│   ├── 00_Preparar_Splits.ipynb
│   ├── Experimento_01_Dummy.ipynb
│   ├── Experimento_02_LogisticRegression.ipynb
│   ├── Experimento_03_RandomForest.ipynb
│   ├── Experimento_04_HistGradientBoosting.ipynb
│   └── Comparacion_Modelos.ipynb
├── results/
│   └── experimentos_entregable3.csv
├── src/
│   └── inference.py
├── tests/
│   └── test_inference.py
├── Calidad_Preparacion_Datos.ipynb
├── Analisis_No_supervisado.ipynb
├── Preparacion_Dataset_Modelado.ipynb
├── Auditoria_Coherencia_PAA.ipynb
├── registro_uso_IA.md
└── requirements.txt
```

Los artefactos oficiales están inventariados en [`docs/ARTEFACTOS_OFICIALES_PAA.md`](docs/ARTEFACTOS_OFICIALES_PAA.md). `archive/` conserva el Entregable 2, clasificación binaria, clustering meteorológico, Nesterov y análisis anteriores exclusivamente para trazabilidad; ninguno participa en la generación de las cifras oficiales actuales.

## Instalación y prototipo Streamlit

Desde la raíz del repositorio, con Python 3.14.10, la versión usada en la comprobación de cierre:

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-inference.txt
python -m pip check
python -m streamlit run app/streamlit_app.py
```

La aplicación usa el modelo y la metadata de `artifacts/`, el Parquet supervisado y los tres Parquet de claves en `data/processed/modelado/splits/`. El modo histórico recupera las 1.189 etiquetas reales uniendo por departamento y fecha de inicio de semana. El modo manual usa las claves de train y validation para calcular referencias de desarrollo. `app/demo_examples.parquet` conserva cinco ejemplos para trazabilidad y pruebas.

### Ejecución integrada en LIDIA

Desde la raíz de la revisión compatible de LIDIA, en su entorno virtual:

```sh
python -m pip install -r requirements-dashboard.txt
export PAA_ROOT=/ruta/absoluta/al/repositorio/PAA
python -m streamlit run dashboard/main.py --server.address=127.0.0.1 --server.port=8503 --server.enableCORS=true
```

Abrir la página **PAA — Aprendizaje automático** en `http://127.0.0.1:8503/paa`. Su inferencia funciona con los archivos de `PAA_ROOT`. PostgreSQL se utiliza en las secciones ambientales de LIDIA. La verificación para documentar una ejecución institucional está en la [guía del servidor](docs/VERIFICACION_SERVIDOR_UTEC.md).

## Inferencia sin reentrenar

No es necesario volver a ejecutar los notebooks. [`artifacts/modelo_final.joblib`](artifacts/modelo_final.joblib) contiene el preprocessing y el clasificador dentro de un único Pipeline; [`artifacts/metadata_modelo.json`](artifacts/metadata_modelo.json) documenta variables, clases, versiones, configuración y métricas.

La API real de [`src/inference.py`](src/inference.py) se utiliza así:

```python
import pandas as pd
from src.inference import load_model, predict, predict_proba
from src.class_labels import present

entrada = pd.DataFrame([{
    "departamento": "Montevideo",
    "mes": 1,
    "temperature_2m_max_mean_weekly": 28.0,
    "relative_humidity_2m_min_mean_weekly": 45.0,
    "wind_speed_10m_max_mean_weekly": 22.0,
    "precipitation_sum_weekly": 4.0,
}])

modelo = load_model()
print(present(predict(entrada, model=modelo).tolist()))
print(present(predict_proba(entrada, model=modelo)))
```

La API exige las seis columnas de V1, sin nulos. Rechaza columnas prohibidas por la metadata, meses fuera de 1 a 12 o fraccionarios, departamentos ajenos a los 19 del estudio y valores meteorológicos no numéricos o no finitos. La humedad se expresa en porcentaje, el viento en m/s y la precipitación en mm. La humedad debe estar entre 0 y 100, y viento y precipitación deben ser no negativos. Los campos meteorológicos fuera de los mínimos y máximos de desarrollo generan una advertencia en el modo manual cuando la entrada es válida. El codificador interno se conserva con su configuración original.

`predict` y `predict_proba` conservan los identificadores del modelo. `present` traduce las etiquetas manteniendo la correspondencia con cada probabilidad. Las probabilidades son estimaciones del clasificador sin calibración adicional. El resultado clasifica la semana a la que corresponde la meteorología ingresada.

## Reproducción de las métricas oficiales y pruebas

Con el entorno de inferencia activo, añadir las dependencias directas de desarrollo:

```sh
python -m pip install -r requirements.txt -r requirements-inference.txt
sha256sum -c docs/HASHES_ARTEFACTOS_OFICIALES.sha256
python -m pytest tests/test_official_artifacts.py tests/test_class_presentation.py -q -ra -p no:cacheprovider
python -m pytest -q -ra -p no:cacheprovider
```

La secuencia carga el modelo congelado y verifica las predicciones, la matriz de confusión y las métricas de test guardadas con su precisión original. Las métricas de selección se consultan en `results/experimentos_entregable3.csv`. Mantener el historial de Git para las pruebas que comparan revisiones previas. Sin el archivo local `data/meteo_2025.parquet`, se omite el control de meteorología horaria heredada. Para una ejecución sin bytecode en el repositorio, definir `PYTHONDONTWRITEBYTECODE=1`.

Consultar [entorno comprobado](docs/ENTORNO_VALIDADO.md), [inventario](docs/ARTEFACTOS_OFICIALES_PAA.md) y [validación del prototipo](docs/INTERFAZ_Y_VALIDACION.md).

## Reconstrucción de datos y reentrenamiento experimental

La reconstrucción desde fuentes requiere `data/firms_2018_2025.parquet`, los crudos Open-Meteo de `data/raw/` y, según la etapa, los fragmentos de extracción excluidos por Git. El Parquet regional local tiene hash registrado. Se desconoce la consulta, URL exacta y fecha de descarga FIRMS. El catálogo validado Open-Meteo se conserva versionado. El Parquet supervisado y las claves versionadas permiten reproducir inferencias y métricas con el modelo congelado. Una reconstrucción bit a bit desde las fuentes requiere los insumos originales y su procedencia, incluida la consulta FIRMS que hoy se desconoce. Consultar el [manifiesto FIRMS](docs/MANIFIESTO_DATOS_FIRMS.md) y la [reproducción del catálogo](docs/REPRODUCCION_CATALOGO_OPEN_METEO.md) antes de considerar una reconstrucción.

Para reconstrucción, revisar `src/build_firms_department_week*.py`, `src/build_firms_history_2017_2025.py`, `src/extract_open_meteo.py` y `src/build_*open_meteo*.py`. Desde el panel integrado, el flujo experimental pasa por `Calidad_Preparacion_Datos.ipynb`, `Analisis_No_supervisado.ipynb`, `Preparacion_Dataset_Modelado.ipynb`, los notebooks `00…04` de `experimentos/` y `Comparacion_Modelos.ipynb`. El flujo de sensibilidad se documenta en `Analisis_Puntos_4_6_Plus.ipynb`.

Usar una copia de trabajo separada para reproducir esos procesos con autorización. Los notebooks de preparación, entrenamiento y análisis pueden escribir datasets, splits, métricas, figuras y el modelo. La secuencia de verificación anterior se ejecuta desde los artefactos versionados.

## Referencias metodológicas

- Feng, C. X. (2021). *A comparison of zero-inflated and hurdle models for modeling zero-inflated count data*. Journal of Statistical Distributions and Applications, 8. https://doi.org/10.1186/s40488-021-00121-4. Se usa como fundamento conceptual para distinguir ceros y conteos positivos; no implica que aquí se haya ajustado un modelo *hurdle*.
- Rousseeuw, P. J. (1987). *Silhouettes: A graphical aid to the interpretation and validation of cluster analysis*. Journal of Computational and Applied Mathematics, 20, 53–65. https://doi.org/10.1016/0377-0427(87)90125-7. Silhouette se usa como diagnóstico de cohesión y separación, junto con tamaños e interpretabilidad, no como regla automática para elegir `k`.
