import contextlib
import logging
from collections.abc import AsyncIterator

import fastapi

from {{cookiecutter.project_name_underscores}}.errors import APIModelNotFoundError
from {{cookiecutter.project_name_underscores}}.load_model import load_model
from {{cookiecutter.project_name_underscores}}.settings.app_settings import Settings, get_settings


@contextlib.asynccontextmanager
async def lifespan(app: fastapi.FastAPI) -> AsyncIterator[None]:
    """Load the ML model when the API starts and release it when the API stops.

    A missing model file is only logged, so that a project without a model yet can still start.
    Any other loading error stops the startup.
    """
    settings: Settings = get_settings()

    logger = logging.getLogger(__name__)
    logger.setLevel(settings.log_level)

    # Startup: fill the cache of load_model(), which the endpoints call
    try:
        load_model(settings=settings)
    except APIModelNotFoundError as err:
        logger.warning(f"[API::lifespan] Starting without ML model: {err}")

    yield

    # Shutdown: release the resources
    load_model.cache_clear()  # type: ignore[attr-defined]
    logger.info("[API::lifespan] ML model released")
