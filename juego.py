#!/usr/bin/env python3
"""
juego.py - Punto de entrada: menú y modos de juego.
Blackjack 21 por red (Cliente-Servidor TCP) - Proyecto Integrador Redes de Datos
Integrantes: Eduardo Tituaña, Gabriel Díaz, Stalyn Ojeda

Uso:
  python3 juego.py                             # menú
  python3 juego.py local                       # consola, 2 jugadores en este equipo
  python3 juego.py servidor [puerto]           # consola, Jugador 1 (servidor)
  python3 juego.py cliente [ip] [puerto]       # consola, Jugador 2 (cliente)
  python3 juego.py gui                         # ventana, 2 jugadores en este equipo
  python3 juego.py gui-servidor [puerto]       # ventana, Jugador 1 (servidor)
  python3 juego.py gui-cliente [ip] [puerto]   # ventana, Jugador 2 (cliente)
Licencia: MIT
"""
import argparse

from client import modo_cliente
from game_logic import PUERTO, Local, jugar
from network import tipo_puerto
from server import modo_servidor


# ---------------- Consola ----------------
def modo_local():
    print("== Modo LOCAL (2 jugadores en este equipo) ==")
    jugar(Local("Jugador 1"), Local("Jugador 2"))


# ---------------- Ventana ----------------
def _crear_ventana():
    """Un servidor sin pantalla puede no tener Tkinter: por eso no se importa al inicio."""
    try:
        import tkinter as tk
    except ImportError:
        raise SystemExit("Tkinter no está instalado. En Ubuntu/Debian: sudo apt install python3-tk")
    try:
        return tk.Tk()
    except tk.TclError as e:
        raise SystemExit(f"No se pudo abrir la ventana ({e}). Usa los modos de consola.")


def modo_gui_local():
    root = _crear_ventana()
    from interfaz_tk import ejecutar_partida_local_gui
    ejecutar_partida_local_gui(root)
    root.mainloop()


def modo_gui_servidor(puerto=PUERTO):
    root = _crear_ventana()
    from interfaz_tk import ejecutar_servidor_gui
    ejecutar_servidor_gui(root, puerto)
    root.mainloop()


def modo_gui_cliente(host=None, puerto=PUERTO):
    root = _crear_ventana()
    from interfaz_tk import ejecutar_cliente_gui
    ejecutar_cliente_gui(root, host, puerto)
    root.mainloop()


# ---------------- Menú y argumentos ----------------
def menu():
    acciones = {
        "1": ("Modo local, consola (2 jugadores, mismo equipo)", modo_local),
        "2": ("Multijugador LAN, consola - Jugador 1 (servidor)", lambda: modo_servidor(PUERTO)),
        "3": ("Multijugador LAN, consola - Jugador 2 (cliente)", lambda: modo_cliente(None, PUERTO)),
        "4": ("Interfaz gráfica local (2 jugadores, mismo equipo)", modo_gui_local),
        "5": ("Multijugador LAN, gráfica - Jugador 1 (servidor)", lambda: modo_gui_servidor(PUERTO)),
        "6": ("Multijugador LAN, gráfica - Jugador 2 (cliente)", lambda: modo_gui_cliente(None, PUERTO)),
    }
    while True:
        print("\n=== BLACKJACK 21 ===")
        for clave, (texto, _) in acciones.items():
            print(f"{clave}) {texto}")
        op = input(f"Elige [1-{len(acciones)}]: ").strip()
        if op in acciones:
            return acciones[op][1]()
        print("Opción inválida.")


def construir_parser():
    parser = argparse.ArgumentParser(
        description="Blackjack 21 por red (Cliente-Servidor TCP). Sin argumentos abre el menú.")
    sub = parser.add_subparsers(dest="modo")

    sub.add_parser("local", help="consola, 2 jugadores en este equipo")
    sub.add_parser("gui", help="ventana, 2 jugadores en este equipo")

    for nombre, ayuda in (("servidor", "consola, Jugador 1 (servidor)"),
                          ("gui-servidor", "ventana, Jugador 1 (servidor)")):
        p = sub.add_parser(nombre, help=ayuda)
        p.add_argument("puerto", nargs="?", type=tipo_puerto, default=PUERTO,
                       help=f"puerto en el que escuchar (por defecto {PUERTO})")

    for nombre, ayuda in (("cliente", "consola, Jugador 2 (cliente)"),
                          ("gui-cliente", "ventana, Jugador 2 (cliente)")):
        p = sub.add_parser(nombre, help=ayuda)
        p.add_argument("host", nargs="?", help="IP del servidor (si se omite, se pregunta)")
        p.add_argument("puerto", nargs="?", type=tipo_puerto, default=PUERTO,
                       help=f"puerto del servidor (por defecto {PUERTO})")
    return parser


def main():
    a = construir_parser().parse_args()
    modos = {
        "local": lambda: modo_local(),
        "gui": lambda: modo_gui_local(),
        "servidor": lambda: modo_servidor(a.puerto),
        "gui-servidor": lambda: modo_gui_servidor(a.puerto),
        "cliente": lambda: modo_cliente(a.host, a.puerto),
        "gui-cliente": lambda: modo_gui_cliente(a.host, a.puerto),
    }
    try:
        modos.get(a.modo, menu)()
    except (KeyboardInterrupt, EOFError):
        print("\nSaliendo...")


if __name__ == "__main__":
    main()
