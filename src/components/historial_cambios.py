"""
Flamingo Sys — Gestión Integral Voley
components/historial_cambios.py — Quién creó y modificó un registro

  RegistroCambiosCard : card con "Creado por" y "Última modificación por",
                        y un botón para ver el historial completo.
  HistorialDialog     : ventana con todos los cambios del registro: quién,
                        cuándo y qué campo pasó de qué valor a cuál.

Los datos salen de la tabla Auditoria (services/auditoria.py).
"""

import customtkinter as ctk

from theme import COLORS, make_button, make_label, make_card, make_divider
from services import auditoria as auditoria_service

COLOR_ACCION = {
    "Alta": COLORS["success"], "Reactivación": COLORS["success"],
    "Baja": COLORS["error"], "Anulación": COLORS["error"], "Eliminación": COLORS["error"],
}


def _texto_entrada(entrada, vacio):
    if not entrada:
        return vacio
    return f"{entrada['usuario_nombre']}  ·  {entrada['fecha']}"


class RegistroCambiosCard(ctk.CTkFrame):
    """
    Card "Registro de cambios" para las vistas de detalle.

    Uso:
        card = RegistroCambiosCard(body, titulo="Historial del alumno")
        card.grid(...)
        card.cargar("Alumnos", id_alumno, relacionadas={"Inscripciones": [3, 7]})
    """

    def __init__(self, parent, titulo="Historial de cambios"):
        super().__init__(parent, fg_color="transparent")
        self._titulo = titulo
        self._entidad = None
        self._id = None
        self._relacionadas = None

        self.grid_columnconfigure(0, weight=1)
        card = make_card(self)
        card.grid(row=0, column=0, sticky="ew")
        card.grid_columnconfigure(1, weight=1)

        make_label(card, "📝  Registro de cambios", variant="h3"
                   ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 8))
        self._btn = make_button(card, text="Ver historial", variant="secondary",
                                command=self._abrir_historial)
        self._btn.grid(row=0, column=1, sticky="e", padx=20, pady=(20, 8))
        make_divider(card).grid(row=1, column=0, columnspan=2,
                                sticky="ew", padx=20, pady=(0, 10))

        self._creado = self._add_dato(card, 2, "➕  Creado por")
        self._modificado = self._add_dato(card, 3, "✏  Última modificación")
        ctk.CTkLabel(card, text="", height=6).grid(row=4, column=0)

    def _add_dato(self, parent, row, etiqueta):
        cont = ctk.CTkFrame(parent, fg_color="transparent")
        cont.grid(row=row, column=0, columnspan=2, sticky="ew", padx=20, pady=6)
        cont.grid_columnconfigure(1, weight=1)
        make_label(cont, etiqueta, variant="label", width=190, anchor="w"
                   ).grid(row=0, column=0, sticky="w")
        valor = make_label(cont, "—", variant="body", anchor="w", justify="left")
        valor.grid(row=0, column=1, sticky="w", padx=(16, 0))
        return valor

    def cargar(self, entidad, id_entidad, relacionadas=None):
        """Muestra quién creó y quién modificó por última vez el registro."""
        self._entidad, self._id, self._relacionadas = entidad, id_entidad, relacionadas
        if id_entidad is None:
            self._creado.configure(text="—")
            self._modificado.configure(text="—")
            self._btn.configure(state="disabled")
            return
        autoria = auditoria_service.obtener_autoria(entidad, id_entidad)
        self._creado.configure(
            text=_texto_entrada(autoria["creado"], "Sin registro (cargado antes de la auditoría)"))
        modificado = autoria["modificado"]
        texto = _texto_entrada(modificado, "Sin modificaciones")
        if modificado:
            texto = f"{modificado['titulo']}:  {texto}"
        self._modificado.configure(text=texto)
        self._btn.configure(state="normal")

    def _abrir_historial(self):
        if self._id is None:
            return
        historial = auditoria_service.obtener_historial(
            self._entidad, self._id, self._relacionadas)
        HistorialDialog(self.winfo_toplevel(), self._titulo, historial)


class HistorialDialog(ctk.CTkToplevel):
    """Ventana modal con el historial completo de cambios, del más nuevo al más viejo."""

    def __init__(self, master, titulo, historial):
        super().__init__(master)
        self.title(titulo)
        self.geometry("620x520")
        self.minsize(480, 360)
        self.configure(fg_color=COLORS["bg"])
        self.transient(master)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkFrame(self, height=4, fg_color=COLORS["primary"], corner_radius=0
                     ).grid(row=0, column=0, sticky="ew")
        cantidad = len(historial)
        make_label(self, f"📝  {titulo}", variant="h3"
                   ).grid(row=1, column=0, sticky="w", padx=24, pady=(16, 8))

        lista = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg"], corner_radius=0,
                                       scrollbar_button_color=COLORS["primary"],
                                       scrollbar_button_hover_color=COLORS["primary_hover"])
        lista.grid(row=2, column=0, sticky="nsew", padx=12)
        lista.grid_columnconfigure(0, weight=1)

        if not historial:
            make_label(lista, "No hay cambios registrados para este registro.",
                       variant="muted").grid(row=0, column=0, sticky="w", padx=12, pady=12)
        for fila, entrada in enumerate(historial):
            self._render_entrada(lista, fila, entrada)

        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=3, column=0, sticky="ew", padx=24, pady=14)
        pie.grid_columnconfigure(0, weight=1)
        make_label(pie, f"{cantidad} cambio{'s' if cantidad != 1 else ''}", variant="caption"
                   ).grid(row=0, column=0, sticky="w")
        make_button(pie, text="Cerrar", variant="secondary", command=self.destroy
                    ).grid(row=0, column=1, sticky="e")

        self.after(50, self._hacer_modal)

    def _hacer_modal(self):
        self.lift()
        self.focus_force()
        self.grab_set()

    def _render_entrada(self, parent, fila, entrada):
        card = make_card(parent)
        card.grid(row=fila, column=0, sticky="ew", padx=6, pady=5)
        card.grid_columnconfigure(1, weight=1)

        titulo = entrada["titulo"]
        if entrada["entidad"] not in ("Alumnos", "Grupos", "Usuarios") or titulo == "Alta":
            titulo = f"{titulo} · {entrada['entidad_nombre']}"
        make_label(card, titulo, variant="label",
                   text_color=COLOR_ACCION.get(entrada["titulo"], COLORS["info"])
                   ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        make_label(card, entrada["fecha"], variant="caption"
                   ).grid(row=0, column=1, sticky="e", padx=16, pady=(12, 2))
        make_label(card, f"👤  {entrada['usuario_nombre']}", variant="body"
                   ).grid(row=1, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 4))

        detalle = "\n".join(entrada["detalle"])
        if detalle:
            make_label(card, detalle, variant="muted", justify="left", anchor="w",
                       wraplength=520
                       ).grid(row=2, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 12))
        else:
            ctk.CTkLabel(card, text="", height=4).grid(row=2, column=0)
