"""Carga y uso del pipeline final del PAA sin reentrenamiento."""

from __future__ import annotations

import json
from numbers import Real
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "artifacts" / "modelo_final.joblib"
DEFAULT_METADATA_PATH = PROJECT_ROOT / "artifacts" / "metadata_modelo.json"
PROHIBITED_INPUTS = {"cantidad_detecciones", "nivel_actividad_firms", "nivel_actividad_firms_codigo"}
DEPARTAMENTOS = (
    "Artigas", "Canelones", "Cerro Largo", "Colonia", "Durazno", "Flores", "Florida",
    "Lavalleja", "Maldonado", "Montevideo", "Paysandú", "Río Negro", "Rivera", "Rocha",
    "Salto", "San José", "Soriano", "Tacuarembó", "Treinta y Tres",
)
TEMPERATURE = "temperature_2m_max_mean_weekly"
HUMIDITY = "relative_humidity_2m_min_mean_weekly"
WIND = "wind_speed_10m_max_mean_weekly"
PRECIPITATION = "precipitation_sum_weekly"


def load_metadata(path: str | Path = DEFAULT_METADATA_PATH) -> dict:
    """Carga la descripción reproducible del modelo final."""
    metadata_path = Path(path)
    if not metadata_path.exists():
        raise FileNotFoundError(f"No se encontró la metadata del modelo: {metadata_path}")
    return json.loads(metadata_path.read_text(encoding="utf-8"))


def load_model(path: str | Path = DEFAULT_MODEL_PATH):
    """Carga el Pipeline completo ya entrenado."""
    model_path = Path(path)
    if not model_path.exists():
        raise FileNotFoundError(f"No se encontró el modelo serializado: {model_path}")
    return joblib.load(model_path)


def validate_input(data, metadata: dict | None = None) -> pd.DataFrame:
    """Valida columnas y devuelve un DataFrame en el orden esperado."""
    metadata = metadata or load_metadata()
    frame = data.copy() if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    forbidden = PROHIBITED_INPUTS.union(metadata["prohibidas"])
    forbidden_present = sorted(forbidden.intersection(frame.columns))
    if forbidden_present:
        raise ValueError(
            "No se permiten variables contemporáneas o del target: "
            + ", ".join(forbidden_present)
        )
    required = list(metadata["variables"])
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError("Faltan variables requeridas: " + ", ".join(missing))
    if frame.columns.has_duplicates:
        raise ValueError("La entrada contiene columnas duplicadas.")
    selected = frame[required]
    if selected.empty:
        raise ValueError("Ingresá al menos una observación.")
    null_columns = selected.columns[selected.isna().any()].tolist()
    if null_columns:
        raise ValueError("Hay valores nulos en: " + ", ".join(null_columns))
    if not selected["departamento"].isin(DEPARTAMENTOS).all():
        raise ValueError("Departamento inválido. Elegí uno de los 19 departamentos de Uruguay.")
    for column in ("mes", TEMPERATURE, HUMIDITY, WIND, PRECIPITATION):
        values = selected[column]
        if not values.map(lambda value: isinstance(value, Real) and not isinstance(value, bool)).all():
            raise ValueError(f"{column} debe contener valores numéricos reales.")
        if not np.isfinite(values.to_numpy(dtype=float)).all():
            raise ValueError(f"{column} debe contener valores finitos.")
    month = selected["mes"]
    if not (month.between(1, 12) & month.mod(1).eq(0)).all():
        raise ValueError("El mes debe ser un entero entre 1 y 12.")
    if not selected[HUMIDITY].between(0, 100).all():
        raise ValueError("La humedad relativa debe estar entre 0 y 100 %.")
    if selected[WIND].lt(0).any():
        raise ValueError("La velocidad del viento debe ser mayor o igual a 0 m/s.")
    if selected[PRECIPITATION].lt(0).any():
        raise ValueError("La precipitación debe ser mayor o igual a 0 mm.")
    return selected


def outside_training_ranges(values, references):
    """Identifica variables manuales fuera de los extremos de desarrollo."""
    return [
        field for field in references.columns
        if not references.at["min", field] <= values[field] <= references.at["max", field]
    ]


def predict(data, model=None, metadata: dict | None = None):
    """Predice el nivel de actividad FIRMS estimado."""
    metadata = metadata or load_metadata()
    frame = validate_input(data, metadata)
    model = model or load_model()
    return model.predict(frame)


def predict_proba(data, model=None, metadata: dict | None = None) -> pd.DataFrame:
    """Devuelve probabilidades por clase cuando el modelo las soporta."""
    metadata = metadata or load_metadata()
    frame = validate_input(data, metadata)
    model = model or load_model()
    if not hasattr(model, "predict_proba"):
        raise AttributeError("El modelo seleccionado no implementa predict_proba().")
    probabilities = model.predict_proba(frame)
    return pd.DataFrame(probabilities, columns=model.classes_)
