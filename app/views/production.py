import customtkinter as ctk

from tkinter import messagebox

from app.services.production_service import (
    ProductionService
)

from app.services.bom_service import (
    BomService
)


class ProductionView(ctk.CTkFrame):

    def __init__(
        self,
        master,
        current_user
    ):
        super().__init__(
            master,
            fg_color="transparent"
        )

        self.user = current_user

        self.product_map = {}

        self.selected_order = None

        self.build_ui()

        self.load_data()

    def build_ui(self):

        ctk.CTkLabel(
            self,
            text="Producción",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        frame = ctk.CTkFrame(self)

        frame.pack(
            fill="both",
            expand=True
        )

        frame.grid_columnconfigure(
            0,
            weight=1
        )

        frame.grid_columnconfigure(
            1,
            weight=1
        )

        frame.grid_rowconfigure(
            0,
            weight=1
        )

        #
        # PANEL IZQUIERDO
        #

        left_panel = ctk.CTkFrame(frame)

        left_panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 5)
        )

        ctk.CTkLabel(
            left_panel,
            text="Producto Terminado"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.product_menu = ctk.CTkOptionMenu(
            left_panel,
            values=[""]
        )

        self.product_menu.pack(
            fill="x",
            padx=10
        )

        ctk.CTkLabel(
            left_panel,
            text="Cantidad"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.quantity = ctk.CTkEntry(
            left_panel,
            placeholder_text="Cantidad a producir"
        )

        self.quantity.pack(
            fill="x",
            padx=10
        )

        ctk.CTkLabel(
            left_panel,
            text="Observaciones"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.notes = ctk.CTkTextbox(
            left_panel,
            height=100
        )

        self.notes.pack(
            fill="x",
            padx=10
        )

        ctk.CTkButton(
            left_panel,
            text="Crear Orden",
            command=self.create_order
        ).pack(
            fill="x",
            padx=10,
            pady=(10, 4)
        )

        ctk.CTkButton(
            left_panel,
            text="Producir Ahora",
            command=self.execute_production
        ).pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        ctk.CTkLabel(
            left_panel,
            text="COMPONENTES BOM",
            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=10,
            pady=(8, 4)
        )

        self.bom_box = ctk.CTkTextbox(
            left_panel,
            height=250
        )

        self.bom_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

        #
        # PANEL DERECHO
        #

        right_panel = ctk.CTkFrame(frame)

        right_panel.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(5, 0)
        )

        ctk.CTkLabel(
            right_panel,
            text="ORDENES DE PRODUCCIÓN",
            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 4)
        )

        self.orders_box = ctk.CTkTextbox(
            right_panel
        )

        self.orders_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

        self.orders_box.bind(
            "<Button-1>",
            self.select_order
        )

    def load_data(self):

        products = (
            ProductionService
            .get_products()
        )

        self.product_map = {
            p["nombre"]: p["id"]
            for p in products
        }

        self.product_menu.configure(
            values=list(
                self.product_map.keys()
            ),
            command=lambda _: self.refresh_bom()
        )

        if products:

            self.product_menu.set(
                products[0]["nombre"]
            )

            self.refresh_bom()

    def refresh_bom(self):

        product_id = self.product_map.get(
            self.product_menu.get()
        )

        if not product_id:
            return

        rows = BomService.get_bom(
            product_id
        )

        self.bom_box.configure(
            state="normal"
        )

        self.bom_box.delete(
            "1.0",
            "end"
        )

        if not rows:

            self.bom_box.insert(
                "end",
                "El producto no posee BOM."
            )

        else:

            for row in rows:

                self.bom_box.insert(
                    "end",
                    (
                        f"{row['materia_prima']} | "
                        f"{row['cantidad']:.3f} "
                        f"{row['unidad']} | "
                        f"Merma {row['merma']:.3f}\n"
                    )
                )

        self.bom_box.configure(
            state="disabled"
        )

    def create_order(self):

        try:

            quantity = float(
                self.quantity.get()
                .replace(",", ".")
            )

        except Exception:

            messagebox.showwarning(
                "Cantidad",
                "Ingresá una cantidad válida."
            )

            return

        if quantity <= 0:

            messagebox.showwarning(
                "Cantidad",
                "La cantidad debe ser mayor a cero."
            )

            return

        product_id = (
            self.product_map.get(
                self.product_menu.get()
            )
        )

        order_id = (
            ProductionService.create_order(
                product_id,
                quantity,
                self.user["usuario"],
                self.notes.get(
                    "1.0",
                    "end"
                ).strip()
            )
        )

        self.orders_box.configure(
            state="normal"
        )

        self.orders_box.insert(
            "end",
            (
                f"OP {order_id} | "
                f"{self.product_menu.get()} | "
                f"{quantity:.3f}\n"
            )
        )

        self.orders_box.configure(
            state="disabled"
        )

        messagebox.showinfo(
            "Producción",
            (
                f"Orden de Producción "
                f"{order_id} creada."
            )
        )
        self.quantity.delete(
            0,
            "end"
        )

        self.notes.delete(
            "1.0",
            "end"
        )

    def execute_production(self):

        try:

            quantity = float(
                self.quantity.get()
                .replace(",", ".")
            )

        except Exception:

            messagebox.showwarning(
                "Cantidad",
                "Ingresá una cantidad válida."
            )

            return

        product_id = (
            self.product_map.get(
                self.product_menu.get()
            )
        )

        try:

            ProductionService.execute_order(
                product_id,
                quantity,
                self.user["usuario"]
            )

            messagebox.showinfo(
                "Producción",
                "Producción completada."
            )

        except Exception as ex:

            messagebox.showerror(
                "Producción",
                str(ex)
            )

    def select_order(self, event):

        idx = self.orders_box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.orders_box.get(
            idx,
            f"{idx} lineend"
        )

        if not line.startswith("OP"):
            return

        try:

            quantity = float(
                line.split("|")[2]
                .strip()
            )

            self.quantity.delete(
                0,
                "end"
            )

            self.quantity.insert(
                0,
                str(quantity)
            )

        except Exception:
            pass
        
    def refresh(self):

        self.refresh_bom()