"""
Flamingo Sys — Gestión Integral Voley
views/alumnos_form.py — Formulario de Alta y Edición de Alumno (HU01 / HU02)
"""

import customtkinter as ctk
from theme import COLORS, FONTS, RADIUS, make_button, make_entry, make_label, make_card, make_divider
from services.alumnos import CAMPOS_INMUTABLES, validar_fecha_nacimiento, validar_telefono

PLACEHOLDER_GRUPO = "Seleccioná un grupo"


class AlumnosFormView(ctk.CTkFrame):
    """
    Formulario para dar de alta (HU01) o editar (HU02) un alumno.

    Parámetros:
        parent       : frame contenedor
        on_cancelar  : callback() al presionar Cancelar
        on_registrar : callback(datos_dict) al confirmar. En modo edición
                       `datos_dict` incluye la clave 'id_alumno'.

    El combo de grupo se llena con `set_grupos()`. Se usa `limpiar()` para
    entrar en modo alta y `cargar_alumno()` para entrar en modo edición.
    """

    _REQUERIDOS = ("nombre", "apellido", "dni", "fecha_nacimiento")

    # Opcionales, pero si se completan deben tener formato válido.
    _TELEFONOS = ("telefono", "telefono_tutor")

    # Campos de texto del formulario, en el orden en que se arman.
    _CAMPOS_TEXTO = ("nombre", "apellido", "dni", "fecha_nacimiento",
                     "telefono", "telefono_tutor", "direccion")

    def __init__(self, parent, on_cancelar, on_registrar):
        super().__init__(parent, fg_color=COLORS["bg"], corner_radius=0)
        self._on_cancelar = on_cancelar
        self._on_registrar = on_registrar
        self._campos = {}
        self._errores = {}
        self._grupos_map = {}   # display -> id_grupo
        self._modo_edicion = False
        self._current_id = None
        self._build_ui()

    # ──────────────────────────────────────────────────────────
    # Construcción de la UI
    # ──────────────────────────────────────────────────────────
    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["white"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkFrame(header, height=4, fg_color=COLORS["primary"],
                     corner_radius=0).grid(row=0, column=0, columnspan=2, sticky="ew")
        self._titulo = make_label(header, "➕  Nuevo Alumno", variant="h2")
        self._titulo.grid(row=1, column=0, sticky="w", padx=28, pady=(16, 4))
        self._subtitulo = make_label(
            header, "Completá los datos del alumno y asignalo a un grupo.",
            variant="muted")
        self._subtitulo.grid(row=2, column=0, sticky="w", padx=28, pady=(0, 16))
        make_label(header, "(*) Campos obligatorios", variant="caption"
                   ).grid(row=2, column=1, sticky="e", padx=28, pady=(0, 16))

        body = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg"], corner_radius=0,
                                      scrollbar_button_color=COLORS["primary"],
                                      scrollbar_button_hover_color=COLORS["primary_hover"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        card = make_card(body)
        card.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        card.grid_columnconfigure((0, 1), weight=1)

        make_label(card, "Datos del alumno", variant="h3"
                   ).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 12))
        make_divider(card).grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 8))

        # Fila: Nombre | Apellido
        self._add_field(card, 2, 0, "nombre",   "👤  Nombre *",   "Ej: Valentina")
        self._add_field(card, 2, 1, "apellido", "👤  Apellido *", "Ej: Ruiz")
        # Fila: DNI | Fecha de nacimiento
        self._add_field(card, 3, 0, "dni", "🪪  DNI *", "12345678")
        self._add_field(card, 3, 1, "fecha_nacimiento", "🎂  Fecha de nacimiento *", "AAAA-MM-DD")
        # Fila: Teléfono | Teléfono tutor
        self._add_field(card, 4, 0, "telefono", "📞  Teléfono", "Opcional")
        self._add_field(card, 4, 1, "telefono_tutor", "📞  Teléfono tutor", "Opcional")
        # Fila: Dirección (full)
        self._add_field(card, 5, 0, "direccion", "🏠  Dirección", "Opcional", col_span=2)

        # Fila: Grupo (combo)
        self._add_grupo_field(card, 6)

        # Error general
        self._error_general = make_label(card, "", variant="error")
        self._error_general.grid(row=7, column=0, columnspan=2, sticky="w", padx=20, pady=(0, 4))

        # Botones
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.grid(row=8, column=0, columnspan=2, sticky="e", padx=20, pady=(8, 24))
        make_button(btn_frame, text="Cancelar", variant="secondary",
                    command=self._on_cancelar).pack(side="left", padx=(0, 10))
        self._submit_btn = make_button(btn_frame, text="  ✔  Registrar Alumno",
                                       variant="primary", command=self._do_submit)
        self._submit_btn.pack(side="left")

        self._refrescar_estado_submit()

    def _add_field(self, parent, row, col, campo_id, label, placeholder, col_span=1):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        px_l = 20 if col == 0 else 8
        px_r = 20 if (col + col_span >= 2) else 8
        container.grid(row=row, column=col, columnspan=col_span,
                       sticky="ew", padx=(px_l, px_r), pady=6)
        container.grid_columnconfigure(0, weight=1)
        make_label(container, label, variant="label").grid(row=0, column=0, sticky="w", pady=(0, 4))
        entry = make_entry(container, placeholder=placeholder)
        entry.grid(row=1, column=0, sticky="ew")
        entry.bind("<KeyRelease>", lambda e, cid=campo_id: self._on_field_change(cid))
        entry.bind("<FocusOut>",   lambda e, cid=campo_id: self._validate_field(cid))
        err = make_label(container, "", variant="error")
        err.grid(row=2, column=0, sticky="w")
        self._campos[campo_id] = entry
        self._errores[campo_id] = err

    def _add_grupo_field(self, parent, row):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.grid(row=row, column=0, columnspan=2, sticky="ew", padx=20, pady=6)
        container.grid_columnconfigure(0, weight=1)
        make_label(container, "🏷  Grupo *", variant="label").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self._grupo_var = ctk.StringVar(value=PLACEHOLDER_GRUPO)
        self._grupo_menu = ctk.CTkOptionMenu(
            container, variable=self._grupo_var, values=[PLACEHOLDER_GRUPO],
            font=FONTS.BASE(), height=42, corner_radius=RADIUS.MD,
            fg_color=COLORS["white"], button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"], text_color=COLORS["text_dark"],
            dropdown_fg_color=COLORS["white"], dropdown_text_color=COLORS["text_dark"],
            dropdown_hover_color=COLORS["primary_light"],
            command=lambda _v: self._on_field_change("grupo"),
        )
        self._grupo_menu.grid(row=1, column=0, sticky="ew")
        self._grupo_error = make_label(container, "", variant="error")
        self._grupo_error.grid(row=2, column=0, sticky="w")

    # ──────────────────────────────────────────────────────────
    # Carga de grupos
    # ──────────────────────────────────────────────────────────
    def set_grupos(self, grupos: list, seleccionado=None):
        """
        Llena el combo con los grupos recibidos (normalmente solo activos).

        `seleccionado`: id_grupo a dejar preseleccionado; se usa al editar.
        Un grupo inactivo se marca en la etiqueta para que quede a la vista.
        """
        self._grupos_map = {}
        for g in grupos:
            etiqueta = f"{g['nombre_grupo']} — {g['horario']}"
            if g.get("estado") and g["estado"] != "activo":
                etiqueta += "  (dado de baja)"
            self._grupos_map[etiqueta] = g["id_grupo"]

        valores = list(self._grupos_map.keys()) or [PLACEHOLDER_GRUPO]
        self._grupo_menu.configure(values=valores)

        etiqueta_sel = PLACEHOLDER_GRUPO
        if seleccionado is not None:
            etiqueta_sel = next(
                (k for k, v in self._grupos_map.items() if v == seleccionado),
                PLACEHOLDER_GRUPO)
        self._grupo_var.set(etiqueta_sel)

        if not self._grupos_map:
            self._error_general.configure(
                text="⚠  No hay grupos activos. Creá un grupo antes de registrar alumnos.")
        else:
            self._error_general.configure(text="")
        self._refrescar_estado_submit()

    # ──────────────────────────────────────────────────────────
    # Validación
    # ──────────────────────────────────────────────────────────
    def _on_field_change(self, campo_id):
        self._error_general.configure(text="")
        if campo_id in self._REQUERIDOS + self._TELEFONOS:
            self._validate_field(campo_id)
        self._refrescar_estado_submit()

    def _validate_field(self, campo_id) -> bool:
        if campo_id == "grupo":
            ok = self._grupo_seleccionado() is not None
            self._grupo_error.configure(text="" if ok else "⚠  Seleccioná un grupo")
            return ok
        if campo_id not in self._campos:
            return True

        entry = self._campos[campo_id]
        err_label = self._errores[campo_id]
        valor = entry.get().strip()
        error = None

        if campo_id in ("nombre", "apellido"):
            etiqueta = "El nombre" if campo_id == "nombre" else "El apellido"
            if not valor:
                error = f"{etiqueta} es obligatorio"
            elif len(valor) < 2:
                error = "Debe tener al menos 2 caracteres"
        elif campo_id == "dni":
            if not valor:
                error = "El DNI es obligatorio"
            elif not (valor.isdigit() and len(valor) in (7, 8)):
                error = "Debe tener 7 u 8 dígitos numéricos"
        elif campo_id == "fecha_nacimiento":
            error = validar_fecha_nacimiento(valor)
        elif campo_id in self._TELEFONOS:
            error = validar_telefono(valor)

        if error:
            entry.configure(border_color=COLORS["error"], border_width=2)
            err_label.configure(text=f"⚠  {error.rstrip('.')}")
            return False
        entry.configure(border_color=COLORS["border"], border_width=2)
        err_label.configure(text="")
        return True

    def _grupo_seleccionado(self):
        return self._grupos_map.get(self._grupo_var.get())

    def _hay_requeridos_completos(self) -> bool:
        return (all(self._campos[c].get().strip() for c in self._REQUERIDOS)
                and self._grupo_seleccionado() is not None)

    def _refrescar_estado_submit(self):
        if self._hay_requeridos_completos():
            self._submit_btn.configure(state="normal", fg_color=COLORS["primary"],
                                       hover_color=COLORS["primary_hover"])
        else:
            self._submit_btn.configure(state="disabled", fg_color="#CCCCCC", hover_color="#AAAAAA")

    # ──────────────────────────────────────────────────────────
    # Submit / API pública
    # ──────────────────────────────────────────────────────────
    def _do_submit(self):
        validos = [self._validate_field(c) for c in self._REQUERIDOS + self._TELEFONOS]
        validos.append(self._validate_field("grupo"))
        if not all(validos):
            return
        datos = {campo: self._campos[campo].get().strip()
                 for campo in self._CAMPOS_TEXTO}
        datos["id_grupo"] = self._grupo_seleccionado()
        if self._modo_edicion:
            datos["id_alumno"] = self._current_id
        self._on_registrar(datos)

    def mostrar_error(self, mensaje: str):
        self._error_general.configure(text=f"⚠  {mensaje}")

    def _aplicar_modo(self):
        """Ajusta título, subtítulo y botón según el modo alta/edición."""
        # En edición el grupo queda bloqueado (Sprint 5: se gestiona por Inscripciones)
        self._grupo_menu.configure(state="disabled" if self._modo_edicion else "normal")
        if self._modo_edicion:
            self._titulo.configure(text="✏  Editar Alumno")
            self._subtitulo.configure(
                text="Podés modificar los datos de contacto. "
                     "El grupo se cambia desde Inscripciones.")
            self._submit_btn.configure(text="  ✔  Guardar Cambios")
        else:
            self._titulo.configure(text="➕  Nuevo Alumno")
            self._subtitulo.configure(
                text="Completá los datos del alumno y asignalo a un grupo.")
            self._submit_btn.configure(text="  ✔  Registrar Alumno")

    def _resetear_campos(self):
        self._error_general.configure(text="")
        for campo_id, entry in self._campos.items():
            # Se habilita antes de borrar: un CTkEntry deshabilitado no se edita.
            entry.configure(state="normal", fg_color=COLORS["white"])
            entry.delete(0, "end")
            entry.configure(border_color=COLORS["border"], border_width=2)
            self._errores[campo_id].configure(text="")
        self._grupo_var.set(PLACEHOLDER_GRUPO)
        self._grupo_error.configure(text="")

    def limpiar(self):
        """Vacía el formulario y lo deja en modo alta (HU01)."""
        self._modo_edicion = False
        self._current_id = None
        self._resetear_campos()
        self._aplicar_modo()
        self._refrescar_estado_submit()

    def cargar_alumno(self, alumno: dict, grupos: list):
        """
        Precarga los datos del alumno y entra en modo edición (HU02).

        `grupos` debe incluir el grupo actual del alumno aunque esté inactivo,
        para no reasignarlo en silencio.
        """
        self._resetear_campos()
        self._modo_edicion = True
        self._current_id = alumno.get("id_alumno")

        for campo in self._CAMPOS_TEXTO:
            valor = alumno.get(campo)
            if valor is not None:
                self._campos[campo].insert(0, str(valor))

        # Los datos de identidad solo se cargan en el alta.
        for campo in CAMPOS_INMUTABLES:
            self._campos[campo].configure(state="disabled", fg_color="#F3F4F6")

        self.set_grupos(grupos, seleccionado=alumno.get("id_grupo"))
        self._aplicar_modo()
        self._refrescar_estado_submit()
