import customtkinter as ctk

from tkinter import messagebox

from app.services.bom_service import (
    BomService
)
from app.utils.formatters import format_qty



class BomView(ctk.CTkFrame):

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
        self.material_map = {}
        self.selected_bom_id = None

        self.build_ui()

        self.load_data()

    def build_ui(self):

        ctk.CTkLabel(
            self,
            text="BOM - Recetas",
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

        ctk.CTkLabel(
            frame,
            text="Producto Terminado"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.product_menu = (
            ctk.CTkOptionMenu(
                frame,
                values=[""]
            )
        )

        self.product_menu.pack(
            fill="x",
            padx=10
        )

        ctk.CTkLabel(
            frame,
            text="Materia Prima"
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 2)
        )

        self.material_menu = (
            ctk.CTkOptionMenu(
                frame,
                values=[""]
            )
        )

        self.material_menu.pack(
            fill="x",
            padx=10
        )

        self.quantity = ctk.CTkEntry(
            frame,
            placeholder_text="Cantidad requerida"
        )

        self.quantity.pack(
            fill="x",
            padx=10,
            pady=4
        )

        self.waste = ctk.CTkEntry(
            frame,
            placeholder_text="Merma"
        )

        self.waste.pack(
            fill="x",
            padx=10,
            pady=4
        )

        buttons = ctk.CTkFrame(
            frame,
            fg_color="transparent"
        )

        buttons.pack(
            fill="x",
            padx=10,
            pady=4
        )

        ctk.CTkButton(
            buttons,
            text="Agregar",
            command=self.add_component
        ).pack(
            side="left",
            padx=(0,5)
        )

        ctk.CTkButton(
            buttons,
            text="Modificar",
            command=self.update_component
        ).pack(
            side="left",
            padx=5
        )

        ctk.CTkButton(
            buttons,
            text="Eliminar",
            command=self.delete_component
        ).pack(
            side="left",
            padx=5
        )

        self.bom_box = ctk.CTkTextbox(
            frame
        )
        
        self.bom_box.bind(
            "<Button-1>",
            self.select_component
        )

        self.bom_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    def load_data(self):

        self.product_menu.configure(
            command=lambda _: self.refresh_bom()
        )
        
        products = (
            BomService
            .get_products()
        )

        materials = (
            BomService
            .get_raw_materials()
        )

        self.product_map = {
            p["nombre"]: p["id"]
            for p in products
        }

        self.material_map = {
            m["nombre"]: m["id"]
            for m in materials
        }

        self.product_menu.configure(
            values=list(
                self.product_map.keys()
            )
        )

        self.material_menu.configure(
            values=list(
                self.material_map.keys()
            )
        )

    def add_component(self):

        try:

            quantity = float(
                self.quantity.get()
                .replace(",", ".")
            )

            waste = float(
                self.waste.get()
                .replace(",", ".")
            )

        except Exception:

            messagebox.showwarning(
                "Datos",
                "Cantidad o merma inválida."
            )

            return

        product_id = self.product_map.get(
            self.product_menu.get()
        )

        material_id = self.material_map.get(
            self.material_menu.get()
        )
        existing = BomService.get_bom(
            product_id
        )

        if any(
            row["materia_prima_id"] == material_id
            for row in existing
        ):

            messagebox.showwarning(
                "BOM",
                (
                    "La materia prima ya existe "
                    "en la receta.\n\n"
                    "Utilizá Modificar."
                )
            )

            return

        BomService.add_component(
            product_id,
            material_id,
            quantity,
            waste
        )

        self.refresh_bom()

        messagebox.showinfo(
            "BOM",
            "Componente agregado."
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

        for row in rows:

            self.bom_box.insert(
                "end",
                (
                    f"{row['materia_prima']} | "
                    f"{format_qty(row['cantidad'])} "
                    f"{row['unidad']} | "
                    f"Merma {format_qty(row['merma'])}\n"
                )
            )

        self.bom_box.configure(
            state="disabled"
        )
        
    def select_component(self, event):

        idx = self.bom_box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.bom_box.get(
            idx,
            f"{idx} lineend"
        )

        if not line:
            return

        product_id = self.product_map.get(
            self.product_menu.get()
        )

        rows = BomService.get_bom(
            product_id
        )

        try:

            line_number = int(
                float(idx)
            ) - 1

            row = rows[line_number]

            self.selected_bom_id = row["id"]

            material_name = row["materia_prima"]

            self.material_menu.set(
                material_name
            )

            self.quantity.delete(
                0,
                "end"
            )

            self.quantity.insert(
                0,
                str(row["cantidad"])
            )

            self.waste.delete(
                0,
                "end"
            )

            self.waste.insert(
                0,
                str(row["merma"])
            )

        except Exception:
            pass
        
    def update_component(self):

        if not self.selected_bom_id:

            messagebox.showwarning(
                "BOM",
                "Seleccioná un componente."
            )

            return

        try:

            quantity = float(
                self.quantity.get()
                .replace(",", ".")
            )

            waste = float(
                self.waste.get()
                .replace(",", ".")
            )

        except Exception:

            return

        BomService.update_component(
            self.selected_bom_id,
            quantity,
            waste
        )

        self.refresh_bom()

        messagebox.showinfo(
            "BOM",
            "Componente actualizado."
        )
            
    def delete_component(self):

        if not self.selected_bom_id:

            messagebox.showwarning(
                "BOM",
                "Seleccioná un componente."
            )

            return

        BomService.remove_component(
            self.selected_bom_id
        )

        self.selected_bom_id = None

        self.refresh_bom()

        messagebox.showinfo(
            "BOM",
            "Componente eliminado."
        )
    
        
    def refresh(self):

        current_product = (
            self.product_menu.get()
        )

        self.load_data()

        if (
            current_product
            and
            current_product in self.product_map
        ):
            self.product_menu.set(
                current_product
            )

        self.refresh_bom()