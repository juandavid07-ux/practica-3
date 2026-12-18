import math
import sys

MEMORIA_TOTAL = 2000
UNIDAD_MINIMA = 100
FICHERO_SALIDA = "particiones.txt"


def redondearMemoria(mem):
    return max(UNIDAD_MINIMA, math.ceil(mem / UNIDAD_MINIMA) * UNIDAD_MINIMA)


def leerProcesos(nombre):
    procesos = []

    with open(nombre, "r", encoding="utf-8") as f:
        for linea in f:
            partes = linea.strip().split()
            if len(partes) >= 4:
                p = {
                    "nombre": partes[0],
                    "llegada": int(partes[1]),
                    "mem_req": int(partes[2]),
                    "mem_asig": redondearMemoria(int(partes[2])),
                    "duracion": int(partes[3]),
                    "restante": int(partes[3]),
                    "asignado": False
                }
                procesos.append(p)

    return procesos


def compactarHuecos(particiones):
    if len(particiones) == 0:
        return

    compactadas = [particiones[0].copy()]
    t = len(particiones)

    for i in range(1, t):
        anterior = compactadas[-1]
        actual = particiones[i]

        if anterior["estado"] == "hueco" and actual["estado"] == "hueco":
            anterior["tam"] += actual["tam"]
        else:
            compactadas.append(actual.copy())

    dir_actual = 0
    for p in compactadas:
        p["inicio"] = dir_actual
        dir_actual += p["tam"]

    particiones[:] = compactadas


def buscarHueco(particiones, tam_necesario, algoritmo):
    elegido = -1
    tam_elegido = None
    t = len(particiones)

    for i in range(t):
        if particiones[i]["estado"] == "hueco" and particiones[i]["tam"] >= tam_necesario:
            if elegido == -1:
                elegido = i
                tam_elegido = particiones[i]["tam"]
            elif algoritmo == "mejor" and particiones[i]["tam"] < tam_elegido:
                elegido = i
                tam_elegido = particiones[i]["tam"]
            elif algoritmo == "peor" and particiones[i]["tam"] > tam_elegido:
                elegido = i
                tam_elegido = particiones[i]["tam"]

    return elegido


def asignarProceso(particiones, proc, algoritmo):
    tam = proc["mem_asig"]
    idx = buscarHueco(particiones, tam, algoritmo)

    if idx == -1:
        return False

    hueco = particiones[idx]
    sobrante = hueco["tam"] - tam

    nueva_part = {
        "inicio": hueco["inicio"],
        "estado": proc["nombre"],
        "tam": tam,
        "restante": proc["restante"]
    }

    if sobrante > 0:
        hueco_restante = {
            "inicio": hueco["inicio"] + tam,
            "estado": "hueco",
            "tam": sobrante,
            "restante": 0
        }
        particiones[idx:idx + 1] = [nueva_part, hueco_restante]
    else:
        particiones[idx] = nueva_part

    compactarHuecos(particiones)
    return True


def formatearLinea(instante, particiones):
    bloques = " ".join(f"[{p['inicio']} {p['estado']} {p['tam']}]" for p in particiones)
    return f"{instante} {bloques}"


def simularMemoria(procesos, algoritmo):
    particiones = [{"inicio": 0, "estado": "hueco", "tam": MEMORIA_TOTAL, "restante": 0}]
    lineas = []

    if len(procesos) == 0:
        return lineas

    max_llegada = max(p["llegada"] for p in procesos)
    t = 0

    while True:
        t += 1
        cambio = False

        for p in particiones:
            if p["estado"] != "hueco":
                p["restante"] -= 1
                if p["restante"] <= 0:
                    p["estado"] = "hueco"
                    p["restante"] = 0
                    cambio = True

        if cambio:
            compactarHuecos(particiones)

        for proc in procesos:
            if not proc["asignado"] and proc["llegada"] <= t:
                if asignarProceso(particiones, proc, algoritmo):
                    proc["asignado"] = True
                    cambio = True

        if cambio:
            lineas.append(formatearLinea(t, particiones))

        quedan_pendientes = any(not proc["asignado"] for proc in procesos)
        hay_activos = any(p["estado"] != "hueco" for p in particiones)

        if not quedan_pendientes and not hay_activos:
            break
        if t > max_llegada + 5000 and not hay_activos:
            break

    return lineas


def guardarParticiones(lineas, nombre=FICHERO_SALIDA):
    with open(nombre, "w", encoding="utf-8") as f:
        for linea in lineas:
            f.write(linea + "\n")


def parsearLinea(linea):
    partes = linea.strip().split()
    instante = partes[0]
    bloques = []
    resto = " ".join(partes[1:])

    for trozo in resto.split("]"):
        trozo = trozo.strip()
        if trozo:
            datos = trozo.lstrip("[").strip().split()
            bloques.append((int(datos[0]), datos[1], int(datos[2])))

    return instante, bloques


def abrirVisor(lineas, algoritmo):
    try:
        import tkinter as tk
    except ImportError:
        print("Tkinter no disponible en este equipo.")
        return

    if len(lineas) == 0:
        print("No hay estados para mostrar en la ventana gráfica.")
        return

    estados = [parsearLinea(l) for l in lineas]
    idx = [0]

    colores = {
        "hueco": "#E5E7EB",
        "OS": "#93C5FD",
        "P1": "#86EFAC",
        "P2": "#FDE047",
        "P3": "#FCA5A5",
        "P4": "#C4B5FD",
        "P5": "#FDBA74",
        "P6": "#67E8F9",
        "PE1": "#F9A8D4",
        "PE2": "#A7F3D0"
    }

    ventana = tk.Tk()
    titulo_alg = "Mejor Hueco" if algoritmo == "mejor" else "Peor Hueco"
    ventana.title(f"Visor de memoria - {titulo_alg}")

    lbl_estado = tk.Label(ventana, text="", font=("TkDefaultFont", 11, "bold"), pady=8)
    lbl_estado.pack()

    canvas = tk.Canvas(ventana, width=840, height=140, bg="white")
    canvas.pack(padx=15, pady=5)

    lbl_linea = tk.Label(ventana, text="", font=("Courier", 9), wraplength=820, pady=6)
    lbl_linea.pack()

    def dibujar():
        canvas.delete("all")
        instante, bloques = estados[idx[0]]
        lbl_estado.config(text=f"Estado {idx[0] + 1}/{len(estados)}  |  Instante t = {instante}")
        lbl_linea.config(text=lineas[idx[0]])

        x0 = 20
        y0 = 25
        alto = 65
        ancho_total = 800

        for inicio, estado, tam in bloques:
            ancho = (tam / MEMORIA_TOTAL) * ancho_total
            x1 = x0 + ancho
            color = colores.get(estado, "#CBD5E1")

            canvas.create_rectangle(x0, y0, x1, y0 + alto, fill=color, outline="black")
            if ancho >= 34:
                canvas.create_text((x0 + x1) / 2, y0 + 22, text=estado, font=("TkDefaultFont", 9, "bold"))
                canvas.create_text((x0 + x1) / 2, y0 + 44, text=str(tam), font=("TkDefaultFont", 8))
            canvas.create_text(x0, y0 + alto + 14, text=str(inicio), font=("TkDefaultFont", 8), anchor="w")
            x0 = x1

        canvas.create_text(20 + ancho_total, y0 + alto + 14, text=str(MEMORIA_TOTAL), font=("TkDefaultFont", 8), anchor="e")

    def anterior():
        if idx[0] > 0:
            idx[0] -= 1
            dibujar()

    def siguiente():
        if idx[0] < len(estados) - 1:
            idx[0] += 1
            dibujar()

    panel = tk.Frame(ventana, pady=8)
    panel.pack()
    tk.Button(panel, text="<< Anterior", command=anterior, width=14).pack(side=tk.LEFT, padx=6)
    tk.Button(panel, text="Siguiente >>", command=siguiente, width=14).pack(side=tk.LEFT, padx=6)

    dibujar()
    ventana.mainloop()


def mostrarMenu():
    print("[Menú del gestor de memoria]")
    print("1- Mejor hueco")
    print("2- Peor hueco")
    op = input("Elige el algoritmo(1-2): ").strip()

    if op == "1":
        algoritmo = "mejor"
    elif op == "2":
        algoritmo = "peor"
    else:
        print("ERROR: solo puedes elegir la opción 1 o 2.")
        sys.exit(1)

    ver = input("¿Mostrar visor grafico? [s/n]: ").strip().lower()
    mostrar_graf = (ver != "n")

    return algoritmo, mostrar_graf


def main():
    if len(sys.argv) != 2:
        print("ERROR: debes añadir SO.txt (gestormemoria.py SO.txt).")
        sys.exit(1)

    nombre = sys.argv[1]
    algoritmo, mostrar_graf = mostrarMenu()

    try:
        procesos = leerProcesos(nombre)
    except FileNotFoundError:
        print(f"ERROR: no se ha podido abrir el fichero '{nombre}'.")
        sys.exit(1)

    lineas = simularMemoria(procesos, algoritmo)
    guardarParticiones(lineas, FICHERO_SALIDA)

    print(f"\nGuardado en {FICHERO_SALIDA}:")
    for linea in lineas:
        print(linea)

    if mostrar_graf:
        abrirVisor(lineas, algoritmo)


if __name__ == "__main__":
    main()
