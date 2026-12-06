import time
from src.conexion import obtener_conexion_oracle
from src.extraccion import extraer_fuentes
from src.queries import (
    INSERT_RAW_TRANSACCIONES,
    MERGE_DIM_PRODUCTO,
    MERGE_DIM_TIENDA,
    MERGE_FACT_VENTAS,
    inicializar_modelo,
)
from src.transformacion import transformar_datos

TAMANO_LOTE = 1000


def ejecutar_en_lotes(cursor, query: str, registros: list[tuple], tamano_lote: int = TAMANO_LOTE):
    """Ejecuta sentencias DML/MERGE en bloques para optimizar el rendimiento en Oracle."""
    total = len(registros)
    for inicio in range(0, total, tamano_lote):
        lote = registros[inicio:inicio + tamano_lote]
        cursor.executemany(query, lote)


def cargar_raw_y_modelo(df_crudo, df_limpio):
    """Persiste primero la data cruda y luego consolida dimensiones y hechos con MERGE."""
    filas_raw = [
        (
            r["ID_TRANSACCION"], r["FECHA_VENTA_RAW"], r["ID_PRODUCTO"],
            r["NOMBRE_PRODUCTO"], r["CATEGORIA"], r["ID_TIENDA"],
            r["CIUDAD"], r["REGION"], r["CANTIDAD_RAW"], r["PRECIO_RAW"], r["FUENTE"]
        )
        for _, r in df_crudo.iterrows()
    ]

    # Deduplicar dimensiones dentro del mismo lote para evitar contención en MERGE
    df_prod = df_limpio[["ID_PRODUCTO", "NOMBRE_PRODUCTO", "CATEGORIA"]].drop_duplicates(subset=["ID_PRODUCTO"])
    filas_prod = [
        (r["ID_PRODUCTO"], r["NOMBRE_PRODUCTO"], r["CATEGORIA"])
        for _, r in df_prod.iterrows()
    ]

    df_tienda = df_limpio[["ID_TIENDA", "CIUDAD", "REGION"]].drop_duplicates(subset=["ID_TIENDA"])
    filas_tienda = [
        (r["ID_TIENDA"], r["CIUDAD"], r["REGION"])
        for _, r in df_tienda.iterrows()
    ]

    filas_fact = [
        (
            r["ID_TRANSACCION"], r["ID_PRODUCTO"], r["ID_TIENDA"],
            r["FECHA_VENTA_ISO"], int(r["CANTIDAD"]),
            float(r["PRECIO_UNITARIO"]), float(r["VALOR_TOTAL"])
        )
        for _, r in df_limpio.iterrows()
    ]

    with obtener_conexion_oracle() as conn:
        try:
            with conn.cursor() as cursor:
                # 1. Persistir capa cruda primero (evita reprocesos contra fuentes externas)
                ejecutar_en_lotes(cursor, INSERT_RAW_TRANSACCIONES, filas_raw)

                # 2. Poblar/actualizar dimensiones (PK)
                ejecutar_en_lotes(cursor, MERGE_DIM_PRODUCTO, filas_prod)
                ejecutar_en_lotes(cursor, MERGE_DIM_TIENDA, filas_tienda)

                # 3. Consolidar tabla de hechos (FK + TO_DATE)
                ejecutar_en_lotes(cursor, MERGE_FACT_VENTAS, filas_fact)

            conn.commit()
        except Exception:
            conn.rollback()
            raise


def run_pipeline():
    inicio_tiempo = time.perf_counter()
    print("=== Iniciando Pipeline_Oracle_Enterprise ===")

    inicializar_modelo()

    df_crudo = extraer_fuentes()
    print(f"[EXTRACCION] Registros crudos obtenidos: {len(df_crudo)}")

    df_limpio, calidad = transformar_datos(df_crudo)
    print(f"[CALIDAD] {calidad}")
    print(f"[TRANSFORMACION] Registros listos para carga: {len(df_limpio)}")

    cargar_raw_y_modelo(df_crudo, df_limpio)

    duracion = round(time.perf_counter() - inicio_tiempo, 2)
    print(f"[CARGA] Commit completado en OracleDB en {duracion}s.")
    print("=== Pipeline finalizado con éxito ===")


if __name__ == "__main__":
    run_pipeline()
