# Etapa 7 — Guion de Defensa y Registro de Contribuciones (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento  
**Fecha:** 2026-11-30

---

## 7.1 Distribución de Contribuciones del Equipo

Para acreditar trabajo equitativo y dominio individual (requisito de la rúbrica):

| Integrante | Áreas Principales de Responsabilidad | Aportes Técnicos y Documentales Concretos |
|---|---|---|
| **Silenay Sarmiento** | - Definición de Línea Base y Alcance (Etapa 1).<br/>- Redacción del Protocolo de Pruebas CA01–CA30 y P01–P27 (Etapa 2).<br/>- Flujos críticos de Autenticación, Pedido y GraphQL.<br/>- Ejecución de pruebas (ver fichas del RUN oficial: ejecutor anotado por RUN). | - Documentos `01-linea-base-y-alcance.md` y `02-protocolo-de-pruebas.md`.<br/>- Manual de video de avance 1.<br/>- Observabilidad en microservicios e inyección de `rid`. |
| **Alejandro Narváez** | - Revisión cruzada de criterios y protocolos.<br/>- Suite E2E de validación contra servicios reales (`tests/e2e_real/`).<br/>- Manejo de fallos inducidos y mitigación en GraphQL.<br/>- Ejecución de pruebas (ver fichas del RUN oficial: ejecutor anotado por RUN) y protocolo responsivo.<br/>- Consolidación de Bitácora, Incidencias, Matriz de Trazabilidad e Indicadores. | - Script `scripts/probar_fallos_inducidos.py` (reemplazado por pruebas automáticas en `test_20_fallos_inducidos.py`).<br/>- Suite `tests/e2e_real/` (`test_10_funcional.py`, `test_20_fallos_inducidos.py`, `test_90_ratelimit.py`).<br/>- Robustecimiento de `graphql_gateway/schema.py` (`avisoParcial` para Clients).<br/>- Generación de `entorno-versiones.txt`, matriz `.csv` completa y documentos de Etapas 3 a 7. |

---

## 7.2 Guion Paso a Paso para la Defensa Oral ante el Docente

Este guion sigue rigurosamente los 6 pasos exigidos en la página 11 de la guía de evaluación:

### Paso 1: Presentación del Entorno y Límites Honestos (1 minuto)
- **Quién habla:** Silenay o Alejandro.
- **Qué decir:**
  > *"Profesor, nuestro sistema es el Caso 22 'El Mediterráneo'. Está compuesto por 8 procesos reales: API Gateway en el 8000, Auth Service en el 8100, y subsistemas privados en 9001 al 9004, más GraphQL en el 8050 y gRPC en el 50051.  
  > Como declaramos honestamente en la línea base:  
  > 1) La pasarela de pagos es un doble de prueba que simula el contrato.  
  > 2) La analítica gRPC opera a nivel de servicio interno y no tiene pantalla de usuario.  
  > 3) El entorno móvil fue probado con emulación DevTools."*

---

### Paso 2: Demostración de un Recorrido Crítico (RC1 - Realizar Pedido) (2 minutos)
- **Quién opera la pantalla:** Alejandro o Silenay.
- **Acción:**
  1. Mostrar el navegador en `http://127.0.0.1:8000/menu.html` con la pestaña F12 Network abierta.
  2. Iniciar sesión como `ana` (mostrar que se emite la cookie `session_token` HttpOnly y `localStorage` queda limpio).
  3. Agregar 2× Hummus Especial al carrito.
  4. En la pantalla de entrega seleccionar **Retiro** y presionar **Confirmar y pagar**.
  5. Mostrar en Network la petición `POST /api/orders` con código **201**, payload que **no contiene precios**, y señalar el `X-Request-ID`.
  6. Mostrar inmediatamente la consola del Gateway, Auth, Orders, Inventory y Payments donde se observa el mismo `rid`.
  7. Ejecutar en otra consola `py scripts/verificar_persistencia.py` y mostrar que se insertó la fila en `orders`, el pago en `payments` y el stock de Hummus bajó de 50 a 48.

---

### Paso 3: Demostración de Fallo Controlado y Recuperación (2 minutos)
- **Acción ante el docente:**
  1. **Si pide probar Payments caído (P05):**
     - Cerrar o detener la ventana del microservicio Payments (:9004).
     - Intentar realizar un pedido.
     - Mostrar que el sistema responde con degradación controlada: el pedido queda en estado `pending` (no confirmado) y la tabla de pagos queda en cero.
     - Explicar la mitigación: el stock queda reservado preventivamente; si el pedido se cancela, el stock se devuelve con `PATCH /orders/{id}/status`.
  2. **Si pide probar GraphQL con Inventory caído (P09):**
     - Detener la ventana de Inventory (:9001).
     - Recargar la página de confirmación del pedido.
     - Mostrar que GraphQL responde 200 con `avisoParcial: "Información de inventario no disponible temporalmente; mostrando datos base."` en lugar de una pantalla en blanco o error 500.

---

### Paso 4: Trazabilidad de una Conclusión del Informe (1 minuto)
- **Acción:**
  1. Abrir el archivo `03-matriz-trazabilidad.csv` o el informe `07-analisis-conclusiones-e-indicadores.md`.
  2. Elegir la fila **R04 / F06 (Control IDOR de pedidos propios y ajenos)**.
  3. Reconstruir la cadena completa en vivo:
     - **Requisito:** R04 (Privacidad y acceso a pedidos).
     - **Criterio de Aceptación:** CA14 (Un usuario no puede consultar pedidos ajenos).
     - **Prueba:** P11.
     - **Ejecución:** RUN oficial (`RUN_A` y `RUN_B`; commit en `ficha-entorno.json`).
     - **Evidencia:** `evidencias.jsonl` (P11, rid) + `logs_por_rid/P11_<rid>.txt` + respuesta 403 sin datos del pedido.
     - **Conclusión:** la que resulte del RUN oficial; hoy figura como «No demostrada» en la matriz.

---

### Paso 5: Explicación de una Corrección (Incidencia INC-01) (1 minuto)
- **Qué explicar:**
  > *"Durante la integración detectamos la incidencia INC-01: si el servicio de Clientes fallaba, el resumen GraphQL se entregaba sin cliente y sin avisar, parecía completo. Corregimos el resolver en `schema.py` para capturar la indisponibilidad de Clients e inyectar el mensaje en `avisoParcial`. Lo validamos con `test_p09_clients_caido_aviso_parcial_y_recuperacion`, que detiene Clients de verdad, comprueba el aviso y la recuperación; su resultado oficial es el del RUN. (Una revisión posterior detectó que el defecto real era la omisión silenciosa, no un error 500: INC-01 en `06`.)"*

---

### Paso 6: Preguntas del Docente y Cierre
- Responder con tranquilidad remitiendo a los documentos técnicos (`01` al `07`).
- Cualquier modificación solicitada en vivo se declara como una versión nueva posterior a la entrega.
