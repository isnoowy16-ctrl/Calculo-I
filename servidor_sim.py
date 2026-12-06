#!/usr/bin/env python3
"""
Simulador de servidor - Derivación implícita  (x^2 + y^2 = 100)

x = nivel de uso de CPU, y = nivel de uso de RAM, 100 = límite de capacidad del modelo.
Derivación implícita:  2x + 2y*dy/dx = 0  ->  dy/dx = -x/y

Uso:
    pip install matplotlib                (psutil es opcional, solo para --real)
    python simulador_servidor.py            # simulación (carga sintética)
    python simulador_servidor.py --real     # lee CPU/RAM reales de tu PC (requiere psutil)
    python simulador_servidor.py --frame salida.png   # guarda una imagen y termina

Controles: clic sobre el gráfico = mover el punto (pausa), ESPACIO = pausar/reanudar.
"""
import argparse
import math
import random
from collections import deque

import matplotlib

R = 10.0          # radio: sqrt(100)
HIST = 120        # puntos de historial


# ----------------------------- Modelo matemático -----------------------------
def y_de(x):
    """RAM y (primer cuadrante) a partir de CPU x sobre x^2 + y^2 = 100."""
    return math.sqrt(max(R * R - x * x, 0.0))


def pendiente(x, y):
    """dy/dx obtenida por derivación implícita."""
    return -x / y


def estado(m):
    if m > -0.5:
        return "Carga dominada por RAM", "#2563eb"
    if m > -2:
        return "Balanceado", "#16a34a"
    if m > -5:
        return "CPU alta", "#d97706"
    return "ZONA CRITICA de CPU", "#dc2626"


def proyectar_a_curva(cpu_pct, ram_pct):
    """Convierte uso real (%) a un punto sobre la circunferencia (misma dirección)."""
    a = math.atan2(max(ram_pct, 0.5), max(cpu_pct, 0.5))
    a = min(max(a, 0.05), math.pi / 2 - 0.05)
    return R * math.cos(a)


# ------------------------------- Fuente de datos -----------------------------
class Fuente:
    def __init__(self, real=False):
        self.t = 0.0
        self.real = real
        self.psutil = None
        if real:
            try:
                import psutil
                self.psutil = psutil
                psutil.cpu_percent(None)
            except ImportError:
                print("psutil no está instalado; se usa la simulación. (pip install psutil)")
                self.real = False
        self.cpu_real = self.ram_real = None

    def siguiente_x(self):
        if self.real:
            self.cpu_real = self.psutil.cpu_percent(None)
            self.ram_real = self.psutil.virtual_memory().percent
            return proyectar_a_curva(self.cpu_real, self.ram_real)
        self.t += 0.06
        t = self.t
        x = 5 + 3.6 * math.sin(t) + 1.2 * math.sin(2.7 * t) + random.uniform(-0.3, 0.3)
        return min(9.7, max(0.8, x))


# ---------------------------------- Interfaz ---------------------------------
def construir(args):
    if args.frame:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
    from matplotlib.gridspec import GridSpec

    fuente = Fuente(args.real)
    est = {"x": 6.0, "pausa": False}
    hx, hy, hm = deque(maxlen=HIST), deque(maxlen=HIST), deque(maxlen=HIST)

    fig = plt.figure(figsize=(13, 7.4))
    fig.suptitle("Simulación de servidor  ·  x² + y² = 100  ·  derivación implícita", fontsize=14, weight="bold")
    gs = GridSpec(3, 2, figure=fig, width_ratios=[1.15, 1], height_ratios=[1, 0.9, 1.1],
                  hspace=0.55, wspace=0.22, left=0.06, right=0.95, top=0.91, bottom=0.07)

    # --- Gráfico principal: curva, punto y tangente
    ax = fig.add_subplot(gs[:, 0])
    th = [i / 299 * math.pi / 2 for i in range(300)]
    ax.plot([R * math.cos(a) for a in th], [R * math.sin(a) for a in th], color="#2563eb", lw=3, label="x² + y² = 100")
    ax.set_xlim(0, 12); ax.set_ylim(0, 12); ax.set_aspect("equal")
    ax.set_xlabel("CPU (x)"); ax.set_ylabel("RAM (y)")
    ax.grid(alpha=0.3); ax.legend(loc="upper right")
    punto, = ax.plot([], [], "o", color="#e11d48", ms=11, zorder=5)
    tang, = ax.plot([], [], "--", color="#f59e0b", lw=2.5, label="tangente")
    guia_x, = ax.plot([], [], ":", color="#e11d48", lw=1)
    guia_y, = ax.plot([], [], ":", color="#e11d48", lw=1)
    etiqueta = ax.text(0, 0, "", fontsize=11, weight="bold")

    # --- Cuadro de recursos: barras de CPU y RAM
    axb = fig.add_subplot(gs[0, 1])
    axb.set_title("Recursos del servidor", loc="left", fontsize=11, weight="bold")
    axb.set_xlim(0, 100); axb.set_yticks([0, 1]); axb.set_yticklabels(["CPU", "RAM"])  # y=0 -> CPU (abajo), y=1 -> RAM (arriba)
    axb.set_xlabel("% de capacidad del modelo")
    barras = axb.barh([1, 0], [0, 0], color=["#2563eb", "#7c3aed"], height=0.55)
    txt_b = [axb.text(0, 1, "", va="center", weight="bold"), axb.text(0, 0, "", va="center", weight="bold")]
    axb.axvline(100, color="#dc2626", lw=1, ls="--")

    # --- Cuadro de indicadores
    axk = fig.add_subplot(gs[1, 1]); axk.axis("off")
    kpi = axk.text(0.0, 1.0, "", va="top", family="monospace", fontsize=10.5, transform=axk.transAxes)
    badge = axk.text(0.0, 0.0, "", va="bottom", fontsize=12, weight="bold", color="white",
                     bbox=dict(boxstyle="round,pad=0.4", fc="#16a34a", ec="none"), transform=axk.transAxes)

    # --- Historial
    axh = fig.add_subplot(gs[2, 1])
    axh.set_title("Historial", loc="left", fontsize=11, weight="bold")
    l_cpu, = axh.plot([], [], color="#7c3aed", label="CPU (x)")
    l_ram, = axh.plot([], [], color="#2563eb", label="RAM (y)")
    axh.set_xlim(0, HIST); axh.set_ylim(0, 10.5); axh.grid(alpha=0.3)
    axh.set_ylabel("nivel (0-10)")
    axm = axh.twinx()
    l_m, = axm.plot([], [], color="#f59e0b", lw=2, label="dy/dx")
    axm.set_ylim(-6, 0); axm.set_ylabel("dy/dx")
    axh.legend(handles=[l_cpu, l_ram, l_m], loc="upper left", ncol=3, fontsize=8)

    def pintar(x):
        y = y_de(x); m = pendiente(x, y)
        punto.set_data([x], [y])
        d = 2.6 / math.sqrt(1 + m * m)
        tang.set_data([x - d, x + d], [y - m * d, y + m * d])
        guia_x.set_data([x, x], [0, y]); guia_y.set_data([0, x], [y, y])
        etiqueta.set_position((x + 0.3, y + 0.4))
        etiqueta.set_text(f"({x:.2f}, {y:.2f})   m = {m:.2f}")

        # Barras: si hay datos reales se muestran; si no, el nivel del modelo (x,y -> %)
        cpu_pct = fuente.cpu_real if fuente.real and fuente.cpu_real is not None else x * 10
        ram_pct = fuente.ram_real if fuente.real and fuente.ram_real is not None else y * 10
        for b, v in zip(barras, (ram_pct, cpu_pct)):
            b.set_width(v)
        for tx, v, yy in zip(txt_b, (ram_pct, cpu_pct), (1, 0)):
            dentro = v > 85
            tx.set_position((v - 1.5 if dentro else v + 1.5, yy))
            tx.set_ha("right" if dentro else "left")
            tx.set_color("white" if dentro else "black")
            tx.set_text(f"{v:.1f}%")

        uso_total = math.hypot(x, y) / R * 100
        nombre, color = estado(m)
        fuente_txt = "REAL (psutil)" if fuente.real else "SIMULADA"
        kpi.set_text(
            f"Fuente de datos : {fuente_txt}\n"
            f"CPU  x          : {x:6.2f}  ({x*10:5.1f} %)\n"
            f"RAM  y          : {y:6.2f}  ({y*10:5.1f} %)\n"
            f"Capacidad usada : {uso_total:6.1f} %  (x²+y² = {x*x+y*y:.1f})\n"
            f"dy/dx = -x/y    : {m:6.2f}\n"
            f"Si x sube 0.1   : y varía ≈ {m*0.1:+.3f}"
        )
        badge.set_text(nombre); badge.get_bbox_patch().set_facecolor(color)

        hx.append(x); hy.append(y); hm.append(max(m, -6))
        n = list(range(len(hx)))
        l_cpu.set_data(n, hx); l_ram.set_data(n, hy); l_m.set_data(n, hm)

    def paso(_):
        if est["pausa"]:
            return
        est["x"] = fuente.siguiente_x()
        pintar(est["x"])

    def clic(ev):
        if ev.inaxes is not ax or ev.xdata is None:
            return
        a = min(max(math.atan2(ev.ydata, ev.xdata), 0.05), math.pi / 2 - 0.05)
        est["x"] = R * math.cos(a); est["pausa"] = True
        pintar(est["x"]); fig.canvas.draw_idle()

    def tecla(ev):
        if ev.key == " ":
            est["pausa"] = not est["pausa"]

    if args.frame:
        for _ in range(HIST):
            est["x"] = fuente.siguiente_x(); pintar(est["x"])
        fig.savefig(args.frame, dpi=110)
        print("Imagen guardada en", args.frame)
        return

    fig.canvas.mpl_connect("button_press_event", clic)
    fig.canvas.mpl_connect("key_press_event", tecla)
    pintar(est["x"])
    anim = FuncAnimation(fig, paso, interval=80, cache_frame_data=False)  # noqa: F841
    plt.show()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Simulador de servidor con derivación implícita")
    p.add_argument("--real", action="store_true", help="usar CPU/RAM reales (psutil)")
    p.add_argument("--frame", metavar="PNG", help="guardar una imagen y salir")
    construir(p.parse_args())
