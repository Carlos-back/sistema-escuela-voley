"""
Flamingo Sys — Gestión Integral Voley
components/tabla_rapida.py — Filas de tabla livianas y armado por lotes

Los listados tardaban 1,5–2 s con ~50 filas: cada celda era un CTkFrame
(caro de crear y de redibujar) y al volver a la pantalla se rearmaba todo.
Acá las filas y celdas son tk.Frame comunes (no dibujan nada), las primeras
filas se muestran enseguida y el resto se agrega de a lotes sin congelar la
ventana; si los datos no cambiaron, no se vuelve a armar nada.
"""

import tkinter as tk
import customtkinter as ctk
from theme import COLORS, FONTS, make_label

PRIMER_LOTE = 15   # filas que se arman antes de mostrar la pantalla
LOTE = 25          # filas por tanda después (cada tanda redibuja la barra de scroll)
PAUSA_MS = 10      # entre tandas, para que la ventana alcance a dibujarse


def _escala(widget):
    """Factor de escala de CustomTkinter (pantallas con zoom de Windows)."""
    try:
        return ctk.ScalingTracker.get_widget_scaling(widget)
    except Exception:
        return 1.0


def nueva_fila(contenedor, idx, bg):
    """Fila de la tabla con su línea divisoria inferior."""
    fila = tk.Frame(contenedor, bg=bg, bd=0, highlightthickness=0)
    fila.grid(row=idx, column=0, sticky="ew")
    tk.Frame(fila, height=1, bg=COLORS["border"], bd=0, highlightthickness=0
             ).place(relx=0, rely=1.0, relwidth=1, y=-1)
    return fila


def celda(fila, ancho, alto=48):
    """Celda de ancho fijo: el contenido no puede correr las columnas."""
    k = _escala(fila)
    f = tk.Frame(fila, width=int(ancho * k), height=int(alto * k),
                 bg=fila.cget("bg"), bd=0, highlightthickness=0)
    f.pack_propagate(False)
    return f


def boton_fila(contenedor, texto, color, command, texto_color=None):
    """
    Botón de acción de una fila (Ver, Editar, Dar de baja...) con el mismo
    aspecto que los botones "ghost" con borde, pero hecho con dos widgets de
    tk: un CTkButton tarda ~4 ms en dibujarse y una tabla tiene más de cien.
    """
    fondo = contenedor.cget("bg")
    texto_color = texto_color or color
    borde = tk.Frame(contenedor, bg=color, bd=0, highlightthickness=0, cursor="hand2")
    etiqueta = tk.Label(borde, text=texto, bg=fondo, fg=texto_color, font=FONTS.SM_BOLD(),
                        padx=10, pady=3, bd=0, cursor="hand2")
    etiqueta.pack(padx=1, pady=1)

    def entrar(_):
        etiqueta.configure(bg=COLORS["primary_light"] if color == COLORS["primary"] else "#F1F5F9")

    def salir(_):
        etiqueta.configure(bg=fondo)

    for w in (borde, etiqueta):
        w.bind("<Button-1>", lambda _e: command())
        w.bind("<Enter>", entrar)
        w.bind("<Leave>", salir)
    return borde


class ArmadoPorLotes:
    """
    Arma las filas de un listado: las primeras de inmediato y el resto en
    tandas con after(), así la pantalla aparece al instante y no se congela.
    Si se pide mostrar exactamente los mismos datos, no hace nada.
    """

    def __init__(self, contenedor):
        self._contenedor = contenedor
        self._pendiente = None
        self._clave = None

    def invalidar(self):
        """Obliga a rearmar en el próximo mostrar() (por ejemplo, tras un cambio de rol)."""
        self._clave = None

    def mostrar(self, items, construir_fila, mensaje_vacio):
        clave = repr(items)
        if clave == self._clave:
            return
        self._clave = clave
        if self._pendiente is not None:
            self._contenedor.after_cancel(self._pendiente)
            self._pendiente = None
        for widget in self._contenedor.winfo_children():
            widget.destroy()
        if not items:
            make_label(self._contenedor, mensaje_vacio, variant="muted"
                       ).grid(row=0, column=0, pady=40)
            return
        primeros = min(PRIMER_LOTE, len(items))
        for idx in range(primeros):
            construir_fila(idx, items[idx])
        self._seguir(primeros, items, construir_fila)

    def _seguir(self, desde, items, construir_fila):
        if desde >= len(items):
            self._pendiente = None
            return

        def tanda():
            if not self._contenedor.winfo_exists():   # se cerró la pantalla (logout)
                return
            hasta = min(desde + LOTE, len(items))
            for idx in range(desde, hasta):
                construir_fila(idx, items[idx])
            self._seguir(hasta, items, construir_fila)

        self._pendiente = self._contenedor.after(PAUSA_MS, tanda)
