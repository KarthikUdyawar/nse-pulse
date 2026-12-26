from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.errors import http_exception_handler


def _app() -> FastAPI:
    app = FastAPI()
    app.add_exception_handler(HTTPException, http_exception_handler)

    @app.get("/boom")
    def boom() -> None:
        raise HTTPException(status_code=404, detail="feed not found")

    return app


def test_http_exception_returns_json_with_detail_and_status() -> None:
    response = TestClient(_app()).get("/boom")

    assert response.status_code == 404
    assert response.json() == {"detail": "feed not found", "status_code": 404}
