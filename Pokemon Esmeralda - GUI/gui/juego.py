"""Estado de la partida y bucle principal de la aplicación."""

import pygame

from . import ajustes as A
from . import fabrica
from . import lideres
from . import mapas
from .consola import log, restaurar_terminal
from .escena import GestorEscenas
from .recursos import recursos


class Partida:
    """Todo lo que define una partida en curso."""

    def __init__(self, jugador, mundo, clave_mapa="pueblo", posicion=(9, 14)):
        self.jugador = jugador
        self.mundo = mundo
        self.clave_mapa = clave_mapa
        self.fila, self.columna = posicion
        self.direccion = "abajo"
        self.insignias = set()
        self.pasos = 0
        self.curaciones = 0
        self.mostrar_cartel = True

    @property
    def mapa(self):
        return self.mundo[self.clave_mapa]

    def viajar(self, clave_mapa, posicion, direccion=None):
        """Cambia de mapa y coloca al jugador en ``posicion``."""
        self.clave_mapa = clave_mapa
        self.fila, self.columna = posicion
        if direccion:
            self.direccion = direccion
        self.mostrar_cartel = True

    def registrar_visto(self, nombre):
        """Marca una especie como vista en la Pokédex del entrenador."""
        try:
            self.jugador.pokedex.pokemon_vistos.add(nombre)
        except AttributeError:
            pass


class Juego:
    """Ventana, bucle principal y pila de escenas."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(A.TITULO_VENTANA)
        self.pantalla_real = pygame.display.set_mode(
            (A.ANCHO * A.ESCALA, A.ALTO * A.ESCALA))
        self.pantalla = pygame.Surface((A.ANCHO, A.ALTO)).convert()
        self.reloj = pygame.time.Clock()
        self.ejecutando = True
        self.pantalla_completa = False

        recursos.cargar()
        self.gestor = GestorEscenas()
        self.partida = None

    # =========================================================================
    # PARTIDA
    # =========================================================================

    def nueva_partida(self, inicial="Treecko", companero="Rowlet"):
        """Crea al entrenador, su equipo inicial y el mundo."""
        equipo = [
            fabrica.crear_pokemon(inicial, 50),
            fabrica.crear_pokemon(companero, 45),
        ]
        jugador = fabrica.crear_entrenador(
            "Steven", 12000, 15, "Entrenador Pokémon", equipo)
        mundo = mapas.Mundo(lideres)
        self.partida = Partida(jugador, mundo, "pueblo", (9, 14))
        for pokemon in equipo:
            self.partida.registrar_visto(pokemon.getNombre())
        return self.partida

    # =========================================================================
    # BUCLE
    # =========================================================================

    def _alternar_pantalla_completa(self):
        self.pantalla_completa = not self.pantalla_completa
        if self.pantalla_completa:
            self.pantalla_real = pygame.display.set_mode((0, 0),
                                                         pygame.FULLSCREEN)
        else:
            self.pantalla_real = pygame.display.set_mode(
                (A.ANCHO * A.ESCALA, A.ALTO * A.ESCALA))

    def _volcar(self):
        """Escala la superficie interna a la ventana, sin suavizado."""
        ancho, alto = self.pantalla_real.get_size()
        factor = min(ancho // A.ANCHO, alto // A.ALTO) or 1
        destino = pygame.transform.scale(
            self.pantalla, (A.ANCHO * factor, A.ALTO * factor))
        rect = destino.get_rect(center=(ancho // 2, alto // 2))
        if rect.size != (ancho, alto):
            self.pantalla_real.fill((0, 0, 0))
        self.pantalla_real.blit(destino, rect)
        pygame.display.flip()

    def ejecutar(self, escena_inicial=None):
        from .escenas.titulo import EscenaTitulo

        self.gestor.apilar(escena_inicial or EscenaTitulo(self))

        while self.ejecutando:
            dt = min(0.05, self.reloj.tick(A.FPS) / 1000.0)

            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    self.ejecutando = False
                elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                    self._alternar_pantalla_completa()
                else:
                    self.gestor.manejar_evento(evento)

            self.gestor.actualizar(dt)
            if self.gestor.actual is None:
                self.ejecutando = False
                break
            self.gestor.dibujar(self.pantalla)
            self._volcar()

        pygame.quit()
        restaurar_terminal()


def main():
    juego = Juego()
    try:
        juego.ejecutar()
    except Exception:
        restaurar_terminal()
        raise
    log("¡Gracias por jugar!")
