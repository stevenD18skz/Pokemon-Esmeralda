"""Motor de combate para la GUI.

Hereda de :class:`AlgoritmoDeBatalla` (la lógica original de la consola) y sólo
sustituye el canal de mensajes: en vez de imprimir en el terminal y bloquear con
``readchar``, los mensajes se acumulan en una lista y el combate se expresa como
una **cola de eventos** que la escena de batalla va reproduciendo con sus
animaciones.

Qué se reutiliza tal cual de la consola:

* ``Pokemon.Atacar``            -> fórmula de daño, STAB, efectividad y estados.
* ``Estado.ver_si_se_puede_mover`` / ``Estado.realizarDaño`` -> efectos de estado.
* ``realizar_captura_pokemon``  -> fórmula de captura con sus cuatro temblores.
* ``attempt_escape``            -> fórmula de huida.
* ``el_entrenador_puede_seguir``-> condición de derrota de un entrenador.

Qué se reescribe aquí y por qué:

* El orden del turno: en la consola está entrelazado con las llamadas
  bloqueantes de interfaz; aquí hace falta emitir un evento por golpe para
  poder animar barras y sacudidas.
* El reparto de experiencia: ``acciones_al_terminar_la_lucha`` llama a
  ``input()`` al aprender movimientos y al evolucionar, lo que congelaría la
  ventana. Se usa la misma fórmula, pero con diálogos de pygame.
"""

import random

from .consola import (
    AlgoritmoDeBatalla,
    EstadoCombate,
    cursor,
    es_hueco,
    pokemon_vivo,
)
from . import fabrica


class MotorBatalla(AlgoritmoDeBatalla):
    """Combate contra un Pokémon salvaje o contra un entrenador."""

    def __init__(self, jugador, oponente_entrenador=None, pokemon_salvaje=None):
        super().__init__()
        self.PLAYER = jugador
        self.mensajes = []

        if oponente_entrenador is not None:
            self.ENEMY_TRAINER = oponente_entrenador
            self.encounter_type = "ENTRENADOR"
            self.OPPONENTPOKEMON = self._primer_disponible(oponente_entrenador)
        else:
            self.encounter_type = "SALVAJE"
            self.OPPONENTPOKEMON = pokemon_salvaje

        self.CURRENTFIGHTER = self._primer_disponible(jugador)
        self.PokemonesQueLucharon = [self.CURRENTFIGHTER]
        self.capturado = None
        self.resultado = None

    # =========================================================================
    # CANAL DE MENSAJES (sustituye a la interfaz de consola)
    # =========================================================================

    def mensaje_batalla(self, *mensaje, is_input=False, validacion=None,
                        mensaje_raise=""):
        """Sobrescribe el canal de salida: acumula en vez de imprimir."""
        for texto in mensaje:
            texto = self.limpiar(texto)
            if texto:
                self.mensajes.append(texto)
        return None

    @staticmethod
    def limpiar(texto):
        """Quita adornos de emoji repetidos y espacios sobrantes."""
        texto = " ".join(str(texto).split())
        for adorno in ("🩸", "🦝", "🪬", "🧵", "💔", "⚕", "🧶", "🥊", "🔀", "🧊",
                       "💥", "🦽", "👑", "❌", "🌪️", "🏅", "🎆", "🧣", "📉",
                       "🍂", "🍸", "🏃‍♂️", "💊", "🍞", "🌳", "❃", "ႣᄎႣ"):
            texto = texto.replace(adorno, "")
        return " ".join(texto.split())

    def recoger_mensajes(self):
        """Devuelve los mensajes acumulados y vacía la lista."""
        mensajes, self.mensajes = self.mensajes, []
        return mensajes

    def _eventos_mensajes(self):
        return [("msg", m) for m in self.recoger_mensajes()]

    # =========================================================================
    # UTILIDADES DE EQUIPO
    # =========================================================================

    @staticmethod
    def _primer_disponible(entrenador):
        for pokemon in entrenador.equipo_Pokemon:
            if pokemon_vivo(pokemon):
                return pokemon
        return entrenador.equipo_Pokemon[0]

    def equipo_utilizable(self, entrenador):
        """Índices de Pokémon que pueden salir a combatir."""
        return [i for i, p in enumerate(entrenador.equipo_Pokemon)
                if pokemon_vivo(p)]

    @property
    def es_salvaje(self):
        return self.encounter_type != "ENTRENADOR"

    # =========================================================================
    # ACCIONES DEL TURNO
    # =========================================================================

    def movimientos_usables(self, pokemon):
        """Índices de movimientos con nombre y PP disponibles."""
        usables = [i for i, m in enumerate(pokemon.slotsDeMovimientos)
                   if m.getNombre() and m.getPP() > 0]
        if usables:
            return usables
        # Sin PP en ningún movimiento: se recurre al primero con nombre.
        return [i for i, m in enumerate(pokemon.slotsDeMovimientos)
                if m.getNombre()] or [0]

    def elegir_movimiento_rival(self):
        return random.choice(self.movimientos_usables(self.OPPONENTPOKEMON))

    def turno_atacar(self, indice_movimiento_jugador):
        """Ejecuta un turno completo y devuelve la lista de eventos."""
        acciones = {
            id(self.CURRENTFIGHTER): (self.CURRENTFIGHTER, indice_movimiento_jugador,
                                      self.OPPONENTPOKEMON),
            id(self.OPPONENTPOKEMON): (self.OPPONENTPOKEMON,
                                       self.elegir_movimiento_rival(),
                                       self.CURRENTFIGHTER),
        }
        orden = sorted(
            [self.CURRENTFIGHTER, self.OPPONENTPOKEMON],
            key=lambda p: (p.getVelocidad(), random.random()),
            reverse=True,
        )

        eventos = []
        for atacante in orden:
            if atacante.getPs() <= 0:
                continue
            eventos.extend(self._ejecutar_ataque(*acciones[id(atacante)]))
            if acciones[id(atacante)][2].getPs() <= 0:
                break

        eventos.extend(self._daño_por_estado())
        return eventos

    def turno_solo_rival(self):
        """Turno en el que el jugador no ataca (usó un objeto, cambió o falló al huir)."""
        eventos = []
        if self.OPPONENTPOKEMON.getPs() > 0 and self.CURRENTFIGHTER.getPs() > 0:
            eventos.extend(self._ejecutar_ataque(
                self.OPPONENTPOKEMON, self.elegir_movimiento_rival(),
                self.CURRENTFIGHTER))
        eventos.extend(self._daño_por_estado())
        return eventos

    def _ejecutar_ataque(self, atacante, indice_movimiento, objetivo):
        eventos = []
        movimiento = atacante.getMovimiento(indice_movimiento)

        inmovilizado, mensajes = atacante.getEstado().ver_si_se_puede_mover(atacante)
        self.mensaje_batalla(*mensajes)
        eventos.extend(self._eventos_mensajes())
        if inmovilizado:
            return eventos

        eventos.append(("msg", f"¡{atacante.getNombre()} usó {movimiento.getNombre()}!"))
        eventos.append(("ataque", atacante))

        ps_antes = objetivo.getPs()
        self.mensaje_batalla(*atacante.Atacar(objetivo, indice_movimiento))
        mensajes = self.recoger_mensajes()

        if objetivo.getPs() < ps_antes:
            eventos.append(("golpe", objetivo))
            eventos.append(("ps", objetivo))
        eventos.extend(("msg", m) for m in mensajes)

        if objetivo.getPs() <= 0:
            eventos.append(("ko", objetivo))
            eventos.append(("msg", f"¡{objetivo.getNombre()} se debilitó!"))
        return eventos

    def _daño_por_estado(self):
        """Veneno, quemadura, drenadoras... al final del turno."""
        eventos = []
        for afectado, contrario in ((self.CURRENTFIGHTER, self.OPPONENTPOKEMON),
                                    (self.OPPONENTPOKEMON, self.CURRENTFIGHTER)):
            if afectado.getPs() <= 0:
                continue
            self.mensaje_batalla(*afectado.getEstado().realizarDaño(afectado, contrario))
            mensajes = self.recoger_mensajes()
            if mensajes:
                eventos.extend(("msg", m) for m in mensajes)
                eventos.append(("ps", afectado))
                eventos.append(("ps", contrario))
                if afectado.getPs() <= 0:
                    eventos.append(("ko", afectado))
                    eventos.append(("msg", f"¡{afectado.getNombre()} se debilitó!"))
        return eventos

    # -- Objetos -------------------------------------------------------------

    def usar_medicina(self, objeto, pokemon_objetivo):
        """Aplica una medicina. Devuelve ``(se_usó, eventos)``."""
        ps_antes = pokemon_objetivo.getPs()
        usado, mensajes = pokemon_objetivo.recibir_objeto(objeto)
        eventos = [("msg", f"{self.PLAYER.getNombre()} usó {objeto.getNombre()}.")]
        eventos.extend(("msg", self.limpiar(m)) for m in mensajes)
        if pokemon_objetivo.getPs() != ps_antes:
            eventos.append(("ps", pokemon_objetivo))
        if not usado:
            eventos.append(("msg", f"No tuvo ningún efecto en "
                                   f"{pokemon_objetivo.getNombre()}."))
        return usado, eventos

    def lanzar_pokeball(self, ball):
        """Intenta capturar. Devuelve ``(capturado, temblores, eventos)``.

        La fórmula es la de la consola (``realizar_captura_pokemon``); aquí sólo
        se deduce el número de temblores a partir de sus propios mensajes para
        poder animar la pokéball.
        """
        eventos = [("msg", f"{self.PLAYER.getNombre()} lanzó una "
                           f"{ball.getNombre()}!")]
        exito = self.realizar_captura_pokemon(ball)
        mensajes = self.recoger_mensajes()
        temblores = sum(1 for m in mensajes if "REBOTA" in m.upper())
        if exito and temblores == 0:
            temblores = 4
        eventos.append(("pokeball", temblores, exito))

        if exito:
            self.capturado = self.OPPONENTPOKEMON
            eventos.append(("msg", f"¡{self.OPPONENTPOKEMON.getNombre()} fue "
                                   f"atrapado!"))
            if self.OPPONENTPOKEMON not in self.PLAYER.equipo_Pokemon:
                hueco = next((i for i, p in enumerate(self.PLAYER.equipo_Pokemon)
                              if es_hueco(p)), None)
                if hueco is not None:
                    self.PLAYER.equipo_Pokemon[hueco] = self.OPPONENTPOKEMON
                    eventos.append(("msg", f"{self.OPPONENTPOKEMON.getNombre()} "
                                           f"se unió al equipo."))
                else:
                    eventos.append(("msg", "Tu equipo está lleno: se envió al "
                                           "sistema de almacenamiento."))
            self.resultado = EstadoCombate.VICTORIA
        else:
            eventos.append(("msg", f"¡Oh, no! ¡{self.OPPONENTPOKEMON.getNombre()} "
                                   f"se escapó de la ball!"))
        return exito, temblores, eventos

    def huir(self):
        """Intenta escapar. Devuelve ``(escapó, eventos)``."""
        if not self.es_salvaje:
            return False, [("msg", "¡No puedes huir de un combate contra un "
                                   "entrenador!")]
        escapo = self.attempt_escape()
        eventos = [("msg", "¡Escapaste sin problemas!" if escapo
                    else "¡No has podido escapar!")]
        self.recoger_mensajes()
        if escapo:
            self.resultado = EstadoCombate.HUIDA
        return escapo, eventos

    def cambiar_pokemon(self, indice):
        """Cambia el Pokémon activo del jugador por el del índice dado."""
        equipo = self.PLAYER.equipo_Pokemon
        saliente = self.CURRENTFIGHTER
        entrante = equipo[indice]
        posicion = equipo.index(saliente)
        equipo[posicion], equipo[indice] = equipo[indice], equipo[posicion]
        self.CURRENTFIGHTER = entrante
        if entrante not in self.PokemonesQueLucharon:
            self.PokemonesQueLucharon.append(entrante)
        eventos = []
        if saliente.getPs() > 0:
            eventos.append(("msg", f"¡{saliente.getNombre()}, vuelve!"))
        eventos.append(("cambio", entrante))
        eventos.append(("msg", f"¡Adelante, {entrante.getNombre()}!"))
        return eventos

    # =========================================================================
    # FIN DE COMBATE
    # =========================================================================

    def rival_puede_seguir(self):
        if self.es_salvaje:
            return self.OPPONENTPOKEMON.getPs() > 0
        return self.el_entrenador_puede_seguir(self.ENEMY_TRAINER)

    def jugador_puede_seguir(self):
        return self.el_entrenador_puede_seguir(self.PLAYER)

    def siguiente_pokemon_rival(self):
        """Saca el siguiente Pokémon del entrenador rival."""
        siguiente = self._primer_disponible(self.ENEMY_TRAINER)
        self.OPPONENTPOKEMON = siguiente
        return [("msg", f"{self.ENEMY_TRAINER.getNombre()} sacó a "
                        f"{siguiente.getNombre()}!"),
                ("rival_entra", siguiente)]

    def repartir_experiencia(self):
        """Experiencia, EV, subidas de nivel y evoluciones tras una victoria.

        Misma fórmula que ``acciones_al_terminar_la_lucha`` de la consola, pero
        sin las llamadas a ``input()`` que allí bloquean el turno.
        """
        participantes = [p for p in self.PokemonesQueLucharon if p.getPs() > 0]
        if not participantes:
            return []

        derrotado = self.OPPONENTPOKEMON
        ganancia = round(
            round((derrotado.getExp_Base() * derrotado.getNivel() * 1.5) / 7)
            / len(participantes)
        )
        eventos = []
        for pokemon in participantes:
            pokemon.setExperiencia(ganancia)
            pokemon.setPuntosDeEzfuerzo(derrotado.getPuntosBlindar())
            eventos.append(("msg", f"{pokemon.getNombre()} ganó {ganancia} "
                                   f"puntos de experiencia."))
            eventos.append(("exp", pokemon))
            eventos.extend(self._comprobar_nivel(pokemon))
        self.PokemonesQueLucharon = [p for p in self.PokemonesQueLucharon
                                     if p.getPs() > 0]
        return eventos

    def _comprobar_nivel(self, pokemon):
        eventos = []
        for nivel in range(pokemon.getNivel() + 1, 101):
            requerida = pokemon.Establecer_exp(pokemon.getFormula(), nivel)
            if pokemon.getExperiencia() < requerida:
                break
            self._subir_nivel(pokemon, nivel)
            eventos.append(("nivel", pokemon, nivel))
            eventos.append(("msg", f"¡{pokemon.getNombre()} subió al nivel "
                                   f"{nivel}!"))
            eventos.extend(self._aprender_movimiento(pokemon, nivel))
            eventos.extend(self._comprobar_evolucion(pokemon))
        return eventos

    @staticmethod
    def _subir_nivel(pokemon, nivel):
        """Sube el nivel conservando el daño acumulado (no cura del todo)."""
        ps_antes = pokemon.getPs()
        maximo_antes = pokemon.getMps()
        pokemon.nivel = nivel
        pokemon.Establecer_Stats()
        ganancia_maxima = pokemon.getMps() - maximo_antes
        pokemon.setPs(max(1, min(pokemon.getMps(), ps_antes + ganancia_maxima)))

    def _aprender_movimiento(self, pokemon, nivel):
        """Aprende el movimiento del nivel si queda un hueco libre."""
        fila = cursor.execute(
            "SELECT pm.id_movimiento FROM pokemon p "
            "JOIN pokemon_movimiento pm ON pm.id_pokemon = p.id_pokemon "
            "WHERE p.nombre = ? AND pm.nivel = ?",
            (pokemon.getNombre(), nivel),
        ).fetchone()
        if fila is None:
            return []

        nuevo = fabrica.crear_movimiento(fila[0])
        if any(m.getNombre() == nuevo.getNombre()
               for m in pokemon.slotsDeMovimientos):
            return []

        hueco = next((i for i, m in enumerate(pokemon.slotsDeMovimientos)
                      if not m.getNombre()), None)
        if hueco is None:
            return [("msg", f"{pokemon.getNombre()} intentó aprender "
                            f"{nuevo.getNombre()}, pero ya conoce cuatro "
                            f"movimientos.")]
        pokemon.slotsDeMovimientos[hueco] = nuevo
        return [("msg", f"¡{pokemon.getNombre()} aprendió {nuevo.getNombre()}!")]

    def _comprobar_evolucion(self, pokemon):
        evolucion = pokemon.se_puede_evolucionar()
        self.recoger_mensajes()
        if evolucion is None:
            return []
        equipo = self.PLAYER.equipo_Pokemon
        if pokemon not in equipo:
            return []
        indice = equipo.index(pokemon)
        evolucion.setPs(min(evolucion.getMps(), max(1, pokemon.getPs())))
        equipo[indice] = evolucion
        if self.CURRENTFIGHTER is pokemon:
            self.CURRENTFIGHTER = evolucion
        self.PokemonesQueLucharon = [evolucion if p is pokemon else p
                                     for p in self.PokemonesQueLucharon]
        return [
            ("msg", f"¿Qué? ¡{pokemon.getNombre()} está evolucionando!"),
            ("evolucion", pokemon, evolucion),
            ("msg", f"¡Enhorabuena! ¡{pokemon.getNombre()} evolucionó a "
                    f"{evolucion.getNombre()}!"),
        ]

    def recompensa_final(self, victoria):
        """Dinero ganado o perdido al terminar un combate de entrenador."""
        if self.es_salvaje:
            return []
        if victoria:
            premio = int(getattr(self.ENEMY_TRAINER, "dinero", 1000) or 1000)
            premio = max(500, min(premio, 10000))
            self.PLAYER.setDinero(self.PLAYER.getDinero() + premio)
            return [("msg", f"¡Has vencido a {self.ENEMY_TRAINER.getNombre()}! "
                            f"Ganaste {premio}$.")]
        perdida = min(1000, self.PLAYER.getDinero())
        self.PLAYER.setDinero(self.PLAYER.getDinero() - perdida)
        return [("msg", f"Perdiste el combate y pagaste {perdida}$...")]
