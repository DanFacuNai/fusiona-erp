import customtkinter as ctk

from tkinter import messagebox

from app.services.customer_account_service import (
    CustomerAccountService
)

from app.services.cash_service import (
    CashService
)
from app.utils.formatters import format_money


class CustomerAccountsView(ctk.CTkFrame):

    def __init__(
        self,
        master,
        user
    ):

        super().__init__(
            master,
            fg_color="transparent"
        )

        self.user = user

        self.selected_id = None

        ctk.CTkLabel(
            self,
            text="Cuentas Corrientes",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        self.search = ctk.CTkEntry(
            self,
            placeholder_text="Buscar cliente"
        )

        self.search.pack(fill="x")

        self.search.bind(
            "<KeyRelease>",
            lambda e: self.refresh()
        )

        self.box = ctk.CTkTextbox(
            self
        )

        self.box.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.box.bind(
            "<Button-1>",
            self.select_line
        )

        buttons = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        buttons.pack(fill="x")

        ctk.CTkButton(
            buttons,
            text="Registrar Cobro",
            command=self.register_payment
        ).pack(
            side="left"
        )

        ctk.CTkButton(
            buttons,
            text="Ver Movimientos",
            command=self.show_movements
        ).pack(
            side="left",
            padx=8
        )

        self.refresh()

    def refresh(self):

        rows = (
            CustomerAccountService
            .get_open_accounts()
        )

        search = (
            self.search.get()
            .strip()
            .lower()
        )

        self.box.configure(
            state="normal"
        )

        self.box.delete(
            "1.0",
            "end"
        )

        for row in rows:

            cliente = (
                row["cliente"]
                .lower()
            )

            if search:

                if search not in cliente:

                    continue

            self.box.insert(
                "end",
                f"ID {row['id']} | "
                f"{row['cliente']} | "
                f"Venta {row['venta_id']} | "
                f"Original {format_money(row['importe_original'])} | "
                f"Pagado {format_money(row['importe_pagado'])} | "
                f"Saldo {format_money(row['saldo_pendiente'])} | "
                f"{row['estado']}\n"
            )

        self.box.configure(
            state="disabled"
        )

    def select_line(
        self,
        event
    ):

        idx = self.box.index(
            f"@{event.x},{event.y} linestart"
        )

        line = self.box.get(
            idx,
            f"{idx} lineend"
        )

        self.box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        if not line.startswith(
            "ID "
        ):
            return

        try:

            self.selected_id = int(
                line.split("|")[0]
                .replace("ID", "")
                .strip()
            )

        except Exception:

            self.selected_id = None

            return

        line_no = int(
            float(idx)
        )

        self.box.tag_add(
            "selected",
            f"{line_no}.0",
            f"{line_no}.end"
        )

        self.box.tag_config(
            "selected",
            background="#3b4a5a"
        )

    def register_payment(self):
        if not self.can_manage_accounts():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para gestionar cuentas corrientes."
            )

            return

        if not self.selected_id:

            messagebox.showwarning(
                "Cuenta Corriente",
                "Seleccione una cuenta."
            )

            return

        account = (
            CustomerAccountService
            .get_by_id(
                self.selected_id
            )
        )

        payment_methods = [
            "Efectivo",
            "Transferencia",
            "MercadoPago",
            "Tarjeta",
            "Combinado"
        ]

        dialog = ctk.CTkToplevel(self)
        dialog.title("Registrar Cobro")
        dialog.geometry("430x390")
        dialog.transient(self)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text=(
                f"Saldo actual: "
                f"{format_money(account['saldo_pendiente'])}\n\n"
                f"Ingrese importe:"
            ),
            justify="left"
        ).pack(anchor="w", padx=18, pady=(18, 8))

        amount_var = ctk.StringVar(value="")
        amount_entry = ctk.CTkEntry(dialog, textvariable=amount_var)
        amount_entry.pack(fill="x", padx=18)

        ctk.CTkLabel(dialog, text="Medio de pago:").pack(anchor="w", padx=18, pady=(12, 4))
        medium_var = ctk.StringVar(value=payment_methods[0])
        medium_menu = ctk.CTkOptionMenu(dialog, values=payment_methods, variable=medium_var)
        medium_menu.pack(fill="x", padx=18)

        combined_container = ctk.CTkFrame(dialog, fg_color="transparent")
        combined_rows = []

        def add_combined_row():
            row = ctk.CTkFrame(combined_container, fg_color="#2a2f38", corner_radius=8)
            row.pack(fill="x", pady=(6, 0))

            ctk.CTkLabel(row, text="Medio", width=80, anchor="w").pack(side="left", padx=(10, 0), pady=8)
            medium_combo = ctk.CTkOptionMenu(
                row,
                values=["Efectivo", "Transferencia", "MercadoPago", "Tarjeta"],
                width=150
            )
            medium_combo.set("Efectivo")
            medium_combo.pack(side="left", padx=(8, 12), pady=8)

            ctk.CTkLabel(row, text="Monto", width=60, anchor="w").pack(side="left", padx=(0, 0), pady=8)
            amount_field = ctk.CTkEntry(row, placeholder_text="0.00", width=110)
            amount_field.pack(side="left", fill="x", expand=True, padx=(8, 10), pady=8)
            combined_rows.append({"medio": medium_combo, "importe": amount_field})

        def refresh_combined_visibility():
            if medium_var.get() == "Combinado":
                combined_container.pack(fill="x", padx=18, pady=(10, 0))
            else:
                combined_container.pack_forget()

        medium_var.trace_add("write", lambda *_args: refresh_combined_visibility())
        add_combined_row()
        add_combined_row()
        refresh_combined_visibility()

        def collect_combined_parts():
            parts = []
            for row in combined_rows:
                value = row["importe"].get().strip()
                if not value:
                    continue
                parts.append({
                    "medio": row["medio"].get(),
                    "importe": value
                })
            return parts

        def confirm():
            try:
                amount = float(amount_var.get().replace(",", "."))
            except Exception:
                messagebox.showwarning("Importe", "Importe inválido.")
                return

            if amount <= 0:
                return

            if amount > account["saldo_pendiente"]:
                messagebox.showwarning("Cobro", "El importe supera el saldo.")
                return

            caja = CashService.current()
            if not caja:
                messagebox.showwarning("Caja", "Debe abrir una caja.")
                return

            medium = medium_var.get()
            breakdown = None

            if medium == "Combinado":
                breakdown = collect_combined_parts()
                if not breakdown:
                    messagebox.showwarning("Cobro combinado", "Debe completar al menos un importe.")
                    return

                try:
                    normalized = CustomerAccountService.parse_combined_payment_breakdown(
                        breakdown,
                        amount
                    )
                except ValueError as exc:
                    messagebox.showwarning("Cobro combinado", str(exc))
                    return
            else:
                normalized = [{"medio": medium, "importe": amount}]

            CustomerAccountService.register_payment(
                self.user,
                self.selected_id,
                amount,
                medium,
                f"Cobro {medium}",
                breakdown=normalized if medium == "Combinado" else None
            )

            for part in normalized:
                CashService.register_action(
                    self.user,
                    part["importe"],
                    f"Cobro Cuenta Corriente {self.selected_id}",
                    "ingreso",
                    part["medio"]
                )

            messagebox.showinfo(
                "Cobro",
                f"Pago registrado con {medium}."
            )
            dialog.destroy()
            self.refresh()

        actions = ctk.CTkFrame(dialog, fg_color="transparent")
        actions.pack(fill="x", padx=18, pady=18)

        ctk.CTkButton(actions, text="Aceptar", command=confirm).pack(side="left", padx=(0, 8))
        ctk.CTkButton(actions, text="Cancelar", command=dialog.destroy).pack(side="left")

        amount_entry.focus_set()

    def can_manage_accounts(self):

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
                "puede_administrar_cuentas_corrientes",
                0
            )

        )

    def show_movements(self):

        if not self.selected_id:

            return

        rows = (
            CustomerAccountService
            .get_movements(
                self.selected_id
            )
        )

        win = ctk.CTkToplevel(
            self
        )

        win.title(
            "Movimientos"
        )

        win.geometry(
            "700x400"
        )

        win.transient(
            self.winfo_toplevel()
        )

        win.lift()

        win.focus_force()

        win.after(
            50,
            lambda: win.attributes(
                "-topmost",
                True
            )
        )

        win.after(
            250,
            lambda: win.attributes(
                "-topmost",
                False
            )
        )

        box = ctk.CTkTextbox(
            win
        )

        box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        for row in rows:

            box.insert(
                "end",
                f"{row['fecha']} | "
                f"{format_money(row['importe'])} | "
                f"{row['medio_pago']} | "
                f"{row['usuario']}\n"
            )

        box.configure(
            state="disabled"
        )