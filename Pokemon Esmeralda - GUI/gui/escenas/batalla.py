"""Escena de combate: menús, animaciones y reproducción de la cola de eventos."""

import math

import pygame

from .. import ajustes as A
from .. import fabrica
from .. import ui
from ..consola import EstadoCombate, es_hueco
from ..escena import Escena
from ..motor_batalla import MotorBatalla
from ..recursos import recursos

TECLAS_ACEPTAR = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_e)
TECLAS_CANCELAR = (pygame.K_ESCAPE, pygame.K_x, pygame.K_BACKSPACE)

# Geometría del escenario
CENTRO_RIVAL = (222, 62)
PLATAFORMA_RIVAL = pygame.Rect(0, 0, 92, 22)
CENTRO_JUGADOR = (78, 134)
PLATAFORMA_JUGADOR = pygame.Rect(0, 0, 110, 26)
CAJA_RIVAL = (10, 12)
CAJA_JUGADOR = (172, 112)
RECT_TEXTO = pygame.Rect(6, 178, 308, 56)
RECT_TEXTO_CORTO = pygame.Rect(6, 178, 158, 56)
RECT_ACCIONES = pygame.Rect(168, 178, 146, 56)
RECT_MOVIMIENTOS = pygame.Rect(6, 178, 228, 56)
RECT_INFO_MOV = pygame.Rect(238, 178, 76, 56)


class EscenaBatalla(Escena):
    """Combate contra un Pokémon salvaje o contra un entrenador."""

    def __init__(self, juego, pokemon_salvaje=None, entrenador_rival=None,
                 npc=None, al_ganar=None, mensajes_victoria=None,
                 mensajes_derrota=None):
        super().__init__(juego)
        self.motor = MotorBatalla(juego.partida.jugador,
                                  oponente_entrenador=entrenador_rival,
                                  pokemon_salvaje=pokemon_salvaje)
        self.npc = npc
        self.al_ganar = al_ganar
        self.mensajes_victoria = list(mensajes_victoria or [])
        self.mensajes_derrota = list(mensajes_derrota or [])

        self.cuadro = ui.CuadroTexto(RECT_TEXTO, lineas_visibles=3)
        self.estado = "eventos"
        self.cola = []
        self.evento = None
        self.temporizador = 0.0
        self.tiempo = 0.0

        self.ps_mostrados = {}
        self.exp_mostrada = self._fraccion_exp(self.motor.CURRENTFIGHTER)
        self.desplazamiento = {}     # id(pokemon) -> (dx, dy) para sacudidas
        self.alfa_sprite = {}        # id(pokemon) -> 0..255
        self.pokeball = None         # estado de la animación de captura
        self.evolucion = None        # (viejo, nuevo, progreso)
        self.menu = None
        self.forzar_cambio = False
        self.resultado = None
        self.motivo_equipo = "cambio"
        self.objeto_pendiente = None
        self.aviso_equipo = None

        self._preparar_ps(self.motor.CURRENTFIGHTER)
        self._preparar_ps(self.motor.OPPONENTPOKEMON)
        juego.partida.registrar_visto(self.motor.OPPONENTPOKEMON.getNombre())
        self._reproducir(self._eventos_intro())

    # =========================================================================
    # PREPARACIÓN
    # =========================================================================

    def _preparar_ps(self, pokemon):
        self.ps_mostrados[id(pokemon)] = float(pokemon.getPs())
        self.alfa_sprite[id(pokemon)] = 255
        self.desplazamiento[id(pokemon)] = (0, 0)

    def _eventos_intro(self):
        rival = self.motor.OPPONENTPOKEMON
        if self.motor.es_salvaje:
            eventos = [("msg", f"¡Un {rival.getNombre()} salvaje apareció!")]
        else:
            nombre = self.motor.ENEMY_TRAINER.getNombre()
            eventos = [("msg", f"¡{nombre} quiere luchar!"),
                       ("msg", f"{nombre} sacó a {rival.getNombre()}!")]
        eventos.append(("msg", f"¡Adelante, {self.motor.CURRENTFIGHTER.getNombre()}!"))
        return eventos

    @staticmethod
    def _fraccion_exp(pokemon):
        try:
            base = pokemon.Establecer_exp(pokemon.getFormula(), pokemon.getNivel())
            siguiente = pokemon.Establecer_exp(pokemon.getFormula(),
                                               pokemon.getNivel() + 1)
            if siguiente <= base:
                return 0.0
            return max(0.0, min(1.0,
                                (pokemon.getExperiencia() - base) / (siguiente - base)))
        except Exception:
            return 0.0

    # =========================================================================
    # ENTRADA
    # =========================================================================

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        manejadores = {
            "eventos": self._tecla_eventos,
            "menu": self._tecla_menu,
            "movimientos": self._tecla_movimientos,
            "mochila": self._tecla_mochila,
            "equipo": self._tecla_equipo,
            "fin": self._tecla_fin,
        }
        manejador = manejadores.get(self.estado)
        if manejador:
            manejador(evento.key)

    def _tecla_eventos(self, tecla):
        if tecla in TECLAS_ACEPTAR and self.evento and self.evento[0] == "msg":
            if not self.cuadro.terminado:
                self.cuadro.completar()
            else:
                self.temporizador = 0.0

    def _tecla_menu(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_ACEPTAR:
            self._elegir_accion(self.menu.seleccion)

    def _tecla_movimientos(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_CANCELAR:
            self._abrir_menu_principal()
        elif tecla in TECLAS_ACEPTAR:
            indice = self.menu.indice
            movimiento = self.motor.CURRENTFIGHTER.slotsDeMovimientos[indice]
            if not movimiento.getNombre():
                return
            if movimiento.getPP() <= 0:
                self._reproducir([("msg", "¡No quedan PP para ese movimiento!")],
                                 volver_a_menu=True)
                return
            self._reproducir(self.motor.turno_atacar(indice))

    def _tecla_mochila(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_CANCELAR:
            self._abrir_menu_principal()
            return
        if tecla not in TECLAS_ACEPTAR:
            return
        entrada = self.menu.seleccion
        if entrada is None:
            return
        objeto, cantidad = entrada
        if cantidad <= 0:
            return
        if objeto.getTipo() == "pokéball":
            self._usar_pokeball(objeto)
        else:
            self.objeto_pendiente = objeto
            self._abrir_equipo(motivo="objeto")

    def _tecla_equipo(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_CANCELAR and not self.forzar_cambio:
            self._abrir_menu_principal()
            return
        if tecla not in TECLAS_ACEPTAR:
            return
        indice = self.menu.seleccion[0]
        equipo = self.motor.PLAYER.equipo_Pokemon
        elegido = equipo[indice]
        if self.motivo_equipo == "objeto":
            self._usar_objeto_en(elegido)
            return
        if elegido is self.motor.CURRENTFIGHTER:
            self.aviso_equipo = f"{elegido.getNombre()} ya está combatiendo."
            return
        if elegido.getPs() <= 0 or es_hueco(elegido):
            self.aviso_equipo = f"{elegido.getNombre()} está debilitado."
            return
        self._preparar_ps(elegido)
        eventos = self.motor.cambiar_pokemon(indice)
        if self.forzar_cambio:
            self.forzar_cambio = False
            self._reproducir(eventos)
        else:
            eventos.extend(self.motor.turno_solo_rival())
            self._reproducir(eventos)

    def _tecla_fin(self, tecla):
        if tecla in TECLAS_ACEPTAR or tecla in TECLAS_CANCELAR:
            self._salir()

    # =========================================================================
    # MENÚS
    # =========================================================================

    def _abrir_menu_principal(self):
        self.estado = "menu"
        self.menu = ui.Menu(["LUCHA", "MOCHILA", "POKÉMON", "HUIDA"],
                            RECT_ACCIONES, columnas=2, alto_fila=20)
        self.cuadro.rect = RECT_TEXTO_CORTO
        self.cuadro.mostrar(f"¿Qué debería hacer "
                            f"{self.motor.CURRENTFIGHTER.getNombre()}?")
        self.cuadro.completar()

    def _elegir_accion(self, opcion):
        if opcion == "LUCHA":
            self._abrir_movimientos()
        elif opcion == "MOCHILA":
            self._abrir_mochila()
        elif opcion == "POKÉMON":
            self._abrir_equipo(motivo="cambio")
        elif opcion == "HUIDA":
            escapo, eventos = self.motor.huir()
            if escapo:
                eventos.append(("fin", EstadoCombate.HUIDA))
                self._reproducir(eventos)
            else:
                eventos.extend(self.motor.turno_solo_rival())
                self._reproducir(eventos)

    def _abrir_movimientos(self):
        self.estado = "movimientos"
        movimientos = self.motor.CURRENTFIGHTER.slotsDeMovimientos
        opciones = [m.getNombre() or "---" for m in movimientos]
        self.menu = ui.Menu(opciones, RECT_MOVIMIENTOS, columnas=2, alto_fila=20)
        self.cuadro.activo = False

    def _abrir_mochila(self):
        self.estado = "mochila"
        mochila = self.motor.PLAYER.getMochila()
        entradas = []
        for objeto, cantidad in mochila.bolsilloDeMedicina:
            entradas.append((objeto, cantidad))
        if self.motor.es_salvaje:
            for objeto, cantidad in mochila.bolsilloDePokeBalls:
                entradas.append((objeto, cantidad))
        self.menu = ui.Menu(entradas, pygame.Rect(6, 150, 308, 84),
                            columnas=1, alto_fila=14, titulo="MOCHILA")
        self.cuadro.activo = False

    def _abrir_equipo(self, motivo="cambio"):
        self.estado = "equipo"
        self.motivo_equipo = motivo
        self.aviso_equipo = None
        equipo = self.motor.PLAYER.equipo_Pokemon
        entradas = [(i, p) for i, p in enumerate(equipo) if not es_hueco(p)]
        self.menu = ui.Menu(entradas, pygame.Rect(6, 120, 308, 114),
                            columnas=1, alto_fila=17, titulo="TU EQUIPO")
        if motivo == "cambio":
            # El cursor empieza sobre el primer Pokémon que sí puede salir.
            for posicion, (_, pokemon) in enumerate(entradas):
                if pokemon.getPs() > 0 and pokemon is not self.motor.CURRENTFIGHTER:
                    self.menu.indice = posicion
                    break
        self.cuadro.activo = False

    def _usar_objeto_en(self, pokemon):
        objeto = self.objeto_pendiente
        usado, eventos = self.motor.usar_medicina(objeto, pokemon)
        if not usado:
            self._reproducir(eventos, volver_a_menu=True)
            return
        fabrica.consumir_objeto(self.motor.PLAYER.getMochila(), objeto, 1)
        eventos.extend(self.motor.turno_solo_rival())
        self._reproducir(eventos)

    def _usar_pokeball(self, ball):
        capturado, temblores, eventos = self.motor.lanzar_pokeball(ball)
        fabrica.consumir_objeto(self.motor.PLAYER.getMochila(), ball, 1)
        if capturado:
            eventos.append(("fin", EstadoCombate.VICTORIA))
        else:
            eventos.extend(self.motor.turno_solo_rival())
        self._reproducir(eventos)

    # =========================================================================
    # REPRODUCCIÓN DE EVENTOS
    # =========================================================================

    def _reproducir(self, eventos, volver_a_menu=False):
        self.estado = "eventos"
        self.cuadro.rect = RECT_TEXTO
        self.cola = list(eventos)
        if volver_a_menu:
            self.cola.append(("volver_menu", None))
        self.evento = None
        self.temporizador = 0.0

    def _siguiente_evento(self):
        if not self.cola:
            self.evento = None
            self._resolver_situacion()
            return
        self.evento = self.cola.pop(0)
        tipo = self.evento[0]
        self.temporizador = 0.0

        if tipo == "msg":
            self.cuadro.mostrar(self.evento[1])
        elif tipo == "golpe":
            self.temporizador = 0.35
        elif tipo == "ataque":
            self.temporizador = 0.28
        elif tipo == "ko":
            self.temporizador = 0.75
        elif tipo in ("cambio", "rival_entra"):
            self._preparar_ps(self.evento[1])
            if tipo == "cambio":
                self.exp_mostrada = self._fraccion_exp(self.evento[1])
            self.temporizador = 0.35
        elif tipo == "nivel":
            self.temporizador = 0.4
        elif tipo == "evolucion":
            self.evolucion = [self.evento[1], self.evento[2], 0.0]
            self.temporizador = 1.8
        elif tipo == "pokeball":
            self.pokeball = {"fase": "lanza", "t": 0.0,
                             "temblores": self.evento[1],
                             "exito": self.evento[2], "hechos": 0}
            self.temporizador = 1.2 + 0.55 * max(1, self.evento[1])
        elif tipo == "fin":
            self.resultado = self.evento[1]
        elif tipo == "volver_menu":
            self.temporizador = 0.0

    def _evento_terminado(self, dt):
        tipo = self.evento[0]
        if tipo == "msg":
            if not self.cuadro.terminado:
                return False
            self.temporizador += dt
            return self.temporizador >= 0.5
        if tipo == "ps":
            pokemon = self.evento[1]
            actual = self.ps_mostrados.get(id(pokemon), pokemon.getPs())
            return abs(actual - pokemon.getPs()) < 0.6
        if tipo == "exp":
            objetivo = self._fraccion_exp(self.evento[1])
            return abs(self.exp_mostrada - objetivo) < 0.02
        if tipo == "volver_menu":
            self._abrir_menu_principal()
            return False
        if tipo == "fin":
            self._terminar()
            return False
        self.temporizador -= dt
        if self.temporizador <= 0:
            if tipo == "evolucion":
                self.evolucion = None
            if tipo == "pokeball":
                self.pokeball = None
            return True
        return False

    def _resolver_situacion(self):
        """Decide qué toca tras vaciarse la cola de eventos."""
        rival = self.motor.OPPONENTPOKEMON
        propio = self.motor.CURRENTFIGHTER

        if self.resultado is not None:
            self._terminar()
            return

        if rival.getPs() <= 0:
            eventos = self.motor.repartir_experiencia()
            if self.motor.es_salvaje or not self.motor.rival_puede_seguir():
                eventos.extend(self.motor.recompensa_final(True))
                eventos.append(("fin", EstadoCombate.VICTORIA))
            else:
                eventos.extend(self.motor.siguiente_pokemon_rival())
            self._reproducir(eventos)
            return

        if propio.getPs() <= 0:
            if not self.motor.jugador_puede_seguir():
                eventos = self.motor.recompensa_final(False)
                eventos.append(("msg", "No te quedan Pokémon en condiciones..."))
                eventos.append(("fin", EstadoCombate.DERROTA))
                self._reproducir(eventos)
                return
            self.forzar_cambio = True
            self._abrir_equipo(motivo="cambio")
            return

        self._abrir_menu_principal()

    def _terminar(self):
        self.estado = "fin"
        victoria = self.resultado == EstadoCombate.VICTORIA
        mensajes = []
        if victoria and self.mensajes_victoria:
            mensajes = self.mensajes_victoria
        elif not victoria and self.mensajes_derrota:
            mensajes = self.mensajes_derrota
        if victoria and self.al_ganar:
            self.al_ganar()
        self.cuadro.rect = RECT_TEXTO
        if mensajes:
            self.cuadro.mostrar(" ".join(mensajes))
        else:
            self.cuadro.mostrar({
                EstadoCombate.VICTORIA: "¡Has ganado el combate!",
                EstadoCombate.DERROTA: "Has perdido el combate...",
                EstadoCombate.HUIDA: "Escapaste del combate.",
            }.get(self.resultado, "Fin del combate."))

    def _salir(self):
        partida = self.juego.partida
        if self.resultado == EstadoCombate.DERROTA:
            from .. import fabrica
            fabrica.curar_equipo(partida.jugador)
            partida.viajar("centro", (9, 6), "abajo")
            partida.mostrar_cartel = True
        self.gestor.desapilar(con_fundido=True)

    # =========================================================================
    # ACTUALIZACIÓN
    # =========================================================================

    def actualizar(self, dt):
        self.tiempo += dt
        self.cuadro.actualizar()
        if self.menu:
            self.menu.actualizar()
        self._lerp_indicadores(dt)
        if self.pokeball:
            self.pokeball["t"] += dt
        if self.evolucion:
            self.evolucion[2] += dt

        if self.estado != "eventos":
            return
        if self.evento is None:
            self._siguiente_evento()
            return
        if self._evento_terminado(dt):
            self._siguiente_evento()

    def _lerp_indicadores(self, dt):
        for pokemon in (self.motor.CURRENTFIGHTER, self.motor.OPPONENTPOKEMON):
            clave = id(pokemon)
            actual = self.ps_mostrados.get(clave, float(pokemon.getPs()))
            objetivo = float(pokemon.getPs())
            velocidad = max(8.0, pokemon.getMps() / 1.1)
            if actual < objetivo:
                actual = min(objetivo, actual + velocidad * dt)
            elif actual > objetivo:
                actual = max(objetivo, actual - velocidad * dt)
            self.ps_mostrados[clave] = actual

        objetivo_exp = self._fraccion_exp(self.motor.CURRENTFIGHTER)
        if self.exp_mostrada < objetivo_exp:
            self.exp_mostrada = min(objetivo_exp, self.exp_mostrada + 0.9 * dt)
        elif self.exp_mostrada > objetivo_exp:
            self.exp_mostrada = max(objetivo_exp, self.exp_mostrada - 2.5 * dt)

    # =========================================================================
    # DIBUJADO
    # =========================================================================

    def dibujar(self, pantalla):
        self._fondo(pantalla)
        self._dibujar_rival(pantalla)
        self._dibujar_propio(pantalla)
        self._dibujar_cajas(pantalla)
        if self.pokeball:
            self._dibujar_pokeball(pantalla)
        if self.evolucion:
            self._dibujar_evolucion(pantalla)
        self._dibujar_interfaz(pantalla)

    def _fondo(self, pantalla):
        pantalla.fill((48, 56, 72))
        # Cielo degradado
        for y in range(0, 176):
            t = y / 176
            color = (int(112 + 96 * t), int(176 + 48 * t), int(232 - 24 * t))
            pygame.draw.line(pantalla, color, (0, y), (A.ANCHO, y))
        pygame.draw.rect(pantalla, (128, 200, 96), (0, 118, A.ANCHO, 58))
        pygame.draw.rect(pantalla, (104, 176, 72), (0, 118, A.ANCHO, 4))

        # Plataformas
        rival = PLATAFORMA_RIVAL.copy()
        rival.center = (CENTRO_RIVAL[0], 96)
        pygame.draw.ellipse(pantalla, (152, 200, 104), rival)
        pygame.draw.ellipse(pantalla, (112, 168, 80), rival, 2)
        propio = PLATAFORMA_JUGADOR.copy()
        propio.center = (CENTRO_JUGADOR[0], 170)
        pygame.draw.ellipse(pantalla, (152, 200, 104), propio)
        pygame.draw.ellipse(pantalla, (112, 168, 80), propio, 2)

    def _sprite_con_efectos(self, pantalla, pokemon, sprite, centro_base):
        clave = id(pokemon)
        dx, dy = self.desplazamiento.get(clave, (0, 0))
        alfa = self.alfa_sprite.get(clave, 255)

        if self.evento and self.evento[0] == "golpe" and self.evento[1] is pokemon:
            dx += int(math.sin(self.tiempo * 60) * 3)
            if int(self.tiempo * 30) % 2 == 0:
                alfa = 90
        if self.evento and self.evento[0] == "ataque" and self.evento[1] is pokemon:
            sentido = -1 if pokemon is self.motor.OPPONENTPOKEMON else 1
            dx += sentido * 5
            dy += -sentido * 3
        if self.evento and self.evento[0] == "ko" and self.evento[1] is pokemon:
            avance = 1.0 - max(0.0, self.temporizador / 0.75)
            dy += int(avance * 30)
            alfa = int(255 * (1.0 - avance))

        rect = sprite.get_rect()
        rect.midbottom = (centro_base[0] + dx, centro_base[1] + dy)
        if alfa < 255:
            copia = sprite.copy()
            copia.set_alpha(max(0, alfa))
            pantalla.blit(copia, rect)
        else:
            pantalla.blit(sprite, rect)
        return rect

    def _dibujar_rival(self, pantalla):
        pokemon = self.motor.OPPONENTPOKEMON
        if self.pokeball and self.pokeball["fase"] != "lanza":
            return
        sprite = recursos.sprite_pokemon(pokemon, False, 58)
        self._sprite_con_efectos(pantalla, pokemon, sprite, (CENTRO_RIVAL[0], 100))

    def _dibujar_propio(self, pantalla):
        pokemon = self.motor.CURRENTFIGHTER
        sprite = recursos.sprite_pokemon(pokemon, True, 66)
        self._sprite_con_efectos(pantalla, pokemon, sprite,
                                 (CENTRO_JUGADOR[0], 176))

    def _dibujar_cajas(self, pantalla):
        rival = self.motor.OPPONENTPOKEMON
        propio = self.motor.CURRENTFIGHTER
        ui.caja_combatiente(pantalla, rival, CAJA_RIVAL, False,
                            self.ps_mostrados.get(id(rival)))
        ui.caja_combatiente(pantalla, propio, CAJA_JUGADOR, True,
                            self.ps_mostrados.get(id(propio)),
                            self.exp_mostrada)
        if not self.motor.es_salvaje:
            ui.bolas_equipo(pantalla, self.motor.ENEMY_TRAINER,
                            (CAJA_RIVAL[0] + 6, CAJA_RIVAL[1] + 42))
        ui.bolas_equipo(pantalla, self.motor.PLAYER,
                        (A.ANCHO - 14, CAJA_JUGADOR[1] - 8), derecha=True)

    def _dibujar_pokeball(self, pantalla):
        info = self.pokeball
        t = info["t"]
        objetivo = (CENTRO_RIVAL[0], 84)
        origen = (CENTRO_JUGADOR[0] + 20, 150)

        if t < 0.55:
            avance = t / 0.55
            x = origen[0] + (objetivo[0] - origen[0]) * avance
            y = origen[1] + (objetivo[1] - origen[1]) * avance - \
                math.sin(avance * math.pi) * 40
            info["fase"] = "lanza"
        else:
            info["fase"] = "cae"
            x, y = objetivo[0], objetivo[1] + 12
            indice = int((t - 0.75) / 0.55)
            if 0 <= indice < info["temblores"]:
                x += math.sin((t - 0.75) * 12) * 5

        self._dibujar_ball(pantalla, int(x), int(y),
                           rotacion=t * 12 if info["fase"] == "lanza" else 0)

        if info["fase"] != "lanza" and not info["exito"] and \
                t > 0.75 + 0.55 * max(1, info["temblores"]):
            info["fase"] = "lanza"  # el Pokémon vuelve a aparecer

    @staticmethod
    def _dibujar_ball(pantalla, x, y, rotacion=0.0):
        """Dibuja una pokéball de 13 px: mitad roja arriba, blanca abajo."""
        radio = 6
        ball = pygame.Surface((radio * 2 + 1, radio * 2 + 1), pygame.SRCALPHA)
        centro = (radio, radio)
        pygame.draw.circle(ball, (248, 248, 248), centro, radio)
        pygame.draw.circle(ball, (232, 64, 56), centro, radio)
        pygame.draw.rect(ball, (248, 248, 248),
                         (0, radio, radio * 2 + 1, radio + 1))
        pygame.draw.circle(ball, (40, 40, 56), centro, radio, 1)
        pygame.draw.line(ball, (40, 40, 56), (0, radio), (radio * 2, radio))
        pygame.draw.circle(ball, (40, 40, 56), centro, 2)
        pygame.draw.circle(ball, (232, 232, 232), centro, 1)
        if rotacion:
            ball = pygame.transform.rotate(ball, rotacion * 20 % 360)
        pantalla.blit(ball, ball.get_rect(center=(x, y)))

    def _dibujar_evolucion(self, pantalla):
        viejo, nuevo, t = self.evolucion
        avance = min(1.0, t / 1.8)
        parpadeo = (math.sin(t * 22) + 1) / 2
        sprite_a = recursos.sprite_pokemon(viejo, True, 66)
        sprite_b = recursos.sprite_pokemon(nuevo, True, 66)
        sprite = sprite_b if parpadeo * (1 - avance) < 0.35 else sprite_a
        blanco = recursos.silueta(sprite, (255, 255, 255))
        rect = sprite.get_rect()
        rect.midbottom = (CENTRO_JUGADOR[0], 176)
        pantalla.blit(blanco if parpadeo > 0.5 else sprite, rect)

    def _dibujar_interfaz(self, pantalla):
        if self.estado == "menu":
            self.cuadro.dibujar(pantalla)
            self.menu.dibujar(pantalla)
        elif self.estado == "movimientos":
            self._dibujar_menu_movimientos(pantalla)
        elif self.estado == "mochila":
            self._dibujar_menu_mochila(pantalla)
        elif self.estado == "equipo":
            self._dibujar_menu_equipo(pantalla)
        else:
            self.cuadro.dibujar(pantalla)

    def _dibujar_menu_movimientos(self, pantalla):
        movimientos = self.motor.CURRENTFIGHTER.slotsDeMovimientos

        def pintar(destino, texto, pos, ancho, seleccionado):
            color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
            ui.escribir(destino, texto, pos, 10, color)

        self.menu.dibujar(pantalla, pintar)

        actual = movimientos[self.menu.indice]
        ui.panel(pantalla, RECT_INFO_MOV)
        if actual.getNombre():
            ui.escribir(pantalla, "PP", (RECT_INFO_MOV.left + 8,
                                         RECT_INFO_MOV.top + 8), 9)
            ui.escribir(pantalla, f"{actual.getPP()}/{actual.getMPP()}",
                        (RECT_INFO_MOV.left + 30, RECT_INFO_MOV.top + 8), 9)
            ui.insignia_tipo(pantalla, actual.getTipo(),
                             (RECT_INFO_MOV.left + 8, RECT_INFO_MOV.top + 22), 58)
            ui.escribir(pantalla, f"Pot {actual.getPotencia()}",
                        (RECT_INFO_MOV.left + 8, RECT_INFO_MOV.top + 38), 9)
        else:
            ui.escribir(pantalla, "---", (RECT_INFO_MOV.left + 8,
                                          RECT_INFO_MOV.top + 20), 9)

    def _dibujar_menu_mochila(self, pantalla):
        def pintar(destino, entrada, pos, ancho, seleccionado):
            objeto, cantidad = entrada
            color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
            ui.escribir(destino, objeto.getNombre(), pos, 10, color)
            texto = recursos.texto(f"x{cantidad}", 10, color)
            destino.blit(texto, (pos[0] + ancho - texto.get_width() - 4, pos[1]))

        self.menu.dibujar(pantalla, pintar)
        if not self.menu.opciones:
            ui.escribir(pantalla, "La mochila está vacía.",
                        (self.menu.rect.left + 14, self.menu.rect.top + 24), 10)

    def _dibujar_menu_equipo(self, pantalla):
        def pintar(destino, entrada, pos, ancho, seleccionado):
            _, pokemon = entrada
            activo = pokemon is self.motor.CURRENTFIGHTER
            color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
            if pokemon.getPs() <= 0:
                color = (168, 120, 120)
            etiqueta = f"{pokemon.getNombre()}{' *' if activo else ''}"
            ui.escribir(destino, etiqueta[:14], pos, 10, color)
            ui.escribir(destino, f"Nv{pokemon.getNivel()}",
                        (pos[0] + 108, pos[1]), 9, color)
            fraccion = pokemon.getPs() / max(1, pokemon.getMps())
            ui.barra(destino, (pos[0] + 148, pos[1] + 3, 60, 5), fraccion,
                     ui.color_vida(fraccion))
            ui.escribir(destino, f"{pokemon.getPs()}/{pokemon.getMps()}",
                        (pos[0] + 216, pos[1]), 9, color)

        self.menu.dibujar(pantalla, pintar)
        pie = self.aviso_equipo or ("Elige un Pokémon para continuar"
                                    if self.forzar_cambio else None)
        if pie:
            ui.escribir(pantalla, pie,
                        (self.menu.rect.left + 14, self.menu.rect.bottom - 12),
                        8, A.UI_SELECCION)
