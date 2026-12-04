"""FastAPI entrypoint for PHASELAB Delivery API."""

from phaselab.delivery.api import create_app

app = create_app()
