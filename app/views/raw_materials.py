import customtkinter as ctk

from tkinter import messagebox

from app.services.raw_material_service import RawMaterialService
from app.services.audit_service import AuditService


class RawMaterialsView(ctk.CTkFrame):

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

    def build_ui(self):

        frame = ctk.CTkFrame(self)
        frame.pack(
            fill="both",
            expand=True
        )

        frame.grid_columnconfigure(
            (0, 1, 2),
            weight=1
        )

        frame.grid_rowconfigure(
            1,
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

        self.materials_box = ctk.CTkTextbox(
            frame
        )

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

        form = ctk.CTkScrollableFrame(frame)

        form.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=(6, 12),
            pady=(0, 12)
        )
        kardex = ctk.CTkFrame(frame)

        kardex.grid(
            row=1,
            column=2,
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
            kardex
        )
        
        self.summary_box = ctk.CTkTextbox(
            kardex,
            height=120
        )

        self.summary_box.pack(
            fill="x",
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
        
        self.initial_stock = self.create_entry(
            form,
            "Stock inicial"
        )

        self.initial_cost = self.create_entry(
            form,
            "Costo inicial"
        )

        self.minimum_stock = self.create_entry(
            form,
            "Stock mínimo"
        )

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
            text="Nuevo",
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

        entry = ctk.CTkEntry(parent)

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

            self.materials_box.insert(
                "end",
                (
                    f"ID {r['id']} | "
                    f"{r['nombre']} | "
                    f"{r['unidad']} | "
                    f"Stock {r['stock']:.3f}\n"
                )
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

        self.category.delete(0, "end")
        self.category.insert(
            0,
            material["categoria"] or ""
        )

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
                f"{material['stock']:.3f} "
                f"{material['unidad']}"
            )
        )


    def save(self):

        if not self.name.get().strip():

            messagebox.showwarning(
                "Nombre",
                "Ingresá el nombre."
            )

            return

        data = {

            "codigo":
                self.code.get().strip(),

            "nombre":
                self.name.get().strip(),

            "categoria":
                self.category.get().strip(),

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

        for entry in (
            self.code,
            self.name,
            self.category,
            self.unit,
            self.initial_stock,
            self.initial_cost,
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
                    f"Cantidad {row['cantidad']:.3f} | "
                    f"{row['stock_anterior']:.3f} → "
                    f"{row['stock_nuevo']:.3f}\n"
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
                    f"{material['stock']:.3f} "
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
            f"{material['stock']:.3f} "
            f"{material['unidad']}\n\n"
            f"Costo Promedio: "
            f"$ {material['costo_promedio']:.2f}\n"
            f"Costo Último: "
            f"$ {material['costo_ultimo']:.2f}"
        )

        self.summary_box.configure(
            state="disabled"
        )