"""
Flamingo Sys — Gestión Integral Voley
main.py — Punto de entrada de la aplicación

Maneja la ventana principal y la navegación entre pantallas
mediante ocultamiento/mostrado de frames (sin destruir ventanas).
"""

import customtkinter as ctk
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Modo demostración:  python src/main.py --demo
# Usa una base local y una base en la nube propias, con datos de ejemplo.
MODO_DEMO = "--demo" in sys.argv
if MODO_DEMO:
    os.environ["DB_NAME"] = "flamingo_demo.db"
    os.environ["MONGO_DB_NAME"] = "flamingo_demo"

# ── Design system centralizado ────────────────────────────────────
from theme import COLORS

# ── Vistas ────────────────────────────────────────────────────────
from views.login import LoginView
from views.recuperar import RecuperarView
from views.dashboard import DashboardView
from views.usuarios_listado import UsuariosListadoView
from views.usuarios_form import UsuariosFormView
from views.grupos_listado import GruposListadoView
from views.grupos_form import GruposFormView
from views.grupos_detalle import GruposDetalleView
from views.alumnos_listado import AlumnosListadoView
from views.alumnos_form import AlumnosFormView
from views.alumnos_detalle import AlumnosDetalleView
from views.perfil import PerfilView
from views.inscripciones_listado import InscripcionesListadoView
from views.inscripciones_form import InscripcionesFormView
from views.informe_ocupacion import InformeOcupacionView
from components.sidebar import Sidebar
from CTkMessagebox import CTkMessagebox
import services.auth as auth_service
import services.usuarios as user_service
import services.grupos as grupos_service
import services.alumnos as alumnos_service
import services.inscripciones as inscripciones_service
from db.database import init_db
from config.config import Config
from config.permisos import puede_ver


# Inicializar base de datos y migraciones
if MODO_DEMO and not os.path.exists(Config.DB_PATH):
    from setup_db import cargar_demo
    cargar_demo()   # primera vez: crea los datos de ejemplo
init_db()


def _preparar_primer_arranque():
    """
    Base recién creada (por ejemplo, la primera vez que se abre el ejecutable
    en una PC): si hay nube configurada se bajan de ahí usuarios, grupos y
    alumnos; si no hay nada, se crea el administrador por defecto.
    """
    from db.database import get_connection
    conn = get_connection()
    try:
        if conn.execute("SELECT COUNT(*) FROM Usuarios").fetchone()[0]:
            return   # no es el primer arranque
        hay_nube = bool(Config.MONGODB_URI)
        if hay_nube and not conn.execute("SELECT COUNT(*) FROM Alumnos").fetchone()[0]:
            # Los grupos por defecto de init_db saldrían como cambios más
            # nuevos que los de la nube y pisarían sus horarios: se descartan
            # antes de bajar. Si la nube no trae grupos, init_db los repone.
            conn.execute("DELETE FROM SyncLog WHERE tabla_afectada = 'Grupos' AND sincronizado = 0")
            conn.execute("DELETE FROM Grupos")
            conn.commit()
    finally:
        conn.close()

    if hay_nube:
        from db.sync import sincronizar
        print("Primer arranque: descargando datos de la nube...")
        resultado = sincronizar(automatica=True)
        print(f"  descargados: {resultado.get('registros_descargados', 0)}"
              + (f"  ({resultado['error']})" if resultado.get("error") else ""))
    init_db()

    conn = get_connection()
    try:
        sin_usuarios = not conn.execute("SELECT COUNT(*) FROM Usuarios").fetchone()[0]
    finally:
        conn.close()
    if sin_usuarios:
        user_service.crear_usuario("admin", "admin123", "administrador",
                                   "Administrador", "Sistema")
        print("Primer arranque: se creó el usuario admin (clave admin123).")


if not MODO_DEMO:
    _preparar_primer_arranque()

# Vistas que se muestran dentro del área de contenido (post-login)
VISTAS_PRINCIPALES = [
    "dashboard", "usuarios_listado", "usuarios_form",
    "grupos_listado", "grupos_form", "grupos_detalle",
    "alumnos_listado", "alumnos_form", "alumnos_detalle",
    "inscripciones_listado", "inscripciones_form", "informe_ocupacion",
    "perfil",
]
# Vistas que se recargan desde la BD cada vez que se abren desde el menú
VISTAS_CON_REFRESCO = ["grupos_listado", "alumnos_listado",
                       "inscripciones_listado", "informe_ocupacion"]

class VistasBajoDemanda(dict):
    """
    Diccionario de vistas que crea cada pantalla recién cuando se la pide.

    Armar todas las pantallas al iniciar sesión (listados con todas sus filas,
    formularios, informe) bloqueaba la ventana varios segundos con la pantalla
    de login a medio ocultar. `fabricas` guarda cómo crear cada una;
    `nombre in vistas` solo es verdadero para las ya creadas.
    """

    def __init__(self, contenedor_principal):
        super().__init__()
        self.fabricas = {}
        self._contenedor = contenedor_principal

    def existe(self, nombre):
        return nombre in self or nombre in self.fabricas

    def __missing__(self, nombre):
        if nombre not in self.fabricas:
            raise KeyError(nombre)
        vista = self.fabricas[nombre]()
        self[nombre] = vista
        if vista.master is self._contenedor:
            vista.grid(row=0, column=0, sticky="nsew")
            vista.grid_remove()
        return vista


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class FlamingoApp(ctk.CTk):
    """
    Ventana principal de Flamingo Sys.
    Controla el ciclo de vida de las vistas y el estado de sesión.
    """

    def __init__(self):
        super().__init__()

        self.title("Flamingo Sys — Gestión Integral Voley")
        self.geometry("1200x720")
        self.minsize(900, 600)
        self.configure(fg_color=COLORS["bg"])
        self._center_window(1200, 720)
        # Recursos: junto al código, o dentro del ejecutable (sys._MEIPASS)
        recursos = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icono = os.path.join(recursos, "assets", "images", "flamingo.ico")
        if os.path.exists(icono):
            self.iconbitmap(icono)

        # Estado de sesión
        # TODO: conectar con backend — autenticación real
        self.current_user = None

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.content_frame = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self.content_frame.grid(row=0, column=1, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        self.sidebar = None
        self.views = VistasBajoDemanda(self.content_frame)
        self._init_auth_views()
        self.show_view("login")

    # ──────────────────────────────────────────────────────────────
    # Inicialización de vistas
    # ──────────────────────────────────────────────────────────────
    def _init_auth_views(self):
        """Crea las vistas de login/recuperar (sin sidebar)."""
        self.views["login"] = LoginView(
            self,
            on_login=self._handle_login,
            on_recuperar=lambda: self.show_view("recuperar"),
        )
        self.views["recuperar"] = RecuperarView(
            self,
            on_back=lambda: self.show_view("login"),
        )

    def _init_main_views(self):
        """Crea las vistas principales (post-login) y el sidebar."""
        if self.sidebar is not None:
            return

        self.sidebar = Sidebar(
            self,
            user=self.current_user,
            on_navigate=self.show_view,
            width=210,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        fabricas = {}

        fabricas["dashboard"] = lambda: DashboardView(
            self.content_frame, user=self.current_user,
            on_navigate=self._navegar_desde_dashboard,
        )
        fabricas["usuarios_listado"] = lambda: UsuariosListadoView(
            self.content_frame,
            on_nuevo=self._handle_nuevo_usuario,
            on_editar=self._handle_editar_usuario,
            usuario=(self.current_user or {}).get("usuario"),
        )
        fabricas["usuarios_form"] = lambda: UsuariosFormView(
            self.content_frame,
            on_cancelar=lambda: self.show_view("usuarios_listado"),
            on_registrar=self._handle_registrar_usuario,
        )
        rol_actual = (self.current_user or {}).get("rol", "")
        fabricas["grupos_listado"] = lambda: GruposListadoView(
            self.content_frame,
            rol=rol_actual,
            on_nuevo=self._handle_nuevo_grupo,
            on_editar=self._handle_editar_grupo,
            on_desactivar=self._handle_desactivar_grupo,
            on_reactivar=self._handle_reactivar_grupo,
            on_ver=self._handle_ver_grupo,
        )
        fabricas["grupos_form"] = lambda: GruposFormView(
            self.content_frame,
            on_cancelar=lambda: self.show_view("grupos_listado"),
            on_registrar=self._handle_registrar_grupo,
        )
        fabricas["grupos_detalle"] = lambda: GruposDetalleView(
            self.content_frame,
            rol=rol_actual,
            on_volver=lambda: self.show_view("grupos_listado"),
            on_editar=self._handle_editar_grupo,
            on_desactivar=self._handle_desactivar_grupo,
            on_reactivar=self._handle_reactivar_grupo,
        )
        fabricas["alumnos_listado"] = lambda: AlumnosListadoView(
            self.content_frame,
            rol=rol_actual,
            on_nuevo=self._handle_nuevo_alumno,
            on_editar=self._handle_editar_alumno,
            on_desactivar=self._handle_desactivar_alumno,
            on_reactivar=self._handle_reactivar_alumno,
            on_ver=self._handle_ver_alumno,
        )
        fabricas["alumnos_form"] = lambda: AlumnosFormView(
            self.content_frame,
            on_cancelar=lambda: self.show_view("alumnos_listado"),
            on_registrar=self._handle_registrar_alumno,
        )
        fabricas["alumnos_detalle"] = lambda: AlumnosDetalleView(
            self.content_frame,
            rol=rol_actual,
            on_volver=lambda: self.show_view("alumnos_listado"),
            on_editar=self._handle_editar_alumno,
            on_desactivar=self._handle_desactivar_alumno,
            on_reactivar=self._handle_reactivar_alumno,
        )
        usuario_actual = (self.current_user or {}).get("usuario")
        fabricas["inscripciones_listado"] = lambda: InscripcionesListadoView(
            self.content_frame,
            rol=rol_actual,
            usuario=usuario_actual,
            on_nueva=self._handle_nueva_inscripcion,
        )
        fabricas["inscripciones_form"] = lambda: InscripcionesFormView(
            self.content_frame,
            on_cancelar=lambda: self.show_view("inscripciones_listado"),
            on_registrar=self._handle_registrar_inscripcion,
        )
        fabricas["informe_ocupacion"] = lambda: InformeOcupacionView(
            self.content_frame, usuario=usuario_actual,
        )
        fabricas["perfil"] = lambda: PerfilView(
            self.content_frame,
            user=self.current_user,
            on_guardado=self._handle_perfil_guardado,
        )

        # Cada vista se crea la primera vez que se abre (ver VistasBajoDemanda).
        self.views.fabricas.update(fabricas)

    # ──────────────────────────────────────────────────────────────
    # Navegación
    # ──────────────────────────────────────────────────────────────
    def _navegar_desde_dashboard(self, destino: str):
        """Accesos rápidos del dashboard: las altas pasan por su handler."""
        if destino == "alumnos_form":
            self._handle_nuevo_alumno()
        elif destino == "inscripciones_form":
            self._handle_nueva_inscripcion()
        else:
            self.show_view(destino)

    def show_view(self, view_name: str):
        """Muestra la vista indicada y oculta las demás."""
        if view_name not in ["login", "recuperar"]:
            rol = (self.current_user or {}).get("rol", "")
            if not puede_ver(rol, view_name):
                CTkMessagebox(title="Acceso restringido",
                              message="Tu rol no tiene permiso para abrir esta sección.",
                              icon="warning", option_1="OK")
                return
            if not self.views.existe(view_name):
                # Ítem del menú cuya pantalla todavía no existe (p. ej. Pagos):
                # se avisa en lugar de dejar el área de contenido vacía.
                CTkMessagebox(title="Próximamente",
                              message="Esta sección todavía está en desarrollo.",
                              icon="info", option_1="OK")
                return
        for name in ["login", "recuperar"]:
            if name in self.views:
                self.views[name].place_forget()

        for name in VISTAS_PRINCIPALES:
            if name in self.views:
                self.views[name].grid_remove()

        if view_name in ["login", "recuperar"]:
            if self.sidebar:
                self.sidebar.grid_remove()
            self.content_frame.grid_remove()
            self.views[view_name].place(relx=0, rely=0, relwidth=1, relheight=1)
        else:
            self.content_frame.grid(row=0, column=1, sticky="nsew")
            if self.sidebar:
                self.sidebar.grid(row=0, column=0, sticky="nsew")
                self.sidebar.set_active(view_name)
            # Recién creada ya viene con datos frescos; si ya existía, se recarga.
            recien_creada = view_name not in self.views
            vista = self.views[view_name]
            if view_name in VISTAS_CON_REFRESCO and not recien_creada:
                vista.refrescar()
            vista.grid(row=0, column=0, sticky="nsew")
            if self.sidebar:
                self.sidebar.refrescar_estado_sync()

    # ──────────────────────────────────────────────────────────────
    # Handlers
    # ──────────────────────────────────────────────────────────────
    def _handle_login(self, user_data: dict):
        """
        Callback ejecutado cuando el login es exitoso.
        TODO: conectar con backend — validar credenciales contra BD
        """
        self.current_user = user_data
        self._init_main_views()
        self.show_view("dashboard")

    def _handle_nuevo_usuario(self):
        self.views["usuarios_form"].limpiar()
        self.show_view("usuarios_form")

    def _handle_editar_usuario(self, usuario: dict):
        self.views["usuarios_form"].cargar_usuario(usuario)
        self.show_view("usuarios_form")

    def _handle_registrar_usuario(self, datos: dict):
        """Maneja la creación o edición de un usuario en la BD."""
        usuario_actual = (self.current_user or {}).get("usuario")
        if self.views["usuarios_form"]._modo_edicion:
            # Edición
            id_u = datos.get("id_usuario")
            exito = user_service.editar_usuario(
                id_usuario=id_u,
                usuario=datos["dni"],
                nombre=datos["nombre"],
                apellido=datos["apellido"],
                email=datos["email"],
                rol=datos["rol"].lower(),
                contrasena=datos["password"],
                usuario_actual=usuario_actual,
            )
        else:
            # Nuevo
            id_u = user_service.crear_usuario(
                usuario=datos["dni"],
                nombre=datos["nombre"],
                apellido=datos["apellido"],
                email=datos["email"],
                contrasena=datos["password"] or "123456",
                rol=datos["rol"].lower(),
                usuario_actual=usuario_actual,
            )
            exito = bool(id_u)

        if exito and datos.get("preguntas"):
            auth_service.guardar_preguntas_seguridad(id_u, datos["preguntas"])
        
        if exito:
            if "usuarios_listado" in self.views:
                self.views["usuarios_listado"].cargar_datos()
                self.views["usuarios_listado"]._render_rows(self.views["usuarios_listado"]._usuarios)
            self.show_view("usuarios_listado")
        else:
            CTkMessagebox(title="Error", message="No se pudo procesar la solicitud.", icon="cancel")

    def _handle_nuevo_grupo(self):
        self.views["grupos_form"].limpiar()
        self.show_view("grupos_form")

    def _handle_editar_grupo(self, grupo: dict):
        self.views["grupos_form"].cargar_grupo(grupo)
        self.show_view("grupos_form")

    def _handle_ver_grupo(self, grupo: dict):
        """Abre el detalle de un grupo (HU05) con el conteo de alumnos activos."""
        detalle = grupos_service.obtener_detalle_grupo(grupo["id_grupo"])
        if not detalle:
            CTkMessagebox(title="Error", message="No se encontró el grupo.",
                          icon="cancel", option_1="OK")
            return
        self.views["grupos_detalle"].cargar(detalle)
        self.show_view("grupos_detalle")

    def _handle_registrar_grupo(self, datos: dict):
        """Crea (HU01) o modifica (HU02) un grupo y registra la auditoría."""
        usuario_actual = (self.current_user or {}).get("usuario")

        if self.views["grupos_form"]._modo_edicion:
            exito, mensaje = grupos_service.editar_grupo(
                id_grupo=datos["id_grupo"],
                nombre=datos["nombre"],
                horario=datos["horario"],
                descripcion=datos["descripcion"],
                usuario=usuario_actual,
                cupo_maximo=datos["cupo_maximo"],
            )
            titulo_ok = "Grupo actualizado"
        else:
            exito, mensaje = grupos_service.crear_grupo(
                nombre=datos["nombre"],
                horario=datos["horario"],
                descripcion=datos["descripcion"],
                usuario=usuario_actual,
                cupo_maximo=datos["cupo_maximo"],
            )
            titulo_ok = "Grupo creado"

        if exito:
            if "grupos_listado" in self.views:
                self.views["grupos_listado"].refrescar()
            self.show_view("grupos_listado")
            CTkMessagebox(title=titulo_ok, message=mensaje,
                          icon="check", option_1="OK")
        else:
            # Mostramos el error en el formulario (ej. "El nombre del grupo ya existe")
            self.views["grupos_form"].mostrar_error(mensaje)

    def _handle_desactivar_grupo(self, grupo: dict):
        """Baja lógica de un grupo (HU03)."""
        usuario_actual = (self.current_user or {}).get("usuario")
        exito, mensaje = grupos_service.desactivar_grupo(
            id_grupo=grupo["id_grupo"], usuario=usuario_actual)
        self._mostrar_resultado_grupo(exito, mensaje)

    def _handle_reactivar_grupo(self, grupo: dict):
        """Reactivación de un grupo inactivo (HU03)."""
        usuario_actual = (self.current_user or {}).get("usuario")
        exito, mensaje = grupos_service.reactivar_grupo(
            id_grupo=grupo["id_grupo"], usuario=usuario_actual)
        self._mostrar_resultado_grupo(exito, mensaje)

    def _mostrar_resultado_grupo(self, exito: bool, mensaje: str):
        """Refresca el listado, vuelve a él y muestra el resultado de la operación."""
        if "grupos_listado" in self.views:
            self.views["grupos_listado"].refrescar()
        self.show_view("grupos_listado")
        CTkMessagebox(
            title="Listo" if exito else "Atención",
            message=mensaje,
            icon="check" if exito else "warning",
            option_1="OK",
        )

    def _handle_nuevo_alumno(self):
        """Abre el formulario de alta de alumno con los grupos activos cargados."""
        grupos = alumnos_service.obtener_grupos()
        self.views["alumnos_form"].limpiar()
        self.views["alumnos_form"].set_grupos(grupos)
        self.show_view("alumnos_form")

    def _handle_ver_alumno(self, alumno: dict):
        """Abre el detalle de un alumno con los datos frescos de la BD."""
        actual = alumnos_service.obtener_alumno(alumno["id_alumno"])
        if not actual:
            CTkMessagebox(title="Error", message="No se encontró el alumno.",
                          icon="cancel", option_1="OK")
            return
        self.views["alumnos_detalle"].cargar(actual)
        self.show_view("alumnos_detalle")

    def _handle_editar_alumno(self, alumno: dict):
        """Abre el formulario con los datos del alumno precargados (HU02)."""
        actual = alumnos_service.obtener_alumno(alumno["id_alumno"])
        if not actual:
            CTkMessagebox(title="Error", message="No se encontró el alumno.",
                          icon="cancel", option_1="OK")
            return
        # El grupo actual se incluye aunque esté inactivo, para no reasignarlo.
        grupos = alumnos_service.obtener_grupos(incluir=actual["id_grupo"])
        self.views["alumnos_form"].cargar_alumno(actual, grupos)
        self.show_view("alumnos_form")

    def _handle_registrar_alumno(self, datos: dict):
        """Da de alta (HU01) o guarda los cambios de un alumno (HU02)."""
        usuario_actual = (self.current_user or {}).get("usuario")
        id_alumno = datos.pop("id_alumno", None)

        if id_alumno is not None:
            exito, mensaje = alumnos_service.editar_alumno(
                id_alumno, datos, usuario=usuario_actual)
            titulo = "Alumno actualizado"
        else:
            datos["usuario"] = usuario_actual
            exito, mensaje = alumnos_service.registrar_alumno(datos)
            titulo = "Alumno registrado"

        if exito:
            if "alumnos_listado" in self.views:
                self.views["alumnos_listado"].refrescar()
            self.show_view("alumnos_listado")
            CTkMessagebox(title=titulo, message=mensaje,
                          icon="check", option_1="OK")
        else:
            self.views["alumnos_form"].mostrar_error(mensaje)

    def _handle_desactivar_alumno(self, alumno: dict):
        """Baja lógica de un alumno (HU04)."""
        usuario_actual = (self.current_user or {}).get("usuario")
        exito, mensaje = alumnos_service.baja_logica_alumno(
            id_alumno=alumno["id_alumno"], nuevo_estado="inactivo",
            usuario=usuario_actual)
        self._mostrar_resultado_alumno(exito, mensaje, alumno["id_alumno"])

    def _handle_reactivar_alumno(self, alumno: dict):
        """Reactivación de un alumno inactivo (HU04)."""
        usuario_actual = (self.current_user or {}).get("usuario")
        exito, mensaje = alumnos_service.baja_logica_alumno(
            id_alumno=alumno["id_alumno"], nuevo_estado="activo",
            usuario=usuario_actual)
        self._mostrar_resultado_alumno(exito, mensaje, alumno["id_alumno"])

    def _mostrar_resultado_alumno(self, exito: bool, mensaje: str, id_alumno=None):
        """
        Refresca el listado de alumnos (y el detalle, si muestra a ese alumno)
        y notifica el resultado de la acción.
        """
        if exito and "alumnos_listado" in self.views:
            self.views["alumnos_listado"].refrescar()
        detalle = self.views.get("alumnos_detalle")
        if exito and detalle and id_alumno is not None and detalle.id_actual == id_alumno:
            actualizado = alumnos_service.obtener_alumno(id_alumno)
            if actualizado:
                detalle.cargar(actualizado)
        CTkMessagebox(
            title="Listo" if exito else "Atención",
            message=mensaje,
            icon="check" if exito else "warning",
            option_1="OK",
        )

    # ── Inscripciones (Sprint 5) ──────────────────────────────
    def _handle_nueva_inscripcion(self):
        """Abre el formulario de inscripción con alumnos y cupos actualizados (HU01)."""
        self.views["inscripciones_form"].limpiar()
        self.show_view("inscripciones_form")

    def _handle_registrar_inscripcion(self, datos: dict):
        """Registra la inscripción (HU01); si el servicio la rechaza, muestra el motivo."""
        usuario_actual = (self.current_user or {}).get("usuario")
        exito, mensaje = inscripciones_service.registrar_inscripcion(
            datos["id_alumno"], datos["id_grupo"], datos["periodo"], usuario=usuario_actual)
        if exito:
            self.show_view("inscripciones_listado")
            CTkMessagebox(title="Inscripción registrada", message=mensaje,
                          icon="check", option_1="OK")
        else:
            self.views["inscripciones_form"].mostrar_error(mensaje)

    def _handle_perfil_guardado(self, datos: dict):
        """Actualiza los datos del perfil en la BD."""
        if self.current_user:
            exito = user_service.editar_usuario(
                id_usuario=self.current_user["id_usuario"],
                nombre=datos.get("nombre"),
                email=datos.get("email"),
                contrasena=datos.get("password"),
                usuario_actual=self.current_user.get("usuario"),
            )
            if exito:
                self.current_user.update(datos)
                if self.sidebar:
                    self.sidebar.update_user(self.current_user)
            else:
                 CTkMessagebox(title="Error", message="Error al actualizar perfil.", icon="cancel")

    def _handle_logout(self):
        """Cierra la sesión y limpia el estado."""
        auth_service.logout()
        self.current_user = None
        self.views.fabricas.clear()   # las del próximo usuario se registran al entrar
        for name in VISTAS_PRINCIPALES:
            if name in self.views:
                self.views[name].destroy()
                del self.views[name]
        if self.sidebar:
            self.sidebar.destroy()
            self.sidebar = None
        self.show_view("login")

    # ──────────────────────────────────────────────────────────────
    # Utilidades
    # ──────────────────────────────────────────────────────────────
    def _center_window(self, width: int, height: int):
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")


if __name__ == "__main__":
    app = FlamingoApp()
    app.mainloop()
