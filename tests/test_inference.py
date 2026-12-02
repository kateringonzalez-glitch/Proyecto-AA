import pandas as pd
import pytest

from src.inference import load_metadata, load_model, predict, predict_proba, validate_input


@pytest.fixture(scope="module")
def resources():
    metadata = load_metadata()
    model = load_model()
    example = pd.DataFrame(
        [{
            "departamento": "Montevideo",
            "mes": 1,
            "temperature_2m_max_mean_weekly": 28.0,
            "relative_humidity_2m_min_mean_weekly": 45.0,
            "wind_speed_10m_max_mean_weekly": 22.0,
            "precipitation_sum_weekly": 4.0,
        }]
    )
    return metadata, model, example


def test_loads_pipeline(resources):
    metadata, model, _ = resources
    assert metadata["nombre_modelo"] == "RandomForestClassifier V1"
    assert hasattr(model, "predict")


def test_predicts_one_and_many_rows(resources):
    metadata, model, example = resources
    one = predict(example, model, metadata)
    many = predict(pd.concat([example, example], ignore_index=True), model, metadata)
    assert len(one) == 1
    assert len(many) == 2
    assert set(many).issubset(metadata["clases"])


def test_probabilities_sum_to_one(resources):
    metadata, model, example = resources
    probabilities = predict_proba(example, model, metadata)
    assert list(probabilities.columns) == list(model.classes_)
    assert probabilities.sum(axis=1).iloc[0] == pytest.approx(1.0)


def test_missing_variable_has_clear_error(resources):
    metadata, _, example = resources
    with pytest.raises(ValueError, match="Faltan variables requeridas"):
        validate_input(example.drop(columns=["mes"]), metadata)


def test_public_api_rejects_unknown_department_but_pipeline_supports_it(resources):
    metadata, model, example = resources
    assert len(predict(example, model, metadata)) == 1
    unknown = example.assign(departamento="Departamento no observado")
    with pytest.raises(ValueError, match="Departamento inválido"):
        predict(unknown, model, metadata)
    assert len(model.predict(unknown)) == 1


def test_rejects_all_metadata_prohibited_columns(resources):
    metadata, _, example = resources
    for column in metadata["prohibidas"]:
        with pytest.raises(ValueError, match=column):
            validate_input(example.assign(**{column: 3}), metadata)


@pytest.mark.parametrize(("column", "value", "message"), [
    ("mes", 0, "entero entre 1 y 12"),
    ("mes", 13, "entero entre 1 y 12"),
    ("mes", 2.5, "entero entre 1 y 12"),
    ("mes", True, "numéricos reales"),
    ("relative_humidity_2m_min_mean_weekly", -1, "humedad relativa"),
    ("relative_humidity_2m_min_mean_weekly", 101, "humedad relativa"),
    ("precipitation_sum_weekly", -1, "precipitación"),
    ("wind_speed_10m_max_mean_weekly", -1, "viento"),
    ("precipitation_sum_weekly", float("inf"), "finitos"),
    ("temperature_2m_max_mean_weekly", float("-inf"), "finitos"),
    ("temperature_2m_max_mean_weekly", float("nan"), "valores nulos"),
    ("temperature_2m_max_mean_weekly", "28", "numéricos reales"),
])
def test_invalid_values_rejected_by_both_prediction_methods(resources, column, value, message):
    metadata, model, example = resources
    invalid = example.assign(**{column: value})
    for method in (predict, predict_proba):
        with pytest.raises(ValueError, match=message):
            method(invalid, model, metadata)


def test_valid_physical_limits_and_low_temperature(resources):
    metadata, model, example = resources
    valid = example.assign(
        mes=12, temperature_2m_max_mean_weekly=-5,
        relative_humidity_2m_min_mean_weekly=100,
        wind_speed_10m_max_mean_weekly=0, precipitation_sum_weekly=0,
    )
    assert predict_proba(valid, model, metadata).sum(axis=1).iloc[0] == pytest.approx(1.0)
