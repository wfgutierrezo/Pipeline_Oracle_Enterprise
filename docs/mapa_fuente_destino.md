# Mapa Fuente - Destino (Source-to-Target)

| Campo Fuente | Fuente | Tipo Origen | Regla de Transformación / Casteo | Tabla Destino | Campo Destino | Tipo Destino |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `id` / `ID_TRANSACCION` | API / SFTP | String | `trim()`, filtro no vacíos, deduplicación | `FACT_VENTAS` | `ID_TRANSACCION` | `VARCHAR2(50) PK` |
| `FECHA_VENTA_RAW` | API / SFTP | String | Parseo de fecha a `YYYY-MM-DD` + `TO_DATE(:4, 'YYYY-MM-DD')` | `FACT_VENTAS` | `FECHA_VENTA` | `DATE` |
| `ID_PRODUCTO` | API / SFTP | String | `trim()`, valor por defecto `PROD-0` | `DIM_PRODUCTO` / `FACT_VENTAS` | `ID_PRODUCTO` | `VARCHAR2(50) PK/FK` |
| `ID_TIENDA` | API / SFTP | String | `trim()`, valor por defecto `T-00` | `DIM_TIENDA` / `FACT_VENTAS` | `ID_TIENDA` | `VARCHAR2(50) PK/FK` |
| `CANTIDAD_RAW` | API / SFTP | String | Conversión numérica (`int`), defecto `1` | `FACT_VENTAS` | `CANTIDAD` | `NUMBER(10,0)` |
| `PRECIO_RAW` | API / SFTP | String | Conversión decimal (`float`, 2 dec.), defecto `0.0` | `FACT_VENTAS` | `PRECIO_UNITARIO` | `NUMBER(14,2)` |
| Calculado | Transformación | Numérico | `CANTIDAD * PRECIO_UNITARIO` redondeado a 2 decimales | `FACT_VENTAS` | `VALOR_TOTAL` | `NUMBER(16,2)` |