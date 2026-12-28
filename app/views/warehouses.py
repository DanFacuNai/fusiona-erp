import customtkinter as ctk
from tkinter import messagebox

from app.services.warehouse_service import WarehouseService
from app.services.warehouse_reconciliation_service import (
    WarehouseReconciliationService
)
from app.utils.formatters import format_qty
from app.views.purchases import SearchSelector


class WarehousesView(ctk.CTkFrame):
    ENTITY_OPTIONS = {
        "Producto": WarehouseService.ENTITY_PRODUCT,
        "Materia Prima": WarehouseService.ENTITY_RAW_MATERIAL,
        "Producto Terminado": WarehouseService.ENTITY_FINISHED_PRODUCT,
    }
    
    def can_manage_warehouses(self):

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

    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self.warehouse_map = {}
        self.entity_map = {}
        self.adjustment_entity_map = {}
        self.build_ui()
        self.refresh()

    def build_ui(self):
        ctk.CTkLabel(
            self,
            text="Depósitos e Inventario",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0, 10))

        body = ctk.CTkFrame(self)
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        right = ctk.CTkScrollableFrame(body)
        right.grid_rowconfigure(
            999,
            weight=1
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)

        ctk.CTkLabel(
            left,
            text="Administrar depósitos",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10, 4))
        self.warehouse_code = ctk.CTkEntry(
            left,
            placeholder_text="Código"
        )
        self.warehouse_code.pack(fill="x", padx=10, pady=4)
        self.warehouse_name = ctk.CTkEntry(
            left,
            placeholder_text="Nombre del depósito"
        )
        self.warehouse_name.pack(fill="x", padx=10, pady=4)
        self.warehouse_description = ctk.CTkEntry(
            left,
            placeholder_text="Descripción (opcional)"
        )
        self.warehouse_description.pack(fill="x", padx=10, pady=4)
        ctk.CTkButton(
            left,
            text="Crear depósito",
            command=self.create_warehouse
        ).pack(fill="x", padx=10, pady=4)

        ctk.CTkLabel(
            left,
            text="Seleccione depósito",
            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=10,
            pady=(20, 4)
        )
        self.warehouse_menu = ctk.CTkOptionMenu(
            left,
            values=[""]
        )
        self.warehouse_menu.pack(fill="x", padx=10, pady=(14, 4))
        self.warehouse_menu.configure(command=self.select_warehouse)
        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.pack(fill="x", padx=10, pady=4)
        self.main_button = ctk.CTkButton(
            actions,
            text="Establecer principal",
            command=self.set_main
        )
        self.main_button.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.active_button = ctk.CTkButton(
            actions,
            text="Desactivar",
            command=self.toggle_active
        )
        self.active_button.pack(side="left", expand=True, fill="x", padx=(4, 0))
        ctk.CTkLabel(
            left,
            text="Existencias y movimientos",
            font=ctk.CTkFont(
                size=18,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=10,
            pady=(30, 4)
        )

        self.warehouse_summary = ctk.CTkLabel(
            left,
            text=""
        )

        self.warehouse_summary.pack(
            anchor="w",
            padx=10,
            pady=(0, 6)
        )

        self.inventory_box = ctk.CTkTextbox(
            left,
            height=300
        )

        self.inventory_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(4, 10)
        )
        ctk.CTkLabel(
            right,
            text="Transferencia entre depósitos",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=10, pady=(12, 4))
        ctk.CTkLabel(
            right,
            text="Depósito origen"
        ).pack(
            anchor="w",
            padx=10,
            pady=(2, 0)
        )
        self.source_menu = ctk.CTkOptionMenu(
            right,
            values=[""]
        )
        self.source_menu.pack(fill="x", padx=10, pady=4)
        self.source_menu.configure(
            command=lambda _: self.refresh_transfer_items()
        )
        ctk.CTkLabel(
            right,
            text="Depósito destino"
        ).pack(
            anchor="w",
            padx=10,
            pady=(2, 0)
        )
        self.destination_menu = ctk.CTkOptionMenu(right, values=[""])
        self.destination_menu.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(
            right,
            text="Tipo de artículo"
        ).pack(
            anchor="w",
            padx=10,
            pady=(2, 0)
        )
        self.entity_type_menu = ctk.CTkOptionMenu(
            right,
            values=list(self.ENTITY_OPTIONS),
            command=lambda _: self.refresh_transfer_items()
        )
        self.entity_type_menu.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(
            right,
            text="Artículo"
        ).pack(
            anchor="w",
            padx=10,
            pady=(2, 0)
        )
        self.entity_menu = SearchSelector(
            right,
            values=[],
            placeholder="Buscar artículo...",
            height=120
        )

        self.entity_menu.pack(
            fill="x",
            padx=10,
            pady=4
        )
        self.transfer_quantity = ctk.CTkEntry(
            right,
            placeholder_text="Cantidad a transferir"
        )
        self.transfer_quantity.pack(fill="x", padx=10, pady=4)
        self.transfer_reference = ctk.CTkEntry(
            right,
            placeholder_text="Referencia (opcional)"
        )
        self.transfer_reference.pack(fill="x", padx=10, pady=4)
        self.transfer_observation = ctk.CTkEntry(
            right,
            placeholder_text="Observación (opcional)"
        )
        self.transfer_observation.pack(fill="x", padx=10, pady=4)
        ctk.CTkButton(
            right,
            text="Transferir",
            command=self.transfer
        ).pack(fill="x", padx=10, pady=4)

        ctk.CTkLabel(
            right,
            text="Ajuste exacto en el depósito de origen"
        ).pack(anchor="w", padx=10, pady=(10, 4))
        self.adjustment_entity_menu = SearchSelector(
            right,
            values=[],
            placeholder="Buscar artículo...",
            height=120
        )

        self.adjustment_entity_menu.pack(
            fill="x",
            padx=10,
            pady=4
        )
        self.adjustment_quantity = ctk.CTkEntry(
            right,
            placeholder_text="Nuevo saldo contado"
        )
        self.adjustment_quantity.pack(fill="x", padx=10, pady=4)
        self.adjustment_reason = ctk.CTkEntry(
            right,
            placeholder_text="Motivo obligatorio"
        )
        self.adjustment_reason.pack(fill="x", padx=10, pady=4)
        ctk.CTkButton(
            right,
            text="Aplicar ajuste",
            command=self.adjust_stock
        ).pack(fill="x", padx=10, pady=4)
        ctk.CTkButton(
            right,
            text="Revisar diferencias Warehouse / legacy",
            command=self.show_reconciliation
        ).pack(fill="x", padx=10, pady=4)

        ctk.CTkLabel(
            right,
            text="Últimos movimientos",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=10, pady=(12, 4))
        self.movements_box = ctk.CTkTextbox(right)
        self.movements_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(4, 10)
        )

    def refresh(self):
        warehouses = WarehouseService.get_all()
        self.warehouse_map = {
            f"{row['codigo']} - {row['nombre']}": row["id"]
            for row in warehouses
        }
        labels = list(self.warehouse_map)
        self.warehouse_menu.configure(values=labels or [""])
        self.source_menu.configure(values=labels or [""])
        self.destination_menu.configure(values=labels or [""])

        main_label = next(
            (
                label
                for label, warehouse_id in self.warehouse_map.items()
                if next(
                    row["es_principal"]
                    for row in warehouses
                    if row["id"] == warehouse_id
                )
            ),
            labels[0] if labels else ""
        )
        if self.warehouse_menu.get() not in self.warehouse_map:
            self.warehouse_menu.set(main_label)
        if self.source_menu.get() not in self.warehouse_map:
            self.source_menu.set(main_label)
        if (
            self.destination_menu.get() not in self.warehouse_map
            or self.destination_menu.get() == self.source_menu.get()
        ):
            other = next(
                (label for label in labels if label != self.source_menu.get()),
                main_label
            )
            self.destination_menu.set(other)

        self.select_warehouse(self.warehouse_menu.get())
        self.refresh_transfer_items()

    def selected_warehouse(self):
        warehouse_id = self.warehouse_map.get(
            self.warehouse_menu.get()
        )
        if not warehouse_id:
            return None
        return WarehouseService.get_by_id(warehouse_id)

    def select_warehouse(self, _label):
        warehouse = self.selected_warehouse()
        if not warehouse:
            self.warehouse_summary.configure(text="No hay depósitos.")
            self._set_text(self.inventory_box, "No hay depósitos.")
            self._set_text(self.movements_box, "")
            return

        flags = []
        if warehouse["es_principal"]:
            flags.append("Principal")
        flags.append("Activo" if warehouse["activo"] else "Inactivo")
        self.warehouse_summary.configure(
            text=f"{warehouse['codigo']} | {warehouse['nombre']} — "
            + ", ".join(flags)
        )

        stock_rows = WarehouseService.get_warehouse_stock(warehouse["id"])
        lines = []
        for row in stock_rows:
            lines.append(
                f"{row['entity_type']} | {row['entity_name']} | "
                f"{format_qty(row['cantidad'])} {row['unit'] or ''}"
            )
        self._set_text(
            self.inventory_box,
            "\n".join(lines) if lines else "Sin existencias registradas."
        )

        movements = WarehouseService.get_movements(
            warehouse_id=warehouse["id"],
            limit=100
        )
        movement_lines = [
            (
                f"#{row['id']} {row['fecha']} | {row['tipo']} | "
                f"{row['cantidad']:g} | {row['stock_anterior']:g} → "
                f"{row['stock_nuevo']:g} | {row['referencia'] or ''}"
            )
            for row in movements
        ]
        self._set_text(
            self.movements_box,
            "\n".join(movement_lines) if movement_lines else "Sin movimientos."
        )

        self.active_button.configure(
            text="Desactivar" if warehouse["activo"] else "Activar"
        )
        self.main_button.configure(
            state="disabled" if warehouse["es_principal"] else "normal"
        )

    def refresh_transfer_items(self):
        source_id = self.warehouse_map.get(self.source_menu.get())
        destination_id = self.warehouse_map.get(
            self.destination_menu.get()
        )
        entity_type = self.ENTITY_OPTIONS.get(
            self.entity_type_menu.get()
        )
        if not source_id or not entity_type:
            self.entity_map = {}
            self.entity_menu.configure(values=[""])
            self.entity_menu.set("")
            return

        self.entity_map = {}
        for item in WarehouseService.get_entity_catalog(entity_type):
            stock = WarehouseService.get_stock(
                source_id,
                entity_type,
                item["id"]
            )
            if stock <= 0:
                continue
            label = f"{item['id']} | {item['nombre']} ({format_qty(stock)})"
            self.entity_map[label] = item["id"]

        choices = list(self.entity_map)

        self.entity_menu.configure(
            values=choices
        )

        self.entity_menu.set("")
        self.refresh_adjustment_items(entity_type)
        if destination_id == source_id:
            self.destination_menu.set(
                next(
                    (
                        label for label, warehouse_id
                        in self.warehouse_map.items()
                        if warehouse_id != source_id
                    ),
                    self.destination_menu.get()
                )
            )

    def refresh_adjustment_items(self, entity_type=None):
        if entity_type is None:
            entity_type = self.ENTITY_OPTIONS.get(
                self.entity_type_menu.get()
            )
        if not entity_type:
            self.adjustment_entity_map = {}
            self.adjustment_entity_menu.configure(values=[""])
            self.adjustment_entity_menu.set("")
            return

        self.adjustment_entity_map = {
            f"{item['id']} | {item['nombre']}": item["id"]
            for item in WarehouseService.get_entity_catalog(entity_type)
        }
        choices = list(self.adjustment_entity_map)
        self.adjustment_entity_menu.configure(
            values=choices
        )

        self.adjustment_entity_menu.set("")

    def create_warehouse(self):
        if not self.can_manage_warehouses():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar depósitos."
            )

            return
        try:
            warehouse_id = WarehouseService.create(
                self.user,
                self.warehouse_code.get(),
                self.warehouse_name.get(),
                self.warehouse_description.get()
            )
        except (ValueError, RuntimeError) as error:
            messagebox.showwarning("Depósitos", str(error))
            return

        self.warehouse_code.delete(0, "end")
        self.warehouse_name.delete(0, "end")
        self.warehouse_description.delete(0, "end")
        self.refresh()
        warehouse = WarehouseService.get_by_id(warehouse_id)
        label = f"{warehouse['codigo']} - {warehouse['nombre']}"
        self.warehouse_menu.set(label)
        self.source_menu.set(label)
        self.select_warehouse(label)

    def set_main(self):
        if not self.can_manage_warehouses():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar depósitos."
            )

            return
        warehouse = self.selected_warehouse()
        if not warehouse:
            return
        try:
            WarehouseService.set_main(
                self.user,
                warehouse["id"]
            )
        except (ValueError, RuntimeError) as error:
            messagebox.showwarning("Depósitos", str(error))
            return
        self.refresh()

    def toggle_active(self):
        if not self.can_manage_warehouses():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar depósitos."
            )

            return
        warehouse = self.selected_warehouse()
        if not warehouse:
            return
        try:
            WarehouseService.set_active(
            self.user,
            warehouse["id"],
            not bool(warehouse["activo"])
        )
        except (ValueError, RuntimeError) as error:
            messagebox.showwarning("Depósitos", str(error))
            return
        self.refresh()

    def transfer(self):
        if not self.can_manage_warehouses():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar depósitos."
            )

            return
        source_id = self.warehouse_map.get(self.source_menu.get())
        destination_id = self.warehouse_map.get(
            self.destination_menu.get()
        )
        entity_type = self.ENTITY_OPTIONS.get(
            self.entity_type_menu.get()
        )
        entity_id = self.entity_map.get(self.entity_menu.get())
        try:
            quantity = float(
                self.transfer_quantity.get().replace(",", ".")
            )
            if not source_id or not destination_id or not entity_type or not entity_id:
                raise ValueError(
                    "Seleccioná origen, destino y artículo."
                )
            WarehouseService.transfer(
                self.user,
                source_id,
                destination_id,
                entity_type,
                entity_id,
                quantity,
                reference=self.transfer_reference.get().strip(),
                observation=self.transfer_observation.get().strip()
            )
        except (ValueError, RuntimeError) as error:
            messagebox.showwarning("Transferencia", str(error))
            return

        self.transfer_quantity.delete(0, "end")
        self.transfer_reference.delete(0, "end")
        self.transfer_observation.delete(0, "end")
        self.refresh()
        messagebox.showinfo(
            "Transferencia",
            "La transferencia se registró correctamente."
        )

    def adjust_stock(self):
        if not self.can_manage_warehouses():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar depósitos."
            )

            return
        warehouse_id = self.warehouse_map.get(
            self.source_menu.get()
        )
        entity_type = self.ENTITY_OPTIONS.get(
            self.entity_type_menu.get()
        )
        entity_id = self.adjustment_entity_map.get(
            self.adjustment_entity_menu.get()
        )
        reason = self.adjustment_reason.get().strip()
        if not reason:
            messagebox.showwarning(
                "Ajuste de stock",
                "Ingresá el motivo del ajuste."
            )
            return

        try:
            new_stock = float(
                self.adjustment_quantity.get().replace(",", ".")
            )
            if not warehouse_id or not entity_type or not entity_id:
                raise ValueError(
                    "Seleccioná depósito y artículo."
                )
            WarehouseService.adjust_stock(
                self.user,
                warehouse_id,
                entity_type,
                entity_id,
                new_stock,
                reference="AJUSTE_MANUAL",
                observation=reason
            )

        except (ValueError, RuntimeError) as error:
            messagebox.showwarning(
                "Ajuste de stock",
                str(error)
            )
            return

        self.adjustment_quantity.delete(0, "end")
        self.adjustment_reason.delete(0, "end")
        self.refresh()
        messagebox.showinfo(
            "Ajuste de stock",
            "El saldo fue ajustado y auditado."
        )

    def show_reconciliation(self):
        summary = WarehouseReconciliationService.get_summary()
        if summary["is_reconciled"]:
            messagebox.showinfo(
                "Conciliación",
                (
                    "Warehouse y los saldos de compatibilidad "
                    f"coinciden en {summary['matches']} registros."
                )
            )
            return

        differences = (
            WarehouseReconciliationService.get_differences()
        )
        details = "\n".join(
            (
                f"{row['entity_type']} | {row['entity_name']} | "
                f"Warehouse {row['warehouse_stock']:g} / "
                f"legacy {row['legacy_stock']:g}"
            )
            for row in differences[:10]
        )
        messagebox.showwarning(
            "Conciliación",
            (
                f"Hay {summary['differences']} diferencia(s). "
                "El reporte no modifica saldos. Confirmá el conteo "
                "físico y ajustá Warehouse depósito por depósito.\n\n"
                f"{details}"
            )
        )

    @staticmethod
    def _set_text(widget, value):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", value)
        widget.configure(state="disabled")
