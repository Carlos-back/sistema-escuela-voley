from db.database import get_connection
from datetime import datetime, timedelta

def obtener_resumen_dashboard():
    """
    Recopila datos clave para la vista principal.
    - Alumnos activos totales
    - Recaudación semanal (últimos 7 días)
    - Asistencia promedio semanal
    """
    conn = get_connection()
    if not conn: return {}
    
    try:
        cursor = conn.cursor()
        
        # Alumnos activos
        cursor.execute("SELECT COUNT(*) FROM Alumnos WHERE estado = 'activo'")
        total_alumnos = cursor.fetchone()[0]
        
        # Recaudación semanal (basada en fecha_pago de los últimos 7 días)
        fecha_limite = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        cursor.execute("SELECT SUM(monto) FROM Pagos WHERE fecha_pago >= ?", (fecha_limite,))
        recaudacion_semanal = cursor.fetchone()[0] or 0.0
        
        # Asistencia semanal (promedio de presentes por clase en los últimos 7 días)
        cursor.execute("""
            SELECT COUNT(*) 
            FROM Asistencias 
            WHERE fecha_clase >= ? AND estado = 'presente'
        """, (fecha_limite,))
        asistencias_semanales = cursor.fetchone()[0]
        
        return {
            'total_alumnos': total_alumnos,
            'recaudacion_semanal': recaudacion_semanal,
            'asistencias_semanales': asistencias_semanales,
            'fecha_actualización': datetime.now().strftime('%d/%m/%Y %H:%M')
        }
    finally:
        conn.close()

def obtener_proximas_clases():
    """Mock de próximas clases basado en los horarios de los grupos."""
    # En una versión real, esto podría venir de un calendario de eventos.
    return [
        {'grupo': 'Infantil', 'horario': 'Lunes 18:00', 'lugar': 'Cancha 1'},
        {'grupo': 'Adultos', 'horario': 'Lunes 20:30', 'lugar': 'Cancha Principal'},
        {'grupo': 'Juvenil', 'horario': 'Martes 19:00', 'lugar': 'Cancha 2'},
    ]
def obtener_ingresos_mensuales():
    """Obtiene ingresos agrupados por mes para los últimos 6 meses."""
    conn = get_connection()
    if not conn:
        return {"labels": [], "valores": []}
    
    try:
        cursor = conn.cursor()
        # Query para agrupar por mes (YYYY-MM)
        cursor.execute("""
            SELECT strftime('%m', fecha_pago) as mes, SUM(monto) 
            FROM Pagos 
            WHERE fecha_pago >= date('now', '-6 months')
            AND estado = 'pagado'
            GROUP BY mes
            ORDER BY fecha_pago ASC
        """)
        rows = cursor.fetchall()
        
        meses_nombres = {
            "01": "Ene", "02": "Feb", "03": "Mar", "04": "Abr", "05": "May", "06": "Jun",
            "07": "Jul", "08": "Ago", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dic"
        }
        
        labels = [meses_nombres.get(r[0], r[0]) for r in rows]
        valores = [r[1] for r in rows]
        
        # Si no hay datos, devolver algo coherente para el gráfico
        if not labels:
            labels = ["Sin datos"]
            valores = [0]
            
        return {"labels": labels, "valores": valores}
    finally:
        conn.close()


def obtener_actividad_reciente(incluir_pagos=True, limite=5):
    """
    Últimos movimientos reales para el panel "Actividad reciente":
    inscripciones, bajas de inscripción y (solo si incluir_pagos) pagos.
    Retorna [{"fecha": "dd/mm", "texto": ..., "tipo": "alumno"|"alerta"|"pago"}],
    del más nuevo al más viejo.
    """
    conn = get_connection()
    if not conn:
        return []
    consultas = [
        ("""SELECT i.fecha_inscripcion, 'alumno',
                   'Inscripción: ' || a.nombre || ' ' || a.apellido || ' — ' || g.nombre_grupo
            FROM Inscripciones i
            JOIN Alumnos a ON a.id_alumno = i.id_alumno
            JOIN Grupos g ON g.id_grupo = i.id_grupo"""),
        ("""SELECT i.fecha_anulacion, 'alerta',
                   'Baja de inscripción: ' || a.nombre || ' ' || a.apellido
            FROM Inscripciones i
            JOIN Alumnos a ON a.id_alumno = i.id_alumno
            WHERE i.estado = 'anulada' AND i.fecha_anulacion IS NOT NULL"""),
    ]
    if incluir_pagos:
        consultas.append(
            """SELECT p.fecha_pago, 'pago',
                      'Pago recibido: ' || a.nombre || ' ' || a.apellido
               FROM Pagos p JOIN Alumnos a ON a.id_alumno = p.id_alumno
               WHERE p.estado = 'pagado' AND p.fecha_pago IS NOT NULL""")
    # Hasta 2 de cada tipo, así los pagos (los más frecuentes) no tapan al resto.
    por_tipo = 2 if len(consultas) > 2 else limite
    try:
        filas = []
        for consulta in consultas:
            filas += conn.execute(f"{consulta} ORDER BY 1 DESC LIMIT ?", (por_tipo,)).fetchall()
        filas = sorted(filas, key=lambda f: f[0] or "", reverse=True)[:limite]
        actividad = []
        for fecha, tipo, texto in filas:
            try:
                corta = datetime.strptime(fecha[:10], "%Y-%m-%d").strftime("%d/%m")
            except (TypeError, ValueError):
                corta = ""
            actividad.append({"fecha": corta, "texto": texto, "tipo": tipo})
        return actividad
    except Exception as e:
        print(f"Error al obtener la actividad reciente: {e}")
        return []
    finally:
        conn.close()
