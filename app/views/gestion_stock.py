import customtkinter as ctk
from tkinter import messagebox
from app.services.stock_service import StockService, get_stock_summary, ensure_stock_config_exists, resolve_stock_alerts


class GestionStockView(ctk.CTkFrame):
    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self.selected_product_id = None
        self.selected_alert_id = None
        self.products = []
        self.build_ui()
        self.refresh_products()
        self.refresh_alerts()

    def build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(header, text="Gestión de Stock", font=ctk.CTkFont(size=28, weight="bold")).pack(side="left")
        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right", padx=14)
        # Evaluación ahora se ejecuta automáticamente al detectar cambios en stock
        ctk.CTkButton(actions, text="Actualizar lista", command=self.refresh_products).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Limpiar alertas", command=self.clean_resolved_alerts).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Cerrar alerta manual", command=self.close_selected_alert).pack(side="left", padx=6)

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        # Left column (lista) se redimensiona, right column (detalle) recibe más espacio
        container.grid_columnconfigure(0, weight=1)
        container.grid_columnconfigure(1, weight=3)

        left = ctk.CTkFrame(container, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        # Asegurar que la columna interna crezca y la lista ocupe el espacio vertical disponible
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=0)
        left.grid_rowconfigure(1, weight=0)
        left.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(left, text="Productos", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(12,6))
        self.product_filter = ctk.CTkEntry(left, placeholder_text="Buscar por nombre o código")
        self.product_filter.grid(row=1, column=0, sticky="ew", padx=12, pady=(0,8))
        self.product_filter.bind("<KeyRelease>", lambda e: self.refresh_products())
        self.product_box = ctk.CTkTextbox(left)
        self.product_box.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0,12))
        self.product_box.bind("<Button-1>", self.select_product)

        right = ctk.CTkScrollableFrame(container, corner_radius=12)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        # Distribuir filas en el panel derecho para que el bloque de alertas crezca
        right.grid_rowconfigure(0, weight=0)
        right.grid_rowconfigure(1, weight=0)
        right.grid_rowconfigure(2, weight=0)
        right.grid_rowconfigure(4, weight=0)
        right.grid_rowconfigure(5, weight=0)
        right.grid_rowconfigure(7, weight=0)
        right.grid_rowconfigure(8, weight=0)
        right.grid_rowconfigure(9, weight=1)

        ctk.CTkLabel(right, text="Detalle / Configuración", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(12,8))
        self.product_info = ctk.CTkTextbox(right, height=120)
        self.product_info.grid(row=1, column=0, sticky="ew", padx=12)
        self.product_info.configure(state="disabled")

        cfg_frame = ctk.CTkFrame(right, fg_color="transparent")
        cfg_frame.grid(row=2, column=0, sticky="ew", padx=12, pady=(8,8))
        cfg_frame.grid_columnconfigure((0,1), weight=1)

        ctk.CTkLabel(cfg_frame, text="Stock mínimo").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(cfg_frame, text="Stock crítico").grid(row=0, column=1, sticky="w")
        self.cfg_min = ctk.CTkEntry(cfg_frame, placeholder_text="0")
        self.cfg_min.grid(row=1, column=0, sticky="ew", padx=(0,6))
        self.cfg_crit = ctk.CTkEntry(cfg_frame, placeholder_text="0")
        self.cfg_crit.grid(row=1, column=1, sticky="ew", padx=(6,0))

        ctk.CTkLabel(cfg_frame, text="Punto reposición").grid(row=2, column=0, sticky="w", pady=(8,0))
        ctk.CTkLabel(cfg_frame, text="Cantidad recomendada").grid(row=2, column=1, sticky="w", pady=(8,0))
        self.cfg_punto = ctk.CTkEntry(cfg_frame, placeholder_text="0")
        self.cfg_punto.grid(row=3, column=0, sticky="ew", padx=(0,6))
        self.cfg_rec = ctk.CTkEntry(cfg_frame, placeholder_text="0")
        self.cfg_rec.grid(row=3, column=1, sticky="ew", padx=(6,0))

        self.alert_toggle = ctk.CTkSwitch(right, text="Alertas activadas", command=lambda v=None: None)
        self.alert_toggle.grid(row=4, column=0, sticky="w", padx=12, pady=(8,8))

        buttons = ctk.CTkFrame(right, fg_color="transparent")
        buttons.grid(row=5, column=0, sticky="ew", padx=12, pady=(4,12))
        buttons.grid_columnconfigure((0,1), weight=1)
        ctk.CTkButton(buttons, text="Guardar config", command=self.save_config).grid(row=0, column=0, sticky="ew", padx=(0,6))
        ctk.CTkButton(buttons, text="Forzar alerta", command=self.force_alert).grid(row=0, column=1, sticky="ew", padx=6)

        ctk.CTkLabel(right, text="Alertas activas y atendidas", font=ctk.CTkFont(size=16, weight="bold")).grid(row=6, column=0, sticky="w", padx=12, pady=(6,4))
        ctk.CTkLabel(right, text="Seleccioná una alerta y presioná 'Cerrar alerta manual' para atender alertas forzadas.", font=ctk.CTkFont(size=12)).grid(row=7, column=0, sticky="w", padx=12, pady=(0,4))
        ctk.CTkLabel(right, text="ID | Producto | Tipo | Existencia | Fecha alerta | Estado | Atendido por", font=ctk.CTkFont(size=12, weight="bold")).grid(row=8, column=0, sticky="w", padx=12)
        self.alerts_box = ctk.CTkTextbox(right, height=160)
        self.alerts_box.grid(row=9, column=0, sticky="nsew", padx=12, pady=(0,12))
        self.alerts_box.tag_config("selected", background="#3b4a5a")
        self.alerts_box.tag_config(
            "selected",
            background="#3b4a5a"
        )

        # Configuración de colores del textbox interno

        self.product_box._textbox.tag_config(
            "low",
            foreground="yellow"
        )

        self.product_box._textbox.tag_config(
            "critical",
            foreground="red"
        )

        self.product_box._textbox.tag_config(
            "selected",
            background="#3b4a5a"
        )
        
        self.alerts_box.bind("<Button-1>", self.select_alert)
        self.alerts_box.configure(state="disabled")

    def refresh_products(self):
        q = self.product_filter.get().strip().lower()
        rows = get_stock_summary(limit=500)
        self.products = rows
        self.product_box.configure(state="normal")
        self.product_box.tag_config("selected", background="#3b4a5a")
        self.product_box.delete("1.0", "end")
        line_no = 1
        for r in rows:
            stock = float(
                r.get("stock") or 0
            )

            minimo = float(
                r.get("stock_minimo") or 0
            )

            if stock <= 0:
                status = "SIN STOCK"
                tag = "critical"

            elif minimo > 0 and stock <= minimo:
                status = "BAJO"
                tag = "low"

            else:
                status = "NORMAL"
                tag = None

            line = (
                f"ID {r['id']} | "
                f"{status} | "
                f"{r['nombre']} | "
                f"Stock {stock:.3f} | "
                f"Min {minimo:.3f} | "
                f"Cód {r.get('codigo') or '-'}\n"
            )

            if (
                not q
                or q in r['nombre'].lower()
                or (
                    r.get('codigo')
                    and q in r['codigo'].lower()
                )
            ):
                start = self.product_box.index("end")

                self.product_box.insert(
                    "end",
                    line
                )

                end = self.product_box.index("end")

                if tag:
                    self.product_box._textbox.tag_add(
                        tag,
                        start,
                        end
                    )

                if r['id'] == self.selected_product_id:
                    self.product_box._textbox.tag_add(
                        "selected",
                        f"{line_no}.0",
                        f"{line_no}.end"
                    )

                line_no += 1
        
        self.product_box.configure(state="disabled")
        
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

    def select_product(self, event):
        idx = self.product_box.index(f"@{event.x},{event.y} linestart")
        line = self.product_box.get(idx, f"{idx} lineend")
        if not line.startswith('ID '):
            return
        try:
            pid = int(line.split('|')[0].replace('ID','').strip())
        except Exception:
            return
        self.selected_product_id = pid
        # refresh list to update highlighting and then show details
        self.refresh_products()
        self.display_product()

    def display_product(self):
        if not self.selected_product_id:
            return
        p = StockService.get_product_detail(self.selected_product_id)
        if not p:
            return
        self.product_info.configure(state='normal')
        self.product_info.delete('1.0', 'end')
        self.product_info.insert('end', f"{p['nombre']}\nCod: {p['codigo'] or '-'} | Unidad: {p['unidad']}\nStock actual: {p['stock']:.3f}\nStock minimo (producto): {p['stock_minimo']:.3f}\n")
        self.product_info.configure(state='disabled')
        cfg = ensure_stock_config_exists(self.selected_product_id)
        self.cfg_min.delete(0, 'end'); self.cfg_min.insert(0, str(cfg.get('stock_minimo',0)))
        self.cfg_crit.delete(0, 'end'); self.cfg_crit.insert(0, str(cfg.get('stock_critico',0)))
        self.cfg_punto.delete(0, 'end'); self.cfg_punto.insert(0, str(cfg.get('punto_reposicion',0)))
        self.cfg_rec.delete(0, 'end'); self.cfg_rec.insert(0, str(cfg.get('cantidad_recomendada',0)))
        self.alert_toggle.select() if cfg.get('alert_enabled',1) else self.alert_toggle.deselect()

    def save_config(self):
        if not self.can_edit_stock():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para modificar configuraciones de stock."
            )
            return
        if not self.selected_product_id:
            messagebox.showwarning('Stock','Seleccioná un producto primero')
            return
        try:
            minimo = float(self.cfg_min.get().replace(',','.'))
            crit = float(self.cfg_crit.get().replace(',','.'))
            punto = float(self.cfg_punto.get().replace(',','.'))
            rec = float(self.cfg_rec.get().replace(',','.'))
            enabled = 1 if self.alert_toggle.get() else 0
        except Exception:
            messagebox.showwarning('Stock','Ingresá valores numéricos válidos')
            return
        StockService.save_stock_config(
            self.selected_product_id,
            minimo,
            crit,
            punto,
            rec,
            enabled,
            1,
            self.user
        )
        messagebox.showinfo('Stock','Configuración guardada')
        self.refresh_alerts()

    def force_alert(self):
        if not self.can_edit_stock():
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para generar alertas manuales."
            )
            return
        if not self.selected_product_id:
            messagebox.showwarning('Stock','Seleccioná un producto primero')
            return
        create_id = StockService.create_manual_alert(
            self.selected_product_id,
            self.user,
            'Forzada manualmente'
        )
        messagebox.showinfo('Stock', f'Alerta creada id {create_id}')
        self.refresh_alerts()

    def ack_alert(self):
        # acknowledge first active alert for selected product
        if not self.selected_product_id:
            messagebox.showwarning('Stock','Seleccioná un producto primero')
            return
        alerts = StockService.get_alerts(
            active_only=True,
            producto_id=self.selected_product_id
        )
        if not alerts:
            messagebox.showinfo('Stock','No hay alertas activas para el producto')
            return
        ids = [a['id'] for a in alerts]
        for aid in ids:
            StockService.acknowledge_alert(aid, self.user)
        messagebox.showinfo('Stock', f'{len(ids)} alerta(s) marcadas como atendidas')
        # refresh UI and parent badge immediately
        self.refresh_alerts()
        try:
            app = self.winfo_toplevel()
            if hasattr(app, 'refresh_status_bar'):
                app.refresh_status_bar()
        except Exception:
            pass

    def select_alert(self, event):
        if self.alerts_box.cget("state") == "disabled":
            self.alerts_box.configure(state='normal')
        self.alerts_box.tag_remove("selected", "1.0", "end")
        index = self.alerts_box.index(f"@{event.x},{event.y}")
        line_start = self.alerts_box.index(f"{index} linestart")
        line_end = self.alerts_box.index(f"{index} lineend")
        line = self.alerts_box.get(line_start, line_end).strip()
        self.alerts_box.tag_add("selected", line_start, line_end)
        self.alerts_box.configure(state='disabled')
        if line.startswith('ID '):
            try:
                self.selected_alert_id = int(line.split('|')[0].replace('ID', '').strip())
            except Exception:
                self.selected_alert_id = None
        else:
            self.selected_alert_id = None

    def close_selected_alert(self):
        if not getattr(self, 'selected_alert_id', None):
            messagebox.showwarning('Stock', 'Seleccioná una alerta para cerrar')
            return
        # Only allow closing manual alerts, preserving auto-generated active alerts
        alerts = StockService.get_alerts(
            active_only=False,
            alert_id=self.selected_alert_id
        )
        if not alerts:
            messagebox.showwarning('Stock', 'Alerta no encontrada')
            return
        alert = alerts[0]
        if alert['estado'] != 'ACTIVA':
            messagebox.showinfo('Stock', 'La alerta ya está cerrada')
            return
        if alert['tipo'] != 'MANUAL':
            messagebox.showwarning('Stock', 'Solo se pueden cerrar manualmente las alertas forzadas')
            return
        StockService.acknowledge_alert(self.selected_alert_id, self.user)
        messagebox.showinfo('Stock', f'Alerta manual {self.selected_alert_id} cerrada')
        self.selected_alert_id = None
        self.refresh_alerts()
        try:
            app = self.winfo_toplevel()
            if hasattr(app, 'refresh_status_bar'):
                app.refresh_status_bar()
        except Exception:
            pass

    def refresh_alerts(self):
        # show recent alerts including attended so the state change is visible
        alerts = StockService.get_alerts(active_only=False)
        self.alerts_box.configure(state='normal')
        self.alerts_box.delete('1.0','end')
        self.alerts_box.tag_remove('selected', '1.0', 'end')
        for a in alerts:
            estado = a.get('estado') or 'ACTIVA'
            atendido_por = a.get('atendido_por_nombre') or a.get('atendido_por') or '-'
            line = (
                f"ID {a['id']} | Prod {a.get('producto_nombre') or a.get('producto_id')} | Tipo {a['tipo']} | "
                f"Exist {a.get('existencia_actual')} | {a.get('fecha_hora')} | Estado: {estado} | "
                f"Atendido por: {atendido_por}"
            )
            line += "\n"
            self.alerts_box.insert('end', line)
        if not alerts:
            self.alerts_box.insert('end','No hay alertas activas.')
        self.alerts_box.configure(state='disabled')

    def refresh(self):
        self.refresh_products()
        self.refresh_alerts()

    def clean_resolved_alerts(self):
        # count active alerts before
        try:
            before = StockService.get_alerts(active_only=True)
            before_count = len(before)
        except Exception:
            before_count = 0
        # resolve automatically cleared alerts
        try:
            resolve_stock_alerts(self.user)
        except Exception:
            pass
        # count after
        try:
            after = StockService.get_alerts(active_only=True)
            after_count = len(after)
        except Exception:
            after_count = 0
        cleaned = max(0, before_count - after_count)
        messagebox.showinfo('Stock', f'Se limpiaron {cleaned} alerta(s) resueltas automáticamente')
        # refresh UI and parent badge
        self.refresh_alerts()
        try:
            app = self.winfo_toplevel()
            if hasattr(app, 'refresh_status_bar'):
                app.refresh_status_bar()
        except Exception:
            pass
