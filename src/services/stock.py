from db.database import get_connection
from services.auditoria import registrar as registrar_auditoria

def registrar_insumo(nombre, cantidad, minimo_stock=5, descripcion=None, usuario=None):
    """Agrega un nuevo insumo al stock. usuario: quién lo carga (auditoría)."""
    conn = get_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Insumos (nombre, cantidad, minimo_stock, descripcion)
            VALUES (?, ?, ?, ?)
        """, (nombre, cantidad, minimo_stock, descripcion))
        registrar_auditoria(
            accion="INSERT", entidad="Insumos", id_entidad=cursor.lastrowid,
            datos={"nombre": nombre, "cantidad": cantidad, "minimo_stock": minimo_stock,
                   "descripcion": descripcion},
            usuario=usuario, conn=conn)
        conn.commit()
        return True
    except Exception as e:
        print(f"Error al registrar insumo: {e}")
        return False
    finally:
        conn.close()

def listar_insumos():
    """Retorna todos los insumos."""
    conn = get_connection()
    if not conn: return []
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Insumos")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def actualizar_stock(id_insumo, nueva_cantidad, usuario=None):
    """Actualiza la cantidad de un insumo. usuario: quién la cambia (auditoría)."""
    conn = get_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()
        fila = cursor.execute("SELECT cantidad FROM Insumos WHERE id_insumo = ?",
                              (id_insumo,)).fetchone()
        if not fila:
            return False
        cursor.execute("UPDATE Insumos SET cantidad = ? WHERE id_insumo = ?", (nueva_cantidad, id_insumo))
        if fila["cantidad"] != nueva_cantidad:
            registrar_auditoria(
                accion="UPDATE", entidad="Insumos", id_entidad=id_insumo,
                datos={"cambios": {"cantidad": {"anterior": fila["cantidad"],
                                                "nuevo": nueva_cantidad}}},
                usuario=usuario, conn=conn)
        conn.commit()
        return True
    except Exception as e:
        print(f"Error al actualizar stock: {e}")
        return False
    finally:
        conn.close()

def alertas_reposicion():
    """Retorna insumos cuyo stock está por debajo del mínimo."""
    conn = get_connection()
    if not conn: return []
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Insumos WHERE cantidad <= minimo_stock")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def eliminar_insumo(id_insumo, usuario=None):
    """Elimina un insumo del stock. usuario: quién lo elimina (auditoría)."""
    conn = get_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()
        fila = cursor.execute("SELECT * FROM Insumos WHERE id_insumo = ?",
                              (id_insumo,)).fetchone()
        if not fila:
            return False
        cursor.execute("DELETE FROM Insumos WHERE id_insumo = ?", (id_insumo,))
        datos = {k: fila[k] for k in fila.keys() if k != "id_insumo"}
        registrar_auditoria(
            accion="DELETE", entidad="Insumos", id_entidad=id_insumo,
            datos=datos, usuario=usuario, conn=conn)
        conn.commit()
        return True
    except Exception as e:
        print(f"Error al eliminar insumo: {e}")
        return False
    finally:
        conn.close()
