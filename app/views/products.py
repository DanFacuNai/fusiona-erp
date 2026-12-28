import customtkinter as ctk

from datetime import datetime, timezone
from tkinter import messagebox

from app.services.product_service import ProductService
from app.services.config_service import ConfigService
from app.services.audit_service import AuditService
from app.utils.formatters import format_money

class ProductsView(ctk.CTkFrame):
    @staticmethod
    def build_product_summary(rows):
        active = sum(1 for r in rows if r.get("activo") in (1, True, "1"))
        inactive = sum(1 for r in rows if r.get("activo") not in (1, True, "1"))
        return f"Activos: {active} | Inactivos: {inactive}"

    @staticmethod
    def sort_products_by_id_desc(rows):
        return sorted(rows, key=lambda r: int(r.get("id", 0)), reverse=True)
    
    def can_edit_products(self):

        if self.user.get("rol") == "dueno":
            return True

        return bool(
            self.user.get(
                "permisos",
                {}
            ).get(
                "puede_editar_productos",
                0
            )
        )

    @staticmethod
    def format_stock_quantity(value):
        formatted = f"{float(value):.3f}".rstrip("0").rstrip(".")
        return "0" if formatted in ("", "-0") else formatted

    @staticmethod
    def format_price_updated_at(value):
        if not value:
            return "-"

        try:
            updated_at = datetime.fromisoformat(str(value))
        except ValueError:
            return str(value)

        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)

        return updated_at.astimezone().strftime("%d-%m-%Y %H:%M:%S")

    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self.selected_stock_id = None
        self.selected_edit_id = None

        ctk.CTkLabel(
            self,
            text="Productos",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0,10))

        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(fill="x", pady=(0,10))

        ctk.CTkButton(nav, text="+ Producto nuevo", command=lambda: self.show_area("nuevo")).pack(side="left", padx=(0,6))
        ctk.CTkButton(nav, text="📦 Stock", command=lambda: self.show_area("stock")).pack(side="left", padx=6)
        ctk.CTkButton(nav, text="✏ Editar productos", command=lambda: self.show_area("editar")).pack(side="left", padx=6)

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.areas = {
            "nuevo": self.build_new_area(),
            "stock": self.build_stock_area(),
            "editar": self.build_edit_area(),
        }

        for area in self.areas.values():
            area.grid(row=0, column=0, sticky="nsew")

        self.show_area("nuevo")

    def show_area(self, name):
        area = self.areas[name]
        if name == "stock":
            self.refresh_stock()
        elif name == "editar":
            self.refresh_edit()
        area.tkraise()

    # ---------------- PRODUCTO NUEVO ----------------
    def build_new_area(self):
        wrapper = ctk.CTkFrame(self.container, fg_color="transparent")
        wrapper.grid_rowconfigure(0, weight=1)
        wrapper.grid_columnconfigure(0, weight=1)

        self.new_scroll = ctk.CTkScrollableFrame(
            wrapper,
            corner_radius=16
        )
        self.new_scroll.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scroll = self.new_scroll

        ctk.CTkLabel(
            scroll,
            text="Cargar producto nuevo",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w", padx=18, pady=(18,12))

        self.new_widgets = {}

        def entry(label, key, placeholder):
            ctk.CTkLabel(scroll, text=label).pack(anchor="w", padx=18, pady=(8,4))
            e = ctk.CTkEntry(scroll, placeholder_text=placeholder)
            e.pack(fill="x", padx=18)
            self.new_widgets[key] = e
            return e

        self.new_bar = entry(
            "Código de barras",
            "barcode",
            "Escanear o escribir manualmente"
        )
        self.new_bar.bind("<KeyRelease>", lambda e: self.new_suggest("barcode"))
        self.new_bar.bind("<FocusOut>", self.check_barcode_exists)

        self.new_bar_mode = ctk.CTkOptionMenu(
            scroll,
            values=["Ingreso manual", "Usar lector"],
            command=self.new_bar_mode_changed
        )


        self.new_name = entry("Nombre", "nombre", "Ej. Tomate redondo")
        self.new_name.bind("<KeyRelease>", lambda e: self.new_suggest("nombre"))

        ctk.CTkLabel(scroll, text="Unidad de medida").pack(anchor="w", padx=18, pady=(8,4))
        units = ProductService.get_units()
        self.new_unit = ctk.CTkOptionMenu(scroll, values=units or ["unidad"])
        self.new_unit.pack(fill="x", padx=18)

        self.new_buy = entry(
            "Precio COSTO",
            "precio_compra",
            "Ej. 1000,00"
        )

        self.new_profit = entry(
            "Ganancia %",
            "ganancia_porcentaje",
            "Ej. 80"
        )

        self.new_sell = entry(
            "Precio PUBLICO",
            "precio_venta",
            "Ej. 1800,00"
        )
        
        self.new_sell.bind(
            "<KeyRelease>",
            self.update_new_profit_percentage
        )

        self.new_buy.bind(
            "<KeyRelease>",
            self.update_suggested_public_price
        )

        self.new_profit.bind(
            "<KeyRelease>",
            self.update_suggested_public_price
        )

        self.new_stock = entry(
            "Stock inicial",
            "stock",
            "Ej. 20"
        )
        self.new_min = entry("Stock mínimo", "stock_min", "Ej. 5")

        ctk.CTkLabel(scroll, text="Notas pequeñas").pack(anchor="w", padx=18, pady=(8,4))
        self.new_notes = ctk.CTkTextbox(scroll, height=90)
        self.new_notes.pack(fill="x", padx=18)

        self.new_info = ctk.CTkLabel(scroll, text="", justify="left", wraplength=650)
        self.new_info.pack(anchor="w", padx=18, pady=(10,0))

        btns = ctk.CTkFrame(scroll, fg_color="transparent")
        btns.pack(fill="x", padx=18, pady=18)
        ctk.CTkButton(btns, text="Guardar producto", command=self.save_new).pack(side="left", padx=(0,6))
        ctk.CTkButton(btns, text="Limpiar", command=self.clear_new).pack(side="left", padx=6)

        return wrapper

    def new_bar_mode_changed(self, value):
        if value == "Usar lector":
            self.new_bar.focus_set()
            self.new_info.configure(text="Lector listo. Escaneá ahora. Si el código no cumple la regla configurada, se guardará provisionalmente y se generará una tarea.")

    def check_barcode_exists(self, event=None):
        barcode = self.new_bar.get().strip()
        if not barcode:
            return "break"

        existing = ProductService.get_by_barcode(barcode)
        if existing:
            self.new_info.configure(text=f"⚠ Ya existe un producto con ese código de barras: {existing['nombre']}.")
            messagebox.showwarning(
                "Producto duplicado",
                f"Ya existe un producto con ese código de barras: {existing['nombre']}."
            )
            self.new_bar.focus_set()
            self.new_bar.select_range(0, "end")
            return "break"

        bl = 0
        self.new_info.configure(text="Código de barras disponible." if bl == 0 else f"Longitud esperada: {bl} caracteres.")
        return "break"

    def new_suggest(self, mode):
        if mode == "nombre":
            q = self.new_name.get().strip()
            if len(q) < 2:
                self.new_info.configure(text="")
                return
            rows = ProductService.search_similar_name(q)
            if rows:
                self.new_info.configure(
                    text="Posibles coincidencias:\n" +
                    "\n".join(f"• {r['nombre']} | Cód {r['codigo'] or '-'} | CB {r['codigo_barras'] or '-'}" for r in rows)
                )
            else:
                self.new_info.configure(text="Sin coincidencias similares.")
        elif mode == "codigo":
            q = self.new_code.get().strip()
            if not q:
                self.new_info.configure(text="")
                return
            r = ProductService.get_by_code(q)
            if r:
                self.new_info.configure(text=f"⚠ Ese código ya pertenece a {r['nombre']}.")
            else:
                self.new_info.configure(
                    text="Condición: 4 caracteres · solo números"
                )
        else:
            q = self.new_bar.get().strip()
            if not q:
                self.new_info.configure(text="")
                return
            r = ProductService.get_by_barcode(q)
            if r:
                self.new_info.configure(text=f"⚠ Ese código de barras ya pertenece a {r['nombre']}.")
            else:
                bl = 0
                self.new_info.configure(text="Código de barras disponible." if bl == 0 else f"Longitud esperada: {bl} caracteres.")

    def num(self, entry):
        try:
            return float(entry.get().replace(",", "."))
        except:
            return 0.0

    def update_suggested_public_price(self, event=None):
        cost_text = (
            self.new_buy.get()
            .strip()
            .replace(",", ".")
        )

        profit_text = (
            self.new_profit.get()
            .strip()
            .replace(",", ".")
        )

        if not cost_text or not profit_text:
            return

        try:
            cost = float(cost_text)
            profit = float(profit_text)

            suggested = ProductService.calculate_public_price(
                cost,
                profit
            )

        except (ValueError, TypeError):
            return

        self.new_sell.delete(0, "end")
        self.new_sell.insert(
            0,
            f"{suggested:.2f}".replace(".", ",")
        )

    def update_new_profit_percentage(self, event=None):
        cost_text = (
            self.new_buy.get()
            .strip()
            .replace(",", ".")
        )

        sell_text = (
            self.new_sell.get()
            .strip()
            .replace(",", ".")
        )

        if not cost_text or not sell_text:
            return

        try:
            profit = ProductService.calculate_profit_percentage(
                float(cost_text),
                float(sell_text)
            )
        except (ValueError, TypeError):
            return

        self.new_profit.delete(0, "end")
        self.new_profit.insert(
            0,
            f"{profit:.2f}".rstrip("0").rstrip(".")
        )

    def save_new(self):
        if not self.can_edit_products():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para crear productos."
            )
            return

        name = self.new_name.get().strip()

        if not name:
            messagebox.showwarning(
                "Falta nombre",
                "Ingresá el nombre del producto."
            )
            return

        code = None
        barcode = self.new_bar.get().strip() or None

        if barcode:

            r = ProductService.exists_barcode(barcode)

            if r:
                messagebox.showerror(
                    "Código de barras duplicado",
                    f"El código ya pertenece a {r['nombre']}."
                )
                return

        

        bar_len = 0

        bar_ok = (
            not barcode
            or bar_len == 0
            or len(barcode) == bar_len
        )

        product_data = {

            "codigo": code,

            "codigo_barras": barcode,

            "nombre": name,

            "unidad": self.new_unit.get(),

            "precio_compra": self.num(
                self.new_buy
            ),

            "precio_venta": self.num(
                self.new_sell
            ),

            "stock": self.num(
                self.new_stock
            ),

            "stock_minimo": self.num(
                self.new_min
            ),

            "notas": self.new_notes.get(
                "1.0",
                "end"
            ).strip()
        }

        pid = ProductService.create_product(
            self.user,
            product_data
        )


        if not bar_ok:

            ProductService.create_review_task(
                "codigo_barras_revisar",
                "Revisar código de barras",
                f"{name}: {barcode}",
                self.user["usuario"],
                str(pid),
                barcode
            )

        AuditService.log(
            self.user,
            "CREAR_PRODUCTO",
            "Productos",
            name
        )

        messagebox.showinfo(
            "Producto creado",
            f"El producto '{name}' fue registrado correctamente."
        )
        
        if not bar_ok:

            messagebox.showwarning(
                "Código provisional",
                "Se guardó igual. Revisalo luego en Tareas."
            )

        self.clear_new()

    def clear_new(self):
        for e in [
            self.new_bar,
            self.new_name,
            self.new_buy,
            self.new_profit,
            self.new_sell,
            self.new_stock,
            self.new_min
        ]:
            e.delete(0, "end")

        self.new_notes.delete("1.0", "end")
        self.new_info.configure(text="")

        self.after(
            50,
            lambda: self.new_scroll._parent_canvas.yview_moveto(0)
        )
        self.new_bar.focus_set()

    # ---------------- STOCK ----------------
    def build_stock_area(self):
        frame = ctk.CTkFrame(self.container, corner_radius=16)
        frame.grid_rowconfigure(3, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="Revisar stock", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=18, pady=(18,10)
        )

        filters = ctk.CTkFrame(frame, fg_color="transparent")
        filters.grid(row=1, column=0, sticky="ew", padx=18)
        filters.grid_columnconfigure(0, weight=1)
        filters.grid_columnconfigure(1, weight=0)
        filters.grid_columnconfigure(2, weight=1)

        self.stock_search = ctk.CTkEntry(filters, placeholder_text="Buscar por descripción, código, código de barras o unidad")
        self.stock_search.grid(row=0, column=0, sticky="ew", padx=(0,8))
        self.stock_search.bind("<KeyRelease>", lambda e:self.refresh_stock())

        self.stock_filter = ctk.CTkOptionMenu(
            filters,
            values=["Todos", "Con stock", "Stock bajo", "Sin stock"],
            command=lambda _: self.refresh_stock()
        )
        self.stock_filter.set("Todos")
        self.stock_filter.grid(row=0, column=1)

        self.stock_summary = ctk.CTkLabel(filters, text="Activos: 0 | Inactivos: 0", anchor="e", justify="right")
        self.stock_summary.grid(row=0, column=2, sticky="e", padx=(10, 0))

        self.stock_list = ctk.CTkTextbox(frame)


        self.stock_list.grid(
            row=3,
            column=0,
            sticky="nsew",
            padx=18,
            pady=(6, 12)
        )


        self.stock_list._textbox.tag_configure(
            "selected",
            background="#3b4a5a"
        )

        self.stock_list.bind(
            "<Button-1>",
            self.select_stock_line
        )

        actions = ctk.CTkFrame(frame, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=18, pady=(0,18))
        ctk.CTkButton(actions, text="Agregar stock", command=lambda:self.adjust_stock("add")).pack(side="left", padx=(0,6))
        ctk.CTkButton(actions, text="Quitar stock", command=lambda:self.adjust_stock("sub")).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Ajustar stock exacto", command=lambda:self.adjust_stock("set")).pack(side="left", padx=6)

        self.stock_adjust = ctk.CTkFrame(frame, corner_radius=12)
        self.stock_adjust.grid(row=2, column=0, sticky="ew", padx=18, pady=(10,0))
        self.stock_adjust.grid_columnconfigure((0,1,2), weight=1)

        self.stock_value = ctk.CTkEntry(self.stock_adjust, placeholder_text="Cantidad")
        self.stock_value.grid(row=0,column=0,padx=6,pady=8,sticky="ew")
        self.stock_reason = ctk.CTkEntry(self.stock_adjust, placeholder_text="Motivo del ajuste")
        self.stock_reason.grid(row=0,column=1,padx=6,pady=8,sticky="ew")
        self.stock_status = ctk.CTkLabel(self.stock_adjust, text="Seleccioná un producto")
        self.stock_status.grid(row=0,column=2,padx=6,pady=8,sticky="ew")

        return frame

    def refresh_stock(self):
        q = self.stock_search.get().strip() if hasattr(self, "stock_search") else ""
        mode = self.stock_filter.get() if hasattr(self, "stock_filter") else "Todos"

        where = "activo=1"
        params = [f"%{q}%",f"%{q}%",f"%{q}%",f"%{q}%"]

        if mode == "Con stock":
            extra = " AND stock > 0"
        elif mode == "Stock bajo":
            extra = " AND stock > 0 AND stock <= stock_minimo"
        elif mode == "Sin stock":
            extra = " AND stock <= 0"
        else:
            extra = ""

        rows = ProductService.search_stock(
            q,
            mode
        )

        all_products = ProductService.search_edit("", "Todos")
        self.stock_summary.configure(
            text=self.build_product_summary(all_products)
        )

        self.stock_list.configure(state="normal")
        self.stock_list.delete("1.0","end")
        self.stock_list._textbox.tag_delete("low")
        self.stock_list._textbox.tag_delete("critical")

        self.stock_list._textbox.tag_config(
            "low",
            foreground="#FFD700"
        )

        self.stock_list._textbox.tag_config(
            "critical",
            foreground="#FF4D4D"
        )

        line_number = 1

        for r in rows:

            if r["stock"] <= 0:
                status = "SIN STOCK"
                tag = "critical"

            elif r["stock"] <= r["stock_minimo"]:
                status = "BAJO"
                tag = "low"

            else:
                status = "NORMAL"
                tag = None

            line = (
                f"ID {r['id']} | {status} | "
                f"{r['nombre']} | {r['unidad']} | "
                f"Stock {self.format_stock_quantity(r['stock'])} | "
                f"Mín {self.format_stock_quantity(r['stock_minimo'])} | "
                f"Cód {r['codigo'] or '-'} | "
                f"CB {r['codigo_barras'] or '-'}\n"
            )

            self.stock_list.insert(
                "end",
                line
            )

            if tag:

                self.stock_list._textbox.tag_add(
                    tag,
                    f"{line_number}.0",
                    f"{line_number}.end"
                )

            line_number += 1

        self.stock_list.configure(state="disabled")

    def select_stock_line(self, event):
        idx = self.stock_list.index(f"@{event.x},{event.y} linestart")
        line = self.stock_list.get(idx, f"{idx} lineend")
        self.stock_list._textbox.tag_remove("selected", "1.0", "end")
        if line.startswith("ID "):
            try:
                self.selected_stock_id = int(line.split("|")[0].replace("ID","").strip())
            except:
                self.selected_stock_id = None
        if self.selected_stock_id:
            line_no = int(float(idx))
            self.stock_list._textbox.tag_add("selected", f"{line_no}.0", f"{line_no}.end")
            self.stock_list._textbox.tag_configure("selected", background="#3b4a5a")
            r = ProductService.get_stock_product(
                self.selected_stock_id
            )
            if r:
                self.stock_status.configure(
                    text=(
                        f"{r['nombre']} | "
                        f"{self.format_stock_quantity(r['stock'])} {r['unidad']}"
                    )
                )
    def can_edit_stock(self):

        if self.user.get("rol") == "dueno":
            return True

        return bool(
            self.user.get(
                "permisos",
                {}
            ).get(
                "puede_editar_stock",
                0
            )
        )

    def adjust_stock(self, mode):
        if not self.can_edit_stock():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar stock."
            )
            return
        if not self.selected_stock_id:
            messagebox.showwarning("Seleccionar", "Seleccioná un producto.")
            return
        try:
            value = float(self.stock_value.get().replace(",", "."))
        except:
            messagebox.showwarning("Cantidad", "Ingresá una cantidad válida.")
            return
        reason = self.stock_reason.get().strip()
        if not reason:
            messagebox.showwarning("Motivo", "Ingresá un motivo para el ajuste.")
            return

        r = ProductService.get_by_id(
            self.selected_stock_id
        )

        if not r:
            return

        old = r["stock"]

        if mode == "add":
            new = old + value
            action = "AGREGAR_STOCK"

        elif mode == "sub":
            new = old - value
            action = "QUITAR_STOCK"

        else:
            new = value
            action = "AJUSTAR_STOCK"

        ProductService.adjust_stock(
            self.selected_stock_id,
            new
        )

        AuditService.log(
            self.user,
            action,
            "Stock",
            f"{r['nombre']} | {old:.3f} -> {new:.3f} | Motivo: {reason}"
        )
        self.stock_value.delete(0,"end")
        self.stock_reason.delete(0,"end")
        self.refresh_stock()

    # ---------------- EDITAR ----------------
    def build_edit_area(self):
        frame = ctk.CTkFrame(self.container, corner_radius=16)
        frame.grid_rowconfigure(2, weight=1)
        frame.grid_columnconfigure((0,1), weight=1)

        ctk.CTkLabel(frame, text="Editar productos", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(18,10)
        )

        filter_row = ctk.CTkFrame(frame, fg_color="transparent")
        filter_row.grid(row=1, column=0, columnspan=2, sticky="ew", padx=18)
        filter_row.grid_columnconfigure(0, weight=1)

        self.edit_search = ctk.CTkEntry(filter_row, placeholder_text="Buscar por descripción, código, código de barras o unidad")
        self.edit_search.grid(row=0,column=0,sticky="ew",padx=(0,8))
        self.edit_search.bind("<KeyRelease>", lambda e:self.refresh_edit())

        self.edit_filter = ctk.CTkOptionMenu(
            filter_row,
            values=["Todos","Activos","Inactivos"],
            command=lambda _: self.refresh_edit()
        )
        self.edit_filter.set("Todos")
        self.edit_filter.grid(row=0,column=1)

        self.edit_list = ctk.CTkTextbox(frame)
        self.edit_list.grid(row=2,column=0,sticky="nsew",padx=(18,8),pady=12)
        self.edit_list.bind("<Button-1>", self.select_edit_line)

        edit_form = ctk.CTkScrollableFrame(frame)
        edit_form.grid(row=2,column=1,sticky="nsew",padx=(8,18),pady=12)

        def efield(label, placeholder):
            ctk.CTkLabel(edit_form,text=label).pack(anchor="w",pady=(7,3))
            e=ctk.CTkEntry(edit_form,placeholder_text=placeholder)
            e.pack(fill="x")
            return e

        self.edit_bar = efield("Código de barras","Escanear o escribir")
        self.edit_name = efield("Nombre","Nombre del producto")

        ctk.CTkLabel(edit_form,text="Unidad").pack(anchor="w",pady=(7,3))
        units = ProductService.get_units()
        self.edit_unit = ctk.CTkOptionMenu(edit_form,values=units or ["unidad"])
        self.edit_unit.pack(fill="x")

        self.edit_buy = efield(
            "Precio COSTO",
            "Ej. 1000,00"
        )

        self.edit_profit = efield(
            "Ganancia %",
            "Ej. 80"
        )

        self.edit_sell = efield(
            "Precio PUBLICO",
            "Ej. 1800,00"
        )
        
        self.edit_sell.bind(
            "<KeyRelease>",
            self.update_edit_profit_percentage
        )

        self.edit_buy.bind(
            "<KeyRelease>",
            self.update_edit_suggested_public_price
        )

        self.edit_profit.bind(
            "<KeyRelease>",
            self.update_edit_suggested_public_price
        )

        self.edit_min = efield(
            "Stock mínimo",
            "Ej. 5"
        )
        

        ctk.CTkLabel(edit_form,text="Notas").pack(anchor="w",pady=(7,3))
        self.edit_notes = ctk.CTkTextbox(edit_form,height=90)
        self.edit_notes.pack(fill="x")

        btns = ctk.CTkFrame(edit_form,fg_color="transparent")
        btns.pack(fill="x",pady=12)
        ctk.CTkButton(btns,text="Guardar cambios",command=self.save_edit).pack(side="left",padx=(0,6))
        ctk.CTkButton(btns,text="Desactivar",command=lambda:self.set_active(False)).pack(side="left",padx=6)
        ctk.CTkButton(btns,text="Reactivar",command=lambda:self.set_active(True)).pack(side="left",padx=6)

        return frame
    
    def update_edit_suggested_public_price(self, event=None):
        cost_text = (
            self.edit_buy.get()
            .strip()
            .replace(",", ".")
        )

        profit_text = (
            self.edit_profit.get()
            .strip()
            .replace(",", ".")
        )

        if not cost_text or not profit_text:
            return

        try:
            cost = float(cost_text)
            profit = float(profit_text)

            suggested = ProductService.calculate_public_price(
                cost,
                profit
            )

        except (ValueError, TypeError):
            return

        self.edit_sell.delete(0, "end")
        self.edit_sell.insert(
            0,
            f"{suggested:.2f}".replace(".", ",")
        )
        
    def update_edit_profit_percentage(self, event=None):
        cost_text = (
            self.edit_buy.get()
            .strip()
            .replace(",", ".")
        )

        sell_text = (
            self.edit_sell.get()
            .strip()
            .replace(",", ".")
        )

        if not cost_text or not sell_text:
            return

        try:
            profit = ProductService.calculate_profit_percentage(
                float(cost_text),
                float(sell_text)
            )
        except (ValueError, TypeError):
            return

        self.edit_profit.delete(0, "end")
        self.edit_profit.insert(
            0,
            f"{profit:.2f}".rstrip("0").rstrip(".")
        )

    def refresh_edit(self):

        q = (
            self.edit_search.get().strip()
            if hasattr(self, "edit_search")
            else ""
        )

        mode = (
            self.edit_filter.get()
            if hasattr(self, "edit_filter")
            else "Todos"
        )

        rows = ProductService.search_edit(
            q,
            mode
        )
        rows = self.sort_products_by_id_desc(rows)

        self.edit_list.configure(state="normal")
        self.edit_list.delete("1.0", "end")

        for r in rows:

            self.edit_list.insert(
                "end",
                f"ID {r['id']} | "
                f"{'ACTIVO' if r['activo'] else 'INACTIVO'} | "
                f"{r['nombre']} | "
                f"{r['unidad']} | "
                f"{format_money(r['precio_venta'])} | "
                f"Actualizado {self.format_price_updated_at(r['precio_actualizado_en'])} | "
                f"Stock {self.format_stock_quantity(r['stock'])} | "
                f"Cód {r['codigo'] or '-'} | "
                f"CB {r['codigo_barras'] or '-'}\n"
            )

        self.edit_list.configure(state="disabled")

    def select_edit_line(self, event):
        idx = self.edit_list.index(f"@{event.x},{event.y} linestart")
        line = self.edit_list.get(idx, f"{idx} lineend")
        self.edit_list.tag_remove("selected", "1.0", "end")
        if line.startswith("ID "):
            try:
                self.selected_edit_id = int(line.split("|")[0].replace("ID","").strip())
            except:
                self.selected_edit_id = None

        if not self.selected_edit_id:
            return

        line_no = int(float(idx))
        self.edit_list.tag_add("selected", f"{line_no}.0", f"{line_no}.end")
        self.edit_list.tag_config("selected", background="#3b4a5a")

        r = ProductService.get_edit_product(
            self.selected_edit_id
        )

        if not r:
            return

        for e,v in [
            (self.edit_bar,r["codigo_barras"] or ""),
            (self.edit_name,r["nombre"] or ""),
            (self.edit_buy,str(r["precio_compra"])),
            (self.edit_sell,str(r["precio_venta"])),
            (self.edit_min,str(r["stock_minimo"])),
        ]:
            e.delete(0,"end")
            e.insert(0,v)
        self.edit_unit.set(r["unidad"])

        self.edit_profit.delete(0, "end")
        self.update_edit_profit_percentage()

        self.edit_notes.delete("1.0", "end")
        self.edit_notes.insert(
            "1.0",
            r["notas"] or ""
        )

    def clear_edit_form(self):
        self.selected_edit_id = None

        for entry in [
            self.edit_bar,
            self.edit_name,
            self.edit_buy,
            self.edit_profit,
            self.edit_sell,
            self.edit_min,
        ]:
            entry.delete(0, "end")

        self.edit_notes.delete("1.0", "end")

        if hasattr(self, "edit_unit"):
            units = ProductService.get_units()
            if units:
                self.edit_unit.set(units[0])

        self.edit_list.tag_remove("selected", "1.0", "end")

        self.edit_search.focus_set()

    def save_edit(self):
        if not self.can_edit_products():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar productos."
            )
            return

        if not self.selected_edit_id:
            messagebox.showwarning(
                "Seleccionar",
                "Seleccioná un producto."
            )
            return

        code = None
        barcode = self.edit_bar.get().strip() or None
        name = self.edit_name.get().strip()

        if not name:
            messagebox.showwarning(
                "Nombre",
                "El nombre no puede estar vacío."
            )
            return

        if code:
            r = ProductService.is_duplicate_code(
                code,
                self.selected_edit_id
            )

            if r:
                messagebox.showerror(
                    "Duplicado",
                    f"El código ya pertenece a {r['nombre']}."
                )
                return

        if barcode:
            r = ProductService.is_duplicate_barcode(
                barcode,
                self.selected_edit_id
            )

            if r:
                messagebox.showerror(
                    "Duplicado",
                    f"El código de barras ya pertenece a {r['nombre']}."
                )
                return

        old_product = ProductService.get_edit_product(
            self.selected_edit_id
        )

        ProductService.update_product(
            self.user,
            self.selected_edit_id,
            {
                "codigo": code,
                "codigo_barras": barcode,
                "nombre": name,
                "unidad": self.edit_unit.get(),
                "precio_compra": self.num(
                    self.edit_buy
                ),
                "precio_venta": self.num(
                    self.edit_sell
                ),
                "stock_minimo": self.num(
                    self.edit_min
                ),
                "notas": self.edit_notes.get(
                    "1.0",
                    "end"
                ).strip()
            }
        )

        AuditService.log(
            self.user,
            "MODIFICAR_PRODUCTO",
            "Productos",
            name
        )
        if (
            old_product
            and float(old_product["precio_venta"])
            != float(self.num(self.edit_sell))
        ):
            AuditService.log(
                self.user,
                "CAMBIO_PRECIO_PRODUCTO",
                "Productos",
                (
                    f"{name} | "
                    f"Anterior={old_product['precio_venta']} | "
                    f"Nuevo={self.num(self.edit_sell)}"
                )
            )

        self.refresh_edit()

        self.clear_edit_form()

        messagebox.showinfo(
            "Producto actualizado",
            f"Los cambios de '{name}' fueron guardados correctamente."
        )
        
    def set_active(self, active):
        if not self.can_edit_products():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para activar o desactivar productos."
            )
            return
        if not self.selected_edit_id:
            messagebox.showwarning("Seleccionar","Seleccioná un producto.")
            return

        r = ProductService.get_edit_product(
            self.selected_edit_id
        )

        ProductService.set_active(
            self.user,
            self.selected_edit_id,
            active
        )

        AuditService.log(
            self.user,
            "REACTIVAR_PRODUCTO" if active else "DESACTIVAR_PRODUCTO",
            "Productos",
            r["nombre"] if r else str(self.selected_edit_id)
        )
        self.refresh_edit()
