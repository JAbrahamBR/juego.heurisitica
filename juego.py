import tkinter as tk
import random
import heapq


class AgenteRecolectorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Agente Inteligente con Obstáculos - Heurística + A*")

        self.filas = 10
        self.columnas = 10
        self.tamano_celda = 50

        self.en_ejecucion = False
        self.modo_manual = False
        self.modo_obstaculos = False

        self.posicion_agente = (0, 0)
        self.paquetes_pendientes = []
        self.obstaculos = set()

        self.ruta_paso_a_paso = []
        self.orden_paquetes_planificado = []
        self.objetivo_actual = None

        self.pasos_realizados = 0
        self.distancia_total = 0
        self.paquetes_recogidos = 0

        self.crear_interfaz()
        self.reiniciar()

    # -------------------------------------------------
    # INTERFAZ
    # -------------------------------------------------
    def crear_interfaz(self):
        panel_superior = tk.Frame(self.root)
        panel_superior.pack(pady=8)

        self.btn_iniciar = tk.Button(
            panel_superior, text="▶ Iniciar", command=self.iniciar,
            bg="lightgreen", width=12
        )
        self.btn_iniciar.grid(row=0, column=0, padx=4)

        self.btn_pausar = tk.Button(
            panel_superior, text="⏸ Pausar", command=self.pausar,
            bg="lightyellow", width=12
        )
        self.btn_pausar.grid(row=0, column=1, padx=4)

        self.btn_reiniciar = tk.Button(
            panel_superior, text="🔄 Reiniciar", command=self.reiniciar,
            bg="lightcoral", width=12
        )
        self.btn_reiniciar.grid(row=0, column=2, padx=4)

        self.btn_manual = tk.Button(
            panel_superior, text="📦 Modo paquetes: OFF", command=self.toggle_modo_manual,
            bg="lightgray", width=18
        )
        self.btn_manual.grid(row=0, column=3, padx=4)

        self.btn_obstaculos = tk.Button(
            panel_superior, text="🧱 Modo obstáculos: OFF", command=self.toggle_modo_obstaculos,
            bg="lightgray", width=18
        )
        self.btn_obstaculos.grid(row=0, column=4, padx=4)

        tk.Label(panel_superior, text="Paquetes:").grid(row=0, column=5, padx=(12, 4))
        self.spin_paquetes = tk.Spinbox(panel_superior, from_=1, to=20, width=5)
        self.spin_paquetes.grid(row=0, column=6, padx=4)
        self.spin_paquetes.delete(0, tk.END)
        self.spin_paquetes.insert(0, "5")

        tk.Label(panel_superior, text="Velocidad:").grid(row=0, column=7, padx=(12, 4))
        self.slider_velocidad = tk.Scale(
            panel_superior, from_=50, to=800, orient="horizontal",
            length=180, resolution=50
        )
        self.slider_velocidad.set(200)
        self.slider_velocidad.grid(row=0, column=8, padx=4)

        self.canvas = tk.Canvas(
            self.root,
            width=self.columnas * self.tamano_celda,
            height=self.filas * self.tamano_celda,
            bg="white"
        )
        self.canvas.pack(padx=20, pady=10)
        self.canvas.bind("<Button-1>", self.click_canvas)

        panel_info = tk.Frame(self.root)
        panel_info.pack(fill="x", padx=20, pady=(0, 10))

        self.lbl_estado = tk.Label(panel_info, text="Estado: Listo", anchor="w", font=("Arial", 10, "bold"))
        self.lbl_estado.pack(fill="x")

        self.lbl_objetivo = tk.Label(panel_info, text="Objetivo actual: Ninguno", anchor="w")
        self.lbl_objetivo.pack(fill="x")

        self.lbl_explicacion = tk.Label(
            panel_info,
            text="Heurística: vecino más cercano + A* con distancia Manhattan",
            anchor="w"
        )
        self.lbl_explicacion.pack(fill="x")

        self.lbl_metricas = tk.Label(panel_info, text="", justify="left", anchor="w")
        self.lbl_metricas.pack(fill="x")

    # -------------------------------------------------
    # DIBUJO
    # -------------------------------------------------
    def dibujar_entorno(self):
        self.canvas.delete("all")

        # Cuadrícula
        for i in range(self.filas + 1):
            self.canvas.create_line(
                0, i * self.tamano_celda,
                self.columnas * self.tamano_celda, i * self.tamano_celda,
                fill="gainsboro"
            )
        for j in range(self.columnas + 1):
            self.canvas.create_line(
                j * self.tamano_celda, 0,
                j * self.tamano_celda, self.filas * self.tamano_celda,
                fill="gainsboro"
            )

        # Obstáculos
        for (x, y) in self.obstaculos:
            x1 = x * self.tamano_celda + 4
            y1 = y * self.tamano_celda + 4
            x2 = x1 + self.tamano_celda - 8
            y2 = y1 + self.tamano_celda - 8
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#444", outline="black")
            self.canvas.create_text(
                x * self.tamano_celda + self.tamano_celda // 2,
                y * self.tamano_celda + self.tamano_celda // 2,
                text="X",
                fill="white",
                font=("Arial", 10, "bold")
            )

        # Ruta planificada actual
        if self.ruta_paso_a_paso:
            puntos = [self.posicion_agente] + self.ruta_paso_a_paso
            for i in range(len(puntos) - 1):
                x1, y1 = puntos[i]
                x2, y2 = puntos[i + 1]
                cx1 = x1 * self.tamano_celda + self.tamano_celda // 2
                cy1 = y1 * self.tamano_celda + self.tamano_celda // 2
                cx2 = x2 * self.tamano_celda + self.tamano_celda // 2
                cy2 = y2 * self.tamano_celda + self.tamano_celda // 2
                self.canvas.create_line(cx1, cy1, cx2, cy2, fill="gray", width=2, dash=(4, 4))

        # Paquetes
        for (x, y) in self.paquetes_pendientes:
            x1 = x * self.tamano_celda + 10
            y1 = y * self.tamano_celda + 10
            x2 = x1 + self.tamano_celda - 20
            y2 = y1 + self.tamano_celda - 20
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="orange", outline="black")
            self.canvas.create_text(
                x * self.tamano_celda + self.tamano_celda // 2,
                y * self.tamano_celda + self.tamano_celda // 2,
                text="P",
                font=("Arial", 10, "bold")
            )

        # Agente
        ax, ay = self.posicion_agente
        ax1 = ax * self.tamano_celda + 5
        ay1 = ay * self.tamano_celda + 5
        ax2 = ax1 + self.tamano_celda - 10
        ay2 = ay1 + self.tamano_celda - 10
        self.canvas.create_oval(ax1, ay1, ax2, ay2, fill="dodgerblue", outline="black")
        self.canvas.create_text(
            ax * self.tamano_celda + self.tamano_celda // 2,
            ay * self.tamano_celda + self.tamano_celda // 2,
            text="A",
            fill="white",
            font=("Arial", 11, "bold")
        )

        self.actualizar_panel_info()

    # -------------------------------------------------
    # UTILIDADES
    # -------------------------------------------------
    def distancia_manhattan(self, p1, p2):
        return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

    def en_rango(self, x, y):
        return 0 <= x < self.columnas and 0 <= y < self.filas

    def vecinos(self, nodo):
        x, y = nodo
        candidatos = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        validos = []
        for nx, ny in candidatos:
            if self.en_rango(nx, ny) and (nx, ny) not in self.obstaculos:
                validos.append((nx, ny))
        return validos

    # -------------------------------------------------
    # A*
    # -------------------------------------------------
    def a_estrella(self, inicio, objetivo):
        frontera = []
        heapq.heappush(frontera, (0, inicio))

        vino_de = {}
        costo_hasta_ahora = {inicio: 0}

        while frontera:
            _, actual = heapq.heappop(frontera)

            if actual == objetivo:
                return self.reconstruir_camino(vino_de, inicio, objetivo)

            for vecino in self.vecinos(actual):
                nuevo_costo = costo_hasta_ahora[actual] + 1

                if vecino not in costo_hasta_ahora or nuevo_costo < costo_hasta_ahora[vecino]:
                    costo_hasta_ahora[vecino] = nuevo_costo
                    prioridad = nuevo_costo + self.distancia_manhattan(vecino, objetivo)
                    heapq.heappush(frontera, (prioridad, vecino))
                    vino_de[vecino] = actual

        return None

    def reconstruir_camino(self, vino_de, inicio, objetivo):
        if objetivo not in vino_de and objetivo != inicio:
            return None

        actual = objetivo
        camino = []

        while actual != inicio:
            camino.append(actual)
            actual = vino_de[actual]

        camino.reverse()
        return camino

    # -------------------------------------------------
    # PLANIFICACIÓN HEURÍSTICA
    # -------------------------------------------------
    def planificar_siguiente_objetivo(self):
        if not self.paquetes_pendientes:
            self.objetivo_actual = None
            return None, None

        candidatos = []

        for paquete in self.paquetes_pendientes:
            ruta = self.a_estrella(self.posicion_agente, paquete)
            if ruta is not None:
                candidatos.append((paquete, ruta))

        if not candidatos:
            return None, None

        mejor_paquete, mejor_ruta = min(
            candidatos,
            key=lambda item: self.distancia_manhattan(self.posicion_agente, item[0])
        )

        self.objetivo_actual = mejor_paquete
        self.lbl_explicacion.config(
            text=(
                f"Heurística: se eligió {mejor_paquete} por cercanía "
                f"(Manhattan = {self.distancia_manhattan(self.posicion_agente, mejor_paquete)}), "
                f"y la ruta se calculó con A* evitando obstáculos"
            )
        )

        return mejor_paquete, mejor_ruta

    # -------------------------------------------------
    # MODOS
    # -------------------------------------------------
    def toggle_modo_manual(self):
        self.modo_manual = not self.modo_manual
        if self.modo_manual:
            self.modo_obstaculos = False
            self.btn_manual.config(text="📦 Modo paquetes: ON", bg="#b7f0b7")
            self.btn_obstaculos.config(text="🧱 Modo obstáculos: OFF", bg="lightgray")
            self.lbl_estado.config(text="Estado: Modo paquetes activo")
        else:
            self.btn_manual.config(text="📦 Modo paquetes: OFF", bg="lightgray")
            self.lbl_estado.config(text="Estado: Listo")

    def toggle_modo_obstaculos(self):
        self.modo_obstaculos = not self.modo_obstaculos
        if self.modo_obstaculos:
            self.modo_manual = False
            self.btn_obstaculos.config(text="🧱 Modo obstáculos: ON", bg="#b7f0b7")
            self.btn_manual.config(text="📦 Modo paquetes: OFF", bg="lightgray")
            self.lbl_estado.config(text="Estado: Modo obstáculos activo")
        else:
            self.btn_obstaculos.config(text="🧱 Modo obstáculos: OFF", bg="lightgray")
            self.lbl_estado.config(text="Estado: Listo")

    def click_canvas(self, event):
        if self.en_ejecucion:
            return

        x = event.x // self.tamano_celda
        y = event.y // self.tamano_celda

        if not self.en_rango(x, y):
            return

        celda = (x, y)

        if celda == (0, 0):
            return

        if self.modo_manual:
            if celda in self.obstaculos:
                return

            if celda in self.paquetes_pendientes:
                self.paquetes_pendientes.remove(celda)
            else:
                self.paquetes_pendientes.append(celda)

        elif self.modo_obstaculos:
            if celda in self.paquetes_pendientes:
                return

            if celda in self.obstaculos:
                self.obstaculos.remove(celda)
            else:
                self.obstaculos.add(celda)

        self.ruta_paso_a_paso = []
        self.objetivo_actual = None
        self.dibujar_entorno()

    # -------------------------------------------------
    # GENERACIÓN / RESET
    # -------------------------------------------------
    def generar_paquetes_aleatorios(self, cantidad=5):
        posibles = [
            (x, y)
            for x in range(self.columnas)
            for y in range(self.filas)
            if (x, y) != (0, 0) and (x, y) not in self.obstaculos
        ]
        cantidad = min(cantidad, len(posibles))
        return random.sample(posibles, cantidad)

    def reiniciar(self):
        self.en_ejecucion = False
        self.posicion_agente = (0, 0)
        self.ruta_paso_a_paso = []
        self.objetivo_actual = None

        self.pasos_realizados = 0
        self.distancia_total = 0
        self.paquetes_recogidos = 0

        try:
            cantidad = int(self.spin_paquetes.get())
        except ValueError:
            cantidad = 5

        self.paquetes_pendientes = self.generar_paquetes_aleatorios(cantidad)

        self.lbl_estado.config(text="Estado: Reiniciado")
        self.lbl_explicacion.config(
            text="Heurística: vecino más cercano + A* con distancia Manhattan"
        )
        self.dibujar_entorno()

    # -------------------------------------------------
    # CONTROLES
    # -------------------------------------------------
    def iniciar(self):
        if self.en_ejecucion:
            return

        if not self.paquetes_pendientes:
            self.lbl_estado.config(text="Estado: No hay paquetes para recoger")
            return

        self.en_ejecucion = True
        self.lbl_estado.config(text="Estado: En ejecución")
        self.ciclo_animacion()

    def pausar(self):
        self.en_ejecucion = False
        self.lbl_estado.config(text="Estado: Pausado")

    # -------------------------------------------------
    # ANIMACIÓN
    # -------------------------------------------------
    def ciclo_animacion(self):
        if not self.en_ejecucion:
            return

        if self.ruta_paso_a_paso:
            nueva_posicion = self.ruta_paso_a_paso.pop(0)

            if nueva_posicion != self.posicion_agente:
                self.pasos_realizados += 1
                self.distancia_total += 1

            self.posicion_agente = nueva_posicion

            if self.posicion_agente in self.paquetes_pendientes:
                self.paquetes_pendientes.remove(self.posicion_agente)
                self.paquetes_recogidos += 1
                self.objetivo_actual = None
                self.lbl_explicacion.config(
                    text="Paquete recogido. Replanificando siguiente objetivo..."
                )

            self.dibujar_entorno()
            self.root.after(self.slider_velocidad.get(), self.ciclo_animacion)
            return

        if self.paquetes_pendientes:
            objetivo, ruta = self.planificar_siguiente_objetivo()

            if objetivo is None or ruta is None:
                self.en_ejecucion = False
                self.lbl_estado.config(text="Estado: Hay paquetes bloqueados sin ruta")
                self.dibujar_entorno()
                return

            self.ruta_paso_a_paso = ruta
            self.dibujar_entorno()
            self.root.after(self.slider_velocidad.get(), self.ciclo_animacion)
            return

        self.en_ejecucion = False
        self.lbl_estado.config(text="Estado: Ruta completada")
        self.dibujar_entorno()

        self.canvas.create_text(
            self.columnas * self.tamano_celda / 2,
            self.filas * self.tamano_celda / 2,
            text="¡Ruta Completada!",
            font=("Arial", 22, "bold"),
            fill="green"
        )

    # -------------------------------------------------
    # PANEL INFO
    # -------------------------------------------------
    def actualizar_panel_info(self):
        self.lbl_objetivo.config(
            text=f"Objetivo actual: {self.objetivo_actual if self.objetivo_actual else 'Ninguno'}"
        )

        restantes = len(self.paquetes_pendientes)
        self.lbl_metricas.config(
            text=(
                f"Pasos realizados: {self.pasos_realizados} | "
                f"Distancia total: {self.distancia_total} | "
                f"Paquetes recogidos: {self.paquetes_recogidos} | "
                f"Paquetes restantes: {restantes} | "
                f"Obstáculos: {len(self.obstaculos)}"
            )
        )


if __name__ == "__main__":
    ventana = tk.Tk()
    app = AgenteRecolectorApp(ventana)
    ventana.mainloop()