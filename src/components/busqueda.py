"""
Flamingo Sys — Gestión Integral Voley
components/busqueda.py — Buscador de los listados sin parpadeo

Antes la tabla se rearmaba con cada tecla (y con flechas o Shift, aunque el
texto no cambiara), y por eso parpadeaba mientras se escribía. Ahora:
  - se busca recién cuando se deja de escribir por un momento (PAUSA_MS),
  - Enter busca al instante,
  - una tecla que no cambia el texto (flechas, Shift, Ctrl…) no hace nada.
"""

PAUSA_MS = 300


def conectar_busqueda(entry, buscar, pausa_ms=PAUSA_MS):
    """
    Conecta un campo de búsqueda a la función que filtra el listado.

    entry  : CTkEntry (o tk.Entry) del buscador
    buscar : función sin argumentos que aplica el filtro
    """
    estado = {"pendiente": None, "texto": entry.get()}

    def cancelar():
        if estado["pendiente"] is not None:
            entry.after_cancel(estado["pendiente"])
            estado["pendiente"] = None

    def ejecutar():
        estado["pendiente"] = None
        buscar()

    def al_soltar_tecla(event):
        if event.keysym in ("Return", "KP_Enter"):
            return   # lo maneja al_enter
        texto = entry.get()
        if texto == estado["texto"]:
            return   # la tecla no cambió el texto
        estado["texto"] = texto
        cancelar()
        estado["pendiente"] = entry.after(pausa_ms, ejecutar)

    def al_enter(_event):
        estado["texto"] = entry.get()
        cancelar()
        ejecutar()

    entry.bind("<KeyRelease>", al_soltar_tecla)
    entry.bind("<Return>", al_enter)
    entry.bind("<KP_Enter>", al_enter)
