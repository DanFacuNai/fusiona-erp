import customtkinter as ctk
from tkinter import messagebox
from app.database import get_connection
from app.services.purchase_service import PurchaseService
from app.utils.formatters import format_money


class SearchSelector:
    def __init__(self, master, values=None, placeholder="", height=120, on_select=None):
        self.values = list(values or [])
        self.on_select = on_select
        self.matches = []
        self.selected_index = -1
        self.frame = ctk.CTkFrame(master, fg_color="transparent")
        self.entry = ctk.CTkEntry(self.frame, placeholder_text=placeholder)
        self.entry.pack(fill="x")
        self.listbox = ctk.CTkTextbox(self.frame, height=height)
        self.listbox.pack(fill="x", pady=(6, 0))
        self.listbox.configure(state="disabled")
        self.listbox.tag_config("selected", background="#3b4a5a", foreground="white")
        self.entry.bind("<KeyRelease>", self._on_key_release)
        self.entry.bind("<Down>", self._move_down)
        self.entry.bind("<Up>", self._move_up)
        self.entry.bind("<Return>", self._accept_selected)
        self.listbox.bind("<KeyPress>", lambda event: "break")
        self.listbox.bind("<Button-1>", self._on_click)
        self.hide()

    def _on_key_release(self, event=None):
        query = self.entry.get().strip().lower()
        if not query:
            self.matches = []
            self.selected_index = -1
            self.hide()
            return
        self.matches = [
            value
            for value in self.values
            if query in value.lower()
        ]

        if self.matches:
            self.selected_index = 0
            self.show(self.matches[:20])
        else:
            self.matches = []
            self.selected_index = -1
            self.hide()

    def _on_click(self, event=None):
        idx = self.listbox.index(f"@{event.x},{event.y} linestart")
        try:
            line_no = int(float(idx))
        except ValueError:
            return

        if 1 <= line_no <= len(self.matches):
            self.selected_index = line_no - 1
            self._accept_selected()

    def _move_down(self, event=None):
        if not self.matches:
            return "break"
        self.selected_index = min(self.selected_index + 1, len(self.matches) - 1)
        self._refresh_highlight()
        return "break"

    def _move_up(self, event=None):
        if not self.matches:
            return "break"
        self.selected_index = max(self.selected_index - 1, 0)
        self._refresh_highlight()
        return "break"

    def _accept_selected(self, event=None):
        if not self.matches:
            return "break"
        if self.selected_index < 0:
            self.selected_index = 0
        selected = self.matches[self.selected_index]
        self.set(selected)
        self.hide()
        if self.on_select:
            self.on_select(selected)
        return "break"

    def _refresh_highlight(self):
        if not self.matches:
            return
        self.listbox.tag_remove("selected", "1.0", "end")
        index = self.selected_index + 1
        if 1 <= index <= len(self.matches):
            self.listbox.tag_add("selected", f"{index}.0", f"{index}.end")

    def show(self, matches):
        self.listbox.configure(state="normal")
        self.listbox.delete("1.0", "end")
        self.listbox.tag_remove("selected", "1.0", "end")
        for value in matches:
            self.listbox.insert("end", f"{value}\n")
        self._refresh_highlight()
        self.listbox.pack(fill="x", pady=(6, 0))

    def hide(self):
        self.listbox.configure(state="normal")
        self.listbox.delete("1.0", "end")
        self.listbox.tag_remove("selected", "1.0", "end")
        self.listbox.pack_forget()

    def get(self):
        return self.entry.get().strip()

    def set(self, value):
        self.entry.delete(0, "end")

        if value:
            self.entry.insert(0, value)
        else:
            placeholder = self.entry.cget("placeholder_text")

            self.entry.configure(
                placeholder_text=""
            )

            self.entry.configure(
                placeholder_text=placeholder
            )

    def configure(self, values=None, placeholder_text=None, height=None, state=None):
        if values is not None:
            self.values = list(values)
        if placeholder_text is not None:
            self.entry.configure(placeholder_text=placeholder_text)
        if height is not None:
            self.listbox.configure(height=height)
        if state is not None:
            self.entry.configure(state=state)

    def grid(self, *args, **kwargs):
        self.frame.grid(*args, **kwargs)

    def pack(self, *args, **kwargs):
        self.frame.pack(*args, **kwargs)


class PurchasesView(ctk.CTkFrame):
    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self.selected_order_id = None
        self.selected_line_index = None
        self.order_lines = []
        self.provider_map = {}
        self.providers = []
        self.products = []
        self.product_map = {}
        self.state_values = [
            "Borrador",
            "Pendiente",
            "Parcialmente recibida",
            "Completada",
            "Cancelada",
        ]

        self.build_ui()
        self.refresh_provider_list()
        self.refresh_product_list()
        self.refresh_orders()
        
    def can_manage_purchases(self):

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
                "puede_administrar_compras",
                0
            )

        )

    def build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            header,
            text="Compras",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(side="left")

        nav = ctk.CTkFrame(header, fg_color="transparent")
        nav.pack(side="right", padx=14, pady=4)
        for label, name in [
            ("Órdenes", "ordenes"),
            ("Historial", "historial"),
            ("Precios", "precios"),
        ]:
            btn = ctk.CTkButton(
                nav,
                text=label,
                width=140,
                corner_radius=12,
                command=lambda n=name: self.show_area(n)
            )
            btn.pack(side="left", padx=4, pady=4)

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.areas = {
            "ordenes": self.build_orders_area(),
            "historial": self.build_history_area(),
            "precios": self.build_prices_area(),
        }
        for area in self.areas.values():
            area.grid(row=0, column=0, sticky="nsew")

        self.show_area("ordenes")

    def show_area(self, name):
        area = self.areas.get(name)
        if not area:
            return
        if name == "ordenes":
            self.refresh_orders()
        elif name == "historial":
            self.refresh_history()
        elif name == "precios":
            self.refresh_prices()
        area.tkraise()

    def build_orders_area(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_columnconfigure(1, weight=2)

        left = ctk.CTkFrame(frame, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=0)
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=0)
        left.grid_rowconfigure(1, weight=0)
        left.grid_rowconfigure(2, weight=1)
        left.grid_rowconfigure(3, weight=0)

        ctk.CTkLabel(left, text="Órdenes existentes", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(14, 10)
        )

        self.order_filter = ctk.CTkEntry(left, placeholder_text="Buscar por número, proveedor o estado")
        self.order_filter.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.order_filter.bind("<KeyRelease>", lambda e: self.refresh_orders())

        self.order_box = ctk.CTkTextbox(left)
        self.order_box.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.provider_summary = ctk.CTkTextbox(
            left,
            height=180
        )

        self.provider_summary.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=14,
            pady=(0, 14)
        )

        self.provider_summary.configure(
            state="disabled"
        )
        self.order_box.bind("<Button-1>", self.select_order)
        self.order_box.tag_config("selected", background="#3b4a5a")

        right = ctk.CTkScrollableFrame(frame, corner_radius=16)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(8, weight=0)
        right.grid_rowconfigure(11, weight=1)
        right.grid_rowconfigure(12, weight=0)

        ctk.CTkLabel(right, text="Orden de compra", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(14, 10)
        )

        ctk.CTkLabel(
            right,
            text="Depósito receptor"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            padx=14,
            pady=(4, 2)
        )

        self.warehouse_menu = ctk.CTkOptionMenu(
            right,
            values=[""]
        )

        self.warehouse_menu.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=14
        )

        ctk.CTkLabel(
            right,
            text="Proveedor"
        ).grid(
            row=3,
            column=0,
            sticky="w",
            padx=14,
            pady=(10, 2)
        )

        self.provider_menu = SearchSelector(
            right,
            values=[],
            placeholder="Buscar proveedor...",
            height=120
        )

        self.provider_menu.grid(
            row=4,
            column=0,
            sticky="ew",
            padx=14
        )

        ctk.CTkLabel(
            right,
            text="Estado"
        ).grid(
            row=5,
            column=0,
            sticky="w",
            padx=14,
            pady=(10, 2)
        )

        self.state_menu = ctk.CTkOptionMenu(
            right,
            values=self.state_values
        )

        self.state_menu.grid(
            row=6,
            column=0,
            sticky="ew",
            padx=14
        )

        self.state_menu.set(
            "Borrador"
        )
        self.state_menu.set("Borrador")

        ctk.CTkLabel(right, text="Observaciones").grid(row=7, column=0, sticky="w", padx=14, pady=(12, 2))
        self.order_notes = ctk.CTkTextbox(right, height=100)
        self.order_notes.grid(row=8, column=0, sticky="ew", padx=14)

        line_frame = ctk.CTkFrame(right, fg_color="transparent")
        line_frame.grid(
            row=9,
            column=0,
            sticky="ew",
            padx=14,
            pady=(14, 0)
        )
        line_frame.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)

        ctk.CTkLabel(line_frame, text="Producto").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.product_menu = SearchSelector(line_frame, values=[], placeholder="Buscar producto...", height=120)
        self.product_menu.grid(row=1, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkLabel(line_frame, text="Cantidad").grid(row=0, column=1, sticky="w", pady=(0, 4))
        self.line_qty = ctk.CTkEntry(line_frame, placeholder_text="0")
        self.line_qty.grid(row=1, column=1, sticky="ew", padx=(0, 6))

        ctk.CTkLabel(line_frame, text="Precio unitario").grid(row=0, column=2, sticky="w", pady=(0, 4))
        self.line_price = ctk.CTkEntry(line_frame, placeholder_text="0,00")
        self.line_price.grid(row=1, column=2, sticky="ew", padx=(0, 6))

        ctk.CTkLabel(line_frame, text="Impuestos").grid(row=0, column=3, sticky="w", pady=(0, 4))
        self.line_taxes = ctk.CTkEntry(line_frame, placeholder_text="0,00")
        self.line_taxes.grid(row=1, column=3, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            line_frame,
            text="Agregar",
            width=140,
            command=self.add_order_line
        ).grid(
            row=1, column=4, sticky="ew"
        )
        ctk.CTkButton(
          line_frame,
            text="Modificar",
            width=140,
            command=self.update_selected_line
        ).grid(
            row=1,
            column=5,
            sticky="ew",
            padx=(6, 0)
        )
        ctk.CTkButton(
            line_frame,
            text="Eliminar",
            width=140,
            fg_color="#B91C1C",
            hover_color="#991B1B",
            command=self.remove_selected_line
        ).grid(
            row=1,
            column=6,
            sticky="ew",
            padx=(6, 0)
        )

        ctk.CTkLabel(
            right,
            text="Líneas de la orden"
        ).grid(
            row=10, column=0, sticky="w", padx=14, pady=(12, 4))
        self.lines_box = ctk.CTkTextbox(right, height=180)
        self.lines_box.grid(row=11, column=0, sticky="nsew", padx=14)
        self.lines_box.bind("<Button-1>", self.select_line_item)

        actions = ctk.CTkFrame(right, fg_color="transparent")
        actions.grid(row=12, column=0, sticky="ew", padx=14, pady=(12, 14))
        actions.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkButton(actions, text="Nuevo", command=self.clear_order).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(actions, text="Guardar", command=self.save_order).grid(row=0, column=1, sticky="ew", padx=6)
        ctk.CTkButton(actions, text="Cancelar orden", command=self.cancel_order).grid(row=0, column=2, sticky="ew", padx=6)
        ctk.CTkButton(actions, text="Recepcionar", command=self.open_reception_window).grid(row=0, column=3, sticky="ew", padx=(6, 0))

        self.total_label = ctk.CTkLabel(right, text="Total: $ 0,00", font=ctk.CTkFont(size=24, weight="bold"))
        self.total_label.grid(
            row=13,
            column=0,
            sticky="e",
            padx=14,
            pady=(8, 14)
        )

        return frame

    def build_history_area(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")
        frame.grid_rowconfigure(3, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="Historial de compras", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(14, 10)
        )

        filters = ctk.CTkFrame(frame, fg_color="transparent")
        filters.grid(row=1, column=0, sticky="ew", padx=14)
        filters.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.history_from = ctk.CTkEntry(filters, placeholder_text="Fecha desde (YYYY-MM-DD)")
        self.history_from.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.history_to = ctk.CTkEntry(filters, placeholder_text="Fecha hasta (YYYY-MM-DD)")
        self.history_to.grid(row=0, column=1, sticky="ew", padx=6)
        self.history_provider = ctk.CTkEntry(filters, placeholder_text="Proveedor")
        self.history_provider.grid(row=0, column=2, sticky="ew", padx=6)
        self.history_state = ctk.CTkOptionMenu(filters, values=["Todos"] + self.state_values)
        self.history_state.grid(row=0, column=3, sticky="ew", padx=(6, 0))
        self.history_state.set("Todos")

        self.history_search = ctk.CTkEntry(frame, placeholder_text="Buscar producto, usuario o número")
        self.history_search.grid(row=2, column=0, sticky="ew", padx=14, pady=(10, 10))
        self.history_search.bind("<KeyRelease>", lambda e: self.refresh_history())

        self.history_box = ctk.CTkTextbox(frame)
        self.history_box.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 10))
        self.history_box.bind("<Button-1>", self.select_history_line)

        self.history_detail = ctk.CTkTextbox(frame, height=160)
        self.history_detail.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 14))
        self.history_detail.configure(state="disabled")

        return frame

    def build_prices_area(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")
        frame.grid_rowconfigure(3, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="Comparación de precios", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(14, 10)
        )

        controls = ctk.CTkFrame(frame, fg_color="transparent")
        controls.grid(row=1, column=0, sticky="ew", padx=14)
        controls.grid_columnconfigure((0, 1), weight=1)

        self.price_product = SearchSelector(controls, values=[], placeholder="Buscar producto...", height=120)
        self.price_product.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(controls, text="Actualizar", command=self.refresh_prices).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self.price_summary = ctk.CTkTextbox(frame, height=120)
        self.price_summary.grid(row=2, column=0, sticky="ew", padx=14, pady=(10, 10))
        self.price_summary.configure(state="disabled")

        self.price_history = ctk.CTkTextbox(frame)
        self.price_history.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.price_history.configure(state="disabled")

        return frame

    def refresh_provider_list(self):

        rows = PurchaseService.get_providers()

        self.providers = rows

        self.provider_map = {
            r["nombre"]: r["id"]
            for r in rows
        }

        self.provider_menu.configure(values=[r["nombre"] for r in rows])
        
        warehouses = (
            PurchaseService
            .get_active_warehouses()
        )

        self.warehouse_map = {
            f"{w['id']} | {w['nombre']}":
                w["id"]
            for w in warehouses
        }

        warehouse_values = list(
            self.warehouse_map.keys()
        )

        self.warehouse_menu.configure(
            values=warehouse_values or [""]
        )

        if warehouse_values:
            self.warehouse_menu.set(
                warehouse_values[0]
            )

        self.refresh_provider_summary()

    def refresh_product_list(self):

        rows = PurchaseService.get_products()

        self.products = rows

        self.product_map = {
            r["nombre"]: r["id"]
            for r in rows
        }

        values = [r["nombre"] for r in rows]
        self.product_menu.configure(values=values)

        self.price_product.configure(values=values)

    def refresh_orders(self):
        query = self.order_filter.get().strip()

        rows = PurchaseService.get_orders_filtered(
            query
        )

        self.order_box.configure(state="normal")
        self.order_box.delete("1.0", "end")
        self.order_box.tag_remove("selected", "1.0", "end")
        line_no = 1
        for r in rows:
            self.order_box.insert(
                "end",
                f"ID {r['id']} | Orden N° {r['numero']} | {r['fecha']} | {r['proveedor'] or '-'} | {r['estado']} | {format_money(r['total'])}\n"
            )
            if r["id"] == self.selected_order_id:
                self.order_box.tag_add("selected", f"{line_no}.0", f"{line_no}.end")
            line_no += 1
        self.order_box.configure(state="disabled")

    def select_order(self, event):
        self.order_box.configure(state="normal")
        self.order_box.tag_remove("selected", "1.0", "end")
        idx = self.order_box.index(f"@{event.x},{event.y} linestart")
        line = self.order_box.get(idx, f"{idx} lineend")
        if not line.startswith("ID "):
            self.order_box.configure(state="disabled")
            return
        try:
            self.selected_order_id = int(line.split("|")[0].replace("ID", "").strip())
        except Exception:
            self.selected_order_id = None
            self.order_box.configure(state="disabled")
            return
        line_no = int(float(idx))
        self.order_box.tag_add("selected", f"{line_no}.0", f"{line_no}.end")
        self.order_box.configure(state="disabled")
        self.display_order()

    def display_order(self):
        if not self.selected_order_id:
            self.clear_order()
            return

        data = PurchaseService.get_complete_order(
            self.selected_order_id
        )

        if not data:

            self.clear_order()

            return

        order = data["order"]

        lines = data["lines"]

        provider = data["provider"]
        
        self.current_order_state = (
            order["estado"]
            if order
            else None
        )

        self.provider_menu.set(provider["nombre"] if provider else "")
        self.state_menu.set(order["estado"])
        self.order_notes.delete("1.0", "end")
        self.order_notes.insert("1.0", order["observaciones"] or "")
        self.order_lines = [
            {
                "id": line["id"],
                "producto_id": line["producto_id"],
                "descripcion": line["descripcion"],
                "cantidad": line["cantidad"],
                "precio_unitario": line["precio_unitario"],
                "impuestos": line["impuestos"],
                "subtotal": line["subtotal"],
                "total": line["total"],
                "cantidad_recibida": line["cantidad_recibida"],
            }
            for line in lines
        ]
        self.refresh_line_items()
        self.update_total()
        self.refresh_provider_summary()

    def refresh_line_items(self):
        self.lines_box.configure(state="normal")
        self.lines_box.delete("1.0", "end")
        for i, line in enumerate(self.order_lines, start=1):
            self.lines_box.insert(
                "end",
                f"{i}. {line['descripcion']} | Cant {line['cantidad']:.3f} | Precio {format_money(line['precio_unitario'])} | Imp {format_money(line['impuestos'])} | Total {format_money(line['total'])} | Recibido {line['cantidad_recibida']:.3f}\n"
            )
        self.lines_box.configure(state="disabled")

    def refresh_provider_summary(self):
        provider_name = self.provider_menu.get()
        provider_id = self.provider_map.get(provider_name)
        if not provider_id:
            self.provider_summary.configure(state="normal")
            self.provider_summary.delete("1.0", "end")
            self.provider_summary.insert("end", "Proveedor no seleccionado o inactivo.")
            self.provider_summary.configure(state="disabled")
            return

        summary = PurchaseService.get_provider_summary(
            provider_id
        )

        provider = summary["provider"]
        last_purchase = summary["last_purchase"]
        recent = summary["recent"]

        self.provider_summary.configure(state="normal")
        self.provider_summary.delete("1.0", "end")
        if provider:
            self.provider_summary.insert("end", f"Proveedor: {provider['nombre']}\n")
            self.provider_summary.insert("end", f"Tel: {provider['telefono'] or '-'} | Email: {provider['email'] or '-'}\n")
            self.provider_summary.insert("end", f"CUIT: {provider['dni_cuit'] or '-'} | Dirección: {provider['direccion'] or '-'}\n")
            self.provider_summary.insert("end", f"Última compra: {last_purchase['fecha']} N° {last_purchase['numero']} | Total {format_money(last_purchase['total'])}\n\n" if last_purchase else "Última compra: sin datos\n\n")
            self.provider_summary.insert("end", "Historial reciente de compras:\n")
            for r in recent:
                self.provider_summary.insert("end", f"- Orden {r['numero']} | {r['fecha']} | {r['descripcion']} | Cant {r['cantidad']:.3f} | {format_money(r['total'])}\n")
        else:
            self.provider_summary.insert("end", "Proveedor no encontrado.")
        self.provider_summary.configure(state="disabled")

    def update_total(self):
        total = sum(line["total"] for line in self.order_lines)
        self.total_label.configure(text=f"Total: {format_money(total)}")

    def num(self, entry):
        try:
            return float(entry.get().replace(",", "."))
        except Exception:
            return 0.0

    def add_order_line(self):
        
        if getattr(
            self,
            "current_order_state",
            ""
        ) in (
            "Parcialmente recibida",
            "Completada"
        ):

            messagebox.showwarning(
                "No permitido",
                "No se puede modificar una orden recepcionada."
            )

            return
        
        product_name = self.product_menu.get()
        product_id = self.product_map.get(product_name)
        if not product_id:
            messagebox.showwarning("Producto", "Seleccioná un producto válido.")
            return

        quantity = self.num(self.line_qty)
        price = self.num(self.line_price)
        taxes = self.num(self.line_taxes)
        if quantity <= 0:
            messagebox.showwarning("Cantidad", "Ingresá una cantidad mayor a cero.")
            return
        if price < 0:
            messagebox.showwarning("Precio", "Ingresá un precio unitario válido.")
            return
        if taxes < 0:
            messagebox.showwarning("Impuestos", "Ingresá impuestos válidos.")
            return

        if any(line["producto_id"] == product_id for line in self.order_lines):
            messagebox.showwarning(
                "Línea duplicada",
                "El producto ya fue agregado. Editá la línea existente desde el historial de líneas."
            )
            return

        subtotal = quantity * price
        total = subtotal + taxes
        self.order_lines.append({
            "producto_id": product_id,
            "descripcion": product_name,
            "cantidad": quantity,
            "precio_unitario": price,
            "impuestos": taxes,
            "subtotal": subtotal,
            "total": total,
            "cantidad_recibida": 0,
        })
        self.refresh_line_items()
        self.update_total()
        self.line_qty.delete(0, "end")
        self.line_price.delete(0, "end")
        self.line_taxes.delete(0, "end")

    def select_line_item(self, event):

        idx = self.lines_box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.lines_box.get(
            idx,
            f"{idx} lineend"
        )

        if not line or ". " not in line:
            return

        try:
            self.selected_line_index = (
                int(
                    line.split(".")[0].strip()
                ) - 1
            )
        except Exception:
            self.selected_line_index = None
            return
        self.lines_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        line_no = (
            self.selected_line_index + 1
        )

        self.lines_box.tag_add(
            "selected",
            f"{line_no}.0",
            f"{line_no}.end"
        )

        self.lines_box.tag_config(
            "selected",
            background="#3b4a5a"
        )
        if (
            self.selected_line_index < 0
            or
            self.selected_line_index >= len(
                self.order_lines
            )
        ):
            return

        selected = self.order_lines[
            self.selected_line_index
        ]

        self.product_menu.set(
            selected["descripcion"]
        )

        self.line_qty.delete(
            0,
            "end"
        )

        self.line_qty.insert(
            0,
            str(selected["cantidad"])
        )

        self.line_price.delete(
            0,
            "end"
        )

        self.line_price.insert(
            0,
            str(selected["precio_unitario"])
        )

        self.line_taxes.delete(
            0,
            "end"
        )

        self.line_taxes.insert(
            0,
            str(selected["impuestos"])
        )
        
    def update_selected_line(self):
        if getattr(
            self,
            "current_order_state",
            ""
        ) in (
            "Parcialmente recibida",
            "Completada"
        ):

            messagebox.showwarning(
                "No permitido",
                "No se puede modificar una orden recepcionada."
            )

            return

        if self.selected_line_index is None:
            return

        product_name = self.product_menu.get()

        product_id = self.product_map.get(
            product_name
        )

        if not product_id:
            return
        current_line = self.order_lines[
            self.selected_line_index
        ]

        if current_line.get(
            "cantidad_recibida",
            0
        ) > 0:

            messagebox.showwarning(
                "No permitido",
                "No se puede modificar una línea que ya fue recepcionada."
            )

            return
        quantity = self.num(
            self.line_qty
        )

        price = self.num(
            self.line_price
        )

        taxes = self.num(
            self.line_taxes
        )

        subtotal = quantity * price
        total = subtotal + taxes

        self.order_lines[
            self.selected_line_index
        ] = {
            "producto_id": product_id,
            "descripcion": product_name,
            "cantidad": quantity,
            "precio_unitario": price,
            "impuestos": taxes,
            "subtotal": subtotal,
            "total": total,
            "cantidad_recibida":
                self.order_lines[
                    self.selected_line_index
                ].get(
                    "cantidad_recibida",
                    0
                )
        }

        self.refresh_line_items()

        self.update_total()
        
    def remove_selected_line(self):
        if getattr(
            self,
            "current_order_state",
            ""
        ) in (
            "Parcialmente recibida",
            "Completada"
        ):

            messagebox.showwarning(
                "No permitido",
                "No se puede modificar una orden recepcionada."
            )

            return

        if self.selected_line_index is None:

            messagebox.showwarning(
                "Línea",
                "Seleccioná una línea."
            )
            return

        if (
            self.selected_line_index < 0
            or
            self.selected_line_index >= len(
                self.order_lines
            )
        ):
            return

        line = self.order_lines[
            self.selected_line_index
        ]
        if line.get("cantidad_recibida", 0) > 0:
            messagebox.showwarning(
                "No permitido",
                "No se puede eliminar una línea que ya fue recepcionada."
            )
            return

        if not messagebox.askyesno(
            "Eliminar línea",
            (
                f"¿Eliminar "
                f"{line['descripcion']} "
                f"de la orden?"
            )
        ):
            return

        self.order_lines.pop(
            self.selected_line_index
        )

        self.selected_line_index = None

        self.refresh_line_items()

        self.update_total()

        self.product_menu.set("")

        self.line_qty.delete(0, "end")
        self.line_price.delete(0, "end")
        self.line_taxes.delete(0, "end")

    def clear_order(self):
        self.selected_order_id = None
        self.current_order_state = "Borrador"
        self.order_lines = []
        self.selected_line_index = None
        self.provider_menu.set("")
        self.state_menu.set("Borrador")
        self.order_notes.delete("1.0", "end")
        self.refresh_line_items()
        self.update_total()
        self.refresh_provider_summary()

    def save_order(self):
        if not self.can_manage_purchases():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar compras."
            )

            return

        provider_name = self.provider_menu.get()

        provider_id = self.provider_map.get(
            provider_name
        )
        
        warehouse_id = (
            self.warehouse_map.get(
                self.warehouse_menu.get()
            )
        )

        if not warehouse_id:

            messagebox.showwarning(
                "Depósito",
                "Seleccioná un depósito."
            )

            return

        if not provider_id:
            messagebox.showwarning(
                "Proveedor",
                "Seleccioná un proveedor."
            )
            return

        if not self.order_lines:
            messagebox.showwarning(
                "Líneas",
                "Agregá al menos un producto."
            )
            return

        try:

            order_id = PurchaseService.save_order(
                user=self.user,
                order_id=self.selected_order_id,
                provider_id=provider_id,
                warehouse_id=warehouse_id,
                estado=self.state_menu.get(),
                observaciones=self.order_notes.get(
                    "1.0",
                    "end"
                ).strip(),
                order_lines=self.order_lines
            )

            self.selected_order_id = order_id

            self.refresh_orders()

            messagebox.showinfo(
                "Guardado",
                "Orden guardada correctamente."
            )

        except Exception as e:

            messagebox.showerror(
                "Error",
                str(e)
            )


    def cancel_order(self):
        if not self.can_manage_purchases():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar compras."
            )

            return


        if not self.selected_order_id:

            messagebox.showwarning(
                "Cancelar",
                "Seleccioná una orden."
            )

            return

        try:

            PurchaseService.cancel_order(
                self.user,
                self.selected_order_id
            )

            self.refresh_orders()

            self.display_order()

        except Exception as e:

            messagebox.showerror(
                "Cancelar",
                str(e)
            )


    def open_reception_window(self):
        if not self.can_manage_purchases():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para recepcionar compras."
            )

            return
        if not self.selected_order_id:
            messagebox.showwarning("Recepción", "Seleccioná una orden para recepcionar.")
            return

        data = PurchaseService.get_reception_data(
            self.selected_order_id
        )

        order = data["order"]
        lines = data["lines"]

        if not lines:
            messagebox.showwarning("Recepción", "La orden no tiene líneas cargadas.")
            return

        win = ctk.CTkToplevel(self)
        win.title("Recepción de mercadería")
        win.geometry("880x520")
        win.transient(self)
        win.grab_set()

        ctk.CTkLabel(win, text="Recepcionar mercadería", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", pady=(14, 10), padx=14)
        frame = ctk.CTkScrollableFrame(win, corner_radius=16)
        frame.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self.reception_entries = []
        for line in lines:
            row = ctk.CTkFrame(frame, fg_color="transparent")
            row.pack(fill="x", pady=6)
            ctk.CTkLabel(row, text=line["descripcion"], font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 6))
            remaining = line["cantidad"] - line["cantidad_recibida"]
            ctk.CTkLabel(row, text=f"Solicitado {line['cantidad']:.3f} | Recibido hasta ahora {line['cantidad_recibida']:.3f} | Restan {remaining:.3f}").pack(side="left", padx=(0, 6))
            entry = ctk.CTkEntry(row, placeholder_text="Cantidad recibida")
            entry.pack(side="right", padx=(6, 0))
            self.reception_entries.append((line, entry))

        ctk.CTkLabel(win, text="Observaciones").pack(anchor="w", padx=14)
        self.reception_notes = ctk.CTkTextbox(win, height=100)
        self.reception_notes.pack(fill="x", padx=14, pady=(0, 14))

        actions = ctk.CTkFrame(win, fg_color="transparent")
        actions.pack(fill="x", padx=14, pady=(0, 14))
        ctk.CTkButton(actions, text="Confirmar recepción", command=lambda: self.confirm_reception(win)).pack(side="right")

    def confirm_reception(self, window):

        if not self.selected_order_id:
            return

        observations = (
            self.reception_notes
            .get("1.0", "end")
            .strip()
        )

        updates = []

        for line, entry in self.reception_entries:

            try:

                received = (
                    float(
                        entry.get().replace(",", ".")
                    )
                    if entry.get().strip()
                    else 0.0
                )

            except Exception:

                messagebox.showwarning(
                    "Recepción",
                    "Ingresá cantidades válidas."
                )

                return

            if received < 0:

                messagebox.showwarning(
                    "Recepción",
                    "Las cantidades deben ser positivas."
                )

                return

            remaining = (
                line["cantidad"]
                - line["cantidad_recibida"]
            )

            if received > remaining:

                messagebox.showwarning(
                    "Recepción",
                    f"La cantidad recibida para "
                    f"{line['descripcion']} "
                    f"no puede superar "
                    f"{remaining:.3f}"
                )

                return

            if received > 0:

                updates.append(
                    (line, received)
                )

        if not updates:

            messagebox.showwarning(
                "Recepción",
                "Ingresá al menos una cantidad."
            )

            return

        try:

            result = PurchaseService.receive_order(
                user=self.user,
                order_id=self.selected_order_id,
                updates=updates,
                observations=observations
            )

            self.refresh_orders()

            self.display_order()

            window.destroy()

            messagebox.showinfo(
                "Recepción",
                f"Recepción registrada.\n\n"
                f"Estado: {result['estado']}"
            )

        except Exception as e:

            messagebox.showerror(
                "Recepción",
                str(e)
            )
            
    def refresh_history(self):
        provider = self.history_provider.get().strip()
        state = self.history_state.get()
        date_from = self.history_from.get().strip()
        date_to = self.history_to.get().strip()
        query = self.history_search.get().strip()

        rows = PurchaseService.get_purchase_history(
            provider=provider,
            state=state,
            date_from=date_from,
            date_to=date_to,
            query=query
        )

        self.history_box.configure(state="normal")
        self.history_box.delete("1.0", "end")
        last_order = None
        for r in rows:
            self.history_box.insert(
                "end",
                f"ID {r['id']} | Orden N° {r['numero']} | {r['fecha']} | {r['proveedor'] or '-'} | {r['estado']} | Producto: {r['descripcion']} | Cant {r['cantidad']:.3f} | {format_money(r['total'])}\n"
            )
            last_order = r
        self.history_box.configure(state="disabled")
        if not rows:
            self.history_detail.configure(state="normal")
            self.history_detail.delete("1.0", "end")
            self.history_detail.insert("end", "No se encontraron registros con los filtros seleccionados.")
            self.history_detail.configure(state="disabled")

    def select_history_line(self, event):
        idx = self.history_box.index(f"@{event.x},{event.y} linestart")
        line = self.history_box.get(idx, f"{idx} lineend")
        if not line.startswith("ID "):
            return
        try:
            order_id = int(line.split("|")[0].replace("ID", "").strip())
        except Exception:
            return

        data = PurchaseService.get_history_detail(
            order_id
        )

        if not data:
            return

        order = data["order"]
        lines = data["lines"]
        provider = data["provider"]
        user = data["user"]

        self.history_detail.configure(state="normal")
        self.history_detail.delete("1.0", "end")
        if order:
            self.history_detail.insert("end", f"Orden N° {order['numero']} | Fecha: {order['fecha']} | Estado: {order['estado']}\n")
            self.history_detail.insert("end", f"Proveedor: {provider['nombre'] if provider else '-'} | Usuario: {user['usuario'] if user else '-'}\n")
            self.history_detail.insert("end", f"Observaciones: {order['observaciones'] or '-'}\n\n")
            self.history_detail.insert("end", "DETALLE DE LÍNEAS:\n")
            for line in lines:
                self.history_detail.insert(
                    "end",
                    f"- {line['descripcion']} | Cant {line['cantidad']:.3f} | Precio {format_money(line['precio_unitario'])} | Total {format_money(line['total'])} | Recibido {line['cantidad_recibida']:.3f}\n"
                )
        self.history_detail.configure(state="disabled")

    def refresh_prices(self):
        product_name = self.price_product.get()
        product_id = self.product_map.get(product_name)
        if not product_id:
            self.price_summary.configure(state="normal")
            self.price_summary.delete("1.0", "end")
            self.price_summary.insert("end", "Seleccioná un producto válido.")
            self.price_summary.configure(state="disabled")
            return

        rows = PurchaseService.get_price_history(
            product_id
        )

        self.price_summary.configure(state="normal")
        self.price_summary.delete("1.0", "end")
        self.price_history.configure(state="normal")
        self.price_history.delete("1.0", "end")

        if not rows:
            self.price_summary.insert("end", "No existen compras registradas para este producto.")
            self.price_summary.configure(state="disabled")
            self.price_history.configure(state="disabled")
            return

        last = rows[0]
        prev = rows[1] if len(rows) > 1 else None
        self.price_summary.insert("end", f"Último precio: {format_money(last['precio_unitario'])} (Orden {last['numero']} - {last['fecha']})\n")
        if prev:
            diff = last['precio_unitario'] - prev['precio_unitario']
            percent = (diff / prev['precio_unitario'] * 100) if prev['precio_unitario'] else 0
            symbol = "▲" if diff > 0 else "▼" if diff < 0 else ""
            self.price_summary.insert("end", f"Precio anterior: {format_money(prev['precio_unitario'])} (Orden {prev['numero']} - {prev['fecha']})\n")
            self.price_summary.insert("end", f"Diferencia: {symbol} {format_money(diff)} ({percent:.2f}%)\n")
            if abs(percent) >= 10:
                self.price_summary.insert("end", "Variación significativa detectada.\n")
        else:
            self.price_summary.insert("end", "No hay compras anteriores para comparar.\n")

        self.price_summary.configure(state="disabled")
        self.price_history.insert("end", "Evolución histórica:\n")
        for row in rows:
            self.price_history.insert(
                "end",
                f"Orden {row['numero']} | {row['fecha']} | Precio {format_money(row['precio_unitario'])} | Total {format_money(row['total'])}\n"
            )
        self.price_history.configure(state="disabled")
