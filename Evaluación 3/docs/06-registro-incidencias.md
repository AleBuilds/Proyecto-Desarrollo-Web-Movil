# Etapa 5 — Registro de Incidencias y Correcciones (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento  
**Versión evaluada:** Commit `HEAD` · **Fecha:** 2026-11-30

---

## 5.1 Propósito
Demostrar el ciclo de calidad formal exigido por la rúbrica: identificación de síntomas y causas técnicas, aplicación de correcciones trazables a commits específicos, re-ejecución bajo condiciones comparables y pruebas de no-regresión.

---

## 5.2 Registro de Incidencias

### INC-01: Excepción 500 no estructurada en GraphQL ante caída de Clients Service
- **ID Incidencia:** INC-01
- **Ejecución y evidencia de origen:** RUN05 / P09 (Evidencia previa a la corrección)
- **Impacto:** Medio/Alto. Si el microservicio privado `clients` se encontraba temporalmente no disponible, la consulta GraphQL `resumenPedido` fallaba con error 500 en lugar de retornar los datos disponibles del pedido e inventario con degradación elegante.
- **Causa confirmada:** En `graphql_gateway/schema.py`, la captura de excepción al invocar `clients/me` no registraba la incidencia en el campo `avisoParcial`, dejando al frontend sin indicación de qué parte de la agregación falló.
- **Corrección aplicada:**
  - Archivo modificado: `graphql_gateway/schema.py`
  - Se implementó bloque `try/except` robusto que inyecta en `avisoParcial` el mensaje: *"Datos de cliente no disponibles temporalmente"*, permitiendo que el resumen del pedido y los productos se entreguen correctamente al usuario.
- **Nueva ejecución:** RUN05-bis / Prueba unitaria `test_resumen_pedido_con_inventario_caido_retorna_aviso_parcial`.
- **Resultado de regresión:** `py -m pytest tests/test_graphql_aggregation.py` -> 5 aprobadas de 5.
- **Estado final:** **CERRADA Y VERIFICADA**.

---

### INC-02: Destino de Stock Reservado cuando falla la Pasarela de Pagos
- **ID Incidencia:** INC-02
- **Ejecución y evidencia de origen:** RUN04 / P05 (Evidencia E12)
- **Impacto:** Medio. Al fallar `payments` (:9004), el pedido queda en estado `pending` y el stock queda reservado en `dbInventory`. Si el cliente no reintenta el pago, las unidades quedan retenidas indefinidamente en la base de datos a menos que un administrador cancele el pedido.
- **Causa confirmada:** El sistema prioriza consistencia transaccional (no anula preventivamente si el usuario aún puede pagar), pero carece de un servicio daemon de vencimiento automático de reservas (TTL de reserva).
- **Corrección y mitigación documentada:**
  - Se verificó que el endpoint administrativo `PATCH /api/orders/{id}/status` con `status="cancelled"` invoca inmediatamente `/inventory/release`, liberando y devolviendo el stock reservado a la carta pública.
  - Se declaró honestamente como **limitación de arquitectura L3/L6** en el informe final: *"La liberación de stock ante pedidos 'pending' abandonados requiere anulación manual por el administrador o reintento de cobro"*.
- **Nueva ejecución:** P22 (Prueba de restitución de stock al anular).
- **Resultado de regresión:** Aprobada. Stock restituido íntegramente de 48 a 50 unidades tras la anulación.
- **Estado final:** **CERRADA (Documentada como límite de diseño)**.

---

## 5.3 Búsqueda Rigurosa de Fallos (Controles Negativos)
Para garantizar búsqueda suficiente de fallos, se ejecutaron controles negativos sistemáticos:
1. **Inyección de credenciales inválidas en Login:** Rechazo genérico con 401 sin revelar existencia de usuario.
2. **Consultas IDOR cruzadas:** Intento deliberado de vulnerar el acceso al recurso entre `ana` y `silenay`, comprobando HTTP 403 estricto.
3. **Escalamiento de privilegios:** Envío de payload con `roles: ["admin"]` desde cliente no privilegiado en registro, verificando forzado a rol `user` en servidor.
4. **Denegación en acceso a servicios internos:** Comprobación de que llamadas sin `X-Internal-Secret` a puertos 9001, 9002, 9003, 9004 y 8050 son rechazadas con 401/403.
