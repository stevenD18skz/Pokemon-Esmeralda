"""Escena de la Tienda Pokémon: comprar y vender objetos.

El catálogo y los precios salen de :class:`Tienda` (``Estrucutra.py``), los
objetos se instancian con ``crearItem`` y el inventario del jugador se gestiona
con los métodos de :class:`Mochila`. Aquí sólo se sustituyen los menús de
consola por menús de pygame.
"""

import pygame

from .. import ajustes as A
from .. import fabrica
from .. import ui
from ..consola import Tienda, crearItem
from ..escena import Escena
from ..recursos import recursos

TECLAS_ACEPTAR = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_e)
TECLAS_CANCELAR = (pygame.K_ESCAPE, pygame.K_x, pygame.K_BACKSPACE)


class EscenaTienda(Escena):
    """Menús de compra y venta superpuestos al interior de la tienda."""

    transparente = True

    def __init__(self, juego):
        super().__init__(juego)
        self.tienda = Tienda()
        self.tienda.cliente = juego.partida.jugador
        self.cuadro = ui.CuadroTexto(pygame.Rect(6, 178, 308, 56))
        self.estado = "principal"
        self.menu = None
        self.objeto = None
        self.precio = 0
        self.cantidad = 1
        self.maximo = 1
        self.mensaje_temporal = None
        self._menu_principal()

    # =========================================================================
    # ATAJOS
    # =========================================================================

    @property
    def jugador(self):
        return self.juego.partida.jugador

    @property
    def mochila(self):
        return self.jugador.getMochila()

    # =========================================================================
    # MENÚS
    # =========================================================================

    def _menu_principal(self):
        self.estado = "principal"
        self.menu = ui.Menu(["COMPRAR", "VENDER", "SALIR"],
                            pygame.Rect(200, 96, 114, 74), alto_fila=18)
        self.cuadro.mostrar("¿En qué puedo ayudarte?")

    def _menu_comprar(self):
        self.estado = "comprar"
        entradas = [(nombre, compra) for nombre, compra, _ in self.tienda.inventario]
        entradas.append(("SALIR", None))
        self.menu = ui.Menu(entradas, pygame.Rect(6, 96, 308, 138),
                            alto_fila=15, titulo="COMPRAR")
        self.cuadro.activo = False

    def _menu_vender(self):
        self.estado = "vender"
        entradas = []
        for bolsillo in (self.mochila.bolsilloDeMedicina,
                         self.mochila.bolsilloDePokeBalls):
            for objeto, cantidad in bolsillo:
                if cantidad > 0:
                    entradas.append((objeto, cantidad))
        entradas.append((None, 0))
        self.menu = ui.Menu(entradas, pygame.Rect(6, 96, 308, 138),
                            alto_fila=15, titulo="VENDER")
        self.cuadro.activo = False

    def _menu_cantidad(self, comprando):
        self.estado = "cantidad_compra" if comprando else "cantidad_venta"
        self.cantidad = 1
        if comprando:
            self.maximo = max(1, min(99, self.jugador.getDinero() // max(1, self.precio)))
        self.cuadro.activo = False

    # =========================================================================
    # ENTRADA
    # =========================================================================

    def manejar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        self.mensaje_temporal = None
        manejadores = {
            "principal": self._tecla_principal,
            "comprar": self._tecla_comprar,
            "vender": self._tecla_vender,
            "cantidad_compra": lambda t: self._tecla_cantidad(t, True),
            "cantidad_venta": lambda t: self._tecla_cantidad(t, False),
            "mensaje": self._tecla_mensaje,
        }
        manejadores[self.estado](evento.key)

    def _tecla_principal(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_CANCELAR:
            self._salir()
        elif tecla in TECLAS_ACEPTAR:
            opcion = self.menu.seleccion
            if opcion == "COMPRAR":
                self._menu_comprar()
            elif opcion == "VENDER":
                self._menu_vender()
            else:
                self._salir()

    def _tecla_comprar(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_CANCELAR:
            self._menu_principal()
            return
        if tecla not in TECLAS_ACEPTAR:
            return
        nombre, precio = self.menu.seleccion
        if precio is None:
            self._menu_principal()
            return
        if self.jugador.getDinero() < precio:
            self._mensaje("No tienes dinero suficiente.")
            return
        self.objeto = crearItem(nombre)
        self.precio = precio
        self._menu_cantidad(True)

    def _tecla_vender(self, tecla):
        if self.menu.manejar_tecla(tecla):
            return
        if tecla in TECLAS_CANCELAR:
            self._menu_principal()
            return
        if tecla not in TECLAS_ACEPTAR:
            return
        objeto, cantidad = self.menu.seleccion
        if objeto is None:
            self._menu_principal()
            return
        self.objeto = objeto
        self.precio = objeto.getPrecioVenta()
        self.maximo = cantidad
        self._menu_cantidad(False)

    def _tecla_cantidad(self, tecla, comprando):
        if tecla in (pygame.K_UP, pygame.K_w):
            self.cantidad = min(self.maximo, self.cantidad + 1)
        elif tecla in (pygame.K_DOWN, pygame.K_s):
            self.cantidad = max(1, self.cantidad - 1)
        elif tecla in (pygame.K_RIGHT, pygame.K_d):
            self.cantidad = min(self.maximo, self.cantidad + 10)
        elif tecla in (pygame.K_LEFT, pygame.K_a):
            self.cantidad = max(1, self.cantidad - 10)
        elif tecla in TECLAS_CANCELAR:
            self._menu_comprar() if comprando else self._menu_vender()
        elif tecla in TECLAS_ACEPTAR:
            self._confirmar(comprando)

    def _tecla_mensaje(self, tecla):
        if not self.cuadro.terminado:
            self.cuadro.completar()
            return
        if self.cuadro.hay_mas_paginas:
            self.cuadro.siguiente()
            return
        self._menu_principal()

    # =========================================================================
    # OPERACIONES
    # =========================================================================

    def _confirmar(self, comprando):
        total = self.precio * self.cantidad
        if comprando:
            if self.jugador.getDinero() < total:
                self._mensaje("No tienes dinero suficiente.")
                return
            self.jugador.setDinero(self.jugador.getDinero() - total)
            self.mochila.guardar_objeto(self.objeto, self.cantidad)
            self._mensaje(f"¡Gracias! Te llevas {self.cantidad} "
                          f"{self.objeto.getNombre()} por {total}$.")
        else:
            fabrica.consumir_objeto(self.mochila, self.objeto, self.cantidad)
            self.jugador.setDinero(self.jugador.getDinero() + total)
            self._mensaje(f"Vendiste {self.cantidad} {self.objeto.getNombre()} "
                          f"por {total}$.")

    def _mensaje(self, texto):
        self.estado = "mensaje"
        self.cuadro.mostrar(texto)

    def _salir(self):
        self.gestor.desapilar()
        escena_mapa = self.gestor.actual
        if escena_mapa is not None:
            escena_mapa.bloqueado = False

    # =========================================================================
    # DIBUJADO
    # =========================================================================

    def actualizar(self, dt):
        self.cuadro.actualizar()
        if self.menu:
            self.menu.actualizar()

    def dibujar(self, pantalla):
        ui.transicion_fundido(pantalla, 90)
        self._cartel_dinero(pantalla)

        if self.estado == "principal":
            self.menu.dibujar(pantalla)
            self.cuadro.dibujar(pantalla)
        elif self.estado == "comprar":
            self.menu.dibujar(pantalla, self._pintar_compra)
            self._descripcion(pantalla)
        elif self.estado == "vender":
            self.menu.dibujar(pantalla, self._pintar_venta)
            self._descripcion(pantalla)
        elif self.estado in ("cantidad_compra", "cantidad_venta"):
            self._dibujar_cantidad(pantalla)
        else:
            self.cuadro.dibujar(pantalla)

        if self.mensaje_temporal:
            ui.escribir(pantalla, self.mensaje_temporal, (10, 84), 9,
                        A.UI_SELECCION)

    def _cartel_dinero(self, pantalla):
        rect = pygame.Rect(6, 6, 118, 24)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, "DINERO", (rect.left + 8, rect.top + 7), 9,
                    A.UI_TEXTO, negrita=True)
        texto = recursos.texto(f"{self.jugador.getDinero()}$", 10, A.UI_TEXTO)
        pantalla.blit(texto, (rect.right - texto.get_width() - 8, rect.top + 7))

    def _pintar_compra(self, destino, entrada, pos, ancho, seleccionado):
        nombre, precio = entrada
        color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
        ui.escribir(destino, nombre, pos, 10, color)
        if precio is not None:
            texto = recursos.texto(f"{precio}$", 10, color)
            destino.blit(texto, (pos[0] + ancho - texto.get_width() - 4, pos[1]))

    def _pintar_venta(self, destino, entrada, pos, ancho, seleccionado):
        objeto, cantidad = entrada
        color = A.UI_SELECCION if seleccionado else A.UI_TEXTO
        if objeto is None:
            ui.escribir(destino, "SALIR", pos, 10, color)
            return
        ui.escribir(destino, objeto.getNombre(), pos, 10, color)
        texto = recursos.texto(f"x{cantidad}   {objeto.getPrecioVenta()}$",
                               10, color)
        destino.blit(texto, (pos[0] + ancho - texto.get_width() - 4, pos[1]))

    def _descripcion(self, pantalla):
        entrada = self.menu.seleccion
        if not entrada:
            return
        rect = pygame.Rect(6, 60, 308, 30)
        ui.panel(pantalla, rect)
        if self.estado == "comprar":
            nombre = entrada[0]
            texto = ("Vuelve pronto." if entrada[1] is None
                     else f"{nombre}: uno de nuestros productos estrella.")
        else:
            texto = ("Cierra el menú de venta." if entrada[0] is None
                     else f"{entrada[0].getNombre()} · te quedan {entrada[1]}.")
        ui.escribir(pantalla, texto, (rect.left + 8, rect.top + 10), 9)

    def _dibujar_cantidad(self, pantalla):
        total = self.precio * self.cantidad
        rect = pygame.Rect(60, 90, 200, 76)
        ui.panel(pantalla, rect)
        ui.escribir(pantalla, self.objeto.getNombre(),
                    (rect.centerx, rect.top + 14), 11, A.UI_TEXTO,
                    negrita=True, centrado=True)
        ui.escribir(pantalla, f"◄  x{self.cantidad:<2}  ►",
                    (rect.centerx, rect.top + 36), 12, A.UI_SELECCION,
                    centrado=True)
        ui.escribir(pantalla, f"Total: {total}$",
                    (rect.centerx, rect.top + 56), 10, A.UI_TEXTO, centrado=True)
        ui.escribir(pantalla, "↑↓ ±1   ←→ ±10   ENTER confirma   X cancela",
                    (A.ANCHO // 2, rect.bottom + 14), 8, A.UI_TEXTO_CLARO,
                    centrado=True, sombra=(0, 0, 0))
