import re

import customtkinter as ctk

from tkinter import messagebox

from app.services.production_service import (
    ProductionService
)

from app.repositories.production_repository import (
    ProductionRepository
)

from app.services.bom_service import (
    BomService
)
from app.services.warehouse_service import (
    WarehouseService
)
from app.utils.formatters import format_qty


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
        self.warehouse_map = {}

        self.selected_order = None

        self.build_ui()

        self.load_data()

    def can_manage_production(self):

        if self.user.get("rol") == "dueno":
            return True

        permissions = self.user.get(
            "permisos",
            {}
        )

        return bool(

            permissions.get(
                "puede_configurar",
                0
            )

            or

            permissions.get(
                "puede_producir",
                0
            )

        )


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
        self.quantity.bind(
            "<KeyRelease>",
            lambda _: self.refresh_bom()
        )

        self.quantity.pack(
            fill="x",
            padx=10
        )

        ctk.CTkLabel(
            left_panel,
            text="Depósito de consumo de materias primas"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.raw_material_warehouse_menu = (
            ctk.CTkOptionMenu(
                left_panel,
                values=[""],
                command=lambda _: self.refresh_bom()
            )
        )
        self.raw_material_warehouse_menu.pack(
            fill="x",
            padx=10
        )

        ctk.CTkLabel(
            left_panel,
            text="Depósito de ingreso de producto terminado"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.finished_product_warehouse_menu = (
            ctk.CTkOptionMenu(
                left_panel,
                values=[""],
                command=lambda _: (
                    self.refresh_finished_product_stock()
                )
            )
        )
        self.finished_product_warehouse_menu.pack(
            fill="x",
            padx=10
        )

        self.finished_product_stock_label = ctk.CTkLabel(
            left_panel,
            text="Existencia en depósito seleccionado: —"
        )
        self.finished_product_stock_label.pack(
            anchor="w",
            padx=10,
            pady=(4, 0)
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
        self.orders_box.tag_config(
            "selected_order",
            background="#1f538d",
            foreground="#ffffff"
        )

    def load_data(self):

        products = (
            ProductionService
            .get_products()
        )
        warehouses = (
            ProductionService
            .get_active_warehouses()
        )

        self.product_map = {
            f"{p['id']} | {p['nombre']}": p["id"]
            for p in products
        }

        self.product_menu.configure(
            values=list(
                self.product_map.keys()
            ),
            command=lambda _: self.refresh_product_data()
        )

        previous_raw_warehouse = (
            self.raw_material_warehouse_menu.get()
        )
        previous_finished_warehouse = (
            self.finished_product_warehouse_menu.get()
        )
        self.warehouse_map = {
            (
                f"{warehouse['codigo']} - "
                f"{warehouse['nombre']}"
            ): warehouse["id"]
            for warehouse in warehouses
        }
        warehouse_labels = list(
            self.warehouse_map.keys()
        )

        self.raw_material_warehouse_menu.configure(
            values=warehouse_labels or [""]
        )
        self.finished_product_warehouse_menu.configure(
            values=warehouse_labels or [""]
        )

        default_warehouse = next(
            (
                f"{warehouse['codigo']} - "
                f"{warehouse['nombre']}"
                for warehouse in warehouses
                if warehouse["es_principal"]
            ),
            warehouse_labels[0] if warehouse_labels else ""
        )

        self.raw_material_warehouse_menu.set(
            previous_raw_warehouse
            if previous_raw_warehouse in self.warehouse_map
            else default_warehouse
        )
        self.finished_product_warehouse_menu.set(
            previous_finished_warehouse
            if previous_finished_warehouse in self.warehouse_map
            else default_warehouse
        )

        if products:

            self.product_menu.set(
                f"{products[0]['id']} | {products[0]['nombre']}"
            )
            self.refresh_orders()

            self.refresh_product_data()
        else:
            self.finished_product_stock_label.configure(
                text="Existencia en depósito seleccionado: —"
            )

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
            try:
                planned_quantity = float(
                    self.quantity.get().replace(",", ".")
                )
            except ValueError:
                planned_quantity = 0.0

            for row in rows:
                available = 0.0
                warehouse_id = self.warehouse_map.get(
                    self.raw_material_warehouse_menu.get()
                )
                if warehouse_id:
                    available = WarehouseService.get_stock(
                        warehouse_id,
                        WarehouseService.ENTITY_RAW_MATERIAL,
                        row["materia_prima_id"]
                    )

                self.bom_box.insert(
                    "end",
                    (
                        f"{row['materia_prima']} | "
                        f"{format_qty(row['cantidad'])} "
                        f"{row['unidad']} | "
                        f"Merma {format_qty(row['merma'])} | "
                        f"Disponible: {format_qty(available)} "
                        f"{row['unidad']} | "
                        f"Requerido: "
                        f"{format_qty(row['cantidad'] * planned_quantity)} "
                        f"{row['unidad']}\n"
                    )
                )

        self.bom_box.configure(
            state="disabled"
        )

    def refresh_product_data(self):
        self.refresh_bom()
        self.refresh_finished_product_stock()

    def refresh_finished_product_stock(self):
        product_id = self.product_map.get(
            self.product_menu.get()
        )
        warehouse_id = self.warehouse_map.get(
            self.finished_product_warehouse_menu.get()
        )

        if not product_id or not warehouse_id:
            self.finished_product_stock_label.configure(
                text="Existencia en depósito seleccionado: —"
            )
            return

        stock = WarehouseService.get_stock(
            warehouse_id,
            WarehouseService.ENTITY_FINISHED_PRODUCT,
            product_id
        )
        self.finished_product_stock_label.configure(
            text=(
                "Existencia en depósito seleccionado: "
                f"{format_qty(stock)}"
            )
        )

    def create_order(self):
        
        if not self.can_manage_production():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para producir."
            )

            return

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
                self.user,
                product_id,
                quantity,
                self.user["usuario"],
                self.notes.get(
                    "1.0",
                    "end"
                ).strip()
            )
        )

        self.refresh_orders()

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
        self.selected_order = None

        self.quantity.configure(
            state="normal"
        )

        self.product_menu.configure(
            state="normal"
        )        

    def execute_production(self):
        
        if not self.can_manage_production():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para producir."
            )

            return

        if self.selected_order:

            order = ProductionService.get_order(
                self.selected_order
            )

            if not order:

                messagebox.showwarning(
                    "Producción",
                    "La orden ya no existe."
                )

                return

            product_id = order[
                "producto_terminado_id"
            ]

            quantity = float(
                order["cantidad"]
            )

        else:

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

        raw_material_warehouse_id = (
            self.warehouse_map.get(
                self.raw_material_warehouse_menu.get()
            )
        )
        finished_product_warehouse_id = (
            self.warehouse_map.get(
                self.finished_product_warehouse_menu.get()
            )
        )

        try:

            result = ProductionService.execute_order(
                user=self.user,
                product_id=product_id,
                quantity=quantity,
                raw_material_warehouse_id=(
                    raw_material_warehouse_id
                ),
                finished_product_warehouse_id=(
                    finished_product_warehouse_id
                )
            )

            app = self.winfo_toplevel()

            if hasattr(
                app,
                "views"
            ):

                products_view = (
                    app.views.get(
                        "productos_terminados"
                    )
                )

                if (
                    products_view
                    and hasattr(
                        products_view,
                        "refresh"
                    )
                ):
                    products_view.refresh()

                raw_materials_view = (
                    app.views.get("materias_primas")
                )
                if (
                    raw_materials_view
                    and hasattr(raw_materials_view, "refresh")
                ):
                    raw_materials_view.refresh()

                commercial_products_view = (
                    app.views.get("productos")
                )
                if (
                    commercial_products_view
                    and hasattr(
                        commercial_products_view,
                        "refresh"
                    )
                ):
                    commercial_products_view.refresh()

                lots_view = (
                    app.views.get(
                        "lotes"
                    )
                )

                if (
                    lots_view
                    and hasattr(
                        lots_view,
                        "refresh"
                    )
                ):
                    lots_view.refresh()
                    
            if self.selected_order:

                ProductionRepository.complete_order(
                    self.selected_order
                )

                self.selected_order = None

                self.quantity.configure(
                    state="normal"
                )

                self.product_menu.configure(
                    state="normal"
                )

                self.refresh_orders()
                
            messagebox.showinfo(
                "Producción",
                (
                    "Producción completada.\n\n"
                    f"Lote: {result['lot_code']}\n"
                    f"Consumo desde: "
                    f"{result['raw_material_warehouse']}\n"
                    f"Ingreso en: "
                    f"{result['finished_product_warehouse']}"
                )
            )
            self.refresh_bom()
            self.refresh_finished_product_stock()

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

        self.orders_box.tag_remove(
            "selected_order",
            "1.0",
            "end"
        )
        self.selected_order = None

        parts = [
            p.strip()
            for p in line.split("|")
        ]

        if len(parts) < 4:
            return

        try:

            order_id = int(
                parts[0]
                .replace("OP", "")
                .strip()
            )

            quantity = float(
                parts[2]
                .replace(",", ".")
            )

            status = parts[3]

        except Exception:
            return

        if status == "Completada":

            self.selected_order = None

            messagebox.showwarning(
                "Producción",
                "La orden ya fue completada."
            )

            return

        line_no = int(float(idx))
        self.orders_box.tag_add(
            "selected_order",
            f"{line_no}.0",
            f"{line_no}.end"
        )
        self.selected_order = order_id

        self.quantity.delete(
            0,
            "end"
        )

        self.quantity.insert(
            0,
            str(quantity)
        )
        self.quantity.configure(
            state="disabled"
        )

        self.product_menu.configure(
            state="disabled"
        )

    def refresh_orders(self):

        rows = ProductionService.get_orders()

        self.orders_box.configure(
            state="normal"
        )

        self.orders_box.delete(
            "1.0",
            "end"
        )

        for row in rows:

            self.orders_box.insert(
                "end",
                (
                    f"OP {row['id']} | "
                    f"{row['producto']} | "
                    f"{format_qty(row['cantidad'])} | "
                    f"{row['estado']}\n"
                )
            )

        self.orders_box.configure(
            state="disabled"
        )
        
    def refresh(self):

        current_product = (
            self.product_menu.get()
        )

        self.load_data()

        if (
            current_product
            and
            current_product
            in self.product_map
        ):
            self.product_menu.set(
                current_product
            )

        self.refresh_product_data()