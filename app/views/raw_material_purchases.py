import customtkinter as ctk

from tkinter import messagebox

from app.services.raw_material_purchase_service import (
    RawMaterialPurchaseService
)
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
        self.matches = [value for value in self.values if query in value.lower()][:8]
        if self.matches:
            self.selected_index = 0
            self.show(self.matches)
        else:
            self.matches = []
            self.selected_index = -1
            self.hide()

    def _on_click(self, event=None):
        idx = self.listbox.index(f"@{event.x},{event.y} linestart")
        try:
            line_no = int(float(idx))
        except ValueError:
            self.entry.focus_set()
            return "break"

        if 1 <= line_no <= len(self.matches):
            self.selected_index = line_no - 1
            self._accept_selected()
        self.entry.focus_set()
        return "break"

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
        self.frame.pack_configure(fill="x")

    def hide(self):
        self.listbox.configure(state="normal")
        self.listbox.delete("1.0", "end")
        self.listbox.tag_remove("selected", "1.0", "end")
        self.listbox.pack_forget()

    def get(self):
        return self.entry.get().strip()

    def set(self, value):
        self.entry.delete(0, "end")
        self.entry.insert(0, value)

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


class RawMaterialPurchasesView(ctk.CTkFrame):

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

        self.selected_order_id = None
        self.selected_line_index = None

        self.order_lines = []

        self.providers = []
        self.provider_map = {}

        self.materials = []
        self.material_map = {}

        self.build_ui()

        self.load_data()

        self.refresh_orders()
        
    def can_manage_raw_material_purchases(self):

        if self.user.get("rol") == "dueno":
            return True

        return bool(
            self.user.get(
                "permisos",
                {}
            ).get(
                "puede_configurar",
                0
            )
        )

    def build_ui(self):

        ctk.CTkLabel(
            self,
            text="Compras MP",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        body = ctk.CTkFrame(self)

        body.pack(
            fill="both",
            expand=True
        )

        body.grid_columnconfigure(
            (0, 1),
            weight=1
        )

        body.grid_rowconfigure(
            0,
            weight=1
        )

        left_panel = ctk.CTkFrame(body, fg_color="transparent")
        left_panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(10, 5),
            pady=10
        )
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            left_panel,
            text="Órdenes registradas",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.orders_box = ctk.CTkTextbox(left_panel, height=200)

        self.orders_box.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 10)
        )

        self.orders_box.bind(
            "<Button-1>",
            self.select_order
        )
        self.orders_box.tag_config(
            "selected",
            background="#3b4a5a"
        )

        order_actions = ctk.CTkFrame(left_panel, fg_color="transparent")
        order_actions.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        order_actions.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            order_actions,
            text="Limpiar campos",
            command=self.clear_line_form
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        ctk.CTkButton(
            order_actions,
            text="Recepcionar Orden",
            command=self.receive_order
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        ctk.CTkLabel(
            left_panel,
            text="Detalle de la orden",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=3, column=0, sticky="w", pady=(0, 6))

        self.order_detail_box = ctk.CTkTextbox(left_panel, height=180)
        self.order_detail_box.grid(row=4, column=0, sticky="nsew")
        self.order_detail_box.insert("1.0", "Seleccioná una orden para ver sus líneas.")
        self.order_detail_box.configure(state="disabled")

        form = ctk.CTkScrollableFrame(body)

        form.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(5, 10),
            pady=10
        )
        
        self.order_info = ctk.CTkLabel(
            form,
            text="Nueva Orden",
            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )
        )

        self.order_info.pack(
            anchor="w",
            pady=(0, 8)
        )

        ctk.CTkLabel(
            form,
            text="Depósito receptor"
        ).pack(
            anchor="w"
        )

        self.warehouse_menu = ctk.CTkOptionMenu(
            form,
            values=[""]
        )

        self.warehouse_menu.pack(
            fill="x",
            pady=(0, 10)
        )

        ctk.CTkLabel(
            form,
            text="Proveedor"
        ).pack(anchor="w")

        self.provider_menu = SearchSelector(
            form,
            values=[""],
            placeholder="Buscar proveedor...",
            height=120
        )

        self.provider_menu.pack(
            fill="x"
        )

        ctk.CTkLabel(
            form,
            text="Materia Prima"
        ).pack(
            anchor="w",
            pady=(10, 2)
        )

        self.material_menu = SearchSelector(
            form,
            values=[""],
            placeholder="Buscar materia prima...",
            height=120,
            on_select=self.on_material_selected
        )

        self.material_menu.pack(
            fill="x"
        )

        ctk.CTkLabel(
            form,
            text="Cantidad"
        ).pack(anchor="w", pady=(10, 2))

        self.quantity = ctk.CTkEntry(
            form,
            placeholder_text="Cantidad"
        )

        self.quantity.pack(
            fill="x",
            pady=(0, 4)
        )

        ctk.CTkLabel(
            form,
            text="Precio unitario"
        ).pack(anchor="w", pady=(10, 2))

        self.price = ctk.CTkEntry(
            form,
            placeholder_text="Precio unitario"
        )

        self.price.pack(
            fill="x",
            pady=(0, 4)
        )

        ctk.CTkButton(
            form,
            text="Agregar línea",
            command=self.add_line
        ).pack(
            fill="x",
            pady=4
        )

        self.lines_box = ctk.CTkTextbox(
            form,
            height=200
        )
        self.lines_box.tag_config("selected", background="#3b4a5a")
        self.lines_box.bind("<Button-1>", self.select_line_for_action)

        self.lines_box.pack(
            fill="x",
            pady=8
        )

        line_actions = ctk.CTkFrame(form, fg_color="transparent")
        line_actions.pack(fill="x", pady=(0, 8))

        self.edit_line_btn = ctk.CTkButton(
            line_actions,
            text="Editar",
            command=self.edit_selected_line,
            state="disabled"
        )
        self.edit_line_btn.pack(side="left", padx=(0, 6), expand=True, fill="x")

        self.delete_line_btn = ctk.CTkButton(
            line_actions,
            text="Eliminar",
            command=self.delete_selected_line,
            state="disabled",
            fg_color="#b91c1c",
            hover_color="#991b1b"
        )
        self.delete_line_btn.pack(side="left", expand=True, fill="x")

        ctk.CTkButton(
            form,
            text="Guardar Nueva Orden",
            command=self.save_order
        ).pack(fill="x", pady=(0, 8))

    def refresh_reference_data(self):
        self.load_data()

    def on_material_selected(self, material_name):
        if not material_name:
            self.price.delete(0, "end")
            return

        material_id = self.material_map.get(material_name)
        if material_id is None:
            self.price.delete(0, "end")
            return

        current_price = RawMaterialPurchaseService.get_material_current_price(material_id)
        self.price.delete(0, "end")
        if current_price is not None:
            self.price.insert(0, f"{float(current_price):.2f}".replace(".", ","))

    def load_data(self):

        self.providers = (
            RawMaterialPurchaseService
            .get_providers()
        )

        self.materials = (
            RawMaterialPurchaseService
            .get_raw_materials()
        )

        self.provider_map = {
            p["nombre"]: p["id"]
            for p in self.providers
        }

        self.material_map = {
            m["nombre"]: m["id"]
            for m in self.materials
        }

        self.provider_menu.configure(
            values=list(
                self.provider_map.keys()
            )
        )

        self.material_menu.configure(
            values=list(
                self.material_map.keys()
            )
        )
        
        warehouses = (
            RawMaterialPurchaseService
            .get_active_warehouses()
        )

        warehouse_values = [
            f"{w['id']} | {w['nombre']}"
            for w in warehouses
        ]

        self.warehouse_map = {
            f"{w['id']} | {w['nombre']}":
                w["id"]
            for w in warehouses
        }

        self.warehouse_menu.configure(
            values=warehouse_values or [""]
        )

        if warehouse_values:
            self.warehouse_menu.set(
                warehouse_values[0]
            )

        current_provider = self.provider_menu.get()
        if current_provider and current_provider not in self.provider_map:
            self.provider_menu.set("")

        current_material = self.material_menu.get()
        if current_material and current_material not in self.material_map:
            self.material_menu.set("")

    def select_line_for_action(self, event):
        if not self.order_lines:
            return

        idx = self.lines_box.index(f"@{event.x},{event.y} linestart")
        line_no = int(float(idx))
        if line_no < 1 or line_no > len(self.order_lines):
            self.selected_line_index = None
            self.edit_line_btn.configure(state="disabled")
            self.delete_line_btn.configure(state="disabled")
            self.refresh_lines()
            return

        self.selected_line_index = line_no - 1
        self.edit_line_btn.configure(state="normal")
        self.delete_line_btn.configure(state="normal")
        self.refresh_lines()

    def edit_selected_line(self):
        if self.selected_line_index is None:
            return

        line = self.order_lines[self.selected_line_index]
        self.material_menu.set(line["descripcion"])
        self.on_material_selected(line["descripcion"])
        self.quantity.delete(0, "end")
        self.quantity.insert(0, str(line["cantidad"]))
        self.price.delete(0, "end")
        self.price.insert(0, str(line["precio_unitario"]))

    def delete_selected_line(self):
        if self.selected_line_index is None:
            return

        del self.order_lines[self.selected_line_index]
        self.selected_line_index = None
        self.edit_line_btn.configure(state="disabled")
        self.delete_line_btn.configure(state="disabled")
        self.clear_line_form()
        self.refresh_lines()

    def refresh_orders(self):

        rows = (
            RawMaterialPurchaseService
            .get_orders()
        )

        self.orders_box.configure(
            state="normal"
        )

        self.orders_box.delete(
            "1.0",
            "end"
        )

        self.orders_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        line_no = 1

        for row in rows:

            self.orders_box.insert(
                "end",
                f"ID {row['id']} | "
                f"OC {row['numero']} | "
                f"{row.get('fecha','-')} | "
                f"{row.get('proveedor','-')} | "
                f"{row['estado']} | "
                f"{format_money(row['total'])}\n"
            )

            if (
                row["id"]
                ==
                self.selected_order_id
            ):

                self.orders_box.tag_add(
                    "selected",
                    f"{line_no}.0",
                    f"{line_no}.end"
                )

            line_no += 1
            
        self.orders_box.configure(
            state="disabled"
        )


    def clear_line_form(self):
        self.selected_line_index = None
        self.edit_line_btn.configure(state="disabled")
        self.delete_line_btn.configure(state="disabled")

        self.material_menu.set("")

        self.quantity.delete(0, "end")
        self.price.delete(0, "end")

    def add_line(self):

        material_name = (
            self.material_menu.get()
        )

        material_id = (
            self.material_map.get(
                material_name
            )
        )

        try:

            quantity = float(
                self.quantity.get()
                .replace(",", ".")
            )

            price = float(
                self.price.get()
                .replace(",", ".")
            )

        except Exception:

            messagebox.showwarning(
                "Datos",
                "Ingresá cantidad y precio válidos."
            )

            return

        if quantity <= 0:

            messagebox.showwarning(
                "Cantidad",
                "La cantidad debe ser mayor a cero."
            )

            return

        if price < 0:

            messagebox.showwarning(
                "Precio",
                "El precio no puede ser negativo."
            )

            return

        subtotal = quantity * price
        line_data = {
            "materia_prima_id": material_id,
            "descripcion": material_name,
            "cantidad": quantity,
            "precio_unitario": price,
            "subtotal": subtotal,
            "total": subtotal
        }

        if self.selected_line_index is not None:
            if self.order_lines[self.selected_line_index]["materia_prima_id"] != material_id:
                for idx, line in enumerate(self.order_lines):
                    if line["materia_prima_id"] == material_id:
                        messagebox.showwarning(
                            "Línea duplicada",
                            "La materia prima ya fue agregada."
                        )
                        return
            self.order_lines[self.selected_line_index] = line_data
        else:
            if any(
                line["materia_prima_id"] == material_id
                for line in self.order_lines
            ):
                messagebox.showwarning(
                    "Línea duplicada",
                    "La materia prima ya fue agregada."
                )
                return
            self.order_lines.append(line_data)

        self.refresh_lines()
        self.clear_line_form()

    def refresh_lines(self):

        self.lines_box.configure(
            state="normal"
        )

        self.lines_box.delete(
            "1.0",
            "end"
        )
        self.lines_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        for idx, line in enumerate(self.order_lines):
            start = self.lines_box.index("end")
            self.lines_box.insert(
                "end",
                f"{line['descripcion']} | "
                f"{line['cantidad']} | "
                f"{format_money(line['precio_unitario'])}\n"
            )

            if idx == self.selected_line_index:
                end = self.lines_box.index("end-1c")
                self.lines_box.tag_add("selected", start, end)

        self.lines_box.configure(
            state="disabled"
        )

    def save_order(self):
        if not self.can_manage_raw_material_purchases():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para gestionar compras de materias primas."
            )

            return

        provider_id = (
            self.provider_map.get(
                self.provider_menu.get()
            )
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
                "Orden",
                "Agregá al menos una línea."
            )

            return

        order_id = (
            RawMaterialPurchaseService
            .create_order(
                self.user,
                provider_id,
                "",
                self.order_lines,
                warehouse_id=warehouse_id
            )
        )

        self.selected_order_id = order_id

        self.refresh_orders()

        self.clear_order()

        messagebox.showinfo(
            "Compras MP",
            f"Orden {order_id} creada."
        )

    def receive_order(self):
        if not self.can_manage_raw_material_purchases():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para recepcionar compras de materias primas."
            )

            return

        if not self.selected_order_id:

            messagebox.showwarning(
                "Recepción",
                "Seleccioná una orden."
            )

            return

        RawMaterialPurchaseService.receive_order(
            self.user,
            self.selected_order_id
        )

        self.refresh_orders()

        messagebox.showinfo(
            "Compras MP",
            "Recepción completada."
        )

    def select_order(
        self,
        event
    ):

        self.orders_box.configure(
            state="normal"
        )

        self.orders_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        idx = self.orders_box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.orders_box.get(
            idx,
            f"{idx} lineend"
        )

        if not line.startswith("ID "):

            self.orders_box.configure(
                state="disabled"
            )

            return

        try:

            self.selected_order_id = int(
                line.split("|")[0]
                .replace("ID", "")
                .strip()
            )

        except Exception:

            self.orders_box.configure(
                state="disabled"
            )

            return

        line_no = int(
            float(idx)
        )

        self.orders_box.tag_add(
            "selected",
            f"{line_no}.0",
            f"{line_no}.end"
        )

        self.orders_box.configure(
            state="disabled"
        )
        self.display_order()
        
    def display_order(self):

        if not self.selected_order_id:
            return

        data = (
            RawMaterialPurchaseService
            .get_complete_order(
                self.selected_order_id
            )
        )

        if not data:
            return

        order = data["order"]
        self.order_info.configure(
            text=(
                f"OC Seleccionada: "
                f"{order['numero']}"
            )
        )

        provider = data["provider"]

        details = data["details"]

        self.order_detail_box.configure(state="normal")
        self.order_detail_box.delete("1.0", "end")
        if provider:
            self.order_detail_box.insert("end", f"Proveedor: {provider['nombre']}\n")
        self.order_detail_box.insert("end", f"Estado: {order['estado']}\n")
        self.order_detail_box.insert("end", f"Fecha: {order.get('fecha', '-')}\n")
        self.order_detail_box.insert("end", f"Total: {format_money(order['total'])}\n\n")
        self.order_detail_box.insert("end", "Líneas:\n")
        for line in details:
            self.order_detail_box.insert(
                "end",
                f"- {line['descripcion']} | Cant. {line['cantidad']} | "
                f"{format_money(line['precio_unitario'])} c/u\n"
            )
        self.order_detail_box.configure(state="disabled")

        if provider:

            self.provider_menu.set(
                provider["nombre"]
            )

        self.order_lines = []

        for line in details:

            self.order_lines.append(
                {
                    "materia_prima_id":
                        line["materia_prima_id"],

                    "descripcion":
                        line["descripcion"],

                    "cantidad":
                        line["cantidad"],

                    "precio_unitario":
                        line["precio_unitario"],

                    "subtotal":
                        line["subtotal"],

                    "total":
                        line["total"]
                }
            )

        self.refresh_lines()
            
    def clear_order(self):

        self.selected_order_id = None
        self.selected_line_index = None
        self.order_lines = []

        self.quantity.delete(
            0,
            "end"
        )

        self.price.delete(
            0,
            "end"
        )

        self.refresh_lines()
        self.edit_line_btn.configure(state="disabled")
        self.delete_line_btn.configure(state="disabled")

        self.provider_menu.set("")
        self.material_menu.set("")
            
        if hasattr(
            self,
            "order_info"
        ):
            self.order_info.configure(
                text="Nueva Orden"
            )

        self.order_detail_box.configure(state="normal")
        self.order_detail_box.delete("1.0", "end")
        self.order_detail_box.insert("1.0", "Seleccioná una orden para ver sus líneas.")
        self.order_detail_box.configure(state="disabled")