#!/usr/bin/env python3
"""
juego.py - Punto de entrada: menú y modo local.
Blackjack 21 por red (Cliente-Servidor TCP) - Proyecto Integrador Redes de Datos
Integrantes: Eduardo Tituaña, Gabriel Díaz, Stalyn Ojeda

Uso:
  python3 juego.py                         # menú
  python3 juego.py local
  python3 juego.py gui
  python3 juego.py gui-cliente <ip> [puerto]
  python3 juego.py servidor [puerto]
  python3 juego.py cliente <ip> [puerto]
Licencia: MIT
"""
import sys
import tkinter as tk

from game_logic import PUERTO, Local, jugar
from server import modo_servidor
from client import modo_cliente
from interfaz_tk import ejecutar_partida_local_gui, ejecutar_cliente_gui


def modo_local():
    print("== Modo LOCAL (2 jugadores en este equipo) ==")
    jugar(Local("Jugador 1"), Local("Jugador 2"))


def modo_gui_local():
    root = tk.Tk()
    ejecutar_partida_local_gui(root)
    root.mainloop()


def modo_gui_cliente(host, puerto=PUERTO):
    root = tk.Tk()
    ejecutar_cliente_gui(root, host, puerto)
    root.mainloop()


def menu():
    while True:
        print("\n=== BLACKJACK 21 ===")
        print("1) Modo local (2 jugadores, mismo equipo)")
        print("2) Multijugador LAN - Jugador 1 (servidor)")
        print("3) Multijugador LAN - Jugador 2 (cliente)")
        print("4) Interfaz gráfica local (GUI)")
        op = input("Elige [1/2/3/4]: ").strip()
        if op == "1":
            return modo_local()
        if op == "2":
            return modo_servidor(PUERTO)
        if op == "3":
            return modo_cliente(None, PUERTO)
        if op == "4":
            return modo_gui_local()
        print("Opción inválida.")


def main():
    a = sys.argv[1:]
    try:
        if not a:
            menu()
        elif a[0] == "local":
            modo_local()
        elif a[0] == "gui":
            modo_gui_local()
        elif a[0] == "gui-cliente" and len(a) > 1:
            modo_gui_cliente(a[1], int(a[2]) if len(a) > 2 else PUERTO)
        elif a[0] == "servidor":
            modo_servidor(int(a[1]) if len(a) > 1 else PUERTO)
        elif a[0] == "cliente" and len(a) > 1:
            modo_cliente(a[1], int(a[2]) if len(a) > 2 else PUERTO)
        else:
            print(__doc__)
    except (KeyboardInterrupt, EOFError):
        print("\nSaliendo...")


if __name__ == "__main__":
    main()