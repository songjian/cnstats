import pytest


@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_headers": ["Cookie"],
        "record_mode": "once",
    }
