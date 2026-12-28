import customtkinter as ctk
from tkinter import messagebox
from app.services.cash_service import CashService
from app.services.config_service import ConfigService
from app.utils.formatters import format_money

class CashView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color="transparent")
        self.user=user

        ctk.CTkLabel(
            self,
            text="Caja",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0,10))

        self.content=ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True)

        self.build_closed_panel()
        self.build_open_panel()
        self.refresh()

    def build_closed_panel(self):
        self.closed=ctk.CTkFrame(self.content,corner_radius=16)

        ctk.CTkLabel(
            self.closed,
            text="Apertura de caja",
            font=ctk.CTkFont(size=20,weight="bold")
        ).pack(anchor="w",padx=18,pady=(18,10))

        ctk.CTkLabel(self.closed,text="Importe inicial").pack(anchor="w",padx=18,pady=(8,4))
        self.open_amount=ctk.CTkEntry(self.closed)
        self.open_amount.pack(fill="x",padx=18)

        ctk.CTkLabel(self.closed,text="Concepto").pack(anchor="w",padx=18,pady=(8,4))
        self.open_concept=ctk.CTkEntry(self.closed)
        self.open_concept.pack(fill="x",padx=18)
        self.open_concept.insert(0,"Aporte inicial")

        ctk.CTkLabel(self.closed,text="Medio").pack(anchor="w",padx=18,pady=(8,4))
        self.open_medium=ctk.CTkOptionMenu(
            self.closed,
            values=["Efectivo","Transferencia","MercadoPago","Tarjeta","Combinado","Otro"]
        )
        self.open_medium.set("Efectivo")
        self.open_medium.pack(fill="x",padx=18)

        ctk.CTkButton(
            self.closed,
            text="Abrir caja",
            command=self.open_cash
        ).pack(anchor="w",padx=18,pady=18)

    def build_open_panel(self):
        self.opened=ctk.CTkFrame(self.content,corner_radius=16)

        self.status=ctk.CTkLabel(
            self.opened,
            text="Caja abierta",
            font=ctk.CTkFont(size=20,weight="bold")
        )
        self.status.pack(anchor="w",padx=18,pady=(18,4))

        self.alert = ctk.CTkLabel(
            self.opened,
            text="",
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.alert.pack(anchor="w", padx=18, pady=(0,10))

        actions=ctk.CTkFrame(self.opened,fg_color="transparent")
        actions.pack(fill="x",padx=18)

        self.action_type=ctk.CTkOptionMenu(
            actions,
            values=["Ingreso","Egreso"]
        )
        self.action_type.set("Ingreso")
        self.action_type.pack(side="left")

        self.action_amount=ctk.CTkEntry(actions,placeholder_text="Importe")
        self.action_amount.pack(side="left",fill="x",expand=True,padx=8)

        self.action_concept=ctk.CTkEntry(actions,placeholder_text="Concepto")
        self.action_concept.pack(side="left",fill="x",expand=True,padx=8)

        self.action_medium=ctk.CTkOptionMenu(
            actions,
            values=["Efectivo","Transferencia","MercadoPago","Tarjeta","Combinado","Otro"]
        )
        self.action_medium.set("Efectivo")
        self.action_medium.pack(side="left",padx=8)

        self.search_entry = ctk.CTkEntry(self.opened, placeholder_text="Buscar por concepto, medio o importe")
        self.search_entry.pack(fill="x", padx=18, pady=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda _event: self.refresh())

        self.filter_medium = ctk.CTkOptionMenu(
            self.opened,
            values=["Todos","Efectivo","Transferencia","MercadoPago","Tarjeta","Combinado","Otro"]
        )
        self.filter_medium.set("Todos")
        self.filter_medium.pack(fill="x", padx=18, pady=(0, 8))
        self.filter_medium.configure(command=lambda _value: self.refresh())

        ctk.CTkButton(
            actions,
            text="Registrar",
            command=self.register_action
        ).pack(side="left")

        self.box=ctk.CTkTextbox(self.opened)
        self.box.pack(fill="both",expand=True,padx=18,pady=12)

        close=ctk.CTkFrame(self.opened,fg_color="transparent")
        close.pack(fill="x",padx=18,pady=(0,18))

        self.close_declared=ctk.CTkEntry(close,placeholder_text="Saldo declarado al cierre")
        self.close_declared.pack(side="left",fill="x",expand=True)

        ctk.CTkButton(
            close,
            text="Cerrar caja",
            command=self.close_cash
        ).pack(side="left",padx=8)

    def open_cash(self):
        if not self.can_operate_cash():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para abrir caja."
            )
            return
        try:
            amount=float(self.open_amount.get().replace(",","."))
        except:
            messagebox.showwarning("Importe","Ingresá un importe válido.")
            return

        concept=self.open_concept.get().strip() or "Aporte inicial"
        medium=self.open_medium.get()

        CashService.open(self.user, amount, concept, medium)
        self.open_amount.delete(0,"end")
        self.refresh()

    def register_action(self):
        permissions = self.user.get(
            "permisos",
            {}
        )

        tipo_actual = (
            "ingreso"
            if self.action_type.get() == "Ingreso"
            else "egreso"
        )

        if (
            tipo_actual == "egreso"
            and self.user.get("rol") != "dueno"
            and not permissions.get(
                "puede_registrar_egresos",
                0
            )
        ):
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para registrar egresos."
            )
            return
        try:
            amount=float(self.action_amount.get().replace(",","."))
        except:
            messagebox.showwarning("Importe","Ingresá un importe válido.")
            return

        concept=self.action_concept.get().strip()
        if not concept:
            messagebox.showwarning("Concepto","Ingresá un concepto.")
            return

        tipo="ingreso" if self.action_type.get()=="Ingreso" else "egreso"
        medium=self.action_medium.get()

        if not CashService.register_action(
            self.user, amount, concept, tipo, medium
        ):
            return
        self.action_amount.delete(0,"end")
        self.action_concept.delete(0,"end")
        self.refresh()

    def close_cash(self):
        if not self.can_operate_cash():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para cerrar caja."
            )
            return
        try:
            declared=float(self.close_declared.get().replace(",","."))
        except:
            messagebox.showwarning("Cierre","Ingresá el saldo declarado.")
            return

        result=CashService.close(self.user, declared)
        if not result:
            return

        messagebox.showinfo(
            "Caja cerrada",
            f"Calculado: {format_money(result['calculado'])}\nDeclarado: {format_money(result['declarado'])}\nDiferencia: {format_money(result['diferencia'])}"
        )
        self.close_declared.delete(0,"end")
        self.refresh()

    def refresh(self):
        summary = CashService.get_summary()
        search_term = self.search_entry.get().strip().lower() if hasattr(self, "search_entry") else ""
        filter_medium = self.filter_medium.get() if hasattr(self, "filter_medium") else "Todos"

        self.closed.pack_forget()
        self.opened.pack_forget()

        if not summary:
            self.closed.pack(fill="x")
            return

        self.opened.pack(fill="both", expand=True)

        rows = summary["movements"]
        balance = summary["balance"]

        filtered_rows = []
        for r in rows:
            medium_value = str(r.get("medio") or "")
            normalized_medium = medium_value.strip()

            matches_text = not search_term or (
                search_term in (r.get("concepto") or "").lower()
                or search_term in normalized_medium.lower()
                or search_term in str(r.get("importe", "")).lower()
            )
            matches_medium = filter_medium == "Todos" or normalized_medium == filter_medium
            if matches_text and matches_medium:
                filtered_rows.append(r)

        self.status.configure(
            text=f"🔓 CAJA ABIERTA | Saldo actual: {format_money(balance)}",
            text_color="green"
        )

        low = float(ConfigService.get("caja_fondo_bajo", "5000"))
        target = float(ConfigService.get("caja_resto_objetivo", "20000"))

        if balance < low:
            self.alert.configure(
                text=f"⚠ CAJA CON FONDO BAJO | Objetivo de resto: {format_money(target)}",
                text_color="red"
            )
        elif balance < target:
            self.alert.configure(
                text=f"⚠ Resto de caja bajo | Objetivo: {format_money(target)}",
                text_color="orange"
            )
        else:
            self.alert.configure(
                text=f"✓ Resto de caja suficiente | Objetivo: {format_money(target)}",
                text_color="green"
            )

        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        for r in filtered_rows:
            sign = "+" if r["tipo"] == "ingreso" else "-"
            medio = r.get("medio") or "-"
            self.box.insert(
                "end",
                f"{r['fecha']} | {r['concepto']} | Medio: {medio} | {sign}{format_money(r['importe'])}\n"
            )
        self.box.configure(state="disabled")

    def can_operate_cash(self):

        if self.user.get("rol") == "dueno":
            return True

        return bool(
            self.user.get(
                "permisos",
                {}
            ).get(
                "puede_abrir_cerrar_caja",
                0
            )
        )