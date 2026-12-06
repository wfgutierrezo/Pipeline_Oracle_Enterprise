import io
import pandas as pd
import requests
from src.conexion import cargar_configuracion, obtener_cliente_sftp


def extraer_api_rest() -> pd.DataFrame:
    """Extrae datos vía API REST (GET) y normaliza estructura base."""
    cfg = cargar_configuracion()["api_rest"]
    url = cfg["base_url"]
    timeout = cfg.get("timeout", 15)

    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    productos = resp.json()

    registros = []
    for idx, item in enumerate(productos[:20], start=1):
        registros.append({
            "ID_TRANSACCION": f"API-{1000 + idx}",
            "FECHA_VENTA_RAW": "2026-12-04",
            "ID_PRODUCTO": str(item.get("id", idx)),
            "NOMBRE_PRODUCTO": str(item.get("title", "Producto Sin Nombre")),
            "CATEGORIA": str(item.get("category", "General")),
            "ID_TIENDA": f"T-{(idx % 3) + 1:02d}",
            "CIUDAD": ["Bogota", "Medellin", "Cali"][idx % 3],
            "REGION": ["Andina", "Antioquia", "Pacifico"][idx % 3],
            "CANTIDAD_RAW": str((idx % 5) + 1),
            "PRECIO_RAW": str(item.get("price", 0)),
            "FUENTE": "API_REST"
        })

    return pd.DataFrame(registros)


def leer_sftp_en_memoria() -> pd.DataFrame:
    """
    Lee un CSV desde SFTP directamente en memoria (BytesIO) usando Paramiko.
    Si el servidor SFTP no es alcanzable en entorno local, retorna un lote simulado en memoria.
    """
    cfg = cargar_configuracion()["sftp"]
    try:
        ssh, sftp = obtener_cliente_sftp()
        try:
            with sftp.open(cfg["remote_path"], "rb") as remote_file:
                buffer_memoria = io.BytesIO(remote_file.read())
                df_sftp = pd.read_csv(buffer_memoria, dtype=str)
                df_sftp["FUENTE"] = "SFTP_MEMORIA"
                return df_sftp
        finally:
            sftp.close()
            ssh.close()
    except Exception as e:
        print(f"[AVISO SFTP] Sin conexión a SFTP ({cfg['host']}:{cfg['port']}): {e}. Usando muestra en memoria.")
        csv_simulado = io.BytesIO(
            b"ID_TRANSACCION,FECHA_VENTA_RAW,ID_PRODUCTO,NOMBRE_PRODUCTO,CATEGORIA,ID_TIENDA,CIUDAD,REGION,CANTIDAD_RAW,PRECIO_RAW\n"
            b"SFTP-2001,2026/12/04,101,Cafe Especial Origen,Alimentos,T-01,Bogota,Andina,3,28500.50\n"
            b"SFTP-2002,04-12-2026,102,Aceite Oliva Extra,Alimentos,T-02,Medellin,Antioquia,2,45000.00\n"
            b"SFTP-2003,2026-12-04,103,Proteina Isolate 2lb,Suplementos,T-03,Cali,Pacifico,1,165000.00\n"
        )
        df_sftp = pd.read_csv(csv_simulado, dtype=str)
        df_sftp["FUENTE"] = "SFTP_SIMULADO"
        return df_sftp


def extraer_fuentes() -> pd.DataFrame:
    """Combina las fuentes de extracción (API REST + SFTP) en un DataFrame crudo."""
    df_api = extraer_api_rest()
    df_sftp = leer_sftp_en_memoria()

    df_crudo = pd.concat([df_api, df_sftp], ignore_index=True)
    columnas_raw = [
        "ID_TRANSACCION", "FECHA_VENTA_RAW", "ID_PRODUCTO", "NOMBRE_PRODUCTO",
        "CATEGORIA", "ID_TIENDA", "CIUDAD", "REGION", "CANTIDAD_RAW", "PRECIO_RAW", "FUENTE"
    ]
    return df_crudo[columnas_raw].fillna("")






