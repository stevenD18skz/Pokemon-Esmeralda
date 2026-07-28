"""Menú de pausa: equipo, mochila, Pokédex y ficha del entrenador."""

import pygame

from .. import ajustes as A
from .. import ui
from ..consola import es_hueco
from ..escena import Escena
from ..recursos import recursos

TECLAS_ACEPTAR = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_e)
TECLAS_CANCELAR = (pygame.K_ESCAPE, pygame.K_x, pygame.K_BACKSPACE)


class EscenaMenu(Escena):
    """Menú principal de pausa, superpuesto al mapa."""

    transparente = True

    def __init__(self, juego):
        super().__init__(juego)
        self.menu = ui.Menu(
            ["POKÉDEX", "POKÉMON", "MOCHILA", "ENTRENADOR", "CERRAR"],
            pygame.Rect(A.ANCHO - 116, 12, 104, 116), alto_fila=20)

    @property
    def partida(self):
        return self.juego.partida

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if self.menu.manejar_tecla(evento.key):
            return
        if evento.key in TECLAS_CANCELAR:
            self.gestor.desapilar()
        elif evento.key in TECLAS_ACEPTAR:
            self._abrir(self.menu.seleccion)

    def _abrir(self, opcion):
        if opcion == "POKÉDEX":
            self.gestor.apilar(EscenaPokedex(self.juego))
        elif opcion == "POKÉMON":
            self.gestor.apilar(EscenaEquipo(self.juego))
        elif opcion == "MOCHILA":
            self.gestor.apilar(EscenaMochila(self.juego))
        elif opcion == "ENTRENADOR":
            self.gestor.apilar(EscenaEntrenador(self.juego))
        else:
            self.gestor.desapilar()

    def actualizar(self, dt):
        self.menu.actualizar()

    def dibujar(self, pantalla):
        ui.transicion_fundido(pantalla, 70)
        self.menu.dibujar(pantalla)
        rect = pygame.Rect(12, A.ALTO - 40, 150, 28)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, f"{self.partida.jugador.getNombre()}",
                    (rect.left + 8, rect.top + 5), 10, A.UI_TEXTO, negrita=True)
        ui.escribir(pantalla, f"{self.partida.jugador.getDinero()}$",
                    (rect.left + 8, rect.top + 16), 9)


# =============================================================================
# EQUIPO
# =============================================================================


class EscenaEquipo(Escena):
    """Lista del equipo y ficha detallada de cada Pokémon."""

    transparente = True

    def __init__(self, juego):
        super().__init__(juego)
        equipo = juego.partida.jugador.equipo_Pokemon
        self.entradas = [p for p in equipo if not es_hueco(p)]
        self.menu = ui.Menu(self.entradas, pygame.Rect(6, 6, 180, 228),
                            alto_fila=36, titulo="EQUIPO", con_marco=True)
        self.detalle = False

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if self.detalle:
            if evento.key in TECLAS_CANCELAR or evento.key in TECLAS_ACEPTAR:
                self.detalle = False
            return
        if self.menu.manejar_tecla(evento.key):
            return
        if evento.key in TECLAS_CANCELAR:
            self.gestor.desapilar()
        elif evento.key in TECLAS_ACEPTAR and self.entradas:
            self.detalle = True

    def actualizar(self, dt):
        self.menu.actualizar()

    def dibujar(self, pantalla):
        pantalla.fill((40, 56, 88))
        for i in range(0, A.ALTO, 8):
            pygame.draw.line(pantalla, (48, 64, 100), (0, i), (A.ANCHO, i))

        self.menu.dibujar(pantalla, self._pintar)
        if not self.entradas:
            ui.escribir(pantalla, "Sin Pokémon.", (20, 40), 10)
            return
        if self.detalle:
            self._ficha(pantalla, self.menu.seleccion)
        else:
            self._resumen(pantalla, self.menu.seleccion)

    def _pintar(self, destino, pokemon, pos, ancho, seleccionado):
        color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
        ui.escribir(destino, pokemon.getNombre()[:12], pos, 10, color,
                    negrita=seleccionado)
        ui.escribir(destino, f"Nv{pokemon.getNivel()}",
                    (pos[0] + 108, pos[1]), 9, color)
        fraccion = pokemon.getPs() / max(1, pokemon.getMps())
        ui.barra(destino, (pos[0], pos[1] + 13, 100, 5), fraccion,
                 ui.color_vida(fraccion))
        ui.escribir(destino, f"{pokemon.getPs()}/{pokemon.getMps()}",
                    (pos[0] + 106, pos[1] + 11), 8, color)
        ui.etiqueta_estado(destino, pokemon.getEstado(), (pos[0], pos[1] + 21))

    def _resumen(self, pantalla, pokemon):
        rect = pygame.Rect(192, 6, 122, 228)
        ui.panel(pantalla, rect)
        sprite = recursos.sprite_pokemon(pokemon, False, 62)
        pantalla.blit(sprite, sprite.get_rect(center=(rect.centerx, rect.top + 44)))
        ui.escribir(pantalla, pokemon.getNombre(), (rect.centerx, rect.top + 84),
                    11, A.UI_TEXTO, negrita=True, centrado=True)
        ui.insignia_tipo(pantalla, pokemon.getTipo(),
                         (rect.left + 10, rect.top + 98), 46)
        if pokemon.getTipoSecundario():
            ui.insignia_tipo(pantalla, pokemon.getTipoSecundario(),
                             (rect.left + 62, rect.top + 98), 46)
        y = rect.top + 116
        for etiqueta, valor in (("Ataque", pokemon.getAtaque()),
                                ("Defensa", pokemon.getDefensa()),
                                ("At.Esp", pokemon.ataque_especial),
                                ("Df.Esp", pokemon.getDefensaEspecial()),
                                ("Veloc.", pokemon.getVelocidad())):
            ui.escribir(pantalla, etiqueta, (rect.left + 10, y), 9)
            texto = recursos.texto(str(valor), 9, A.UI_TEXTO)
            pantalla.blit(texto, (rect.right - texto.get_width() - 10, y))
            y += 12
        ui.escribir(pantalla, "ENTER: movimientos",
                    (rect.centerx, rect.bottom - 12), 8, A.UI_TEXTO,
                    centrado=True)

    def _ficha(self, pantalla, pokemon):
        rect = pygame.Rect(192, 6, 122, 228)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, "MOVIMIENTOS", (rect.centerx, rect.top + 10), 10,
                    A.UI_SELECCION, negrita=True, centrado=True)
        y = rect.top + 26
        for movimiento in pokemon.slotsDeMovimientos:
            if not movimiento or not movimiento.getNombre():
                ui.escribir(pantalla, "---", (rect.left + 10, y), 9, A.UI_BORDE_2)
                y += 30
                continue
            ui.escribir(pantalla, movimiento.getNombre()[:15],
                        (rect.left + 10, y), 10)
            ui.insignia_tipo(pantalla, movimiento.getTipo(),
                             (rect.left + 10, y + 12), 44)
            ui.escribir(pantalla, f"PP {movimiento.getPP()}/{movimiento.getMPP()}",
                        (rect.left + 60, y + 13), 8)
            y += 30
        ui.escribir(pantalla, f"Naturaleza: {pokemon.Naturaleza}",
                    (rect.left + 10, rect.bottom - 34), 8)
        ui.escribir(pantalla, f"Exp: {pokemon.getExperiencia()}",
                    (rect.left + 10, rect.bottom - 22), 8)


# =============================================================================
# MOCHILA
# =============================================================================


class EscenaMochila(Escena):
    """Bolsillos de medicinas y pokéballs."""

    transparente = True

    def __init__(self, juego):
        super().__init__(juego)
        self.bolsillo = "medicinas"
        self.menu = None
        self.mensaje = None
        self._recargar()

    @property
    def mochila(self):
        return self.juego.partida.jugador.getMochila()

    def _recargar(self):
        origen = (self.mochila.bolsilloDeMedicina if self.bolsillo == "medicinas"
                  else self.mochila.bolsilloDePokeBalls)
        entradas = [(objeto, cantidad) for objeto, cantidad in origen
                    if cantidad > 0]
        indice = self.menu.indice if self.menu else 0
        self.menu = ui.Menu(entradas, pygame.Rect(6, 40, 200, 194),
                            alto_fila=15,
                            titulo="MEDICINAS" if self.bolsillo == "medicinas"
                            else "POKÉBALLS")
        self.menu.indice = min(indice, max(0, len(entradas) - 1))

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
            self.bolsillo = ("pokeballs" if self.bolsillo == "medicinas"
                             else "medicinas")
            self.mensaje = None
            self._recargar()
            return
        if self.menu.manejar_tecla(evento.key):
            return
        if evento.key in TECLAS_CANCELAR:
            self.gestor.desapilar()
        elif evento.key in TECLAS_ACEPTAR and self.menu.seleccion:
            self._usar(self.menu.seleccion)

    def _usar(self, entrada):
        objeto, _ = entrada
        if objeto.getTipo() == "pokéball":
            self.mensaje = "Las pokéballs sólo se usan en combate."
            return
        equipo = [p for p in self.juego.partida.jugador.equipo_Pokemon
                  if not es_hueco(p)]
        objetivo = next((p for p in equipo if p.getPs() < p.getMps()), None)
        if objetivo is None:
            self.mensaje = "Todo tu equipo está al máximo."
            return
        usado, _ = objetivo.recibir_objeto(objeto)
        if usado:
            from .. import fabrica
            fabrica.consumir_objeto(self.mochila, objeto, 1)
            self.mensaje = f"Usaste {objeto.getNombre()} en {objetivo.getNombre()}."
            self._recargar()
        else:
            self.mensaje = "No tuvo ningún efecto."

    def actualizar(self, dt):
        self.menu.actualizar()

    @staticmethod
    def _pintar(destino, entrada, pos, ancho, seleccionado):
        objeto, cantidad = entrada
        color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
        ui.escribir(destino, objeto.getNombre()[:18], pos, 10, color)
        texto = recursos.texto(f"x{cantidad}", 10, color)
        destino.blit(texto, (pos[0] + ancho - texto.get_width() - 4, pos[1]))

    def dibujar(self, pantalla):
        pantalla.fill((56, 48, 72))
        rect = pygame.Rect(6, 6, 308, 28)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, "MOCHILA", (rect.left + 10, rect.top + 9), 11,
                    A.UI_TEXTO, negrita=True)
        texto = recursos.texto("← → cambia de bolsillo", 8, A.UI_TEXTO)
        pantalla.blit(texto, (rect.right - texto.get_width() - 10, rect.top + 11))

        self.menu.dibujar(pantalla, self._pintar)
        if not self.menu.opciones:
            ui.escribir(pantalla, "(vacío)", (24, 70), 10)

        panel_info = pygame.Rect(212, 40, 102, 194)
        ui.panel(pantalla, panel_info)
        if self.menu.seleccion:
            objeto = self.menu.seleccion[0]
            ui.escribir(pantalla, objeto.getNombre()[:13],
                        (panel_info.left + 8, panel_info.top + 10), 10,
                        A.UI_TEXTO, negrita=True)
            ui.escribir(pantalla, f"Tipo: {objeto.getTipo()}",
                        (panel_info.left + 8, panel_info.top + 26), 8)
            ui.escribir(pantalla, f"Venta: {objeto.getPrecioVenta()}$",
                        (panel_info.left + 8, panel_info.top + 38), 8)
            if hasattr(objeto, "curar"):
                ui.escribir(pantalla, f"Cura: {objeto.curar} PS",
                            (panel_info.left + 8, panel_info.top + 50), 8)
        if self.mensaje:
            ui.escribir(pantalla, self.mensaje, (12, A.ALTO - 14), 9,
                        A.UI_TEXTO_CLARO, sombra=(0, 0, 0))


# =============================================================================
# POKÉDEX
# =============================================================================


class EscenaPokedex(Escena):
    """Listado de especies, reutilizando la Pokédex del entrenador."""

    transparente = True

    def __init__(self, juego):
        super().__init__(juego)
        pokedex = juego.partida.jugador.pokedex
        self.pokedex = pokedex
        vistos = pokedex.pokemon_vistos
        entradas = []
        registrados = set()
        for pokemon in pokedex.pokemon:
            if pokemon.getNombre() in registrados:
                continue
            registrados.add(pokemon.getNombre())
            entradas.append(pokemon)
        self.entradas = entradas
        self.vistos = vistos
        self.menu = ui.Menu(entradas, pygame.Rect(6, 30, 176, 204),
                            alto_fila=15, titulo="POKÉDEX")

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if self.menu.manejar_tecla(evento.key):
            return
        if evento.key in TECLAS_CANCELAR or evento.key in TECLAS_ACEPTAR:
            self.gestor.desapilar()

    def actualizar(self, dt):
        self.menu.actualizar()

    def dibujar(self, pantalla):
        pantalla.fill((104, 40, 48))
        rect = pygame.Rect(6, 4, 308, 22)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, f"POKÉDEX  ·  vistos {len(self.vistos)}/"
                              f"{len(self.entradas)}",
                    (rect.left + 10, rect.top + 6), 10, A.UI_TEXTO, negrita=True)

        self.menu.dibujar(pantalla, self._pintar)

        panel_info = pygame.Rect(188, 30, 126, 204)
        ui.panel(pantalla, panel_info)
        elegido = self.menu.seleccion
        if elegido is None:
            return
        visto = elegido.getNombre() in self.vistos
        sprite = recursos.sprite_pokemon(elegido, False, 70)
        if not visto:
            sprite = recursos.silueta(sprite, (30, 30, 40))
        pantalla.blit(sprite, sprite.get_rect(
            center=(panel_info.centerx, panel_info.top + 52)))
        ui.escribir(pantalla, elegido.getNombre() if visto else "???",
                    (panel_info.centerx, panel_info.top + 98), 11, A.UI_TEXTO,
                    negrita=True, centrado=True)
        if visto:
            ui.insignia_tipo(pantalla, elegido.getTipo(),
                             (panel_info.left + 12, panel_info.top + 114), 46)
            if elegido.getTipoSecundario():
                ui.insignia_tipo(pantalla, elegido.getTipoSecundario(),
                                 (panel_info.left + 64, panel_info.top + 114), 46)
            ui.escribir(pantalla, f"Especie: {elegido.getEspecie()}",
                        (panel_info.left + 12, panel_info.top + 134), 8)
            ui.escribir(pantalla, f"Captura: {elegido.getRatioDeCaptura()}",
                        (panel_info.left + 12, panel_info.top + 146), 8)
            ui.escribir(pantalla, f"Exp base: {elegido.getExp_Base()}",
                        (panel_info.left + 12, panel_info.top + 158), 8)

    def _pintar(self, destino, pokemon, pos, ancho, seleccionado):
        visto = pokemon.getNombre() in self.vistos
        color = A.UI_SELECCION if seleccionado else (
            A.UI_TEXTO if visto else A.UI_BORDE_2)
        ui.escribir(destino, pokemon.getNombre() if visto else "-----",
                    pos, 10, color)
        if visto:
            ui.escribir(destino, "✔", (pos[0] + ancho - 14, pos[1]), 9,
                        (72, 168, 72))


# =============================================================================
# FICHA DEL ENTRENADOR
# =============================================================================


class EscenaEntrenador(Escena):
    """Tarjeta del entrenador con insignias y estadísticas."""

    transparente = True

    def manejar_evento(self, evento):
        if evento.type == pygame.KEYDOWN:
            self.gestor.desapilar()

    def dibujar(self, pantalla):
        partida = self.juego.partida
        jugador = partida.jugador
        pantalla.fill((40, 72, 104))

        rect = pygame.Rect(20, 16, A.ANCHO - 40, A.ALTO - 40)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, "TARJETA DE ENTRENADOR",
                    (rect.centerx, rect.top + 12), 11, A.UI_SELECCION,
                    negrita=True, centrado=True)

        retrato = recursos.personaje_grande("jugador", 3)
        pantalla.blit(retrato, (rect.left + 16, rect.top + 30))

        x = rect.left + 90
        y = rect.top + 32
        datos = [
            ("Nombre", jugador.getNombre()),
            ("Dinero", f"{jugador.getDinero()}$"),
            ("Pokémon", f"{jugador.getCantidadDePokemons()}/6"),
            ("Insignias", f"{len(partida.insignias)}/6"),
            ("Pasos", partida.pasos),
            ("Curaciones", partida.curaciones),
        ]
        for etiqueta, valor in datos:
            ui.escribir(pantalla, f"{etiqueta}:", (x, y), 10)
            ui.escribir(pantalla, str(valor), (x + 84, y), 10, A.UI_TEXTO,
                        negrita=True)
            y += 15

        ui.escribir(pantalla, "INSIGNIAS", (rect.left + 16, rect.bottom - 54),
                    10, A.UI_SELECCION, negrita=True)
        from .. import lideres
        for i, ficha in enumerate(lideres.LIDERES):
            centro = (rect.left + 30 + i * 34, rect.bottom - 28)
            obtenida = ficha["insignia"] in partida.insignias
            color = A.color_tipo(ficha["especialidad"]) if obtenida else (120, 120, 132)
            pygame.draw.circle(pantalla, color, centro, 10)
            pygame.draw.circle(pantalla, A.UI_BORDE, centro, 10, 1)
            if obtenida:
                pygame.draw.circle(pantalla, (255, 255, 255), centro, 3)
            ui.escribir(pantalla, ficha["insignia"][:6],
                        (centro[0], centro[1] + 16), 7, A.UI_TEXTO, centrado=True)

        ui.escribir(pantalla, "Pulsa cualquier tecla para volver",
                    (A.ANCHO // 2, rect.bottom - 8), 8, A.UI_TEXTO,
                    centrado=True)
