import queue
import socket
import threading
import tkinter as tk
from tkinter import messagebox

from game_logic import PUERTO, nuevo_mazo, puntaje, resolver, turno


def _color_palo(palo):
    return "#c1121f" if palo in ("♥", "♦") else "#111827"


def dibujar_carta(parent, carta, ancho=58, alto=82):
    """Dibuja una carta con aspecto de naipe (o reverso si es '??')."""
    cv = tk.Canvas(
        parent,
        width=ancho,
        height=alto,
        bg="#1b5e3f",
        highlightthickness=0,
    )

    if carta == "??":
        # Carta oculta (boca abajo)
        cv.create_rectangle(
            2, 2, ancho - 2, alto - 2,
            fill="#1d3557", outline="#f8f9fa", width=2
        )
        cv.create_rectangle(
            8, 8, ancho - 8, alto - 8,
            fill="#274c77", outline="#a8dadc", width=1
        )
        cv.create_text(
            ancho // 2, alto // 2,
            text="??", fill="#f8f9fa", font=("Arial", 13, "bold")
        )
        return cv

    valor = carta[:-1]
    palo = carta[-1]
    color = _color_palo(palo)

    # Cuerpo blanco de la carta
    cv.create_rectangle(
        2, 2, ancho - 2, alto - 2,
        fill="#ffffff", outline="#d8dee9", width=2
    )
    # Esquina superior izquierda
    cv.create_text(
        12, 14,
        text=valor, fill=color, font=("Arial", 10, "bold")
    )
    cv.create_text(
        12, 27,
        text=palo, fill=color, font=("Arial", 10, "bold")
    )
    # Centro
    cv.create_text(
        ancho // 2, alto // 2 + 4,
        text=palo, fill=color, font=("Arial", 20, "bold")
    )
    # Esquina inferior derecha
    cv.create_text(
        ancho - 12, alto - 14,
        text=valor, fill=color, font=("Arial", 10, "bold")
    )
    return cv


class ColaGUI:
    """Puente seguro entre hilos (red/partida) y la interfaz Tkinter."""

    def __init__(self):
        self.q = queue.Queue()

    def poner(self, tipo, **datos):
        self.q.put({"tipo": tipo, **datos})

    def esperar(self, timeout=None):
        return self.q.get(timeout=timeout)


class JugadorGUI:
    """Implementa la misma interfaz que Local/Remoto para funcionar con turno()."""

    remoto = False

    def __init__(self, nombre, app, cola, casa_real):
        self.nombre = nombre
        self.app = app
        self.cola = cola
        self.casa_real = casa_real

    def _casa_oculta(self):
        if not self.casa_real:
            return []
        return [self.casa_real[0]] + ["??"] * (len(self.casa_real) - 1)

    def mostrar(self, mano, casa_visible, tu_turno):
        self.app.post(
            "estado_local",
            jugador=self.nombre,
            mano=list(mano),
            puntaje=puntaje(mano),
            casa_cartas=self._casa_oculta(),
            tu_turno=tu_turno,
        )

    def pedir_jugada(self, mano, casa_visible):
        self.mostrar(mano, casa_visible, True)
        self.app.post("habilitar_jugada", jugador=self.nombre)
        msg = self.cola.esperar()
        if msg["tipo"] == "cerrar":
            raise ConnectionError("Ventana cerrada.")
        return msg["accion"]

    def quiere_otra(self):
        self.app.post("pedir_otra", jugador=self.nombre)
        msg = self.cola.esperar()
        if msg["tipo"] == "cerrar":
            return False
        return bool(msg["otra"])


class VentanaBlackjack:
    def __init__(self, root):
        self.root = root
        self.root.title("Blackjack 21 - Proyecto Primer Semestre")
        self.root.geometry("650x490")
        self.root.configure(bg="#14452f")

        self.cola_entrada = ColaGUI()
        self.cerrando = False

        self._construir_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.al_cerrar)

    def _construir_ui(self):
        tk.Label(
            self.root,
            text="♠ ♥ BLACKJACK 21 ♦ ♣",
            font=("Arial", 18, "bold"),
            bg="#14452f",
            fg="#f8f9fa",
        ).pack(pady=(12, 4))

        self.lbl_info = tk.Label(
            self.root,
            text="Listo para jugar",
            font=("Arial", 11),
            bg="#14452f",
            fg="#d8f3dc",
        )
        self.lbl_info.pack(pady=2)

        # Panel de la Casa
        frame_casa = tk.LabelFrame(
            self.root,
            text="La Casa",
            font=("Arial", 11, "bold"),
            bg="#1b5e3f",
            fg="#ffffff",
            padx=12,
            pady=8,
        )
        frame_casa.pack(fill="x", padx=24, pady=6)
        self.lbl_casa_info = tk.Label(
            frame_casa,
            text="Cartas:",
            font=("Arial", 11, "bold"),
            bg="#1b5e3f",
            fg="#fff3b0",
        )
        self.lbl_casa_info.pack(anchor="w", pady=(0, 4))
        self.frame_cartas_casa = tk.Frame(frame_casa, bg="#1b5e3f")
        self.frame_cartas_casa.pack(anchor="w")

        # Panel del Jugador activo / local
        frame_jug = tk.LabelFrame(
            self.root,
            text="Jugador en turno",
            font=("Arial", 11, "bold"),
            bg="#1b5e3f",
            fg="#ffffff",
            padx=12,
            pady=8,
        )
        frame_jug.pack(fill="x", padx=24, pady=6)
        self.lbl_jug_titulo = tk.Label(
            frame_jug,
            text="Mano:",
            font=("Arial", 11, "bold"),
            bg="#1b5e3f",
            fg="#ffffff",
        )
        self.lbl_jug_titulo.pack(anchor="w", pady=(0, 4))
        self.frame_cartas_jug = tk.Frame(frame_jug, bg="#1b5e3f")
        self.frame_cartas_jug.pack(anchor="w")
        self.lbl_puntaje = tk.Label(
            frame_jug,
            text="Puntaje: 0",
            font=("Arial", 12, "bold"),
            bg="#1b5e3f",
            fg="#b7e4c7",
        )
        self.lbl_puntaje.pack(anchor="w", pady=(6, 0))

        # Resultado / avisos
        self.lbl_estado = tk.Label(
            self.root,
            text="Esperando acción...",
            font=("Arial", 11, "bold"),
            bg="#14452f",
            fg="#ffd166",
            wraplength=590,
        )
        self.lbl_estado.pack(pady=6)

        # Botones de jugada
        frame_btn = tk.Frame(self.root, bg="#14452f")
        frame_btn.pack(pady=6)

        self.btn_hit = tk.Button(
            frame_btn,
            text="Pedir carta (HIT)",
            width=16,
            font=("Arial", 11, "bold"),
            bg="#2a9d8f",
            fg="white",
            state="disabled",
            command=lambda: self._enviar_jugada("HIT"),
        )
        self.btn_hit.grid(row=0, column=0, padx=8)

        self.btn_stand = tk.Button(
            frame_btn,
            text="Plantarse (STAND)",
            width=16,
            font=("Arial", 11, "bold"),
            bg="#e76f51",
            fg="white",
            state="disabled",
            command=lambda: self._enviar_jugada("STAND"),
        )
        self.btn_stand.grid(row=0, column=1, padx=8)

        # Botones de nueva ronda
        frame_ronda = tk.Frame(self.root, bg="#14452f")
        frame_ronda.pack(pady=4)

        self.btn_otra = tk.Button(
            frame_ronda,
            text="Otra ronda",
            width=14,
            font=("Arial", 10, "bold"),
            bg="#f4a261",
            fg="#1d3557",
            state="disabled",
            command=lambda: self._responder_ronda(True),
        )
        self.btn_otra.grid(row=0, column=0, padx=6)

        self.btn_salir = tk.Button(
            frame_ronda,
            text="Salir",
            width=14,
            font=("Arial", 10, "bold"),
            bg="#adb5bd",
            fg="#1d3557",
            state="disabled",
            command=lambda: self._responder_ronda(False),
        )
        self.btn_salir.grid(row=0, column=1, padx=6)

    def _renderizar_cartas(self, contenedor, cartas):
        for widget in contenedor.winfo_children():
            widget.destroy()
        for carta in cartas:
            cv = dibujar_carta(contenedor, carta)
            cv.pack(side="left", padx=(0, 8))

    def post(self, tipo, **datos):
        if not self.cerrando:
            self.root.after(0, lambda: self._manejar_evento(tipo, datos))

    def _enviar_jugada(self, accion):
        self.btn_hit.config(state="disabled")
        self.btn_stand.config(state="disabled")
        self.cola_entrada.poner("jugada", accion=accion)

    def _responder_ronda(self, otra):
        self.btn_otra.config(state="disabled")
        self.btn_salir.config(state="disabled")
        self.cola_entrada.poner("ronda", otra=otra)

    def _manejar_evento(self, tipo, datos):
        if tipo == "info":
            self.lbl_info.config(text=datos["texto"])

        elif tipo == "estado_local":
            self.lbl_casa_info.config(text="Cartas (segunda oculta hasta el final):")
            self._renderizar_cartas(self.frame_cartas_casa, datos["casa_cartas"])

            self.lbl_jug_titulo.config(text=f"Mano de {datos['jugador']}:")
            self._renderizar_cartas(self.frame_cartas_jug, datos["mano"])

            extra = "   ¡TE PASASTE!" if datos["puntaje"] > 21 else ""
            self.lbl_puntaje.config(text=f"Puntaje: {datos['puntaje']}{extra}")
            if not datos["tu_turno"]:
                self.lbl_estado.config(text=f"Turno de {datos['jugador']}...")
            self.root.update_idletasks()

        elif tipo == "habilitar_jugada":
            self.lbl_estado.config(
                text=f"Turno de {datos['jugador']}: elige Pedir carta o Plantarse."
            )
            self.btn_hit.config(state="normal")
            self.btn_stand.config(state="normal")

        elif tipo == "resultado":
            res = datos["res"]
            p = res["puntajes"]
            self.lbl_casa_info.config(text=f"Cartas finales de la Casa [Puntaje: {p['CASA']}]:")
            self._renderizar_cartas(self.frame_cartas_casa, res["casa"])

            ganador = res["ganador"]
            texto_gan = "🤝 Empate" if ganador == "EMPATE" else f"🏆 Ganador: {ganador}"
            motivo = f" ({res['motivo']})" if res.get("motivo") else ""
            self.lbl_estado.config(
                text=f"{texto_gan}{motivo} | J1: {p['J1']} - J2: {p['J2']}"
            )

        elif tipo == "pedir_otra":
            self.lbl_estado.config(text=f"{datos['jugador']}: ¿Deseas jugar otra ronda?")
            self.btn_otra.config(state="normal")
            self.btn_salir.config(state="normal")

        elif tipo == "error":
            messagebox.showwarning("Aviso", datos["mensaje"])

        elif tipo == "fin":
            self.btn_hit.config(state="disabled")
            self.btn_stand.config(state="disabled")
            self.btn_otra.config(state="disabled")
            self.btn_salir.config(state="disabled")
            self.lbl_estado.config(text="Partida finalizada.")

    def al_cerrar(self):
        self.cerrando = True
        self.cola_entrada.poner("cerrar")
        self.root.destroy()


def ejecutar_partida_local_gui(root):
    app = VentanaBlackjack(root)
    app.post("info", texto="Modo Local — La carta oculta de la Casa se revela al final de ambos turnos")

    def worker():
        try:
            while not app.cerrando:
                mazo = nuevo_mazo()
                m1 = [mazo.pop(), mazo.pop()]
                m2 = [mazo.pop(), mazo.pop()]
                casa = [mazo.pop(), mazo.pop()]

                j1 = JugadorGUI("Jugador 1", app, app.cola_entrada, casa)
                j2 = JugadorGUI("Jugador 2", app, app.cola_entrada, casa)

                motivo = ""
                j1.mostrar(m1, casa[0], True)
                r1 = turno(j1, m1, casa, mazo)
                if r1 == "bust":
                    ganador, motivo = "J2", "El Jugador 1 se pasó de 21"
                else:
                    j2.mostrar(m2, casa[0], True)
                    r2 = turno(j2, m2, casa, mazo)
                    if r2 == "bust":
                        ganador, motivo = "J1", "El Jugador 2 se pasó de 21"
                    else:
                        while puntaje(casa) < 17:
                            casa.append(mazo.pop())
                        ganador = resolver(puntaje(m1), puntaje(m2), puntaje(casa))

                res = {
                    "ganador": ganador,
                    "motivo": motivo,
                    "casa": list(casa),
                    "puntajes": {
                        "J1": puntaje(m1),
                        "J2": puntaje(m2),
                        "CASA": puntaje(casa),
                    },
                }
                app.post("resultado", res=res)

                if not j1.quiere_otra() or not j2.quiere_otra():
                    break
        except ConnectionError:
            pass
        finally:
            app.post("fin")

    threading.Thread(target=worker, daemon=True).start()


def ejecutar_cliente_gui(root, host, puerto=PUERTO):
    """Cliente gráfico para Jugador 2 usando la clase Conexion de blackjack.py."""
    from blackjack import Conexion

    app = VentanaBlackjack(root)
    app.post("info", texto=f"Conectando a {host}:{puerto}...")

    def worker():
        conn = None
        try:
            sock = socket.create_connection((host, puerto), timeout=10)
            conn = Conexion(sock)
            if conn.recibir().get("tipo") != "CONEXION_OK":
                raise ConnectionError("Respuesta inesperada del servidor.")

            app.post("info", texto="¡Conectado al servidor! Esperando inicio...")
            while not app.cerrando:
                msg = conn.recibir()
                tipo = msg.get("tipo")

                if tipo == "ESTADO":
                    tu_turno = msg.get("estado") == "TURNO_J2"
                    app.post(
                        "estado_local",
                        jugador="Jugador 2",
                        mano=msg["mano"],
                        puntaje=msg["puntaje"],
                        casa_cartas=[msg["casa_visible"], "??"],
                        tu_turno=tu_turno,
                    )
                    if tu_turno:
                        app.post("habilitar_jugada", jugador="Jugador 2")
                        resp = app.cola_entrada.esperar()
                        if resp["tipo"] == "cerrar":
                            break
                        conn.enviar({"tipo": "JUGADA", "accion": resp["accion"]})
                    else:
                        app.post("info", texto="Esperando el turno del otro jugador...")

                elif tipo == "ERROR":
                    app.post("error", mensaje="El servidor rechazó la jugada.")
                    if msg.get("reintentar"):
                        app.post("habilitar_jugada", jugador="Jugador 2")
                        resp = app.cola_entrada.esperar()
                        if resp["tipo"] == "cerrar":
                            break
                        conn.enviar({"tipo": "JUGADA", "accion": resp["accion"]})

                elif tipo == "FIN_RONDA":
                    app.post("resultado", res=msg)
                    app.post("pedir_otra", jugador="Jugador 2")
                    resp = app.cola_entrada.esperar()
                    if resp["tipo"] == "cerrar":
                        break
                    otra = bool(resp["otra"])
                    conn.enviar({"tipo": "CONTROL", "accion": "OTRA_RONDA" if otra else "SALIR"})
                    if not otra:
                        break
                    app.post("info", texto="Esperando al otro jugador para la siguiente ronda...")

        except Exception as e:
            app.post("error", mensaje=f"Conexión finalizada: {e}")
        finally:
            if conn:
                conn.cerrar()
            app.post("fin")

    threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    ventana = tk.Tk()
    ejecutar_partida_local_gui(ventana)
    ventana.mainloop()