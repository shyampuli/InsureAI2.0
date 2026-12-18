import pytest

pytestmark = [pytest.mark.non_functional, pytest.mark.api]




def test_testing_endpoints_are_not_exposed(client):
    paths = {route.path for route in client.app.routes}
    assert not any(path.startswith('/api/developer') for path in paths)
    assert '/api/query' in paths
    assert '/api/customer/dashboard' in paths
    assert '/api/voice/transcribe' in paths
    assert '/api/voice/synthesize' in paths


def test_customer_surface_has_no_testing_navigation_reference():
    from pathlib import Path

    app_source = Path(__file__).resolve().parents[2] / 'frontend' / 'src' / 'App.jsx'
    source = app_source.read_text(encoding='utf-8')
    forbidden = ('Developer Tools', 'Test Suite', 'Test Dashboard', '/api/developer')
    assert not any(value in source for value in forbidden)
