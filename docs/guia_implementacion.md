# Guía de Implementación, ANS y Plan de Rollback

## 1. Acuerdos de Nivel de Servicio (ANS)
- **Disponibilidad de fuentes (API / SFTP):** Máximo **05:00 AM**.
- **Entrega de datos en Oracle (`FACT_VENTAS`):** Máximo **06:30 AM** (lunes a domingo).
- **Recuperabilidad (RTO):** Máximo **2 horas** ante incidentes de red, SFTP o base de datos.
- **Umbral de calidad:** Completitud de campos clave `>= 98%` y `0%` duplicados en `ID_TRANSACCION`.

## 2. Dimensiones de Gobernanza
- **Sistema:** Accesibilidad, disponibilidad y recuperabilidad.
- **Dato:** Completitud, exactitud, precisión y consistencia.

## 3. Pasos de Implementación
1. Configurar credenciales cifradas en `config/` (`secret.key` y `properties.json`).
2. Verificar conectividad a Oracle (`python -m src.conexion`).
3. Ejecutar el orquestador (`python main.py`).
4. Validar conteos y registros en `RAW_TRANSACCIONES`, `DIM_PRODUCTO`, `DIM_TIENDA` y `FACT_VENTAS`.

## 4. Plan de Rollback
- Si ocurre un error durante la carga, `cargar_raw_y_modelo()` ejecuta `conn.rollback()` automáticamente para no dejar escrituras parciales.
- Si se detecta un error lógico posterior al `commit`, se puede reprocesar la información desde `RAW_TRANSACCIONES` filtrando por `FECHA_CARGA` sin depender nuevamente del proveedor externo, o revertir los registros afectados de esa ejecución en `FACT_VENTAS`.