"""Pantalla de título y elección del Pokémon inicial."""

import math

import pygame

from .. import ajustes as A
from .. import fabrica
from .. import ui
from ..escena import Escena
from ..recursos import recursos

TECLAS_ACEPTAR = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_e)

#: Los tres iniciales de Hoenn, que son los de Esmeralda.
INICIALES = [
    ("Treecko", "Planta", "Ágil y sereno. Trepa por cualquier pared."),
    ("Torchic", "Fuego", "Lanza bolas de fuego a 1000 grados."),
    ("Mudkip", "Agua", "Su aleta detecta lo que ocurre a su alrededor."),
]

#: Compañero que se une al equipo junto al inicial elegido.
COMPANEROS = {
    "Treecko": "Rowlet",
    "Torchic": "Litten",
    "Mudkip": "Popplio",
}


class EscenaTitulo(Escena):
    """Título animado; con ENTER se pasa a elegir el inicial."""

    def __init__(self, juego):
        super().__init__(juego)
        self.tiempo = 0.0

    def manejar_evento(self, evento):
        if evento.type == pygame.KEYDOWN and evento.key in TECLAS_ACEPTAR:
            self.gestor.reemplazar(EscenaInicial(self.juego))

    def actualizar(self, dt):
        self.tiempo += dt

    def dibujar(self, pantalla):
        for y in range(A.ALTO):
            t = y / A.ALTO
            pygame.draw.line(pantalla,
                             (int(24 + 40 * t), int(80 + 90 * t), int(72 + 60 * t)),
                             (0, y), (A.ANCHO, y))
        # Bandas decorativas
        for i in range(6):
            ancho = 8 + i * 3
            y = 60 + i * 26 + math.sin(self.tiempo * 1.2 + i) * 3
            pygame.draw.rect(pantalla, (255, 255, 255, 20),
                             (0, int(y), A.ANCHO, 2))

        ui.escribir(pantalla, "POKÉMON", (A.ANCHO // 2, 58), 30,
                    (248, 216, 72), negrita=True, centrado=True,
                    sombra=(96, 64, 16))
        ui.escribir(pantalla, "ESMERALDA", (A.ANCHO // 2, 92), 26,
                    (120, 232, 168), negrita=True, centrado=True,
                    sombra=(24, 88, 64))
        ui.escribir(pantalla, "edición pygame", (A.ANCHO // 2, 116), 10,
                    (232, 240, 232), centrado=True, sombra=(24, 48, 40))

        # Pokéball girando
        centro = (A.ANCHO // 2, 156)
        radio = 16
        pygame.draw.circle(pantalla, (248, 248, 248), centro, radio)
        pygame.draw.circle(pantalla, (232, 64, 56), centro, radio)
        pygame.draw.rect(pantalla, (248, 248, 248),
                         (centro[0] - radio, centro[1], radio * 2, radio + 1))
        pygame.draw.line(pantalla, (40, 40, 56),
                         (centro[0] - radio, centro[1]),
                         (centro[0] + radio, centro[1]), 2)
        pygame.draw.circle(pantalla, (40, 40, 56), centro, radio, 2)
        pygame.draw.circle(pantalla, (40, 40, 56), centro, 5)
        pygame.draw.circle(pantalla, (248, 248, 248), centro, 3)

        if int(self.tiempo * 2) % 2 == 0:
            ui.escribir(pantalla, "PULSA ENTER", (A.ANCHO // 2, 198), 12,
                        (255, 255, 255), negrita=True, centrado=True,
                        sombra=(0, 0, 0))
        ui.escribir(pantalla,
                    "Lógica original de 'Pokemon Esmeralda - consola'",
                    (A.ANCHO // 2, A.ALTO - 12), 8, (216, 232, 216),
                    centrado=True)


class EscenaInicial(Escena):
    """Elección del Pokémon inicial."""

    def __init__(self, juego):
        super().__init__(juego)
        self.indice = 0
        self.tiempo = 0.0
        self.previews = {}

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_LEFT, pygame.K_a):
            self.indice = (self.indice - 1) % len(INICIALES)
        elif evento.key in (pygame.K_RIGHT, pygame.K_d):
            self.indice = (self.indice + 1) % len(INICIALES)
        elif evento.key in TECLAS_ACEPTAR:
            self._empezar()

    def _empezar(self):
        nombre = INICIALES[self.indice][0]
        self.juego.nueva_partida(nombre, COMPANEROS[nombre])
        from .mapa import EscenaMapa
        self.gestor.reemplazar(EscenaMapa(self.juego), con_fundido=True)

    def actualizar(self, dt):
        self.tiempo += dt

    def dibujar(self, pantalla):
        pantalla.fill((32, 64, 88))
        for y in range(0, A.ALTO, 6):
            pygame.draw.line(pantalla, (36, 72, 100), (0, y), (A.ANCHO, y))

        ui.escribir(pantalla, "ELIGE TU COMPAÑERO", (A.ANCHO // 2, 20), 13,
                    (248, 232, 160), negrita=True, centrado=True,
                    sombra=(24, 32, 48))

        for i, (nombre, tipo, _) in enumerate(INICIALES):
            centro_x = 62 + i * 98
            seleccionado = i == self.indice
            rect = pygame.Rect(0, 0, 88, 104)
            rect.center = (centro_x, 100)
            ui.panel(pantalla, rect,
                     color=(255, 248, 224) if seleccionado else A.UI_FONDO)
            if seleccionado:
                pygame.draw.rect(pantalla, A.UI_SELECCION, rect, 2,
                                 border_radius=3)

            if nombre not in self.previews:
                self.previews[nombre] = self._sprite(nombre, tipo)
            sprite = self.previews[nombre]
            salto = math.sin(self.tiempo * 4) * 3 if seleccionado else 0
            pantalla.blit(sprite, sprite.get_rect(
                center=(rect.centerx, rect.top + 42 + salto)))

            ui.escribir(pantalla, nombre, (rect.centerx, rect.bottom - 26), 11,
                        A.UI_TEXTO, negrita=True, centrado=True)
            ui.insignia_tipo(pantalla, tipo, (rect.centerx - 22, rect.bottom - 16),
                             44)

        descripcion = INICIALES[self.indice][2]
        rect = pygame.Rect(16, 168, A.ANCHO - 32, 44)
        ui.panel(pantalla, rect)
        for i, linea in enumerate(ui.ajustar_texto(descripcion, rect.width - 16, 10)):
            ui.escribir(pantalla, linea, (rect.left + 8, rect.top + 8 + i * 13), 10)

        ui.escribir(pantalla, "← →  elegir      ENTER  confirmar",
                    (A.ANCHO // 2, A.ALTO - 16), 9, (216, 232, 240),
                    centrado=True)

    @staticmethod
    def _sprite(nombre, tipo):
        class _Ficha:
            @staticmethod
            def getNombre():
                return nombre

            @staticmethod
            def getTipo():
                return tipo

        return recursos.sprite_pokemon(_Ficha, False, 56)
