"""Punto de entrada de la interfaz gráfica de Pokémon Esmeralda.

Ejecutar con::

    python "Pokemon Esmeralda - GUI/main.py"

Toda la lógica del juego vive en ``Pokemon Esmeralda - consola``; esta carpeta
sólo contiene la capa de presentación con pygame.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.juego import main  # noqa: E402

if __name__ == "__main__":
    main()
