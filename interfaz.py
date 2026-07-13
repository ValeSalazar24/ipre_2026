import tkinter as tk
from tkinter import ttk
from database import *
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from funciones_sn import graficar_forcedlc
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk


class IPREApp:

    def __init__(self, root):
        self.db_name = 'supernovae_v16.db'
        self.info_visible = True
        self.root = root #
        self.configurar_estilo()
        self.candidato_actual = None
        self.m_peak = -1
        

        self.root.title("Supernova Candidate Explorer")
        self.root.geometry("1200x800")
        
        # Ajustar ventana para que paneles crezcan
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        self.labels = {}

        self.crear_busqueda()
        self.widgets_info = []

        self.crear_paneles()

        self.crear_estado()
        self.crear_resultados()
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.canvas = None
        self.resultados_visibles = True

        self.boton_resultados = ttk.Button(
        self.root,
        
        text="▼ Results",
        command=self.toggle_resultados
    )

        self.boton_resultados.grid(row=2,
                                    column=0,
                                    sticky="w",
                                    padx=10,
                                    pady=(5,0)
                                    )

    
    def configurar_estilo(self):

        style = ttk.Style()

        style.theme_use("clam")

        style.configure(
            "TFrame",
            background="#f6f8fa"
        )

        style.configure(
            "TLabelframe",
            background="#ffffff",
            borderwidth=1
        )

        style.configure(
            "TLabelframe.Label",
            background="#ffffff",
            font=("Arial", 11, "bold")
        )

        style.configure(
            "TLabel",
            background="#ffffff",
            font=("Arial", 10)
        )

        style.configure(
            "TButton",
            font=("Arial", 10)
        )

        style.configure(
            "Treeview",
            background="white",
            fieldbackground="white",
            rowheight=28,
            font=("Arial",10)
        )

        style.configure(
            "Treeview.Heading",
            font=("Arial",10,"bold")
        )
    
    def buscar(self, event=None):

        photpipe_id = self.entrada_busqueda.get().strip()

        if not photpipe_id:
            return

        candidato = obtener_candidato(photpipe_id)

        if candidato is None:
            return

        self.actualizar_info(candidato)
        self.mostrar_curva(candidato)
    
    def buscar_filtros(self):

        ccd = self.ccd_entry.get()

        categoria = self.categoria.get()

        filtro = self.filtro.get()


        df = buscar_avanzado(
            self.db_name,
            ccd=ccd,
            typesn=categoria,
            filtro=filtro
        )
        self.llenar_tabla(df)

    def limpiar_placeholder(self,event):

        if self.entrada_busqueda.get()=="Search Photpipe ID...":
            self.entrada_busqueda.delete(0,tk.END)
    
    def restaurar_placeholder(self, event):

        if self.entrada_busqueda.get() == "":
            self.entrada_busqueda.insert(
                0,
                "Search Photpipe ID..."
            )
            
    def crear_busqueda(self):

        frame_busqueda = ttk.Frame(
            self.root,
            padding=15
        )

        frame_busqueda.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=10,
            pady=10
        )

        frame_busqueda.columnconfigure(0, weight=1)


        # Barra principal
        self.entrada_busqueda = ttk.Entry(
            frame_busqueda,
            font=("Arial", 13)
        )

        self.entrada_busqueda.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0,5)
        )

        self.entrada_busqueda.insert(
            0,
            "Search Photpipe ID..."
        )

        self.entrada_busqueda.bind(
            "<FocusIn>",
            self.limpiar_placeholder
        )
        self.entrada_busqueda.bind(
            "<FocusOut>",
            self.restaurar_placeholder
        )


        boton_buscar = ttk.Button(
            frame_busqueda,
            text="🔍",
            width=3,
            command=self.buscar
        )

        boton_buscar.grid(
            row=0,
            column=1
        )


        # Botón advanced search
        self.mostrar_avanzado = False

        self.boton_avanzado = ttk.Button(
            frame_busqueda,
            text="Advanced search ▼",
            command=self.toggle_avanzado
        )

        self.boton_avanzado.grid(
            row=1,
            column=0,
            sticky="w",
            pady=(10,0)
        )


        # Panel avanzado
        self.frame_avanzado = ttk.LabelFrame(
            frame_busqueda,
            text="Filters",
            padding=10
        )

        self.crear_filtros()
    
    def toggle_avanzado(self):

        if self.mostrar_avanzado:

            self.frame_avanzado.grid_forget()

            self.boton_avanzado.config(
                text="Advanced search ▼"
            )

        else:

            self.frame_avanzado.grid(
                row=2,
                column=0,
                sticky="ew",
                pady=10
            )

            self.boton_avanzado.config(
                text="Advanced search ▲"
            )


        self.mostrar_avanzado = not self.mostrar_avanzado
    
    def toggle_info(self):

        if self.info_visible:

            # =====================================
            # Ocultar solamente los widgets internos
            # =====================================

            for widget in self.widgets_info:
                widget.pack_forget()

            self.boton_info.config(
                text="▶ Clasificar SN"
            )

        else:

            # =====================================
            # Mostrar nuevamente los widgets
            # =====================================

            self.widgets_info[0].pack(anchor="w")
            self.widgets_info[1].pack(fill="x")
            self.widgets_info[2].pack(anchor="w")
            self.widgets_info[3].pack(fill="x")
            self.widgets_info[4].pack(fill="x")

            self.boton_info.config(
                text="▼  Clasificar SN"
            )

        self.info_visible = not self.info_visible
    
    def crear_filtros(self):

        ttk.Label(
            self.frame_avanzado,
            text="CCD:"
        ).grid(row=0,column=0,padx=5,pady=5)

        self.ccd_entry = ttk.Entry(
            self.frame_avanzado,
            width=10
        )

        self.ccd_entry.grid(
            row=0,
            column=1
        )
        self.ccd_entry.bind(
                    "<Return>",
                    self.buscar
                )


        ttk.Label(
            self.frame_avanzado,
            text="Category:"
        ).grid(row=1,column=0)


        self.categoria = ttk.Combobox(
            self.frame_avanzado,
            values=[
                "SN",
                "SN?",
                "SN I",
                "SN II",
                "Variable",
                "Preguntar",
                ""
            ]
        )

        self.categoria.grid(
            row=1,
            column=1
        )


        ttk.Label(
            self.frame_avanzado,
            text="Filter:"
        ).grid(row=2,column=0)


        self.filtro = ttk.Combobox(
            self.frame_avanzado,
            values=[
                "g",
                "r",
                "i",
                "z"
            ]
        )

        self.filtro.grid(
            row=2,
            column=1
        )

        self.boton_filtrar = ttk.Button(
            self.frame_avanzado,
            text="Search",
            command=self.buscar_filtros
        )

        self.boton_filtrar.grid(
            row=4,
            column=0,
            columnspan=2,
            pady=10
        )            
    def crear_estado(self):
        return
    
    def crear_paneles(self):
        self.frame_central = ttk.Frame(self.root,
                                       padding = 10)
        self.frame_central.grid(
            row=1,
            column=0,
            sticky = 'nsew',
            padx = 10,
            pady=10
        )

        self.frame_izquierdo = ttk.Frame(self.frame_central)
        self.frame_izquierdo.grid(
            row=0,
            column=0,
            sticky="ns"
        )

        self.frame_derecho = ttk.Frame(self.frame_central)
        self.frame_derecho.grid(
            row=0,
            column=1,
            rowspan=3,
            sticky="nsew"
        )

        self.crear_panel_info()     # Panel izq
        self.crear_panel_curva()    # Derecho con curva de luz
        self.frame_central.columnconfigure(0, weight=3)  # información
        self.frame_central.columnconfigure(1, weight=1)  # gráfico
        self.frame_central.rowconfigure(0, weight=1)
        self.frame_derecho.rowconfigure(0, weight=3)
        self.frame_derecho.columnconfigure(0, weight=3)


        return 
    
    def cerrar(self):

        plt.close("all")

        self.root.destroy()
    
    def crear_panel_info(self):

        # ==========================================================
        # CAMBIO 1:
        # Crear un contenedor general para Candidate Review.
        #
        # Dentro de este frame estarán:
        #   - Botón mostrar/minimizar
        #   - Panel de clasificación
        #
        # Esto evita que al agrandar la ventana se separen.
        # ==========================================================

        self.frame_review = ttk.Frame(
            self.frame_central
        )

        self.frame_review.grid(
            row=0,
            column=0,
            sticky="nw",
            padx=10
        )


        # ==========================================================
        # CAMBIO 2:
        # El botón ahora pertenece a frame_review,
        # no directamente a frame_central.
        # ==========================================================

        self.boton_info = ttk.Button(
            self.frame_review,
            text="▼ Minimizar",
            command=self.toggle_info
        )

        self.boton_info.pack(
            anchor="w",
            pady=(0,5)
        )


        # ==========================================================
        # PANEL PRINCIPAL DE CLASIFICACIÓN
        # Ahora también pertenece a frame_review.
        # ==========================================================

        self.frame_info = ttk.LabelFrame(
            self.frame_review,
            text="Candidate Classification",
            padding=10,
            width=370,
            height=550
        )

        self.frame_info.pack(
            anchor="w"
        )

        # Mantener tamaño fijo del panel
        self.frame_info.pack_propagate(False)


        # Lista donde guardamos widgets internos
        # para ocultarlos/mostrarlos con toggle_info()
        self.widgets_info = []


        # ==========================================================
        # CATEGORÍA
        # ==========================================================

        label_categoria = ttk.Label(
            self.frame_info,
            text="Cambiar categoría"
        )

        label_categoria.pack(
            anchor="w",
            pady=(10,10)
        )

        self.widgets_info.append(label_categoria)


        self.combo_accion = ttk.Combobox(
            self.frame_info,
            state="readonly",
            values=[
                "-",
                "SN?",
                "SN",
                "SN I",
                "SN II",
                "Preguntar",
                "Variable"
            ]
        )

        self.combo_accion.pack(
            fill="x"
        )

        self.combo_accion.current(0)

        self.widgets_info.append(self.combo_accion)



        # ==========================================================
        # COMENTARIOS
        # ==========================================================

        label_comments = ttk.Label(
            self.frame_info,
            text="Comentarios",
            padding=10
        )

        label_comments.pack(
            anchor="w"
        )

        self.widgets_info.append(label_comments)



        self.text_comments = tk.Text(
            self.frame_info,
            width=35,
            height=4
        )

        self.text_comments.pack(
            fill="x"
        )

        self.widgets_info.append(self.text_comments)



        # ==========================================================
        # BOTÓN GUARDAR
        # ==========================================================

        self.boton_accion = ttk.Button(
            self.frame_info,
            text="Save",
            command = self.guardar_revision
        )

        self.boton_accion.pack(
            fill="x",
            pady=(10,0)
        )

        self.widgets_info.append(self.boton_accion)


        # ==========================================================
        # ESTADO INICIAL
        #
        # Si quieres que empiece minimizado:
        # dejamos True y llamamos toggle_info().
        #
        # Si quieres que empiece abierto:
        # elimina estas dos líneas.
        # ==========================================================

        self.info_visible = True
        self.toggle_info()
    
    def crear_panel_curva(self):

        self.frame_curva = ttk.LabelFrame(
            self.frame_derecho,
            text="Curva de luz",
            padding=5,
            width=400,
            height=520
        )

        self.frame_curva.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=10
        )

        self.frame_curva.grid_propagate(False)

        self.frame_curva.columnconfigure(0, weight=1)
        self.frame_curva.rowconfigure(0, weight=1)

        self.canvas = None

    def mostrar_curva(self, candidato):

        figura = graficar_forcedlc(candidato)[0]
        self.m_peak = graficar_forcedlc(candidato)[1]

        if figura is None:
            return

        # Destruir gráfico anterior
        if hasattr(self, "toolbar") and self.toolbar is not None:
            self.toolbar.destroy()

        if hasattr(self, "canvas") and self.canvas is not None:
            self.canvas.get_tk_widget().destroy()

        # Crear nuevo canvas
        self.canvas = FigureCanvasTkAgg(
            figura,
            master=self.frame_curva
        )

        # Crear toolbar
        self.toolbar = NavigationToolbar2Tk(
            self.canvas,
            self.frame_curva,
            pack_toolbar=False
        )

        self.toolbar.update()

        # Empaquetar toolbar
        self.toolbar.pack(fill="x")

        # Empaquetar gráfico
        self.canvas.get_tk_widget().pack(
            fill="both",
            expand=True
        )

        self.canvas.draw()
    
    def limpiar_curva(self):
        for widget in self.frame_curva.winfo_children():
            widget.destroy()
            
    def actualizar_info(self, candidato):

        for campo, widget in self.labels.items():

            if campo in candidato.index:
                widget.config(
                    text = str(candidato[campo])
                )

    def seleccionar_candidato(self, event):

        seleccion = self.tabla.selection()

        if not seleccion:
            return None

        valores = self.tabla.item(seleccion[0])["values"]

        photpipe_id = valores[0]


        # =====================================================
        # Guardamos qué candidato estamos editando
        # =====================================================

        self.candidato_actual = photpipe_id


        candidato = obtener_candidato(self.db_name,
            photpipe_id
        )


        self.actualizar_info(candidato)

        self.cargar_revision(candidato)

        self.mostrar_curva(candidato)

    def cargar_revision(self, candidato):

        # Cargar categoría actual

        if "typesn" in candidato.index:

            categoria = candidato["typesn"]

            valores = self.combo_accion["values"]

            if categoria in valores:
                self.combo_accion.set(categoria)
            else:
                self.combo_accion.set("-")


        # Cargar comentarios actuales

        self.text_comments.delete(
            "1.0",
            tk.END
        )


        if "comments" in candidato.index:

            comentario = candidato["comments"]

            if comentario:
                self.text_comments.insert(
                    "1.0",
                    comentario
                )

    def crear_resultados(self):

        columnas = (
            "photpipe_id",
            "ccd",
            "typesn",
            "m_peak",
            "ra",
            "dec"
        )

        self.frame_resultados = ttk.LabelFrame(
            self.root,
            text="Resultados",
            padding=10
        )

        self.frame_resultados.grid(
            row=3,
            column=0,
            sticky="nsew",
            padx=10,
            pady=5
        )

        # El frame debe poder expandirse
        self.frame_resultados.rowconfigure(0, weight=1)
        self.frame_resultados.columnconfigure(0, weight=1)

        # Treeview
        self.tabla = ttk.Treeview(
            self.frame_resultados,
            columns=columnas,
            show="headings",
            height=6
        )

        for col in columnas:
            self.tabla.heading(col, text=col)
            self.tabla.column(col, width=140)

        # Scroll vertical
        scrollbar_y = ttk.Scrollbar(
            self.frame_resultados,
            orient="vertical",
            command=self.tabla.yview
        )

        # Scroll horizontal
        scrollbar_x = ttk.Scrollbar(
            self.frame_resultados,
            orient="horizontal",
            command=self.tabla.xview
        )

        self.tabla.configure(
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )

        # Posición
        self.tabla.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")

        self.tabla.bind("<Double-1>", self.seleccionar_candidato)
    
    def llenar_tabla(self, df):
        """
        Esto llena la tabla de resultados
        """
        #Vaciamos la tabla
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        #Agregamos filas nuevas
        for _, candidato in df.iterrows():

            self.tabla.insert(
                "",
                "end",
                values=(
                candidato["photpipe_id"],
                candidato["ccd"],
                candidato["typesn"],
                candidato["m_peak"],
                candidato["ra"],
                candidato["dec"]
                
            )
            )

        
        return
    
    def toggle_resultados(self):

        if self.resultados_visibles:

            self.frame_resultados.grid_remove()

            self.boton_resultados.config(
                text="▶ Results"
            )

        else:

            self.frame_resultados.grid()

            self.boton_resultados.config(
                text="▼ Results"
            )

        self.resultados_visibles = not self.resultados_visibles
    
    def guardar_revision(self):

        if self.candidato_actual is None:

            print("No hay candidato seleccionado")
            return


        nueva_categoria = self.combo_accion.get()

        nuevos_comentarios = self.text_comments.get(
            "1.0",
            tk.END
        ).strip()
        m_peak = self.m_peak
        print(m_peak)
        # ACA SE HACE EL UPDATE DE LA BASE
        actualizar_revision(
            self.db_name,
            self.candidato_actual,
            nueva_categoria,
            nuevos_comentarios,
            m_peak
        )

        ccd = self.ccd_entry.get()

        categoria = self.categoria.get()

        filtro = self.filtro.get()


        df = buscar_avanzado(
            self.db_name,
            ccd=ccd,
            typesn=categoria,
            filtro=filtro
        )
        
        self.llenar_tabla(df)

        print(
            f"{self.candidato_actual} actualizado"
        )


if __name__ == "__main__":

    root = tk.Tk()

    app = IPREApp(root)
    df = buscar_por_ccd('supernovae_v16.db',1)

    app.llenar_tabla(df)

    root.mainloop()