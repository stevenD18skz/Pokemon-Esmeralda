"""Escenas y gestor de escenas (pila con transiciones de fundido)."""

import pygame

from . import ajustes as A
from . import ui


class Escena:
    """Escena base. Las subclases sobrescriben ``manejar_evento``/``actualizar``/``dibujar``."""

    #: Si es ``True``, la escena de debajo se sigue dibujando (menús superpuestos).
    transparente = False

    def __init__(self, juego):
        self.juego = juego

    # Ciclo de vida ----------------------------------------------------------
    def al_entrar(self):
        """Se llama cada vez que la escena pasa a estar en la cima de la pila."""

    def al_salir(self):
        """Se llama cuando la escena deja de estar en la cima."""

    # Bucle ------------------------------------------------------------------
    def manejar_evento(self, evento):
        """Procesa un evento de pygame."""

    def actualizar(self, dt):
        """Actualiza la lógica de la escena. ``dt`` en segundos."""

    def dibujar(self, pantalla):
        """Dibuja la escena en la superficie interna."""

    # Atajos -----------------------------------------------------------------
    @property
    def gestor(self):
        return self.juego.gestor


class GestorEscenas:
    """Pila de escenas con transición de fundido entre cambios."""

    DURACION_FUNDIDO = 0.22

    def __init__(self):
        self.pila = []
        self._pendiente = None
        self._fase = None          # None | "salida" | "entrada"
        self._t = 0.0
        self.alfa = 0

    # -- Consultas -----------------------------------------------------------
    @property
    def actual(self):
        return self.pila[-1] if self.pila else None

    @property
    def en_transicion(self):
        return self._fase is not None

    # -- Operaciones ---------------------------------------------------------
    def apilar(self, escena, con_fundido=False):
        self._operar(("apilar", escena), con_fundido)

    def desapilar(self, con_fundido=False):
        self._operar(("desapilar", None), con_fundido)

    def reemplazar(self, escena, con_fundido=True):
        self._operar(("reemplazar", escena), con_fundido)

    def desapilar_hasta(self, tipo, con_fundido=True):
        """Cierra escenas hasta que la cima sea del tipo indicado."""
        self._operar(("desapilar_hasta", tipo), con_fundido)

    def _operar(self, operacion, con_fundido):
        if con_fundido:
            self._pendiente = operacion
            self._fase = "salida"
            self._t = 0.0
        else:
            self._aplicar(operacion)

    def _aplicar(self, operacion):
        accion, dato = operacion
        if self.actual is not None:
            self.actual.al_salir()
        if accion == "apilar":
            self.pila.append(dato)
        elif accion == "desapilar":
            if self.pila:
                self.pila.pop()
        elif accion == "reemplazar":
            if self.pila:
                self.pila.pop()
            self.pila.append(dato)
        elif accion == "desapilar_hasta":
            while len(self.pila) > 1 and not isinstance(self.pila[-1], dato):
                self.pila.pop()
        if self.actual is not None:
            self.actual.al_entrar()

    # -- Bucle ---------------------------------------------------------------
    def manejar_evento(self, evento):
        if self.en_transicion:
            return
        if self.actual is not None:
            self.actual.manejar_evento(evento)

    def actualizar(self, dt):
        if self._fase is not None:
            self._t += dt
            avance = min(1.0, self._t / self.DURACION_FUNDIDO)
            if self._fase == "salida":
                self.alfa = 255 * avance
                if avance >= 1.0:
                    self._aplicar(self._pendiente)
                    self._pendiente = None
                    self._fase = "entrada"
                    self._t = 0.0
            else:
                self.alfa = 255 * (1.0 - avance)
                if avance >= 1.0:
                    self._fase = None
                    self.alfa = 0
            return
        if self.actual is not None:
            self.actual.actualizar(dt)

    def dibujar(self, pantalla):
        # Dibuja de abajo hacia arriba todas las escenas transparentes de la cima.
        inicio = len(self.pila) - 1
        while inicio > 0 and self.pila[inicio].transparente:
            inicio -= 1
        for escena in self.pila[inicio:]:
            escena.dibujar(pantalla)
        if self.alfa > 0:
            ui.transicion_fundido(pantalla, self.alfa)


# =============================================================================
# ESCENA DE DIÁLOGO GENÉRICA
# =============================================================================


class EscenaDialogo(Escena):
    """Muestra una secuencia de mensajes sobre la escena anterior."""

    transparente = True

    def __init__(self, juego, mensajes, al_terminar=None, retrato=None):
        super().__init__(juego)
        self.mensajes = list(mensajes)
        self.al_terminar = al_terminar
        self.retrato = retrato
        self.indice = 0
        self.cuadro = ui.CuadroTexto((8, A.ALTO - 62, A.ANCHO - 16, 54))

    def al_entrar(self):
        if self.mensajes:
            self.cuadro.mostrar(self.mensajes[0])

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key not in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z,
                              pygame.K_e, pygame.K_ESCAPE):
            return
        if not self.cuadro.terminado:
            self.cuadro.completar()
            return
        if self.cuadro.hay_mas_paginas:
            self.cuadro.siguiente()
            return
        self.indice += 1
        if self.indice < len(self.mensajes):
            self.cuadro.mostrar(self.mensajes[self.indice])
        else:
            self.gestor.desapilar()
            if self.al_terminar:
                self.al_terminar()

    def actualizar(self, dt):
        self.cuadro.actualizar()

    def dibujar(self, pantalla):
        if self.retrato is not None:
            rect = self.retrato.get_rect()
            rect.bottomleft = (10, A.ALTO - 66)
            pantalla.blit(self.retrato, rect)
        self.cuadro.dibujar(pantalla)
