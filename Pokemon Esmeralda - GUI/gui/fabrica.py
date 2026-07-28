"""Fábrica de Pokémon y entrenadores para la GUI.

Reutiliza las clases de dominio de la consola (:class:`Pokemon`,
:class:`Movimiento`, :class:`Estado`) y la misma base de datos. Existe por un
motivo concreto: la tabla ``pokemon_movimiento`` sólo tiene movimientos por
nivel para cuatro especies, así que cualquier otro Pokémon nacería con los
cuatro huecos vacíos y no podría atacar. Aquí se completa el moveset con
movimientos coherentes con su tipo.
"""

import random

from .consola import Estado, Movimiento, Pokemon, Entrenador, Mochila, cursor

#: Movimiento "vacío" de la base de datos (id 1): nombre "", potencia 0.
ID_MOVIMIENTO_VACIO = 1
#: Arañazo, el comodín físico de tipo Normal.
ID_MOVIMIENTO_BASICO = 8


# =============================================================================
# MOVIMIENTOS
# =============================================================================


def crear_movimiento(id_movimiento):
    """Instancia un :class:`Movimiento` (con su efecto secundario) por id."""
    datos = cursor.execute(
        "SELECT * FROM movimiento WHERE id_movimiento = ?", (id_movimiento,)
    ).fetchone()
    efecto = cursor.execute(
        "SELECT * FROM estado WHERE id_estado = ?", (datos[-1],)
    ).fetchone()
    return Movimiento(*datos[1:-1], Estado(*efecto[1:]))


def _ids_por_nivel(id_pokemon, nivel):
    """Movimientos que la especie aprende hasta ``nivel`` (igual que la consola)."""
    filas = cursor.execute(
        "SELECT id_movimiento FROM pokemon_movimiento "
        "WHERE id_pokemon = ? AND nivel <= ?",
        (id_pokemon, nivel),
    ).fetchall()
    return [f[0] for f in filas]


def _ids_por_tipo(tipo1, tipo2=None):
    """Movimientos reales cuyo tipo coincide con el del Pokémon, y los Normal."""
    tipos = [t for t in (tipo1, tipo2) if t]
    ids = []
    for tipo in tipos:
        filas = cursor.execute(
            "SELECT id_movimiento FROM movimiento "
            "WHERE LOWER(tipo) = LOWER(?) AND potencia > 0",
            (tipo,),
        ).fetchall()
        ids.extend(f[0] for f in filas)
    filas = cursor.execute(
        "SELECT id_movimiento FROM movimiento "
        "WHERE LOWER(tipo) = 'normal' AND potencia > 0"
    ).fetchall()
    ids.extend(f[0] for f in filas)
    return ids


def elegir_movimientos(id_pokemon, nivel, tipo1, tipo2=None, ids_forzados=None):
    """Devuelve exactamente cuatro :class:`Movimiento` utilizables.

    Prioridad: ``ids_forzados`` -> movimientos por nivel -> movimientos del tipo
    -> Arañazo -> movimiento vacío.
    """
    if ids_forzados:
        elegidos = list(ids_forzados)[:4]
    else:
        candidatos = _ids_por_nivel(id_pokemon, nivel)
        random.shuffle(candidatos)
        elegidos = candidatos[:4]
        if len(elegidos) < 4:
            extra = [i for i in _ids_por_tipo(tipo1, tipo2) if i not in elegidos]
            random.shuffle(extra)
            elegidos.extend(extra[: 4 - len(elegidos)])
    if not elegidos:
        elegidos = [ID_MOVIMIENTO_BASICO]
    while len(elegidos) < 4:
        elegidos.append(ID_MOVIMIENTO_VACIO)
    return [crear_movimiento(i) for i in elegidos]


# =============================================================================
# POKÉMON
# =============================================================================


def datos_pokemon(nombre):
    """Fila completa de la tabla ``pokemon`` para ``nombre``."""
    fila = cursor.execute(
        "SELECT * FROM pokemon WHERE nombre = ?", (nombre,)
    ).fetchone()
    if fila is None:
        raise ValueError(f"No existe el Pokémon '{nombre}' en la base de datos")
    return fila


def crear_pokemon(nombre, nivel=5, ids_movimientos=None):
    """Crea un :class:`Pokemon` listo para combatir."""
    fila = datos_pokemon(nombre)
    id_pokemon, tipo1, tipo2 = fila[0], fila[9], fila[10]
    movimientos = elegir_movimientos(id_pokemon, nivel, tipo1, tipo2,
                                     ids_movimientos)
    return Pokemon(*fila[1:15], *movimientos, nivel)


def crear_hueco():
    """Pokémon 'vacío' (especie ``NINE``) que representa un slot libre."""
    return crear_pokemon("", 1, ids_movimientos=[ID_MOVIMIENTO_VACIO] * 4)


def rellenar_equipo(pokemones):
    """Completa una lista hasta seis miembros con huecos."""
    equipo = list(pokemones)[:6]
    while len(equipo) < 6:
        equipo.append(crear_hueco())
    return equipo


# =============================================================================
# ENTRENADORES
# =============================================================================


def crear_entrenador(nombre, dinero, edad, estatus, pokemones, mochila=None):
    """Crea un :class:`Entrenador` con su equipo ya completado a seis slots."""
    return Entrenador(nombre, dinero, edad, estatus, mochila or Mochila(),
                      *rellenar_equipo(pokemones))


def consumir_objeto(mochila, objeto, cantidad=1):
    """Descuenta unidades de un objeto del bolsillo que le corresponde.

    ``Mochila.usar_objeto`` y ``Mochila.tirar`` sólo recorren
    ``bolsilloAbierto``, que en la consola se cambia desde los menús. Aquí se
    apunta al bolsillo correcto antes de descontar, igual que hace
    ``guardar_objeto``.
    """
    mochila.bolsilloAbierto = (mochila.bolsilloDePokeBalls
                               if objeto.getTipo() == "pokéball"
                               else mochila.bolsilloDeMedicina)
    mochila.usar_objeto(objeto, cantidad)


def curar_equipo(entrenador):
    """Restaura PS, PP y estados de todo el equipo (Centro Pokémon)."""
    from .consola import es_hueco, estado_normal

    for pokemon in entrenador.equipo_Pokemon:
        if es_hueco(pokemon):
            continue
        pokemon.setPs(pokemon.getMps())
        pokemon.setEstado(estado_normal())
        for movimiento in pokemon.slotsDeMovimientos:
            movimiento.setPP(movimiento.getMPP())
