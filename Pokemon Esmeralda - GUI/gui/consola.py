"""Puente hacia la lógica original de ``Pokemon Esmeralda - consola``.

Este módulo es el ÚNICO punto del paquete gráfico que sabe dónde vive el
proyecto de consola. Se encarga de:

1. Añadir la carpeta de consola al ``sys.path`` (sus módulos usan imports
   planos: ``from Pokemon import *``).
2. Silenciar la E/S de terminal: la lógica de consola imprime mensajes de
   depuración y, en un par de rutas, llega a llamar a ``input()``. En una app
   pygame eso ensuciaría la salida o —peor— congelaría la ventana. Aquí se
   redirige ``stdout`` a un búfer y se cierra ``stdin`` para que cualquier
   ``input()` inesperado lance ``EOFError`` en vez de bloquear el juego.
3. Reexportar las clases y funciones de dominio que usa la GUI.

Nada de lo que hay en la carpeta de consola se modifica desde aquí.
"""

import io
import os
import sys

# --- Localización del proyecto de consola -----------------------------------

DIR_GUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_RAIZ = os.path.dirname(DIR_GUI)
DIR_CONSOLA = os.path.join(DIR_RAIZ, "Pokemon Esmeralda - consola")

if not os.path.isdir(DIR_CONSOLA):
    raise RuntimeError(
        "No se encontró la carpeta 'Pokemon Esmeralda - consola'.\n"
        f"Se buscó en: {DIR_CONSOLA}\n"
        "La interfaz gráfica debe vivir junto a la carpeta de consola."
    )

if DIR_CONSOLA not in sys.path:
    sys.path.insert(0, DIR_CONSOLA)


# --- Blindaje de la E/S de terminal ------------------------------------------

#: Todo lo que la lógica de consola imprima acaba aquí (útil para depurar).
registro_consola = io.StringIO()

_stdout_original = sys.stdout
_stdin_original = sys.stdin


class _EntradaVacia(io.StringIO):
    """stdin de reemplazo: cualquier ``input()`` termina en ``EOFError``."""

    def readline(self, *args, **kwargs):
        raise EOFError("La lógica de consola pidió input() dentro de la GUI")


def silenciar_terminal():
    """Redirige la salida de la lógica de consola y neutraliza ``input()``."""
    sys.stdout = registro_consola
    sys.stdin = _EntradaVacia()


def restaurar_terminal():
    """Devuelve ``stdout``/``stdin`` a su estado original."""
    sys.stdout = _stdout_original
    sys.stdin = _stdin_original


def log(*args):
    """Imprime en la terminal real aunque la salida esté silenciada."""
    print(*args, file=sys.stderr)


silenciar_terminal()

# --- Importación de la lógica ------------------------------------------------
# NOTA: ``Estado.py`` hace ``os.chdir`` hacia la carpeta de consola al
# importarse (necesita rutas relativas para abrir la base de datos). Por eso
# todas las rutas de la GUI se calculan con ``os.path.abspath(__file__)`` y
# nunca dependen del directorio de trabajo.

from Estado import Estado, cursor, conexion                       # noqa: E402
from Movimiento import Movimiento                                 # noqa: E402
from Mochila import Mochila, Medicina, PokeBalls, crearItem       # noqa: E402
from Pokemon import Pokemon, NATURALEZAS                          # noqa: E402
from Entrenador import (                                          # noqa: E402
    Entrenador,
    crear_pokemon_entrenador,
    crear_pokemon_campeon,
    crear_oponente,
)
from Estrucutra import Estructura, Tienda                         # noqa: E402
from Area import Area, Pueblo, Playa, BosqueViejoPokemon          # noqa: E402
from Algoritmo_De_Batalla import (                                # noqa: E402
    AlgoritmoDeBatalla,
    AccionCombate,
    EstadoCombate,
)

DIR_BASE_DATOS = os.path.join(DIR_CONSOLA, "data_base", "pokemonRojoFuego.db")

#: Nombre del estado "sano" en la base de datos (id_estado = 1).
ESTADO_NORMAL_ID = 1
#: Nombre del estado "debilitado" en la base de datos (id_estado = 14).
ESTADO_DEBILITADO_ID = 14


def estado_por_id(id_estado):
    """Devuelve una instancia de :class:`Estado` a partir de su id."""
    fila = cursor.execute(
        "SELECT * FROM estado WHERE id_estado = ?", (id_estado,)
    ).fetchone()
    return Estado(*fila[1:])


def estado_normal():
    """Estado 'Normal🍞', el que tiene un Pokémon sano."""
    return estado_por_id(ESTADO_NORMAL_ID)


def nombres_pokemon():
    """Todos los nombres de Pokémon reales de la base de datos."""
    filas = cursor.execute(
        "SELECT nombre FROM pokemon WHERE nombre IS NOT NULL AND nombre <> ''"
    ).fetchall()
    return [f[0] for f in filas]


def es_hueco(pokemon):
    """``True`` si el Pokémon es el registro vacío que usa la lógica de consola.

    La consola representa un hueco del equipo con un Pokémon de especie
    ``"NINE"`` (o nombre vacío) en vez de con ``None``.
    """
    if pokemon is None:
        return True
    return pokemon.getEspecie() in ("NINE", "", None) or pokemon.getNombre() == ""


def pokemon_vivo(pokemon):
    """``True`` si el Pokémon existe y puede combatir."""
    return not es_hueco(pokemon) and pokemon.getPs() > 0


__all__ = [
    "DIR_CONSOLA",
    "DIR_GUI",
    "DIR_RAIZ",
    "DIR_BASE_DATOS",
    "registro_consola",
    "log",
    "silenciar_terminal",
    "restaurar_terminal",
    "Estado",
    "Movimiento",
    "Mochila",
    "Medicina",
    "PokeBalls",
    "crearItem",
    "Pokemon",
    "NATURALEZAS",
    "Entrenador",
    "crear_pokemon_entrenador",
    "crear_pokemon_campeon",
    "crear_oponente",
    "Estructura",
    "Tienda",
    "Area",
    "Pueblo",
    "Playa",
    "BosqueViejoPokemon",
    "AlgoritmoDeBatalla",
    "AccionCombate",
    "EstadoCombate",
    "cursor",
    "conexion",
    "estado_por_id",
    "estado_normal",
    "nombres_pokemon",
    "es_hueco",
    "pokemon_vivo",
]
