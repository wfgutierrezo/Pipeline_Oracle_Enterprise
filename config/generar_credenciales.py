import json
import os
from cryptography.fernet import Fernet

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_KEY = os.path.join(BASE_DIR, "secret.key")
RUTA_JSON = os.path.join(BASE_DIR, "properties.json")

key = Fernet.generate_key()
with open(RUTA_KEY, "wb") as f:
    f.write(key)

cipher = Fernet(key)

def cifrar(texto: str) -> str:
    return cipher.encrypt(texto.encode()).decode()

configuracion = {
    "oracle":{
        "host": "localhost",
        "port": 1521,
        "service_name": "FREEPDB1",
        "user":"system",
        "password": cifrar("TU_CLAVE_ORACLE_AQUI")
        },
    "sftp":{
        "host": "192.168.1.50",
        "port":22,
        "remote_path": "/entradas/ventas_diarias.csv",
        "user": "sftp_readonly",
        "password": cifrar("ClaveSftpDemo123")
        },
    "api_rest":{
        "base_url": "https://fakestoreapi.com/products",
        "timeout": 15
        }
    }
with open (RUTA_JSON, "w", encoding="utf-8") as f:
    json.dump(configuracion, f, indent=4)

print("Exito: 'secret.key' y 'properties.json' cifrado generados correctamente")
        
