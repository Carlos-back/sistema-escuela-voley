"""
Flamingo Sys — Preparación de la base de datos

  python src/setup_db.py        crea la base y el usuario administrador por defecto
  python src/setup_db.py demo   crea data/flamingo_demo.db con datos ficticios
                                (alumnos, grupos, inscripciones, pagos y asistencias)

La demostración también se abre directo con:  python src/main.py --demo
Usa su propia base local y su propia base en la nube (flamingo_demo), así que
los datos reales no se tocan. Usuarios: admin / admin123 y profesor / profe123.
"""

import os
import random
import sys
from datetime import date, timedelta

# Agregar src al path
sys.path.insert(0, os.path.join(os.getcwd(), 'src'))

DB_DEMO = "flamingo_demo.db"
if "demo" in sys.argv[1:]:   # antes de importar la configuración
    os.environ["DB_NAME"] = DB_DEMO
    os.environ["MONGO_DB_NAME"] = "flamingo_demo"

from config.config import Config
from db.database import init_db, get_connection
from services.usuarios import crear_usuario


def setup():
    print("Inicializando base de datos...")
    init_db()
    
    print("Creando usuario administrador por defecto...")
    # usuario: admin, contrasena: admin123, rol: administrador
    exito = crear_usuario(
        usuario="admin", 
        contrasena="admin123", 
        rol="administrador",
        nombre="Administrador",
        apellido="Sistema",
        email="admin@flamingo.com"
    )
    
    if exito:
        print("Usuario 'admin' creado con éxito (pass: admin123).")
    else:
        print("El usuario administrador ya existe o hubo un error.")


GRUPOS = [  # nombre, horario, descripción, cupo, edad mínima, edad máxima, alumnos
    ("Infantil", "Lunes y Miércoles 18:00 a 19:00", "De 6 a 12 años", 16, 6, 12, 12),
    ("Juvenil", "Martes y Jueves 19:00 a 20:30", "De 13 a 17 años", 16, 13, 17, 15),
    ("Adultos", "Lunes y Viernes 20:30 a 22:00", "Más de 18 años", 20, 18, 45, 14),
    ("Avanzadas", "Martes, Jueves y Sábado 20:30 a 22:00", "Plantel competitivo", 14, 16, 30, 10),
]
NOMBRES = ("Sofía Martina Camila Lucía Julieta Agustina Micaela Florencia Abril Delfina "
           "Milagros Candela Victoria Renata Bianca Malena Catalina Emilia Lucas Mateo "
           "Joaquín Tomás Nicolás Franco Santiago Benjamín").split()
APELLIDOS = ("González Rodríguez Gómez Fernández López Díaz Martínez Pérez Romero Sosa "
             "Álvarez Torres Ruiz Ramírez Flores Acosta Benítez Medina Herrera Aguirre "
             "Molina Castro Ortiz Silva Juárez").split()
CALLES = ("San Martín", "Belgrano", "Rivadavia", "Mitre", "Sarmiento", "Moreno")
CUOTA = 25000


def cargar_demo():
    random.seed(7)   # siempre los mismos nombres
    hoy = date.today()
    if os.path.basename(Config.DB_PATH) != DB_DEMO:
        print("Por seguridad, los datos de ejemplo solo se cargan en "
              f"{DB_DEMO}. No se modificó nada.")
        return
    for sufijo in ("", "-wal", "-shm"):
        if os.path.exists(Config.DB_PATH + sufijo):
            os.remove(Config.DB_PATH + sufijo)
    init_db()

    crear_usuario("admin", "admin123", "administrador", "Laura", "Medina", "admin@example.com")
    crear_usuario("profesor", "profe123", "profesor", "Martín", "García", "profesor@example.com")

    conn = get_connection()
    ejecutar = conn.execute
    ejecutar("DELETE FROM Grupos")           # los tres grupos por defecto
    ejecutar("DELETE FROM SyncLog WHERE tabla_afectada = 'Grupos'")

    combinaciones = [(n, a) for n in NOMBRES for a in APELLIDOS]
    personas = random.sample(combinaciones, sum(g[6] for g in GRUPOS))
    personas[0], personas[12] = ("Valentina", "Ruiz"), ("Lucas", "Pérez")
    dnis = set()
    indice = 0
    for nombre_grupo, horario, descripcion, cupo, edad_min, edad_max, cantidad in GRUPOS:
        id_grupo = ejecutar(
            "INSERT INTO Grupos (nombre_grupo, horario, descripcion, cupo_maximo) "
            "VALUES (?, ?, ?, ?)", (nombre_grupo, horario, descripcion, cupo)).lastrowid
        for posicion in range(cantidad):
            nombre, apellido = personas[indice]
            indice += 1
            edad = random.randint(edad_min, edad_max)
            nacimiento = date(hoy.year - edad - 1, random.randint(1, 12), random.randint(1, 28))
            base_dni = 24_000_000 + (nacimiento.year - 1975) * 900_000
            dni = base_dni + random.randint(0, 800_000)
            while dni in dnis:
                dni += 1
            dnis.add(dni)
            alta = date(hoy.year, 3, 1) + timedelta(random.randint(0, 45))
            alta = min(alta, hoy)
            de_baja = posicion == cantidad - 1 and nombre_grupo != "Avanzadas"
            celular = f"11 {random.randint(4000, 6999)}-{random.randint(1000, 9999)}"
            tutor = f"11 {random.randint(4000, 6999)}-{random.randint(1000, 9999)}"
            id_alumno = ejecutar(
                "INSERT INTO Alumnos (nombre, apellido, dni, fecha_nacimiento, telefono, "
                "telefono_tutor, direccion, fecha_inscripcion, estado, id_grupo) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (nombre, apellido, str(dni), nacimiento.isoformat(),
                 celular if edad >= 13 else None, tutor if edad < 18 else None,
                 f"{random.choice(CALLES)} {random.randint(100, 2500)}",
                 alta.isoformat(), "inactivo" if de_baja else "activo", id_grupo)).lastrowid

            motivo = random.choice(("Cambio de horario", "Motivos económicos", "Mudanza"))
            ejecutar(
                "INSERT INTO Inscripciones (id_alumno, id_grupo, periodo, fecha_inscripcion, "
                "estado, fecha_anulacion, motivo_anulacion, usuario) VALUES (?,?,?,?,?,?,?,?)",
                (id_alumno, id_grupo, hoy.year, alta.isoformat(),
                 "anulada" if de_baja else "vigente",
                 (hoy - timedelta(days=20)).isoformat() if de_baja else None,
                 motivo if de_baja else None, "admin"))
            if de_baja:
                continue

            # Cuotas de los últimos 6 meses (algunos deben la actual)
            for atras in range(5, -1, -1):
                anio, mes = divmod(hoy.year * 12 + hoy.month - 1 - atras, 12)
                mes += 1
                periodo = date(anio, mes, 1)
                if periodo < alta.replace(day=1):
                    continue
                fecha = min(periodo + timedelta(random.randint(0, 9)), hoy)
                if atras == 0 and posicion % 4 == 0:
                    fecha = hoy - timedelta(random.randint(0, min(6, hoy.day - 1)))
                debe = (atras == 0 and posicion % 5 == 3) or (atras > 0 and random.random() < 0.08)
                ejecutar(
                    "INSERT INTO Pagos (id_alumno, mes, monto, fecha_pago, metodo_pago, estado) "
                    "VALUES (?,?,?,?,?,?)",
                    (id_alumno, periodo.strftime("%Y-%m"), CUOTA,
                     None if debe else fecha.isoformat(),
                     None if debe else random.choice(("efectivo", "transferencia")),
                     "adeuda" if debe else "pagado"))

            # Asistencia de los últimos 7 días
            for dias in (1, 3):
                ejecutar(
                    "INSERT INTO Asistencias (id_alumno, fecha_clase, estado) VALUES (?,?,?)",
                    (id_alumno, (hoy - timedelta(dias)).isoformat(),
                     "presente" if random.random() < 0.85 else "ausente"))
    conn.commit()
    conn.close()
    print(f"Base de demostración creada en {Config.DB_PATH}: {indice} alumnos.")


if __name__ == "__main__":
    if "demo" in sys.argv[1:]:
        cargar_demo()
    else:
        setup()
