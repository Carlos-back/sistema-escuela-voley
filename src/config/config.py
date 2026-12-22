import os
import sys
from dotenv import load_dotenv

# ── Carpetas de la aplicación ─────────────────────────────────────
# Como ejecutable (PyInstaller) los datos van a una carpeta fija del usuario,
# con permiso de escritura y sin depender de desde dónde se abra el acceso
# directo. En desarrollo siguen en <repo>/data, sea cual sea la carpeta actual.
ES_EJECUTABLE = getattr(sys, "frozen", False)

if ES_EJECUTABLE:
    APP_DIR = os.path.dirname(sys.executable)
    BASE_DIR = os.environ.get("FLAMINGO_HOME") or os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "FlamingoSys")
else:
    APP_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    BASE_DIR = APP_DIR

DATA_DIR = os.path.join(BASE_DIR, "data")

# Cargar variables de entorno: primero el .env de la carpeta de datos del
# usuario, después el que esté junto al programa. Las variables ya definidas
# en el sistema tienen prioridad.
for _env in dict.fromkeys((os.path.join(BASE_DIR, ".env"), os.path.join(APP_DIR, ".env"))):
    if os.path.exists(_env):
        load_dotenv(_env)

class Config:
    """
    Configuración centralizada de la aplicación.
    Lee variables de entorno y define rutas comunes.
    """
    # Base de Datos SQLite
    DB_NAME = os.getenv("DB_NAME", "flamingo_sys.db")
    DB_PATH = os.path.join(DATA_DIR, DB_NAME)

    # MongoDB Atlas
    MONGODB_URI = os.getenv("MONGODB_URI", "")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "flamingo_cloud")

    # Email (Smtplib)
    EMAIL_USER = os.getenv("EMAIL_USER", "")
    EMAIL_PASS = os.getenv("EMAIL_PASS", "")  # Usar App Password si es Gmail
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587

    # Asegurar que el directorio data existe
    @staticmethod
    def init_app():
        os.makedirs(DATA_DIR, exist_ok=True)

# Inicializar entorno
Config.init_app()
