# Entorno validado

El proyecto fue comprobado el 18 de octubre de 2026 con el entorno siguiente:

| Componente | Versión observada |
|---|---:|
| Python | 3.13.16 |
| pandas | 3.0.1 |
| NumPy | 2.4.3 |
| pyarrow | 23.0.1 |
| scikit-learn | 1.8.0 |
| GeoPandas | 1.1.3 |
| Shapely | 2.1.2 |
| Matplotlib | 3.11.1 |
| seaborn | 0.13.2 |
| SciPy | 1.17.1 |
| Altair | 6.1.0 |
| Streamlit | 1.57.0 |
| joblib | 1.5.3 |

`requirements.txt` declara rangos compatibles y dependencias directas, pero no es un lockfile. Por lo tanto, este registro documenta un entorno comprobado, no garantiza reproducción binaria futura. En particular, los artefactos `joblib` deben cargarse con una versión compatible de scikit-learn.

## Entorno de cierre

La comprobación de cierre usa Linux con **Python 3.14.10**. `requirements-inference.txt`
fija las dependencias directas del prototipo e inferencia en las versiones comprobadas.
Se conservan scikit-learn **1.8.0**, SciPy 1.17.1, joblib 1.5.3, pandas 3.0.1,
NumPy 2.4.3, PyArrow 23.0.1, Streamlit 1.57.0 y Altair 6.1.0. Este archivo fija
dependencias directas.

Para ejecutar pruebas, instalar además `requirements.txt`. La comprobación usó
pytest 9.2.0, GeoPandas 1.2.1, Shapely 2.2.0, Matplotlib 3.11.2,
seaborn 0.13.2, nbformat 5.11.1 y nbclient 0.11.0. Pillow 12.3.0 y
nbconvert 7.17.2 eran dependencias transitivas y ahora se declaran directamente
por el uso de `PIL.Image` en auditoría y del CLI de notebooks.

El manifiesto anterior, conservado en `d12b071`, registraba para la metadata
`86d8c31b9b68e962f28aefcae8871a81fb0a963b17a6f426041bad6b5ba1f1c9`.
La versión vigente añade `etiquetas_visibles` e `interpretacion_clases` y
su hash es `7b0fc51e6e91099cf2d4371f3ffea4935aaa26d9dcf3dfcc2ed98a616b8841d5`.
