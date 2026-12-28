import customtkinter as ctk

from tkinter import messagebox

from app.services.finished_product_service import (
    FinishedProductService
)
from app.services.product_service import ProductService

from app.services.audit_service import AuditService
from app.utils.formatters import format_qty


class FinishedProductsView(ctk.CTkFrame):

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

        self.selected_id = None
        self.commercial_product_map = {}

        self.stock_change_pending = False

        self.pending_stock_action = None

        ctk.CTkLabel(
            self,
            text="Productos Terminados",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        self.build_ui()

        self.refresh_list()

    def build_ui(self):

        frame = ctk.CTkFrame(self)

        frame.pack(
            fill="both",
            expand=True
        )

        frame.grid_columnconfigure(
            (0, 1),
            weight=1
        )

        frame.grid_rowconfigure(
            1,
            weight=1
        )

        self.search = ctk.CTkEntry(
            frame,
            placeholder_text="Buscar producto..."
        )

        self.search.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=12,
            pady=12
        )

        self.search.bind(
            "<KeyRelease>",
            lambda e: self.refresh_list()
        )

        self.products_box = ctk.CTkTextbox(
            frame
        )

        self.products_box.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(12, 6),
            pady=(0, 12)
        )

        self.products_box.bind(
            "<Button-1>",
            self.select_product
        )
        self.products_box.tag_config(
            "selected",
            background="#3b4a5a"
        )

        form = ctk.CTkScrollableFrame(
            frame
        )

        form.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=(6, 12),
            pady=(0, 12)
        )

        self.code = self.create_entry(
            form,
            "Código"
        )

        self.name = self.create_entry(
            form,
            "Nombre"
        )

        self.category = self.create_entry(
            form,
            "Categoría"
        )

        self.unit = self.create_entry(
            form,
            "Unidad"
        )

        self.production_cost = self.create_entry(
            form,
            "Costo Producción"
        )

        self.sale_price = self.create_entry(
            form,
            "Precio Venta"
        )

        self.minimum_stock = self.create_entry(
            form,
            "Stock mínimo"
        )

        ctk.CTkLabel(
            form,
            text="Producto Comercial asociado"
        ).pack(
            anchor="w",
            pady=(10, 2)
        )

        self.commercial_product_menu = ctk.CTkOptionMenu(
            form,
            values=["Sin asociar"]
        )
        self.commercial_product_menu.pack(
            fill="x"
        )

        self.refresh_commercial_product_options()

        ctk.CTkLabel(
            form,
            text="Notas"
        ).pack(
            anchor="w",
            pady=(10, 2)
        )

        self.notes = ctk.CTkTextbox(
            form,
            height=100
        )

        self.notes.pack(
            fill="x"
        )

        buttons = ctk.CTkFrame(
            form,
            fg_color="transparent"
        )

        buttons.pack(
            fill="x",
            pady=12
        )

        ctk.CTkButton(
            buttons,
            text="Limpiar campos",
            command=self.clear_form
        ).pack(
            side="left",
            padx=(0, 6)
        )

        self.save_button = ctk.CTkButton(
            buttons,
            text="Guardar",
            command=self.save
        )
        self._save_button_default_color = (
            self.save_button.cget("fg_color")
        )

        self.save_button.pack(
            side="left"
        )
        
        stock_frame = ctk.CTkFrame(
            form
        )

        stock_frame.pack(
            fill="x",
            pady=(20, 8)
        )

        ctk.CTkLabel(
            stock_frame,
            text="OPERACIONES DE STOCK",
            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=10,
            pady=(8, 4)
        )

        self.stock_info = ctk.CTkLabel(
            stock_frame,
            text="Sin seleccionar",
            font=ctk.CTkFont(
                size=14,
                weight="bold"
            )
        )

        self.stock_info.pack(
            anchor="w",
            padx=10,
            pady=(0, 10)
        )

        self.adjust_quantity = ctk.CTkEntry(
            stock_frame,
            placeholder_text="Cantidad"
        )

        self.adjust_quantity.pack(
            fill="x",
            padx=10,
            pady=(0, 6)
        )

        self.adjust_reason = ctk.CTkEntry(
            stock_frame,
            placeholder_text="Motivo"
        )

        self.adjust_reason.pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        stock_buttons = ctk.CTkFrame(
            stock_frame,
            fg_color="transparent"
        )

        stock_buttons.pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        stock_buttons.grid_columnconfigure(
            0,
            weight=1
        )

        stock_buttons.grid_columnconfigure(
            1,
            weight=1
        )

        stock_buttons.grid_columnconfigure(
            2,
            weight=1
        )

        ctk.CTkButton(
            stock_buttons,
            text="Entrada",
            command=self.stock_entry
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 4)
        )

        ctk.CTkButton(
            stock_buttons,
            text="Salida",
            command=self.stock_exit
        ).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=4
        )

        ctk.CTkButton(
            stock_buttons,
            text="Ajuste Exacto",
            command=self.stock_set
        ).grid(
            row=0,
            column=2,
            sticky="ew",
            padx=(4, 0)
        )

    def create_entry(
        self,
        parent,
        label
    ):

        ctk.CTkLabel(
            parent,
            text=label
        ).pack(
            anchor="w",
            pady=(8, 2)
        )

        entry = ctk.CTkEntry(
            parent
        )

        entry.pack(
            fill="x"
        )

        return entry

    def refresh_list(self):

        query = (
            self.search.get()
            .strip()
            .lower()
        )

        rows = (
            FinishedProductService
            .get_all()
        )

        self.products_box.configure(
            state="normal"
        )

        self.products_box.delete(
            "1.0",
            "end"
        )

        for row in rows:

            if query and query not in (
                row["nombre"] or ""
            ).lower():
                continue

            line_start = self.products_box.index("end-1c")
            self.products_box.insert(
                "end",
                (
                    f"ID {row['id']} | "
                    f"{row['nombre']} | "
                    f"Stock {format_qty(row['stock'])}\n"
                )
            )
            if row["id"] == self.selected_id:
                line_end = self.products_box.index("end-1c")
                self.products_box.tag_add(
                    "selected",
                    line_start,
                    line_end
                )

        self.products_box.configure(
            state="disabled"
        )

    def refresh_commercial_product_options(
        self,
        finished_product=None
    ):
        products = ProductService.get_all()
        links = {
            row["producto_comercial_id"]: row["id"]
            for row in FinishedProductService.get_all()
            if row.get("producto_comercial_id")
        }
        current_id = (
            finished_product.get("producto_comercial_id")
            if finished_product
            else None
        )

        self.commercial_product_map = {}
        labels = ["Sin asociar"]
        for product in products:
            linked_finished_id = links.get(product["id"])
            if (
                linked_finished_id
                and linked_finished_id != self.selected_id
            ):
                continue
            label = f"{product['id']} | {product['nombre']}"
            self.commercial_product_map[label] = product["id"]
            labels.append(label)

        if current_id and current_id not in self.commercial_product_map.values():
            product = ProductService.get_by_id(current_id)
            if product:
                label = f"{product['id']} | {product['nombre']}"
                self.commercial_product_map[label] = product["id"]
                labels.append(label)

        self.commercial_product_menu.configure(
            values=labels
        )
        selected_label = next(
            (
                label
                for label, product_id
                in self.commercial_product_map.items()
                if product_id == current_id
            ),
            "Sin asociar"
        )
        self.commercial_product_menu.set(selected_label)
        self.commercial_product_menu.configure(
            state="disabled" if current_id else "normal"
        )

    def select_product(
        self,
        event
    ):

        idx = self.products_box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.products_box.get(
            idx,
            f"{idx} lineend"
        )

        if not line.startswith("ID "):
            return

        self.products_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        try:

            product_id = int(
                line.split("|")[0]
                .replace("ID", "")
                .strip()
            )

        except Exception:
            return

        product = (
            FinishedProductService
            .get_by_id(product_id)
        )

        if not product:
            return

        self.selected_id = product_id
        self.refresh_commercial_product_options(product)
        line_no = int(float(idx))
        self.products_box.tag_add(
            "selected",
            f"{line_no}.0",
            f"{line_no}.end"
        )

        self.code.delete(0, "end")
        self.code.insert(
            0,
            product["codigo"] or ""
        )

        self.name.delete(0, "end")
        self.name.insert(
            0,
            product["nombre"]
        )

        self.category.delete(0, "end")
        self.category.insert(
            0,
            product["categoria"] or ""
        )

        self.unit.delete(0, "end")
        self.unit.insert(
            0,
            product["unidad"]
        )

        self.production_cost.delete(
            0,
            "end"
        )
        self.production_cost.insert(
            0,
            str(
                product["costo_produccion"]
            )
        )

        self.sale_price.delete(
            0,
            "end"
        )
        self.sale_price.insert(
            0,
            str(
                product["precio_venta"]
            )
        )

        self.minimum_stock.delete(
            0,
            "end"
        )

        self.minimum_stock.insert(
            0,
            str(
                product["stock_minimo"]
            )
        )

        self.notes.delete(
            "1.0",
            "end"
        )

        self.notes.insert(
            "1.0",
            product["notas"] or ""
        )
        
        self.stock_info.configure(
            text=(
                f"Stock actual: "
                f"{format_qty(product['stock'])} "
                f"{product['unidad']}"
            )
        )

    def save(self):
        if (
            self.stock_change_pending
            and self.pending_stock_action
            and self.selected_id
        ):

            action, quantity, reason = (
                self.pending_stock_action
            )

            product = (
                FinishedProductService
                .get_by_id(
                    self.selected_id
                )
            )

            current_stock = float(
                product["stock"]
            )

            if action == "ENTRY":

                new_stock = (
                    current_stock
                    + quantity
                )

            elif action == "EXIT":

                new_stock = (
                    current_stock
                    - quantity
                )

            else:

                new_stock = quantity

            FinishedProductService.adjust_stock(
                self.selected_id,
                new_stock,
                user=self.user["usuario"],
                observation=reason
            )

            self.stock_change_pending = False

            self.pending_stock_action = None

            self.save_button.configure(
                fg_color=self._save_button_default_color
            )

            self.refresh_after_stock()
        if not self.name.get().strip():

            messagebox.showwarning(
                "Nombre",
                "Ingresá el nombre."
            )

            return

        data = {
            "codigo":
                self.code.get().strip()
                or None,

            "nombre":
                self.name.get().strip(),

            "categoria":
                self.category.get().strip(),

            "unidad":
                self.unit.get().strip()
                or "unidad",

            "costo_produccion":
                float(
                    self.production_cost.get()
                    or 0
                ),

            "precio_venta":
                float(
                    self.sale_price.get()
                    or 0
                ),

            "stock_minimo":
                float(
                    self.minimum_stock.get()
                    or 0
                ),

            "notas":
                self.notes.get(
                    "1.0",
                    "end"
                ).strip()
        }

        selected_commercial_id = (
            self.commercial_product_map.get(
                self.commercial_product_menu.get()
            )
        )

        if self.selected_id:
            existing = FinishedProductService.get_by_id(
                self.selected_id
            )
            if (
                existing["producto_comercial_id"]
                and selected_commercial_id
                != existing["producto_comercial_id"]
            ):
                messagebox.showwarning(
                    "Producto Comercial",
                    "La asociación existente no se puede cambiar "
                    "desde aquí. Primero conciliá las existencias "
                    "y solicitá la reasignación."
                )
                return

            FinishedProductService.update(
                self.selected_id,
                data
            )

            AuditService.log(
                self.user,
                "MODIFICAR_PRODUCTO_TERMINADO",
                "Productos Terminados",
                data["nombre"]
            )
            if (
                not existing["producto_comercial_id"]
                and selected_commercial_id
            ):
                try:
                    FinishedProductService.link_commercial_product(
                        self.selected_id,
                        selected_commercial_id,
                        user=self.user
                    )
                except ValueError as error:
                    messagebox.showwarning(
                        "Asociación de inventario",
                        str(error)
                    )
                    return

        else:

            finished_product_id = FinishedProductService.create(
                data
            )
            self.selected_id = finished_product_id

            if selected_commercial_id:
                try:
                    FinishedProductService.link_commercial_product(
                        finished_product_id,
                        selected_commercial_id,
                        user=self.user["usuario"]
                    )
                except ValueError as error:
                    self.refresh_list()
                    messagebox.showwarning(
                        "Asociación de inventario",
                        (
                            "El Producto Terminado se guardó, pero "
                            "la asociación quedó pendiente: "
                            f"{error}"
                        )
                    )
                    return

            AuditService.log(
                self.user,
                "CREAR_PRODUCTO_TERMINADO",
                "Productos Terminados",
                data["nombre"]
            )

        self.clear_form()

        self.refresh_list()

        app = self.winfo_toplevel()

        if hasattr(
            app,
            "views"
        ):

            bom_view = (
                app.views.get(
                    "bom"
                )
            )

            if (
                bom_view
                and hasattr(
                    bom_view,
                    "refresh"
                )
            ):
                bom_view.refresh()

            production_view = (
                app.views.get(
                    "produccion"
                )
            )

            if (
                production_view
                and hasattr(
                    production_view,
                    "refresh"
                )
            ):
                production_view.refresh()

        messagebox.showinfo(
            "Productos Terminados",
            "Registro guardado."
        )

    def clear_form(self):

        if self.stock_change_pending:
            messagebox.showwarning(
                "Stock pendiente",
                (
                    "Primero presioná Guardar para aplicar "
                    "la operación de stock pendiente."
                )
            )
            return

        self.selected_id = None
        self.products_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )
        self.save_button.configure(
            fg_color=self._save_button_default_color
        )

        for entry in (
            self.code,
            self.name,
            self.category,
            self.unit,
            self.production_cost,
            self.sale_price,
            self.minimum_stock
        ):
            entry.delete(
                0,
                "end"
            )

        self.notes.delete(
            "1.0",
            "end"
        )
        self.commercial_product_menu.configure(
            state="normal"
        )
        self.commercial_product_menu.set("Sin asociar")
        self.refresh_commercial_product_options()
        
    def get_stock_data(self):

        if not self.selected_id:

            messagebox.showwarning(
                "Producto",
                "Seleccioná un producto."
            )

            return None

        try:

            quantity = float(
                self.adjust_quantity.get()
                .replace(",", ".")
            )

        except Exception:

            messagebox.showwarning(
                "Cantidad",
                "Ingresá una cantidad válida."
            )

            return None

        reason = (
            self.adjust_reason.get()
            .strip()
        )

        if not reason:

            messagebox.showwarning(
                "Motivo",
                "Ingresá un motivo."
            )

            return None

        product = (
            FinishedProductService
            .get_by_id(
                self.selected_id
            )
        )

        return (
            product,
            quantity,
            reason
        )
        
    def stock_entry(self):

        data = self.get_stock_data()

        if not data:
            return

        product, quantity, reason = data

        self.pending_stock_action = (
            "ENTRY",
            quantity,
            reason
        )

        self.mark_stock_pending()
        
    def stock_exit(self):

        data = self.get_stock_data()

        if not data:
            return

        product, quantity, reason = data

        current_stock = float(
            product["stock"]
        )

        new_stock = (
            current_stock - quantity
        )

        if new_stock < 0:

            messagebox.showwarning(
                "Stock",
                "Stock insuficiente."
            )

            return

        self.pending_stock_action = (
            "EXIT",
            quantity,
            reason
        )

        self.mark_stock_pending()
            
    def stock_set(self):

        data = self.get_stock_data()

        if not data:
            return

        product, quantity, reason = data

        self.pending_stock_action = (
            "SET",
            quantity,
            reason
        )

        self.mark_stock_pending()
        
    def refresh_after_stock(self):

        product = (
            FinishedProductService
            .get_by_id(
                self.selected_id
            )
        )

        if product:

            self.stock_info.configure(
                text=(
                    f"Stock actual: "
                    f"{format_qty(product['stock'])} "
                    f"{product['unidad']}"
                )
            )

        self.adjust_quantity.delete(
            0,
            "end"
        )

        self.adjust_reason.delete(
            0,
            "end"
        )
            
    def mark_stock_pending(self):

        self.stock_change_pending = True

        messagebox.showinfo(
            "Stock pendiente",
            (
                "La operación fue preparada.\n\n"
                "Presioná GUARDAR para aplicar "
                "el movimiento."
            )
        )

        self.start_save_blink()
            
    def start_save_blink(self):

        self._blink_state = False

        self.blink_save_button()
            
    def blink_save_button(self):

        if not self.stock_change_pending:
            return

        self._blink_state = (
            not self._blink_state
        )

        self.save_button.configure(
            fg_color=(
                "#F59E0B"
                if self._blink_state
                else "#3B82F6"
            )
        )

        self.after(
            500,
            self.blink_save_button
        )

    def refresh(self):

        self.refresh_list()

        if (
            self.selected_id
            is None
        ):
            return

        product = (
            FinishedProductService
            .get_by_id(
                self.selected_id
            )
        )

        if not product:
            return

        self.stock_info.configure(
            text=(
                f"Stock actual: "
                f"{format_qty(product['stock'])} "
                f"{product['unidad']}"
            )
        )