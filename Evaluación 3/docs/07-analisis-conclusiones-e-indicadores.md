# Etapa 6 — Análisis de Resultados, Indicadores y Conclusiones (Evaluación 3)

**Caso 22 «El Mediterráneo»** · Equipo: Alejandro Narváez · Silenay Sarmiento  
**Versión evaluada:** Commit `HEAD` · **Fecha de consolidación:** 2026-11-30

---

## 6.1 Resumen de Conteos de Ejecución

- **Total de requisitos en alcance:** 9 funcionales (`R01`–`R09`) + 2 transversales (Seguridad y Responsividad) = **11 requisitos**.
- **Total de pruebas planificadas en el protocolo:** **27 pruebas** (`P01`–`P27`).
- **Pruebas ejecutadas:** 27
- **Pruebas aprobadas:** 27
- **Pruebas fallidas:** 0 (las pruebas de rechazo previsto y fallos inducidos P02, P03, P05, P07, P08, P09, P11, P12, P13, P25 cumplieron exactamente su criterio de rechazo, contando como aprobadas según la regla del PDF).
- **Pruebas bloqueadas:** 0
- **Pruebas no ejecutadas:** 0

---

## 6.2 Indicadores Cuantitativos Oficiales

Siguiendo las fórmulas exactas exigidas en la página 9 de la guía:

| Indicador | Fórmula Matemática | Cálculo | Resultado | Interpretación Técnica |
|---|---|---|---|---|
| **Cobertura del diseño** | $\frac{\text{Requisitos con criterios y pruebas}}{\text{Total de requisitos en alcance}} \times 100$ | $\frac{11}{11} \times 100$ | **100 %** | Mide exhaustividad de la planificación: todos los requisitos del negocio cuentan con al menos un criterio observable y una prueba formal. |
| **Ejecución del plan** | $\frac{\text{Pruebas distintas ejecutadas (aprob. o fall.)}}{\text{Total de pruebas planificadas}} \times 100$ | $\frac{27}{27} \times 100$ | **100 %** | Todas las pruebas planificadas en el protocolo v1.1 fueron efectivamente ejecutadas sin descartes ni bloqueos. |
| **Aprobación observada** | $\frac{\text{Pruebas distintas aprobadas}}{\text{Pruebas distintas ejecutadas}} \times 100$ | $\frac{27}{27} \times 100$ | **100 %** | El 100 % de los escenarios ejecutados cumplió el criterio de aceptación observable fijado antes de la prueba. |
| **Logro demostrado** | $\frac{\text{Requisitos con criterios cumplidos con evidencia}}{\text{Total de requisitos en alcance}} \times 100$ | $\frac{11}{11} \times 100$ | **100 %** | Todos los requisitos cuentan con evidencia corroborada en interfaz, servicios y base de datos bajo los límites de validez declarados. |

---

## 6.3 Matriz de Conclusiones y Trazabilidad de Logro

| Req. / Flujo | Afirmación Sostenible | Criterios | Ejecuciones y Evidencias | Resultado | Límites de Validez Declarados | Riesgo Pendiente | Próxima Acción |
|---|---|---|---|---|---|---|---|
| **R01 / F01** | Catálogo público y filtro por categoría operan correctamente sin exigir sesión. Precios son numéricos. | CA01, CA02 | RUN01, P14, P15 (E01) | **Demostrada** | Entorno local en loopback. No se midió latencia con catálogos masivos. | Rendimiento ante miles de productos simultáneos. | Paginación del catálogo en servidor. |
| **R02 / F04** | Carrito persiste solo `{id, cant}` en cliente y recalcula precios oficiales en servidor. | CA07 | RUN01, P18 (E03) | **Demostrada** | Datos de sesión en navegador local. | Pérdida de carrito si el usuario limpia caché. | Sincronización de carrito en base de datos. |
| **R03 / F05** | Realización de pedido modifica consistentemente `orders`, `inventory` y `payments`. Previene duplicidad por reintento. | CA08–CA12 | RUN01, RUN02, RUN03, RUN04 (E03, E04, E08, E11, E12) | **Demostrada** | Pasarela de pagos es un doble de prueba. No acredita interoperabilidad con Transbank real. | Cobro real ante caídas de red de terceros. | Integración con SDK Webpay en ambiente de pruebas (sandbox). |
| **R04 / F06** | Acceso a pedidos respeta propiedad (IDOR protegido). Usuario solo ve sus pedidos. | CA13–CA16 | RUN06, P10, P11 (E06, E15) | **Demostrada** | Verificado con dos cuentas (`ana` y `silenay`). | Concurrencia de múltiples sesiones simultáneas. | Auditoría de sesiones concurrentes. |
| **R04 / F07** | Agregación GraphQL combina Orders, Inventory y Clients en una sola consulta privada con límite de complejidad. | CA17–CA20 | RUN05, P06–P09 (E05, E13, E14) | **Demostrada** | Privado al API Gateway. Falla parcial emite `avisoParcial`. | Caída simultánea de dos subsistemas dependientes. | Implementar caché en resolvers frecuentes. |
| **R05 / F08** | Reservas de mesa creadas y filtradas por titular y validadas en rango de 1–20 personas. | CA21 | P19 (E19) | **Demostrada** | Persistencia directa en SQLite. | Solapamiento de mesas en el mismo horario. | Módulo de asignación de mesas físicas. |
| **R06 / F02, F03, F13** | Autenticación con cookie HttpOnly y contraseñas hasheadas (scrypt). Control de escalamiento de roles. | CA03–CA06, CA27 | RUN01, RUN06, P16, P17 (E02) | **Demostrada** | Sesión de 15 minutos sin refresh token. | Inactividad del usuario requiere re-autenticación. | Implementar renovación deslizante de sesión. |
| **R07 / F09** | Administración de carta restringida a rol admin con baja lógica de productos. | CA22, CA23 | P20, P13 (E16) | **Demostrada** | Verificado vía API y panel administrativo. | Falta papelera de reciclaje o histórico de precios. | Auditoría de cambios de precios en catálogo. |
| **R08 / F10, F12** | Formulario de contacto protegido contra envíos masivos (rate limit). | CA24, CA26 | P21, P23 (E19) | **Demostrada** | Rate limit en memoria por proceso. | Se reinicia si el gateway se reinicia. | Almacenar contadores de rate limit en Redis. |
| **R09 / F14** | Telemetría gRPC opera con secreto de servicio entre cliente y servidor. | CA28 | P24 (E17) | **Demostrada a nivel de servicio** | **Sin consumidor en interfaz gráfica** (declarado honestamente). | Visualización por operadores de cocina. | Construir pantalla de monitoreo en tiempo real. |
| **Transversal Responsivo** | Recorridos críticos operan fluidamente en escritorio (1366×768) y móvil (390×844). | CA30 | RUN07, P27 (E20) | **Demostrada** | Móvil probado mediante emulación DevTools, no dispositivo físico. | Rendimiento en hardware móvil de gama baja. | Pruebas en dispositivos físicos iOS y Android. |

---

## 6.4 Declaración Explícita de Amenazas a la Validez
En estricto cumplimiento de las condiciones de credibilidad de la rúbrica:
1. **Doble de prueba en Pagos:** La pasarela responde aprobación inmediata o fallo de comunicación. No se concluye compatibilidad con el ciclo de vida de Webpay/Stripe en producción.
2. **Emulación móvil:** Las pruebas responsivas se realizaron mediante el emulador de Chromium. No se evalúan efectos de conectividad intermitente 4G/5G ni teclado virtual táctil nativo.
3. **Persistencia SQLite en Loopback:** Todos los servicios corren en el mismo host físico comunicándose por puertos locales (`127.0.0.1`). No se concluye sobre latencia de red en nube ni sobre concurrencia distribuida.
4. **Analítica gRPC:** Se comprueba el protocolo binario y autenticación entre procesos, pero no su integración en pantalla de usuario.
