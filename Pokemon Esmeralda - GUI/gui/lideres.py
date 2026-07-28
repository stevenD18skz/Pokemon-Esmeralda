"""Salón de Líderes de Gimnasio: fichas de los rivales y su construcción.

La consola sólo tiene un rival en la base de datos (``Lance``, en la tabla
``campeon``), así que el campeón se crea con ``crear_oponente`` —lógica original
intacta— y los seis líderes se montan aquí con :mod:`gui.fabrica`, sin tocar la
base de datos ni añadirle filas.
"""

from . import fabrica
from .consola import crear_oponente

#: Fichas de los seis líderes, en orden de dificultad creciente.
LIDERES = [
    {
        "id": "erika",
        "nombre": "Erika",
        "sprite": "lider_planta",
        "especialidad": "Planta",
        "insignia": "Hoja",
        "equipo": [("Chikorita", 38), ("Snivy", 40), ("Ivysaur", 42)],
        "premio": 1500,
        "dialogo": [
            "Soy Erika, y las plantas obedecen a quien tiene paciencia.",
            "¿Tienes tú esa paciencia? Demuéstramelo.",
        ],
        "victoria": ["Tus Pokémon crecen fuertes... Te has ganado la Hoja."],
        "derrota": ["El jardín sigue siendo mío. Vuelve cuando estés listo."],
    },
    {
        "id": "marina",
        "nombre": "Marina",
        "sprite": "lider_agua",
        "especialidad": "Agua",
        "insignia": "Marea",
        "equipo": [("Totodile", 40), ("Piplup", 42), ("Oshawott", 44)],
        "premio": 2000,
        "dialogo": [
            "La corriente decide quién avanza y quién se hunde.",
            "¡Veamos hacia dónde te lleva a ti!",
        ],
        "victoria": ["Nadaste contra la corriente. La Marea es tuya."],
        "derrota": ["El mar no perdona los descuidos. Inténtalo otra vez."],
    },
    {
        "id": "flannery",
        "nombre": "Flannery",
        "sprite": "lider_fuego",
        "especialidad": "Fuego",
        "insignia": "Brasa",
        "equipo": [("Cyndaquil", 42), ("Tepig", 44), ("Scorbunny", 46)],
        "premio": 2500,
        "dialogo": [
            "¡Mis Pokémon arden con el espíritu de este gimnasio!",
            "¡No te quedes ahí parado, que te vas a chamuscar!",
        ],
        "victoria": ["¡Vaya! Apagaste mi llama. Toma la Brasa."],
        "derrota": ["¡Ja! Todavía te falta calor. Entrena más."],
    },
    {
        "id": "winona",
        "nombre": "Winona",
        "sprite": "lider_psiquico",
        "especialidad": "Volador",
        "insignia": "Pluma",
        "equipo": [("Rowlet", 44), ("Fennekin", 46), ("Gyarados", 48)],
        "premio": 3000,
        "dialogo": [
            "El cielo pertenece a quien no teme caer.",
            "Elévate conmigo... si puedes.",
        ],
        "victoria": ["Volaste más alto que yo. La Pluma es tuya."],
        "derrota": ["Aún tienes los pies demasiado pegados al suelo."],
    },
    {
        "id": "koga",
        "nombre": "Koga",
        "sprite": "lider_lucha",
        "especialidad": "Mixto",
        "insignia": "Niebla",
        "equipo": [("Froakie", 46), ("Grookey", 48), ("Litten", 50)],
        "premio": 3500,
        "dialogo": [
            "El combate es un arte de sombras y engaños.",
            "Aprende a leer lo que no ves.",
        ],
        "victoria": ["Impresionante. Nada se escapa a tus ojos. Toma la Niebla."],
        "derrota": ["Te has dejado engañar. Medita sobre ello."],
    },
    {
        "id": "drake",
        "nombre": "Drake",
        "sprite": "lider_dragon",
        "especialidad": "Dragón",
        "insignia": "Colmillo",
        "equipo": [("Dragonair", 50), ("Salamence", 52), ("Garchomp", 54)],
        "premio": 5000,
        "dialogo": [
            "Los dragones sólo respetan la fuerza auténtica.",
            "Yo soy el último obstáculo antes del campeón.",
        ],
        "victoria": ["¡Magnífico! El Colmillo es tuyo. Ve a por Lance."],
        "derrota": ["Los dragones aún no te reconocen. Regresa más fuerte."],
    },
]

#: El campeón sale directamente de la tabla ``campeon`` de la base de datos.
CAMPEON = {
    "id": "lance",
    "nombre": "Lance",
    "sprite": "lider_dragon",
    "especialidad": "Dragón",
    "insignia": "Campeón",
    "equipo": None,          # se construye con crear_oponente
    "premio": 10000,
    "dialogo": [
        "Así que has llegado hasta aquí...",
        "Soy Lance, campeón de la liga Johto.",
        "Derrota a los seis líderes antes de retarme. Ésas son las reglas.",
    ],
    "dialogo_reto": [
        "Seis insignias. Nada mal.",
        "Pero el título de campeón no se regala. ¡Adelante!",
    ],
    "victoria": [
        "No me lo puedo creer...",
        "Has vencido a mis dragones. Eres el nuevo campeón del mundo.",
    ],
    "derrota": ["Todavía no. Vuelve cuando tu equipo esté a la altura."],
}


def construir_entrenador(ficha):
    """Crea el :class:`Entrenador` correspondiente a una ficha de líder."""
    if ficha["equipo"] is None:
        # El campeón vive en la base de datos: se usa la lógica de la consola.
        return crear_oponente(ficha["nombre"])
    equipo = [fabrica.crear_pokemon(nombre, nivel)
              for nombre, nivel in ficha["equipo"]]
    return fabrica.crear_entrenador(
        ficha["nombre"], ficha["premio"], 25,
        f"Líder de gimnasio ({ficha['especialidad']})", equipo)


def entrenador_bosque():
    """El entrenador suelto que patrulla el Bosque Verde."""
    equipo = [fabrica.crear_pokemon("Treecko", 30),
              fabrica.crear_pokemon("Squirtle", 30)]
    return fabrica.crear_entrenador("Bruno", 800, 17, "Entrenador", equipo)
