"""[OBSOLETO desde 2026-11-30] Reemplazado por tests/e2e_real/test_20_fallos_inducidos.py, que detiene y levanta los
servicios automáticamente y comprueba los criterios con aserciones. Este script exige intervención manual, solo imprime
mensajes y no prueba «sin cookie» ni «sesión expirada»; se conserva únicamente como apoyo para la demostración en vivo.

Script para comprobar los fallos inducidos (P05, P09, P12) requeridos en la Evaluación 3.

Uso:
  py scripts\\probar_fallos_inducidos.py p05    (Verifica degradación controlada cuando Payments :9004 está caído)
  py scripts\\probar_fallos_inducidos.py p09    (Verifica avisoParcial en GraphQL cuando Inventory :9001 está caído)
  py scripts\\probar_fallos_inducidos.py p12    (Verifica sesión expirada y logout)
"""
import sys
import uuid
import sqlite3
import httpx
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE_URL = "http://127.0.0.1:8000"
DBS = {
    "orders": RAIZ / "services" / "orders" / "dbOrders.sqlite",
    "payments": RAIZ / "services" / "payments" / "dbPayments.sqlite",
    "inventory": RAIZ / "services" / "inventory" / "dbInventory.sqlite",
}


def consulta_db(nombre: str, sql: str, params: tuple = ()):
    db_path = DBS[nombre]
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    filas = [dict(r) for r in con.execute(sql, params).fetchall()]
    con.close()
    return filas


def probar_p05():
    print("\n--- Ejecutando P05: Payments indisponible (recuperación / fallo) ---")
    client = httpx.Client(base_url=BASE_URL, timeout=10.0)
    # Login como ana
    r_login = client.post("/auth/login", json={"username": "ana", "password": "1234"})
    if r_login.status_code != 200:
        print("[ERROR] No se pudo iniciar sesión con ana. ¿Está el API Gateway en 8000?")
        return

    rid = f"fallo-p05-{uuid.uuid4().hex[:8]}"
    print(f"[*] Enviando pedido con rid={rid}...")
    payload = {
        "items": [{"id": 1, "cantidad": 1}],
        "metodo": "retiro",
        "nombre": "Ana Prueba P05",
        "telefono": "+56911112222",
        "notas": "Fallo inducido payments",
    }
    resp = client.post("/api/orders", json=payload, headers={"X-Request-ID": rid})
    print(f"[*] Código HTTP recibido: {resp.status_code}")
    data = resp.json()
    order_id = data.get("id")
    estado = data.get("status")
    print(f"[*] Pedido ID: {order_id}, Estado retornado: {estado}")

    # Consultar SQLite
    pagos = consulta_db("payments", "SELECT * FROM payments WHERE order_id = ?", (order_id,))
    print(f"[*] Registros en dbPayments para order_id={order_id}: {len(pagos)}")
    if estado == "pending" and len(pagos) == 0:
        print("[EXITO P05] El pedido quedó 'pending' de forma segura y no se registró pago inexistente.")
    elif estado == "confirmed":
        print("[INFO] Payments está activo y confirmó el pago. Para simular la caída, detenga la ventana de Payments :9004.")


def probar_p09():
    print("\n--- Ejecutando P09: Inventory indisponible en GraphQL (avisoParcial) ---")
    client = httpx.Client(base_url=BASE_URL, timeout=10.0)
    client.post("/auth/login", json={"username": "ana", "password": "1234"})

    # Crear pedido
    r_order = client.post("/api/orders", json={"items": [{"id": 1, "cantidad": 1}], "metodo": "retiro", "nombre": "Ana P09", "telefono": "+56911112222"})
    if r_order.status_code != 201:
        print("[ERROR] No se pudo crear pedido previo.")
        return
    oid = r_order.json()["id"]

    query = f"""
    query {{
        resumenPedido(orderId: {oid}) {{
            orderId
            status
            total
            avisoParcial
            items {{
                nombre
                categoria
            }}
        }}
    }}
    """
    resp = client.post("/graphql", json={"query": query})
    print(f"[*] GraphQL HTTP: {resp.status_code}")
    data = resp.json().get("data", {}).get("resumenPedido")
    if data:
        print(f"[*] Pedido {data['orderId']} consultado.")
        print(f"[*] avisoParcial: {data.get('avisoParcial')}")
        if data.get("avisoParcial"):
            print("[EXITO P09] avisoParcial presente y no vacío ante falla parcial de dependencia.")
        else:
            print("[INFO] Inventory está respondiendo normalmente (sin avisoParcial). Detenga la ventana de Inventory :9001 para ver avisoParcial.")


def probar_p12():
    print("\n--- Ejecutando P12: Control de sesión expirada / logout ---")
    client = httpx.Client(base_url=BASE_URL, timeout=10.0)
    client.post("/auth/login", json={"username": "ana", "password": "1234"})
    r_orders = client.get("/api/orders")
    print(f"[*] Con sesión activa: GET /api/orders -> {r_orders.status_code}")

    r_logout = client.post("/auth/logout")
    print(f"[*] Logout ejecutado: {r_logout.status_code}")

    r_after = client.get("/api/orders")
    print(f"[*] Reutilizando cliente tras logout: GET /api/orders -> {r_after.status_code}")
    if r_after.status_code == 401:
        print("[EXITO P12] Acceso denegado (401) tras logout exitoso.")


if __name__ == "__main__":
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else "todos"
    if arg == "p05":
        probar_p05()
    elif arg == "p09":
        probar_p09()
    elif arg == "p12":
        probar_p12()
    else:
        probar_p05()
        probar_p09()
        probar_p12()
