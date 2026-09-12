import customtkinter as ctk
import json
from tkinter import messagebox
from app.services.sales_service import SalesService
from app.services.cash_service import CashService
from app.services.client_service import ClientService
from app.services.product_service import ProductService
from app.services.config_service import ConfigService
from app.services.audit_service import AuditService
from app.services.recovery_service import RecoveryService


class SalesView(ctk.CTkFrame):
    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self.cart = []
        self.selected_index = None
        self.sale_sessions = {}
        self.active_session_id = None
        self.next_session_number = 1

        # Toda la pantalla de Ventas es desplazable.
        # Esto evita que el bloque de Cobro quede fuera de la pantalla
        # cuando se utiliza una resolución o escala de Windows más grande.
        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0
        )
        self.scroll.pack(fill="both", expand=True)

        header = ctk.CTkFrame(self.scroll, fg_color="transparent")
        header.pack(fill="x", pady=(0,10))

        ctk.CTkLabel(
            header,
            text="Ventas",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(side="left")

        self.total_card = ctk.CTkFrame(header, corner_radius=16, width=280, height=95)
        self.total_card.pack(side="right", padx=(12,0))
        self.total_card.pack_propagate(False)

        ctk.CTkLabel(
            self.total_card,
            text="TOTAL HASTA AHORA",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(pady=(14,4))

        self.total_label = ctk.CTkLabel(
            self.total_card,
            text="$ 0,00",
            font=ctk.CTkFont(size=30, weight="bold")
        )
        self.total_label.pack()

        session_bar = ctk.CTkFrame(self.scroll, corner_radius=12)
        session_bar.pack(fill="x", pady=(0,10))

        ctk.CTkLabel(
            session_bar,
            text="Ventas simultáneas",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=(12,8), pady=10)

        self.session_menu = ctk.CTkOptionMenu(
            session_bar,
            values=["Venta 1"],
            width=260,
            command=self.switch_sale_session
        )
        self.session_menu.pack(side="left", padx=6, pady=8)

        ctk.CTkButton(
            session_bar,
            text="+ Nueva venta",
            width=120,
            command=self.new_sale_session
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            session_bar,
            text="Poner en espera",
            width=135,
            command=self.hold_current_sale
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            session_bar,
            text="Cerrar venta activa",
            width=145,
            command=self.close_current_session
        ).pack(side="left", padx=6)

        self.open_sales_label = ctk.CTkLabel(
            session_bar,
            text="1 venta abierta"
        )
        self.open_sales_label.pack(side="right", padx=12)

        client_row = ctk.CTkFrame(self.scroll, fg_color="transparent")
        client_row.pack(fill="x", pady=(0,10))

        ctk.CTkLabel(
            client_row,
            text="Cliente",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left")

        self.client_var = ctk.StringVar(value="Consumidor final")
        self.client_display = ctk.CTkLabel(
            client_row,
            textvariable=self.client_var,
            width=280,
            anchor="w",
            font=ctk.CTkFont(size=14)
        )
        self.client_display.pack(side="left", padx=8)

        ctk.CTkButton(
            client_row,
            text="Buscar / seleccionar cliente",
            width=190,
            command=self.open_client_selector
        ).pack(side="left")

        ctk.CTkButton(
            client_row,
            text="Consumidor final",
            width=135,
            command=lambda: self.select_client(None, "Consumidor final")
        ).pack(side="left", padx=8)


        scan = ctk.CTkFrame(self.scroll, corner_radius=16)
        scan.pack(fill="x", pady=(0,10))

        ctk.CTkLabel(
            scan,
            text="Código de barras",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14,4))

        self.scan_entry = ctk.CTkEntry(scan)
        self.scan_entry.pack(fill="x", padx=16)
        self.scan_entry.bind("<Return>", lambda e: self.scan_code())

        self.scan_status = ctk.CTkLabel(
            scan,
            text="Estado: Esperando lectura..."
        )
        self.scan_status.pack(anchor="w", padx=16, pady=(6,10))

        btns = ctk.CTkFrame(scan, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=(0,12))

        ctk.CTkButton(
            btns,
            text="Agregar manualmente",
            command=self.open_manual_window
        ).pack(side="left")

        ctk.CTkButton(
            btns,
            text="Buscar en inventario",
            command=self.open_inventory_window
        ).pack(side="left", padx=8)

        cart = ctk.CTkFrame(self.scroll, corner_radius=16)
        cart.pack(fill="both", expand=True, pady=(0,10))

        ctk.CTkLabel(
            cart,
            text="Artículos de la venta",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14,8))

        self.cart_box = ctk.CTkTextbox(cart, height=230)
        self.cart_box.pack(fill="both", expand=True, padx=16)
        self.cart_box.bind("<Button-1>", self.select_cart_line)

        actions = ctk.CTkFrame(cart, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=12)

        ctk.CTkButton(
            actions,
            text="Editar cantidad",
            command=self.show_edit_quantity
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="Eliminar artículo",
            command=self.remove_selected
        ).pack(side="left", padx=8)

        self.edit_inline = ctk.CTkFrame(cart, fg_color="transparent")
        self.edit_qty = ctk.CTkEntry(
            self.edit_inline,
            placeholder_text="Nueva cantidad"
        )
        self.edit_qty.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            self.edit_inline,
            text="Aplicar",
            command=self.apply_edit_quantity
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            self.edit_inline,
            text="Cancelar",
            command=lambda:self.edit_inline.pack_forget()
        ).pack(side="left")

        checkout = ctk.CTkFrame(self.scroll, corner_radius=16)
        checkout.pack(fill="x", pady=(0,18))

        ctk.CTkLabel(
            checkout,
            text="Cobro",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left", padx=16, pady=16)

        ctk.CTkLabel(
            checkout,
            text="Elegí Concluir venta para abrir Efectivo, Tarjeta, Transferencia, Mercado Pago o Combinado.",
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            checkout,
            text="Concluir venta",
            width=190,
            height=44,
            command=self.open_payment_window
        ).pack(side="right", padx=(8,16), pady=12)

        ctk.CTkButton(
            checkout,
            text="Cancelar venta",
            width=150,
            command=self.cancel_sale
        ).pack(side="right", padx=8, pady=12)

        ctk.CTkButton(
            checkout,
            text="Reimprimir tickets",
            width=160,
            command=self.open_reprint_window
        ).pack(side="right", padx=8, pady=12)
        self.load_suspended_sales()
        if not self.sale_sessions:
            self.new_sale_session(initial=True)
        self.refresh_clients()
        self.scan_entry.focus_set()

    def session_label(self, session_id):
        session = self.sale_sessions[session_id]
        total = sum(item.get("subtotal", 0) for item in session["cart"])
        client = session.get("client", "Consumidor final")
        state = "EN ESPERA" if session.get("held") else "ACTIVA"
        return f"Venta {session['number']} | {client} | ${total:,.2f} | {state}"

    def save_current_session_state(self):
        if self.active_session_id is None or self.active_session_id not in self.sale_sessions:
            return
        session = self.sale_sessions[self.active_session_id]
        session["cart"] = [dict(item) for item in self.cart]
        session["client"] = self.client_var.get() if hasattr(self, "client_var") else session.get("client", "Consumidor final")
        session["client_id"] = getattr(self, "selected_client_db_id", session.get("client_id"))

    def refresh_session_menu(self):
        if not self.sale_sessions:
            return
        values = [self.session_label(sid) for sid in self.sale_sessions]
        self.session_menu.configure(values=values)
        if self.active_session_id in self.sale_sessions:
            self.session_menu.set(self.session_label(self.active_session_id))
        count = len(self.sale_sessions)
        self.open_sales_label.configure(text=f"{count} venta{'s' if count != 1 else ''} abierta{'s' if count != 1 else ''}")

    def new_sale_session(self, initial=False):
        if not initial:
            self.save_current_session_state()
        session_id = f"local-{self.next_session_number}"
        self.sale_sessions[session_id] = {
            "number": self.next_session_number,
            "cart": [],
            "client": "Consumidor final",
            "client_id": None,
            "held": False,
            "db_id": None,
        }
        self.next_session_number += 1
        self.active_session_id = session_id
        self.cart = []
        self.selected_index = None
        if hasattr(self, "client_var"):
            self.selected_client_db_id = None
            self.client_var.set("Consumidor final")
        if hasattr(self, "cart_box"):
            self.refresh_cart()
        self.refresh_session_menu()
        if hasattr(self, "scan_status"):
            self.scan_status.configure(text="Estado: Nueva venta lista para cargar artículos.")

    def switch_sale_session(self, selected_label):
        self.save_current_session_state()
        target = None
        for sid in self.sale_sessions:
            if self.session_label(sid) == selected_label:
                target = sid
                break
        if target is None:
            return
        self.active_session_id = target
        session = self.sale_sessions[target]
        session["held"] = False
        self.cart = [dict(item) for item in session["cart"]]
        self.selected_index = None
        self.selected_client_db_id = session.get("client_id")
        self.client_var.set(session.get("client", "Consumidor final"))
        self.refresh_cart()
        self.refresh_session_menu()
        self.scan_status.configure(text=f"Estado: Continuando Venta {session['number']}.")
        self.scan_entry.focus_set()

    def hold_current_sale(self):
        if self.active_session_id is None:
            return
        self.save_current_session_state()
        session = self.sale_sessions[self.active_session_id]
        if not session["cart"]:
            messagebox.showwarning("Venta vacía", "Agregá algún artículo antes de ponerla en espera.")
            return
        session["held"] = True
        session["db_id"] = (
            SalesService.save_suspended_sale(
                self.user["id"],
                session
            )
        )
        AuditService.log(self.user, "SUSPENDER_VENTA", "Ventas", f"Venta temporal {session['number']}")
        self.refresh_session_menu()
        self.new_sale_session()

    def close_current_session(self):
        if self.active_session_id is None:
            return
        self.save_current_session_state()
        session = self.sale_sessions[self.active_session_id]
        if session["cart"]:
            if not messagebox.askyesno("Cerrar venta", "Esta venta tiene artículos. ¿Deseás descartarla?"):
                return
        if session.get("db_id"):

            SalesService.delete_suspended_sale(
                session["db_id"]
            )
        del self.sale_sessions[self.active_session_id]
        if not self.sale_sessions:
            self.new_sale_session(initial=True)
            return
        self.active_session_id = next(iter(self.sale_sessions))
        session = self.sale_sessions[self.active_session_id]
        self.cart = [dict(item) for item in session["cart"]]
        self.selected_client_db_id = session.get("client_id")
        self.client_var.set(session.get("client", "Consumidor final"))
        self.refresh_cart()
        self.refresh_session_menu()

    def load_suspended_sales(self):
        rows = (
            SalesService.load_suspended_sales(
                self.user["id"]
            )
        )
        for row in rows:

            sid = f"db-{row['id']}"

            self.sale_sessions[sid] = {

                "number":
                self.next_session_number,

                "cart":
                row["cart"],

                "client":
                row["client"]
                or "Consumidor final",

                "held":
                True,

                "db_id":
                row["id"]
            }

            self.next_session_number += 1
        if self.sale_sessions:
            self.active_session_id = next(iter(self.sale_sessions))
            session = self.sale_sessions[self.active_session_id]
            session["held"] = False
            self.cart = [dict(item) for item in session["cart"]]
            self.selected_client_db_id = session.get("client_id")
            self.client_var.set(session.get("client", "Consumidor final"))
            self.refresh_cart()
            self.refresh_session_menu()

    def persist_all_sessions(self, create_recovery=True):
        self.save_current_session_state()
        saved = 0
        for session in self.sale_sessions.values():
            if not session.get("cart"):
                continue
            session["db_id"] = (
                SalesService.save_suspended_sale(
                    self.user["id"],
                    session
                )
            )
            session["held"] = True
            saved += 1
        if create_recovery and saved:
            RecoveryService.create_pending_session(
                self.user["id"],
                "ventas",
                "Ventas guardadas antes de reiniciar",
                f"{saved} venta(s) disponible(s) para continuar",
                str(saved)
            )
        return saved

    def refresh_clients(self):
        current_id = getattr(
            self,
            "selected_client_db_id",
            None
        )

        if current_id is None:
            self.client_var.set(
                "Consumidor final"
            )
            return

        client = ClientService.get_by_id(
            current_id
        )

        if client and client.get("activo"):
            self.client_var.set(
                client["nombre"]
            )
        else:
            self.select_client(
                None,
                "Consumidor final"
            )

    def select_client(self, client_id, name):
        self.selected_client_db_id = client_id
        self.client_var.set(name or "Consumidor final")
        if self.active_session_id in self.sale_sessions:
            self.sale_sessions[self.active_session_id]["client"] = self.client_var.get()
            self.sale_sessions[self.active_session_id]["client_id"] = client_id
        self.refresh_session_menu()

    def selected_client_id(self):
        return getattr(self, "selected_client_db_id", None)

    def open_client_selector(self):
        win = ctk.CTkToplevel(self)
        win.title("Buscar cliente")
        win.geometry("780x560")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ctk.CTkLabel(
            win,
            text="Buscar y seleccionar cliente",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=16, pady=(16,8))

        ctk.CTkLabel(
            win,
            text="Filtrá por nombre, DNI o CUIT.",
        ).pack(anchor="w", padx=16, pady=(0,6))

        search = ctk.CTkEntry(
            win,
            placeholder_text="Nombre, DNI o CUIT"
        )
        search.pack(fill="x", padx=16)

        box = ctk.CTkTextbox(win)
        box.pack(fill="both", expand=True, padx=16, pady=12)

        selected = {"id": None, "name": None}

        def refresh_results(*_):
            rows = ClientService.search(
                search.get().strip()
            )

            rows = [
                r for r in rows
                if r.get("activo")
            ]

            box.configure(state="normal")
            box.delete("1.0", "end")

            for row in rows:
                box.insert(
                    "end",
                    f"ID {row['id']} | {row['nombre']} | "
                    f"DNI/CUIT: {row.get('dni_cuit') or '-'} | "
                    f"Tel: {row.get('telefono') or '-'} | "
                    f"Email: {row.get('email') or '-'}\n"
                )

            box.configure(state="disabled")

        def select_line(event):
            idx = box.index(f"@{event.x},{event.y} linestart")
            line = box.get(idx, f"{idx} lineend")

            box.tag_remove("selected", "1.0", "end")

            if not line.startswith("ID "):
                selected["id"] = None
                selected["name"] = None
                return

            try:
                selected["id"] = int(
                    line.split("|")[0]
                    .replace("ID", "")
                    .strip()
                )

                selected["name"] = (
                    line.split("|")[1]
                    .strip()
                )

            except Exception:
                selected["id"] = None
                selected["name"] = None
                return

            line_no = int(float(idx))

            box.tag_add(
                "selected",
                f"{line_no}.0",
                f"{line_no}.end"
            )

            box.tag_config(
                "selected",
                background="#3b4a5a"
            )

        def accept(event=None):
            if not selected["id"]:
                messagebox.showwarning(
                    "Seleccionar cliente",
                    "Seleccioná un cliente de la lista.",
                    parent=win
                )
                return
            self.select_client(selected["id"], selected["name"])
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()

        def create_client():
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()
            app = self.winfo_toplevel()
            if hasattr(app, "show_view"):
                app.show_view("clientes")
                messagebox.showinfo(
                    "Nuevo cliente",
                    "Creá el cliente en esta pestaña. Luego volvé a Ventas y buscálo.",
                    parent=app
                )

        box.bind("<Button-1>", select_line)
        box.bind("<Double-Button-1>", accept)
        search.bind("<KeyRelease>", refresh_results)
        win.bind("<Return>", accept)

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(fill="x", padx=16, pady=(0,16))

        ctk.CTkButton(
            buttons,
            text="Cliente no encontrado: crear nuevo",
            command=create_client
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Usar consumidor final",
            command=lambda: (
                self.select_client(None, "Consumidor final"),
                win.destroy()
            )
        ).pack(side="right", padx=8)

        ctk.CTkButton(
            buttons,
            text="Seleccionar cliente",
            command=accept
        ).pack(side="right")

        refresh_results()
        search.focus_set()

        try:
            return int(value.split("|")[0].strip())
        except Exception:
            return None

    def refresh(self):
        """Actualiza Ventas cada vez que se vuelve a abrir la pestaña."""
        self.refresh_clients()
        self.refresh_cart()
        app = self.winfo_toplevel()
        if hasattr(app, "refresh_global_cash_badge"):
            app.refresh_global_cash_badge()

    def open_manual_window(self, preset_barcode=""):
        win = ctk.CTkToplevel(self)
        win.title("Agregar producto inexistente")
        win.geometry("520x620")
        win.minsize(480, 520)
        win.transient(self.winfo_toplevel())
        win.grab_set()

        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            scroll,
            text="Agregar producto inexistente",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=8, pady=(8,14))

        fields = {}

        def add_field(label, key, initial=""):
            ctk.CTkLabel(scroll, text=label).pack(anchor="w", padx=8, pady=(8,4))
            entry = ctk.CTkEntry(scroll)
            entry.pack(fill="x", padx=8)
            if initial:
                entry.insert(0, initial)
            fields[key] = entry
            return entry

        desc = add_field("Descripción", "descripcion")
        add_field("Cantidad", "cantidad")

        ctk.CTkLabel(scroll, text="Unidad").pack(anchor="w", padx=8, pady=(8,4))
        units = ProductService.get_units()
        unit = ctk.CTkOptionMenu(scroll, values=units or ["unidad"])
        unit.pack(fill="x", padx=8)

        add_field("Precio unitario", "precio")
        add_field("Código de barras", "barcode", preset_barcode)

        ctk.CTkLabel(
            scroll,
            text="Este artículo se agregará a la venta como producto temporal y luego aparecerá en Tareas para incorporarlo al stock.",
            wraplength=430,
            justify="left"
        ).pack(anchor="w", padx=8, pady=(14,8))

        buttons = ctk.CTkFrame(scroll, fg_color="transparent")
        buttons.pack(fill="x", padx=8, pady=18)

        def accept():
            try:
                qty = float(fields["cantidad"].get().replace(",", "."))
                price = float(fields["precio"].get().replace(",", "."))
            except ValueError:
                messagebox.showwarning(
                    "Datos inválidos",
                    "Cantidad y precio deben ser valores numéricos.",
                    parent=win
                )
                return

            description = fields["descripcion"].get().strip()
            if not description:
                messagebox.showwarning(
                    "Falta descripción",
                    "Ingresá una descripción para el artículo.",
                    parent=win
                )
                return

            self.cart.append({
                "producto_id": None,
                "descripcion": description,
                "cantidad": qty,
                "unidad": unit.get(),
                "precio_unitario": price,
                "subtotal": qty * price,
                "temporal": 1,
                "codigo_barras": fields["barcode"].get().strip() or None,
            })

            self.refresh_cart()
            win.grab_release()
            win.destroy()
            self.scan_status.configure(
                text=f"Estado: Artículo temporal agregado: {description}"
            )
            self.scan_entry.focus_set()

        ctk.CTkButton(
            buttons,
            text="Aceptar / Agregar a la venta",
            command=accept
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=win.destroy
        ).pack(side="right")

        desc.focus_set()

    def open_inventory_window(self):
        win = ctk.CTkToplevel(self)
        win.title("Inventario")
        win.geometry("850x560")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ctk.CTkLabel(
            win,
            text="Buscar en inventario",
            font=ctk.CTkFont(
                size=22,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=16,
            pady=(16, 8)
        )

        search = ctk.CTkEntry(
            win,
            placeholder_text="Buscar por descripción, código, código de barras o unidad"
        )
        search.pack(
            fill="x",
            padx=16
        )

        box = ctk.CTkTextbox(win)
        box.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=12
        )

        selected = {
            "id": None,
            "price": 0.0,
            "unit": "unidad",
            "name": ""
        }

        quantity_row = ctk.CTkFrame(
            win,
            fg_color="transparent"
        )

        quantity_row.pack(
            fill="x",
            padx=16,
            pady=(0, 8)
        )

        ctk.CTkLabel(
            quantity_row,
            text="Cantidad"
        ).pack(side="left")

        qty_entry = ctk.CTkEntry(
            quantity_row,
            width=120
        )

        qty_entry.pack(
            side="left",
            padx=8
        )

        qty_entry.insert(
            0,
            "1"
        )

        equivalent_label = ctk.CTkLabel(
            quantity_row,
            text="Equivalente: $ 0,00",
            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )
        )

        equivalent_label.pack(
            side="left",
            padx=12
        )

        def update_equivalent(*_):
            try:
                qty = float(
                    qty_entry.get().replace(",", ".")
                )
            except Exception:
                qty = 0.0

            equivalent_label.configure(
                text=f"Equivalente: $ {qty * selected['price']:,.2f}"
            )

        qty_entry.bind(
            "<KeyRelease>",
            update_equivalent
        )

        def refresh(*_):
            rows = ProductService.search_sales_products(
                search.get().strip()
            )

            box.configure(state="normal")
            box.delete("1.0", "end")

            for r in rows:
                box.insert(
                    "end",
                    f"ID {r['id']} | "
                    f"{r['nombre']} | "
                    f"{r['unidad']} | "
                    f"$ {r['precio_venta']:.2f} | "
                    f"Cód {r['codigo'] or '-'} | "
                    f"CB {r['codigo_barras'] or '-'}\n"
                )

            box.configure(state="disabled")

        def select_line(event):
            idx = box.index(
                f"@{event.x},{event.y} linestart"
            )

            line = box.get(
                idx,
                f"{idx} lineend"
            )

            box.tag_remove(
                "selected",
                "1.0",
                "end"
            )

            if not line.startswith("ID "):
                selected["id"] = None
                return

            try:
                selected["id"] = int(
                    line.split("|")[0]
                    .replace("ID", "")
                    .strip()
                )
            except Exception:
                selected["id"] = None
                return

            product = ProductService.get_by_id(
                selected["id"]
            )

            if product:
                selected["name"] = product["nombre"]
                selected["unit"] = product["unidad"]
                selected["price"] = product["precio_venta"]

            line_no = int(float(idx))

            box.tag_add(
                "selected",
                f"{line_no}.0",
                f"{line_no}.end"
            )

            box.tag_config(
                "selected",
                background="#3b4a5a"
            )

            update_equivalent()

        def add_selected(event=None):
            pid = selected["id"]

            if not pid:
                messagebox.showwarning(
                    "Seleccionar",
                    "Seleccioná un producto del listado."
                )
                return

            try:
                qty = float(
                    qty_entry.get().replace(",", ".")
                )
            except Exception:
                messagebox.showwarning(
                    "Cantidad",
                    "Ingresá una cantidad válida."
                )
                return

            if qty <= 0:
                messagebox.showwarning(
                    "Cantidad",
                    "La cantidad debe ser mayor que cero."
                )
                return

            product = ProductService.get_by_id(
                pid
            )

            if not product:
                messagebox.showwarning(
                    "Producto",
                    "El producto ya no existe."
                )
                return

            accumulated = sum(
                item["cantidad"]
                for item in self.cart
                if item.get("producto_id") == product["id"]
            )
            stock_check = ProductService.validate_stock(
                product["id"], accumulated + qty
            )
            if not stock_check["available"]:
                messagebox.showwarning(
                    "Stock",
                    "No hay stock suficiente para la cantidad solicitada."
                )
                return

            self.cart.append({
                "producto_id": product["id"],
                "descripcion": product["nombre"],
                "cantidad": qty,
                "unidad": product["unidad"],
                "precio_unitario": product["precio_venta"],
                "subtotal": qty * product["precio_venta"],
                "temporal": 0,
                "codigo_barras": product["codigo_barras"],
            })

            self.refresh_cart()

            win.destroy()

            self.scan_entry.focus_set()

        search.bind(
            "<KeyRelease>",
            refresh
        )

        box.bind(
            "<Button-1>",
            select_line
        )

        box.bind(
            "<Double-Button-1>",
            add_selected
        )

        win.bind(
            "<Return>",
            add_selected
        )

        buttons = ctk.CTkFrame(
            win,
            fg_color="transparent"
        )

        buttons.pack(
            fill="x",
            padx=16,
            pady=(0, 16)
        )

        ctk.CTkButton(
            buttons,
            text="Agregar seleccionado",
            command=add_selected
        ).pack(
            side="right"
        )

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=win.destroy
        ).pack(
            side="right",
            padx=8
        )

        refresh()

        search.focus_set()

    def select_cart_line(self,event):
        idx = self.cart_box.index(f"@{event.x},{event.y} linestart")
        line_number = int(float(idx))
        self.selected_index = line_number - 1 if 1 <= line_number <= len(self.cart) else None

        self.cart_box.tag_remove("selected", "1.0", "end")
        if self.selected_index is not None:
            self.cart_box.tag_add("selected", f"{line_number}.0", f"{line_number}.end")
            self.cart_box.tag_config("selected", background="#3b4a5a")

    def show_edit_quantity(self):
        if self.selected_index is None:
            messagebox.showwarning("Seleccionar","Seleccioná un artículo.")
            return
        self.edit_inline.pack(fill="x", padx=16, pady=(0,10))
        self.edit_qty.delete(0,"end")
        self.edit_qty.insert(0, str(self.cart[self.selected_index]["cantidad"]))

    def apply_edit_quantity(self):
        if self.selected_index is None:
            return
        try:
            qty = float(self.edit_qty.get().replace(",","."))
        except:
            messagebox.showwarning("Cantidad","Ingresá una cantidad válida.")
            return
        item = self.cart[self.selected_index]
        if item.get("producto_id"):
            accumulated = sum(
                cart_item["cantidad"]
                for index, cart_item in enumerate(self.cart)
                if cart_item.get("producto_id") == item["producto_id"]
                and index != self.selected_index
            )
            stock_check = ProductService.validate_stock(
                item["producto_id"], accumulated + qty
            )
            if not stock_check["available"]:
                messagebox.showwarning(
                    "Stock",
                    "No hay stock suficiente para la cantidad solicitada."
                )
                return
        self.cart[self.selected_index]["cantidad"] = qty
        self.cart[self.selected_index]["subtotal"] = qty * self.cart[self.selected_index]["precio_unitario"]
        self.edit_inline.pack_forget()
        self.refresh_cart()

    def remove_selected(self):
        if self.selected_index is None:
            messagebox.showwarning("Seleccionar","Seleccioná un artículo.")
            return
        self.cart.pop(self.selected_index)
        self.selected_index = None
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_box.configure(state="normal")
        self.cart_box.delete("1.0","end")
        total = 0
        for i,it in enumerate(self.cart,1):
            total += it["subtotal"]
            self.cart_box.insert(
                "end",
                f"{i}. {'TEMP' if it['temporal'] else 'STOCK'} | "
                f"{it['descripcion']} | {it['cantidad']:.3f} {it['unidad']} | "
                f"$ {it['precio_unitario']:.2f} | Subtotal $ {it['subtotal']:.2f}\n"
            )
        self.cart_box.configure(state="disabled")
        self.total_label.configure(text=f"$ {total:,.2f}")
        if self.active_session_id in self.sale_sessions:
            self.sale_sessions[self.active_session_id]["cart"] = [dict(item) for item in self.cart]
            if hasattr(self, "client_var"):
                self.sale_sessions[self.active_session_id]["client"] = self.client_var.get()
            self.refresh_session_menu()

    def cancel_sale(self):
        if not self.cart:
            return
        if not messagebox.askyesno("Cancelar venta", "¿Deseás vaciar solamente la venta activa?"):
            return
        self.cart.clear()
        self.selected_index = None
        if self.active_session_id in self.sale_sessions:
            session = self.sale_sessions[self.active_session_id]
            session["cart"] = []
            if session.get("db_id"):
                SalesService.delete_suspended_sale(
                    session["db_id"]
                )
                session["db_id"] = None
                session["held"] = False
        self.refresh_cart()
        self.scan_status.configure(text="Estado: Venta activa vaciada. Esperando lectura...")
        self.scan_entry.focus_set()
        search.bind("<KeyRelease>", refresh)

        box.bind("<Button-1>", select_line)

        box.bind("<Double-Button-1>", add_selected)

        win.bind("<Return>", add_selected)

        buttons = ctk.CTkFrame(
            win,
            fg_color="transparent"
        )
        buttons.pack(
            fill="x",
            padx=16,
            pady=(0,16)
        )

        ctk.CTkButton(
            buttons,
            text="Agregar seleccionado",
            command=add_selected
        ).pack(
            side="right"
        )

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=win.destroy
        ).pack(
            side="right",
            padx=8
        )

        refresh()

        search.focus_set()


    def open_payment_window(self):
        if not self.cart:
            messagebox.showwarning("Venta vacía", "Agregá artículos antes de cobrar.")
            return

        caja = CashService.current()
        if not caja:
            messagebox.showwarning("Caja cerrada", "Abrí caja antes de concluir la venta.")
            return

        total = sum(item["subtotal"] for item in self.cart)

        win = ctk.CTkToplevel(self)
        win.title("Cobrar venta")
        win.geometry("620x650")
        win.minsize(560, 560)
        win.transient(self.winfo_toplevel())
        win.grab_set()

        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            scroll,
            text="Cobrar venta",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10,4))

        ctk.CTkLabel(
            scroll,
            text=f"TOTAL A COBRAR: $ {total:,.2f}",
            font=ctk.CTkFont(size=28, weight="bold")
        ).pack(anchor="w", padx=10, pady=(0,16))

        ctk.CTkLabel(scroll, text="Forma de pago").pack(anchor="w", padx=10, pady=(6,4))

        payment = ctk.CTkOptionMenu(
            scroll,
            values=["Efectivo", "Tarjeta", "Transferencia", "Mercado Pago", "Combinado"],
            width=240
        )
        payment.set("Efectivo")
        payment.pack(anchor="w", padx=10)

        fields_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        fields_frame.pack(fill="x", padx=10, pady=10)

        state = {
            "entries": {},
            "combo_rows": [],
            "pending_cb": None,
            "change_label": None,
        }

        def field(label, key):
            ctk.CTkLabel(fields_frame, text=label).pack(anchor="w", pady=(7,3))
            e = ctk.CTkEntry(fields_frame)
            e.pack(fill="x")
            state["entries"][key] = e
            return e

        def rebuild_fields(selected):
            for widget in fields_frame.winfo_children():
                widget.destroy()

            state["entries"] = {}
            state["combo_rows"] = []
            state["pending_cb"] = None
            state["change_label"] = None

            if selected == "Efectivo":
                field("Dinero entregado", "entregado")

                change_label = ctk.CTkLabel(
                    fields_frame,
                    text="VUELTO: $ 0,00",
                    font=ctk.CTkFont(size=20, weight="bold")
                )
                change_label.pack(anchor="w", pady=(10,4))
                state["change_label"] = change_label

                def update_change(event=None):
                    try:
                        delivered = float(state["entries"]["entregado"].get().replace(",", "."))
                    except:
                        delivered = 0.0
                    change = delivered - total
                    state["change_label"].configure(
                        text=f"VUELTO: $ {max(change,0):,.2f}"
                    )

                state["entries"]["entregado"].bind("<KeyRelease>", update_change)

            elif selected == "Tarjeta":
                field("Posnet / terminal", "posnet")
                field("Últimos 4 dígitos", "ultimos4")
                field("Cupón / lote", "cupon_lote")

                cb = ctk.CTkCheckBox(
                    fields_frame,
                    text="Asociar comprobante de Posnet después"
                )
                cb.pack(anchor="w", pady=10)
                state["pending_cb"] = cb

            elif selected == "Transferencia":
                field("Número / referencia de transferencia", "referencia")
                field("Banco o billetera", "banco")
                field("Nombre del pagador", "pagador")
                field("CUIT / DNI", "documento")

            elif selected == "Mercado Pago":
                field("Número de operación", "referencia")
                field("Nombre del pagador", "pagador")

            elif selected == "Combinado":
                ctk.CTkLabel(
                    fields_frame,
                    text="Hasta 3 medios de pago. La suma debe coincidir con el total."
                ).pack(anchor="w", pady=(4,8))

                for i in range(3):
                    ctk.CTkLabel(
                        fields_frame,
                        text=f"Medio #{i+1}"
                    ).pack(anchor="w", pady=(8,3))

                    row = ctk.CTkFrame(fields_frame, fg_color="transparent")
                    row.pack(fill="x")

                    medium = ctk.CTkOptionMenu(
                        row,
                        values=["Efectivo", "Tarjeta", "Transferencia", "Mercado Pago"],
                        width=180
                    )
                    medium.pack(side="left", padx=(0,8))

                    amount = ctk.CTkEntry(row, placeholder_text="Importe")
                    amount.pack(side="left", fill="x", expand=True)

                    state["combo_rows"].append((medium, amount))

        payment.configure(command=rebuild_fields)
        rebuild_fields("Efectivo")

        buttons = ctk.CTkFrame(scroll, fg_color="transparent")
        buttons.pack(fill="x", padx=10, pady=18)

        def confirm_payment():
            medio = payment.get()
            payments = []

            if medio == "Combinado":
                paid = 0.0

                for medium_widget, amount_widget in state["combo_rows"]:
                    value = amount_widget.get().strip()
                    if not value:
                        continue

                    try:
                        amount = float(value.replace(",", "."))
                    except ValueError:
                        messagebox.showwarning(
                            "Importe inválido",
                            "Revisá los importes del pago combinado.",
                            parent=win
                        )
                        return

                    if amount <= 0:
                        continue

                    paid += amount
                    payments.append({
                        "medio": medium_widget.get(),
                        "importe": amount,
                    })

                if abs(paid - total) > 0.01:
                    messagebox.showerror(
                        "Pago incompleto",
                        f"Total de la venta: $ {total:,.2f}\n"
                        f"Pagos cargados: $ {paid:,.2f}\n"
                        f"Diferencia: $ {total-paid:,.2f}",
                        parent=win
                    )
                    return

            else:
                p = {
                    "medio": medio,
                    "importe": total,
                }

                for key, entry in state["entries"].items():
                    p[key] = entry.get().strip()

                if medio == "Efectivo":
                    try:
                        delivered = float(p.get("entregado","").replace(",", "."))
                    except:
                        messagebox.showwarning(
                            "Efectivo",
                            "Ingresá el dinero entregado.",
                            parent=win
                        )
                        return

                    if delivered < total:
                        messagebox.showerror(
                            "Efectivo insuficiente",
                            f"Entregado: $ {delivered:,.2f}\nTotal: $ {total:,.2f}",
                            parent=win
                        )
                        return

                    p["referencia"] = f"Entregado {delivered:.2f} | Vuelto {delivered-total:.2f}"

                if medio == "Tarjeta":
                    p["comprobante_pendiente"] = (
                        1 if state["pending_cb"] and state["pending_cb"].get() else 0
                    )

                payments.append(p)

            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()
            self.update_idletasks()

            # La ventana de cobro se cierra antes de abrir el diálogo de ticket.
            # Esto evita dos grab_set simultáneos, que bloqueaban la interfaz.
            self.after(50, lambda: self.save_sale(medio, payments, total))

        ctk.CTkButton(
            buttons,
            text="Confirmar pago y concluir venta",
            height=44,
            command=confirm_payment
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=win.destroy
        ).pack(side="right")

    def save_sale(self, medio, payments, total):
        try:
            self._save_sale_impl(medio, payments, total)
        except Exception as exc:
            messagebox.showerror(
                "No se pudo concluir la venta",
                f"Ocurrió un error al guardar la venta:\n\n{exc}"
            )
            AuditService.log(
                self.user,
                "ERROR_FINALIZAR_VENTA",
                "Ventas",
                str(exc)
            )

    def _save_sale_impl(self, medio, payments, total):
        caja = CashService.current()
        if not caja:
            messagebox.showwarning("Caja cerrada", "La caja ya no está abierta.")
            return

        result = SalesService.save_sale(
            user=self.user,
            client_id=self.selected_client_id(),
            cart=self.cart,
            payments=payments,
            medio=medio,
            total=total,
            caja=caja
        )

        numero = result["numero"]

        self.show_post_sale_dialog(numero, total, medio)

        completed_session = self.active_session_id
        completed_db_id = None
        if completed_session in self.sale_sessions:
            completed_db_id = self.sale_sessions[completed_session].get("db_id")
            del self.sale_sessions[completed_session]
        if completed_db_id:
            SalesService.delete_suspended_sale(
                completed_db_id
            )

        if self.sale_sessions:
            self.active_session_id = next(iter(self.sale_sessions))
            session = self.sale_sessions[self.active_session_id]
            session["held"] = False
            self.cart = [dict(item) for item in session["cart"]]
            self.selected_client_db_id = session.get("client_id")
            self.client_var.set(session.get("client", "Consumidor final"))
            self.selected_index = None
            self.refresh_cart()
            self.refresh_session_menu()
        else:
            self.new_sale_session(initial=True)
        self.scan_status.configure(text="Estado: Venta finalizada. Lista para continuar.")
        self.scan_entry.focus_set()


    def show_post_sale_dialog(self, numero, total, medio):
        win = ctk.CTkToplevel(self)
        win.title("Venta completada")
        win.geometry("500x430")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ctk.CTkLabel(
            win,
            text=f"VENTA N° {numero} COMPLETADA",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=(24,8))

        ctk.CTkLabel(
            win,
            text=f"Total: $ {total:,.2f}\nForma de pago: {medio}\nCliente: {self.client_var.get()}",
            font=ctk.CTkFont(size=16),
            justify="center"
        ).pack(pady=10)

        ctk.CTkLabel(
            win,
            text="¿Desea imprimir comprobante?",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(18,10))

        ctk.CTkButton(
            win,
            text="Imprimir ticket",
            width=220,
            command=lambda: self.choose_ticket_type(numero, win)
        ).pack(pady=6)

        ctk.CTkButton(
            win,
            text="No imprimir",
            width=220,
            command=win.destroy
        ).pack(pady=6)

    def choose_ticket_type(self, numero, parent):
        win = ctk.CTkToplevel(parent)
        win.title("Tipo de comprobante")
        win.geometry("460x330")
        win.transient(parent)
        win.grab_set()

        ctk.CTkLabel(
            win,
            text="¿Qué comprobante desea emitir?",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(26,16))

        ctk.CTkButton(
            win,
            text="Ticket NO FISCAL",
            width=260,
            command=lambda: self.prepare_non_fiscal_ticket(numero, win, parent)
        ).pack(pady=8)

        ctk.CTkButton(
            win,
            text="Comprobante / Factura FISCAL",
            width=260,
            command=lambda: self.mark_fiscal_pending(numero, win, parent)
        ).pack(pady=8)

        ctk.CTkButton(
            win,
            text="Cancelar",
            width=260,
            command=win.destroy
        ).pack(pady=8)

    def prepare_non_fiscal_ticket(self, numero, win, parent):
        ticket_data = SalesService.get_ticket_data(numero)
        sale = ticket_data["sale"]
        items = ticket_data["items"]

        lines = [
            f"VENTA N° {numero}",
            f"TOTAL: $ {sale['total']:.2f}",
            "TICKET NO FISCAL",
            "",
        ]

        for item in items:
            lines.append(
                f"{item['descripcion']} | {item['cantidad']:.3f} {item['unidad']} | ${item['subtotal']:.2f}"
            )

        ticket_text = "\n".join(lines)

        SalesService.mark_non_fiscal_ticket(
            numero,
            ConfigService.get("terminal_nombre", "CAJA-1")
        )

        preview = ctk.CTkToplevel(win)
        preview.title("Vista previa - Ticket no fiscal")
        preview.geometry("520x520")
        preview.transient(win)

        box = ctk.CTkTextbox(preview)
        box.pack(fill="both", expand=True, padx=12, pady=12)
        box.insert("1.0", ticket_text)
        box.configure(state="disabled")

        ctk.CTkLabel(
            preview,
            text="La impresión física con la K80 queda preparada para la próxima integración del driver/puerto configurado.",
            wraplength=470,
            justify="left"
        ).pack(padx=12, pady=(0,10))

        win.destroy()
        parent.destroy()

    def mark_fiscal_pending(self, numero, win, parent):
        SalesService.mark_fiscal_pending(numero, self.user)

        messagebox.showinfo(
            "Facturación",
            "La venta quedó marcada como pendiente de comprobante fiscal."
        )

        win.destroy()
        parent.destroy()


    def open_reprint_window(self):
        win = ctk.CTkToplevel(self)
        win.title("Reimprimir tickets")
        win.geometry("760x520")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ctk.CTkLabel(
            win,
            text="Tickets guardados",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=16, pady=(16,8))

        box = ctk.CTkTextbox(win)
        box.pack(fill="both", expand=True, padx=16, pady=8)

        is_owner = self.user.get("rol") == "dueno"
        rows = SalesService.get_ticket_history(is_owner)

        selected = {"id": None, "sale": None}

        for r in rows:
            box.insert(
                "end",
                f"ID {r['id']} | Venta N° {r['numero_venta']} | {r['tipo']} | "
                f"{'IMPRESO' if r['impreso'] else 'NO IMPRESO'} | "
                f"Creado {r['fecha_creacion']} | "
                f"Impresión {r['fecha_impresion'] or '-'} | "
                f"Terminal {r['terminal'] or '-'}\n"
            )

        def select_line(event):
            idx = box.index(f"@{event.x},{event.y} linestart")
            line = box.get(idx, f"{idx} lineend")
            box.tag_remove("selected","1.0","end")
            if not line.startswith("ID "):
                return
            selected["id"] = int(line.split("|")[0].replace("ID","").strip())
            selected["sale"] = int(line.split("|")[1].replace("Venta N°","").strip())
            line_no = int(float(idx))
            box.tag_add("selected",f"{line_no}.0",f"{line_no}.end")
            box.tag_config("selected",background="#3b4a5a")

        box.bind("<Button-1>", select_line)

        def reprint():
            if not selected["id"]:
                messagebox.showwarning("Seleccionar","Seleccioná un ticket.")
                return
            SalesService.reprint_ticket(
                selected["id"],
                ConfigService.get("terminal_nombre", "CAJA-1")
            )
            messagebox.showinfo(
                "Reimpresión",
                f"Ticket de la venta N° {selected['sale']} marcado como reimpreso."
            )
            win.destroy()

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(fill="x", padx=16, pady=(0,16))
        ctk.CTkButton(buttons,text="Reimprimir seleccionado",command=reprint).pack(side="right")
        ctk.CTkButton(buttons,text="Cerrar",command=win.destroy).pack(side="right",padx=8)
