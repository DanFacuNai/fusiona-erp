import customtkinter as ctk

from tkinter import messagebox

from app.services.raw_material_purchase_service import (
    RawMaterialPurchaseService
)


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

        self.order_lines = []

        self.providers = []
        self.provider_map = {}

        self.materials = []
        self.material_map = {}

        self.build_ui()

        self.load_data()

        self.refresh_orders()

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

        self.orders_box = ctk.CTkTextbox(body)

        self.orders_box.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(10, 5),
            pady=10
        )

        self.orders_box.bind(
            "<Button-1>",
            self.select_order
        )
        self.orders_box.tag_config(
            "selected",
            background="#3b4a5a"
        )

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
            text="Proveedor"
        ).pack(anchor="w")

        self.provider_menu = ctk.CTkOptionMenu(
            form,
            values=[""]
        )

        self.provider_menu.pack(
            fill="x"
        )

        ctk.CTkLabel(
            form,
            text="Observaciones"
        ).pack(
            anchor="w",
            pady=(10, 2)
        )

        self.notes = ctk.CTkTextbox(
            form,
            height=80
        )

        self.notes.pack(
            fill="x"
        )

        ctk.CTkLabel(
            form,
            text="Materia Prima"
        ).pack(
            anchor="w",
            pady=(10, 2)
        )

        self.material_menu = ctk.CTkOptionMenu(
            form,
            values=[""]
        )

        self.material_menu.pack(
            fill="x"
        )

        self.quantity = ctk.CTkEntry(
            form,
            placeholder_text="Cantidad"
        )

        self.quantity.pack(
            fill="x",
            pady=4
        )

        self.price = ctk.CTkEntry(
            form,
            placeholder_text="Precio unitario"
        )

        self.price.pack(
            fill="x",
            pady=4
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

        self.lines_box.pack(
            fill="x",
            pady=8
        )

        ctk.CTkButton(
            form,
            text="Guardar Orden",
            command=self.save_order
        ).pack(
            fill="x",
            pady=4
        )

        ctk.CTkButton(
            form,
            text="Recepcionar Orden",
            command=self.receive_order
        ).pack(
            fill="x",
            pady=4
        )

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
        if self.providers:
            self.provider_menu.set(
                self.providers[0]["nombre"]
            )

        if self.materials:
            self.material_menu.set(
                self.materials[0]["nombre"]
            )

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
                f"$ {row['total']:.2f}\n"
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

        if any(
            line["materia_prima_id"] == material_id
            for line in self.order_lines
        ):

            messagebox.showwarning(
                "Línea duplicada",
                "La materia prima ya fue agregada."
            )

            return

        subtotal = quantity * price

        self.order_lines.append({
            "materia_prima_id": material_id,
            "descripcion": material_name,
            "cantidad": quantity,
            "precio_unitario": price,
            "subtotal": subtotal,
            "total": subtotal
        })

        self.refresh_lines()
        
        self.quantity.delete(
            0,
            "end"
        )

        self.price.delete(
            0,
            "end"
        )

    def refresh_lines(self):

        self.lines_box.configure(
            state="normal"
        )

        self.lines_box.delete(
            "1.0",
            "end"
        )

        for line in self.order_lines:

            self.lines_box.insert(
                "end",
                f"{line['descripcion']} | "
                f"{line['cantidad']} | "
                f"$ {line['precio_unitario']:.2f}\n"
            )

        self.lines_box.configure(
            state="disabled"
        )

    def save_order(self):

        provider_id = (
            self.provider_map.get(
                self.provider_menu.get()
            )
        )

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
                self.notes.get(
                    "1.0",
                    "end"
                ).strip(),
                self.order_lines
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

        if provider:

            self.provider_menu.set(
                provider["nombre"]
            )

        self.notes.delete(
            "1.0",
            "end"
        )

        self.notes.insert(
            "1.0",
            order["observaciones"] or ""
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

        self.order_lines = []

        self.notes.delete(
            "1.0",
            "end"
        )

        self.quantity.delete(
            0,
            "end"
        )

        self.price.delete(
            0,
            "end"
        )

        self.refresh_lines()

        if self.providers:
            self.provider_menu.set(
                self.providers[0]["nombre"]
            )

        if self.materials:
            self.material_menu.set(
                self.materials[0]["nombre"]
            )
            
        if hasattr(
            self,
            "order_info"
        ):
            self.order_info.configure(
                text="Nueva Orden"
            )