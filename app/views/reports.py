import csv
import json
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk
from openpyxl import Workbook

from app.services.report_service import ReportService
from app.utils.formatters import format_money, format_qty


class ReportsView(ctk.CTkFrame):
    REPORTS = [
        "Dashboard",
        "Ventas",
        "Inventario",
        "Compras",
        "Producción",
        "Calidad",
        "Trazabilidad",
    ]

    def __init__(self, master, user):
        super().__init__(master, fg_color="transparent")
        self.user = user
        self.current_report = "Dashboard"
        self.filters = {}
        self.report_rows = []
        self.report_summary = {}

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Reportes",
            font=ctk.CTkFont(size=28, weight="bold")
        ).grid(row=0, column=0, sticky="w")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e")

        self.report_selector = ctk.CTkOptionMenu(
            actions,
            values=self.REPORTS,
            command=self.on_report_change,
            width=180,
        )
        self.report_selector.set("Dashboard")
        self.report_selector.grid(row=0, column=0, padx=(0, 8))

        self.export_format = ctk.CTkOptionMenu(
            actions,
            values=["Excel", "CSV", "JSON", "XML"],
            width=120,
        )
        self.export_format.set("Excel")
        self.export_format.grid(row=0, column=1, padx=(0, 8))

        self.export_button = ctk.CTkButton(
            actions,
            text="Exportar",
            command=self.export_active_report,
            width=120,
        )
        self.export_button.grid(row=0, column=2)

        self.filters_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.filters_frame.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))

        self.results_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.results_frame.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.results_frame.grid_columnconfigure(0, weight=1)

        self.kpi_frame = ctk.CTkFrame(self.results_frame, fg_color="transparent")
        self.kpi_frame.grid(row=0, column=0, sticky="ew")
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.summary_box = ctk.CTkTextbox(self.results_frame, height=90, wrap="word")
        self.summary_box.grid(row=1, column=0, sticky="ew", pady=(8, 8))
        self.summary_box.configure(state="disabled")

        self.results_box = ctk.CTkTextbox(self.results_frame, height=380, wrap="word")
        self.results_box.grid(row=2, column=0, sticky="nsew")
        self.results_box.configure(state="disabled")

        self.on_report_change("Dashboard")

    def _clear_frame(self, frame):
        for child in frame.winfo_children():
            child.destroy()

    def _set_filters(self, fields):
        self._clear_frame(self.filters_frame)
        self.filters = {}
        if not fields:
            return

        self.filters_frame.grid_columnconfigure(tuple(range(max(len(fields) + 1, 1))), weight=1)
        self.filters_frame.grid_rowconfigure(0, weight=1)

        for idx, field in enumerate(fields):
            key, label, widget_type, values = field
            field_frame = ctk.CTkFrame(self.filters_frame, fg_color="transparent")
            field_frame.grid(row=0, column=idx, sticky="ew", padx=(0, 8))
            field_frame.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(field_frame, text=label, anchor="w").grid(
                row=0, column=0, sticky="ew", pady=(0, 4)
            )

            if widget_type == "entry":
                entry = ctk.CTkEntry(field_frame, width=170)
                entry.grid(row=1, column=0, sticky="ew")
                self.filters[key] = entry
            elif widget_type == "select":
                option = ctk.CTkOptionMenu(field_frame, values=values, width=170)
                option.set(values[0])
                option.grid(row=1, column=0, sticky="ew")
                self.filters[key] = option

        refresh = ctk.CTkButton(
            self.filters_frame,
            text="Actualizar",
            width=110,
            command=self.render_active_report,
        )
        refresh.grid(row=0, column=len(fields), sticky="ew", padx=(8, 0))

    def on_report_change(self, report_name):
        self.current_report = report_name
        self.render_active_report()

    def render_active_report(self):
        if self.current_report == "Dashboard":
            self._set_filters([
                ("desde", "Desde", "entry", None),
                ("hasta", "Hasta", "entry", None),
            ])
            self.render_dashboard()
            return

        if self.current_report == "Ventas":
            self._set_filters([
                ("desde", "Desde", "entry", None),
                ("hasta", "Hasta", "entry", None),
                ("forma_pago", "Pago", "select", ["Todos", "Efectivo", "Tarjeta", "Transferencia", "Mercado Pago", "Crédito"]),
            ])
            self.render_sales_report()
            return

        if self.current_report == "Inventario":
            self._set_filters([
                ("desde", "Desde", "entry", None),
                ("hasta", "Hasta", "entry", None),
                ("estado", "Estado", "select", ["Todos", "Bajo stock", "Normal", "Sin stock"]),
            ])
            self.render_inventory_report()
            return

        if self.current_report == "Compras":
            self._set_filters([
                ("desde", "Desde", "entry", None),
                ("hasta", "Hasta", "entry", None),
                ("estado", "Estado", "select", ["Todos", "Borrador", "Recibida", "Cerrada", "En proceso"]),
            ])
            self.render_purchase_report()
            return

        if self.current_report == "Producción":
            self._set_filters([
                ("desde", "Desde", "entry", None),
                ("hasta", "Hasta", "entry", None),
                ("estado", "Estado", "select", ["Todos", "Pendiente", "En proceso", "Completada", "Cancelada"]),
            ])
            self.render_production_report()
            return

        if self.current_report == "Calidad":
            self._set_filters([
                ("desde", "Desde", "entry", None),
                ("hasta", "Hasta", "entry", None),
                ("estado", "Estado", "select", ["Todos", "APROBADO", "PENDIENTE", "SCRAP"]),
            ])
            self.render_quality_report()
            return

        self._set_filters([
            ("desde", "Desde", "entry", None),
            ("hasta", "Hasta", "entry", None),
            ("producto", "Producto", "entry", None),
        ])
        self.render_traceability_report()

    def render_dashboard(self):
        start_date = self.filters.get("desde").get().strip() if "desde" in self.filters else ""
        end_date = self.filters.get("hasta").get().strip() if "hasta" in self.filters else ""
        summary = ReportService.get_dashboard_summary(start_date=start_date or None, end_date=end_date or None)
        self._clear_frame(self.kpi_frame)
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        cards = [
            ("Ventas del mes", format_money(summary["ventas_mes"]), f"{summary['ventas_cantidad']} ventas"),
            ("Compras del mes", format_money(summary["compras_mes"]), f"{summary['compras_cantidad']} órdenes"),
            ("Stock valorizado", format_money(summary["valor_stock"]), f"{format_qty(summary['unidades_stock'])} unidades"),
            ("Producción mes", format_qty(summary["produccion_mes"]), f"{summary['ordenes_produccion']} órdenes"),
            ("Lotes aprobados", str(summary["lotes_aprobados"]), f"Pendientes: {summary['lotes_pendientes']} | Scrap: {summary['lotes_scrap']}"),
            ("Trazabilidad", str(summary["trazabilidad_registros"]), "Registros vinculados a ventas"),
            ("Alertas activas", str(summary["alertas_stock_activas"]), f"Productos bajo stock: {summary['productos_bajo_stock']}"),
            ("Lotes totales", str(summary["lotes_total"]), "Estado general de calidad"),
        ]

        for idx, (title, value, detail) in enumerate(cards):
            row, col = divmod(idx, 4)
            frame = ctk.CTkFrame(
                self.kpi_frame,
                corner_radius=14,
                border_width=1,
                fg_color=("#F8FAFC", "#111827"),
            )
            frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color=("#475569", "#CBD5E1")).pack(anchor="w", padx=16, pady=(14, 0))
            ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=16, pady=(6, 0))
            ctk.CTkLabel(frame, text=detail, font=ctk.CTkFont(size=11), text_color=("#64748B", "#94A3B8")).pack(anchor="w", padx=16, pady=(0, 14))

        info = [
            "Dashboard ejecutivo",
            f"Ventas del mes: {format_money(summary['ventas_mes'])} ({summary['ventas_cantidad']} ventas)",
            f"Compras del mes: {format_money(summary['compras_mes'])} ({summary['compras_cantidad']} órdenes)",
            f"Stock valorizado: {format_money(summary['valor_stock'])} ({format_qty(summary['unidades_stock'])} unidades)",
            f"Producción del mes: {format_qty(summary['produccion_mes'])} ({summary['ordenes_produccion']} órdenes)",
            f"Lotes: {summary['lotes_total']} total | Aprobados: {summary['lotes_aprobados']} | Pendientes: {summary['lotes_pendientes']} | Scrap: {summary['lotes_scrap']}",
            f"Trazabilidad: {summary['trazabilidad_registros']} registros",
            f"Alertas de stock activas: {summary['alertas_stock_activas']} | Productos bajo stock: {summary['productos_bajo_stock']}",
        ]
        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert("end", "\n".join(f"• {line}" for line in info))
        self.summary_box.configure(state="disabled")
        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")
        self.results_box.insert("end", "Resumen del desempeño del mes actual.")
        self.results_box.configure(state="disabled")
        self.report_rows = []
        self.report_summary = summary

    def render_sales_report(self):
        start_date = self.filters.get("desde").get().strip() if "desde" in self.filters else ""
        end_date = self.filters.get("hasta").get().strip() if "hasta" in self.filters else ""
        forma_pago = self.filters.get("forma_pago").get().strip() if "forma_pago" in self.filters else "Todos"
        if forma_pago == "Todos":
            forma_pago = None

        rows = ReportService.get_sales_report(
            start_date=start_date or None,
            end_date=end_date or None,
            forma_pago=forma_pago,
        )
        summary = ReportService.get_sales_report_summary(
            start_date=start_date or None,
            end_date=end_date or None,
            forma_pago=forma_pago,
        )

        self.report_rows = rows
        self.report_summary = summary

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert(
            "end",
            "\n".join([
                f"Ventas: {summary['cantidad']}",
                f"Total: $ {summary['total']:,.2f}",
                f"Promedio: $ {summary['promedio']:,.2f}",
                "Formas de pago: " + ", ".join(f"{k}: {v}" for k, v in summary["pagos"].items()) if summary["pagos"] else "Formas de pago: sin datos",
            ])
        )
        self.summary_box.configure(state="disabled")

        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")

        if not rows:
            self.results_box.insert("end", "Sin ventas para el filtro seleccionado.")
            self.results_box.configure(state="disabled")
            return

        header = f"{'N°':>6} | {'Fecha':<12} | {'Cliente':<20} | {'Vendedor':<18} | {'Pago':<14} | {'Estado':<12} | {'Total':>12} | {'Detalle'}\n"
        header += "-" * 180 + "\n"
        self.results_box.insert("end", header)
        for row in rows:
            detail = row["detalle"] or "-"
            if len(detail) > 140:
                detail = detail[:137] + "..."
            line = f"{row['numero']:>6} | {row['fecha']:<12} | {row['cliente']:<20} | {row['vendedor']:<18} | {row['forma_pago']:<14} | {row['estado']:<12} | ${row['total']:>10,.2f} | {detail}\n"
            self.results_box.insert("end", line)
        self.results_box.configure(state="disabled")

    def render_inventory_report(self):
        estado = self.filters.get("estado").get().strip() if "estado" in self.filters else "Todos"
        rows = ReportService.get_inventory_report(estado=None if estado == "Todos" else estado)
        summary = ReportService.get_inventory_report_summary(estado=None if estado == "Todos" else estado)

        self.report_rows = rows
        self.report_summary = summary

        self._clear_frame(self.kpi_frame)
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        cards = [
            ("Stock total", format_qty(summary["stock_total"]), f"{summary['cantidad']} productos"),
            ("Valor total", format_money(summary["valor_total"]), "Stock valorizado"),
            ("Bajo stock", str(summary["bajo_stock"]), "Productos con alerta"),
            ("Sin stock", str(summary["sin_stock"]), "Sin existencia"),
        ]

        for idx, (title, value, detail) in enumerate(cards):
            row, col = divmod(idx, 4)
            frame = ctk.CTkFrame(
                self.kpi_frame,
                corner_radius=14,
                border_width=1,
                fg_color=("#F8FAFC", "#111827"),
            )
            frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color=("#475569", "#CBD5E1")).pack(anchor="w", padx=16, pady=(14, 0))
            ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=16, pady=(6, 0))
            ctk.CTkLabel(frame, text=detail, font=ctk.CTkFont(size=11), text_color=("#64748B", "#94A3B8")).pack(anchor="w", padx=16, pady=(0, 14))

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert(
            "end",
            "\n".join([
                f"Productos: {summary['cantidad']}",
                f"Stock total: {format_qty(summary['stock_total'])}",
                f"Valor total: {format_money(summary['valor_total'])}",
                f"Bajo stock: {summary['bajo_stock']}",
                f"Sin stock: {summary['sin_stock']}",
                f"Normal: {summary['normal']}",
            ]),
        )
        self.summary_box.configure(state="disabled")

        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")

        if not rows:
            self.results_box.insert("end", "Sin productos para el filtro seleccionado.")
            self.results_box.configure(state="disabled")
            return

        header = f"{'Código':<12} | {'Producto':<24} | {'Stock':>10} | {'Mín.':>8} | {'Precio':>12} | {'Valor':>14} | {'Estado':<12} | {'Depósito'}\n"
        header += "-" * 180 + "\n"
        self.results_box.insert("end", header)
        for row in rows:
            detalle_deposito = row["depositos"]
            if len(detalle_deposito) > 70:
                detalle_deposito = detalle_deposito[:67] + "..."
            line = (
                f"{row['codigo']:<12} | {row['producto']:<24} | {row['stock']:>10.2f} | {row['stock_minimo']:>8.2f} | "
                f"${row['precio_venta']:>10,.2f} | ${row['valor_stock']:>12,.2f} | {row['estado']:<12} | {detalle_deposito}\n"
            )
            self.results_box.insert("end", line)
        self.results_box.configure(state="disabled")

    def render_purchase_report(self):
        start_date = self.filters.get("desde").get().strip() if "desde" in self.filters else ""
        end_date = self.filters.get("hasta").get().strip() if "hasta" in self.filters else ""
        estado = self.filters.get("estado").get().strip() if "estado" in self.filters else "Todos"
        estado = None if estado == "Todos" else estado

        rows = ReportService.get_purchase_report(
            start_date=start_date or None,
            end_date=end_date or None,
            estado=estado,
        )
        summary = ReportService.get_purchase_report_summary(
            start_date=start_date or None,
            end_date=end_date or None,
            estado=estado,
        )

        self.report_rows = rows
        self.report_summary = summary

        self._clear_frame(self.kpi_frame)
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        cards = [
            ("Órdenes", str(summary["cantidad"]), "Compras del período"),
            ("Total", format_money(summary["total"]), "Monto acumulado"),
            ("Pendientes", str(summary["pendientes"]), "En curso o borrador"),
            ("Cerradas", str(summary["cerradas"]), "Recibidas/cerradas"),
        ]

        for idx, (title, value, detail) in enumerate(cards):
            row, col = divmod(idx, 4)
            frame = ctk.CTkFrame(
                self.kpi_frame,
                corner_radius=14,
                border_width=1,
                fg_color=("#F8FAFC", "#111827"),
            )
            frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color=("#475569", "#CBD5E1")).pack(anchor="w", padx=16, pady=(14, 0))
            ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=16, pady=(6, 0))
            ctk.CTkLabel(frame, text=detail, font=ctk.CTkFont(size=11), text_color=("#64748B", "#94A3B8")).pack(anchor="w", padx=16, pady=(0, 14))

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert(
            "end",
            "\n".join([
                f"Compras: {summary['cantidad']}",
                f"Total: {format_money(summary['total'])}",
                f"Pendientes: {summary['pendientes']}",
                f"Cerradas/recibidas: {summary['cerradas']}",
            ]),
        )
        self.summary_box.configure(state="disabled")

        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")

        if not rows:
            self.results_box.insert("end", "Sin compras para el filtro seleccionado.")
            self.results_box.configure(state="disabled")
            return

        header = f"{'N°':>6} | {'Fecha':<12} | {'Proveedor':<22} | {'Usuario':<18} | {'Estado':<12} | {'Total':>12} | {'Detalle'}\n"
        header += "-" * 180 + "\n"
        self.results_box.insert("end", header)
        for row in rows:
            detalle = row["detalle"] or "-"
            if len(detalle) > 140:
                detalle = detalle[:137] + "..."
            line = f"{row['numero']:>6} | {row['fecha']:<12} | {row['proveedor']:<22} | {row['usuario']:<18} | {row['estado']:<12} | ${row['total']:>10,.2f} | {detalle}\n"
            self.results_box.insert("end", line)
        self.results_box.configure(state="disabled")

    def render_production_report(self):
        start_date = self.filters.get("desde").get().strip() if "desde" in self.filters else ""
        end_date = self.filters.get("hasta").get().strip() if "hasta" in self.filters else ""
        estado = self.filters.get("estado").get().strip() if "estado" in self.filters else "Todos"
        estado = None if estado == "Todos" else estado

        rows = ReportService.get_production_report(
            start_date=start_date or None,
            end_date=end_date or None,
            estado=estado,
        )
        summary = ReportService.get_production_report_summary(
            start_date=start_date or None,
            end_date=end_date or None,
            estado=estado,
        )

        self.report_rows = rows
        self.report_summary = summary

        self._clear_frame(self.kpi_frame)
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        cards = [
            ("Órdenes", str(summary["cantidad"]), "Totales"),
            ("Cantidad", format_qty(summary["total_qty"]), "Unidades programadas"),
            ("Pendientes", str(summary["pendientes"]), "En producción"),
            ("Completadas", str(summary["completadas"]), "Finalizadas"),
        ]

        for idx, (title, value, detail) in enumerate(cards):
            row, col = divmod(idx, 4)
            frame = ctk.CTkFrame(self.kpi_frame, corner_radius=14, border_width=1, fg_color=("#F8FAFC", "#111827"))
            frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color=("#475569", "#CBD5E1")).pack(anchor="w", padx=16, pady=(14, 0))
            ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=16, pady=(6, 0))
            ctk.CTkLabel(frame, text=detail, font=ctk.CTkFont(size=11), text_color=("#64748B", "#94A3B8")).pack(anchor="w", padx=16, pady=(0, 14))

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert(
            "end",
            "\n".join([
                f"Órdenes: {summary['cantidad']}",
                f"Cantidad total: {format_qty(summary['total_qty'])}",
                f"Pendientes: {summary['pendientes']}",
                f"Completadas: {summary['completadas']}",
                f"Canceladas: {summary['canceladas']}",
            ]),
        )
        self.summary_box.configure(state="disabled")

        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")

        if not rows:
            self.results_box.insert("end", "Sin órdenes de producción para el filtro seleccionado.")
            self.results_box.configure(state="disabled")
            return

        header = f"{'ID':>4} | {'Producto':<22} | {'Cantidad':>10} | {'Estado':<12} | {'Inicio':<12} | {'Finaliza':<12} | {'Usuario':<14} | {'Observaciones'}\n"
        header += "-" * 180 + "\n"
        self.results_box.insert("end", header)
        for row in rows:
            obs = row["observaciones"] or "-"
            if len(obs) > 90:
                obs = obs[:87] + "..."
            fecha_fin = row["fecha_finalizacion"][:10] if row["fecha_finalizacion"] else "-"
            line = f"{row['id']:>4} | {row['producto']:<22} | {row['cantidad']:>10.2f} | {row['estado']:<12} | {row['fecha_creacion'][:10]:<12} | {fecha_fin:<12} | {row['usuario']:<14} | {obs}\n"
            self.results_box.insert("end", line)
        self.results_box.configure(state="disabled")

    def render_quality_report(self):
        start_date = self.filters.get("desde").get().strip() if "desde" in self.filters else ""
        end_date = self.filters.get("hasta").get().strip() if "hasta" in self.filters else ""
        estado = self.filters.get("estado").get().strip() if "estado" in self.filters else "Todos"
        estado = None if estado == "Todos" else estado

        rows = ReportService.get_quality_report(
            start_date=start_date or None,
            end_date=end_date or None,
            estado=estado,
        )
        summary = ReportService.get_quality_report_summary(
            start_date=start_date or None,
            end_date=end_date or None,
            estado=estado,
        )

        self.report_rows = rows
        self.report_summary = summary

        self._clear_frame(self.kpi_frame)
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        cards = [
            ("Lotes", str(summary["cantidad"]), "Total del período"),
            ("Aprobados", str(summary["aprobados"]), "Sin observación"),
            ("Pendientes", str(summary["pendientes"]), "En control de calidad"),
            ("Scrap", str(summary["scrap"]), "Rechazados"),
        ]

        for idx, (title, value, detail) in enumerate(cards):
            row, col = divmod(idx, 4)
            frame = ctk.CTkFrame(
                self.kpi_frame,
                corner_radius=14,
                border_width=1,
                fg_color=("#F8FAFC", "#111827"),
            )
            frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color=("#475569", "#CBD5E1")).pack(anchor="w", padx=16, pady=(14, 0))
            ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=16, pady=(6, 0))
            ctk.CTkLabel(frame, text=detail, font=ctk.CTkFont(size=11), text_color=("#64748B", "#94A3B8")).pack(anchor="w", padx=16, pady=(0, 14))

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert(
            "end",
            "\n".join([
                f"Lotes: {summary['cantidad']}",
                f"Aprobados: {summary['aprobados']}",
                f"Pendientes: {summary['pendientes']}",
                f"Scrap: {summary['scrap']}",
            ]),
        )
        self.summary_box.configure(state="disabled")

        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")

        if not rows:
            self.results_box.insert("end", "Sin lotes para el filtro seleccionado.")
            self.results_box.configure(state="disabled")
            return

        header = f"{'ID':>4} | {'Lote':<12} | {'Producto':<18} | {'Cant.':>8} | {'Stock':>10} | {'Estado':<12} | {'Usuario':<14} | {'Motivo':<16} | {'Observación'}\n"
        header += "-" * 220 + "\n"
        self.results_box.insert("end", header)
        for row in rows:
            observe = (row["observacion_calidad"] or "-")
            if len(observe) > 40:
                observe = observe[:37] + "..."
            line = (
                f"{row['id']:>4} | {row['codigo']:<12} | {row['producto']:<18} | {row['cantidad']:>8.2f} | {row['stock_disponible']:>10.2f} | {row['estado_calidad']:<12} | {row['usuario_calidad']:<14} | {str(row['motivo_calidad'] or '-'):<16} | {observe}\n"
            )
            self.results_box.insert("end", line)
        self.results_box.configure(state="disabled")

    def render_traceability_report(self):
        start_date = self.filters.get("desde").get().strip() if "desde" in self.filters else ""
        end_date = self.filters.get("hasta").get().strip() if "hasta" in self.filters else ""
        producto = self.filters.get("producto").get().strip() if "producto" in self.filters else ""

        rows = ReportService.get_traceability_report(
            start_date=start_date or None,
            end_date=end_date or None,
            producto=producto or None,
        )
        summary = ReportService.get_traceability_report_summary(
            start_date=start_date or None,
            end_date=end_date or None,
            producto=producto or None,
        )

        self.report_rows = rows
        self.report_summary = summary

        self._clear_frame(self.kpi_frame)
        self.kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        cards = [
            ("Registros", str(summary["cantidad"]), "Movimientos del período"),
            ("Cantidad", format_qty(summary["total_qty"]), "Unidades vinculadas"),
            ("Ventas", str(summary["ventas"]), "Pedidos relacionados"),
            ("Clientes", str(summary["clientes"]), "Clientes afectados"),
        ]

        for idx, (title, value, detail) in enumerate(cards):
            row, col = divmod(idx, 4)
            frame = ctk.CTkFrame(
                self.kpi_frame,
                corner_radius=14,
                border_width=1,
                fg_color=("#F8FAFC", "#111827"),
            )
            frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color=("#475569", "#CBD5E1")).pack(anchor="w", padx=16, pady=(14, 0))
            ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=16, pady=(6, 0))
            ctk.CTkLabel(frame, text=detail, font=ctk.CTkFont(size=11), text_color=("#64748B", "#94A3B8")).pack(anchor="w", padx=16, pady=(0, 14))

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert(
            "end",
            "\n".join([
                f"Registros: {summary['cantidad']}",
                f"Cantidad vinculada: {format_qty(summary['total_qty'])}",
                f"Ventas: {summary['ventas']}",
                f"Clientes: {summary['clientes']}",
                f"Lotes: {summary['lotes']}",
            ]),
        )
        self.summary_box.configure(state="disabled")

        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")

        if not rows:
            self.results_box.insert("end", "Sin trazabilidad para el filtro seleccionado.")
            self.results_box.configure(state="disabled")
            return

        header = f"{'Fecha':<12} | {'Venta':>8} | {'Cliente':<18} | {'Vendedor':<16} | {'Lote':<12} | {'Producto':<18} | {'Cant.':>8} | {'Pago':<14} | {'Detalle'}\n"
        header += "-" * 220 + "\n"
        self.results_box.insert("end", header)
        for row in rows:
            detail = row["detalle_producto"] or "-"
            if len(detail) > 30:
                detail = detail[:27] + "..."
            line = (
                f"{row['fecha'][:10]:<12} | {row['numero_venta']:>8} | {row['cliente']:<18} | {row['vendedor']:<16} | {row['lote_codigo']:<12} | {row['producto']:<18} | {row['cantidad']:>8.2f} | {row['forma_pago']:<14} | {detail}\n"
            )
            self.results_box.insert("end", line)
        self.results_box.configure(state="disabled")

    def render_placeholder_report(self, title, message):
        self._clear_frame(self.kpi_frame)
        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert("end", f"{title}:\n{message}")
        self.summary_box.configure(state="disabled")
        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")
        self.results_box.insert("end", "Reporte en preparación para esta etapa del roadmap.")
        self.results_box.configure(state="disabled")
        self.report_rows = []
        self.report_summary = {"title": title, "message": message}

    def _export_rows_to_excel(self, file_path):
        if not file_path.lower().endswith(".xlsx"):
            file_path = f"{file_path}.xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = self.current_report

        if self.current_report == "Dashboard":
            ws.append(["Indicador", "Valor", "Detalle"])
            for key, value in [
                ("Ventas del mes", format_money(self.report_summary.get("ventas_mes", 0))),
                ("Compras del mes", format_money(self.report_summary.get("compras_mes", 0))),
                ("Stock valorizado", format_money(self.report_summary.get("valor_stock", 0))),
                ("Producción del mes", format_qty(self.report_summary.get("produccion_mes", 0))),
            ]:
                ws.append([key, value, ""])
        elif self.current_report == "Inventario":
            ws.append(["Codigo", "Producto", "Unidad", "Stock", "Stock mínimo", "Precio venta", "Valor stock", "Estado", "Depósitos"])
            for row in self.report_rows:
                ws.append([
                    row.get("codigo"),
                    row.get("producto"),
                    row.get("unidad"),
                    row.get("stock"),
                    row.get("stock_minimo"),
                    row.get("precio_venta"),
                    row.get("valor_stock"),
                    row.get("estado"),
                    row.get("depositos"),
                ])
        elif self.current_report == "Compras":
            ws.append(["Numero", "Fecha", "Proveedor", "Usuario", "Estado", "Total", "Detalle"])
            for row in self.report_rows:
                ws.append([
                    row.get("numero"),
                    row.get("fecha"),
                    row.get("proveedor"),
                    row.get("usuario"),
                    row.get("estado"),
                    row.get("total"),
                    row.get("detalle"),
                ])
        elif self.current_report == "Producción":
            ws.append(["ID", "Producto", "Cantidad", "Estado", "Fecha creación", "Fecha finalización", "Usuario", "Observaciones"])
            for row in self.report_rows:
                ws.append([
                    row.get("id"),
                    row.get("producto"),
                    row.get("cantidad"),
                    row.get("estado"),
                    row.get("fecha_creacion"),
                    row.get("fecha_finalizacion"),
                    row.get("usuario"),
                    row.get("observaciones"),
                ])
        elif self.current_report == "Calidad":
            ws.append(["ID", "Lote", "Producto", "Cantidad", "Stock disponible", "Estado calidad", "Usuario", "Fecha calidad", "Motivo", "Observación"])
            for row in self.report_rows:
                ws.append([
                    row.get("id"),
                    row.get("codigo"),
                    row.get("producto"),
                    row.get("cantidad"),
                    row.get("stock_disponible"),
                    row.get("estado_calidad"),
                    row.get("usuario_calidad"),
                    row.get("fecha_calidad"),
                    row.get("motivo_calidad"),
                    row.get("observacion_calidad"),
                ])
        elif self.current_report == "Trazabilidad":
            ws.append(["Fecha", "Venta", "Cliente", "Vendedor", "Lote", "Producto", "Cantidad", "Pago", "Detalle"])
            for row in self.report_rows:
                ws.append([
                    row.get("fecha"),
                    row.get("numero_venta"),
                    row.get("cliente"),
                    row.get("vendedor"),
                    row.get("lote_codigo"),
                    row.get("producto"),
                    row.get("cantidad"),
                    row.get("forma_pago"),
                    row.get("detalle_producto"),
                ])
        else:
            ws.append(["Numero", "Fecha", "Cliente", "Vendedor", "Pago", "Estado", "Total", "Detalle"])
            for row in self.report_rows:
                ws.append([
                    row.get("numero"),
                    row.get("fecha"),
                    row.get("cliente"),
                    row.get("vendedor"),
                    row.get("forma_pago"),
                    row.get("estado"),
                    row.get("total"),
                    row.get("detalle"),
                ])

        wb.save(file_path)
        return file_path

    def _export_rows_to_csv(self, file_path):
        if not file_path.lower().endswith(".csv"):
            file_path = f"{file_path}.csv"

        rows = self.report_rows if self.current_report in {"Ventas", "Inventario", "Compras", "Producción", "Calidad", "Trazabilidad"} else []
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if self.current_report == "Inventario":
                writer.writerow(["Codigo", "Producto", "Unidad", "Stock", "Stock mínimo", "Precio venta", "Valor stock", "Estado", "Depósitos"])
                for row in rows:
                    writer.writerow([
                        row.get("codigo"),
                        row.get("producto"),
                        row.get("unidad"),
                        row.get("stock"),
                        row.get("stock_minimo"),
                        row.get("precio_venta"),
                        row.get("valor_stock"),
                        row.get("estado"),
                        row.get("depositos"),
                    ])
            elif self.current_report == "Compras":
                writer.writerow(["Numero", "Fecha", "Proveedor", "Usuario", "Estado", "Total", "Detalle"])
                for row in rows:
                    writer.writerow([
                        row.get("numero"),
                        row.get("fecha"),
                        row.get("proveedor"),
                        row.get("usuario"),
                        row.get("estado"),
                        row.get("total"),
                        row.get("detalle"),
                    ])
            elif self.current_report == "Producción":
                writer.writerow(["ID", "Producto", "Cantidad", "Estado", "Fecha creación", "Fecha finalización", "Usuario", "Observaciones"])
                for row in rows:
                    writer.writerow([
                        row.get("id"),
                        row.get("producto"),
                        row.get("cantidad"),
                        row.get("estado"),
                        row.get("fecha_creacion"),
                        row.get("fecha_finalizacion"),
                        row.get("usuario"),
                        row.get("observaciones"),
                    ])
            elif self.current_report == "Calidad":
                writer.writerow(["ID", "Lote", "Producto", "Cantidad", "Stock disponible", "Estado calidad", "Usuario", "Fecha calidad", "Motivo", "Observación"])
                for row in rows:
                    writer.writerow([
                        row.get("id"),
                        row.get("codigo"),
                        row.get("producto"),
                        row.get("cantidad"),
                        row.get("stock_disponible"),
                        row.get("estado_calidad"),
                        row.get("usuario_calidad"),
                        row.get("fecha_calidad"),
                        row.get("motivo_calidad"),
                        row.get("observacion_calidad"),
                    ])
            elif self.current_report == "Trazabilidad":
                writer.writerow(["Fecha", "Venta", "Cliente", "Vendedor", "Lote", "Producto", "Cantidad", "Pago", "Detalle"])
                for row in rows:
                    writer.writerow([
                        row.get("fecha"),
                        row.get("numero_venta"),
                        row.get("cliente"),
                        row.get("vendedor"),
                        row.get("lote_codigo"),
                        row.get("producto"),
                        row.get("cantidad"),
                        row.get("forma_pago"),
                        row.get("detalle_producto"),
                    ])
            else:
                writer.writerow(["Numero", "Fecha", "Cliente", "Vendedor", "Pago", "Estado", "Total", "Detalle"])
                for row in rows:
                    writer.writerow([
                        row.get("numero"),
                        row.get("fecha"),
                        row.get("cliente"),
                        row.get("vendedor"),
                        row.get("forma_pago"),
                        row.get("estado"),
                        row.get("total"),
                        row.get("detalle"),
                    ])
        return file_path

    def _export_rows_to_json(self, file_path):
        if not file_path.lower().endswith(".json"):
            file_path = f"{file_path}.json"

        payload = {
            "report": self.current_report,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "summary": self.report_summary,
            "rows": self.report_rows,
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return file_path

    def _export_rows_to_xml(self, file_path):
        if not file_path.lower().endswith(".xml"):
            file_path = f"{file_path}.xml"

        rows = self.report_rows if self.current_report in {"Ventas", "Inventario", "Compras", "Producción", "Calidad", "Trazabilidad"} else []
        xml_lines = [
            "<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
            f"<report name=\"{self.current_report}\">",
        ]
        for row in rows:
            xml_lines.append("  <row>")
            for key, value in row.items():
                safe = str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                xml_lines.append(f"    <{key}>{safe}</{key}>")
            xml_lines.append("  </row>")
        xml_lines.append("</report>")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(xml_lines))
        return file_path

    def export_active_report(self):
        if not self.user or self.user.get("rol") != "dueno":
            messagebox.showwarning("Permiso", "Solo el dueño puede exportar reportes.")
            return

        export_format = self.export_format.get()
        target = filedialog.asksaveasfilename(
            defaultextension=f".{export_format.lower() if export_format != 'Excel' else 'xlsx'}",
            filetypes=[
                ("Excel", "*.xlsx"),
                ("CSV", "*.csv"),
                ("JSON", "*.json"),
                ("XML", "*.xml"),
            ],
            initialfile=f"FUSIONAERP_{self.current_report}_{datetime.now().strftime('%Y%m%d_%H%M')}",
            title="Exportar reporte",
        )

        if not target:
            return

        try:
            if export_format == "Excel":
                result = self._export_rows_to_excel(target)
            elif export_format == "CSV":
                result = self._export_rows_to_csv(target)
            elif export_format == "JSON":
                result = self._export_rows_to_json(target)
            else:
                result = self._export_rows_to_xml(target)
            messagebox.showinfo("Exportación", f"Reporte exportado correctamente:\n{result}")
        except Exception as exc:
            messagebox.showerror("Exportación", f"No se pudo exportar:\n{exc}")
