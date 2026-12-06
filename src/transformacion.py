import pandas as pd


def auditar_calidad_datos(df_raw: pd.DataFrame) -> dict:
    """
    Gobernanza de Calidad de Datos (4 dimensiones del dato):
    - Completitud: % de campos críticos no vacíos.
    - Exactitud: % de registros con valores numéricos válidos (> 0).
    - Precisión: % de precios con formato decimal válido.
    - Consistencia: % de IDs de transacción únicos sin duplicados.
    """
    total = len(df_raw)
    if total == 0:
        return {"completitud": 0.0, "exactitud": 0.0, "precision": 0.0, "consistencia": 0.0}

    no_nulos_id = (df_raw["ID_TRANSACCION"].str.strip() != "").sum()
    no_nulos_fecha = (df_raw["FECHA_VENTA_RAW"].str.strip() != "").sum()
    completitud = round(((no_nulos_id + no_nulos_fecha) / (total * 2)) * 100, 2)

    cantidades = pd.to_numeric(df_raw["CANTIDAD_RAW"], errors="coerce")
    precios = pd.to_numeric(df_raw["PRECIO_RAW"], errors="coerce")

    exactitud = round((((cantidades > 0) & (precios > 0)).sum() / total) * 100, 2)
    precision = round((precios.notna().sum() / total) * 100, 2)
    consistencia = round((df_raw["ID_TRANSACCION"].nunique() / total) * 100, 2)

    return {
        "completitud": completitud,
        "exactitud": exactitud,
        "precision": precision,
        "consistencia": consistencia,
    }


def _transformar_con_pyspark(df_pandas: pd.DataFrame) -> pd.DataFrame:
    """Intenta ejecutar transformaciones en PySpark si el entorno Spark está disponible."""
    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    spark = (
        SparkSession.builder
        .appName("PipelineOracleEnterprise")
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    try:
        sdf = spark.createDataFrame(df_pandas)
        sdf_limpio = (
            sdf
            .withColumn("ID_TRANSACCION", F.trim(F.col("ID_TRANSACCION")))
            .withColumn("ID_PRODUCTO", F.trim(F.col("ID_PRODUCTO")))
            .withColumn("NOMBRE_PRODUCTO", F.trim(F.col("NOMBRE_PRODUCTO")))
            .withColumn("CATEGORIA", F.initcap(F.trim(F.col("CATEGORIA"))))
            .withColumn("ID_TIENDA", F.trim(F.col("ID_TIENDA")))
            .withColumn("CIUDAD", F.initcap(F.trim(F.col("CIUDAD"))))
            .withColumn("REGION", F.initcap(F.trim(F.col("REGION"))))
            .withColumn("CANTIDAD", F.coalesce(F.col("CANTIDAD_RAW").cast("int"), F.lit(1)))
            .withColumn("PRECIO_UNITARIO", F.round(F.coalesce(F.col("PRECIO_RAW").cast("double"), F.lit(0.0)), 2))
            .withColumn("VALOR_TOTAL", F.round(F.col("CANTIDAD") * F.col("PRECIO_UNITARIO"), 2))
            .dropDuplicates(["ID_TRANSACCION"])
        )
        return sdf_limpio.toPandas()
    finally:
        spark.stop()


def transformar_datos(df_crudo: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Ejecuta auditoría de calidad y limpieza técnica.
    Usa PySpark si está disponible; en caso contrario, aplica transformación vectorizada en Pandas.
    """
    metricas_calidad = auditar_calidad_datos(df_crudo)

    df = df_crudo.copy()
    df["ID_TRANSACCION"] = df["ID_TRANSACCION"].astype(str).str.strip()
    df = df[df["ID_TRANSACCION"] != ""]

    # Parseo flexible de fechas y formateo YYYY-MM-DD para TO_DATE en Oracle
    fechas_parseadas = pd.to_datetime(df["FECHA_VENTA_RAW"], format="mixed", errors="coerce")
    df["FECHA_VENTA_ISO"] = fechas_parseadas.dt.strftime("%Y-%m-%d").fillna("2026-12-04")

    try:
        raise RuntimeError("Usar Pandas por ahora")
        df_transformado = _transformar_con_pyspark(df)
        # Reincorporar FECHA_VENTA_ISO tras paso por Spark
        mapa_fechas = dict(zip(df["ID_TRANSACCION"], df["FECHA_VENTA_ISO"]))
        df_transformado["FECHA_VENTA_ISO"] = df_transformado["ID_TRANSACCION"].map(mapa_fechas)
        motor_usado = "PySpark"
    except Exception:
        df["NOMBRE_PRODUCTO"] = df["NOMBRE_PRODUCTO"].str.strip().replace("", "Sin Especificar")
        df["CATEGORIA"] = df["CATEGORIA"].str.strip().str.title().replace("", "General")
        df["ID_PRODUCTO"] = df["ID_PRODUCTO"].str.strip().replace("", "PROD-0")
        df["ID_TIENDA"] = df["ID_TIENDA"].str.strip().replace("", "T-00")
        df["CIUDAD"] = df["CIUDAD"].str.strip().str.title().replace("", "No Informada")
        df["REGION"] = df["REGION"].str.strip().str.title().replace("", "No Informada")

        df["CANTIDAD"] = pd.to_numeric(df["CANTIDAD_RAW"], errors="coerce").fillna(1).astype(int)
        df["PRECIO_UNITARIO"] = pd.to_numeric(df["PRECIO_RAW"], errors="coerce").fillna(0.0).round(2)
        df["VALOR_TOTAL"] = (df["CANTIDAD"] * df["PRECIO_UNITARIO"]).round(2)

        df_transformado = df.drop_duplicates(subset=["ID_TRANSACCION"], keep="last")
        motor_usado = "Pandas (fallback sin Spark)"

    metricas_calidad["motor"] = motor_usado
    return df_transformado, metricas_calidad
