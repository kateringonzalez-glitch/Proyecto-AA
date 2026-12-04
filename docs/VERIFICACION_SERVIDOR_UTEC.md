# Verificación del pipeline congelado en el servidor UTEC

La guía PAA 2026, §4.2, pp. 8–9 y §5.4, p. 15, pide una ejecución relevante vinculada a la entrega, con evidencia de tarea, fecha, responsable y resultado. Este procedimiento comprueba la inferencia con el modelo entrenado. El instructivo CPU/GPU explica cómo enviar scripts Python a la cola de entrenamiento y cómo recuperar el log en `/train/outputs/logs`. Para esta prueba breve de inferencia, usar la terminal de Jupyter si el curso lo permite. Si el grupo debe usar la cola para cualquier ejecución, consultar la modalidad admitida por el docente antes de enviar el trabajo. Usar CPU, con un hilo de inferencia, y conservar el identificador y log del trabajo cuando corresponda.


## Evidencia institucional del Entregable 4

El 04/12/2026 se comprobó el pipeline congelado en JupyterLab de UTEC sobre PAA `796b9d195fe09a0210100c84d493ebecab8941d1`, con Python 3.11.15 y scikit-learn 1.8.0 en un entorno virtual aislado. El manifiesto dio ocho comprobaciones correctas. El caso manual de Rocha se clasificó como Clúster 2 con cuatro probabilidades válidas que suman 1. La API rechazó la entrada con humedad relativa de 101 %.

El paquete de evidencia se entrega por el canal institucional autorizado. Incluye `EVIDENCIA_INSTITUCIONAL.md`, `inferencia.log` y `SHA256SUMS`. El SHA-256 de `inferencia.log` es `97d671c0ae56b09ea3d7296f140886af40b2e4888d3396513587e9cdcc4339e1`. El registro íntegro queda fuera del repositorio público porque identifica al responsable y contiene datos del entorno institucional.

## 1. Obtener la revisión

Tras la autorización de publicación, clonar el repositorio y seleccionar la revisión de entrega:

```sh
git clone https://github.com/kateringonzalez-glitch/Proyecto-AA.git PAA
cd PAA
git checkout --detach paa-entregable4-2026-12-06
git rev-parse HEAD
```

Si se necesita transferir la revisión por el canal institucional sin publicarla, crear este archivo **en la máquina local**, después de fijar el commit que se va a comprobar. Mientras se completa la documentación, la revisión congelada verificable del pipeline es `796b9d195fe09a0210100c84d493ebecab8941d1`.

```sh
REV=796b9d195fe09a0210100c84d493ebecab8941d1  # sustituir por el SHA autorizado si está fijado
transferencia=$(mktemp -d)
git clone --shared --no-checkout . "$transferencia/repositorio"
git -C "$transferencia/repositorio" branch --no-track paa-transferencia-utec "$REV"
git -C "$transferencia/repositorio" bundle create "$transferencia/PAA-entrega.bundle" refs/heads/paa-transferencia-utec
git -C "$transferencia/repositorio" bundle verify "$transferencia/PAA-entrega.bundle"
printf 'Archivo para transferir: %s\n' "$transferencia/PAA-entrega.bundle"
```

La rama se crea en un clon temporal y el bundle contiene el historial de la revisión elegida. Cargar el bundle en el espacio privado del grupo en Jupyter, con autorización del equipo. En el servidor:

```sh
git clone -b paa-transferencia-utec ./PAA-entrega.bundle PAA
cd PAA
git rev-parse HEAD
```

Cotejar ese SHA con la revisión acordada. Si se verifica primero el commit congelado y luego cambia sólo la documentación, indicar ambos SHA en el paquete y comprobar el mismo SHA-256 del modelo.

## 2. Preparar el entorno

En la terminal institucional, desde la raíz del clon. Python 3.14.10 es el entorno usado en el cierre local. El artefacto requiere **scikit-learn 1.8.0**.

```sh
python3.14 -V
python3.14 -m venv "$HOME/.venvs/paa-entrega"
. "$HOME/.venvs/paa-entrega/bin/activate"
python -m pip install -r requirements-inference.txt
python -m pip check
```

Si el servidor no ofrece ese intérprete o el índice de paquetes, identificar el entorno compatible con el responsable del servidor antes de seguir. Con acceso offline autorizado, se pueden transferir wheels obtenidos desde una máquina con el mismo sistema, arquitectura y versión de Python mediante `python -m pip download -r requirements-inference.txt -d wheels`. Instalar con `python -m pip install --no-index --find-links wheels -r requirements-inference.txt` y repetir `pip check`.

## 3. Ejecutar y guardar evidencia

Copiar el bloque completo en la terminal de Jupyter, desde el clon con el entorno activo. Sustituir `RESPONSABLE_REAL` por el nombre del integrante que está ejecutando la prueba. La identificación, el host y la salida deben corresponder a la ejecución real. El directorio del log queda fuera del clon, de modo que no se sobrescriben artefactos ni se agrega un log accidentalmente a Git.

<!-- COMIENZO_VERIFICACION -->
```bash
export PAA_ENTORNO=institucional
export PAA_RESPONSABLE='RESPONSABLE_REAL'
bash <<'BASH'
set -euo pipefail
: "${PAA_ENTORNO:?Indicar el entorno real}"
: "${PAA_RESPONSABLE:?Indicar el responsable real}"
if [[ "$PAA_RESPONSABLE" == RESPONSABLE_REAL ]]; then
  echo 'Completar PAA_RESPONSABLE antes de ejecutar.' >&2
  exit 2
fi
umask 077
evidencia=$(mktemp -d "${PAA_EVIDENCIA_BASE:-$HOME}/paa-verificacion.XXXXXX")
log="$evidencia/inferencia.log"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(
  set -e
  printf 'Entorno declarado: %s\nResponsable: %s\n' "$PAA_ENTORNO" "$PAA_RESPONSABLE"
  printf '%s\n' '+ date -Is; hostname; git rev-parse HEAD; python -V'
  date -Is
  hostname
  git rev-parse HEAD
  python -V
  printf 'Trabajo Slurm: %s\n' "${SLURM_JOB_ID:-no aplica (terminal)}"
  printf '%s\n' '+ git diff --quiet HEAD --; sha256sum -c docs/HASHES_ARTEFACTOS_OFICIALES.sha256'
  git diff --quiet HEAD --
  sha256sum -c docs/HASHES_ARTEFACTOS_OFICIALES.sha256
  printf '%s\n' '+ sha256sum artifacts/modelo_final.joblib'
  sha256sum artifacts/modelo_final.joblib
  printf '%s\n' '+ python - (verificación de inferencia y probabilidades)'
  python - <<'PY'
from hashlib import file_digest
import math

import pandas as pd
import sklearn

from src.class_labels import DISPLAY_ORDER, display_label
from src.inference import load_model, predict, predict_proba

expected = "553597e3448a64bd1922012fde856c55b3f00a65d31e20ac57c78b010d4f5582"
with open("artifacts/modelo_final.joblib", "rb") as artifact:
    if file_digest(artifact, "sha256").hexdigest() != expected:
        raise SystemExit("SHA-256 oficial inesperado")
print(f"scikit-learn={sklearn.__version__}")
if sklearn.__version__ != "1.8.0":
    raise SystemExit("Este artefacto requiere scikit-learn 1.8.0")

model = load_model()
model.set_params(model__n_jobs=1)  # Sólo en memoria, para la prueba en CPU compartida.
valid = pd.DataFrame([{
    "departamento": "Rocha",
    "mes": 7,
    "temperature_2m_max_mean_weekly": 24.5,
    "relative_humidity_2m_min_mean_weekly": 50.0,
    "wind_speed_10m_max_mean_weekly": 6.0,
    "precipitation_sum_weekly": 10.0,
}])
print("Entrada válida:", valid.iloc[0].to_dict())
prediction = predict(valid, model=model)[0]
probabilities = predict_proba(valid, model=model).iloc[0]
visible = {display_label(key): value for key, value in probabilities.items()}
if tuple(probabilities.index) != tuple(model.classes_) or set(visible) != set(DISPLAY_ORDER):
    raise SystemExit("Identificadores o columnas de probabilidad inesperados")
if not all(math.isfinite(value) and 0 <= value <= 1 for value in visible.values()):
    raise SystemExit("Probabilidad fuera de dominio")
if not math.isclose(sum(visible.values()), 1, rel_tol=0, abs_tol=1e-12):
    raise SystemExit("La suma de probabilidades difiere de 1")
if display_label(prediction) != "Clúster 2" or prediction != probabilities.idxmax():
    raise SystemExit("Predicción válida inesperada")
print("Clase estimada:", display_label(prediction))
print("Probabilidades:", {label: float(visible[label]) for label in DISPLAY_ORDER})

try:
    predict(valid.assign(relative_humidity_2m_min_mean_weekly=101.0), model=model)
except ValueError as error:
    if "humedad relativa" not in str(error).lower():
        raise
    print("Humedad 101 % rechazada:", error)
else:
    raise SystemExit("La API aceptó una humedad de 101 %")
PY
  printf '%s\n' '+ date -Is'
  date -Is
  printf '%s\n' 'Resultado: verificación completa.'
) 2>&1 | tee "$log"
printf 'Registro: %s\n' "$log"
BASH
```
<!-- FIN_VERIFICACION -->

## 4. Adjuntar el registro

Conservar el log íntegro en el espacio institucional. Junto al log, indicar el comando usado, el entorno de Jupyter autorizado, la versión de este procedimiento y el SHA final de entrega. Una captura de la terminal puede complementar el registro. La evidencia sin contraseña, token, datos restringidos ni URL de acceso privada puede incorporarse al mecanismo de entrega autorizado, previa revisión del equipo. Si la verificación se detiene, conservar el error y corregir el entorno antes de repetirla.
