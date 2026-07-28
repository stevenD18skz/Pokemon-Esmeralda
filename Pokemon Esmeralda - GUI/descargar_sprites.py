"""Descarga opcional de sprites de Pokémon para la interfaz gráfica.

El juego funciona sin este paso: si no encuentra los PNG, dibuja siluetas
generadas por código. Este script baja los sprites del repositorio público
`PokeAPI/sprites`, prefiriendo los de Game Boy Advance (Esmeralda y
Rojo Fuego/Verde Hoja) para que el estilo encaje con el resto del juego.

    python "Pokemon Esmeralda - GUI/descargar_sprites.py"

AVISO: los sprites de Pokémon son propiedad de Nintendo/Game Freak/The Pokémon
Company. Se descargan aquí sólo para uso personal y no se redistribuyen con el
proyecto (la carpeta ``assets/pokemon`` está fuera del control de versiones).
"""

import os
import sqlite3
import sys
import unicodedata
import urllib.error
import urllib.request

DIR_GUI = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.dirname(DIR_GUI)
DIR_CONSOLA = os.path.join(DIR_RAIZ, "Pokemon Esmeralda - consola")
DIR_SALIDA = os.path.join(DIR_GUI, "assets", "pokemon")
BASE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/"

#: Nombre en la base de datos -> número de la Pokédex Nacional.
DEX = {
    "Bulbasaur": 1, "Ivysaur": 2, "Charmander": 4, "Charizard": 6,
    "Squirtle": 7, "Gyarados": 130, "Dragonair": 148, "Dragonite": 149,
    "Chikorita": 152, "Cyndaquil": 155, "Totodile": 158, "Treecko": 252,
    "Torchic": 255, "Mudkip": 258, "Salamence": 373, "Turtwig": 387,
    "Chimchar": 390, "Piplup": 393, "Garchomp": 445, "Snivy": 495,
    "Tepig": 498, "Oshawott": 501, "Chespin": 650, "Fennekin": 653,
    "Froakie": 656, "Rowlet": 722, "Litten": 725, "Popplio": 728,
    "Grookey": 810, "Scorbunny": 813, "Sobble": 816,
}


def normalizar(nombre):
    texto = unicodedata.normalize("NFKD", str(nombre))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().replace(" ", "_").replace(".", "").replace("'", "")


def rutas_candidatas(numero, de_espaldas):
    """Fuentes por orden de preferencia estética (de más retro a más moderno)."""
    trasero = "back/" if de_espaldas else ""
    candidatas = []
    if numero <= 386:
        if not de_espaldas:
            candidatas.append(f"versions/generation-iii/emerald/{numero}.png")
        candidatas.append(
            f"versions/generation-iii/firered-leafgreen/{trasero}{numero}.png")
    if numero <= 649:
        candidatas.append(
            f"versions/generation-v/black-white/{trasero}{numero}.png")
    candidatas.append(f"{trasero}{numero}.png")
    return candidatas


def descargar(url, destino):
    peticion = urllib.request.Request(url, headers={"User-Agent": "pokemon-gui"})
    with urllib.request.urlopen(peticion, timeout=25) as respuesta:
        datos = respuesta.read()
    if len(datos) < 100:
        raise ValueError("respuesta vacía")
    with open(destino, "wb") as archivo:
        archivo.write(datos)
    return len(datos)


def nombres_de_la_base_de_datos():
    ruta = os.path.join(DIR_CONSOLA, "data_base", "pokemonRojoFuego.db")
    if not os.path.isfile(ruta):
        return sorted(DEX)
    cursor = sqlite3.connect(ruta).cursor()
    filas = cursor.execute(
        "SELECT nombre FROM pokemon WHERE nombre IS NOT NULL AND nombre <> ''"
    ).fetchall()
    return [f[0] for f in filas]


def main():
    os.makedirs(DIR_SALIDA, exist_ok=True)
    nombres = nombres_de_la_base_de_datos()
    desconocidos = [n for n in nombres if n not in DEX]
    if desconocidos:
        print(f"Sin número de Pokédex (se omiten): {', '.join(desconocidos)}")

    total, fallos = 0, 0
    for nombre in nombres:
        numero = DEX.get(nombre)
        if numero is None:
            continue
        for de_espaldas, sufijo in ((False, "frente"), (True, "espalda")):
            destino = os.path.join(DIR_SALIDA, f"{normalizar(nombre)}_{sufijo}.png")
            if os.path.isfile(destino):
                continue
            for candidata in rutas_candidatas(numero, de_espaldas):
                try:
                    tamano = descargar(BASE + candidata, destino)
                    print(f"  ✔ {nombre:<12} {sufijo:<8} {tamano:>6} B  "
                          f"({candidata.split('/')[-2] if '/' in candidata else 'default'})")
                    total += 1
                    break
                except (urllib.error.HTTPError, urllib.error.URLError,
                        ValueError, TimeoutError):
                    continue
            else:
                print(f"  ✘ {nombre:<12} {sufijo:<8} sin fuente disponible")
                fallos += 1

    print(f"\nListo: {total} sprites descargados en {DIR_SALIDA}")
    if fallos:
        print(f"{fallos} sin descargar; el juego usará siluetas generadas "
              f"para esos casos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
