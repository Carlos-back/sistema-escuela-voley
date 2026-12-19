"""
Flamingo Sys — Gestión Integral Voley
config/permisos.py — Qué vistas puede abrir cada rol

Fuente única de permisos de navegación: la usan el menú lateral, los accesos
rápidos del dashboard y la navegación central (FlamingoApp.show_view), para
que ningún botón lleve a una pantalla que el rol no puede usar.
"""

ADMINISTRADOR = "administrador"
PROFESOR = "profesor"

# Vista → roles que pueden abrirla. Una vista que no figura acá está
# permitida para todos los roles.
VISTAS_RESTRINGIDAS = {
    "usuarios_listado":   {ADMINISTRADOR},
    "usuarios_form":      {ADMINISTRADOR},
    "informe_ocupacion":  {ADMINISTRADOR},
    # Altas y ediciones: el profesor solo consulta alumnos, grupos e inscripciones.
    "alumnos_form":       {ADMINISTRADOR},
    "grupos_form":        {ADMINISTRADOR},
    "inscripciones_form": {ADMINISTRADOR},
}


def puede_ver(rol, vista: str) -> bool:
    """Indica si el rol puede abrir la vista."""
    permitidos = VISTAS_RESTRINGIDAS.get(vista)
    return permitidos is None or (rol or "").lower() in permitidos
