import customtkinter as ctk
from tkinter import messagebox

from app.services.product_service import ProductService
from app.services.config_service import ConfigService
from app.services.audit_service import AuditService

class ProductsView(ctk.CTkFrame):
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

        scroll = ctk.CTkScrollableFrame(wrapper, corner_radius=16)
        scroll.grid(row=0, column=0, sticky="nsew")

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

        self.new_code = entry("Código interno", "codigo", "Ej. 0022")
        self.new_code.bind("<KeyRelease>", lambda e: self.new_suggest("codigo"))

        self.new_bar = entry("Código de barras", "barcode", "Escanear o escribir manualmente")
        self.new_bar.bind("<KeyRelease>", lambda e: self.new_suggest("barcode"))

        self.new_bar_mode = ctk.CTkOptionMenu(
            scroll,
            values=["Ingreso manual", "Usar lector"],
            command=self.new_bar_mode_changed
        )
        self.new_bar_mode.set("Ingreso manual")
        self.new_bar_mode.pack(fill="x", padx=18, pady=(6,2))

        self.new_name = entry("Nombre", "nombre", "Ej. Tomate redondo")
        self.new_name.bind("<KeyRelease>", lambda e: self.new_suggest("nombre"))

        ctk.CTkLabel(scroll, text="Unidad").pack(anchor="w", padx=18, pady=(8,4))
        units = ProductService.get_units()
        self.new_unit = ctk.CTkOptionMenu(scroll, values=units or ["unidad"])
        self.new_unit.pack(fill="x", padx=18)

        self.new_buy = entry("Precio de compra", "precio_compra", "Ej. 1000,00")
        self.new_sell = entry("Precio de venta", "precio_venta", "Ej. 1800,00")
        self.new_stock = entry("Stock inicial", "stock", "Ej. 20")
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
                    text=f"Condición: {ConfigService.get('codigo_interno_longitud','4')} caracteres" +
                    (
                        " · solo números"
                        if ConfigService.get(
                            "codigo_interno_numerico",
                            "1"
                        ) == "1"
                        else ""
                    )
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
                bl = ConfigService.get("codigo_barras_longitud","0")
                self.new_info.configure(text="Código de barras disponible." if bl=="0" else f"Longitud esperada: {bl} caracteres.")

    def num(self, entry):
        try:
            return float(entry.get().replace(",", "."))
        except:
            return 0.0

    def save_new(self):

        name = self.new_name.get().strip()

        if not name:
            messagebox.showwarning(
                "Falta nombre",
                "Ingresá el nombre del producto."
            )
            return

        code = self.new_code.get().strip() or None
        barcode = self.new_bar.get().strip() or None

        if code:

            r = ProductService.exists_code(code)

            if r:
                messagebox.showerror(
                    "Código duplicado",
                    f"El código ya pertenece a {r['nombre']}."
                )
                return

        if barcode:

            r = ProductService.exists_barcode(barcode)

            if r:
                messagebox.showerror(
                    "Código de barras duplicado",
                    f"El código ya pertenece a {r['nombre']}."
                )
                return

        code_len = int(
            ConfigService.get(
                "codigo_interno_longitud",
                "4"
            ) or 4
        )

        numeric = (
            ConfigService.get(
                "codigo_interno_numerico",
                "1"
            ) == "1"
        )

        code_ok = (
            not code
            or (
                len(code) == code_len
                and (
                    code.isdigit()
                    if numeric
                    else True
                )
            )
        )

        bar_len = int(
            ConfigService.get(
                "codigo_barras_longitud",
                "0"
            ) or 0
        )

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
            product_data
        )

        if not code_ok:

            ProductService.create_review_task(
                "codigo_interno_revisar",
                "Revisar código interno",
                f"{name}: {code}",
                self.user["usuario"],
                str(pid)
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
        for e in [self.new_code,self.new_bar,self.new_name,self.new_buy,self.new_sell,self.new_stock,self.new_min]:
            e.delete(0,"end")
        self.new_notes.delete("1.0","end")
        self.new_info.configure(text="")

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

        self.stock_list = ctk.CTkTextbox(frame)
        self.stock_list.grid(row=3, column=0, sticky="nsew", padx=18, pady=12)
        self.stock_list.bind("<Button-1>", self.select_stock_line)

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

        self.stock_list.configure(state="normal")
        self.stock_list.delete("1.0","end")
        for r in rows:
            status = "SIN STOCK" if r["stock"] <= 0 else ("BAJO" if r["stock"] <= r["stock_minimo"] else "NORMAL")
            self.stock_list.insert(
                "end",
                f"ID {r['id']} | {status} | {r['nombre']} | {r['unidad']} | "
                f"Stock {r['stock']:.3f} | Mín {r['stock_minimo']:.3f} | "
                f"Cód {r['codigo'] or '-'} | CB {r['codigo_barras'] or '-'}\n"
            )
        self.stock_list.configure(state="disabled")

    def select_stock_line(self, event):
        idx = self.stock_list.index(f"@{event.x},{event.y} linestart")
        line = self.stock_list.get(idx, f"{idx} lineend")
        self.stock_list.tag_remove("selected", "1.0", "end")
        if line.startswith("ID "):
            try:
                self.selected_stock_id = int(line.split("|")[0].replace("ID","").strip())
            except:
                self.selected_stock_id = None
        if self.selected_stock_id:
            line_no = int(float(idx))
            self.stock_list.tag_add("selected", f"{line_no}.0", f"{line_no}.end")
            self.stock_list.tag_config("selected", background="#3b4a5a")
            r = ProductService.get_stock_product(
                self.selected_stock_id
            )
            if r:
                self.stock_status.configure(text=f"{r['nombre']} | {r['stock']:.3f} {r['unidad']}")

    def adjust_stock(self, mode):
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

        self.edit_code = efield("Código interno","Ej. 0022")
        self.edit_bar = efield("Código de barras","Escanear o escribir")
        self.edit_name = efield("Nombre","Nombre del producto")

        ctk.CTkLabel(edit_form,text="Unidad").pack(anchor="w",pady=(7,3))
        units = ProductService.get_units()
        self.edit_unit = ctk.CTkOptionMenu(edit_form,values=units or ["unidad"])
        self.edit_unit.pack(fill="x")

        self.edit_buy = efield("Precio de compra","Ej. 1000,00")
        self.edit_sell = efield("Precio de venta","Ej. 1800,00")
        self.edit_min = efield("Stock mínimo","Ej. 5")

        ctk.CTkLabel(edit_form,text="Notas").pack(anchor="w",pady=(7,3))
        self.edit_notes = ctk.CTkTextbox(edit_form,height=90)
        self.edit_notes.pack(fill="x")

        btns = ctk.CTkFrame(edit_form,fg_color="transparent")
        btns.pack(fill="x",pady=12)
        ctk.CTkButton(btns,text="Guardar cambios",command=self.save_edit).pack(side="left",padx=(0,6))
        ctk.CTkButton(btns,text="Desactivar",command=lambda:self.set_active(False)).pack(side="left",padx=6)
        ctk.CTkButton(btns,text="Reactivar",command=lambda:self.set_active(True)).pack(side="left",padx=6)

        return frame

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

        self.edit_list.configure(state="normal")
        self.edit_list.delete("1.0", "end")

        for r in rows:

            self.edit_list.insert(
                "end",
                f"ID {r['id']} | "
                f"{'ACTIVO' if r['activo'] else 'INACTIVO'} | "
                f"{r['nombre']} | "
                f"{r['unidad']} | "
                f"$ {r['precio_venta']:.2f} | "
                f"Stock {r['stock']:.3f} | "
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
            (self.edit_code,r["codigo"] or ""),
            (self.edit_bar,r["codigo_barras"] or ""),
            (self.edit_name,r["nombre"] or ""),
            (self.edit_buy,str(r["precio_compra"])),
            (self.edit_sell,str(r["precio_venta"])),
            (self.edit_min,str(r["stock_minimo"])),
        ]:
            e.delete(0,"end")
            e.insert(0,v)
        self.edit_unit.set(r["unidad"])
        self.edit_notes.delete("1.0","end")
        self.edit_notes.insert("1.0",r["notas"] or "")

    def save_edit(self):
        if not self.selected_edit_id:
            messagebox.showwarning("Seleccionar","Seleccioná un producto.")
            return

        code = self.edit_code.get().strip() or None
        barcode = self.edit_bar.get().strip() or None
        name = self.edit_name.get().strip()

        if not name:
            messagebox.showwarning("Nombre","El nombre no puede estar vacío.")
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

        ProductService.update_product(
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
        self.refresh_edit()

    def set_active(self, active):
        if not self.selected_edit_id:
            messagebox.showwarning("Seleccionar","Seleccioná un producto.")
            return

        r = ProductService.get_edit_product(
            self.selected_edit_id
        )

        ProductService.set_active(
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

