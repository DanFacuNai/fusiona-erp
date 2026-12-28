FORCE_SETUP = False

import customtkinter as ctk
import os
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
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
from app.services.licensing_service import LicensingService
from app.services.installation_service import InstallationService
from app.services.license_service_v2 import LicenseServiceV2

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
from app.views.lots import (
    LotsView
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
from app.views.customer_accounts import (
    CustomerAccountsView
)
from app.views.diagnostics import DiagnosticsView
from app.views.gestion_stock import GestionStockView
from app.views.warehouses import WarehousesView
from app.views.reports import ReportsView
from app.repositories.stock_repository import (
    StockRepository
)

class FusionaApp(ctk.CTk):

    def __init__(self):

        initialize_database()
        InstallationService.get_installation_id()

        BackupService.create_backup()

        SeedService.initialize()
        
        StockRepository.cleanup_stock_alerts()

        ctk.set_appearance_mode(
            ConfigService.get("tema", "dark")
        )

        ctk.set_default_color_theme(
            ConfigService.get("color_principal", "green")
        )

        super().__init__()
        self.visual_scale = self._resolve_visual_scale()

        self.current_user = None
        self.admin_menu = None

        self.title(
            BrandingService.get_full_name()
        )
        self._apply_screen_aware_size()

        self.restart_flash = False
        self.clock_label = None
        self.status_labels = {}
        

        if (
            UserService.has_users()
            and
            not FORCE_SETUP
        ):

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

        if os.name == "nt":
            self.after(120, self.maximize_window)
            self.after_idle(self.maximize_window)

    def _apply_screen_aware_size(self):
        try:
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
        except Exception:
            screen_w, screen_h = 1366, 768

        max_w = min(1360, max(1100, screen_w - 28))
        max_h = min(820, max(660, screen_h - 36))

        if screen_w <= 1366 and screen_h <= 768:
            max_w = min(1280, screen_w - 20)
            max_h = min(720, screen_h - 20)

        self.geometry(f"{max_w}x{max_h}")
        self.minsize(980, 620)

    def _resolve_visual_scale(self):
        mode = str(ConfigService.get("escalado_visual", "auto")).strip().lower()
        if mode in {"grande", "large", "big", "alto"}:
            return 1.12
        if mode in {"compacto", "compact", "small", "pequeno"}:
            return 0.88
        if mode in {"normal", "medio", "medium"}:
            return 1.0

        try:
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
        except Exception:
            screen_w, screen_h = 1366, 768

        if screen_h <= 768:
            return 0.9
        if screen_h <= 900:
            return 0.96
        return 1.0

    def maximize_window(self):
        try:
            self.update_idletasks()
            self.state("zoomed")
            self.update_idletasks()
            self.deiconify()
        except Exception:
            pass

    def clear(self):

        for w in self.winfo_children():
            w.destroy()

    def user_can_access_capability(self, capability):
        return LicensingService.user_has_capability(
            self.current_user,
            capability
        )

    @staticmethod
    def get_view_capability(view_name):
        capability_map = {
            "dashboard": "dashboard",
            "ventas": "ventas",
            "caja": "caja",
            "productos": "catalogo",
            "clientes": "clientes",
            "cuentas_corrientes": "cuentas_corrientes",
            "historial_ventas": "historial_ventas",
            "proveedores": "proveedores",
            "compras": "compras",
            "stock": "stock_basico",
            "depositos": "multi_deposito",
            "facturacion": "facturacion",
            "tareas": "tareas",
            "reportes": "reportes",
            "materias_primas": "materias_primas",
            "compras_mp": "compras_mp",
            "productos_terminados": "productos_terminados",
            "bom": "bom",
            "produccion": "produccion",
            "lotes": "lotes",
            "cuentas": "seguridad",
            "movimientos": "movimientos_internos",
            "diagnostico": "auditoria",
            "configuracion": "configuracion_basica",
        }
        return capability_map.get(view_name)

    def user_can_access_view(self, view_name):
        capability = self.get_view_capability(view_name)
        if capability is None:
            return True
        return self.user_can_access_capability(capability)

    def filter_nav_items(self, items):
        allowed = []
        for label, view_name in items:
            if self.user_can_access_view(view_name):
                allowed.append((label, view_name))
        return allowed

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

        center = ctk.CTkFrame(top, fg_color="transparent")
        center.grid(row=0, column=1, padx=8, sticky="ew")
        center.grid_columnconfigure(1, weight=1)

        self.global_cash_badge = ctk.CTkLabel(
            center, text="", font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=8, padx=12, pady=6
        )
        self.global_cash_badge.grid(row=0, column=1, padx=(8, 0), sticky="e")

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

        license_info = self.current_user.get("licencia", {})
        license_state = license_info.get("estado", "ACTIVA")
        summary = LicensingService.get_access_summary(self.current_user)
        plan = summary.get("plan", "GRATUITO")
        state_colors = {
            "PREAVISO": (("#FEF3C7", "#3F2E1E"), ("#78350F", "#FDE68A")),
            "VENCIDA": (("#FEE2E2", "#3B0A0A"), ("#7F1D1D", "#FECACA")),
            "SUSPENDIDA": (("#FEE2E2", "#3B0A0A"), ("#7F1D1D", "#FECACA")),
            "TRANSFERIDA": (("#FEE2E2", "#3B0A0A"), ("#7F1D1D", "#FECACA")),
        }
        plan_colors = {
            "GRATUITO": (("#E5E7EB", "#374151"), ("#1F2937", "#F9FAFB")),
            "NEGOCIO": (("#DCFCE7", "#14532D"), ("#166534", "#DCFCE7")),
            "INTEGRAL": (("#DBEAFE", "#1E3A8A"), ("#1D4ED8", "#DBEAFE")),
        }
        banner_color, banner_text_color = state_colors.get(
            license_state,
            plan_colors.get(plan, plan_colors["GRATUITO"]),
        )
        banner = ctk.CTkFrame(
            center,
            width=236,
            height=60,
            corner_radius=10,
            fg_color=banner_color,
        )
        banner.grid(row=0, column=0, sticky="w")
        banner.grid_propagate(False)
        days_remaining = license_info.get("dias_restantes")
        days_text = (
            f"{days_remaining} día(s)"
            if days_remaining is not None
            else "sin vencimiento"
        )
        ctk.CTkLabel(
            banner,
            text=(
                f"{plan} · {license_state}\n"
                f"Vence: {license_info.get('vigencia_hasta') or '-'} · "
                f"{days_text}\n"
                f"ID: {InstallationService.get_installation_id()}"
            ),
            width=146,
            justify="left",
            anchor="w",
            wraplength=138,
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=banner_text_color,
        ).pack(side="left", fill="both", expand=True, padx=(10, 2), pady=5)
        ctk.CTkButton(
            banner,
            text="Aplicar",
            width=64,
            height=30,
            command=self.apply_license_file,
        ).pack(side="right", padx=(2, 8), pady=6)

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

        side_width = 220 if self.winfo_screenwidth() <= 1366 else 244
        side = ctk.CTkFrame(self, width=side_width, corner_radius=0, fg_color=("#172033", "#0B1220"))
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

        operation_items = self.filter_nav_items([
            ("⌂  Dashboard", "dashboard"),
            ("▣  Ventas", "ventas"),
            ("$  Caja", "caja"),
            ("□  Productos", "productos"),
            ("◉  Clientes", "clientes"),
            ("◌  Cuentas Corrientes", "cuentas_corrientes"),
            ("≡  Historial de ventas", "historial_ventas"),
        ])

        management_items = self.filter_nav_items([
            ("◇  Proveedores", "proveedores"),
            ("⫶  Compras", "compras"),
            ("▤  Stock", "stock"),
            ("▦  Depósitos", "depositos"),
            ("▧  Facturación", "facturacion"),
            ("✓  Tareas", "tareas"),
            ("▥  Reportes", "reportes"),
        ])

        manufacturing_items = self.filter_nav_items([
            ("◈  Materias Primas", "materias_primas"),
            ("◉  Compras MP", "compras_mp"),
            ("◆  Productos Terminados", "productos_terminados"),
            ("⚙  BOM", "bom"),
            ("🏭  Producción", "produccion"),
            ("🧪  Lotes", "lotes"),
        ])
        manufacturing_message = None
        manufacturing_title = "FABRICACIÓN"
        if not manufacturing_items:
            manufacturing_title = "FABRICACIÓN 🔒"
            manufacturing_message = LicensingService.get_upgrade_message(
                self.current_user,
                "produccion",
            )
        system_items = []
        if self.current_user["rol"] == "dueno":
            system_items = self.filter_nav_items([
                ("●  Cuentas", "cuentas"),
                ("≡  Movimientos", "movimientos"),
                ("＋  Diagnóstico", "diagnostico"),
                ("⚙  Configuración", "configuracion"),
            ])

        self.create_nav_section(
            "operacion",
            "OPERACIÓN",
            operation_items,
            expanded=True
        )

        self.create_nav_section(
            "gestion",
            "GESTIÓN",
            management_items,
            expanded=False
        )

        self.create_nav_section(
            "fabricacion",
            manufacturing_title,
            manufacturing_items,
            expanded=False,
            empty_message=manufacturing_message,
        )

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
            "cuentas_corrientes": CustomerAccountsView(
                self.content,
                self.current_user
            ),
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
            "lotes": LotsView(
                self.content,
                self.current_user
            ),
            "stock": GestionStockView(
                self.content,
                self.current_user
            ),
            "depositos": WarehousesView(
                self.content,
                self.current_user
            ),
            "caja": CashView(self.content, self.current_user),
            "facturacion": PlaceholderView(self.content, "Facturación"),
            "tareas": TasksView(self.content, self.current_user),
            "reportes": ReportsView(self.content, self.current_user),
            "historial_ventas": SalesHistoryView(
                self.content,
                self.current_user
            ),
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
        self.show_view("caja")

    def apply_license_file(self):
        file_path = filedialog.askopenfilename(
            title="Seleccionar licencia FUSIONA",
            filetypes=[("Licencia FUSIONA", "*.fusionalic")],
        )
        if not file_path:
            return

        try:
            license_info = LicenseServiceV2.apply_license_file(file_path)
            self.current_user["plan"] = license_info["plan"]
            self.current_user["licencia"] = license_info
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            messagebox.showerror("Licencia no aplicada", str(exc))
            return

        try:
            AuditService.log(
                self.current_user,
                "LICENCIA_APLICADA",
                "Licencias",
                f"License ID={license_info['license_id']}; plan={license_info['plan']}",
            )
        except sqlite3.Error as exc:
            messagebox.showwarning(
                "Licencia aplicada con aviso",
                f"La licencia se aplicó, pero no se pudo registrar la auditoría: {exc}",
            )

        messagebox.showinfo(
            "Licencia aplicada",
            f"Plan {license_info['plan']} aplicado correctamente.",
        )
        self.build_ui()
        self.after(300, self.show_recovery_center)
        # start background watcher for stock changes
        self._stock_snapshot = None
        self.start_stock_watcher()
        self.bind(
            "<Configure>",
            self.reposition_alerts_dropdown
        )


    def create_nav_section(
        self,
        key,
        title,
        items,
        expanded=False,
        empty_message=None,
    ):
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

        if not items and empty_message:
            ctk.CTkLabel(
                body,
                text=empty_message,
                wraplength=190,
                justify="left",
                text_color="#AAB4C5",
                font=ctk.CTkFont(size=11),
            ).pack(fill="x", padx=14, pady=(4, 10))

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
        if not self.user_can_access_view(name):
            messagebox.showwarning(
                "Licencia",
                LicensingService.get_upgrade_message(
                    self.current_user,
                    self.get_view_capability(name),
                )
            )
            return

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

        printer_mode = ConfigService.get("modo_impresora", "COM")
        if printer_mode == "WINDOWS":
            printer_target = ConfigService.get("impresora_windows", "").strip()
            printer_label = (
                f"🖨 Impresora USB: {printer_target}"
                if printer_target else "🖨 Impresora USB: sin configurar"
            )
        else:
            printer_target = ConfigService.get("com_impresora", "").strip()
            printer_label = (
                f"🖨 Impresora: {printer_target}"
                if printer_target else "🖨 Impresora: sin configurar"
            )

        scanner_mode = ConfigService.get(
            "modo_lector_barras",
            "Teclado USB (HID)"
        )
        caja = CashService.current()

        values = {
    "printer": (
        printer_label,
        "#16A34A" if printer_target else "#D97706"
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
        bh = 340
        try:
            bx_root = self.alerts_button.winfo_rootx()
            by_root = self.alerts_button.winfo_rooty()
            btn_h = self.alerts_button.winfo_height()

            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()

            x = bx_root
            y = by_root + btn_h + 6

            if y + bh > screen_h:
                y = by_root - bh - 6

            if x + bw > screen_w:
                x = screen_w - bw - 10

            if x < 0:
                x = 10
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
        box = ctk.CTkTextbox(inner, height=220)
        box.pack(fill="both", expand=False, padx=8, pady=(0,8))
        box.configure(state='normal')
        if not alerts:
            box.insert('end', 'No hay alertas activas.')
        else:
            for a in alerts:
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

    def reposition_alerts_dropdown(
        self,
        event=None
    ):

        popup = getattr(
            self,
            "_alerts_dropdown",
            None
        )

        if not popup:
            return

        if not popup.winfo_exists():
            return

        bw = 420
        bh = 340

        bx_root = self.alerts_button.winfo_rootx()
        by_root = self.alerts_button.winfo_rooty()
        btn_h = self.alerts_button.winfo_height()

        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()

        x = bx_root
        y = by_root + btn_h + 6

        if y + bh > screen_h:
            y = by_root - bh - 6

        if x + bw > screen_w:
            x = screen_w - bw - 10

        popup.geometry(
            f"{bw}x{bh}+{x}+{y}"
        )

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
