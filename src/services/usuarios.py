from db.database import get_connection
from services.auth import hash_password
from services.auditoria import registrar as registrar_auditoria, diferencias

# Datos que se guardan en la auditoría (nunca la contraseña ni su hash)
_CAMPOS_AUDITADOS = ("usuario", "rol", "nombre", "apellido", "email")


def crear_usuario(usuario, contrasena, rol, nombre=None, apellido=None, email=None,
                  usuario_actual=None):
    """
    Crea un nuevo usuario en la base de datos.
    usuario_actual: quién lo crea (para la auditoría); None = el sistema.
    """
    conn = get_connection()
    if not conn: return False

    try:
        hashed = hash_password(contrasena)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Usuarios (usuario, contrasena, rol, nombre, apellido, email) VALUES (?, ?, ?, ?, ?, ?)",
            (usuario, hashed, rol, nombre, apellido, email)
        )
        id_usuario = cursor.lastrowid
        registrar_auditoria(
            accion="INSERT", entidad="Usuarios", id_entidad=id_usuario,
            datos={"usuario": usuario, "rol": rol, "nombre": nombre,
                   "apellido": apellido, "email": email},
            usuario=usuario_actual, conn=conn,
        )
        conn.commit()
        return id_usuario
    except Exception as e:
        print(f"Error al crear usuario: {e}")
        return None
    finally:
        conn.close()

def listar_usuarios():
    """Retorna una lista de todos los usuarios (sin incluir contraseñas)."""
    conn = get_connection()
    if not conn: return []

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT *, usuario AS dni FROM Usuarios")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def editar_usuario(id_usuario, usuario=None, rol=None, contrasena=None, nombre=None, apellido=None, email=None,
                   usuario_actual=None):
    """
    Actualiza datos de un usuario.
    usuario_actual: quién hace el cambio (para la auditoría).
    """
    conn = get_connection()
    if not conn: return False

    nuevos = {campo: valor for campo, valor in
              (("usuario", usuario), ("rol", rol), ("nombre", nombre),
               ("apellido", apellido), ("email", email)) if valor is not None}
    if not nuevos and contrasena is None:
        conn.close()
        return False

    try:
        cursor = conn.cursor()
        actual = cursor.execute(
            f"SELECT {', '.join(_CAMPOS_AUDITADOS)} FROM Usuarios WHERE id_usuario = ?",
            (id_usuario,)).fetchone()
        if not actual:
            return False

        updates = [f"{campo} = ?" for campo in nuevos]
        params = list(nuevos.values())
        if contrasena is not None:
            updates.append("contrasena = ?")
            params.append(hash_password(contrasena))
        params.append(id_usuario)

        cursor.execute(f"UPDATE Usuarios SET {', '.join(updates)} WHERE id_usuario = ?", params)
        if cursor.rowcount <= 0:
            return False

        cambios = diferencias(dict(actual), nuevos)
        if contrasena is not None:
            cambios["contrasena"] = {"anterior": None, "nuevo": "(cambiada)"}
        if cambios:
            registrar_auditoria(
                accion="UPDATE", entidad="Usuarios", id_entidad=id_usuario,
                datos={"cambios": cambios}, usuario=usuario_actual, conn=conn,
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"Error al editar usuario: {e}")
        return False
    finally:
        conn.close()

def baja_logica_usuario(id_usuario, activo=0, usuario_actual=None):
    """Realiza una baja lógica del usuario (o lo reactiva con activo=1)."""
    conn = get_connection()
    if not conn: return False

    try:
        cursor = conn.cursor()
        fila = cursor.execute("SELECT activo FROM Usuarios WHERE id_usuario = ?",
                              (id_usuario,)).fetchone()
        if not fila:
            return False
        cursor.execute("UPDATE Usuarios SET activo = ? WHERE id_usuario = ?", (activo, id_usuario))
        if fila["activo"] != activo:
            registrar_auditoria(
                accion="UPDATE", entidad="Usuarios", id_entidad=id_usuario,
                datos={"cambios": {"activo": {"anterior": fila["activo"], "nuevo": activo}}},
                usuario=usuario_actual, conn=conn,
            )
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error en baja lógica de usuario: {e}")
        return False
    finally:
        conn.close()
