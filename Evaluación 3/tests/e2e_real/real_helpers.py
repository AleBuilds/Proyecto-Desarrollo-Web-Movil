"""Utilidades de la suite E2E REAL (procesos y puertos reales, sin transportes en memoria).

- Cliente HTTP que respeta los límites de tasa del gateway real, para que un 429 inesperado
  nunca se confunda con un fallo funcional (los límites se prueban aparte, en test_90_ratelimit).
- Lectura de SQLite en solo lectura (verificación independiente de la pantalla/API).
- Control de servicios (detener/levantar) para los fallos inducidos P05, P09 y P12.
- Registro de evidencias: cada acción relevante deja X-Request-ID, estado HTTP y prueba en un .jsonl
  (sin cookies, tokens ni contraseñas).
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parent.parent.parent
BASE_URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8000")
DIR_EVIDENCIA = Path(os.getenv("E2E_EVIDENCIA_DIR", RAIZ / "docs" / "evidencias" / "_ultima_ejecucion"))

DBS = {
    "orders": RAIZ / "services" / "orders" / "dbOrders.sqlite",
    "payments": RAIZ / "services" / "payments" / "dbPayments.sqlite",
    "inventory": RAIZ / "services" / "inventory" / "dbInventory.sqlite",
    "clients": RAIZ / "services" / "clients" / "dbClients.sqlite",
    "auth": RAIZ / "auth_service" / "dbIdentity.sqlite",
}

# Cuentas ficticias sembradas (datos de prueba, no reales). Ver scripts/sembrar_datos.py y auth_service/db_auth.py
CUENTAS = {
    "ana": ("ana", "1234"),
    "silenay": ("silenay", "silenay123"),
    "admin": ("administrador1", "admin123"),
}

COOKIE = "session_token"


# ------------------------------------------------------------------ configuración (.env, nunca de os.environ)
def leer_env() -> dict[str, str]:
    """tests/conftest.py reemplaza os.environ con secretos aleatorios de la suite en memoria; los servicios REALES
    usan los de .env, así que se leen directamente del archivo."""
    datos: dict[str, str] = {}
    ruta = RAIZ / ".env"
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^\s*([A-Z_]+)=(.*)$", linea)
            if m:
                datos[m.group(1)] = m.group(2).strip()
    return datos


ENV = leer_env()
LIMITE_LOGIN = int(ENV.get("RATE_LIMIT_LOGIN_POR_MIN", "5"))
LIMITE_GENERAL = int(ENV.get("RATE_LIMIT_GENERAL_POR_MIN", "120"))
VENTANA = 60.0


def gateway_en_linea() -> bool:
    try:
        return httpx.get(f"{BASE_URL}/health", timeout=1.5).status_code == 200
    except Exception:
        return False


# ------------------------------------------------------------------ SQLite (solo lectura)
def db(nombre: str, sql: str, params: tuple = ()) -> list[dict]:
    con = sqlite3.connect(f"file:{DBS[nombre]}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def stock(producto_id: int = 1) -> int:
    return db("inventory", "SELECT stock FROM products WHERE id = ?", (producto_id,))[0]["stock"]


def conteos() -> dict[str, int]:
    return {
        "orders": db("orders", "SELECT COUNT(*) c FROM orders")[0]["c"],
        "payments": db("payments", "SELECT COUNT(*) c FROM payments")[0]["c"],
        "stock": stock(1),
    }


# ------------------------------------------------------------------ evidencias
def registrar(prueba: str, rid: str | None = None, **datos) -> None:
    """Deja una línea en el .jsonl de evidencias. Nunca recibe cookies ni contraseñas."""
    DIR_EVIDENCIA.mkdir(parents=True, exist_ok=True)
    registro = {"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "prueba": prueba, "rid": rid, **datos}
    with open(DIR_EVIDENCIA / "evidencias.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ cliente con presupuesto de tasa
class Cliente(httpx.Client):
    """httpx.Client que espera lo necesario para no exceder los límites reales del gateway.

    Los límites son por IP: login, registro y contacto tienen cada uno su cubo (LIMITE_LOGIN/min) y
    además existe un cubo general (LIMITE_GENERAL/min). Pasar `_libre=True` salta la espera (solo para las
    pruebas de límite de tasa)."""

    _marcas: dict[str, deque] = {}

    def __init__(self, **kw):
        kw.setdefault("base_url", BASE_URL)
        kw.setdefault("timeout", 15.0)
        super().__init__(**kw)

    @classmethod
    def _esperar(cls, cubo: str, maximo: int) -> None:
        marcas = cls._marcas.setdefault(cubo, deque())
        while True:
            ahora = time.monotonic()
            while marcas and ahora - marcas[0] > VENTANA + 1:
                marcas.popleft()
            if len(marcas) < maximo - 1:  # deja 1 de margen
                marcas.append(ahora)
                return
            time.sleep(max(0.5, VENTANA + 1 - (ahora - marcas[0])))

    @classmethod
    def vaciar(cls, cubo: str) -> None:
        """Espera hasta que el cubo del gateway esté vacío (para probar el límite desde cero)."""
        marcas = cls._marcas.get(cubo)
        if marcas:
            time.sleep(max(0.0, VENTANA + 2 - (time.monotonic() - marcas[-1])))
            marcas.clear()

    def post(self, url, *args, _libre: bool = False, **kw):  # type: ignore[override]
        return self.request("POST", url, *args, _libre=_libre, **kw)

    def request(self, method, url, *args, _libre: bool = False, **kw):  # type: ignore[override]
        if not _libre:
            ruta = str(url).split("?")[0]
            if method.upper() == "POST" and ruta in ("/auth/login", "/auth/register", "/public/contact"):
                self._esperar(ruta, LIMITE_LOGIN)
            self._esperar("general", LIMITE_GENERAL)
        return super().request(method, url, *args, **kw)


def iniciar_sesion(clave: str) -> Cliente:
    usuario, clave_ = CUENTAS[clave]
    c = Cliente()
    r = c.post("/auth/login", json={"username": usuario, "password": clave_})
    assert r.status_code == 200, f"login de {usuario} falló: {r.status_code}"
    assert COOKIE in c.cookies
    return c


def pedido(cli: Cliente, cantidad: int = 1, producto: int = 1, clave: str | None = None, rid: str | None = None,
           metodo: str = "retiro", direccion: str = "", nombre: str = "Prueba E2E"):
    headers = {}
    if clave:
        headers["X-Idempotency-Key"] = clave
    if rid:
        headers["X-Request-ID"] = rid
    return cli.post("/api/orders", headers=headers, json={
        "items": [{"id": producto, "cantidad": cantidad}], "metodo": metodo, "nombre": nombre,
        "telefono": "+56911112222", "direccion": direccion, "notas": "prueba e2e real"})


# ------------------------------------------------------------------ control de servicios (fallos inducidos)
SERVICIOS = {
    # puerto: (carpeta, módulo:app)
    8100: ("auth_service", "auth_service:app"),
    9001: ("services/inventory", "inventory_service:app"),
    9002: ("services/orders", "orders_service:app"),
    9003: ("services/clients", "clients_service:app"),
    9004: ("services/payments", "payments_service:app"),
    8050: ("graphql_gateway", "server:app"),
}


def _pids_en_puerto(puerto: int) -> set[int]:
    import psutil
    pids = set()
    for c in psutil.net_connections(kind="tcp"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == puerto and c.pid:
            pids.add(c.pid)
    return pids


def detener_servicio(puerto: int) -> None:
    import psutil
    for pid in _pids_en_puerto(puerto):
        try:
            p = psutil.Process(pid)
            for hijo in p.children(recursive=True):
                hijo.kill()
            p.kill()
        except psutil.NoSuchProcess:
            pass
    for _ in range(30):
        if not _pids_en_puerto(puerto):
            return
        time.sleep(0.3)
    raise RuntimeError(f"No se pudo detener el servicio del puerto {puerto}")


def levantar_servicio(puerto: int, extra_env: dict[str, str] | None = None) -> None:
    carpeta, app = SERVICIOS[puerto]
    entorno = {**os.environ, **ENV, **(extra_env or {})}
    # La suite en memoria (tests/conftest.py) deja rutas de BD temporales en os.environ: no deben heredarse.
    for k in [k for k in entorno if k.endswith("_DB_PATH")]:
        entorno.pop(k)
    DIR_EVIDENCIA.mkdir(parents=True, exist_ok=True)
    log = open(DIR_EVIDENCIA / f"servicio_{puerto}.log", "ab")
    subprocess.Popen(
        [sys.executable, "-m", "uvicorn", app, "--host", "127.0.0.1", "--port", str(puerto)],
        cwd=str(RAIZ / carpeta), env=entorno, stdout=log, stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(60):
        try:
            if httpx.get(f"http://127.0.0.1:{puerto}/health", timeout=1).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"El servicio del puerto {puerto} no volvió a responder")
