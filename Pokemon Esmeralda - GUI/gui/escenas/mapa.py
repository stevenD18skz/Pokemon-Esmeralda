"""Escena de exploración: pueblo, bosque, playa e interiores."""

import random

import pygame

from .. import ajustes as A
from .. import mapas as M
from .. import ui
from ..consola import es_hueco
from ..escena import Escena, EscenaDialogo
from ..recursos import recursos

DIRECCIONES = {
    "arriba": (-1, 0),
    "abajo": (1, 0),
    "izquierda": (0, -1),
    "derecha": (0, 1),
}

TECLAS_DIRECCION = {
    pygame.K_UP: "arriba", pygame.K_w: "arriba",
    pygame.K_DOWN: "abajo", pygame.K_s: "abajo",
    pygame.K_LEFT: "izquierda", pygame.K_a: "izquierda",
    pygame.K_RIGHT: "derecha", pygame.K_d: "derecha",
}

TECLAS_ACEPTAR = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_e)
TECLAS_MENU = (pygame.K_ESCAPE, pygame.K_x, pygame.K_BACKSPACE)


class EscenaMapa(Escena):
    """Movimiento por rejilla con cámara, NPC, puertas y encuentros."""

    def __init__(self, juego):
        super().__init__(juego)
        self.frame_paso = 0
        self.animacion = 0.0
        self.progreso_paso = 0.0
        self.destino = None          # (fila, columna) mientras se camina
        self.tiempo_cartel = 0.0
        self.bloqueado = False       # True mientras hay un diálogo encima

    # =========================================================================
    # ACCESOS RÁPIDOS
    # =========================================================================

    @property
    def partida(self):
        return self.juego.partida

    @property
    def mapa(self):
        return self.partida.mapa

    # =========================================================================
    # CICLO DE VIDA
    # =========================================================================

    def al_entrar(self):
        self.bloqueado = False
        self.destino = None
        self.progreso_paso = 0.0
        if self.partida.mostrar_cartel:
            self.tiempo_cartel = 2.2
            self.partida.mostrar_cartel = False

    # =========================================================================
    # ENTRADA
    # =========================================================================

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN or self.bloqueado:
            return
        if evento.key in TECLAS_MENU:
            from .menu import EscenaMenu
            self.gestor.apilar(EscenaMenu(self.juego))
        elif evento.key in TECLAS_ACEPTAR:
            self.interactuar()

    def _direccion_pulsada(self):
        teclas = pygame.key.get_pressed()
        for tecla, direccion in TECLAS_DIRECCION.items():
            if teclas[tecla]:
                return direccion
        return None

    # =========================================================================
    # LÓGICA
    # =========================================================================

    def actualizar(self, dt):
        self.animacion += dt
        self.tiempo_cartel = max(0.0, self.tiempo_cartel - dt)

        if self.bloqueado:
            return

        if self.destino is not None:
            self._avanzar_paso(dt)
            return

        direccion = self._direccion_pulsada()
        if direccion is None:
            self.frame_paso = 0
            return

        if self.partida.direccion != direccion:
            self.partida.direccion = direccion
            # Un pequeño margen para girar sin avanzar de golpe.
            self.progreso_paso = -0.06
            return
        if self.progreso_paso < 0:
            self.progreso_paso += dt
            return

        self._intentar_mover(direccion)

    def _intentar_mover(self, direccion):
        dy, dx = DIRECCIONES[direccion]
        fila = self.partida.fila + dy
        columna = self.partida.columna + dx
        if self.mapa.es_solido(fila, columna):
            return
        self.destino = (fila, columna)
        self.progreso_paso = 0.0
        self.frame_paso = 1 if self.partida.pasos % 2 == 0 else 2

    def _avanzar_paso(self, dt):
        self.progreso_paso += dt / (A.FRAMES_POR_PASO / A.FPS)
        if self.progreso_paso < 1.0:
            return
        self.partida.fila, self.partida.columna = self.destino
        self.destino = None
        self.progreso_paso = 0.0
        self.partida.pasos += 1
        self._al_pisar()

    def _al_pisar(self):
        fila, columna = self.partida.fila, self.partida.columna

        puerta = self.mapa.puerta_en(fila, columna)
        if puerta is not None:
            self.partida.viajar(*puerta)
            self.al_entrar()
            return

        if self.mapa.tile(fila, columna) == "H":
            self._dialogo(["Está cerrado con llave."])
            return

        if self.mapa.es_hierba_alta(fila, columna):
            self._comprobar_encuentro()

    def _comprobar_encuentro(self):
        if not self.mapa.encuentros:
            return
        if random.randint(1, 100) > A.PROB_ENCUENTRO:
            return
        salvaje = self.mapa.area.crear_pokemon_salvaje()
        from .batalla import EscenaBatalla
        self.bloqueado = True
        self.gestor.apilar(EscenaBatalla(self.juego, pokemon_salvaje=salvaje),
                           con_fundido=True)

    # =========================================================================
    # INTERACCIÓN
    # =========================================================================

    def interactuar(self):
        dy, dx = DIRECCIONES[self.partida.direccion]
        fila = self.partida.fila + dy
        columna = self.partida.columna + dx

        npc = self.mapa.npc_en(fila, columna)
        if npc is None and self.mapa.tile(fila, columna) == "m":
            # Hablar por encima del mostrador.
            npc = self.mapa.npc_en(fila + dy, columna + dx)
        if npc is not None:
            npc.direccion = self._direccion_opuesta(self.partida.direccion)
            self._hablar(npc)
            return

        tile = self.mapa.tile(fila, columna)
        if tile == "c":
            self._dialogo([f"{self.mapa.titulo}.",
                           "Un cartel de madera con el mapa de la zona."])
        elif tile == "M":
            self._dialogo(["La máquina de curación zumba suavemente."])
        elif tile == "E":
            self._dialogo(["Estanterías llenas de objetos... todos con "
                           "precio."])
        elif tile == "i":
            self._dialogo(["Una estatua de un antiguo campeón."])
        elif tile == "~":
            self._dialogo(["El agua está helada. Mejor no."])

    @staticmethod
    def _direccion_opuesta(direccion):
        return {"arriba": "abajo", "abajo": "arriba",
                "izquierda": "derecha", "derecha": "izquierda"}[direccion]

    def _dialogo(self, mensajes, al_terminar=None):
        self.bloqueado = True

        def terminar():
            self.bloqueado = False
            if al_terminar:
                al_terminar()

        self.gestor.apilar(EscenaDialogo(self.juego, mensajes, terminar))

    def _hablar(self, npc):
        acciones = {
            "tienda": self._abrir_tienda,
            "curar": self._curar_equipo,
            "lider": lambda: self._retar(npc),
            "campeon": lambda: self._retar_campeon(npc),
            "entrenador_bosque": lambda: self._retar_entrenador_bosque(npc),
        }
        accion = acciones.get(npc.accion)
        if accion is None:
            self._dialogo(npc.dialogo)
            return
        if npc.derrotado and npc.accion in ("lider", "campeon",
                                            "entrenador_bosque"):
            self._dialogo([f"{npc.nombre}: Fue un gran combate. "
                           f"¡Sigue entrenando!"])
            return
        self._dialogo(list(npc.dialogo), accion)

    # -- Acciones concretas --------------------------------------------------

    def _abrir_tienda(self):
        from .tienda import EscenaTienda
        self.bloqueado = True
        self.gestor.apilar(EscenaTienda(self.juego))

    def _curar_equipo(self):
        from .. import fabrica
        fabrica.curar_equipo(self.partida.jugador)
        self.partida.curaciones += 1
        self._dialogo([
            "Enfermera Joy: Deja que me lleve a tus Pokémon un momento...",
            "¡Listo! Tus Pokémon están como nuevos.",
            "Esperamos volver a verte pronto.",
        ])

    def _retar(self, npc):
        from .batalla import EscenaBatalla
        from .. import lideres

        entrenador = lideres.construir_entrenador(npc.datos)
        self.bloqueado = True

        def al_ganar():
            npc.derrotado = True
            self.partida.insignias.add(npc.datos["insignia"])

        self.gestor.apilar(
            EscenaBatalla(self.juego, entrenador_rival=entrenador,
                          npc=npc, al_ganar=al_ganar,
                          mensajes_victoria=npc.datos.get("victoria"),
                          mensajes_derrota=npc.datos.get("derrota")),
            con_fundido=True)

    def _retar_campeon(self, npc):
        from .. import lideres

        if len(self.partida.insignias) < len(lideres.LIDERES):
            faltan = len(lideres.LIDERES) - len(self.partida.insignias)
            self._dialogo([
                f"Lance: Todavía te faltan {faltan} insignia(s).",
                "Vuelve cuando hayas vencido a los seis líderes.",
            ])
            return
        self._dialogo(lideres.CAMPEON["dialogo_reto"],
                      lambda: self._retar(npc))

    def _retar_entrenador_bosque(self, npc):
        from .batalla import EscenaBatalla
        from .. import lideres

        entrenador = lideres.entrenador_bosque()
        self.bloqueado = True

        def al_ganar():
            npc.derrotado = True

        self.gestor.apilar(
            EscenaBatalla(self.juego, entrenador_rival=entrenador, npc=npc,
                          al_ganar=al_ganar,
                          mensajes_victoria=["¡Qué rápido! Necesito entrenar más."],
                          mensajes_derrota=["¡Te dije que era bueno!"]),
            con_fundido=True)

    # =========================================================================
    # DIBUJADO
    # =========================================================================

    def _posicion_pixel(self):
        """Posición del jugador en píxeles, interpolando el paso en curso."""
        x = self.partida.columna * A.TILE
        y = self.partida.fila * A.TILE
        if self.destino is not None:
            fila_d, columna_d = self.destino
            t = max(0.0, min(1.0, self.progreso_paso))
            x += (columna_d - self.partida.columna) * A.TILE * t
            y += (fila_d - self.partida.fila) * A.TILE * t
        return x, y

    def _camara(self, x_jugador, y_jugador):
        ancho_mapa = self.mapa.ancho * A.TILE
        alto_mapa = self.mapa.alto * A.TILE
        if ancho_mapa <= A.ANCHO:
            camara_x = -(A.ANCHO - ancho_mapa) // 2
        else:
            camara_x = int(x_jugador + A.TILE // 2 - A.ANCHO // 2)
            camara_x = max(0, min(camara_x, ancho_mapa - A.ANCHO))
        if alto_mapa <= A.ALTO:
            camara_y = -(A.ALTO - alto_mapa) // 2
        else:
            camara_y = int(y_jugador + A.TILE // 2 - A.ALTO // 2)
            camara_y = max(0, min(camara_y, alto_mapa - A.ALTO))
        return camara_x, camara_y

    def dibujar(self, pantalla):
        pantalla.fill((16, 24, 32) if self.mapa.interior else (72, 128, 200))

        x_jugador, y_jugador = self._posicion_pixel()
        camara_x, camara_y = self._camara(x_jugador, y_jugador)
        fase = int(self.animacion * 4) % 4

        self._dibujar_terreno(pantalla, camara_x, camara_y, fase)
        self._dibujar_edificios(pantalla, camara_x, camara_y)
        self._dibujar_entidades(pantalla, camara_x, camara_y,
                                x_jugador, y_jugador)
        self._dibujar_hierba_delantera(pantalla, camara_x, camara_y, fase,
                                       x_jugador, y_jugador)
        self._dibujar_hud(pantalla)

    def _dibujar_terreno(self, pantalla, camara_x, camara_y, fase):
        primera_columna = max(0, camara_x // A.TILE)
        ultima_columna = min(self.mapa.ancho,
                             (camara_x + A.ANCHO) // A.TILE + 1)
        primera_fila = max(0, camara_y // A.TILE)
        ultima_fila = min(self.mapa.alto, (camara_y + A.ALTO) // A.TILE + 1)

        for fila in range(primera_fila, ultima_fila):
            for columna in range(primera_columna, ultima_columna):
                caracter = self.mapa.tile(fila, columna)
                nombre = M.TILES.get(caracter, "hierba")
                if caracter == '"':
                    continue  # se dibuja en dos capas más abajo
                tile = recursos.tile(nombre, fase if nombre == "agua" else 0)
                pantalla.blit(tile, (columna * A.TILE - camara_x,
                                     fila * A.TILE - camara_y))

        # Capa trasera de la hierba alta (por debajo de los personajes).
        for fila in range(primera_fila, ultima_fila):
            for columna in range(primera_columna, ultima_columna):
                if self.mapa.tile(fila, columna) == '"':
                    tile = recursos.tile("hierba_alta", (fase // 2) % 2)
                    pantalla.blit(tile, (columna * A.TILE - camara_x,
                                         fila * A.TILE - camara_y))

    def _dibujar_edificios(self, pantalla, camara_x, camara_y):
        for tipo, columna, fila, ancho, alto, letra in self.mapa.edificios:
            sprite = recursos.edificio(tipo, ancho, alto, letra)
            pantalla.blit(sprite, (columna * A.TILE - camara_x,
                                   fila * A.TILE - camara_y))
        # Las puertas van encima de la fachada.
        for fila in range(self.mapa.alto):
            for columna in range(len(self.mapa.matriz[fila])):
                if self.mapa.tile(fila, columna) in M.PUERTAS_EDIFICIO:
                    pantalla.blit(recursos.tile("puerta"),
                                  (columna * A.TILE - camara_x,
                                   fila * A.TILE - camara_y))

    def _dibujar_entidades(self, pantalla, camara_x, camara_y,
                           x_jugador, y_jugador):
        entidades = [(npc.fila, "npc", npc) for npc in self.mapa.npcs]
        entidades.append((y_jugador / A.TILE, "jugador", None))
        entidades.sort(key=lambda e: e[0])

        for _, tipo, dato in entidades:
            if tipo == "npc":
                sprite = recursos.personaje(dato.tipo_sprite, dato.direccion, 0)
                x = dato.columna * A.TILE - camara_x
                y = dato.fila * A.TILE - camara_y - 6
            else:
                frame = self.frame_paso if self.destino is not None else 0
                sprite = recursos.personaje("jugador",
                                            self.partida.direccion, frame)
                x = x_jugador - camara_x
                y = y_jugador - camara_y - 6
            self._sombra(pantalla, x, y)
            pantalla.blit(sprite, (x, y))

    @staticmethod
    def _sombra(pantalla, x, y):
        sombra = pygame.Surface((12, 5), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 70), sombra.get_rect())
        pantalla.blit(sombra, (x + 2, y + 18))

    def _dibujar_hierba_delantera(self, pantalla, camara_x, camara_y, fase,
                                  x_jugador, y_jugador):
        """Repinta la mitad baja de la hierba alta para que tape los pies."""
        tile = recursos.tile("hierba_alta", (fase // 2) % 2)
        mitad = tile.subsurface((0, A.TILE // 2, A.TILE, A.TILE // 2))
        posiciones = [(self.partida.fila, self.partida.columna)]
        if self.destino is not None:
            posiciones.append(self.destino)
        for fila, columna in posiciones:
            if self.mapa.tile(fila, columna) == '"':
                pantalla.blit(mitad, (columna * A.TILE - camara_x,
                                      fila * A.TILE + A.TILE // 2 - camara_y))

    def _dibujar_hud(self, pantalla):
        if self.tiempo_cartel > 0:
            texto = self.mapa.titulo
            ancho = recursos.fuente(11, True).size(texto)[0] + 24
            rect = pygame.Rect(8, 8, ancho, 22)
            ui.panel(pantalla, rect)
            ui.escribir(pantalla, texto, rect.center, 11, A.UI_TEXTO,
                        negrita=True, centrado=True)
        if not self.mapa.interior:
            equipo = [p for p in self.partida.jugador.equipo_Pokemon
                      if not es_hueco(p)]
            vivos = sum(1 for p in equipo if p.getPs() > 0)
            texto = f"{vivos}/{len(equipo)}"
            rect = pygame.Rect(A.ANCHO - 54, 8, 46, 18)
            ui.panel(pantalla, rect)
            ui.escribir(pantalla, texto, rect.center, 9, A.UI_TEXTO,
                        centrado=True)
