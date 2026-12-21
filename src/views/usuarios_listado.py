"""
Flamingo Sys — Gestión Integral Voley
views/usuarios_listado.py — Gestión de Usuarios (listado)
"""

import customtkinter as ctk
from components.busqueda import conectar_busqueda
from theme import COLORS, FONTS, RADIUS, make_button, make_label, make_card, make_badge, make_divider
from services.usuarios import listar_usuarios, baja_logica_usuario


class UsuariosListadoView(ctk.CTkFrame):
    """
    Listado de usuarios con tabla estilizada y buscador.

    Parámetros:
        parent    : frame contenedor
        on_nuevo  : callback() para abrir formulario nuevo usuario
        on_editar : callback(usuario_dict) para abrir formulario edición
    """

    # Anchos mínimos de cada columna; las de _COL_FLEX se estiran para que la
    # tabla ocupe todo el ancho disponible.
    _COL_WIDTHS = {
        "DNI": 100, 
        "Nombre": 220, 
        "Email": 240,
        "Rol": 130, 
        "Estado": 100, 
        "Acciones": 120,
    }
    _COL_FLEX = {"Nombre": 2, "Email": 3}

    def __init__(self, parent, on_nuevo, on_editar, usuario=None):
        super().__init__(parent, fg_color=COLORS["bg"], corner_radius=0)
        self._usuario_actual = usuario   # quién hace los cambios (auditoría)
        self._on_nuevo = on_nuevo
        self._on_editar = on_editar
        self.cargar_datos()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build_ui()

    def cargar_datos(self):
        """Carga datos reales desde el backend."""
        self._usuarios = listar_usuarios()

    # ──────────────────────────────────────────────────────────
    # Construcción de la UI
    # ──────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Encabezado ────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color=COLORS["white"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkFrame(header, height=4, fg_color=COLORS["primary"],
                     corner_radius=0).grid(row=0, column=0, columnspan=3, sticky="ew")

        make_label(header, "👥  Gestión de Usuarios", variant="h2"
                   ).grid(row=1, column=0, sticky="w", padx=28, pady=(16, 4))
        make_label(header, "Administrá los usuarios del sistema y sus permisos de acceso.",
                   variant="muted"
                   ).grid(row=2, column=0, sticky="w", padx=28, pady=(0, 16))

        make_button(header, text="  ＋  Nuevo Usuario", variant="primary",
                    command=self._on_nuevo,
                    ).grid(row=1, column=2, rowspan=2, padx=28, pady=16)

        # ── Barra de búsqueda ─────────────────────────────────
        search_bar = ctk.CTkFrame(self, fg_color="transparent")
        search_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(12, 0))
        search_bar.grid_columnconfigure(0, weight=1)

        row_s = ctk.CTkFrame(search_bar, fg_color="transparent")
        row_s.grid(row=0, column=0, sticky="ew")
        row_s.grid_columnconfigure(0, weight=1)

        self._search_entry = ctk.CTkEntry(
            row_s,
            placeholder_text="🔍  Buscar por nombre o DNI...",
            font=FONTS.BASE(), height=40, corner_radius=RADIUS.MD,
            border_color=COLORS["border"], fg_color=COLORS["white"],
            text_color=COLORS["text_dark"],
        )
        self._search_entry.grid(row=0, column=0, sticky="ew")
        conectar_busqueda(self._search_entry, self._filtrar)

        total   = len(self._usuarios)
        activos = sum(1 for u in self._usuarios if u["activo"])
        self._stats_label = make_label(
            row_s, f"  {total} usuarios  ·  {activos} activos", variant="muted")
        self._stats_label.grid(row=0, column=1, padx=(16, 0))

        # ── Tabla ─────────────────────────────────────────────
        tabla_wrapper = make_card(self)
        tabla_wrapper.grid(row=2, column=0, sticky="nsew", padx=20, pady=12)
        tabla_wrapper.grid_columnconfigure(0, weight=1)
        tabla_wrapper.grid_rowconfigure(1, weight=1)

        self._build_header_row(tabla_wrapper)

        self._scroll_area = ctk.CTkScrollableFrame(
            tabla_wrapper, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=COLORS["primary"],
            scrollbar_button_hover_color=COLORS["primary_hover"],
        )
        self._scroll_area.grid(row=1, column=0, sticky="nsew")
        self._scroll_area.grid_columnconfigure(0, weight=1)

        self._render_rows(self._usuarios)

    def _configurar_columnas(self, contenedor):
        """Mismas columnas en el encabezado y en cada fila, así quedan alineadas."""
        for i, (col, w) in enumerate(self._COL_WIDTHS.items()):
            contenedor.grid_columnconfigure(
                i, minsize=w + (24 if i == 0 else 8), weight=self._COL_FLEX.get(col, 0))

    def _build_header_row(self, parent):
        """Crea la fila de títulos con marcos de ancho fijo para alineación total."""
        hr = ctk.CTkFrame(parent, fg_color="#F8FAFC", corner_radius=0)
        # A la derecha deja el lugar de la barra de desplazamiento de las filas,
        # así los títulos quedan alineados con los datos.
        hr.grid(row=0, column=0, sticky="ew", padx=(0, 18))
        self._configurar_columnas(hr)

        for i, (col, w) in enumerate(self._COL_WIDTHS.items()):
            # Definimos alto explícito para el encabezado
            cf = ctk.CTkFrame(hr, fg_color="transparent", width=w, height=32)
            cf.grid(row=0, column=i, padx=(20 if i == 0 else 4, 4), pady=5, sticky="ew")
            cf.pack_propagate(False)
            
            make_label(cf, col.upper(), variant="overline", anchor="w").pack(side="left", fill="x", expand=True)

    def _render_rows(self, usuarios: list):
        for widget in self._scroll_area.winfo_children():
            widget.destroy()

        if not usuarios:
            make_label(self._scroll_area, "No se encontraron usuarios",
                       variant="muted").grid(row=0, column=0, pady=40)
            return

        for idx, u in enumerate(usuarios):
            self._build_data_row(self._scroll_area, idx, u)

    def _build_data_row(self, parent, idx: int, usuario: dict):
        bg = COLORS["white"] if idx % 2 == 0 else "#FAFAFA"
        row_h = 48  # Altura fija para todas las celdas de la fila

        row_f = ctk.CTkFrame(parent, fg_color=bg, corner_radius=0)
        row_f.grid(row=idx, column=0, sticky="ew")
        self._configurar_columnas(row_f)

        # Línea divisoria inferior
        ctk.CTkFrame(row_f, height=1, fg_color=COLORS["border"],
                     corner_radius=0).place(relx=0, rely=1.0, relwidth=1, y=-1)

        col_idx = 0

        # --- DNI ---
        df = ctk.CTkFrame(row_f, fg_color="transparent", width=self._COL_WIDTHS["DNI"], height=row_h)
        df.grid(row=0, column=col_idx, padx=(20, 4), pady=2, sticky="ew")
        df.pack_propagate(False)
        make_label(df, usuario["dni"], variant="bold", anchor="w").pack(side="left", fill="x", expand=True)
        col_idx += 1

        # --- NOMBRE (con avatar) ---
        nf = ctk.CTkFrame(row_f, fg_color="transparent", width=self._COL_WIDTHS["Nombre"], height=row_h)
        nf.grid(row=0, column=col_idx, padx=4, pady=2, sticky="ew")
        nf.pack_propagate(False)
        
        av = ctk.CTkFrame(nf, width=28, height=28, corner_radius=14, fg_color=COLORS["primary"])
        av.pack(side="left", padx=(0, 8))
        av.pack_propagate(False)
        nombre_disp = usuario.get("nombre") or "Usuario"
        ctk.CTkLabel(av, text=nombre_disp[0].upper(),
                     font=FONTS.SM_BOLD(), text_color="white",
                     ).place(relx=0.5, rely=0.5, anchor="center")
        
        make_label(nf, nombre_disp, variant="body", anchor="w").pack(side="left", fill="x", expand=True)
        col_idx += 1

        # --- EMAIL ---
        ef = ctk.CTkFrame(row_f, fg_color="transparent", width=self._COL_WIDTHS["Email"], height=row_h)
        ef.grid(row=0, column=col_idx, padx=4, pady=2, sticky="ew")
        ef.pack_propagate(False)
        email_disp = usuario.get("email") or "Sin email"
        make_label(ef, email_disp, variant="muted", anchor="w").pack(side="left", fill="x", expand=True)
        col_idx += 1

        # --- ROL (Badge) ---
        rf = ctk.CTkFrame(row_f, fg_color="transparent", width=self._COL_WIDTHS["Rol"], height=row_h)
        rf.grid(row=0, column=col_idx, padx=4, pady=2, sticky="ew")
        rf.pack_propagate(False)
        
        rol_var = "primary" if (usuario["rol"] or "").lower() == "administrador" else "info"
        badge = make_badge(rf, text=usuario["rol"], variant=rol_var)
        badge.pack(side="left")
        col_idx += 1

        # --- ESTADO (Switch) ---
        sf = ctk.CTkFrame(row_f, fg_color="transparent", width=self._COL_WIDTHS["Estado"], height=row_h)
        sf.grid(row=0, column=col_idx, padx=4, pady=2, sticky="ew")
        sf.pack_propagate(False)
        
        activo_var = ctk.BooleanVar(value=usuario["activo"])
        ctk.CTkSwitch(
            sf, text="",
            variable=activo_var, width=56, switch_width=40, switch_height=20,
            progress_color=COLORS["primary"],
            fg_color="#CBD5E1",             # apagado: gris claro
            # Botón gris oscuro: uno blanco no se distingue sobre las filas blancas.
            button_color="#64748B", button_hover_color="#475569",
            command=lambda u=usuario, v=activo_var: self._toggle_estado(u, v),
        ).pack(side="left")
        col_idx += 1

        # --- ACCIONES ---
        af = ctk.CTkFrame(row_f, fg_color="transparent", width=self._COL_WIDTHS["Acciones"], height=row_h)
        af.grid(row=0, column=col_idx, padx=4, pady=2, sticky="ew")
        af.pack_propagate(False)
        
        make_button(af, text="✏ Editar", variant="ghost",
                    size="sm",
                    border_color=COLORS["primary"], border_width=1,
                    width=80,
                    command=lambda u=usuario: self._on_editar(u),
                    ).pack(side="left")

    # ──────────────────────────────────────────────────────────
    # Lógica
    # ──────────────────────────────────────────────────────────
    def _filtrar(self, event=None):
        termino = self._search_entry.get().strip().lower()
        filtrados = [
            u for u in self._usuarios
            if termino in u["nombre"].lower()
            or termino in u["dni"].lower()
            or termino in u["email"].lower()
        ] if termino else self._usuarios
        self._render_rows(filtrados)

    def _toggle_estado(self, usuario: dict, var: ctk.BooleanVar):
        """Actualiza el estado de activo/inactivo en la BD."""
        exito = baja_logica_usuario(usuario["id_usuario"], 1 if var.get() else 0,
                                    usuario_actual=self._usuario_actual)
        if exito:
            usuario["activo"] = var.get()
            activos = sum(1 for u in self._usuarios if u["activo"])
            self._stats_label.configure(
                text=f"  {len(self._usuarios)} usuarios  ·  {activos} activos"
            )
        else:
            # Revertir switch si falló
            var.set(not var.get())
