import customtkinter as ctk
from app.utils.formatters import format_money
from app.services.dashboard_service import (
    DashboardService
)
from pathlib import Path
import os

matplotlib = None
Figure = None
FigureCanvasTkAgg = None

def _ensure_matplotlib():
    global matplotlib, Figure, FigureCanvasTkAgg
    if matplotlib is not None:
        return True
    try:
        import matplotlib as _mpl
        # Prefer TkAgg for embedding in Tkinter; set only if not already set
        try:
            _mpl.use("TkAgg")
        except Exception:
            pass
        from matplotlib.figure import Figure as _Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg as _FigureCanvasTkAgg
        matplotlib = _mpl
        Figure = _Figure
        FigureCanvasTkAgg = _FigureCanvasTkAgg
        return True
    except Exception:
        matplotlib = None
        Figure = None
        FigureCanvasTkAgg = None
        return False


class DashboardView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color="transparent")
        self.user = user
        ctk.CTkLabel(
            self,
            text=f"Dashboard - {user['nombre']}",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w")

        # Info box
        self.box = ctk.CTkTextbox(self, height=4)
        self.box.pack(fill="x", padx=8, pady=(6,4))

        # Grid for charts
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, pady=6, padx=6)
        grid.grid_rowconfigure(0, weight=1)
        grid.grid_rowconfigure(1, weight=1)
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        # Sales frame
        self.sales_frame = ctk.CTkFrame(grid, corner_radius=12)
        self.sales_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        ctk.CTkLabel(self.sales_frame, text="Ventas (tendencia)", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=8, pady=(8,4))
        self.period_selector = ctk.CTkOptionMenu(self.sales_frame, values=["Diaria", "Semanal", "Mensual", "Anual"])
        self.period_selector.set("Semanal")
        self.period_selector.pack(anchor="w", padx=8)
        ctk.CTkButton(self.sales_frame, text="Actualizar", command=self.draw_sales).pack(anchor="w", padx=8, pady=(6,8))
        self.sales_canvas_holder = ctk.CTkFrame(self.sales_frame)
        self.sales_canvas_holder.pack(fill="both", expand=True, padx=8, pady=8)

        # Cashflow frame
        self.cash_frame = ctk.CTkFrame(grid, corner_radius=12)
        self.cash_frame.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        ctk.CTkLabel(self.cash_frame, text="Flujo de caja (Ingresos vs Egresos)", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=8, pady=(8,4))
        ctk.CTkButton(self.cash_frame, text="Actualizar", command=self.draw_cashflow).pack(anchor="w", padx=8, pady=(6,8))
        self.cash_canvas_holder = ctk.CTkFrame(self.cash_frame)
        self.cash_canvas_holder.pack(fill="both", expand=True, padx=8, pady=8)

        # Stock monetizado frame
        self.stock_frame = ctk.CTkFrame(grid, corner_radius=12)
        self.stock_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=8, pady=8)
        ctk.CTkLabel(self.stock_frame, text="Stock monetizado", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=8, pady=(8,4))
        ctk.CTkButton(self.stock_frame, text="Actualizar", command=self.draw_stock).pack(anchor="w", padx=8, pady=(6,8))
        self.stock_canvas_holder = ctk.CTkFrame(self.stock_frame)
        self.stock_canvas_holder.pack(fill="both", expand=True, padx=8, pady=8)

        # Initial draw
        self.refresh()
        self.draw_all()

    def refresh(self):
        summary = DashboardService.get_summary()

        products = summary["products"]
        tasks = summary["tasks"]
        clients = summary["clients"]
        ventas = summary["sales"]
        ventas_suspendidas = summary["suspended_sales"]
        tickets_emitidos = summary["tickets"]

        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert(
            "end",
            f"Productos activos: {products}    Clientes activos: {clients}    Ventas: {ventas}    Tickets: {tickets_emitidos}    Tareas pendientes: {tasks}"
        )
        self.box.configure(state="disabled")

    def draw_all(self):
        self.draw_sales()
        self.draw_cashflow()
        self.draw_stock()

    def _clear_holder(self, holder):
        for w in holder.winfo_children():
            w.destroy()

    def draw_sales(self):
        period = self.period_selector.get()
        data = self._get_sales_aggregation(period)
        labels = [d[0] for d in data]
        values = [d[1] for d in data]

        self._clear_holder(self.sales_canvas_holder)
        if not _ensure_matplotlib():
            ctk.CTkLabel(self.sales_canvas_holder, text="Matplotlib no disponible — instala 'matplotlib' en el entorno").pack()
            return

        fig = Figure(figsize=(5.6, 3.2), dpi=100)
        ax = fig.add_subplot(111)
        fig.subplots_adjust(left=0.12, right=0.96, bottom=0.25, top=0.82)
        ax.plot(labels, values, marker="o")
        ax.set_title(f"Ventas - {period}")
        if labels:
            ax.set_xticks(range(len(labels)))
            ax.set_xticklabels(labels, rotation=45, ha="right")

        canvas = FigureCanvasTkAgg(fig, master=self.sales_canvas_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # Save image for verification
        try:
            images_dir = Path(__file__).resolve().parent.parent.parent / "data" / "dashboard_images"
            images_dir.mkdir(parents=True, exist_ok=True)
            fig.savefig(str(images_dir / "ventas.png"))
        except Exception:
            pass

    def draw_cashflow(self):
        data = self._get_cashflow_recent()
        labels = [d[0] for d in data]
        ingresos = [d[1] for d in data]
        egresos = [d[2] for d in data]

        self._clear_holder(self.cash_canvas_holder)
        if not _ensure_matplotlib():
            ctk.CTkLabel(self.cash_canvas_holder, text="Matplotlib no disponible — instala 'matplotlib' en el entorno").pack()
            return

        fig = Figure(figsize=(5.8, 3.2), dpi=100)
        ax = fig.add_subplot(111)
        fig.subplots_adjust(left=0.12, right=0.96, bottom=0.2, top=0.82)
        x = range(len(labels))
        ax.bar([i - 0.2 for i in x], ingresos, width=0.4, label="Ingresos")
        ax.bar([i + 0.2 for i in x], egresos, width=0.4, label="Egresos")
        ax.set_xticks(x)
        if labels:
            ax.set_xticklabels(labels, rotation=45, ha="right")
        ax.legend()
        ax.set_title("Flujo de caja (últimos períodos)")

        canvas = FigureCanvasTkAgg(fig, master=self.cash_canvas_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        try:
            images_dir = Path(__file__).resolve().parent.parent.parent / "data" / "dashboard_images"
            images_dir.mkdir(parents=True, exist_ok=True)
            fig.savefig(str(images_dir / "cashflow.png"))
        except Exception:
            pass

    @staticmethod
    def _stock_chart_mode_for(items):
        return "histogram" if len(items) >= 20 else "barh"

    def draw_stock(self):
        total, stock_items = self._get_stock_monetized()
        labels = [r[0] for r in stock_items]
        values = [r[1] for r in stock_items]

        self._clear_holder(self.stock_canvas_holder)
        if not _ensure_matplotlib():
            ctk.CTkLabel(self.stock_canvas_holder, text=f"Stock total: {format_money(total)} — instala 'matplotlib' para ver gráfico").pack()
            return

        fig = Figure(figsize=(8.2, 3.0), dpi=100)
        ax = fig.add_subplot(111)
        fig.subplots_adjust(left=0.14, right=0.97, bottom=0.2, top=0.82)

        if not values:
            ax.text(0.5, 0.5, "Sin productos activos", ha="center", va="center")
            ax.set_axis_off()
        else:
            mode = self._stock_chart_mode_for(stock_items)
            if mode == "histogram":
                bins = min(15, max(5, int(len(values) ** 0.5)))
                ax.hist(values, bins=bins, color="#4ea1d3", edgecolor="black", alpha=0.85)
                ax.set_title(f"Distribución del stock monetizado: {format_money(total)}")
                ax.set_xlabel("Valor por producto")
                ax.set_ylabel("Cantidad de productos")
            else:
                display_labels = labels[:15]
                display_values = values[:15]
                ax.barh(display_labels[::-1], display_values[::-1], color="#4ea1d3", edgecolor="black")
                ax.invert_yaxis()
                ax.set_title(f"Stock monetizado total: {format_money(total)}")
                ax.set_xlabel("Valor monetario")
                ax.set_ylabel("Producto")

        canvas = FigureCanvasTkAgg(fig, master=self.stock_canvas_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        try:
            images_dir = Path(__file__).resolve().parent.parent.parent / "data" / "dashboard_images"
            images_dir.mkdir(parents=True, exist_ok=True)
            fig.savefig(str(images_dir / "stock.png"))
        except Exception:
            pass

    def _get_sales_aggregation(
        self,
        period
    ):
        return DashboardService.get_sales_aggregation(
            period
        )

    def _get_cashflow_recent(self):
        return DashboardService.get_cashflow_recent()

    def _get_stock_monetized(self):
        return DashboardService.get_stock_monetized()
