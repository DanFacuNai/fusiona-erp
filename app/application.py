import customtkinter as ctk
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tkinter import messagebox
from app.database import (
    initialize_database
)

from app.services.seed_service import SeedService
from app.services.stock_service import (
    StockService,
    evaluate_stock_levels,
    resolve_stock_alerts,
    get_stock_snapshot
)
from app.services.config_service import ConfigService
from app.services.audit_service import AuditService
from app.services.cash_service import CashService
from app.services.recovery_service import RecoveryService
from app.services.user_service import UserService
from app.services.backup_service import BackupService
from app.services.branding_service import BrandingService

APP_ROOT = Path(__file__).resolve().parent.parent
from app.views.login import LoginView
from app.views.first_run_setup import FirstRunSetupView
from app.views.dashboard import DashboardView
from app.views.products import ProductsView
from app.views.raw_materials import RawMaterialsView
from app.views.finished_products import (
    FinishedProductsView
)
from app.views.bom import (
    BomView
)
from app.views.production import (
    ProductionView
)
from app.views.raw_material_purchases import (
    RawMaterialPurchasesView
)
from app.views.tasks import TasksView
from app.views.accounts import AccountsView
from app.views.settings import SettingsView
from app.views.audit_log import AuditLogView
from app.views.cash import CashView
from app.views.placeholder import PlaceholderView
from app.views.sales import SalesView
from app.views.clients import ClientsView
from app.views.suppliers import SuppliersView
from app.views.purchases import PurchasesView
from app.views.sales_history import SalesHistoryView
from app.views.diagnostics import DiagnosticsView
from app.views.gestion_stock import GestionStockView

class FusionaApp(ctk.CTk):

    def __init__(self):

        initialize_database()

        BackupService.create_backup()

        SeedService.initialize()

        ctk.set_appearance_mode(
            ConfigService.get("tema", "dark")
        )

        ctk.set_default_color_theme(
            ConfigService.get("color_principal", "green")
        )

        super().__init__()

        self.current_user = None
        self.admin_menu = None

        self.title(
            BrandingService.get_full_name()
        )
        self.geometry("1360x800")
        self.minsize(1120, 700)

        self.restart_flash = False
        self.clock_label = None
        self.status_labels = {}
        if UserService.has_users():

            self.show_login()

        else:

            self.clear()

            FirstRunSetupView(
                self,
                self.show_login
            ).pack(
                fill="both",
                expand=True
            )
        self.after(900, self.poll_restart_indicator)

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def show_login(self):
        self.clear()
        LoginView(
            self,
            self.login_success,
            ConfigService.get("permitir_mostrar_password", "1") == "1"
        ).pack(fill="both", expand=True)

    def login_success(self, user):
        self.current_user = user

        AuditService.log(
            user,
            "INICIO_SESION",
            "Seguridad",
            "Acceso correcto"
        )

        self.build_ui()


    def build_ui(self):
        self.clear()
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(self, height=72, corner_radius=0, fg_color=("#F7F9FC", "#111827"))
        top.grid(row=0, column=0, columnspan=2, sticky="nsew")
        top.grid_columnconfigure(1, weight=1)

        brand = ctk.CTkFrame(top, fg_color="transparent")
        brand.grid(row=0, column=0, padx=24, pady=10, sticky="w")
        ctk.CTkLabel(
            brand,
            text=ConfigService.get(
                "nombre_comercio",
                "Mi Comercio"
            ),
            font=ctk.CTkFont(size=23, weight="bold"),
            text_color=("#111827", "#F9FAFB")
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand,
            text=BrandingService.get_full_branding(),
            font=ctk.CTkFont(size=12),
            text_color=("#4B5563", "#9CA3AF")
        ).pack(anchor="w")

        self.global_cash_badge = ctk.CTkLabel(
            top, text="", font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=8, padx=12, pady=6
        )
        self.global_cash_badge.grid(row=0, column=1, padx=8, sticky="e")

        user_box = ctk.CTkFrame(top, fg_color=("#E5E7EB", "#1F2937"), corner_radius=12)
        user_box.grid(row=0, column=2, padx=8, pady=10)
        ctk.CTkLabel(
            user_box,
            text=f"👤 {self.current_user['nombre']}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=("#111827", "#F9FAFB")
        ).pack(anchor="e", padx=12, pady=(7,0))
        ctk.CTkLabel(
            user_box,
            text=self.current_user["rol"].capitalize(),
            font=ctk.CTkFont(size=11),
            text_color=("#4B5563", "#9CA3AF")
        ).pack(anchor="e", padx=12, pady=(0,7))

        self.clock_label = ctk.CTkLabel(
            top, text="", width=145,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=("#111827", "#F9FAFB")
        )
        self.clock_label.grid(row=0, column=3, padx=8)

        # Alerts bell button (shows quick alerts preview)
        self.alerts_button = ctk.CTkButton(top, text="🔔 0", width=90, height=38, command=self.show_quick_alerts)
        self.alerts_button.grid(row=0, column=4, padx=6)

        self.restart_button = ctk.CTkButton(top, text="⟳ Reiniciar", width=108, height=38, command=self.safe_restart)
        self.restart_button.grid(row=0, column=5, padx=6)

        
        ctk.CTkButton(
            top, text="Cerrar sesión", width=112, height=38,
            fg_color="#374151", hover_color="#1F2937", text_color="#FFFFFF",
            command=self.logout
        ).grid(row=0, column=6, padx=(6,18))

        side = ctk.CTkFrame(self, width=244, corner_radius=0, fg_color=("#172033", "#0B1220"))
        side.grid(row=1, column=0, sticky="nsew")
        side.grid_propagate(False)

        ctk.CTkLabel(
            side, text=BrandingService.get_app_name().upper(),
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#FFFFFF"
        ).pack(pady=(20,2))
        ctk.CTkLabel(
            side, text="Gestión comercial",
            font=ctk.CTkFont(size=12),
            text_color="#AAB4C5"
        ).pack(pady=(0,12))

        self.nav_scroll = ctk.CTkScrollableFrame(
            side, width=224, fg_color="transparent", corner_radius=0,
            scrollbar_button_color="#374151", scrollbar_button_hover_color="#4B5563"
        )
        self.nav_scroll.pack(fill="both", expand=True, padx=(6,2), pady=(0,10))

        self.nav_buttons = {}
        self.nav_sections = {}
        self.active_view_name = None

        operation_items = [
            ("⌂  Dashboard", "dashboard"),
            ("▣  Ventas", "ventas"),
            ("$  Caja", "caja"),
            ("□  Productos", "productos"),
            ("◉  Clientes", "clientes"),
            ("≡  Historial de ventas", "historial_ventas"),
        ]
        management_items = [
            ("◇  Proveedores", "proveedores"),
            ("⫶  Compras", "compras"),
            ("◈  Materias Primas", "materias_primas"),
            ("◉ Compras MP", "compras_mp"),
            ("◆  Productos Terminados", "productos_terminados"),
            ("⚙  BOM", "bom"),
            ("🏭  Producción", "produccion"),
            ("▤  Stock", "stock"),
            ("▧  Facturación", "facturacion"),
            ("✓  Tareas", "tareas"),
            ("▥  Reportes", "reportes"),
        ]
        system_items = []
        if self.current_user["rol"] == "dueno":
            system_items = [
                ("●  Cuentas", "cuentas"),
                ("≡  Movimientos", "movimientos"),
                ("＋  Diagnóstico", "diagnostico"),
                ("⚙  Configuración", "configuracion"),
            ]

        self.create_nav_section("operacion", "OPERACIÓN", operation_items, expanded=True)
        self.create_nav_section("gestion", "GESTIÓN", management_items, expanded=False)
        if system_items:
            self.create_nav_section("sistema", "SISTEMA", system_items, expanded=False)

        content = ctk.CTkFrame(self, fg_color=("#EEF2F7", "#0F172A"), corner_radius=0)
        content.grid(row=1, column=1, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)

        self.content = ctk.CTkFrame(content, fg_color=("white", "#111827"), corner_radius=16)
        self.content.grid(row=0, column=0, sticky="nsew", padx=18, pady=(18,52))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.views = {
            "dashboard": DashboardView(self.content, self.current_user),
            "ventas": SalesView(self.content, self.current_user),
            "productos": ProductsView(self.content, self.current_user),
            "clientes": ClientsView(self.content, self.current_user),
            "proveedores": SuppliersView(self.content, self.current_user),
            "compras": PurchasesView(self.content, self.current_user),
            "materias_primas": RawMaterialsView(
                self.content,
                self.current_user
            ),
            "compras_mp": RawMaterialPurchasesView(
                self.content,
                self.current_user
            ),
            "productos_terminados": FinishedProductsView(
                self.content,
                self.current_user
            ),
            "bom": BomView(
                self.content,
                self.current_user
            ),
            "produccion": ProductionView(
                self.content,
                self.current_user
            ),
            "stock": GestionStockView(
                self.content,
                self.current_user
            ),
            "caja": CashView(self.content, self.current_user),
            "facturacion": PlaceholderView(self.content, "Facturación"),
            "tareas": TasksView(self.content, self.current_user),
            "reportes": PlaceholderView(self.content, "Reportes"),
            "historial_ventas": SalesHistoryView(self.content),
        }
        if self.current_user["rol"] == "dueno":
            self.views["cuentas"] = AccountsView(self.content, self.current_user, ConfigService.get("permitir_mostrar_password", "1") == "1")
            self.views["configuracion"] = SettingsView(self.content, self.current_user)
            self.views["movimientos"] = AuditLogView(self.content)
            self.views["diagnostico"] = DiagnosticsView(self.content)

        for view in self.views.values():
            view.grid(row=0, column=0, sticky="nsew")

        status = ctk.CTkFrame(content, height=34, corner_radius=0, fg_color=("#E5E7EB", "#111827"))
        status.place(relx=0, rely=1, relwidth=1, anchor="sw")

        self.status_labels = {}
        for key, label in [
            ("printer", "🖨 Impresora"),
            ("scanner", "▣ Lector"),
            ("database", "◆ SQLite"),
            ("network", "◎ Trabajo local"),
            ("cash", "Caja"),
        ]:
            widget = ctk.CTkLabel(
                status, text=label,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=("#374151", "#D1D5DB")
            )
            widget.pack(side="left", padx=12, pady=7)
            self.status_labels[key] = widget

        self.refresh_global_cash_badge()
        self.refresh_status_bar()
        try:
            resolve_stock_alerts(self.current_user)
            evaluate_stock_levels(self.current_user)
        except Exception:
            pass
        self.update_clock()
        self.show_view("dashboard")
        self.after(300, self.show_recovery_center)
        # start background watcher for stock changes
        self._stock_snapshot = None
        self.start_stock_watcher()

    def create_nav_section(self, key, title, items, expanded=False):
        section_frame = ctk.CTkFrame(self.nav_scroll, fg_color="transparent")
        section_frame.pack(fill="x", padx=0, pady=(0, 2))

        header = ctk.CTkButton(
            section_frame,
            text=("▼  " if expanded else "▶  ") + title,
            height=36, anchor="w",
            fg_color="transparent", hover_color="#263247",
            text_color="#B8C2D3",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda k=key: self.toggle_nav_section(k)
        )
        header.pack(fill="x", padx=6, pady=(9,3))

        body = ctk.CTkFrame(section_frame, fg_color="transparent")
        if expanded:
            body.pack(fill="x", padx=0, pady=(0,2))

        self.nav_sections[key] = {
            "title": title, "header": header,
            "body": body, "expanded": expanded,
            "container": section_frame,
        }

        for label, view_name in items:
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", padx=(5,3), pady=2)

            indicator = ctk.CTkFrame(row, width=4, height=42, corner_radius=3, fg_color="transparent")
            indicator.pack(side="left", fill="y", padx=(0,4))
            indicator.pack_propagate(False)

            button = ctk.CTkButton(
                row, text=label, height=42, anchor="w", corner_radius=9,
                fg_color="transparent", hover_color="#27364F",
                text_color="#FFFFFF",
                font=ctk.CTkFont(size=14, weight="bold"),
                command=lambda name=view_name: self.show_view(name)
            )
            button.pack(side="left", fill="x", expand=True)
            self.nav_buttons[view_name] = {"button": button, "indicator": indicator}

    def toggle_nav_section(self, key):
        section = self.nav_sections.get(key)
        if not section:
            return

        section["expanded"] = not section["expanded"]
        if section["expanded"]:
            section["body"].pack(fill="x", padx=0, pady=(0,2))
            section["header"].configure(text="▼  " + section["title"])
        else:
            section["body"].pack_forget()
            section["header"].configure(text="▶  " + section["title"])

    def highlight_active_view(self, name):
        self.active_view_name = name
        for view_name, controls in self.nav_buttons.items():
            button = controls["button"]
            indicator = controls["indicator"]
            if view_name == name:
                button.configure(
                    fg_color="#2563EB", hover_color="#1D4ED8",
                    text_color="#FFFFFF", border_width=1, border_color="#0B1020"
                )
                indicator.configure(fg_color="#60A5FA")
            else:
                button.configure(
                    fg_color="transparent", hover_color="#27364F",
                    text_color="#FFFFFF", border_width=0
                )
                indicator.configure(fg_color="transparent")

    def show_view(self, name):
        view = self.views.get(name)
        if not view:
            return
        self.highlight_active_view(name)
        self.refresh_global_cash_badge()
        if hasattr(view, "refresh"):
            view.refresh()
        AuditService.log(
        self.current_user,
        "ABRIR_PANTALLA",
        name.capitalize(),
        f"Abrió {name}"
        )
        view.tkraise()

    def refresh_global_cash_badge(self):
        if not hasattr(self, "global_cash_badge") or not self.global_cash_badge.winfo_exists():
            return
        caja = CashService.current()
        if caja:
            self.global_cash_badge.configure(text="🔓  CAJA ABIERTA", text_color="#FFFFFF", fg_color="#15803D")
        else:
            self.global_cash_badge.configure(text="🔒  CAJA CERRADA", text_color="#FFFFFF", fg_color="#B91C1C")

    def update_clock(self):
        if self.clock_label is not None and self.clock_label.winfo_exists():
            self.clock_label.configure(text=datetime.now().strftime("%d/%m/%Y\n%H:%M:%S"))
        self.after(1000, self.update_clock)

    def refresh_status_bar(self):
        if not getattr(self, "status_labels", None):
            return

        printer_port = ConfigService.get("com_impresora", "").strip()

        scanner_mode = ConfigService.get(
            "modo_lector_barras",
            "Teclado USB (HID)"
        )
        caja = CashService.current()

        values = {
    "printer": (
        f"🖨 Impresora: {printer_port}" if printer_port else "🖨 Impresora: sin configurar",
        "#16A34A" if printer_port else "#D97706"
    ),
    "scanner": (
        "▣ Lector: HID"
        if "HID" in scanner_mode
        else f"▣ Lector: {ConfigService.get('com_lector_barras', '') or 'COM sin definir'}",
        "#16A34A"
    ),
    "database": (
        "◆ SQLite: OK",
        "#16A34A"
    ),
    "network": (
        "◎ Trabajo local",
        "#6B7280"
    ),
    "cash": (
        "🔓 Caja abierta" if caja else "🔒 Caja cerrada",
        "#16A34A" if caja else "#DC2626"
    ),
}
        for key, (text, color) in values.items():
            label = self.status_labels.get(key)
            if label is not None and label.winfo_exists():
                label.configure(text=text, text_color=color)
        # refresh alerts badge
        try:
            alerts = StockService.get_alerts(active_only=True)
            count = len(alerts)
            if hasattr(self, 'alerts_button') and self.alerts_button.winfo_exists():
                self.alerts_button.configure(text=f"🔔 {count}")
                if count:
                    self.alerts_button.configure(fg_color="#B91C1C")
                else:
                    self.alerts_button.configure(fg_color="#2563EB")
        except Exception:
            pass

    def show_quick_alerts(self):
        if getattr(self, '_alerts_dropdown', None) and self._alerts_dropdown.winfo_exists():
            try:
                self._alerts_dropdown.destroy()
            except Exception:
                pass
            self._alerts_dropdown = None
            return

        alerts = []
        try:
            alerts = StockService.get_alerts(active_only=True)
        except Exception:
            alerts = []

        # Use a CTkToplevel for the dropdown so it is rendered above all content
        bw = 420
        bh = 260
        try:
            bx_root = self.alerts_button.winfo_rootx()
            by_root = self.alerts_button.winfo_rooty()
            btn_h = self.alerts_button.winfo_height()
            x = bx_root
            y = by_root + btn_h + 6
        except Exception:
            x, y = 200, 60

        win = ctk.CTkToplevel(self)
        win.transient(self)
        win.overrideredirect(True)
        win.geometry(f"{bw}x{bh}+{x}+{y}")
        win.attributes("-topmost", True)
        win.lift()
        win.focus_force()
        self._alerts_dropdown = win

        ctk.CTkFrame(win, fg_color=("#FFFFFF", "#0B1220"), corner_radius=8, border_width=1).pack(fill="both", expand=True)
        inner = ctk.CTkFrame(win, fg_color=("#FFFFFF", "#0B1220"), corner_radius=0)
        inner.place(relx=0, rely=0, relwidth=1, relheight=1)

        ctk.CTkLabel(inner, text="Últimas alertas", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=(8,6), padx=8)
        box = ctk.CTkTextbox(inner, height=160)
        box.pack(fill="both", expand=False, padx=8, pady=(0,8))
        box.configure(state='normal')
        if not alerts:
            box.insert('end', 'No hay alertas activas.')
        else:
            for a in alerts[:5]:
                line = f"{a['fecha_hora']} | {a.get('producto_nombre') or a.get('producto_id')} | {a['tipo']} | Exist: {a['existencia_actual']}\n"
                box.insert('end', line)
        box.configure(state='disabled')

        actions = ctk.CTkFrame(inner, fg_color='transparent')
        actions.pack(fill='x', padx=8, pady=(6,8))

        def close_dropdown(event=None):

            try:
                if self._alerts_dropdown and self._alerts_dropdown.winfo_exists():
                    self._alerts_dropdown.destroy()

            except Exception:
                pass

            finally:
                self._alerts_dropdown = None


        def open_stock_view():

            self.show_view("stock")

            close_dropdown()


        ctk.CTkButton(
        actions,
        text="Ver todas",
        width=100,
        command=open_stock_view
        ).pack(side="left")

        ctk.CTkButton(
        actions,
        text="Cerrar",
        width=100,
        command=close_dropdown
        ).pack(side="right")

        # win.bind('<FocusOut>', close_dropdown)
        win.bind('<Escape>', close_dropdown)

    def refresh_restart_button(self):
        pending = ConfigService.get("reinicio_pendiente", "0") == "1"
        if hasattr(self, "restart_button") and self.restart_button.winfo_exists():
            if pending:
                self.restart_flash = not self.restart_flash
                self.restart_button.configure(
                    text="⚠ REINICIAR" if self.restart_flash else "⟳ Reiniciar",
                    fg_color="#F59E0B" if self.restart_flash else "#2563EB",
                    hover_color="#D97706" if self.restart_flash else "#1D4ED8"
                )
            else:
                self.restart_flash = False
                self.restart_button.configure(
                    text="⟳ Reiniciar",
                    fg_color="#2563EB",
                    hover_color="#1D4ED8"
                )

    def poll_restart_indicator(self):
        try:
            self.refresh_restart_button()
            self.refresh_global_cash_badge()
            self.refresh_status_bar()
        finally:
            self.after(900, self.poll_restart_indicator)

    def safe_restart(self):
        sales = getattr(self, "views", {}).get("ventas")
        saved = 0
        if sales and hasattr(sales, "persist_all_sessions"):
            saved = sales.persist_all_sessions(create_recovery=True)
        caja = CashService.current()
        detail = []
        if saved:
            detail.append(f"• {saved} venta(s) guardada(s)")
        if caja:
            detail.append("• La caja abierta continuará abierta")
        detail.append("• Ventas finalizadas, clientes, productos, tickets y tareas no se pierden")
        if not messagebox.askyesno(
            f"Reiniciar {BrandingService.get_app_name()}",
            "Se guardará el trabajo recuperable antes de reiniciar.\n\n" + "\n".join(detail) + "\n\n¿Continuar?"
        ):
            return
        AuditService.log(
            self.current_user,
                "REINICIAR_SISTEMA",
                "Sistema",
                f"Ventas guardadas: {saved}"
            )
        ConfigService.set("reinicio_pendiente", "0")
        if os.name == "nt":
            bat_file = APP_ROOT / f"INICIAR_{BrandingService.get_app_name().upper()}.bat"

            subprocess.Popen(
                str(bat_file),
                cwd=str(APP_ROOT),
                shell=True
            )
        else:
            subprocess.Popen([sys.executable, str(APP_ROOT / "main.py")], cwd=str(APP_ROOT))
        self.destroy()
        sys.exit(0)

    def show_recovery_center(self):
        if not self.current_user:
            return
        pending, suspended = RecoveryService.get_pending_sessions(
            self.current_user["id"]
        )
        if not pending and not suspended:
            return
        win = ctk.CTkToplevel(self)
        win.title("Recuperación de sesión")
        win.geometry("620x430")
        win.transient(self)
        win.grab_set()
        ctk.CTkLabel(win, text="Trabajo recuperado", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(20,8))
        text = ctk.CTkTextbox(win)
        text.pack(fill="both", expand=True, padx=18, pady=8)
        if suspended:
            text.insert("end", f"VENTAS: {suspended} venta(s) guardada(s) disponibles en el selector de Ventas.\n")
            text.insert("end", "Acción sugerida: abrir Ventas y elegir Continuar.\n\n")
        for row in pending:
            text.insert("end", f"{row['modulo'].upper()}: {row['titulo']}\n{row['detalle'] or ''}\n\n")
        text.configure(state="disabled")
        buttons=ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(fill="x", padx=18, pady=(0,18))
    def continue_sales():
        self.show_view("ventas")
        win.destroy()

    def later():
        win.destroy()

    def resolved():
        RecoveryService.mark_as_reviewed(
            self.current_user["id"]
            )
        win.destroy()

        ctk.CTkButton(
            buttons,
            text="Continuar ventas",
            command=continue_sales
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Editar luego",
            command=later
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            buttons,
            text="Marcar revisado",
            command=resolved
        ).pack(side="right")

    def logout(self):
        AuditService.log(
        self.current_user,
        "CIERRE_SESION",
        "Seguridad",
        "Cierre manual"
        )
        self.show_login()

    def start_stock_watcher(self, interval_ms=5000):
        def poll():
            try:
                snap = get_stock_snapshot()
                if self._stock_snapshot is None:
                    self._stock_snapshot = snap
                elif snap != self._stock_snapshot:
                    # stock changed -> evaluate levels and refresh stock view alerts
                    try:
                        evaluate_stock_levels(self.current_user)
                    except Exception:
                        pass
                    # resolve alerts that are cleared by stock increases
                    try:
                        resolve_stock_alerts(self.current_user)
                    except Exception:
                        pass
                    try:
                        if 'stock' in self.views:
                            v = self.views.get('stock')
                            if hasattr(v, 'refresh_alerts'):
                                v.refresh_alerts()
                            if hasattr(v, 'refresh_products'):
                                v.refresh_products()
                        try:
                            # refresh the topbar badge immediately after changes
                            if hasattr(self, 'refresh_status_bar'):
                                self.refresh_status_bar()
                        except Exception:
                            pass
                    except Exception:
                        pass
                    # update snapshot
                    self._stock_snapshot = snap
            finally:
                try:
                    self.after(interval_ms, poll)
                except Exception:
                    pass
        poll()
