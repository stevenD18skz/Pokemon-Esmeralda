"""Componentes de interfaz reutilizables con estética Game Boy Advance."""

import pygame

from . import ajustes as A
from .recursos import recursos


# =============================================================================
# PANELES Y TEXTO
# =============================================================================


def panel(destino, rect, color=A.UI_FONDO, borde=A.UI_BORDE, radio=3):
    """Caja con doble borde, como los menús de los juegos originales."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(destino, borde, rect, border_radius=radio)
    pygame.draw.rect(destino, color, rect.inflate(-4, -4), border_radius=max(1, radio - 1))
    pygame.draw.rect(destino, A.UI_BORDE_2, rect.inflate(-2, -2), 1,
                     border_radius=max(1, radio - 1))
    return rect


def panel_oscuro(destino, rect, radio=3):
    """Variante oscura, para cabeceras y etiquetas."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(destino, A.UI_BORDE, rect, border_radius=radio)
    pygame.draw.rect(destino, (56, 56, 76), rect.inflate(-4, -4),
                     border_radius=max(1, radio - 1))
    return rect


def escribir(destino, texto, pos, tamano=10, color=A.UI_TEXTO, negrita=False,
             centrado=False, sombra=None):
    """Dibuja una línea de texto y devuelve su rectángulo."""
    sup = recursos.texto(texto, tamano, color, negrita)
    rect = sup.get_rect()
    if centrado:
        rect.center = pos
    else:
        rect.topleft = pos
    if sombra is not None:
        destino.blit(recursos.texto(texto, tamano, sombra, negrita),
                     rect.move(1, 1))
    destino.blit(sup, rect)
    return rect


def ajustar_texto(texto, ancho_px, tamano=10):
    """Parte ``texto`` en líneas que quepan en ``ancho_px``."""
    fuente = recursos.fuente(tamano)
    lineas = []
    for parrafo in str(texto).split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = f"{actual} {palabra}".strip()
            if fuente.size(prueba)[0] <= ancho_px or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    return lineas


# =============================================================================
# CUADRO DE DIÁLOGO
# =============================================================================


class CuadroTexto:
    """Cuadro de mensajes con efecto de máquina de escribir.

    Uso típico::

        cuadro.mostrar("¡Un Bulbasaur salvaje apareció!")
        ...
        if cuadro.terminado and se_pulso_aceptar:
            cuadro.siguiente()
    """

    VELOCIDAD = 2.6  # caracteres por fotograma

    def __init__(self, rect, tamano=10, lineas_visibles=3):
        self.rect = pygame.Rect(rect)
        self.tamano = tamano
        self.lineas_visibles = lineas_visibles
        self.lineas = []
        self.pagina = 0
        self.progreso = 0.0
        self.activo = False
        self._parpadeo = 0

    @property
    def ancho_texto(self):
        return self.rect.width - 16

    def mostrar(self, texto):
        """Carga un mensaje nuevo y reinicia la animación."""
        self.lineas = ajustar_texto(texto, self.ancho_texto, self.tamano)
        self.pagina = 0
        self.progreso = 0.0
        self.activo = True

    def limpiar(self):
        self.lineas = []
        self.activo = False

    @property
    def lineas_pagina(self):
        inicio = self.pagina * self.lineas_visibles
        return self.lineas[inicio:inicio + self.lineas_visibles]

    @property
    def caracteres_pagina(self):
        return sum(len(l) for l in self.lineas_pagina)

    @property
    def terminado(self):
        """``True`` cuando la página actual ya se escribió por completo."""
        return self.progreso >= self.caracteres_pagina

    @property
    def hay_mas_paginas(self):
        return (self.pagina + 1) * self.lineas_visibles < len(self.lineas)

    def completar(self):
        """Salta la animación y muestra la página entera."""
        self.progreso = self.caracteres_pagina

    def siguiente(self):
        """Avanza de página. Devuelve ``False`` si el mensaje ya acabó."""
        if self.hay_mas_paginas:
            self.pagina += 1
            self.progreso = 0.0
            return True
        self.activo = False
        return False

    def actualizar(self):
        if not self.activo:
            return
        if not self.terminado:
            self.progreso += self.VELOCIDAD
        self._parpadeo = (self._parpadeo + 1) % 60

    def dibujar(self, destino, con_marco=True):
        if not self.activo:
            return
        if con_marco:
            panel(destino, self.rect)
        restante = int(self.progreso)
        y = self.rect.top + 7
        for linea in self.lineas_pagina:
            visible = linea[:max(0, restante)]
            restante -= len(linea)
            escribir(destino, visible, (self.rect.left + 8, y), self.tamano)
            y += self.tamano + 3
            if restante <= 0:
                break
        if self.terminado and self._parpadeo < 35:
            punta = (self.rect.right - 12, self.rect.bottom - 10)
            pygame.draw.polygon(destino, A.UI_SELECCION, [
                punta, (punta[0] + 6, punta[1]), (punta[0] + 3, punta[1] + 4)])


# =============================================================================
# MENÚS
# =============================================================================


class Menu:
    """Lista de opciones navegable, en una o varias columnas."""

    def __init__(self, opciones, rect, columnas=1, tamano=10, titulo=None,
                 alto_fila=14, con_marco=True):
        self.opciones = list(opciones)
        self.rect = pygame.Rect(rect)
        self.columnas = columnas
        self.tamano = tamano
        self.titulo = titulo
        self.alto_fila = alto_fila
        self.con_marco = con_marco
        self.indice = 0
        self.desplazamiento = 0
        self._parpadeo = 0

    @property
    def seleccion(self):
        if not self.opciones:
            return None
        return self.opciones[self.indice]

    @property
    def filas_visibles(self):
        alto_util = self.rect.height - (16 if self.titulo else 10)
        return max(1, alto_util // self.alto_fila)

    def mover(self, dx, dy):
        if not self.opciones:
            return
        total = len(self.opciones)
        if self.columnas == 1:
            self.indice = (self.indice + dy) % total
        else:
            fila, columna = divmod(self.indice, self.columnas)
            filas = (total + self.columnas - 1) // self.columnas
            columna = (columna + dx) % self.columnas
            fila = (fila + dy) % filas
            nuevo = fila * self.columnas + columna
            if nuevo < total:
                self.indice = nuevo
        self._asegurar_visible()

    def _asegurar_visible(self):
        fila = self.indice // self.columnas
        if fila < self.desplazamiento:
            self.desplazamiento = fila
        elif fila >= self.desplazamiento + self.filas_visibles:
            self.desplazamiento = fila - self.filas_visibles + 1

    def manejar_tecla(self, tecla):
        """Devuelve ``True`` si la tecla movió el cursor."""
        if tecla in (pygame.K_UP, pygame.K_w):
            self.mover(0, -1)
        elif tecla in (pygame.K_DOWN, pygame.K_s):
            self.mover(0, 1)
        elif tecla in (pygame.K_LEFT, pygame.K_a):
            self.mover(-1, 0)
        elif tecla in (pygame.K_RIGHT, pygame.K_d):
            self.mover(1, 0)
        else:
            return False
        return True

    def actualizar(self):
        self._parpadeo = (self._parpadeo + 1) % 40

    def dibujar(self, destino, dibujar_opcion=None):
        if self.con_marco:
            panel(destino, self.rect)
        y = self.rect.top + 6
        if self.titulo:
            escribir(destino, self.titulo, (self.rect.left + 8, y),
                     self.tamano, A.UI_SELECCION, negrita=True)
            y += self.tamano + 5

        ancho_columna = (self.rect.width - 16) // self.columnas
        inicio = self.desplazamiento * self.columnas
        fin = inicio + self.filas_visibles * self.columnas
        for indice_absoluto, opcion in enumerate(self.opciones[inicio:fin], start=inicio):
            fila, columna = divmod(indice_absoluto - inicio, self.columnas)
            x = self.rect.left + 14 + columna * ancho_columna
            fila_y = y + fila * self.alto_fila
            seleccionado = indice_absoluto == self.indice
            if seleccionado:
                pygame.draw.polygon(destino, A.UI_SELECCION, [
                    (x - 9, fila_y + 1), (x - 9, fila_y + 9), (x - 3, fila_y + 5)])
            if dibujar_opcion is not None:
                dibujar_opcion(destino, opcion, (x, fila_y),
                               ancho_columna - 6, seleccionado)
            else:
                escribir(destino, opcion, (x, fila_y), self.tamano)

        # Flechas de desplazamiento
        if self.desplazamiento > 0:
            escribir(destino, "▲", (self.rect.right - 12, self.rect.top + 4), 8,
                     A.UI_BORDE_2)
        filas_totales = (len(self.opciones) + self.columnas - 1) // self.columnas
        if self.desplazamiento + self.filas_visibles < filas_totales:
            escribir(destino, "▼", (self.rect.right - 12, self.rect.bottom - 12), 8,
                     A.UI_BORDE_2)


# =============================================================================
# INDICADORES DE COMBATE
# =============================================================================


def color_vida(fraccion):
    if fraccion > 0.5:
        return A.VIDA_VERDE
    if fraccion > 0.2:
        return A.VIDA_AMARILLA
    return A.VIDA_ROJA


def barra(destino, rect, fraccion, color, fondo=A.VIDA_FONDO):
    rect = pygame.Rect(rect)
    pygame.draw.rect(destino, A.UI_BORDE, rect.inflate(2, 2), border_radius=2)
    pygame.draw.rect(destino, fondo, rect, border_radius=1)
    ancho = max(0, int(rect.width * max(0.0, min(1.0, fraccion))))
    if ancho:
        pygame.draw.rect(destino, color, (rect.x, rect.y, ancho, rect.height),
                         border_radius=1)
        pygame.draw.rect(destino, tuple(min(255, c + 48) for c in color),
                         (rect.x, rect.y, ancho, 1))


def etiqueta_estado(destino, estado, pos):
    """Pequeña insignia con el estado alterado (PAR, QUE, DOR...)."""
    nombre = estado.getNombre() if hasattr(estado, "getNombre") else str(estado)
    limpio = "".join(c for c in nombre if c.isalpha())
    if not limpio or limpio.lower().startswith("normal"):
        return None
    abreviaturas = {
        "Paralizado": ("PAR", (232, 200, 64)),
        "Quemado": ("QUE", (232, 112, 64)),
        "Envenenado": ("VEN", (176, 88, 200)),
        "Gravementeenvenenado": ("TOX", (144, 56, 168)),
        "Somnoliento": ("DOR", (152, 152, 176)),
        "Congelado": ("CON", (136, 208, 232)),
        "Helado": ("HEL", (120, 192, 232)),
        "Confuso": ("CNF", (232, 152, 200)),
        "Enamorado": ("AMR", (240, 144, 176)),
        "Atrapado": ("ATR", (160, 128, 96)),
        "Drenadoras": ("DRE", (120, 184, 88)),
        "Amedrentado": ("AME", (200, 176, 96)),
        "Debilitado": ("KO", (120, 120, 136)),
    }
    texto, color = abreviaturas.get(limpio, (limpio[:3].upper(), (144, 144, 160)))
    rect = pygame.Rect(pos[0], pos[1], 20, 9)
    pygame.draw.rect(destino, color, rect, border_radius=2)
    pygame.draw.rect(destino, A.UI_BORDE, rect, 1, border_radius=2)
    escribir(destino, texto, rect.center, 8, A.BLANCO, centrado=True)
    return rect


#: Tamaño de los paneles de combate: (ancho, alto) para rival y para jugador.
TAMANO_CAJA_RIVAL = (112, 36)
TAMANO_CAJA_JUGADOR = (136, 46)


def caja_combatiente(destino, pokemon, pos, es_jugador, ps_mostrados=None,
                     exp_fraccion=None):
    """Panel con nombre, nivel, barra de PS (y de EXP si es del jugador)."""
    ancho, alto = TAMANO_CAJA_JUGADOR if es_jugador else TAMANO_CAJA_RIVAL
    rect = pygame.Rect(pos[0], pos[1], ancho, alto)
    panel(destino, rect)

    escribir(destino, pokemon.getNombre()[:11], (rect.left + 7, rect.top + 5),
             10, A.UI_TEXTO, negrita=True)
    texto_nivel = recursos.texto(f"Nv{pokemon.getNivel()}", 9, A.UI_TEXTO)
    destino.blit(texto_nivel, (rect.right - 8 - texto_nivel.get_width(),
                               rect.top + 6))

    ps = pokemon.getPs() if ps_mostrados is None else ps_mostrados
    maximo = max(1, pokemon.getMps())
    fraccion = max(0.0, min(1.0, ps / maximo))

    escribir(destino, "PS", (rect.left + 7, rect.top + 18), 8, (216, 152, 48),
             negrita=True)
    barra(destino, (rect.left + 22, rect.top + 19, ancho - 31, 5), fraccion,
          color_vida(fraccion))

    etiqueta_estado(destino, pokemon.getEstado(), (rect.left + 7, rect.top + 26))

    if es_jugador:
        texto_ps = recursos.texto(f"{int(round(ps))}/{maximo}", 9, A.UI_TEXTO)
        destino.blit(texto_ps, (rect.right - 9 - texto_ps.get_width(),
                                rect.top + 26))
        if exp_fraccion is not None:
            escribir(destino, "EXP", (rect.left + 7, rect.top + 37), 7,
                     (96, 152, 200), negrita=True)
            barra(destino, (rect.left + 27, rect.top + 38, ancho - 36, 3),
                  exp_fraccion, A.EXP_AZUL)
    return rect


def bolas_equipo(destino, entrenador, pos, derecha=False):
    """Fila de pokébolas que indica cuántos Pokémon le quedan al entrenador."""
    from .consola import es_hueco

    equipo = entrenador.equipo_Pokemon
    for i, pokemon in enumerate(equipo):
        x = pos[0] + (-i * 10 if derecha else i * 10)
        centro = (x, pos[1])
        if es_hueco(pokemon):
            pygame.draw.circle(destino, (168, 168, 184), centro, 3, 1)
        elif pokemon.getPs() <= 0:
            pygame.draw.circle(destino, (96, 96, 112), centro, 3)
            pygame.draw.circle(destino, A.UI_BORDE, centro, 3, 1)
        else:
            pygame.draw.circle(destino, (232, 72, 64), centro, 3)
            pygame.draw.circle(destino, A.UI_BORDE, centro, 3, 1)
            pygame.draw.line(destino, A.BLANCO, (x - 2, pos[1] + 1), (x + 2, pos[1] + 1))


def insignia_tipo(destino, tipo, pos, ancho=40):
    """Etiqueta coloreada con el nombre del tipo elemental."""
    if not tipo:
        return None
    rect = pygame.Rect(pos[0], pos[1], ancho, 10)
    pygame.draw.rect(destino, A.color_tipo(tipo), rect, border_radius=2)
    pygame.draw.rect(destino, A.UI_BORDE, rect, 1, border_radius=2)
    escribir(destino, str(tipo).upper()[:8], rect.center, 8, A.BLANCO,
             centrado=True, sombra=(0, 0, 0))
    return rect


def transicion_fundido(destino, alfa, color=(0, 0, 0)):
    """Superpone un velo de color con transparencia ``alfa`` (0-255)."""
    if alfa <= 0:
        return
    velo = pygame.Surface(destino.get_size(), pygame.SRCALPHA)
    velo.fill((*color, min(255, int(alfa))))
    destino.blit(velo, (0, 0))
