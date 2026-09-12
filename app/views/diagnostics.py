import customtkinter as ctk

from tkinter import messagebox

from app.services.config_service import ConfigService
from app.services.cache_service import CacheService
from app.services.branding_service import BrandingService
from app.services.diagnostics_service import DiagnosticService

class DiagnosticsView(ctk.CTkFrame):

    REQUIRED_TABLES = [
        "configuracion",
        "usuarios",
        "permisos_usuario",
        "auditoria",
        "unidades",
        "categorias",
        "productos",
        "clientes",
        "proveedores",
        "ventas",
        "detalle_ventas",
        "pagos_venta",
        "tickets_emitidos",
        "ventas_suspendidas",
        "caja_sesiones",
        "movimientos_caja",
        "tareas",
        "recuperacion_sesion",
        "ordenes_compra",
        "detalle_orden_compra",
        "recepciones_compra",
        "detalle_recepciones_compra",
        "auditoria_compras",
        "stock_config",
        "stock_alerts"
    ]

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(self, text="Diagnóstico del sistema", font=ctk.CTkFont(size=30, weight="bold")).pack(anchor="w", pady=(0,10))
        self.box = ctk.CTkTextbox(self)
        self.box.pack(fill="both", expand=True)
        buttons = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        buttons.pack(
            fill="x",
            pady=10
        )

        ctk.CTkButton(
            buttons,
            text="Ejecutar diagnóstico",
            command=self.refresh
        ).pack(
            side="right"
        )

        ctk.CTkButton(
            buttons,
            text="Limpiar caché",
            command=self.clear_cache
        ).pack(
            side="right",
            padx=10
        )
        
        self.refresh()

    def refresh(self):

        lines = [
            BrandingService.get_full_branding(),
            ""
        ]

        try:

            existing = DiagnosticService.get_tables()

            for table in self.REQUIRED_TABLES:
                lines.append(
                    ("✔ " if table in existing else "✘ ")
                    + f"Tabla {table}"
                )

            lines += [
                "",
                f"Tema: {ConfigService.get('tema', 'dark')}",
                f"Color: {ConfigService.get('color_principal', 'green')}",
                f"Terminal: {ConfigService.get('terminal_nombre', 'CAJA-1')}"
            ]

        except Exception as exc:

            lines.append(
                f"✘ Error de diagnóstico: {exc}"
            )

        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert(
            "1.0",
            "\n".join(lines)
        )
        self.box.configure(state="disabled")

    def clear_cache(self):

        try:

            total = CacheService.clear()

            messagebox.showinfo(
                "Caché",
                f"Se eliminaron {total} elementos temporales."
            )

        except Exception as exc:

            messagebox.showerror(
                "Caché",
                f"No se pudo completar la limpieza:\n\n{exc}"
            )