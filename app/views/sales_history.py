from app.services.sales_service import SalesService
import customtkinter as ctk

class SalesHistoryView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.selected_id = None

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
                f"$ {r['total']:.2f}\n"
            )

        self.box.configure(state="disabled")

    def select_line(self,event):
        idx = self.box.index(f"@{event.x},{event.y} linestart")
        line = self.box.get(idx,f"{idx} lineend")

        self.box.tag_remove("selected","1.0","end")

        if not line.startswith("ID "):
            return

        try:
            self.selected_id = int(line.split("|")[0].replace("ID","").strip())
        except:
            return

        line_no = int(float(idx))
        self.box.tag_add("selected",f"{line_no}.0",f"{line_no}.end")
        self.box.tag_config("selected",background="#3b4a5a")

        sale = SalesService.get_sale(
            self.selected_id
        )

        items = SalesService.get_sale_items(
            self.selected_id
        )

        pays = SalesService.get_sale_payments(
            self.selected_id
        )

        self.detail.configure(state="normal")
        self.detail.delete("1.0","end")

        if sale:
            self.detail.insert(
                "end",
                f"Venta N° {sale['numero']} | Fecha: {sale['fecha']} | "
                f"Total: $ {sale['total']:.2f} | Pago: {sale['forma_pago']}\n\n"
            )

        self.detail.insert("end","ARTÍCULOS\n")
        for it in items:
            self.detail.insert(
                "end",
                f"- {it['descripcion']} | {it['cantidad']:.3f} {it['unidad']} | "
                f"$ {it['precio_unitario']:.2f} | Subtotal $ {it['subtotal']:.2f}\n"
            )

        self.detail.insert("end","\nPAGOS\n")
        for p in pays:
            self.detail.insert(
                "end",
                f"- {p['medio']} | $ {p['importe']:.2f}"
                + (f" | Ref {p['referencia']}" if p['referencia'] else "")
                + (f" | {p['banco_billetera']}" if p['banco_billetera'] else "")
                + (f" | {p['nombre_pagador']}" if p['nombre_pagador'] else "")
                + "\n"
            )

        self.detail.configure(state="disabled")
