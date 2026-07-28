"""Generación procedural de todo el arte que no son sprites de Pokémon.

Los tiles, edificios y personajes se dibujan aquí por código, píxel a píxel,
para que el juego se vea completo sin depender de ningún archivo externo (y sin
usar material con derechos de autor). Los sprites de Pokémon sí se cargan desde
``assets/pokemon`` si existen; ver ``descargar_sprites.py``.
"""

import random

import pygame

from . import ajustes as A

TILE = A.TILE


def lienzo(ancho, alto, color=None):
    """Crea una superficie con transparencia (o rellena de ``color``)."""
    sup = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    if color is not None:
        sup.fill(color)
    return sup


def desde_arte(arte, paleta, escala=1):
    """Construye una superficie a partir de una lista de filas de caracteres.

    ``arte`` es una lista de cadenas del mismo largo; cada carácter se busca en
    ``paleta`` (un dict ``carácter -> color RGB``). El carácter ``' '`` y
    cualquiera ausente de la paleta quedan transparentes.
    """
    alto = len(arte)
    ancho = len(arte[0])
    sup = lienzo(ancho, alto)
    for y, fila in enumerate(arte):
        for x, caracter in enumerate(fila):
            color = paleta.get(caracter)
            if color is not None:
                sup.set_at((x, y), color)
    if escala != 1:
        sup = pygame.transform.scale(sup, (ancho * escala, alto * escala))
    return sup


def ruido(sup, color, cantidad, semilla, borde=0):
    """Salpica píxeles de ``color`` de forma determinista sobre ``sup``."""
    rng = random.Random(semilla)
    ancho, alto = sup.get_size()
    for _ in range(cantidad):
        x = rng.randrange(borde, ancho - borde)
        y = rng.randrange(borde, alto - borde)
        sup.set_at((x, y), color)
    return sup


# =============================================================================
# TILES DEL MAPA
# =============================================================================


def tile_hierba(variante=0):
    sup = lienzo(TILE, TILE, A.HIERBA)
    ruido(sup, A.HIERBA_OSC, 26, 1000 + variante)
    ruido(sup, A.HIERBA_CLARA, 18, 2000 + variante)
    # Matitas dispersas
    rng = random.Random(3000 + variante)
    for _ in range(3):
        x, y = rng.randrange(1, TILE - 2), rng.randrange(1, TILE - 2)
        sup.set_at((x, y), A.HIERBA_OSC)
        sup.set_at((x + 1, y), A.HIERBA_OSC)
        sup.set_at((x, y + 1), A.HIERBA_OSC)
    return sup


def tile_hierba_alta(fase=0):
    """Mata de hierba alta (zona de encuentros). ``fase`` la mece un píxel."""
    sup = tile_hierba(7)
    oscuro = (44, 100, 28)
    medio = A.HIERBA_ALTA_2
    claro = (128, 208, 96)
    inclinacion = 1 if fase else -1

    # Briznas que sobresalen
    for base_x in (3, 8, 12):
        punta = (base_x + inclinacion, 3)
        brizna = [(base_x - 3, 11), punta, (base_x + 3, 11)]
        pygame.draw.polygon(sup, medio, brizna)
        pygame.draw.polygon(sup, oscuro, brizna, 1)

    # Cuerpo de la mata
    pygame.draw.rect(sup, medio, (1, 9, 14, 7), border_radius=3)
    pygame.draw.rect(sup, claro, (3, 10, 10, 2), border_radius=1)
    pygame.draw.rect(sup, oscuro, (1, 13, 14, 3), border_radius=2)
    pygame.draw.rect(sup, oscuro, (1, 9, 14, 7), 1, border_radius=3)
    return sup


def tile_arbol():
    sup = tile_hierba(9)
    copa = A.ARBOL_COPA
    copa2 = A.ARBOL_COPA_2
    copa3 = A.ARBOL_COPA_3
    # Tronco
    for y in range(11, TILE):
        for x in (7, 8):
            sup.set_at((x, y), A.ARBOL_TRONCO)
        sup.set_at((6, y), (72, 48, 24))
    # Copa redondeada
    centro_x, centro_y, radio = 8, 7, 7
    for y in range(TILE):
        for x in range(TILE):
            dx, dy = x - centro_x, y - centro_y
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= radio:
                if dist > radio - 1.6:
                    sup.set_at((x, y), copa)
                elif dx + dy < -2:
                    sup.set_at((x, y), copa3)
                else:
                    sup.set_at((x, y), copa2)
    ruido(sup, copa, 14, 4242, borde=3)
    return sup


def tile_palmera():
    sup = tile_arena()
    tronco = (152, 112, 64)
    hoja = (56, 152, 64)
    hoja2 = (88, 192, 88)
    for i, y in enumerate(range(5, TILE)):
        x = 8 + (i // 4)
        sup.set_at((x, y), tronco)
        sup.set_at((x - 1, y), (112, 80, 48))
    for dx, dy in [(-6, 3), (-5, 2), (-4, 1), (-3, 1), (6, 3), (5, 2), (4, 1),
                   (3, 1), (-2, -2), (-1, -3), (1, -3), (2, -2), (0, -3)]:
        x, y = 8 + dx, 5 + dy
        if 0 <= x < TILE and 0 <= y < TILE:
            sup.set_at((x, y), hoja if dx % 2 else hoja2)
            if 0 <= y + 1 < TILE:
                sup.set_at((x, y + 1), hoja)
    for x in range(4, 13):
        sup.set_at((x, 3), hoja)
        sup.set_at((x, 4), hoja2)
    return sup


def tile_agua(fase=0):
    sup = lienzo(TILE, TILE, A.AGUA)
    ruido(sup, A.AGUA_2, 30, 5000 + fase)
    # Ondas horizontales desplazadas según la fase
    for y in (3, 9, 13):
        inicio = (fase * 4 + y) % TILE
        for i in range(5):
            x = (inicio + i) % TILE
            sup.set_at((x, y), A.AGUA_3)
        for i in range(3):
            x = (inicio + 8 + i) % TILE
            sup.set_at((x, y + 1 if y + 1 < TILE else y), A.AGUA_2)
    return sup


def tile_arena():
    sup = lienzo(TILE, TILE, A.ARENA)
    ruido(sup, A.ARENA_2, 22, 6001)
    ruido(sup, (248, 232, 176), 12, 6002)
    return sup


def tile_camino():
    sup = lienzo(TILE, TILE, A.CAMINO)
    ruido(sup, A.CAMINO_2, 16, 7001)
    ruido(sup, (232, 216, 184), 14, 7002)
    # Algunos guijarros sueltos, sin marcar la cuadrícula
    rng = random.Random(7003)
    for _ in range(3):
        x, y = rng.randrange(1, TILE - 2), rng.randrange(1, TILE - 2)
        sup.set_at((x, y), A.CAMINO_2)
        sup.set_at((x + 1, y), A.CAMINO_2)
        sup.set_at((x, y + 1), (168, 140, 104))
    return sup


def tile_roca():
    sup = tile_hierba(11)
    for y in range(3, TILE - 1):
        ancho = min(y - 1, TILE - 2 - y + 8, 12)
        for x in range(8 - ancho // 2, 8 + ancho // 2):
            if 0 <= x < TILE:
                sup.set_at((x, y), A.ROCA if (x + y) % 5 else A.ROCA_2)
    for x in range(4, 12):
        sup.set_at((x, TILE - 1), A.ROCA_2)
    ruido(sup, A.ROCA_2, 10, 8001, borde=4)
    return sup


def tile_flores(color=None):
    sup = tile_hierba(13)
    color = color or A.FLOR_ROJA
    for cx, cy in [(4, 5), (11, 9), (7, 12)]:
        sup.set_at((cx, cy), A.FLOR_AMAR)
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            x, y = cx + dx, cy + dy
            if 0 <= x < TILE and 0 <= y < TILE:
                sup.set_at((x, y), color)
    return sup


def tile_valla():
    sup = tile_hierba(15)
    for x in range(TILE):
        sup.set_at((x, 6), A.MADERA)
        sup.set_at((x, 7), A.MADERA_2)
        sup.set_at((x, 10), A.MADERA)
        sup.set_at((x, 11), A.MADERA_2)
    for y in range(3, TILE):
        sup.set_at((7, y), A.MADERA)
        sup.set_at((8, y), A.MADERA_2)
    return sup


def tile_suelo_interior():
    sup = lienzo(TILE, TILE, A.SUELO_INT)
    for x in range(TILE):
        sup.set_at((x, 0), A.SUELO_INT_2)
        sup.set_at((x, TILE - 1), A.SUELO_INT_2)
    for y in range(TILE):
        sup.set_at((0, y), A.SUELO_INT_2)
        sup.set_at((TILE - 1, y), A.SUELO_INT_2)
    ruido(sup, A.SUELO_INT_2, 6, 9001, borde=2)
    return sup


def tile_alfombra():
    sup = lienzo(TILE, TILE, A.ALFOMBRA)
    for x in range(TILE):
        sup.set_at((x, 0), A.ALFOMBRA_2)
        sup.set_at((x, TILE - 1), A.ALFOMBRA_2)
    ruido(sup, A.ALFOMBRA_2, 8, 9002, borde=2)
    return sup


def tile_pared_interior():
    sup = lienzo(TILE, TILE, A.PARED)
    for y in range(TILE):
        for x in range(TILE):
            if y % 8 == 0 or (x + (8 if (y // 8) % 2 else 0)) % 16 == 0:
                sup.set_at((x, y), A.PARED_2)
    return sup


def tile_mostrador():
    sup = lienzo(TILE, TILE, A.MOSTRADOR)
    for x in range(TILE):
        sup.set_at((x, 0), (216, 176, 120))
        sup.set_at((x, 1), (216, 176, 120))
        sup.set_at((x, TILE - 1), A.MOSTRADOR_2)
        sup.set_at((x, TILE - 2), A.MOSTRADOR_2)
    for y in range(2, TILE - 2):
        sup.set_at((0, y), A.MOSTRADOR_2)
        sup.set_at((TILE - 1, y), A.MOSTRADOR_2)
    return sup


def tile_puerta(color_marco=A.MADERA):
    sup = tile_pared_interior()
    for y in range(2, TILE):
        for x in range(3, 13):
            sup.set_at((x, y), (96, 64, 32) if 4 <= x <= 11 and y >= 3 else color_marco)
    sup.set_at((10, 9), (248, 216, 96))
    sup.set_at((10, 10), (248, 216, 96))
    return sup


def tile_escaleras():
    sup = lienzo(TILE, TILE, (176, 176, 192))
    for y in range(0, TILE, 4):
        for x in range(TILE):
            sup.set_at((x, y), (112, 112, 128))
            if y + 1 < TILE:
                sup.set_at((x, y + 1), (208, 208, 224))
    return sup


def tile_maquina_curacion():
    sup = lienzo(TILE, TILE, (208, 208, 224))
    for x in range(TILE):
        sup.set_at((x, 0), (144, 144, 168))
        sup.set_at((x, TILE - 1), (112, 112, 136))
    for y in range(TILE):
        sup.set_at((0, y), (144, 144, 168))
        sup.set_at((TILE - 1, y), (144, 144, 168))
    for i, cx in enumerate((4, 8, 12)):
        for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1)]:
            x, y = cx + dx - 1, 6 + dy
            if 0 <= x < TILE and 0 <= y < TILE:
                sup.set_at((x, y), (232, 88, 80) if i != 1 else (248, 248, 248))
    return sup


def tile_estante():
    sup = lienzo(TILE, TILE, A.MADERA_2)
    for y in (2, 8, 14):
        for x in range(TILE):
            sup.set_at((x, y), A.MADERA)
    colores = [(232, 88, 80), (96, 200, 248), (120, 200, 80), (248, 208, 48)]
    rng = random.Random(1234)
    for y in (3, 9):
        for x in range(1, TILE - 1, 3):
            color = rng.choice(colores)
            for dy in range(4):
                for dx in range(2):
                    if y + dy < TILE and x + dx < TILE:
                        sup.set_at((x + dx, y + dy), color)
    return sup


def tile_cartel():
    sup = tile_hierba(17)
    for y in range(9, TILE):
        sup.set_at((7, y), A.MADERA_2)
        sup.set_at((8, y), A.MADERA_2)
    for y in range(2, 10):
        for x in range(2, 14):
            sup.set_at((x, y), A.MADERA if 2 < x < 13 and 2 < y < 9 else A.MADERA_2)
    for y in (4, 6):
        for x in range(4, 12):
            sup.set_at((x, y), (232, 216, 184))
    return sup


def tile_estatua():
    sup = tile_suelo_interior()
    for y in range(4, 14):
        ancho = 6 if y > 11 else 4
        for x in range(8 - ancho // 2, 8 + ancho // 2):
            sup.set_at((x, y), (176, 176, 192) if (x + y) % 3 else (136, 136, 152))
    for x in range(4, 12):
        sup.set_at((x, 14), (112, 112, 128))
        sup.set_at((x, 15), (96, 96, 112))
    for dx in (-2, 2):
        sup.set_at((8 + dx, 5), (96, 96, 112))
    return sup


# =============================================================================
# EDIFICIOS (sprites compuestos, en tiles)
# =============================================================================


def edificio(tipo, ancho_tiles, alto_tiles, letra=""):
    """Dibuja un edificio completo de ``ancho_tiles`` x ``alto_tiles``."""
    techos = {
        "tienda": (A.TECHO_TIENDA, A.TECHO_TIENDA_2),
        "centro": (A.TECHO_CENTRO, A.TECHO_CENTRO_2),
        "gimnasio": (A.TECHO_GIMNASIO, A.TECHO_GIMNASIO_2),
        "casa": (A.TECHO_CASA, A.TECHO_CASA_2),
    }
    techo, techo_osc = techos.get(tipo, techos["casa"])

    ancho = ancho_tiles * TILE
    alto = alto_tiles * TILE
    sup = lienzo(ancho, alto)

    alto_techo = max(TILE, alto - TILE * 2)
    # Cuerpo (paredes)
    pygame.draw.rect(sup, A.PARED, (0, alto_techo, ancho, alto - alto_techo))
    pygame.draw.rect(sup, A.PARED_2, (0, alto_techo, ancho, 2))
    pygame.draw.rect(sup, A.PARED_2, (0, alto - 2, ancho, 2))
    pygame.draw.rect(sup, A.PARED_2, (0, alto_techo, 2, alto - alto_techo))
    pygame.draw.rect(sup, A.PARED_2, (ancho - 2, alto_techo, 2, alto - alto_techo))

    # Techo con alero
    pygame.draw.rect(sup, techo, (0, 0, ancho, alto_techo))
    for y in range(0, alto_techo, 4):
        pygame.draw.rect(sup, techo_osc, (0, y, ancho, 1))
    pygame.draw.rect(sup, techo_osc, (0, alto_techo - 4, ancho, 4))
    pygame.draw.rect(sup, (255, 255, 255, 60), (0, 0, ancho, 2))

    # Ventanas
    y_ventana = alto_techo + 5
    for i in range(1, ancho_tiles):
        if i == ancho_tiles // 2:
            continue
        x = i * TILE - 5
        if 0 < x < ancho - 10 and y_ventana + 8 < alto:
            pygame.draw.rect(sup, (96, 176, 232), (x, y_ventana, 10, 8))
            pygame.draw.rect(sup, (56, 96, 144), (x, y_ventana, 10, 8), 1)
            pygame.draw.rect(sup, (176, 224, 248), (x + 1, y_ventana + 1, 4, 3))

    # Cartel con la inicial del edificio
    if letra:
        fuente = pygame.font.SysFont("couriernew", 12, bold=True)
        texto = fuente.render(letra, False, A.BLANCO)
        marco = pygame.Rect(ancho // 2 - 9, max(2, alto_techo // 2 - 8), 18, 16)
        pygame.draw.rect(sup, techo_osc, marco)
        pygame.draw.rect(sup, A.BLANCO, marco, 1)
        sup.blit(texto, texto.get_rect(center=marco.center))

    return sup


def toldo(ancho_tiles):
    """Pequeño toldo a rayas para la entrada de la tienda."""
    ancho = ancho_tiles * TILE
    sup = lienzo(ancho, 8)
    for x in range(ancho):
        color = (240, 240, 232) if (x // 4) % 2 else (216, 72, 64)
        pygame.draw.line(sup, color, (x, 0), (x, 7))
    pygame.draw.rect(sup, (160, 48, 40), (0, 6, ancho, 2))
    return sup


# =============================================================================
# PERSONAJES
# =============================================================================

#: Paletas de personaje: (piel, pelo, ropa, ropa oscura, detalle)
PALETAS_PERSONAJE = {
    "jugador": ((248, 208, 168), (72, 48, 32), (232, 72, 64), (168, 48, 44), (248, 248, 248)),
    "enfermera": ((248, 208, 168), (240, 152, 168), (248, 248, 248), (208, 208, 216), (232, 88, 80)),
    "tendero": ((248, 208, 168), (56, 48, 40), (96, 144, 216), (64, 104, 168), (248, 248, 248)),
    "aldeano": ((240, 200, 160), (120, 80, 48), (120, 200, 120), (80, 152, 88), (248, 216, 96)),
    "lider_planta": ((248, 208, 168), (56, 120, 48), (120, 200, 80), (72, 152, 56), (248, 248, 200)),
    "lider_fuego": ((248, 208, 168), (200, 72, 40), (240, 128, 48), (192, 80, 32), (248, 232, 176)),
    "lider_agua": ((248, 208, 168), (56, 88, 160), (104, 144, 240), (64, 96, 184), (200, 232, 248)),
    "lider_electrico": ((248, 208, 168), (216, 176, 48), (248, 208, 48), (200, 160, 40), (72, 72, 88)),
    "lider_psiquico": ((248, 208, 168), (168, 64, 128), (248, 88, 136), (192, 56, 104), (248, 232, 248)),
    "lider_dragon": ((240, 200, 160), (64, 40, 120), (112, 56, 248), (72, 40, 176), (248, 208, 96)),
    "lider_hielo": ((248, 216, 184), (152, 200, 216), (152, 216, 216), (104, 168, 184), (248, 248, 248)),
    "lider_lucha": ((232, 184, 136), (48, 40, 32), (192, 48, 40), (144, 32, 28), (248, 232, 176)),
    "rival": ((248, 208, 168), (176, 120, 48), (88, 88, 112), (56, 56, 80), (232, 72, 64)),
}

ANCHO_PERSONAJE = 16
ALTO_PERSONAJE = 22


def personaje(tipo="jugador", direccion="abajo", frame=0):
    """Dibuja un personaje de overworld de 16x22 px.

    ``direccion`` ∈ {abajo, arriba, izquierda, derecha};
    ``frame`` ∈ {0 (quieto), 1 (paso izq.), 2 (paso der.)}.
    """
    piel, pelo, ropa, ropa_osc, detalle = PALETAS_PERSONAJE.get(
        tipo, PALETAS_PERSONAJE["aldeano"]
    )
    sup = lienzo(ANCHO_PERSONAJE, ALTO_PERSONAJE)
    contorno = (40, 32, 48)

    balanceo = 0 if frame == 0 else (-1 if frame == 1 else 1)

    # --- Piernas
    y_pierna = 17
    izq_x, der_x = 5, 9
    if frame == 1:
        izq_x -= 1
    elif frame == 2:
        der_x += 1
    pygame.draw.rect(sup, ropa_osc, (izq_x, y_pierna, 2, 4))
    pygame.draw.rect(sup, ropa_osc, (der_x, y_pierna, 2, 4))
    pygame.draw.rect(sup, contorno, (izq_x, ALTO_PERSONAJE - 1, 2, 1))
    pygame.draw.rect(sup, contorno, (der_x, ALTO_PERSONAJE - 1, 2, 1))

    # --- Torso
    pygame.draw.rect(sup, ropa, (4, 11 + max(0, balanceo), 8, 7))
    pygame.draw.rect(sup, ropa_osc, (4, 16, 8, 2))
    pygame.draw.rect(sup, contorno, (3, 11, 1, 7))
    pygame.draw.rect(sup, contorno, (12, 11, 1, 7))

    # --- Brazos
    pygame.draw.rect(sup, ropa, (2, 12, 2, 4))
    pygame.draw.rect(sup, ropa, (12, 12, 2, 4))
    pygame.draw.rect(sup, piel, (2, 16, 2, 2))
    pygame.draw.rect(sup, piel, (12, 16, 2, 2))

    # --- Cabeza
    y_cabeza = 2 + (1 if frame == 2 else 0)
    pygame.draw.rect(sup, piel, (4, y_cabeza + 2, 8, 8))
    pygame.draw.rect(sup, contorno, (3, y_cabeza + 3, 1, 6))
    pygame.draw.rect(sup, contorno, (12, y_cabeza + 3, 1, 6))
    pygame.draw.rect(sup, contorno, (4, y_cabeza + 10, 8, 1))

    # --- Pelo / gorra según dirección
    if direccion == "arriba":
        pygame.draw.rect(sup, pelo, (3, y_cabeza, 10, 8))
        pygame.draw.rect(sup, detalle, (5, y_cabeza + 8, 6, 1))
    else:
        pygame.draw.rect(sup, pelo, (3, y_cabeza, 10, 4))
        pygame.draw.rect(sup, detalle, (3, y_cabeza + 3, 10, 1))
        if direccion == "abajo":
            pygame.draw.rect(sup, contorno, (5, y_cabeza + 5, 2, 2))
            pygame.draw.rect(sup, contorno, (9, y_cabeza + 5, 2, 2))
            sup.set_at((6, y_cabeza + 5), (248, 248, 248))
            sup.set_at((10, y_cabeza + 5), (248, 248, 248))
            pygame.draw.rect(sup, (216, 152, 136), (7, y_cabeza + 8, 2, 1))
        elif direccion == "izquierda":
            pygame.draw.rect(sup, contorno, (4, y_cabeza + 5, 2, 2))
            pygame.draw.rect(sup, pelo, (9, y_cabeza + 4, 4, 3))
        elif direccion == "derecha":
            pygame.draw.rect(sup, contorno, (10, y_cabeza + 5, 2, 2))
            pygame.draw.rect(sup, pelo, (3, y_cabeza + 4, 4, 3))

    return sup


def personaje_batalla(tipo="jugador", escala=3):
    """Versión grande del personaje, para la intro de los combates."""
    base = personaje(tipo, "derecha" if tipo == "jugador" else "izquierda", 0)
    return pygame.transform.scale(
        base, (ANCHO_PERSONAJE * escala, ALTO_PERSONAJE * escala)
    )


# =============================================================================
# SPRITE DE POKÉMON POR DEFECTO
# =============================================================================


def pokemon_placeholder(nombre, tipo1="", tamano=64, de_espaldas=False):
    """Silueta genérica cuando no hay PNG del Pokémon en ``assets/pokemon``.

    No pretende parecerse al Pokémon real: es una criatura estilizada cuyo color
    depende del tipo y cuya forma varía de forma determinista con el nombre,
    para que cada especie se distinga de un vistazo.
    """
    sup = lienzo(tamano, tamano)
    rng = random.Random(sum(ord(c) for c in nombre or "?"))

    base = A.color_tipo(tipo1)
    claro = tuple(min(255, c + 48) for c in base)
    oscuro = tuple(max(0, c - 56) for c in base)
    contorno = tuple(max(0, c - 96) for c in base)

    cx = tamano // 2
    radio_cuerpo = tamano // 3
    cy = tamano - radio_cuerpo - tamano // 8

    # Cuerpo
    pygame.draw.circle(sup, contorno, (cx, cy), radio_cuerpo)
    pygame.draw.circle(sup, base, (cx, cy), radio_cuerpo - 2)
    pygame.draw.circle(sup, claro, (cx - radio_cuerpo // 3, cy - radio_cuerpo // 3),
                       radio_cuerpo // 2)
    pygame.draw.circle(sup, oscuro, (cx, cy + radio_cuerpo // 3), radio_cuerpo // 2)
    pygame.draw.circle(sup, base, (cx, cy + radio_cuerpo // 4), radio_cuerpo // 2)

    # Cabeza
    radio_cabeza = int(radio_cuerpo * 0.72)
    hy = cy - radio_cuerpo - radio_cabeza // 2 + 4
    pygame.draw.circle(sup, contorno, (cx, hy), radio_cabeza)
    pygame.draw.circle(sup, base, (cx, hy), radio_cabeza - 2)
    pygame.draw.circle(sup, claro, (cx - radio_cabeza // 3, hy - radio_cabeza // 3),
                       radio_cabeza // 3)

    # Orejas / cuernos (varían con el nombre)
    estilo = rng.randrange(3)
    for lado in (-1, 1):
        px = cx + lado * radio_cabeza // 2
        if estilo == 0:
            pygame.draw.polygon(sup, base, [
                (px, hy - radio_cabeza + 2),
                (px + lado * 6, hy - radio_cabeza - 8),
                (px + lado * 8, hy - radio_cabeza + 4),
            ])
        elif estilo == 1:
            pygame.draw.circle(sup, base, (px + lado * 3, hy - radio_cabeza + 2), 5)
            pygame.draw.circle(sup, oscuro, (px + lado * 3, hy - radio_cabeza + 2), 2)
        else:
            pygame.draw.rect(sup, base, (px - 2, hy - radio_cabeza - 6, 4, 10))

    # Patas
    for lado in (-1, 1):
        pygame.draw.ellipse(sup, oscuro, (cx + lado * radio_cuerpo // 2 - 6,
                                          cy + radio_cuerpo - 6, 12, 10))

    if not de_espaldas:
        # Ojos y boca
        for lado in (-1, 1):
            ex = cx + lado * radio_cabeza // 2
            pygame.draw.circle(sup, (248, 248, 248), (ex, hy - 2), 4)
            pygame.draw.circle(sup, (32, 32, 48), (ex + lado, hy - 2), 2)
        pygame.draw.arc(sup, (32, 32, 48),
                        (cx - 6, hy + 2, 12, 8), 3.5, 6.0, 1)
    else:
        pygame.draw.circle(sup, oscuro, (cx, hy), radio_cabeza - 4, 2)

    return sup
