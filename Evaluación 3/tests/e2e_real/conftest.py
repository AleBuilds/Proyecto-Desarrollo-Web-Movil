"""Fixtures de la suite E2E real.

Política de omisión: si el gateway real no está en ejecución, las pruebas se OMITEN (para que `pytest tests`
siga funcionando sin la plataforma) salvo que E2E_REAL_OBLIGATORIO=1 (lo fija scripts\\ejecutar-run.ps1),
en cuyo caso FALLAN: una ejecución formal nunca debe aprobar «omitiendo» pruebas.
"""
import os

import pytest

from real_helpers import Cliente, gateway_en_linea, iniciar_sesion


def pytest_collection_modifyitems(config, items):
    if gateway_en_linea():
        return
    obligatorio = os.getenv("E2E_REAL_OBLIGATORIO") == "1"
    for item in items:
        if "e2e_real" in str(item.fspath):
            if obligatorio:
                item.add_marker(pytest.mark.usefixtures("_gateway_obligatorio"))
            else:
                item.add_marker(pytest.mark.skip(
                    reason="API Gateway real (127.0.0.1:8000) no está en ejecución; use scripts\\ejecutar-run.ps1"))


@pytest.fixture
def _gateway_obligatorio():
    pytest.fail("E2E_REAL_OBLIGATORIO=1 pero el API Gateway real no responde en /health", pytrace=False)


@pytest.fixture(scope="session")
def ana():
    c = iniciar_sesion("ana")
    yield c
    c.close()


@pytest.fixture(scope="session")
def silenay():
    c = iniciar_sesion("silenay")
    yield c
    c.close()


@pytest.fixture(scope="session")
def admin():
    c = iniciar_sesion("admin")
    yield c
    c.close()


@pytest.fixture()
def anon():
    c = Cliente()
    yield c
    c.close()
