"""Ablación complementaria de V1 con train y validation oficiales."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
import json
from pathlib import Path
import platform

import matplotlib
from matplotlib import pyplot as plt
import numpy as np
import pandas as pd
import pyarrow
import scipy
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.class_labels import DISPLAY_ORDER, INTERNAL_ORDER, display_label
from src.visual_style import COLORS

ROOT = Path(__file__).resolve().parents[1]
KEY = ["departamento", "fecha_inicio_semana"]
TARGET = "nivel_actividad_firms"
CONTEXT = ["departamento", "mes"]
WEATHER = [
    "temperature_2m_max_mean_weekly",
    "relative_humidity_2m_min_mean_weekly",
    "wind_speed_10m_max_mean_weekly",
    "precipitation_sum_weekly",
]
VARIANTS = {"Contexto": CONTEXT, "Meteorología": WEATHER, "V1 completo": CONTEXT + WEATHER}
DUMMY_PARAMS = {"strategy": "most_frequent", "random_state": 42}
MODEL_PARAMS = {
    "n_estimators": 500, "min_samples_leaf": 5, "max_depth": None,
    "max_features": "sqrt", "class_weight": "balanced_subsample",
    "random_state": 42, "n_jobs": -1,
}
TOLERANCE = 1e-12


def sha256(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def load_partitions(paths):
    data = pd.read_parquet(paths["dataset"], columns=KEY + ["mes"] + WEATHER + [TARGET])
    data[KEY[1]] = pd.to_datetime(data[KEY[1]])
    subsets = {}
    keys = {}
    for split, expected_rows in (("train", 5546), ("validation", 1188)):
        keys[split] = pd.read_parquet(paths[split])
        keys[split][KEY[1]] = pd.to_datetime(keys[split][KEY[1]])
        # El dataset es el lado izquierdo para conservar el orden de los
        # notebooks oficiales. El bootstrap del bosque depende del orden.
        subset = data.merge(keys[split], on=KEY, how="inner", validate="one_to_one")
        if len(keys[split]) != expected_rows or len(subset) != expected_rows:
            raise ValueError(f"Las claves oficiales de {split} no cubren {expected_rows} filas.")
        if subset[CONTEXT + WEATHER + [TARGET]].isna().any().any():
            raise ValueError(f"Hay valores ausentes en {split}.")
        if set(subset[TARGET]) != set(INTERNAL_ORDER):
            raise ValueError(f"Las clases de {split} no coinciden con el target oficial.")
        subsets[split] = subset
    if not keys["train"].merge(keys["validation"], on=KEY).empty:
        raise ValueError("Train y validation comparten claves.")
    return subsets["train"], subsets["validation"]


def fit_predict(train, validation, features):
    categorical = [column for column in features if column in CONTEXT]
    numeric = [column for column in features if column in WEATHER]
    preprocessor = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ("num", "passthrough", numeric),
    ])
    model = Pipeline([("pre", preprocessor), ("model", RandomForestClassifier(**MODEL_PARAMS))])
    model.fit(train[features], train[TARGET])
    return model.predict(validation[features])


def validate_reference(results, classes, name, historical):
    observed = {f"{key}_validation": value for key, value in results.items()}
    for label in INTERNAL_ORDER:
        suffix = label.lower().replace(" ", "_")
        for metric in ("precision", "recall", "f1"):
            observed[f"{metric}_{suffix}"] = classes[label][metric]
    for metric, value in observed.items():
        if not np.isclose(value, float(historical[metric]), atol=TOLERANCE, rtol=0):
            raise ValueError(
                f"{name} difiere del registro histórico para {metric}: "
                f"{value!r} frente a {historical[metric]!r}. "
                "Revisá versiones, orden de filas y preprocesamiento antes de interpretar."
            )
    return {metric: float(historical[metric]) for metric in observed}


def plot_metrics(table, output):
    fig, ax = plt.subplots(figsize=(8.6, 4.8), layout="constrained")
    positions = np.arange(len(table))
    for metric, label, offset, color in (
        ("f1_macro", "F1 macro", -0.18, COLORS["Clúster 1"]),
        ("balanced_accuracy", "Balanced Accuracy", 0.18, "#0F766E"),
    ):
        bars = ax.bar(positions + offset, table[metric], width=0.34, label=label, color=color)
        ax.bar_label(bars, fmt="%.4f", padding=4, fontsize=9)
    ax.set(
        title="Ablación de contexto y meteorología en validación",
        ylabel="Puntuación", ylim=(0, 1), xticks=positions, xticklabels=table.index,
    )
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E2E8F0")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False, ncols=2)
    fig.savefig(output / "comparacion_validation.png", dpi=300)
    with matplotlib.rc_context({"svg.fonttype": "none"}):
        fig.savefig(output / "comparacion_validation.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/analisis_ablacion")
    output = parser.parse_args().output
    if output.exists():
        parser.error(f"El directorio de salida ya existe: {output}. Indicá uno nuevo con --output.")

    data_dir = ROOT / "data/processed/modelado"
    paths = {
        "dataset": data_dir / "dataset_modelado_nivel_actividad_firms.parquet",
        "train": data_dir / "splits/train_keys.parquet",
        "validation": data_dir / "splits/validation_keys.parquet",
        "registro_seleccion": ROOT / "results/experimentos_entregable3.csv",
    }
    historical = pd.read_csv(paths["registro_seleccion"], float_precision="round_trip").set_index("experiment_id")
    if json.loads(historical.at["rf_tuned_v1", "hiperparametros"]) != MODEL_PARAMS:
        raise ValueError("Los hiperparámetros del protocolo difieren del registro de selección.")
    input_hashes = {name: sha256(path) for name, path in paths.items()}
    train, validation = load_partitions(paths)
    actual = validation[TARGET]
    dummy = DummyClassifier(**DUMMY_PARAMS)
    dummy.fit(np.zeros((len(train), 1)), train[TARGET])
    predictions = {"Dummy": dummy.predict(np.zeros((len(validation), 1)))}
    for name, features in VARIANTS.items():
        predictions[name] = fit_predict(train, validation, features)

    global_rows = {}
    class_rows = []
    matrices = []
    references = {}
    saved_predictions = validation[KEY].assign(
        etiqueta_real=actual, clase_real=actual.map(display_label),
    )
    for name, predicted in predictions.items():
        report = classification_report(actual, predicted, labels=INTERNAL_ORDER, output_dict=True, zero_division=0)
        summary = {
            "accuracy": accuracy_score(actual, predicted),
            "balanced_accuracy": balanced_accuracy_score(actual, predicted),
            "f1_macro": report["macro avg"]["f1-score"],
            "f1_weighted": report["weighted avg"]["f1-score"],
            "precision_macro": report["macro avg"]["precision"],
            "recall_macro": report["macro avg"]["recall"],
        }
        per_class = {
            label: {
                "precision": report[label]["precision"], "recall": report[label]["recall"],
                "f1": report[label]["f1-score"], "soporte": int(report[label]["support"]),
            } for label in INTERNAL_ORDER
        }
        if name in ("Dummy", "V1 completo"):
            experiment_id = "dummy_most_frequent" if name == "Dummy" else "rf_tuned_v1"
            references[experiment_id] = validate_reference(summary, per_class, name, historical.loc[experiment_id])
        global_rows[name] = {"cantidad_variables": len(VARIANTS.get(name, [])), **summary}
        for label, metrics in per_class.items():
            class_rows.append({"configuracion": name, "clase": display_label(label), **metrics})
        matrix = confusion_matrix(actual, predicted, labels=INTERNAL_ORDER)
        frame = pd.DataFrame(matrix, index=pd.Index(DISPLAY_ORDER, name="clase_real"), columns=DISPLAY_ORDER)
        matrices.append(frame.reset_index().assign(configuracion=name))
        suffix = {"Dummy": "dummy", "Contexto": "contexto", "Meteorología": "meteorologia", "V1 completo": "v1"}[name]
        saved_predictions[f"pred_{suffix}"] = predicted
        saved_predictions[f"clase_{suffix}"] = pd.Series(predicted, index=validation.index).map(display_label)

    table = pd.DataFrame.from_dict(global_rows, orient="index").rename_axis("configuracion")
    comparisons = []
    for left, right in (("V1 completo", "Contexto"), ("V1 completo", "Meteorología"), ("Meteorología", "Contexto")):
        differences = table.loc[left, ["f1_macro", "balanced_accuracy"]] - table.loc[right, ["f1_macro", "balanced_accuracy"]]
        comparisons.append({"configuracion": left, "referencia": right, **differences.to_dict()})

    metadata = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "versiones": {
            "python": platform.python_version(), "scikit-learn": sklearn.__version__,
            "numpy": np.__version__, "pandas": pd.__version__, "pyarrow": pyarrow.__version__,
            "scipy": scipy.__version__, "matplotlib": matplotlib.__version__,
        },
        "semilla": MODEL_PARAMS["random_state"],
        "hiperparametros_rf": MODEL_PARAMS, "hiperparametros_dummy": DUMMY_PARAMS,
        "features": {"Dummy": [], **VARIANTS},
        "filas": {"train": len(train), "validation": len(validation)},
        "orden_clases_interno": INTERNAL_ORDER, "orden_clases_visible": DISPLAY_ORDER,
        "particion_ajuste": "train", "particion_evaluacion": "validation",
        "entradas": {name: {"ruta": str(path.relative_to(ROOT)), "sha256": input_hashes[name]} for name, path in paths.items()},
        "control_historico": {"tolerancia_absoluta": TOLERANCE, "referencias": references},
    }
    output.mkdir(parents=True, exist_ok=False)
    table.to_csv(output / "metricas_globales.csv")
    pd.DataFrame(class_rows).to_csv(output / "metricas_por_clase.csv", index=False)
    pd.concat(matrices, ignore_index=True)[["configuracion", "clase_real", *DISPLAY_ORDER]].to_csv(
        output / "matrices_confusion.csv", index=False,
    )
    pd.DataFrame(comparisons).to_csv(output / "diferencias.csv", index=False)
    saved_predictions.to_csv(output / "predicciones_validation.csv", index=False)
    (output / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plot_metrics(table, output)
    print(table.to_string(float_format=lambda value: f"{value:.4f}"))


if __name__ == "__main__":
    main()
