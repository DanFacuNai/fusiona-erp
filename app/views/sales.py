from re import search

import customtkinter as ctk
import json
from tkinter import TclError, messagebox
from app.services.sales_service import SalesService
from app.services.cash_service import CashService
from app.services.client_service import ClientService
from app.services.product_service import ProductService
from app.services.config_service import ConfigService
from app.services.audit_service import AuditService
from app.services.recovery_service import RecoveryService
from app.utils.formatters import format_money
from app.services.printing_service import PrintingService


class SalesView(ctk.CTkFrame):
    @staticmethod
    def format_qty(value):

        try:

            text = f"{float(value):.3f}"

            text = text.rstrip("0")

            text = text.rstrip(".")

            return text

        except Exception:

            return str(value)    

    @staticmethod
    def merge_cart_item(cart, product, qty):
        if not product or qty is None or float(qty) <= 0:
            return False

        qty = float(qty)
        product_id = product.get("id")

        if product_id is not None:
            for item in cart:
                if item.get("producto_id") == product_id and not item.get("temporal"):
                    item["cantidad"] = float(item.get("cantidad", 0)) + qty
                    item["subtotal"] = item["cantidad"] * float(item.get("precio_unitario", 0))
                    return True

        price = float(product.get("precio_venta", 0) or 0)
        cart.append({
            "producto_id": product_id,
            "descripcion": product.get("nombre") or "Producto",
            "cantidad": qty,
            "unidad": product.get("unidad") or "u",
            "precio_unitario": price,
            "subtotal": qty * price,
            "temporal": 0,
            "codigo_barras": product.get("codigo_barras"),
        })
        return True
    
    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self._shortcut_app = None
        self._shortcut_binding_id = None
        self.bind(
            "<Destroy>",
            self._cleanup_sales_shortcut,
            add="+"
        )
        self.cart = []
        self.selected_index = None
        self.sale_sessions = {}
        self.active_session_id = None
        self.next_session_number = 1

        # La vista de ventas debe poder scrollear para que no se oculten
        # los botones de acción en resoluciones pequeñas como 1366x768.
        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent"
        )

        self.scroll.pack(
            fill="both",
            expand=True
        )

        self.content = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent"
        )

        self.content.pack(
            fill="both",
            expand=True
        )

        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", pady=(0,10))

        ctk.CTkLabel(
            header,
            text="Ventas",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(side="left")
        
        payment_help = ctk.CTkLabel(
            header,
            text=(
                "Efectivo • Tarjeta • "
                "Transferencia • Mercado Pago • "
                "Combinado"
            ),
            font=ctk.CTkFont(size=11)
        )

        self.total_card = ctk.CTkFrame(
            header,
            corner_radius=16,
            width=280,
            height=95
        )

        self.total_card.pack(
            side="right",
            padx=(20, 0)
        )

        header_actions = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )

        header_actions.pack(
            side="right",
            padx=(10, 10)
        )

        payment_help.pack(
            side="right",
            padx=(20, 20)
        )


        ctk.CTkButton(
            header_actions,
            text="Cancelar venta",
            width=140,
            command=self.cancel_sale
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            header_actions,
            text="Concluir venta",
            width=170,
            height=44,
            fg_color="#16A34A",
            hover_color="#15803D",
            command=self.open_payment_window
        ).pack(
            side="left",
            padx=4
        )



        self.total_card.pack_propagate(False)

        ctk.CTkLabel(
            self.total_card,
            text="TOTAL HASTA AHORA",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(pady=(14, 4))

        self.total_label = ctk.CTkLabel(
            self.total_card,
            text="$ 0,00",
            font=ctk.CTkFont(size=30, weight="bold")
        )

        self.total_label.pack()


        session_bar = ctk.CTkFrame(self.content, corner_radius=12)
        session_bar.pack(fill="x", pady=(0,10))

        left_section = ctk.CTkFrame(session_bar, fg_color="transparent")
        left_section.pack(side="left", fill="x", expand=True, padx=(12, 8), pady=8)

        ctk.CTkLabel(
            left_section,
            text="Ventas simultáneas",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=(0,8), pady=6)

        self.session_menu = ctk.CTkOptionMenu(
            left_section,
            values=["Venta 1"],
            width=260,
            command=self.switch_sale_session
        )
        self.session_menu.pack(side="left", padx=6, pady=6)

        ctk.CTkButton(
            left_section,
            text="+ Nueva venta",
            width=120,
            command=self.new_sale_session
        ).pack(side="left", padx=6, pady=6)


        ctk.CTkButton(
            left_section,
            text="Cerrar venta activa",
            width=145,
            command=self.close_current_session
        ).pack(side="left", padx=6, pady=6)

        right_section = ctk.CTkFrame(session_bar, fg_color="transparent")
        right_section.pack(side="right", padx=(8, 12), pady=8)

        self.open_sales_label = ctk.CTkLabel(
            right_section,
            text="1 venta abierta"
        )
        self.open_sales_label.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            right_section,
            text="Reimprimir\nticket",
            width=120,
            height=40,
            command=self.open_reprint_window
        ).pack(side="left")

        client_row = ctk.CTkFrame(self.content, fg_color="transparent")
        client_row.pack(fill="x", pady=(0,10))
        
        from app.services.warehouse_service import (
            WarehouseService
        )

        warehouses = WarehouseService.get_active()

        self.warehouse_map = {
            f"{w['codigo']} - {w['nombre']}": w["id"]
            for w in warehouses
        }

        warehouse_values = list(
            self.warehouse_map.keys()
        )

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

        warehouse_controls = ctk.CTkFrame(
            client_row,
            fg_color="transparent"
        )
        warehouse_controls.pack(side="right")

        ctk.CTkLabel(
            warehouse_controls,
            text="Depósito",
            font=ctk.CTkFont(
                size=14,
                weight="bold"
            )
        ).pack(side="left")

        self.warehouse_menu = ctk.CTkOptionMenu(
            warehouse_controls,
            values=warehouse_values or [""]
        )
        self.warehouse_menu.pack(
            side="left",
            padx=(8, 0)
        )
        if warehouse_values:
            self.warehouse_menu.set(
                warehouse_values[0]
            )
        self.warehouse_menu.configure(
            command=lambda _: self.refresh_selected_item_panel()
        )

        scan = ctk.CTkFrame(self.content, corner_radius=16)
        scan.pack(fill="x", pady=(0,10))

        ctk.CTkLabel(
            scan,
            text="Buscar por CÓDIGO DE BARRAS o NOMBRE DE PRODUCTO",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=16, pady=(14,4))

        self.scan_entry = ctk.CTkEntry(scan)
        self.scan_entry.pack(
            fill="x",
            padx=16
        )

        self.scan_entry.bind(
            "<Return>",
            self.scan_code
        )

        self.scan_status = ctk.CTkLabel(
            scan,
            text="Estado: Esperando lectura..."
        )

        self.scan_status.pack(
            anchor="w",
            padx=16,
            pady=(6, 10)
        )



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

        cart = ctk.CTkFrame(
            self.content,
            corner_radius=16
        )

        cart.pack(
            fill="both",
            expand=True,
            pady=(0,10)
        )

        cart_columns = ctk.CTkFrame(
            cart,
            fg_color="transparent"
        )
        cart_columns.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=(0, 12)
        )
        cart_columns.grid_columnconfigure(
            0,
            weight=3,
            uniform="sale_cart_columns"
        )
        cart_columns.grid_columnconfigure(
            1,
            weight=1,
            uniform="sale_cart_columns"
        )
        cart_columns.grid_rowconfigure(0, weight=0)
        cart_columns.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            cart_columns,
            text="Artículos de la venta",
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 8),
            pady=(14, 8)
        )

        ctk.CTkLabel(
            cart_columns,
            text="ARTÍCULO SELECCIONADO",
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(
            row=0,
            column=1,
            sticky="w",
            padx=(20, 0),
            pady=(14, 8)
        )

        self.cart_box = ctk.CTkTextbox(
            cart_columns,
            height=180,
            font=("Consolas", 14)
        )
        self.cart_box.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(0, 8)
        )
        self.cart_box.bind("<Button-1>", self.select_cart_line)

        self.selected_item_panel = ctk.CTkFrame(
            cart_columns,
            fg_color="transparent"
        )
        self.selected_item_panel.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=(8, 0)
        )
        self.selected_item_panel.grid_propagate(False)

        self.selected_item_details = ctk.CTkFrame(
            self.selected_item_panel,
            fg_color="transparent"
        )
        self.selected_item_details.pack(
            fill="both",
            expand=True
        )

        self.selected_item_name = ctk.CTkLabel(
            self.selected_item_details,
            text="Nombre: -",
            anchor="w",
            justify="left",
            wraplength=220,
            height=36
        )
        self.selected_item_name.pack(fill="x", padx=12, pady=(0, 4))

        self.selected_item_code = ctk.CTkLabel(
            self.selected_item_details,
            text="Código: -",
            anchor="w",
            height=22
        )
        self.selected_item_code.pack(fill="x", padx=12, pady=2)

        self.selected_item_unit = ctk.CTkLabel(
            self.selected_item_details,
            text="Unidad: -",
            anchor="w",
            height=22
        )
        self.selected_item_unit.pack(fill="x", padx=12, pady=2)

        self.selected_item_warehouse = ctk.CTkLabel(
            self.selected_item_details,
            text="Depósito de salida: -",
            anchor="w",
            wraplength=220,
            height=36
        )
        self.selected_item_warehouse.pack(fill="x", padx=12, pady=2)

        self.selected_item_stock = ctk.CTkLabel(
            self.selected_item_details,
            text="Stock disponible: -",
            anchor="w",
            height=22
        )
        self.selected_item_stock.pack(fill="x", padx=12, pady=2)

        ctk.CTkLabel(
            self.selected_item_details,
            text="Cantidad en venta",
            anchor="w"
        ).pack(fill="x", padx=12, pady=(6, 2))

        self.edit_qty = ctk.CTkEntry(
            self.selected_item_details,
            placeholder_text="Cantidad"
        )
        self.edit_qty.pack(fill="x", padx=12, pady=(0, 8))
        self.edit_qty.configure(state="disabled")

        self.apply_item_changes_button = ctk.CTkButton(
            self.selected_item_details,
            text="Aplicar cambios",
            command=self.apply_edit_quantity
        )
        self.apply_item_changes_button.pack(
            fill="x",
            padx=12,
            pady=(0, 6)
        )

        self.remove_item_button = ctk.CTkButton(
            self.selected_item_details,
            text="Eliminar artículo",
            fg_color="#B91C1C",
            hover_color="#991B1B",
            command=self.remove_selected
        )
        self.remove_item_button.pack(
            fill="x",
            padx=12,
            pady=(0, 12)
        )
        self.apply_item_changes_button.configure(state="disabled")
        self.remove_item_button.configure(state="disabled")


        self.load_suspended_sales()

        if not self.sale_sessions:
            self.new_sale_session(initial=True)

        self.refresh_clients()

        self.after(
            100,
            self.register_shortcuts
        )

        self.scan_entry.focus_set()
        
    def register_shortcuts(self):
        """
        POS-001

        Se elimina el atajo ENTER para evitar
        cierres accidentales de venta provocados
        por lectores de código de barras.
        """
        return

    def _cleanup_sales_shortcut(self, event=None):
        if event is not None and event.widget is not self:
            return

        app = self._shortcut_app
        binding_id = self._shortcut_binding_id
        self._shortcut_app = None
        self._shortcut_binding_id = None

        if app is None or not binding_id:
            return

        try:
            if app.winfo_exists():
                app.unbind("<Return>", binding_id)
        except TclError:
            pass

    def session_label(self, session_id):
        session = self.sale_sessions[session_id]
        total = sum(item.get("subtotal", 0) for item in session["cart"])
        client = session.get("client", "Consumidor final")
        state = "EN ESPERA" if session.get("held") else "ACTIVA"
        return f"Venta {session['number']} | {client} | {format_money(total)} | {state}"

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
        return getattr(
            self,
            "selected_client_db_id",
            None
        )

    def selected_warehouse_id(self):
        if not hasattr(
            self,
            "warehouse_menu"
        ):
            return None

        return self.warehouse_map.get(
            self.warehouse_menu.get()
        )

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
        


    def sales_enter_shortcut(self, event=None):
        """
        POS-001

        ENTER ya no concluye ventas.

        El cierre debe realizarse
        únicamente mediante el botón
        Concluir venta.
        """
        return "break"


    def refresh(self):
        """
        Actualiza Ventas cada vez que se vuelve
        a abrir la pestaña.
        """

        self.refresh_clients()
        self.refresh_cart()

        try:
            from app.services.warehouse_service import (
                WarehouseService
            )

            current_selection = None

            if hasattr(
                self,
                "warehouse_menu"
            ):
                current_selection = (
                    self.warehouse_menu.get()
                )

            warehouses = (
                WarehouseService.get_active()
            )

            self.warehouse_map = {
                f"{w['codigo']} - {w['nombre']}":
                    w["id"]
                for w in warehouses
            }

            warehouse_values = (
                list(
                    self.warehouse_map.keys()
                )
            )

            if hasattr(
                self,
                "warehouse_menu"
            ):
                self.warehouse_menu.configure(
                    values=warehouse_values or [""]
                )

                if (
                    current_selection
                    and
                    current_selection
                    in warehouse_values
                ):
                    self.warehouse_menu.set(
                        current_selection
                    )
                elif warehouse_values:
                    self.warehouse_menu.set(
                        warehouse_values[0]
                    )

        except Exception:
            pass

        app = self.winfo_toplevel()

        if hasattr(
            app,
            "refresh_global_cash_badge"
        ):
            app.refresh_global_cash_badge()

        self.after(
            100,
            self.scan_entry.focus_set
        )
            
    def scan_code(self, event=None):
        query = self.scan_entry.get().strip()

        if not query:
            return "break"

        warehouse_id = self.selected_warehouse_id()

        matches = ProductService.search_sales_products(
            query,
            warehouse_id=warehouse_id
        )

        if not matches:

            self.scan_status.configure(
                text=f"No se encontraron artículos para: {query}"
            )

            self.scan_entry.delete(0, "end")
            self.scan_entry.focus_set()

            return "break"

        # =====================================================
        # PRIORIDAD 1: BUSQUEDA EXACTA POR CODIGO DE BARRAS
        # =====================================================

        exact_barcode = next(
            (
                p for p in matches
                if str(
                    p.get("codigo_barras") or ""
                ).strip() == query
            ),
            None
        )

        if exact_barcode:

            stock = ProductService.validate_stock(
                exact_barcode["id"],
                1,
                warehouse_id
            )

            if not stock["available"]:

                messagebox.showwarning(
                    "Stock",
                    f"No hay stock disponible para {exact_barcode['nombre']}"
                )

                self.scan_entry.delete(0, "end")
                self.scan_entry.focus_set()

                return "break"

            self.merge_cart_item(
                self.cart,
                exact_barcode,
                1
            )

            self.refresh_cart()

            self.scan_status.configure(
                text=f"Agregado: {exact_barcode['nombre']}"
            )

            self.scan_entry.delete(0, "end")
            self.scan_entry.focus_set()

            return "break"

        # =====================================================
        # PRIORIDAD 2: COINCIDENCIA EXACTA POR NOMBRE
        # =====================================================

        exact_name = next(
            (
                p for p in matches
                if str(
                    p.get("nombre") or ""
                ).strip().lower() == query.lower()
            ),
            None
        )

        if exact_name:

            stock = ProductService.validate_stock(
                exact_name["id"],
                1,
                warehouse_id
            )

            if not stock["available"]:

                messagebox.showwarning(
                    "Stock",
                    f"No hay stock disponible para {exact_name['nombre']}"
                )

                self.scan_entry.delete(0, "end")
                self.scan_entry.focus_set()

                return "break"

            self.merge_cart_item(
                self.cart,
                exact_name,
                1
            )

            self.refresh_cart()

            self.scan_status.configure(
                text=f"Agregado: {exact_name['nombre']}"
            )

            self.scan_entry.delete(0, "end")
            self.scan_entry.focus_set()

            return "break"

        # =====================================================
        # PRIORIDAD 3: UNA SOLA COINCIDENCIA
        # =====================================================

        if len(matches) == 1:

            product = matches[0]

            stock = ProductService.validate_stock(
                product["id"],
                1,
                warehouse_id
            )

            if not stock["available"]:

                messagebox.showwarning(
                    "Stock",
                    f"No hay stock disponible para {product['nombre']}"
                )

                self.scan_entry.delete(0, "end")
                self.scan_entry.focus_set()

                return "break"

            self.merge_cart_item(
                self.cart,
                product,
                1
            )

            self.refresh_cart()

            self.scan_status.configure(
                text=f"Agregado: {product['nombre']}"
            )

            self.scan_entry.delete(0, "end")
            self.scan_entry.focus_set()

            return "break"

        # =====================================================
        # PRIORIDAD 4: MULTIPLES COINCIDENCIAS
        # =====================================================

        self.scan_entry.delete(0, "end")

        self.open_inventory_window(
            search_text=query
        )

        self.scan_status.configure(
            text=f"{len(matches)} coincidencias encontradas"
        )

        return "break"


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

    def open_inventory_window(
        self,
        preset_product_id=None,
        search_text=""
    ):

        win = ctk.CTkToplevel(self)
        win.title("Inventario")
        win.geometry("850x560")
        win.transient(
            self.winfo_toplevel()
        )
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
            placeholder_text=(
                "Buscar por descripción, "
                "código de barras o unidad"
            )
        )
        if search_text:
            search.insert(0, search_text)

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

        if preset_product_id is not None:
            product = ProductService.get_by_id(
                preset_product_id
            )

            if product:
                selected["id"] = product["id"]
                selected["price"] = float(
                    product["precio_venta"]
                )
                selected["unit"] = product["unidad"]
                selected["name"] = product["nombre"]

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
        ).pack(
            side="left"
        )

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
                    qty_entry.get().replace(
                        ",",
                        "."
                    )
                )
            except Exception:
                qty = 0.0

            equivalent_label.configure(
                text=(
                    f"Equivalente: {format_money(qty * selected['price'])}"
                )
            )

        qty_entry.bind(
            "<KeyRelease>",
            update_equivalent
        )

        def refresh(*_):
            if preset_product_id is not None:
                product = ProductService.get_by_id(
                    preset_product_id
                )

                rows = (
                    [product]
                    if product
                    else []
                )

            else:
                rows = ProductService.search_sales_products(
                    search.get().strip(),
                    warehouse_id=self.selected_warehouse_id()
                )

            box.configure(
                state="normal"
            )

            box.delete(
                "1.0",
                "end"
            )

            for r in rows:
                box.insert(
                    "end",
                    f"ID {r['id']} | "
                    f"{r['nombre']} | "
                    f"{r['unidad']} | "
                    f"Depósito seleccionado: "
                    f"{self.format_qty(r['stock_deposito'])} | "

                    f"Total empresa: "
                    f"{self.format_qty(r['stock_total'])} | "
                    f"{format_money(r['precio_venta'])} | "
                    f"CB {r['codigo_barras'] or '-'}\n"
                )

            box.configure(
                state="disabled"
            )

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
                selected["price"] = float(
                    product["precio_venta"]
                )

            line_no = int(
                float(idx)
            )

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
                    "Seleccioná un producto del listado.",
                    parent=win
                )
                return "break"

            try:
                qty = float(
                    qty_entry.get().replace(
                        ",",
                        "."
                    )
                )
            except Exception:
                messagebox.showwarning(
                    "Cantidad",
                    "Ingresá una cantidad válida.",
                    parent=win
                )

                qty_entry.focus_set()
                qty_entry.select_range(
                    0,
                    "end"
                )

                return "break"

            if qty <= 0:
                messagebox.showwarning(
                    "Cantidad",
                    "La cantidad debe ser mayor que cero.",
                    parent=win
                )

                qty_entry.focus_set()
                qty_entry.select_range(
                    0,
                    "end"
                )

                return "break"

            product = ProductService.get_by_id(
                pid
            )

            if not product:
                messagebox.showwarning(
                    "Producto",
                    "El producto ya no existe.",
                    parent=win
                )
                return "break"

            accumulated = sum(
                item["cantidad"]
                for item in self.cart
                if item.get("producto_id")
                == product["id"]
            )

            stock_check = ProductService.validate_stock(
                product["id"],
                accumulated + qty,
                self.selected_warehouse_id()
            )

            if not stock_check["available"]:
                messagebox.showwarning(
                    "Stock",
                    (
                        "No hay stock suficiente para "
                        "la cantidad solicitada."
                    ),
                    parent=win
                )

                qty_entry.focus_set()
                qty_entry.select_range(
                    0,
                    "end"
                )

                return "break"

            self.merge_cart_item(self.cart, product, qty)

            self.refresh_cart()

            self.scan_entry.delete(
                0,
                "end"
            )

            self.scan_status.configure(
                text=(
                    f"Artículo agregado: "
                    f"{product['nombre']} | "
                    f"Cantidad: "
                    f"{self.format_qty(qty)}"
                )
            )

            try:
                win.grab_release()
            except Exception:
                pass

            win.destroy()

            self.after(
                50,
                self.scan_entry.focus_set
            )

            return "break"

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

        if preset_product_id is not None:
            box.tag_add(
                "selected",
                "1.0",
                "1.end"
            )

            box.tag_config(
                "selected",
                background="#3b4a5a"
            )

            update_equivalent()

            win.after(
                100,
                qty_entry.focus_set
            )

            win.after(
                110,
                lambda: qty_entry.select_range(
                    0,
                    "end"
                )
            )

        else:
            win.after(
                100,
                search.focus_set
            )

    def select_cart_line(self, event):

        try:

            idx = self.cart_box.index(
                f"@{event.x},{event.y}"
            )

            line_number = int(
                idx.split(".")[0]
            )

        except Exception:

            self.selected_index = None
            self.cart_box.tag_remove(
                "selected",
                "1.0",
                "end"
            )
            self.refresh_selected_item_panel()
            return

        #
        # Línea 1 = encabezado
        # Línea 2 = separador
        # Línea 3 = item 0
        #

        item_index = line_number - 3

        self.cart_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )

        if (
            item_index < 0
            or item_index >= len(self.cart)
        ):

            self.selected_index = None
            self.refresh_selected_item_panel()
            return

        self.selected_index = item_index

        self.cart_box.tag_add(
            "selected",
            f"{line_number}.0",
            f"{line_number}.end"
        )

        self.cart_box.tag_config(
            "selected",
            background="#3b4a5a"
        )
        self.refresh_selected_item_panel(reset_quantity=True)

    def refresh_selected_item_panel(self, reset_quantity=False):
        if (
            self.selected_index is None
            or self.selected_index < 0
            or self.selected_index >= len(self.cart)
        ):
            self.selected_index = None
            self.selected_item_name.configure(text="Nombre: -")
            self.selected_item_code.configure(text="Código: -")
            self.selected_item_unit.configure(text="Unidad: -")
            self.selected_item_warehouse.configure(
                text="Depósito de salida: -"
            )
            self.selected_item_stock.configure(
                text="Stock disponible: -"
            )
            if self.edit_qty.winfo_exists():
                self.edit_qty.configure(state="normal")
                self.edit_qty.delete(0, "end")
                self.edit_qty.configure(state="disabled")
            self.apply_item_changes_button.configure(state="disabled")
            self.remove_item_button.configure(state="disabled")
            return

        item = self.cart[self.selected_index]
        self.selected_item_name.configure(
            text=f"Nombre: {item.get('descripcion') or '-'}"
        )
        self.selected_item_code.configure(
            text=f"Código: {item.get('codigo_barras') or '-'}"
        )
        self.selected_item_unit.configure(
            text=f"Unidad: {item.get('unidad') or '-'}"
        )
        self.selected_item_warehouse.configure(
            text=f"Depósito de salida: {self.warehouse_menu.get() or '-'}"
        )

        product_id = item.get("producto_id")
        if product_id:
            stock_check = ProductService.validate_stock(
                product_id,
                0,
                self.selected_warehouse_id()
            )
            stock_text = self.format_qty(stock_check["stock"])
        else:
            stock_text = "-"
        self.selected_item_stock.configure(
            text=f"Stock disponible: {stock_text}"
        )

        if reset_quantity:
            self.edit_qty.configure(state="normal")
            self.edit_qty.delete(0, "end")
            self.edit_qty.insert(0, str(item["cantidad"]))
        self.apply_item_changes_button.configure(state="normal")
        self.remove_item_button.configure(state="normal")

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
                item["producto_id"], accumulated + qty,
                self.selected_warehouse_id()
            )
            if not stock_check["available"]:
                messagebox.showwarning(
                    "Stock",
                    "No hay stock suficiente para la cantidad solicitada."
                )
                return
        self.cart[self.selected_index]["cantidad"] = qty
        self.cart[self.selected_index]["subtotal"] = qty * self.cart[self.selected_index]["precio_unitario"]
        self.refresh_cart()

    def remove_selected(self):
        if self.selected_index is None:
            messagebox.showwarning("Seleccionar","Seleccioná un artículo.")
            return
        self.cart.pop(self.selected_index)
        self.selected_index = None
        self.refresh_cart()

    def refresh_cart(self):

        self.cart_box.configure(
            state="normal"
        )

        self.cart_box.delete(
            "1.0",
            "end"
        )

        total = 0

        self.cart_box.insert(
            "end",
            f"{'CANT':<8}"
            f"{'PRODUCTO':<40}"
            f"{'P.UNIT':>12}"
            f"{'SUBTOTAL':>15}\n"
        )

        self.cart_box.insert(
            "end",
            "-" * 80 + "\n"
        )

        for item in self.cart:

            total += item["subtotal"]

            cantidad = (
                self.format_qty(
                    item["cantidad"]
                )
            )

            descripcion = (
                item["descripcion"][:38]
            )

            precio = (
                format_money(
                    item["precio_unitario"]
                )
            )

            subtotal = (
                format_money(
                    item["subtotal"]
                )
            )

            self.cart_box.insert(
                "end",
                f"{cantidad:<8}"
                f"{descripcion:<40}"
                f"{precio:>12}"
                f"{subtotal:>15}\n"
            )

        self.cart_box.configure(
            state="disabled"
        )

        self.total_label.configure(
            text=format_money(total)
        )

        self.cart_box.tag_remove(
            "selected",
            "1.0",
            "end"
        )
        if (
            self.selected_index is not None
            and 0 <= self.selected_index < len(self.cart)
        ):
            selected_line = self.selected_index + 3
            self.cart_box.tag_add(
                "selected",
                f"{selected_line}.0",
                f"{selected_line}.end"
            )
            self.cart_box.tag_config(
                "selected",
                background="#3b4a5a"
            )
        else:
            self.selected_index = None

        self.refresh_selected_item_panel(reset_quantity=True)

        if self.active_session_id in self.sale_sessions:

            self.sale_sessions[
                self.active_session_id
            ]["cart"] = [
                dict(item)
                for item in self.cart
            ]

            if hasattr(
                self,
                "client_var"
            ):

                self.sale_sessions[
                    self.active_session_id
                ]["client"] = (
                    self.client_var.get()
                )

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
            text=f"TOTAL A COBRAR: {format_money(total)}",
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
                cash_entry = field(
                    "Dinero entregado",
                    "entregado"
                )

                fields_frame.after(
                    100,
                    cash_entry.focus_set
                )

                change_label = ctk.CTkLabel(
                    fields_frame,
                    text="VUELTO: $ 0,00",
                    font=ctk.CTkFont(size=20, weight="bold")
                )

                change_label.pack(anchor="w", pady=(10,4))

                state["change_label"] = change_label

                def update_change(event=None):
                    try:
                        delivered = float(
                            state["entries"]["entregado"]
                            .get()
                            .replace(",", ".")
                        )
                    except:
                        delivered = 0.0

                    change = delivered - total

                    state["change_label"].configure(
                        text=f"VUELTO: {format_money(max(change, 0))}"
                    )

                state["entries"]["entregado"].bind(
                    "<KeyRelease>",
                    update_change
                )

                cash_entry.bind(
                    "<Return>",
                    lambda e: confirm_payment()
                )

            elif selected == "Tarjeta":

                cb = ctk.CTkCheckBox(
                    fields_frame,
                    text="Asociar comprobante de Posnet después"
                )
                cb.pack(anchor="w", pady=10)

                state["pending_cb"] = cb

            elif selected == "Transferencia":

                ctk.CTkLabel(
                    fields_frame,
                    text="Banco o billetera"
                ).pack(anchor="w", pady=(7,3))

                banco_menu = ctk.CTkOptionMenu(
                    fields_frame,
                    values=[
                        "GENET",
                        "Cuenta DNI"
                    ]
                )

                banco_menu.pack(fill="x")

                state["entries"]["banco"] = banco_menu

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
                        f"Total de la venta: {format_money(total)}\n"
                        f"Pagos cargados: {format_money(paid)}\n"
                        f"Diferencia: {format_money(total - paid)}",
                        parent=win
                    )
                    return

            else:
                p = {
                    "medio": medio,
                    "importe": total,
                }

                for key, entry in state["entries"].items():

                    try:
                        value = entry.get()
                    except Exception:
                        value = ""

                    if isinstance(value, str):
                        value = value.strip()

                    p[key] = value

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

                        if self.selected_client_id() is None:

                            messagebox.showerror(
                                "Pago incompleto",
                                (
                                    "Las ventas a Consumidor Final "
                                    "deben abonarse completamente.\n\n"
                                    "Seleccione un cliente para "
                                    "registrar un saldo pendiente."
                                ),
                                parent=win
                            )

                            return

                        saldo = total - delivered

                        if not messagebox.askyesno(
                            "Cuenta Corriente",
                            (
                                f"Total venta: {format_money(total)}\n"
                                f"Cobrado: {format_money(delivered)}\n"
                                f"Saldo pendiente: {format_money(saldo)}\n\n"
                                "¿Desea registrar el saldo "
                                "en Cuenta Corriente?"
                            ),
                            parent=win
                        ):
                            return

                        p["importe"] = delivered
                        p["saldo_pendiente"] = saldo
                        p["cuenta_corriente"] = True

                    else:

                        p["importe"] = total

                    p["referencia"] = f"Entregado {format_money(delivered)} | Vuelto {format_money(delivered - total)}"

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

        win.bind(
            "<Return>",
            lambda e: confirm_payment()
        )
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
            caja=caja,
            warehouse_id=self.selected_warehouse_id()
        )

        numero = result["numero"]
        importe_cobrado = sum(
            p.get("importe", 0)
            for p in payments
        )

        if (
            self.selected_client_id()
            and
            importe_cobrado < total
        ):

            from app.services.customer_account_service import (
                CustomerAccountService
            )

            CustomerAccountService.create_account(
                user=self.user,
                cliente_id=self.selected_client_id(),
                venta_id=result["venta_id"],
                total_venta=total,
                importe_pagado=importe_cobrado
            )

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
            text=f"Total: {format_money(total)}\nForma de pago: {medio}\nCliente: {self.client_var.get()}",
            font=ctk.CTkFont(size=16),
            justify="center"
        ).pack(pady=10)

        ctk.CTkLabel(
            win,
            text="¿Desea imprimir comprobante?",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(18,10))

        print_btn = ctk.CTkButton(
            win,
            text="Imprimir ticket",
            width=220,
            command=lambda: self.choose_ticket_type(numero, win)
        )
        print_btn.pack(pady=6)

        close_btn = ctk.CTkButton(
            win,
            text="No imprimir",
            width=220,
            command=win.destroy
        )
        close_btn.pack(pady=6)

        win.bind(
            "<Return>",
            lambda e: print_btn.invoke()
        )

        win.bind(
            "<Escape>",
            lambda e: close_btn.invoke()
        )

        win.after(
            100,
            print_btn.focus_set
        )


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
        if not ticket_data:
            messagebox.showerror(
                "Ticket",
                f"No se encontraron los datos de la venta N° {numero}."
            )
            return

        SalesService.set_non_fiscal_ticket_type(numero)
        try:
            for dialog in (win, parent):
                try:
                    dialog.grab_release()
                except Exception:
                    pass

            SalesService.print_non_fiscal_ticket(
                numero,
                ConfigService.get("terminal_nombre", "CAJA-1")
            )
            messagebox.showinfo(
                "Impresión",
                f"Ticket de la venta N° {numero} enviado a la impresora.",
                parent=self.winfo_toplevel()
            )
        except Exception as exc:
            messagebox.showerror(
                "Impresión",
                f"No se pudo imprimir el ticket:\n\n{exc}",
                parent=self.winfo_toplevel()
            )
        finally:
            win.destroy()
            parent.destroy()

    def send_non_fiscal_ticket(
        self,
        numero,
        ticket_id=None,
        parent_window=None
    ):
        try:
            SalesService.print_non_fiscal_ticket(
                numero,
                ConfigService.get("terminal_nombre", "CAJA-1"),
                ticket_id=ticket_id
            )
        except Exception as exc:
            messagebox.showerror(
                "Impresión",
                f"No se pudo imprimir el ticket:\n\n{exc}",
                parent=parent_window or self.winfo_toplevel()
            )
            return False

        messagebox.showinfo(
            "Impresión",
            f"Ticket de la venta N° {numero} enviado a la impresora.",
            parent=parent_window or self.winfo_toplevel()
        )
        if parent_window is not None and parent_window.winfo_exists():
            parent_window.destroy()
        return True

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

        selected = {"id": None, "sale": None, "type": None}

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
            selected["type"] = line.split("|")[2].strip()
            line_no = int(float(idx))
            box.tag_add("selected",f"{line_no}.0",f"{line_no}.end")
            box.tag_config("selected",background="#3b4a5a")

        box.bind("<Button-1>", select_line)

        def reprint():
            if not selected["id"]:
                messagebox.showwarning("Seleccionar","Seleccioná un ticket.")
                return
            if selected["type"] == "fiscal_pendiente":
                messagebox.showwarning(
                    "Reimpresión",
                    "El ticket está pendiente de comprobante fiscal y no se puede imprimir como no fiscal."
                )
                return
            self.send_non_fiscal_ticket(
                selected["sale"],
                ticket_id=selected["id"],
                parent_window=win
            )

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(fill="x", padx=16, pady=(0,16))
        ctk.CTkButton(buttons,text="Reimprimir seleccionado",command=reprint).pack(side="right")
        ctk.CTkButton(buttons,text="Cerrar",command=win.destroy).pack(side="right",padx=8)
