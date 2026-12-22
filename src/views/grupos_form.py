"""
Flamingo Sys — Gestión Integral Voley
views/grupos_form.py — Formulario de Alta de Grupo (HU01 / KAN-24)
"""

import re

import customtkinter as ctk
from theme import COLORS, FONTS, RADIUS, make_button, make_entry, make_label, make_card, make_divider


DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
HORAS = [f"{h:02d}:{m:02d}" for h in range(8, 24) for m in (0, 30)]
SIN_HORA = "--:--"


class SelectorHorario(ctk.CTkFrame):
    def __init__(self, parent, on_change):
        super().__init__(parent, fg_color=COLORS["white"], corner_radius=8,
                         border_width=2, border_color=COLORS["border"])
        self._on_change = on_change
        self.grid_columnconfigure(0, weight=1)

        dias = ctk.CTkFrame(self, fg_color="transparent")
        dias.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 4))
        self._dias = {}
        for i, dia in enumerate(DIAS):
            var = ctk.BooleanVar(value=False)
            ctk.CTkCheckBox(dias, text=dia, variable=var, font=FONTS.SM(),
                            text_color=COLORS["text_dark"], width=110,
                            fg_color=COLORS["primary"],
                            hover_color=COLORS["primary_hover"],
                            command=self._on_change,
                            ).grid(row=i // 4, column=i % 4, sticky="w", pady=3)
            self._dias[dia] = var

        horas = ctk.CTkFrame(self, fg_color="transparent")
        horas.grid(row=1, column=0, sticky="w", padx=10, pady=(4, 10))
        self._inicio = self._combo(horas, "Desde", 0)
        self._fin = self._combo(horas, "Hasta", 2)

    def _combo(self, parent, texto, columna):
        ctk.CTkLabel(parent, text=texto, font=FONTS.SM(),
                     text_color=COLORS["text_dark"]
                     ).grid(row=0, column=columna, padx=(0, 6))
        combo = ctk.CTkComboBox(parent, values=HORAS, width=100, state="readonly",
                                command=lambda _: self._on_change())
        combo.set(SIN_HORA)
        combo.grid(row=0, column=columna + 1, padx=(0, 18))
        return combo

    def get(self) -> str:
        """Texto del horario, o "" si está incompleto o el fin no es posterior."""
        dias = [d for d, v in self._dias.items() if v.get()]
        inicio, fin = self._inicio.get(), self._fin.get()
        if not dias or SIN_HORA in (inicio, fin) or fin <= inicio:
            return ""
        texto = dias[0] if len(dias) == 1 else f"{', '.join(dias[:-1])} y {dias[-1]}"
        return f"{texto} {inicio} a {fin}"

    def delete(self, *_):
        for var in self._dias.values():
            var.set(False)
        self._inicio.set(SIN_HORA)
        self._fin.set(SIN_HORA)

    def insert(self, _, valor: str):
        """Marca lo que se pueda leer de un horario guardado (también los viejos)."""
        valor = valor or ""
        rango = re.search(rf"({'|'.join(DIAS)}) a ({'|'.join(DIAS)})", valor)
        if rango:
            desde, hasta = DIAS.index(rango[1]), DIAS.index(rango[2])
            marcados = DIAS[desde:hasta + 1]
        else:
            marcados = [d for d in DIAS if d in valor]
        for dia in marcados:
            self._dias[dia].set(True)
        for combo, hora in zip((self._inicio, self._fin),
                               re.findall(r"\d{1,2}:\d{2}", valor)):
            combo.set(hora.zfill(5))


class GruposFormView(ctk.CTkFrame):
    """
    Formulario para dar de alta un grupo.

    Parámetros:
        parent       : frame contenedor
        on_cancelar  : callback() al presionar Cancelar
        on_registrar : callback(datos_dict) al confirmar

    Campos: nombre (texto libre), horario (días y horas), descripción (texto).
    Validación en tiempo real: resalta en rojo los obligatorios vacíos y
    mantiene el botón 'Guardar' deshabilitado mientras falten.
    """

    # Campos obligatorios para habilitar el guardado
    _REQUERIDOS = ("nombre", "horario", "cupo")
    _ETIQUETAS = {"nombre": "El nombre", "horario": "El horario", "cupo": "El cupo máximo"}
    CUPO_POR_DEFECTO = "20"

    def __init__(self, parent, on_cancelar, on_registrar):
        super().__init__(parent, fg_color=COLORS["bg"], corner_radius=0)
        self._on_cancelar = on_cancelar
        self._on_registrar = on_registrar
        self._campos = {}
        self._errores = {}
        self._modo_edicion = False
        self._current_id = None
        self._originales = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_ui()

    # ──────────────────────────────────────────────────────────
    # Construcción de la UI
    # ──────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Encabezado ────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color=COLORS["white"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkFrame(header, height=4, fg_color=COLORS["primary"],
                     corner_radius=0).grid(row=0, column=0, columnspan=2, sticky="ew")

        self._titulo_label = make_label(header, "➕  Nuevo Grupo", variant="h2")
        self._titulo_label.grid(row=1, column=0, sticky="w", padx=28, pady=(16, 4))
        self._subtitulo_label = make_label(
            header,
            "Completá los datos para registrar un nuevo grupo en el sistema.",
            variant="muted")
        self._subtitulo_label.grid(row=2, column=0, sticky="w", padx=28, pady=(0, 16))
        make_label(header, "(*) Campos obligatorios", variant="caption"
                   ).grid(row=2, column=1, sticky="e", padx=28, pady=(0, 16))

        # ── Cuerpo scrollable ─────────────────────────────────
        body = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg"], corner_radius=0,
                                      scrollbar_button_color=COLORS["primary"],
                                      scrollbar_button_hover_color=COLORS["primary_hover"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)

        card = make_card(body)
        card.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        card.grid_columnconfigure(0, weight=1)

        make_label(card, "Datos del grupo", variant="h3"
                   ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 12))
        make_divider(card).grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 8))

        self._add_field(card, 2, "nombre", "🏷  Nombre del grupo *",
                        "Ej: Sub-15 Competitivo")
        self._add_horario(card, 3)
        self._add_field(card, 4, "cupo", "👥  Cupo máximo de alumnos *",
                        "Ej: 20 (entre 1 y 100)")
        self._add_field(card, 5, "descripcion", "📝  Descripción",
                        "Ej: De 13 a 15 años (opcional)")

        # ── Error general (ej. nombre duplicado) ──────────────
        self._error_general = make_label(card, "", variant="error")
        self._error_general.grid(row=6, column=0, sticky="w", padx=20, pady=(0, 4))

        # ── Botones ───────────────────────────────────────────
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.grid(row=7, column=0, sticky="e", padx=20, pady=(8, 24))

        make_button(btn_frame, text="Cancelar", variant="secondary",
                    command=self._on_cancelar,
                    ).pack(side="left", padx=(0, 10))

        self._submit_btn = make_button(btn_frame, text="  ✔  Registrar Grupo",
                                       variant="primary", command=self._do_submit)
        self._submit_btn.pack(side="left")

        self._refrescar_estado_submit()

    # ──────────────────────────────────────────────────────────
    # Helpers de campos
    # ──────────────────────────────────────────────────────────
    def _add_field(self, parent, row, campo_id, label, placeholder):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.grid(row=row, column=0, sticky="ew", padx=20, pady=6)
        container.grid_columnconfigure(0, weight=1)

        make_label(container, label, variant="label").grid(
            row=0, column=0, sticky="w", pady=(0, 4))

        entry = make_entry(container, placeholder=placeholder)
        entry.grid(row=1, column=0, sticky="ew")
        entry.bind("<KeyRelease>", lambda e, cid=campo_id: self._on_field_change(cid))
        entry.bind("<FocusOut>",   lambda e, cid=campo_id: self._validate_field(cid))

        err = make_label(container, "", variant="error")
        err.grid(row=2, column=0, sticky="w")

        self._campos[campo_id] = entry
        self._errores[campo_id] = err

    def _add_horario(self, parent, row):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.grid(row=row, column=0, sticky="ew", padx=20, pady=6)
        container.grid_columnconfigure(0, weight=1)

        make_label(container, "🕐  Horario *", variant="label").grid(
            row=0, column=0, sticky="w", pady=(0, 4))

        selector = SelectorHorario(
            container, on_change=lambda: self._on_field_change("horario"))
        selector.grid(row=1, column=0, sticky="ew")

        err = make_label(container, "", variant="error")
        err.grid(row=2, column=0, sticky="w")

        self._campos["horario"] = selector
        self._errores["horario"] = err

    # ──────────────────────────────────────────────────────────
    # Validación
    # ──────────────────────────────────────────────────────────
    def _on_field_change(self, campo_id):
        """Al tipear: limpia el error general y revalida estado del botón."""
        self._error_general.configure(text="")
        if campo_id in self._REQUERIDOS:
            self._validate_field(campo_id)
        self._refrescar_estado_submit()

    def _validate_field(self, campo_id) -> bool:
        """Valida un campo obligatorio; lo resalta en rojo si está vacío."""
        if campo_id not in self._REQUERIDOS:
            return True

        entry = self._campos[campo_id]
        err_label = self._errores[campo_id]
        valor = entry.get().strip()

        if not valor:
            etiqueta = self._ETIQUETAS[campo_id]
            entry.configure(border_color=COLORS["error"], border_width=2)
            mensaje = f"⚠  {etiqueta} es obligatorio"
            if campo_id == "horario":
                mensaje += ": elegí días y horas (el fin después del inicio)"
            err_label.configure(text=mensaje)
            return False
        if campo_id == "cupo" and not (valor.isdigit() and 1 <= int(valor) <= 100):
            entry.configure(border_color=COLORS["error"], border_width=2)
            err_label.configure(text="⚠  Ingresá un número entero entre 1 y 100")
            return False

        entry.configure(border_color=COLORS["border"], border_width=2)
        err_label.configure(text="")
        return True

    def _hay_requeridos_completos(self) -> bool:
        cupo = self._campos["cupo"].get().strip()
        return (all(self._campos[c].get().strip() for c in self._REQUERIDOS)
                and cupo.isdigit() and 1 <= int(cupo) <= 100)

    def _hay_cambios(self) -> bool:
        """En edición: True solo si algún campo difiere del valor original."""
        return any(
            self._campos[cid].get().strip() != (orig or "")
            for cid, orig in self._originales.items()
        )

    def _refrescar_estado_submit(self):
        """
        Habilita 'Guardar' si los obligatorios están completos. En modo
        edición exige además que haya cambios reales (dirty checking).
        """
        habilitar = self._hay_requeridos_completos()
        if self._modo_edicion:
            habilitar = habilitar and self._hay_cambios()

        if habilitar:
            self._submit_btn.configure(state="normal",
                                       fg_color=COLORS["primary"],
                                       hover_color=COLORS["primary_hover"])
        else:
            self._submit_btn.configure(state="disabled",
                                       fg_color="#CCCCCC", hover_color="#AAAAAA")

    # ──────────────────────────────────────────────────────────
    # Submit / API pública
    # ──────────────────────────────────────────────────────────
    def _do_submit(self):
        validos = [self._validate_field(c) for c in self._REQUERIDOS]
        if not all(validos):
            return

        datos = {
            "id_grupo":    self._current_id,
            "nombre":      self._campos["nombre"].get().strip(),
            "horario":     self._campos["horario"].get().strip(),
            "descripcion": self._campos["descripcion"].get().strip(),
            "cupo_maximo": self._campos["cupo"].get().strip(),
        }
        self._on_registrar(datos)

    def mostrar_error(self, mensaje: str):
        """Muestra un error devuelto por el backend (ej. nombre duplicado)."""
        self._error_general.configure(text=f"⚠  {mensaje}")
        # Resaltamos el campo al que se refiere el error
        campo = "cupo" if "cupo" in mensaje.lower() else "nombre"
        self._campos[campo].configure(border_color=COLORS["error"], border_width=2)

    def cargar_grupo(self, grupo: dict):
        """Precarga el formulario para editar un grupo existente (KAN-27)."""
        self._modo_edicion = True
        self._current_id = grupo.get("id_grupo")
        self._titulo_label.configure(text="✏  Editar Grupo")
        self._subtitulo_label.configure(
            text="Modificá los datos del grupo. El botón se habilita solo si hay cambios.")
        self._submit_btn.configure(text="  ✔  Guardar Cambios")
        self._error_general.configure(text="")

        valores = {
            "nombre":      grupo.get("nombre_grupo", ""),
            "horario":     grupo.get("horario", ""),
            "descripcion": grupo.get("descripcion") or "",
            "cupo":        str(grupo.get("cupo_maximo") or self.CUPO_POR_DEFECTO),
        }
        for campo_id, valor in valores.items():
            entry = self._campos[campo_id]
            entry.delete(0, "end")
            entry.insert(0, valor)
            entry.configure(border_color=COLORS["border"], border_width=2)
            self._errores[campo_id].configure(text="")

        # Guardamos los originales para el dirty checking
        self._originales = dict(valores)
        self._refrescar_estado_submit()

    def limpiar(self):
        """Resetea el formulario al estado de alta (Nuevo Grupo)."""
        self._modo_edicion = False
        self._current_id = None
        self._originales = {}
        self._titulo_label.configure(text="➕  Nuevo Grupo")
        self._subtitulo_label.configure(
            text="Completá los datos para registrar un nuevo grupo en el sistema.")
        self._submit_btn.configure(text="  ✔  Registrar Grupo")
        self._error_general.configure(text="")
        for campo_id, entry in self._campos.items():
            entry.delete(0, "end")
            entry.configure(border_color=COLORS["border"], border_width=2)
            self._errores[campo_id].configure(text="")
        self._campos["cupo"].insert(0, self.CUPO_POR_DEFECTO)
        self._refrescar_estado_submit()
