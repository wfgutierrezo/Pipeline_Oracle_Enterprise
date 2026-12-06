import json
import os
import oracledb
import paramiko
from cryptography.fernet import Fernet

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_KEY = os.path.join(BASE_DIR, "config", "secret.key")
RUTA_JSON = os.path.join(BASE_DIR, "config", "properties.json")


def cargar_configuracion() -> dict:
    """Lee properties.json y descifra las credenciales en memoria."""
    with open(RUTA_KEY, "rb") as f:
        cipher = Fernet(f.read())

    with open(RUTA_JSON, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    # Descifrar solo los campos sensibles en tiempo de ejecución
    cfg["oracle"]["password"] = cipher.decrypt(cfg["oracle"]["password"].encode()).decode()
    cfg["sftp"]["password"] = cipher.decrypt(cfg["sftp"]["password"].encode()).decode()
    return cfg


def obtener_conexion_oracle():
    """Retorna una conexión activa a OracleDB usando oracledb (modo Thin)."""
    cfg = cargar_configuracion()["oracle"]
    dsn = f"{cfg['host']}:{cfg['port']}/{cfg['service_name']}"
    return oracledb.connect(
        user=cfg["user"],
        password=cfg["password"],
        dsn=dsn
    )


def obtener_cliente_sftp():
    """Retorna el cliente SSH y SFTP de Paramiko para lectura directa en memoria."""
    cfg = cargar_configuracion()["sftp"]
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(
        hostname=cfg["host"],
        port=cfg["port"],
        username=cfg["user"],
        password=cfg["password"],
        timeout=15
    )
    return ssh, ssh.open_sftp()


# Prueba unitaria de conexión a Oracle
if __name__ == "__main__":
    try:
        with obtener_conexion_oracle() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 'Conexión exitosa a OracleDB ' || banner FROM v$version WHERE ROWNUM = 1")
                print(cursor.fetchone()[0])
    except Exception as e:
        print(f"Error de conexión a Oracle: {e}")
