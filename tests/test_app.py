"""Fast smoke tests for the BazaarPulse FastAPI application."""

from main import app


def test_application_is_created():
    assert app.title == "Retail Intelligence AI"


def test_expected_api_routes_are_registered():
    paths = {route.path for route in app.routes}
    expected = {
        "/api/dashboard",
        "/api/reviews",
        "/api/reviews.csv",
        "/api/documents",
        "/api/refresh",
        "/api/search",
        "/api/ask",
    }
    assert expected.issubset(paths)
