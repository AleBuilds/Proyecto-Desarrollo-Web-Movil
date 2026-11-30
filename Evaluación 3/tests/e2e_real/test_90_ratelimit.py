"""Suite E2E REAL — límites de tasa (CA04, CA06, CA24). Se ejecutan AL FINAL: agotan los cubos del gateway real
(por IP) y después hay que esperar ~60 s antes de volver a iniciar sesión, registrar o enviar contacto.
Cada prueba vacía antes su propio cubo para partir de cero."""
import uuid

from real_helpers import LIMITE_LOGIN, Cliente, registrar


def _hasta_429(cli, ruta, cuerpo_fn):
    codigos = []
    for _ in range(LIMITE_LOGIN + 2):
        codigos.append(cli.post(ruta, json=cuerpo_fn(), _libre=True).status_code)
        if codigos[-1] == 429:
            break
    return codigos


def test_p17_login_rate_limit_devuelve_429():
    """P17 · CA06 · más de LIMITE_LOGIN intentos/min desde la misma IP ⇒ 429 (los previos no son 429)."""
    Cliente.vaciar("/auth/login")
    c = Cliente()
    codigos = _hasta_429(c, "/auth/login", lambda: {"username": "no_existe_rl", "password": "x-incorrecta"})
    c.close()
    assert codigos[-1] == 429 and 429 not in codigos[:-1] and len(codigos) == LIMITE_LOGIN + 1, codigos
    registrar("P17-ratelimit", None, secuencia=codigos)


def test_p16_registro_rate_limit_devuelve_429():
    """P16 · CA04 · exceder el límite de registros/min ⇒ 429 y ninguna cuenta extra creada tras el corte."""
    Cliente.vaciar("/auth/register")
    c = Cliente()
    def cuerpo():
        u = f"rl_{uuid.uuid4().hex[:8]}"
        return {"username": u, "password": "ClaveRL-1234", "nombre_completo": "Rate Limit", "email": f"{u}@example.test"}
    codigos = _hasta_429(c, "/auth/register", cuerpo)
    c.close()
    assert codigos[-1] == 429 and 429 not in codigos[:-1], codigos
    registrar("P16-ratelimit", None, secuencia=codigos)


def test_p21_contacto_rate_limit_devuelve_429():
    """P21 · CA24 · exceder el límite de mensajes de contacto/min ⇒ 429."""
    Cliente.vaciar("/public/contact")
    c = Cliente()
    codigos = _hasta_429(c, "/public/contact", lambda: {"nombre": "Visitante RL", "email": "rl@example.test",
                                                         "mensaje": f"mensaje rate limit {uuid.uuid4().hex[:6]}"})
    c.close()
    assert codigos[-1] == 429 and 429 not in codigos[:-1], codigos
    registrar("P21-ratelimit", None, secuencia=codigos)
