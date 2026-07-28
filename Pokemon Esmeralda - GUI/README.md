# Pokémon Esmeralda — interfaz gráfica (pygame)

Capa visual 2D, con estética de Game Boy Advance, para el juego que vive en
`Pokemon Esmeralda - consola`.

**La lógica no se ha reescrito.** Esta carpeta sólo dibuja, lee el teclado y
ordena las escenas; los Pokémon, los movimientos, los estados, la mochila, los
entrenadores, las áreas y las fórmulas de combate se importan tal cual desde el
proyecto de consola.

---

## Cómo se ejecuta

```bash
pip install -r "Pokemon Esmeralda - GUI/requirements.txt"
python "Pokemon Esmeralda - GUI/main.py"
```

Opcional, para que los Pokémon se vean con sus sprites reales en vez de con las
siluetas generadas por código:

```bash
python "Pokemon Esmeralda - GUI/descargar_sprites.py"
```

### Controles

| Tecla | Acción |
|---|---|
| `W A S D` / flechas | Moverse, navegar por los menús |
| `ENTER`, `Z` o `E` | Hablar, confirmar, avanzar diálogos |
| `X`, `ESC` | Menú de pausa / cancelar |
| `F11` | Pantalla completa |

---

## Qué hay dentro

| Escena | Contenido |
|---|---|
| **Título + inicial** | Elección entre Treecko, Torchic y Mudkip |
| **Pueblo Esmeralda** | Centro Pokémon, Tienda, Salón de Líderes, casas y NPC |
| **Bosque Verde** | Hierba alta con encuentros salvajes y un entrenador |
| **Playa Perla** | Zona de paseo con arena, palmeras y mar |
| **Tienda Pokémon** | Comprar y vender con selección de cantidad |
| **Centro Pokémon** | Curación completa del equipo |
| **Salón de Líderes** | Seis líderes de gimnasio + Lance, el campeón |
| **Combate** | Menús de lucha/mochila/cambio/huida, barras animadas, capturas, subidas de nivel y evoluciones |
| **Menú de pausa** | Pokédex, equipo, mochila y tarjeta de entrenador |

El campeón sólo acepta el reto cuando tienes las seis insignias. Si pierdes un
combate, tu equipo se cura y apareces en el Centro Pokémon.

---

## Arquitectura

```
Pokemon Esmeralda - GUI/
├── main.py                  punto de entrada
├── descargar_sprites.py     descarga opcional de sprites
├── assets/pokemon/          PNG de Pokémon (opcional, no versionado)
└── gui/
    ├── consola.py           ← puente con la lógica de consola
    ├── ajustes.py           resolución, paleta, constantes
    ├── pixelart.py          tiles, edificios y personajes dibujados por código
    ├── recursos.py          caché de fuentes, tiles y sprites
    ├── ui.py                paneles, cuadros de texto, menús, barras de vida
    ├── escena.py            escena base + pila de escenas con fundidos
    ├── fabrica.py           creación de Pokémon y entrenadores
    ├── mapas.py             áreas, edificios, NPC y puertas
    ├── lideres.py           fichas del Salón de Líderes
    ├── motor_batalla.py     combate (subclase de AlgoritmoDeBatalla)
    ├── juego.py             estado de partida y bucle principal
    └── escenas/             titulo, mapa, batalla, tienda, menu
```

### Qué se reutiliza de la consola

Importado y usado sin cambios desde `gui/consola.py`:

- `Pokemon` — estadísticas, `Atacar` (daño, STAB, efectividad, estados
  secundarios), experiencia, evolución.
- `Movimiento`, `Estado` — PP, tipos, daño por turno, inmovilización.
- `Mochila`, `Medicina`, `PokeBalls`, `crearItem` — inventario y objetos.
- `Entrenador`, `crear_oponente`, `crear_pokemon_campeon` — Lance sale de la
  tabla `campeon` de la base de datos.
- `Tienda` — catálogo y precios.
- `Area`, `BosqueViejoPokemon` — parseo de mapas y generación de Pokémon
  salvajes con las probabilidades reales de la tabla `bosqueverde`.
- `AlgoritmoDeBatalla` — `MotorBatalla` **hereda** de él y aprovecha la fórmula
  de captura, la de huida y la comprobación de derrota de un entrenador.
- La base de datos `data_base/pokemonRojoFuego.db`, sin copiarla ni modificarla.

### Qué se ha escrito aquí (y por qué)

Todo lo siguiente es presentación o consecuencia directa de que pygame necesita
un bucle **no bloqueante**, mientras que la consola usa `readchar` e `input()`:

1. **Secuenciación del turno** (`motor_batalla.py`). La consola entrelaza el
   orden de ataque con llamadas bloqueantes de interfaz. Aquí cada golpe emite
   un evento para poder animar barras, sacudidas y KO.
2. **Reparto de experiencia**. Misma fórmula que
   `acciones_al_terminar_la_lucha`, pero sin sus `input()` al aprender
   movimientos o evolucionar (congelarían la ventana). Además el Pokémon
   conserva el daño acumulado al subir de nivel en vez de curarse solo.
3. **Movesets** (`fabrica.py`). `pokemon_movimiento` sólo tiene movimientos por
   nivel para cuatro especies; el resto nacería sin ataques. Se completa con
   movimientos del tipo del Pokémon.
4. **Sorteo de Pokémon salvaje** (`AreaBosque`). El método original tiene un
   `return "Bulbasaur"` de depuración al principio que anula el sorteo; la
   subclase ejecuta el sorteo ponderado que el propio método define debajo.
5. **Mapas más grandes**. Los de la consola son rejillas 21x11 pensadas para
   emojis. Las áreas de aquí heredan de `Area` y sólo cambian el layout.
6. **Centro Pokémon y Salón de Líderes**. No existían en la consola. La
   curación usa los setters de `Pokemon`; los líderes se construyen con
   `fabrica`, sin añadir filas a la base de datos.
7. **`consumir_objeto`** (`fabrica.py`). `Mochila.usar_objeto` sólo recorre
   `bolsilloAbierto`; aquí se apunta al bolsillo correcto antes de descontar,
   igual que hace `guardar_objeto`.
8. **Blindaje de E/S** (`consola.py`). `stdout` se redirige a un búfer y
   `stdin` se cierra, para que ningún `print` ensucie la salida ni ningún
   `input()` inesperado congele la ventana.

### Cambios hechos en la carpeta de consola

Tres correcciones mínimas, porque el código estaba roto en esos puntos y
cualquier combate acababa lanzando una excepción:

| Archivo | Cambio | Motivo |
|---|---|---|
| `Estado.py` | `def reset_estado(self, pokemon_afectado)` | Le faltaba `self` y se llama como `self.reset_estado(...)`: `TypeError` con los estados Amedrentado y Congelado. |
| `Mochila.py` | `aplicar_efecto_pokemon` devuelve `(se_uso, mensajes)` | Devolvía `a1 or a2, txt` con `txt` inexistente y `a1`/`a2` posiblemente sin asignar: `NameError` al usar cualquier objeto. Ahora cumple el contrato que ya esperaba `Algoritmo_De_Batalla` (`used, messages = ...`). |
| `Pokemon.py` | `recibir_objeto` hace `return` | No devolvía nada, así que el desempaquetado del punto anterior fallaba. |

Nada más de la lógica original se ha tocado.

---

## Gráficos

- **Escenarios, edificios, personajes e interfaz**: dibujados por código en
  `gui/pixelart.py`. Son originales, no dependen de ningún archivo y se
  regeneran al arrancar.
- **Sprites de Pokémon**: si existe `assets/pokemon/<nombre>_frente.png` (o
  `_espalda.png`) se usa; si no, se dibuja una silueta procedural con el color
  del tipo. `descargar_sprites.py` los baja del repositorio público
  `PokeAPI/sprites`, prefiriendo los de GBA (Esmeralda / Rojo Fuego).

> Los sprites de Pokémon pertenecen a Nintendo, Game Freak y The Pokémon
> Company. Se descargan sólo para uso personal, están fuera del control de
> versiones y no se distribuyen con el proyecto. Si quieres sustituirlos por
> arte propio, basta con dejar tus PNG en `assets/pokemon/` con esos nombres.
