import customtkinter as ctk

from tkinter import messagebox

from app.services.raw_material_service import RawMaterialService
from app.services.audit_service import AuditService
from app.utils.formatters import format_money


class RawMaterialsView(ctk.CTkFrame):
    
    @staticmethod
    def format_qty(value):

        try:

            value = float(value)

            text = f"{value:.3f}"

            text = text.rstrip("0")

            text = text.rstrip(".")

            return text

        except Exception:

            return str(value)

    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")

        self.user = current_user
        self.selected_id = None

        ctk.CTkLabel(
            self,
            text="Materias Primas",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(anchor="w", pady=(0, 10))

        self.build_ui()

        self.refresh_list()

    def can_manage_raw_materials(self):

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

    def refresh(self):
        self.refresh_list()

        if not self.selected_id:
            return

        material = RawMaterialService.get_by_id(self.selected_id)
        if not material:
            self.selected_id = None
            return

        self.refresh_movements()
        self.refresh_summary()
        self.stock_info.configure(
            text=(
                f"Stock actual: "
                f"{self.format_qty(material['stock'])}"
                f"{material['unidad']}"
            )
        )

    def build_ui(self):

        frame = ctk.CTkFrame(self)
        frame.pack(
            fill="both",
            expand=True
        )

        frame.grid_columnconfigure(
            0,
            weight=7
        )
        frame.grid_columnconfigure(
            1,
            weight=4
        )
        frame.grid_columnconfigure(
            2,
            weight=4
        )

        frame.grid_rowconfigure(
            1,
            weight=2
        )
        frame.grid_rowconfigure(
            2,
            weight=1
        )

        self.search = ctk.CTkEntry(
            frame,
            placeholder_text="Buscar materia prima..."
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

        self.materials_box = ctk.CTkTextbox(frame)

        self.materials_box.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(12, 6),
            pady=(0, 12)
        )

        self.materials_box.bind(
            "<Button-1>",
            self.select_material
        )
        self.materials_box.tag_config(
            "selected",
            background="#3b4a5a"
        )

        form = ctk.CTkScrollableFrame(frame)
        form.grid_columnconfigure(0, weight=1)
        form.grid(
            row=1,
            column=1,
            rowspan=2,
            sticky="nsew",
            padx=(6, 12),
            pady=(0, 12)
        )

        kardex = ctk.CTkFrame(frame)
        kardex.grid_columnconfigure(0, weight=1)
        kardex.grid_rowconfigure(0, weight=1)
        kardex.grid(
            row=1,
            column=2,
            rowspan=2,
            sticky="nsew",
            padx=(6, 12),
            pady=(0, 12)
        )

        ctk.CTkLabel(
            kardex,
            text="Movimientos",
            font=ctk.CTkFont(
                size=18,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=10,
            pady=(10, 4)
        )

        self.movements_box = ctk.CTkTextbox(
            kardex,
            height=100
        )

        self.summary_box = ctk.CTkTextbox(
            kardex,
            height=100
        )

        self.summary_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 8)
        )

        self.movements_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

        self.code = self.create_entry(
            form,
            "Código",
            placeholder="Ej. MP-001"
        )

        self.name = self.create_entry(
            form,
            "Nombre",
            placeholder="Ej. Harina de trigo"
        )

        ctk.CTkLabel(
            form,
            text="Categoría"
        ).pack(
            anchor="w",
            pady=(12, 2)
        )
        self.category = ctk.CTkOptionMenu(
            form,
            values=[
                "Seleccionar categoría",
                "Harinas",
                "Aceites",
                "Carnes",
                "Lácteos",
                "Frutas",
                "Verduras",
                "Especias",
                "Otros"
            ],
            width=260,
            fg_color="#2d3640",
            button_color="#3d4a57",
            dropdown_fg_color="#2d3640",
            dropdown_text_color="#e6edf7"
        )
        self.category.pack(fill="x")

        self.unit = self.create_entry(
            form,
            "Unidad",
            placeholder="Ej. kg"
        )

        self.initial_stock = self.create_entry(
            form,
            "Stock inicial",
            placeholder="Ej. 20"
        )

        self.initial_cost = self.create_entry(
            form,
            "Costo inicial",
            placeholder="Ej. 1200,00"
        )

        self.minimum_stock = self.create_entry(
            form,
            "Stock mínimo",
            placeholder="Ej. 5"
        )

        ctk.CTkLabel(
            form,
            text="Notas"
        ).pack(
            anchor="w",
            pady=(12, 2)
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

        ctk.CTkButton(
            buttons,
            text="Guardar",
            command=self.save
        ).pack(
            side="left"
        )

        stock_frame = ctk.CTkFrame(frame)
        stock_frame.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=(12, 6),
            pady=(0, 12)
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
        label,
        placeholder=""
    ):
        ctk.CTkLabel(
            parent,
            text=label
        ).pack(
            anchor="w",
            pady=(12, 2)
        )

        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            fg_color="#2d3640",
            border_color="#3d4a57",
            text_color="#edf3ff"
        )

        entry.pack(fill="x")

        return entry

    def refresh_list(self):

        query = self.search.get().strip().lower()

        rows = RawMaterialService.get_all()

        self.materials_box.configure(
            state="normal"
        )

        self.materials_box.delete(
            "1.0",
            "end"
        )

        for r in rows:

            if query and query not in (
                r["nombre"] or ""
            ).lower():
                continue

            line_start = self.materials_box.index("end-1c")
            self.materials_box.insert(
                "end",
                (
                    f"ID {r['id']} | "
                    f"{r['nombre']} | "
                    f"{r['unidad']} | "
                    f"Stock {self.format_qty(r['stock'])}\n"
                )
            )
            if r["id"] == self.selected_id:
                line_end = self.materials_box.index("end-1c")
                self.materials_box.tag_add(
                    "selected",
                    line_start,
                    line_end
                )

        self.materials_box.configure(
            state="disabled"
        )

    def select_material(
        self,
        event
    ):
        idx = self.materials_box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.materials_box.get(
            idx,
            f"{idx} lineend"
        )

        if not line.startswith("ID "):
            return

        self.materials_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        try:
            material_id = int(
                line.split("|")[0]
                .replace("ID", "")
                .strip()
            )

        except Exception:
            return

        material = (
            RawMaterialService.get_by_id(
                material_id
            )
        )

        if not material:
            return

        self.selected_id = material_id
        line_no = int(float(idx))
        self.materials_box.tag_add(
            "selected",
            f"{line_no}.0",
            f"{line_no}.end"
        )

        self.code.delete(0, "end")
        self.code.insert(
            0,
            material["codigo"] or ""
        )

        self.name.delete(0, "end")
        self.name.insert(
            0,
            material["nombre"]
        )

        category_value = material["categoria"] or "Seleccionar categoría"
        if category_value in self.category.cget("values"):
            self.category.set(category_value)
        else:
            self.category.set("Seleccionar categoría")

        self.unit.delete(0, "end")
        self.unit.insert(
            0,
            material["unidad"]
        )

        self.minimum_stock.delete(
            0,
            "end"
        )

        self.minimum_stock.insert(
            0,
            str(
                material["stock_minimo"]
            )
        )

        self.notes.delete(
            "1.0",
            "end"
        )

        self.notes.insert(
            "1.0",
            material["notas"] or ""
        )
        
        self.refresh_movements()
        self.refresh_summary()
        
        self.stock_info.configure(
            text=(
                f"Stock actual: "
                f"{self.format_qty(material['stock'])}"
                f"{material['unidad']}"
            )
        )


    def save(self):
        if not self.can_manage_raw_materials():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar materias primas."
            )

            return

        if not self.name.get().strip():

            messagebox.showwarning(
                "Nombre",
                "Ingresá el nombre."
            )

            return

        category = self.category.get().strip()
        if category == "Seleccionar categoría":
            category = ""

        data = {

            "codigo":
                self.code.get().strip(),

            "nombre":
                self.name.get().strip(),

            "categoria":
                category,

            "unidad":
                self.unit.get().strip()
                or "unidad",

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

        try:

            if self.selected_id:

                RawMaterialService.update(
                    self.user,
                    self.selected_id,
                    data
                )

                AuditService.log(
                    self.user,
                    "MODIFICAR_MATERIA_PRIMA",
                    "Materias Primas",
                    data["nombre"]
                )

            else:

                data["stock"] = float(
                    (
                        self.initial_stock.get()
                        or "0"
                    ).replace(",", ".")
                )

                data["costo_promedio"] = float(
                    (
                        self.initial_cost.get()
                        or "0"
                    ).replace(",", ".")
                )

                data["costo_ultimo"] = float(
                    (
                        self.initial_cost.get()
                        or "0"
                    ).replace(",", ".")
                )

                RawMaterialService.create(
                    self.user,
                    data
                )

                AuditService.log(
                    self.user,
                    "CREAR_MATERIA_PRIMA",
                    "Materias Primas",
                    data["nombre"]
                )

            self.clear_form()
            self.refresh_list()
            root = self.winfo_toplevel()
            if hasattr(root, "views"):
                for view_name in ["compras", "compras_mp"]:
                    view = root.views.get(view_name)
                    if view is not None and hasattr(view, "refresh_product_list"):
                        view.refresh_product_list()
                    if view is not None and hasattr(view, "refresh_reference_data"):
                        view.refresh_reference_data()

            messagebox.showinfo(
                "Materias Primas",
                "Registro guardado."
            )

        except ValueError as ex:

            messagebox.showwarning(
                "Validación",
                str(ex)
            )

        except Exception as ex:

            messagebox.showerror(
                "Error",
                str(ex)
            )

    def clear_form(self):

        self.selected_id = None
        self.materials_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        for entry in (
            self.code,
            self.name,
            self.unit,
            self.initial_stock,
            self.initial_cost,
            self.minimum_stock
        ):
            entry.delete(
                0,
                "end"
            )

        self.category.set("Seleccionar categoría")
        self.notes.delete(
            "1.0",
            "end"
        )
    
    def refresh_movements(self):

        if not self.selected_id:
            return

        rows = (
            RawMaterialService.get_movements(
                self.selected_id
            )
        )

        self.movements_box.configure(
            state="normal"
        )

        self.movements_box.delete(
            "1.0",
            "end"
        )

        for row in rows:

            self.movements_box.insert(
                "end",
                (
                    f"{row['fecha']} | "
                    f"{row['tipo']} | "
                    f"Cantidad {self.format_qty(row['cantidad'])} | "
                    f"{self.format_qty(row['stock_anterior'])} → "
                    f"{self.format_qty(row['stock_nuevo'])}\n"
                )
            )

        self.movements_box.configure(
            state="disabled"
        )
        
    def get_adjustment_data(self):

        if not self.selected_id:
            messagebox.showwarning(
                "Materia Prima",
                "Seleccioná una materia prima."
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

        material = (
            RawMaterialService.get_by_id(
                self.selected_id
            )
        )

        return (
            material,
            quantity,
            reason
        )
        
    def stock_entry(self):
        if not self.can_manage_raw_materials():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar stock."
            )

            return

        data = self.get_adjustment_data()

        if not data:
            return

        material, quantity, reason = data

        RawMaterialService.increase_stock(
            material["id"],
            quantity,
            user=self.user["usuario"],
            observation=reason
        )

        AuditService.log(
            self.user,
            "ENTRADA_MP",
            "Materias Primas",
            f"{material['nombre']} +{quantity}"
        )

        self.select_material_refresh()
        self.refresh_summary()
            
    def stock_exit(self):
        if not self.can_manage_raw_materials():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar stock."
            )

            return

        data = self.get_adjustment_data()

        if not data:
            return

        material, quantity, reason = data

        try:

            RawMaterialService.decrease_stock(
                material["id"],
                quantity,
                user=self.user["usuario"],
                observation=reason
            )

        except Exception as ex:

            messagebox.showerror(
                "Stock",
                str(ex)
            )

            return

        AuditService.log(
            self.user,
            "SALIDA_MP",
            "Materias Primas",
            f"{material['nombre']} -{quantity}"
        )

        self.select_material_refresh()
            
    def stock_set(self):
        if not self.can_manage_raw_materials():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar stock."
            )

            return

        data = self.get_adjustment_data()

        if not data:
            return

        material, quantity, reason = data

        RawMaterialService.adjust_stock(
            material["id"],
            quantity,
            user=self.user["usuario"],
            observation=reason
        )

        AuditService.log(
            self.user,
            "AJUSTE_MP",
            "Materias Primas",
            f"{material['nombre']} => {quantity}"
        )

        self.select_material_refresh()
        
    def select_material_refresh(self):

        self.refresh_list()

        material = RawMaterialService.get_by_id(
            self.selected_id
        )

        if material:

            self.stock_info.configure(
                text=(
                    f"Stock actual: "
                    f"{self.format_qty(material['stock'])}"
                    f"{material['unidad']}"
                )
            )

            self.refresh_movements()

        self.adjust_quantity.delete(
            0,
            "end"
        )

        self.adjust_reason.delete(
            0,
            "end"
        )

    def refresh_summary(self):

        if not self.selected_id:
            return

        material = (
            RawMaterialService.get_by_id(
                self.selected_id
            )
        )

        if not material:
            return

        self.summary_box.configure(
            state="normal"
        )

        self.summary_box.delete(
            "1.0",
            "end"
        )

        self.summary_box.insert(
            "end",
            f"Materia Prima\n"
            f"{material['nombre']}\n\n"
            f"Stock: "
            f"{self.format_qty(material['stock'])}"
            f"{material['unidad']}\n\n"
            f"Costo Promedio: "
            f"{format_money(material['costo_promedio'])}\n"
            f"Costo Último: "
            f"{format_money(material['costo_ultimo'])}"
        )

        self.summary_box.configure(
            state="disabled"
        )