import pytest
import os
from app import create_app
from database import init_db

@pytest.fixture(scope='session')
def app():
    # Ensure test DB uses a temp file
    os.environ['EXPORT_DIR'] = os.path.abspath('tests/exports')
    # Remove any existing DB to ensure migrations apply and tests start clean
    try:
        if os.path.exists('parking.db'):
            os.remove('parking.db')
    except Exception:
        pass

    # Ensure exports folder is clean
    try:
        import shutil
        if os.path.exists(os.environ['EXPORT_DIR']):
            shutil.rmtree(os.environ['EXPORT_DIR'])
    except Exception:
        pass

    app = create_app()
    init_db()
    yield app

@pytest.fixture
def client(app):
    return app.test_client()
