"""
game_logic.py: Lógica del juego, interfaz de consola (modo local).
Integrantes: Eduardo Tituaña, Gabriel Díaz, Stalyn Ojeda
Uso (modo local, dos jugadores en el mismo equipo):
    python game_logic.py
Para jugar por red se usan server.py (Jugador 1) y client.py (Jugador 2).
"""
import random

from network import JUGADA_HIT, JUGADA_STAND  # mismos strings que viajan por el protocolo

PUERTO = 5000
TIMEOUT_CONEXION = 60  # segundos esperando al segundo jugador
TIMEOUT_JUGADA = 30    # segundos que tiene el segundo jugador para responder
MAX_INVALIDAS = 3      # entradas inválidas seguidas el sistema asume STAND
PALOS = "♠♥♦♣"
PUNTOS = {"A": 11, "J": 10, "Q": 10, "K": 10, **{str(n): n for n in range(2, 11)}}
VALORES = list(PUNTOS)  # el orden no importa: el mazo es aleatorio
NOMBRES = {"J1": "Jugador 1", "J2": "Jugador 2", "CASA": "la Casa"}


# ---------------- Reglas ----------------
def nuevo_mazo():
    mazo = [v + p for p in PALOS for v in VALORES]
    random.shuffle(mazo)
    return mazo


def puntaje(mano):
    """2-10 su número, J/Q/K = 10, As = 11 y baja a 1 si te pasas de 21."""
    total = sum(PUNTOS[carta[:-1]] for carta in mano)
    ases = sum(1 for carta in mano if carta[:-1] == "A")
    while total > 21 and ases:
        total -= 10
        ases -= 1
    return total


def resolver(p1, p2, pc):
    """Gana el mayor puntaje <= 21 entre J1, J2 y la Casa. Si coinciden: Empate.
    Quien se pasa de 21 queda fuera (también la Casa)."""
    validos = {k: v for k, v in {"J1": p1, "J2": p2, "CASA": pc}.items() if v <= 21}
    if not validos:
        return "Empate"
    mejor = max(validos.values())
    ganadores = [k for k, v in validos.items() if v == mejor]
    return ganadores[0] if len(ganadores) == 1 else "Empate"


# ---------------- Interfaz de consola ----------------
def mostrar_mano(mano, p, casa_visible):
    print("-" * 40)
    print(f"Casa:     {casa_visible}  ??")
    print(f"Tu mano:  {'  '.join(mano)}  [{p}]" + ("  La mano es mayor de 21" if p > 21 else ""))


def mostrar_resultado(res):
    p = res["puntajes"]
    print("\n" + "=" * 40)
    print(f"Casa: {'  '.join(res['casa'])}  [{p['CASA']}]")
    print(f"Jugador 1: {p['J1']}   Jugador 2: {p['J2']}")
    if res["motivo"]:
        print(res["motivo"])
    if res["ganador"] == "Empate":
        print("🤝 Empate")
    else:
        print(f" Gana {NOMBRES[res['ganador']]}")
    print("=" * 40)


def leer_jugada(max_intentos=None):
    """Pide H o S. Con max_intentos, tras esa cantidad de errores seguidos asume STAND."""
    intentos = 0
    while max_intentos is None or intentos < max_intentos:
        r = input("[H] Pedir carta / [S] Plantarse: ").strip().upper()
        if r in ("H", "HIT"):
            return JUGADA_HIT
        if r in ("S", "STAND"):
            return JUGADA_STAND
        intentos += 1
        print("Entrada inválida.")
    print(f"{max_intentos} entradas inválidas seguidas: se asume STAND.")
    return JUGADA_STAND


def pedir_si_no(msg):
    while True:
        r = input(msg).strip().lower()
        if r in ("s", "si", "sí"):
            return True
        if r in ("n", "no"):
            return False
        print("Responde s o n.")


class Local:
    """Jugador que juega por consola en este mismo equipo."""
    remoto = False

    def __init__(self, nombre):
        self.nombre = nombre

    def mostrar(self, mano, casa_visible, tu_turno):
        print(f"\n== {self.nombre} ==")
        mostrar_mano(mano, puntaje(mano), casa_visible)

    def pedir_jugada(self, mano, casa_visible):
        self.mostrar(mano, casa_visible, True)
        return leer_jugada(MAX_INVALIDAS)

    def fin_ronda(self, res):
        """La consola ya muestra el resultado en jugar_ronda(): aquí no hay nada más que hacer."""

    def quiere_otra(self):
        return pedir_si_no(f"{self.nombre}: ¿Otra ronda? [s/n]: ")


# ---------------- Partida ----------------
def turno(j, mano, casa, mazo):
    """Juega el turno de un jugador. Devuelve 'ok', 'bust' o 'abandono'."""
    try:
        while puntaje(mano) < 21:  # con 21 se planta solo
            if j.pedir_jugada(mano, casa[0]) == JUGADA_STAND:
                return "ok"
            mano.append(mazo.pop())
        j.mostrar(mano, casa[0], False)  # llegó a 21 o se pasó: muestra la mano final
    except OSError:  # incluye TimeoutError y ConnectionError (jugador remoto)
        return "abandono"
    return "bust" if puntaje(mano) > 21 else "ok"


def jugar_ronda(j1, j2):
    """Juega una ronda. Devuelve False si la partida debe terminar (un jugador abandonó)."""
    mazo = nuevo_mazo()
    m1 = [mazo.pop(), mazo.pop()]
    m2 = [mazo.pop(), mazo.pop()]
    casa = [mazo.pop(), mazo.pop()]  # solo casa[0] se muestra; la otra queda oculta
    motivo, abandono = "", False

    if j2.remoto:
        j2.mostrar(m2, casa[0], False)  # el J2 ve sus cartas mientras juega el J1

    r1 = turno(j1, m1, casa, mazo)
    if r1 == "abandono":
        return False  # J1 se fue (p. ej. cerró la ventana): no hay nada que resolver
    if r1 == "bust":
        ganador, motivo = "J2", "El Jugador 1 se pasó de 21."
    else:
        print("\nTurno del Jugador 2...")
        r2 = turno(j2, m2, casa, mazo)
        if r2 == "bust":
            ganador, motivo = "J1", "El Jugador 2 se pasó de 21."
        elif r2 == "abandono":
            ganador, abandono = "J1", True
            motivo = "El Jugador 2 no respondió a tiempo o se desconectó."
        else:
            while puntaje(casa) < 17:  # la Casa pide hasta llegar a 17
                casa.append(mazo.pop())
            ganador = resolver(puntaje(m1), puntaje(m2), puntaje(casa))

    res = {"ganador": ganador, "motivo": motivo, "casa": casa,
           "puntajes": {"J1": puntaje(m1), "J2": puntaje(m2), "CASA": puntaje(casa)}}
    mostrar_resultado(res)
    j1.fin_ronda(res)  # J1 comparte pantalla con el servidor (consola o ventana)
    if j2.remoto:
        j2.fin_ronda(res)
    return not abandono


def jugar(j1, j2):
    while True:
        if not jugar_ronda(j1, j2):
            return
        # `and` corta: si J1 no quiere seguir, no se espera la respuesta de J2
        if not (j1.quiere_otra() and j2.quiere_otra()):
            print("Fin de la partida. ¡Gracias por jugar!")
            return


if __name__ == "__main__":
    try:
        jugar(Local("Jugador 1"), Local("Jugador 2"))
    except (KeyboardInterrupt, EOFError):
        print("\nPartida cancelada.")
        r2 = j2.quiere_otra()
        if not (r1 and r2):
            print("Fin de la partida. ¡Gracias por jugar!")
            return
