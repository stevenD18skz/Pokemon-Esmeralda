"""Carga y cacheo de todos los recursos gráficos y de texto."""

import os
import unicodedata

import pygame

from . import ajustes as A
from . import pixelart


def normalizar(nombre):
    """``"Pokémon Ágil"`` -> ``"pokemon_agil"`` (para nombres de archivo)."""
    texto = unicodedata.normalize("NFKD", str(nombre))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().replace(" ", "_").replace(".", "").replace("'", "")


class Recursos:
    """Contenedor perezoso de fuentes, tiles y sprites."""

    def __init__(self):
        self.fuentes = {}
        self.tiles = {}
        self.edificios = {}
        self.personajes = {}
        self.pokemon = {}
        self._cargado = False

    # -- Fuentes -------------------------------------------------------------

    def fuente(self, tamano=10, negrita=False):
        clave = (tamano, negrita)
        if clave not in self.fuentes:
            fuente = pygame.font.SysFont("couriernew,consolas,monospace",
                                         tamano, bold=negrita)
            self.fuentes[clave] = fuente
        return self.fuentes[clave]

    def texto(self, cadena, tamano=10, color=A.UI_TEXTO, negrita=False):
        """Renderiza texto sin suavizado (para que escale con aspecto pixelado)."""
        return self.fuente(tamano, negrita).render(str(cadena), False, color)

    # -- Tiles ---------------------------------------------------------------

    def cargar(self):
        """Genera todo el arte procedural. Requiere ``pygame.display`` activo."""
        if self._cargado:
            return
        t = self.tiles
        t["hierba"] = pixelart.tile_hierba()
        t["hierba2"] = pixelart.tile_hierba(3)
        t["hierba_alta"] = [pixelart.tile_hierba_alta(0), pixelart.tile_hierba_alta(1)]
        t["arbol"] = pixelart.tile_arbol()
        t["palmera"] = pixelart.tile_palmera()
        t["agua"] = [pixelart.tile_agua(f) for f in range(4)]
        t["arena"] = pixelart.tile_arena()
        t["camino"] = pixelart.tile_camino()
        t["roca"] = pixelart.tile_roca()
        t["flores"] = pixelart.tile_flores()
        t["flores2"] = pixelart.tile_flores((248, 152, 208))
        t["valla"] = pixelart.tile_valla()
        t["cartel"] = pixelart.tile_cartel()
        t["suelo"] = pixelart.tile_suelo_interior()
        t["alfombra"] = pixelart.tile_alfombra()
        t["pared"] = pixelart.tile_pared_interior()
        t["mostrador"] = pixelart.tile_mostrador()
        t["puerta"] = pixelart.tile_puerta()
        t["escaleras"] = pixelart.tile_escaleras()
        t["maquina"] = pixelart.tile_maquina_curacion()
        t["estante"] = pixelart.tile_estante()
        t["estatua"] = pixelart.tile_estatua()
        self._cargado = True

    def tile(self, nombre, fase=0):
        """Devuelve el tile ``nombre``; si es animado usa ``fase``."""
        recurso = self.tiles.get(nombre)
        if recurso is None:
            return self.tiles["hierba"]
        if isinstance(recurso, list):
            return recurso[fase % len(recurso)]
        return recurso

    # -- Edificios -----------------------------------------------------------

    def edificio(self, tipo, ancho_tiles, alto_tiles, letra=""):
        clave = (tipo, ancho_tiles, alto_tiles, letra)
        if clave not in self.edificios:
            self.edificios[clave] = pixelart.edificio(tipo, ancho_tiles,
                                                      alto_tiles, letra)
        return self.edificios[clave]

    # -- Personajes ----------------------------------------------------------

    def personaje(self, tipo, direccion, frame):
        clave = (tipo, direccion, frame)
        if clave not in self.personajes:
            self.personajes[clave] = pixelart.personaje(tipo, direccion, frame)
        return self.personajes[clave]

    def personaje_grande(self, tipo, escala=3):
        clave = ("grande", tipo, escala)
        if clave not in self.personajes:
            self.personajes[clave] = pixelart.personaje_batalla(tipo, escala)
        return self.personajes[clave]

    # -- Sprites de Pokémon --------------------------------------------------

    def sprite_pokemon(self, pokemon, de_espaldas=False, alto_objetivo=64):
        """Sprite del Pokémon: PNG de ``assets/pokemon`` o silueta generada.

        Los PNG se buscan como ``<nombre>_frente.png`` / ``<nombre>_espalda.png``
        (ver ``descargar_sprites.py``). Si no existen se dibuja una silueta
        procedural con el color del tipo.
        """
        nombre = pokemon.getNombre() if hasattr(pokemon, "getNombre") else str(pokemon)
        tipo1 = pokemon.getTipo() if hasattr(pokemon, "getTipo") else ""
        clave = (normalizar(nombre), de_espaldas, alto_objetivo)
        if clave in self.pokemon:
            return self.pokemon[clave]

        sufijo = "espalda" if de_espaldas else "frente"
        ruta = os.path.join(A.DIR_SPRITES, f"{normalizar(nombre)}_{sufijo}.png")
        sup = None
        if os.path.isfile(ruta):
            try:
                sup = pygame.image.load(ruta).convert_alpha()
                sup = self._recortar(sup)
            except pygame.error:
                sup = None
        if sup is None and de_espaldas:
            # Sin sprite de espaldas: reutilizamos el frontal volteado.
            ruta_frente = os.path.join(A.DIR_SPRITES, f"{normalizar(nombre)}_frente.png")
            if os.path.isfile(ruta_frente):
                try:
                    sup = pygame.transform.flip(
                        self._recortar(pygame.image.load(ruta_frente).convert_alpha()),
                        True, False)
                except pygame.error:
                    sup = None
        if sup is None:
            sup = pixelart.pokemon_placeholder(nombre, tipo1, 64, de_espaldas)

        sup = self._escalar_a_alto(sup, alto_objetivo)
        self.pokemon[clave] = sup
        return sup

    @staticmethod
    def _recortar(sup):
        """Elimina el margen transparente del sprite."""
        rect = sup.get_bounding_rect()
        if rect.width == 0 or rect.height == 0:
            return sup
        return sup.subsurface(rect).copy()

    @staticmethod
    def _escalar_a_alto(sup, alto_objetivo):
        """Escala manteniendo proporción, con vecino más cercano (pixelado)."""
        ancho, alto = sup.get_size()
        if alto == 0:
            return sup
        factor = alto_objetivo / alto
        nuevo = (max(1, int(ancho * factor)), max(1, int(alto * factor)))
        return pygame.transform.scale(sup, nuevo)

    # -- Utilidades ----------------------------------------------------------

    def silueta(self, sup, color=(24, 24, 40)):
        """Versión totalmente opaca de un sprite (para la entrada en combate)."""
        copia = sup.copy()
        copia.fill(color, special_flags=pygame.BLEND_RGB_MULT)
        return copia


#: Instancia única usada por todo el juego.
recursos = Recursos()
