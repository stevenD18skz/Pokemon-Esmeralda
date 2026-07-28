"""Constantes globales de la interfaz: resolución, paleta y rutas."""

import os

# --- Rutas -------------------------------------------------------------------

DIR_GUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_ASSETS = os.path.join(DIR_GUI, "assets")
DIR_SPRITES = os.path.join(DIR_ASSETS, "pokemon")

# --- Pantalla ----------------------------------------------------------------

#: Resolución interna (se dibuja aquí y luego se escala sin suavizado).
ANCHO = 320
ALTO = 240
#: Factor de escalado a la ventana real.
ESCALA = 3
FPS = 60
TITULO_VENTANA = "Pokémon Esmeralda"

#: Lado de un tile del mapa, en píxeles internos.
TILE = 16

#: Fotogramas que tarda el jugador en recorrer un tile.
FRAMES_POR_PASO = 8

# --- Paleta (tonos tipo Game Boy Advance) ------------------------------------

NEGRO = (24, 20, 37)
BLANCO = (248, 248, 240)
GRIS = (128, 128, 136)
GRIS_OSCURO = (72, 72, 88)

HIERBA = (104, 176, 56)
HIERBA_OSC = (72, 136, 40)
HIERBA_CLARA = (144, 208, 88)
HIERBA_ALTA = (56, 120, 32)
HIERBA_ALTA_2 = (80, 160, 48)

ARBOL_COPA = (40, 104, 32)
ARBOL_COPA_2 = (64, 144, 48)
ARBOL_COPA_3 = (96, 176, 72)
ARBOL_TRONCO = (104, 72, 40)

AGUA = (56, 120, 216)
AGUA_2 = (88, 160, 240)
AGUA_3 = (152, 208, 248)

ARENA = (232, 208, 136)
ARENA_2 = (208, 176, 104)

CAMINO = (208, 184, 144)
CAMINO_2 = (184, 152, 112)

ROCA = (144, 144, 152)
ROCA_2 = (96, 96, 112)

FLOR_ROJA = (232, 88, 80)
FLOR_AMAR = (248, 216, 96)

PARED = (240, 232, 208)
PARED_2 = (200, 184, 152)
MADERA = (128, 88, 48)
MADERA_2 = (88, 56, 32)

TECHO_TIENDA = (72, 120, 200)
TECHO_TIENDA_2 = (48, 88, 160)
TECHO_CENTRO = (224, 88, 88)
TECHO_CENTRO_2 = (176, 56, 56)
TECHO_GIMNASIO = (168, 104, 216)
TECHO_GIMNASIO_2 = (120, 72, 168)
TECHO_CASA = (200, 152, 88)
TECHO_CASA_2 = (152, 112, 56)

SUELO_INT = (240, 224, 192)
SUELO_INT_2 = (216, 196, 160)
ALFOMBRA = (216, 96, 96)
ALFOMBRA_2 = (176, 64, 64)
MOSTRADOR = (176, 120, 72)
MOSTRADOR_2 = (128, 80, 48)

# --- Interfaz ----------------------------------------------------------------

UI_FONDO = (248, 248, 232)
UI_BORDE = (72, 72, 88)
UI_BORDE_2 = (168, 168, 184)
UI_SOMBRA = (176, 168, 152)
UI_TEXTO = (48, 48, 64)
UI_TEXTO_CLARO = (248, 248, 240)
UI_SELECCION = (232, 80, 72)

VIDA_VERDE = (88, 216, 88)
VIDA_AMARILLA = (248, 208, 48)
VIDA_ROJA = (232, 72, 64)
VIDA_FONDO = (56, 56, 72)
EXP_AZUL = (96, 200, 248)

# --- Colores por tipo elemental ----------------------------------------------

COLOR_TIPO = {
    "normal": (168, 168, 120),
    "fuego": (240, 128, 48),
    "agua": (104, 144, 240),
    "planta": (120, 200, 80),
    "eléctrico": (248, 208, 48),
    "electrico": (248, 208, 48),
    "hielo": (152, 216, 216),
    "lucha": (192, 48, 40),
    "veneno": (160, 64, 160),
    "tierra": (224, 192, 104),
    "volador": (168, 144, 240),
    "psíquico": (248, 88, 136),
    "psiquico": (248, 88, 136),
    "bicho": (168, 184, 32),
    "roca": (184, 160, 56),
    "fantasma": (112, 88, 152),
    "dragón": (112, 56, 248),
    "dragon": (112, 56, 248),
    "siniestro": (112, 88, 72),
    "acero": (184, 184, 208),
    "hada": (238, 153, 172),
    "": (120, 120, 120),
}


def color_tipo(nombre_tipo):
    """Color asociado a un tipo elemental (con respaldo gris)."""
    if not nombre_tipo:
        return COLOR_TIPO[""]
    return COLOR_TIPO.get(str(nombre_tipo).strip().lower(), COLOR_TIPO[""])


# --- Probabilidades ----------------------------------------------------------

#: Probabilidad (en %) de encuentro salvaje al pisar hierba alta.
PROB_ENCUENTRO = 14
