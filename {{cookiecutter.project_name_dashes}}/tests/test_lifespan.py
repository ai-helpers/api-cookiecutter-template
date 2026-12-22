"""Test the startup and shutdown logic of the API."""

import pickle
import sys

import pytest
from fastapi.testclient import TestClient

from {{cookiecutter.project_name_underscores}}.app import app
from {{cookiecutter.project_name_underscores}}.load_model import load_model
from {{cookiecutter.project_name_underscores}}.settings.app_settings import get_settings


class StubModel:
    def predict(self, data):
        return [float(data["feature_1"].iloc[0]) * 2]


@pytest.fixture
def model_path(tmp_path, monkeypatch):
    """Point the API to a model file, which the test may create."""
    path = tmp_path / "model.pickle"
    monkeypatch.setattr(sys, "argv", ["api", "--model-external-url", str(path)])
    get_settings.cache_clear()
    load_model.cache_clear()
    yield path
    get_settings.cache_clear()
    load_model.cache_clear()


def test_model_is_loaded_at_startup_and_released_at_shutdown(model_path):
    model_path.write_bytes(pickle.dumps(StubModel()))

    with TestClient(app) as client:
        assert load_model.cache_info().currsize == 1
        model_path.unlink()  # The endpoint must not read the file again
        response = client.post("/predict", json={"feature_1": 3})
        assert response.status_code == 200
        assert response.json() == {"predictions": 6.0}

    assert load_model.cache_info().currsize == 0


def test_api_starts_without_model(model_path):
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200


def test_unreadable_model_stops_the_startup(model_path):
    model_path.write_bytes(b"not a pickle")

    with pytest.raises(pickle.UnpicklingError):
        with TestClient(app):
            pass


def test_arguments_of_another_command_are_ignored(model_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["uvicorn", "{{cookiecutter.project_name_underscores}}.app:app", "--reload"])

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
