"""
Flamingo Sys — Servicio de Auditoría
Registra acciones de los usuarios sobre las entidades del sistema y las
consulta para mostrar quién creó o modificó cada registro.
"""

import json
from datetime import datetime, timezone

from db.database import get_connection


def registrar(accion, entidad, id_entidad=None, datos=None, usuario=None, conn=None):
    """
    Inserta un registro en la tabla Auditoria.

    Parámetros:
        accion     : 'INSERT' | 'UPDATE' | 'DELETE'
        entidad    : nombre de la tabla/entidad afectada (ej. 'Grupos')
        id_entidad : id del registro afectado
        datos      : dict serializable con el snapshot de los datos
        usuario    : identificador del usuario que ejecuta la acción
        conn       : conexión existente. Si se provee, NO se hace commit ni
                     close (el caller maneja la transacción). Si es None, la
                     función abre su propia conexión y la cierra.

    Retorna True/False según éxito.
    """
    datos_json = json.dumps(datos, ensure_ascii=False) if datos is not None else None
    propia = conn is None

    if propia:
        conn = get_connection()
        if not conn:
            return False

    try:
        conn.execute(
            """
            INSERT INTO Auditoria (usuario, accion, entidad, id_entidad, datos)
            VALUES (?, ?, ?, ?, ?)
            """,
            (usuario, accion, entidad, id_entidad, datos_json),
        )
        if propia:
            conn.commit()
        return True
    except Exception as e:
        print(f"Error al registrar auditoría: {e}")
        return False
    finally:
        if propia:
            conn.close()


def diferencias(anterior, nuevo, campos=None):
    """
    Campos que cambiaron entre dos versiones de un registro, con el formato
    que guarda la auditoría: {campo: {"anterior": x, "nuevo": y}}.
    Vacío y None cuentan como lo mismo.
    """
    campos = campos if campos is not None else nuevo.keys()
    return {
        campo: {"anterior": anterior.get(campo), "nuevo": nuevo.get(campo)}
        for campo in campos
        if (anterior.get(campo) or None) != (nuevo.get(campo) or None)
    }


# ══════════════════════════════════════════════════════════════════
# Consulta: quién hizo cada cambio
# ══════════════════════════════════════════════════════════════════
ETIQUETAS = {
    "nombre": "Nombre", "apellido": "Apellido", "dni": "DNI",
    "fecha_nacimiento": "Fecha de nacimiento", "telefono": "Teléfono",
    "telefono_tutor": "Teléfono tutor", "direccion": "Dirección",
    "fecha_inscripcion": "Fecha de inscripción", "estado": "Estado",
    "id_grupo": "Grupo", "nombre_grupo": "Nombre", "horario": "Horario",
    "descripcion": "Descripción", "cupo_maximo": "Cupo", "periodo": "Período",
    "usuario": "Usuario (DNI)", "rol": "Rol", "email": "Email", "activo": "Activo",
    "contrasena": "Contraseña", "mes": "Mes", "monto": "Monto",
    "metodo_pago": "Método de pago", "fecha_pago": "Fecha de pago", "fecha_clase": "Fecha de clase",
    "tipo": "Tipo", "categoria": "Categoría", "fecha": "Fecha",
    "cantidad": "Cantidad", "minimo_stock": "Stock mínimo", "motivo": "Motivo",
    "detalle": "Detalle", "id_alumno": "Alumno",
}

ENTIDADES = {
    "Alumnos": "Alumno", "Grupos": "Grupo", "Inscripciones": "Inscripción",
    "Usuarios": "Usuario", "Pagos": "Pago", "Asistencias": "Asistencia",
    "Movimientos": "Movimiento de caja", "Insumos": "Insumo",
}

ACCIONES = {"INSERT": "Alta", "UPDATE": "Modificación", "DELETE": "Eliminación"}


def _fecha_local(valor):
    """La auditoría guarda la fecha en UTC (CURRENT_TIMESTAMP); se muestra en hora local."""
    if not valor:
        return ""
    try:
        utc = datetime.strptime(str(valor)[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return str(valor)
    return utc.replace(tzinfo=timezone.utc).astimezone().strftime("%d/%m/%Y %H:%M")


def _valor(campo, valor, nombres, vacio="—"):
    """Valor legible: nombre del grupo o del alumno en vez del id, Sí/No, 25000 sin '.0'."""
    if valor is None or valor == "":
        return vacio
    if campo in nombres:
        return nombres[campo].get(valor, f"#{valor}")
    if campo == "activo":
        return "Sí" if valor in (1, True, "1") else "No"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def _detalle(registro, datos, nombres):
    """Líneas legibles de lo que cambió, ej. 'Teléfono: 351111 → 351222'."""
    if not isinstance(datos, dict):
        return []
    cambios = datos.get("cambios")
    if isinstance(cambios, dict):
        lineas = []
        for campo, valores in cambios.items():
            etiqueta = ETIQUETAS.get(campo, campo)
            if campo == "contrasena":
                lineas.append("Contraseña cambiada")
                continue
            # "➜" se distingue del guion en la fuente de la app ("→" se veía como "—")
            anterior = _valor(campo, (valores or {}).get("anterior"), nombres, "(vacío)")
            nuevo = _valor(campo, (valores or {}).get("nuevo"), nombres, "(vacío)")
            lineas.append(f"{etiqueta}: {anterior}  ➜  {nuevo}")
        for extra in ("motivo", "detalle"):
            if datos.get(extra):
                lineas.append(f"{ETIQUETAS[extra]}: {datos[extra]}")
        return lineas
    # Alta o eliminación: foto de los datos principales
    return [f"{ETIQUETAS.get(campo, campo)}: {_valor(campo, valor, nombres)}"
            for campo, valor in datos.items() if campo != "cambios"]


def _titulo(registro, datos):
    """Resumen corto de la acción: 'Alta', 'Baja', 'Reactivación', 'Modificación'."""
    accion = registro["accion"]
    cambios = (datos or {}).get("cambios") if isinstance(datos, dict) else None
    if accion == "UPDATE" and isinstance(cambios, dict) and len(cambios) == 1:
        campo, valores = next(iter(cambios.items()))
        nuevo = (valores or {}).get("nuevo")
        if campo == "estado":
            if nuevo in ("inactivo", "anulada"):
                return "Baja" if registro["entidad"] != "Inscripciones" else "Anulación"
            if nuevo in ("activo", "vigente"):
                return "Reactivación"
        if campo == "activo":
            return "Reactivación" if nuevo in (1, True, "1") else "Baja"
        if campo == "contrasena":
            return "Cambio de contraseña"
    return ACCIONES.get(accion, accion)


def obtener_historial(entidad, id_entidad, relacionadas=None):
    """
    Historial de cambios de un registro, del más nuevo al más viejo.

    relacionadas: {entidad: [ids]} con otros registros que se muestran en el
    mismo historial (por ejemplo, las inscripciones de un alumno).

    Cada elemento: {fecha, usuario, usuario_nombre, accion, titulo, entidad,
    entidad_nombre, detalle: [str]}.
    """
    filtros = [(entidad, [id_entidad])]
    for otra, ids in (relacionadas or {}).items():
        if ids:
            filtros.append((otra, list(ids)))

    condiciones, params = [], []
    for nombre, ids in filtros:
        condiciones.append(f"(a.entidad = ? AND a.id_entidad IN ({','.join('?' * len(ids))}))")
        params += [nombre, *ids]

    conn = get_connection()
    if not conn:
        return []
    try:
        filas = conn.execute(f"""
            SELECT a.*, u.nombre AS u_nombre, u.apellido AS u_apellido
            FROM Auditoria a
            LEFT JOIN Usuarios u ON u.usuario = a.usuario
            WHERE {' OR '.join(condiciones)}
            ORDER BY a.fecha DESC, a.id_auditoria DESC
        """, params).fetchall()
        nombres = {
            "id_grupo": {g[0]: g[1] for g in conn.execute(
                "SELECT id_grupo, nombre_grupo FROM Grupos")},
            "id_alumno": {a[0]: f"{a[1]} {a[2]}" for a in conn.execute(
                "SELECT id_alumno, nombre, apellido FROM Alumnos")},
        }
    except Exception as e:
        print(f"Error al consultar la auditoría: {e}")
        return []
    finally:
        conn.close()

    historial = []
    for f in filas:
        try:
            datos = json.loads(f["datos"]) if f["datos"] else None
        except ValueError:
            datos = None
        historial.append({
            "fecha": _fecha_local(f["fecha"]),
            "usuario": f["usuario"],
            "usuario_nombre": nombre_usuario(f["usuario"], f["u_nombre"], f["u_apellido"]),
            "accion": f["accion"],
            "titulo": _titulo(f, datos),
            "entidad": f["entidad"],
            "entidad_nombre": ENTIDADES.get(f["entidad"], f["entidad"]),
            "detalle": _detalle(f, datos, nombres),
        })
    return historial


def nombre_usuario(usuario, nombre=None, apellido=None):
    """'Laura Medina (33444555)', o el identificador solo si no es un usuario del sistema."""
    if not usuario:
        return "Sistema"
    completo = f"{nombre or ''} {apellido or ''}".strip()
    return f"{completo} ({usuario})" if completo else str(usuario)


def obtener_autoria(entidad, id_entidad):
    """
    Quién creó el registro y quién lo modificó por última vez, según la
    auditoría: {"creado": entrada | None, "modificado": entrada | None}.
    """
    historial = obtener_historial(entidad, id_entidad)
    creado = next((h for h in reversed(historial) if h["accion"] == "INSERT"), None)
    modificado = next((h for h in historial if h["accion"] != "INSERT"), None)
    return {"creado": creado, "modificado": modificado}
