import customtkinter as ctk
from tkinter import (
    messagebox
)

from app.services.lot_service import (
    LotService
)
from app.utils.formatters import format_qty


class LotsView(ctk.CTkFrame):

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

        ctk.CTkLabel(
            self,
            text="Lotes",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        self.selected_lot_id = None

        self.lots_box = ctk.CTkTextbox(
            self
        )

        self.lots_box.pack(
            fill="both",
            expand=True
        )

        self.lots_box.bind(
            "<Button-1>",
            self.select_lot
        )

        self.detail_box = ctk.CTkTextbox(
            self,
            height=120
        )

        self.detail_box.pack(
            fill="x",
            pady=(10, 0)
        )

        actions = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        actions.pack(
            fill="x",
            pady=(10, 0)
        )

        self.approve_button = ctk.CTkButton(
            actions,
            text="Aprobar",
            fg_color="#16A34A",
            hover_color="#15803D",
            command=self.approve_selected_lot
        )

        self.approve_button.pack(
            side="left",
            padx=(0, 8)
        )

        self.reject_button = ctk.CTkButton(
            actions,
            text="Rechazar",
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self.reject_selected_lot
        )

        self.reject_button.pack(
            side="left",
            padx=(0, 8)
        )

        self.block_button = ctk.CTkButton(
            actions,
            text="Bloquear",
            fg_color="#D97706",
            hover_color="#B45309",
            command=self.block_selected_lot
        )

        self.block_button.pack(
            side="left"
        )
        
        self.scrap_button = ctk.CTkButton(
            actions,
            text="SCRAP",
            fg_color="#7F1D1D",
            hover_color="#991B1B",
            command=self.scrap_selected_lot
        )

        self.scrap_button.pack(
            side="left",
            padx=(8,0)
        )

        self.refresh()

    def refresh(self):

        rows = (
            LotService.get_all()
        )

        self.lots_box.configure(
            state="normal"
        )

        self.lots_box.delete(
            "1.0",
            "end"
        )

        for row in rows:

            self.lots_box.insert(
                "end",
                (
                    f"{row['codigo']} | "
                    f"{row['producto']} | "
                    f"{format_qty(row['cantidad'])} | "
                    f"{row.get('estado_calidad','PENDIENTE')} | "
                    f"{row['fecha_creacion']}\n"
                )
            )

        self.lots_box.configure(
            state="disabled"
        )
        
        if hasattr(
            self,
            "detail_box"
        ):
            self.detail_box.configure(
                state="normal"
            )

            self.detail_box.delete(
                "1.0",
                "end"
            )

            self.detail_box.insert(
                "end",
                "Seleccione un lote."
            )

            self.detail_box.configure(
                state="disabled"
            )
        
    def select_lot(
        self,
        event
    ):
        idx = self.lots_box.index(
            f"@{event.x},{event.y} linestart"
        )
        self.lots_box.tag_remove(
            "selected_lot",
            "1.0",
            "end"
        )

        line_no = int(float(idx))

        self.lots_box.tag_add(
            "selected_lot",
            f"{line_no}.0",
            f"{line_no}.end"
        )

        self.lots_box.tag_config(
            "selected_lot",
            background="#3B4A5A"
        )

        line = self.lots_box.get(
            idx,
            f"{idx} lineend"
        )

        code = (
            line.split("|")[0]
            .strip()
        )

        lot = LotService.get_by_code(
            code
        )

        if not lot:
            return

        self.selected_lot_id = lot["id"]

        self.detail_box.configure(
            state="normal"
        )

        self.detail_box.delete(
            "1.0",
            "end"
        )

        self.detail_box.insert(
            "end",
            (
                f"Lote: {lot['codigo']}\n"
                f"Estado: "
                f"{lot.get('estado_calidad','PENDIENTE')}\n"
                f"Stock disponible: "
                f"{lot['stock_disponible']}\n"
                f"Usuario calidad: "
                f"{lot.get('usuario_calidad','-')}\n"
                f"Fecha calidad: "
                f"{lot.get('fecha_calidad','-')}\n"
                f"Motivo: "
                f"{lot.get('motivo_calidad','-')}\n"
                f"Observación: "
                f"{lot.get('observacion_calidad','')}"
            )
        )

        self.detail_box.configure(
            state="disabled"
        )


    def approve_selected_lot(self):
        if not self.selected_lot_id:
            return

        result = (
            self.ask_quality_observation(
                "Aprobar lote",
                False
            )
        )

        if not result["accepted"]:
            return

        LotService.approve_lot(
            self.selected_lot_id,
            self.user["usuario"],
            result["observation"],
            result["reason"]            
        )

        messagebox.showinfo(
            "Calidad",
            "Lote aprobado correctamente."
        )

        self.refresh()


    def reject_selected_lot(self):
        if not self.selected_lot_id:
            return

        result = (
            self.ask_quality_observation(
                "Rechazar lote",
                True
            )
        )

        if not result["accepted"]:
            return

        LotService.reject_lot(
            self.selected_lot_id,
            self.user["usuario"],
            result["observation"],
            result["reason"]
        )

        messagebox.showinfo(
            "Calidad",
            "Lote rechazado correctamente."
        )

        self.refresh()


    def block_selected_lot(self):
        if not self.selected_lot_id:
            return

        result = (
            self.ask_quality_observation(
                "Bloquear lote",
                True
            )
        )

        if not result["accepted"]:
            return

        LotService.block_lot(
            self.selected_lot_id,
            self.user["usuario"],
            result["observation"],
            result["reason"]
        )

        messagebox.showinfo(
            "Calidad",
            "Lote bloqueado correctamente."
        )

        self.refresh()
        
    def ask_quality_observation(
        self,
        action_name,
        require_observation=False
    ):
        dialog = ctk.CTkToplevel(
            self
        )

        dialog.title(
            f"Calidad - {action_name}"
        )

        dialog.geometry(
            "700x420"
        )

        dialog.transient(
            self.winfo_toplevel()
        )

        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text=f"Acción de Calidad: {action_name}",
            font=ctk.CTkFont(
                size=18,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=20,
            pady=(20,10)
        )

        ctk.CTkLabel(
            dialog,
            text=(
                "Ingrese la observación o motivo "
                "de la acción seleccionada."
            )
        ).pack(
            anchor="w",
            padx=20
        )

        ctk.CTkLabel(
            dialog,
            text="Motivo"
        ).pack(
            anchor="w",
            padx=20,
            pady=(10,0)
        )

        reason_menu = ctk.CTkOptionMenu(
            dialog,
            values=[
                "ENVASE",
                "CONTAMINACION",
                "TEMPERATURA",
                "PROCESO",
                "PESO",
                "ROTULADO",
                "ANALISIS_PENDIENTE",
                "OTRO"
            ]
        )

        reason_menu.pack(
            fill="x",
            padx=20,
            pady=(5,10)
        )

        observation = ctk.CTkTextbox(
            dialog,
            height=120
        )

        observation.pack(
            fill="x",
            padx=20,
            pady=(10,10)
        )

        result = {
            "accepted": False,
            "observation": "",
            "reason": ""
        }

        def confirm():
            value = (
                observation
                .get(
                    "1.0",
                    "end"
                )
                .strip()
            )

            if (
                require_observation
                and
                not value
            ):
                messagebox.showwarning(
                    "Observación requerida",
                    (
                        "Debe ingresar un motivo "
                        "para continuar."
                    )
                )
                return

            result["accepted"] = True
            result["observation"] = value
            result["reason"] = reason_menu.get()

            dialog.destroy()

        buttons = ctk.CTkFrame(
            dialog,
            fg_color="transparent"
        )

        buttons.pack(
            fill="x",
            padx=20,
            pady=(0,20)
        )

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=dialog.destroy
        ).pack(
            side="right",
            padx=(8,0)
        )

        ctk.CTkButton(
            buttons,
            text="Confirmar",
            fg_color="#16A34A",
            hover_color="#15803D",
            command=confirm
        ).pack(
            side="right"
        )

        dialog.wait_window()

        return result

    def scrap_selected_lot(self):

        if not self.selected_lot_id:
            return

        result = (
            self.ask_quality_observation(
                "SCRAP de lote",
                True
            )
        )

        if not result["accepted"]:
            return

        LotService.scrap_lot(
            self.selected_lot_id,
            self.user["usuario"],
            result["observation"]
        )

        messagebox.showinfo(
            "SCRAP",
            "Lote descartado correctamente."
        )

        self.refresh()