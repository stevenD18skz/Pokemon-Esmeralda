"""Mapas del juego: áreas exteriores e interiores, edificios, NPC y puertas.

Las áreas exteriores heredan de las clases de ``Area.py`` de la consola para
seguir usando su maquinaria (parseo del layout, vecinos por coordenada y, en el
bosque, la generación de Pokémon salvajes con sus probabilidades reales de la
base de datos). Sólo se sustituye el layout, porque los mapas de consola son
rejillas de 21x11 pensadas para emojis y aquí hacen falta escenarios más
grandes y variados.
"""

import random

from . import fabrica
from .consola import Area, BosqueViejoPokemon, cursor

# =============================================================================
# LEYENDA DE TILES
# =============================================================================
#
#   #  árbol            .  hierba          ,  camino        "  hierba alta
#   ~  agua             a  arena           f  flores        F  flores rosas
#   r  roca             v  valla           c  cartel        P  palmera
#   X  cuerpo de edificio (sólido, se dibuja el sprite del edificio encima)
#   S  puerta tienda    C  puerta centro   G  puerta gimnasio   H  puerta casa
#   <  >  ^  v          salidas hacia áreas vecinas
#   _  suelo interior   =  alfombra        |  pared interior
#   m  mostrador        M  máquina de curación   E  estante   i  estatua
#   D  puerta de salida de un interior
#
# =============================================================================

#: Tiles que el jugador NO puede pisar.
SOLIDOS = set("#~rvcPX|mMEi ")

#: Tiles que provocan encuentros con Pokémon salvajes.
HIERBA_ALTA = '"'

#: Correspondencia carácter -> nombre de tile en :mod:`gui.recursos`.
TILES = {
    ".": "hierba", ",": "camino", '"': "hierba_alta", "#": "arbol",
    "~": "agua", "a": "arena", "f": "flores", "F": "flores2",
    "r": "roca", "v": "valla", "c": "cartel", "P": "palmera",
    "_": "suelo", "=": "alfombra", "|": "pared", "m": "mostrador",
    "M": "maquina", "E": "estante", "i": "estatua", "e": "escaleras",
    "D": "puerta",
    # Puertas de edificio y salidas de área: bajo ellas va simplemente suelo.
    "X": "camino", "S": "camino", "C": "camino", "G": "camino", "H": "camino",
    "<": "camino", ">": "camino", "^": "camino",
}

#: Caracteres que representan la puerta de un edificio del exterior.
PUERTAS_EDIFICIO = set("SCGH")


# =============================================================================
# ÁREAS
# =============================================================================


class AreaGUI(Area):
    """Área exterior sencilla, sin encuentros salvajes propios."""

    def __init__(self, nombre, layout):
        super().__init__(nombre=nombre, mapa_layout_str=layout)
        self.probabilidad_encuentro = 0


class AreaBosque(BosqueViejoPokemon):
    """El Bosque Verde de la consola con un layout más grande.

    Se conserva ``crear_pokemon_salvaje`` (y con él las probabilidades reales de
    la tabla ``bosqueverde``). Se sobrescriben dos métodos:

    * ``calcular_pokemon_a_salir``: en la consola tiene un ``return "Bulbasaur"``
      de depuración al principio que anula el sorteo. Aquí se ejecuta el sorteo
      ponderado que el propio método define debajo de esa línea.
    * ``calcular_movimientos_pokemon``: la tabla ``pokemon_movimiento`` sólo
      cubre cuatro especies; sin esto, el resto nacería sin movimientos y no
      podría atacar.
    """

    def __init__(self, layout):
        super().__init__()
        self._sustituir_layout(layout)

    def _sustituir_layout(self, layout):
        self.mapa_layout_str = layout.strip()
        self.matriz = [list(fila) for fila in self.mapa_layout_str.split("\n")]
        self.mapa_con_estructuras = [list(fila) for fila in self.matriz]
        self.alto = len(self.matriz)
        self.ancho = len(self.matriz[0]) if self.alto else 0

    def calcular_pokemon_a_salir(self, opciones):
        total = sum(opciones.values())
        if not total:
            return random.choice(list(opciones))
        acumulada = 0.0
        sorteo = random.uniform(0, 1)
        for nombre, probabilidad in opciones.items():
            acumulada += probabilidad / total
            if sorteo <= acumulada:
                return nombre
        return list(opciones)[-1]

    def calcular_movimientos_pokemon(self, id_pokemon, nivel):
        fila = cursor.execute(
            "SELECT tipo1, tipo2 FROM pokemon WHERE id_pokemon = ?", (id_pokemon,)
        ).fetchone()
        tipo1, tipo2 = (fila if fila else ("Normal", None))
        return fabrica.elegir_movimientos(id_pokemon, nivel, tipo1, tipo2)


# =============================================================================
# NPC
# =============================================================================


class Npc:
    """Personaje del mapa con el que se puede hablar."""

    def __init__(self, nombre, tipo_sprite, fila, columna, direccion="abajo",
                 dialogo=(), accion=None, datos=None):
        self.nombre = nombre
        self.tipo_sprite = tipo_sprite
        self.fila = fila
        self.columna = columna
        self.direccion = direccion
        self.dialogo = list(dialogo)
        #: Identificador de la interacción especial ("tienda", "curar", "lider"...)
        self.accion = accion
        #: Información libre asociada (por ejemplo la ficha del líder).
        self.datos = datos or {}
        self.derrotado = False


# =============================================================================
# MAPA
# =============================================================================


class Mapa:
    """Un área jugable: terreno + edificios + NPC + puertas."""

    def __init__(self, clave, titulo, area, edificios=(), npcs=(), puertas=None,
                 interior=False, encuentros=False):
        self.clave = clave
        self.titulo = titulo
        self.area = area
        self.matriz = area.matriz
        self.alto = len(self.matriz)
        self.ancho = len(self.matriz[0]) if self.alto else 0
        self.edificios = list(edificios)
        self.npcs = list(npcs)
        #: ``(fila, columna) -> (clave_mapa, (fila, columna), direccion)``
        self.puertas = dict(puertas or {})
        self.interior = interior
        self.encuentros = encuentros

    # -- Consultas -----------------------------------------------------------
    def tile(self, fila, columna):
        if 0 <= fila < self.alto and 0 <= columna < len(self.matriz[fila]):
            return self.matriz[fila][columna]
        return "#"

    def es_solido(self, fila, columna):
        if not (0 <= fila < self.alto and 0 <= columna < len(self.matriz[fila])):
            return True
        if self.tile(fila, columna) in SOLIDOS:
            return True
        return any(npc.fila == fila and npc.columna == columna for npc in self.npcs)

    def npc_en(self, fila, columna):
        for npc in self.npcs:
            if npc.fila == fila and npc.columna == columna:
                return npc
        return None

    def puerta_en(self, fila, columna):
        return self.puertas.get((fila, columna))

    def es_hierba_alta(self, fila, columna):
        return self.tile(fila, columna) == HIERBA_ALTA


# =============================================================================
# LAYOUTS
# =============================================================================

LAYOUT_PUEBLO = """
##############################
#..f........................f#
#...XXXXX........XXXXX.......#
#...XXXXX........XXXXX.......#
#...XXXXX........XXXXX.......#
#...XXCXX........XXSXX.......#
#.....,.c..........,.........#
#,,,,,,,,,,,,,,,,,,,,,,,,,,,,#
#.....,..............,.......#
<,,,,,,,,,,,,,,,,,,,,,,,,,,,,>
#.....,..............,.......#
#..XXXXXXX.........XXXXX.....#
#..XXXXXXX.........XXXXX.....#
#..XXXXXXX.........XXXXX.....#
#..XXXGXXX.........XXHXX.....#
#.....,..............,.......#
#,,,,,,,,,,,,,,,,,,,,,,,,,,,,#
#..f......................f..#
#..rr..................rr....#
##############################
"""

LAYOUT_BOSQUE = '''
##########################
#........................#
#..####..........####....#
#..####...""""...####....#
#........""""""..........#
#.f.....""""""""........f#
#.......""""""""....#....#
#.......""""""".....#....#
#.......""""""...........#
#,,,,,,,,,,,,,,,,,,,,,,,,>
#........................#
#....####.......####.....#
#....####.""""..####.....#
#.........""""...........#
#..r.....""""""......r...#
#........""""""..........#
#...####...""...####.....#
#...####...........####..#
#.f....................f.#
##########################
'''

LAYOUT_PLAYA = """
########################
#..P...............P...#
#......................#
#....aaaaaaaaaaaa......#
#..aaaaaaaaaaaaaaaa....#
#.aaaaaaaaaaaaaaaaaa...#
#aaaaaaaaaaaaaaaaaaaa..#
#aaaaaaaaaaaaaaaaaaaaa.#
#aaaaaaaaaaaaaaaaaaaaaa#
<aaaaaaaaaaaaaaaaaaaaaa#
#aaaaaaaaaaaaaaaaaaaaaa#
#aaaaaaaaaaaaaaaaaaaaaa#
#~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~#
#~~~~~~~~~~~~~~~~~~~~~~#
########################
"""

LAYOUT_TIENDA = """
|||||||||||||
|EEEE___EEEE|
|___________|
|_mmmmm_____|
|___________|
|___________|
|E_________E|
|___________|
|_____=_____|
|||||D|||||||
"""

LAYOUT_CENTRO = """
|||||||||||||||
|___M_____M___|
|__mmmmmmmmm__|
|_____________|
|_E_________E_|
|_____________|
|_____________|
|_E_________E_|
|_____________|
|______=______|
||||||D||||||||
"""

LAYOUT_SALON = """
|||||||||||||||||||
|_______===_______|
|_i_____===_____i_|
|_________________|
|__===_______===__|
|__===_______===__|
|_________________|
|__===_______===__|
|__===_______===__|
|_________________|
|__===_______===__|
|__===_______===__|
|_i_____________i_|
|_______===_______|
|||||||||D|||||||||
"""


# =============================================================================
# CONSTRUCCIÓN DEL MUNDO
# =============================================================================


class Mundo:
    """Colección de mapas conectados entre sí."""

    def __init__(self, lideres):
        self.mapas = {}
        self._construir(lideres)

    def __getitem__(self, clave):
        return self.mapas[clave]

    def _añadir(self, mapa):
        self.mapas[mapa.clave] = mapa
        return mapa

    def _construir(self, lideres):
        # --- Exteriores -----------------------------------------------------
        pueblo = self._añadir(Mapa(
            clave="pueblo",
            titulo="Pueblo Esmeralda",
            area=AreaGUI("Pueblo Esmeralda", LAYOUT_PUEBLO),
            edificios=[
                ("centro", 4, 2, 5, 4, "P"),
                ("tienda", 17, 2, 5, 4, "$"),
                ("gimnasio", 3, 11, 7, 4, "G"),
                ("casa", 19, 11, 5, 4, ""),
            ],
            npcs=[
                Npc("Aldeano", "aldeano", 8, 12, "abajo", dialogo=[
                    "¡Bienvenido a Pueblo Esmeralda!",
                    "Al oeste está el Bosque Verde: la hierba alta esconde "
                    "Pokémon salvajes.",
                    "Y en el Salón de Líderes, al sur, te esperan los mejores "
                    "entrenadores de la región.",
                ]),
                Npc("Niña", "aldeano", 16, 24, "izquierda", dialogo=[
                    "El Centro Pokémon cura a todo tu equipo gratis.",
                    "¡Y en la tienda venden Ultraballs!",
                ]),
            ],
            puertas={
                (5, 6): ("centro", (9, 6), "arriba"),
                (5, 19): ("tienda", (8, 5), "arriba"),
                (14, 6): ("salon", (13, 9), "arriba"),
                (9, 0): ("bosque", (9, 24), "izquierda"),
                (9, 29): ("playa", (9, 1), "derecha"),
            },
        ))

        self._añadir(Mapa(
            clave="bosque",
            titulo="Bosque Verde",
            area=AreaBosque(LAYOUT_BOSQUE),
            npcs=[
                Npc("Entrenador Bruno", "rival", 7, 3, "derecha",
                    dialogo=["¡Eh, tú! ¿Te atreves a un combate rápido?"],
                    accion="entrenador_bosque"),
            ],
            puertas={(9, 25): ("pueblo", (9, 1), "derecha")},
            encuentros=True,
        ))

        self._añadir(Mapa(
            clave="playa",
            titulo="Playa Perla",
            area=AreaGUI("Playa Perla", LAYOUT_PLAYA),
            npcs=[
                Npc("Pescador", "aldeano", 10, 12, "abajo", dialogo=[
                    "El mar está tranquilo hoy...",
                    "Dicen que Gyarados aparece cuando menos lo esperas.",
                ]),
            ],
            puertas={(9, 0): ("pueblo", (9, 28), "izquierda")},
        ))

        # --- Interiores -----------------------------------------------------
        self._añadir(Mapa(
            clave="tienda",
            titulo="Tienda Pokémon",
            area=AreaGUI("Tienda Pokémon", LAYOUT_TIENDA),
            npcs=[
                Npc("Dependiente", "tendero", 2, 3, "abajo",
                    dialogo=["¡Bienvenido a la Tienda Pokémon!"],
                    accion="tienda"),
            ],
            puertas={(9, 5): ("pueblo", (6, 19), "abajo")},
            interior=True,
        ))

        self._añadir(Mapa(
            clave="centro",
            titulo="Centro Pokémon",
            area=AreaGUI("Centro Pokémon", LAYOUT_CENTRO),
            npcs=[
                Npc("Enfermera Joy", "enfermera", 1, 7, "abajo",
                    dialogo=["¡Bienvenido al Centro Pokémon!"],
                    accion="curar"),
            ],
            puertas={(10, 6): ("pueblo", (6, 6), "abajo")},
            interior=True,
        ))

        # --- Salón de Líderes de Gimnasio -----------------------------------
        posiciones = [(4, 4), (7, 4), (10, 4), (4, 14), (7, 14), (10, 14)]
        npcs_salon = []
        for ficha, (fila, columna) in zip(lideres.LIDERES, posiciones):
            npcs_salon.append(Npc(
                ficha["nombre"], ficha["sprite"], fila, columna,
                "derecha" if columna < 9 else "izquierda",
                dialogo=ficha["dialogo"],
                accion="lider",
                datos=ficha,
            ))
        npcs_salon.append(Npc(
            lideres.CAMPEON["nombre"], lideres.CAMPEON["sprite"], 1, 9, "abajo",
            dialogo=lideres.CAMPEON["dialogo"],
            accion="campeon",
            datos=lideres.CAMPEON,
        ))

        self._añadir(Mapa(
            clave="salon",
            titulo="Salón de Líderes",
            area=AreaGUI("Salón de Líderes", LAYOUT_SALON),
            npcs=npcs_salon,
            puertas={(14, 9): ("pueblo", (15, 6), "abajo")},
            interior=True,
        ))

        return pueblo
