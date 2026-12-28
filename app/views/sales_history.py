from tkinter import messagebox
from app.services.sales_service import SalesService
import customtkinter as ctk
from app.utils.formatters import format_money

class SalesHistoryView(ctk.CTkFrame):

    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.selected_id = None
        self.user = current_user

        ctk.CTkLabel(
            self,
            text="Historial de ventas",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0,10))

        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.pack(fill="x", pady=(0,8))

        self.search = ctk.CTkEntry(
            filters,
            placeholder_text="Buscar por número de venta, usuario o forma de pago"
        )
        self.search.pack(side="left", fill="x", expand=True)
        self.search.bind("<KeyRelease>", lambda e:self.refresh())

        self.box = ctk.CTkTextbox(self)
        self.box.pack(fill="both", expand=True)
        self.box.bind("<Button-1>", self.select_line)

        self.detail = ctk.CTkTextbox(self, height=180)
        self.detail.pack(fill="x", pady=(8,0))
        self.detail.bind("<Button-1>", self.select_detail_line)

        self.actions = ctk.CTkFrame(self, fg_color="transparent")
        self.actions.pack(fill="x", pady=(8,0))

        self.edit_item_button = ctk.CTkButton(
            self.actions,
            text="Editar línea",
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self.edit_selected_detail_item
        )
        self.edit_item_button.pack(side="left", padx=(0,8))

        self.cancel_item_button = ctk.CTkButton(
            self.actions,
            text="Anular línea",
            fg_color="#D97706",
            hover_color="#B45309",
            command=self.remove_selected_detail_item
        )
        self.cancel_item_button.pack(side="left", padx=(0,8))

        self.cancel_sale_button = ctk.CTkButton(
            self.actions,
            text="Anular venta y reingresar stock",
            fg_color="#B91C1C",
            hover_color="#991B1B",
            command=self.cancel_selected_sale
        )
        self.cancel_sale_button.pack(side="left")

        self.selected_detail_id = None
        self.refresh()

    def refresh(self):

        q = self.search.get().strip() if hasattr(self, "search") else ""

        rows = SalesService.search_history(q)

        self.box.configure(state="normal")
        self.box.delete("1.0", "end")

        for r in rows:

            self.box.insert(
                "end",
                f"ID {r['id']} | Venta N° {r['numero']} | "
                f"{r['fecha']} | "
                f"{r['usuario_nombre'] or r['usuario'] or '-'} | "
                f"{r['forma_pago']} | "
                f"{(r['warehouse_codigo'] or '-') if 'warehouse_codigo' in r.keys() else '-'} - "
                f"{(r['warehouse_nombre'] or '-') if 'warehouse_nombre' in r.keys() else '-'} | "
                f"{format_money(r['total'])}\n"
            )

        self.box.configure(state="disabled")

    def _refresh_sale_detail(self):
        if self.selected_id is None:
            self.detail.configure(state="normal")
            self.detail.delete("1.0", "end")
            self.detail.configure(state="disabled")
            return

        sale = SalesService.get_sale(self.selected_id)
        items = SalesService.get_sale_items(self.selected_id)
        pays = SalesService.get_sale_payments(self.selected_id)

        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")

        if sale:
            self.detail.insert(
                "end",
                f"Venta N° {sale['numero']} | "
                f"Fecha: {sale['fecha']} | "
                f"Total: {format_money(sale['total'])} | "
                f"Pago: {sale['forma_pago']} | "
                f"Estado: {sale.get('estado', 'finalizada')} | "
                f"Depósito: "
                f"{sale.get('warehouse_codigo', '-')} - "
                f"{sale.get('warehouse_nombre', '-')}\n\n"
            )

        self.detail.insert("end", "ARTÍCULOS\n")
        for it in items:
            self.detail.insert(
                "end",
                f"ITEM {it['id']} | {it['descripcion']} | {it['cantidad']:.3f} {it['unidad']} | "
                f"{format_money(it['precio_unitario'])} | Subtotal {format_money(it['subtotal'])}\n"
            )

        self.detail.insert("end", "\nPAGOS\n")
        for p in pays:
            self.detail.insert(
                "end",
                f"- {p['medio']} | {format_money(p['importe'])}"
                + (f" | Ref {p['referencia']}" if p['referencia'] else "")
                + (f" | {p['banco_billetera']}" if p['banco_billetera'] else "")
                + (f" | {p['nombre_pagador']}" if p['nombre_pagador'] else "")
                + "\n"
            )

        self.detail.configure(state="disabled")
        self.selected_detail_id = None
        self.cancel_sale_button.configure(state="normal" if self.selected_id else "disabled")
        self.edit_item_button.configure(state="disabled")
        self.cancel_item_button.configure(state="disabled")

    def select_line(self,event):
        if event is not None:
            idx = self.box.index(f"@{event.x},{event.y} linestart")
            line = self.box.get(idx, f"{idx} lineend")
        else:
            line = ""

        self.box.tag_remove("selected", "1.0", "end")

        if event is not None and not line.startswith("ID "):
            return

        if event is not None:
            try:
                self.selected_id = int(line.split("|")[0].replace("ID", "").strip())
            except:
                return

            line_no = int(float(idx))
            self.box.tag_add("selected", f"{line_no}.0", f"{line_no}.end")
            self.box.tag_config("selected", background="#3b4a5a")

        self._refresh_sale_detail()

    def select_detail_line(self, event):
        idx = self.detail.index(f"@{event.x},{event.y} linestart")
        line = self.detail.get(idx, f"{idx} lineend")

        self.detail.tag_remove("selected_detail", "1.0", "end")
        if not line.startswith("ITEM "):
            self.selected_detail_id = None
            self.cancel_item_button.configure(state="disabled")
            self.edit_item_button.configure(state="disabled")
            return

        try:
            self.selected_detail_id = int(line.split("|")[0].replace("ITEM", "").strip())
        except Exception:
            self.selected_detail_id = None
            self.cancel_item_button.configure(state="disabled")
            self.edit_item_button.configure(state="disabled")
            return

        line_no = int(float(idx))
        self.detail.tag_add("selected_detail", f"{line_no}.0", f"{line_no}.end")
        self.detail.tag_config("selected_detail", background="#3b4a5a")
        self.edit_item_button.configure(state="normal")
        self.cancel_item_button.configure(state="normal")

    def edit_selected_detail_item(self):
        if not self.can_modify_sales():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar ventas."
            )
            return
        if self.selected_detail_id is None:
            return

        import tkinter.simpledialog as simpledialog

        qty = simpledialog.askfloat(
            "Editar cantidad",
            "Ingresá la nueva cantidad para esta línea de venta:",
            initialvalue=0,
            minvalue=0
        )

        if qty is None:
            return

        try:
            SalesService.adjust_sale_item(
                self.user,
                self.selected_detail_id,
                qty
            )
            messagebox.showinfo("Línea ajustada", "La línea de venta fue actualizada correctamente.")
            self.refresh()
            if self.selected_id is not None:
                self._refresh_sale_detail()
        except Exception as exc:
            messagebox.showerror("No se pudo editar la línea", str(exc))

    def remove_selected_detail_item(self):

        if not self.can_modify_sales():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar ventas."
            )
            return

        if self.selected_detail_id is None:
            return

        if not messagebox.askyesno(
            "Anular línea",
            "¿Deseás eliminar esta línea de la venta y reingresar su stock?"
        ):
            return

        try:
            SalesService.adjust_sale_item(
                self.user,
                self.selected_detail_id,
                0
            )
            messagebox.showinfo("Línea anulada", "La línea fue eliminada y el stock fue reingresado.")
            self.refresh()
            if self.selected_id is not None:
                self._refresh_sale_detail()
        except Exception as exc:
            messagebox.showerror("No se pudo eliminar la línea", str(exc))

    def cancel_selected_sale(self):
        if not self.can_modify_sales():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para anular ventas."
            )
            return
        if self.selected_id is None:
            return

        if not messagebox.askyesno(
            "Anular venta",
            "¿Deseás anular esta venta y reingresar el stock de los artículos asociados?"
        ):
            return

        try:
            SalesService.cancel_sale_and_restock(
                self.user,
                self.selected_id
            )
            messagebox.showinfo(
                "Venta anulada",
                "La venta fue anulada y el stock fue reingresado correctamente."
            )
            self.refresh()
            self.detail.configure(state="normal")
            self.detail.delete("1.0", "end")
            self.detail.insert("end", "Venta anulada. El stock fue reingresado.")
            self.detail.configure(state="disabled")
        except Exception as exc:
            messagebox.showerror(
                "No se pudo anular la venta",
                str(exc)
            )

    def can_modify_sales(self):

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
        )