import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import time
from app.services.config_service import ConfigService
from app.services.audit_service import AuditService
from app.services.branding_service import BrandingService
from app.services.unit_service import UnitService
from app.services.test_data_service import TestDataService

class SettingsView(ctk.CTkFrame):
    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user

        ctk.CTkLabel(
            self,
            text="Configuración",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0, 12))

        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True)

        for name in [
            "General", "Apariencia", "Datos fiscales",
            "Condiciones", "Dispositivos", "Datos de prueba", "Usuarios y permisos", "Seguridad"
        ]:
            self.tabs.add(name)

        self.build_general()
        self.build_appearance()
        self.build_fiscal()
        self.build_conditions()
        self.build_devices()
        self.build_test_data()
        self.build_permissions()
        self.build_security()

    def build_general(self):

        f = self.tabs.tab("General")

        # Comercio

        ctk.CTkLabel(
            f,
            text="Nombre comercial"
        ).pack(anchor="w", padx=18, pady=(18,4))

        self.nombre = ctk.CTkEntry(
            f,
            placeholder_text="Ej. Mi Empresa"
        )

        self.nombre.pack(fill="x", padx=18)

        self.nombre.insert(
            0,
            ConfigService.get(
                "nombre_comercio",
                "Mi Comercio"
            )
        )

        # Branding

        ctk.CTkLabel(
            f,
            text="Nombre de la aplicación"
        ).pack(anchor="w", padx=18, pady=(18,4))

        self.app_name = ctk.CTkEntry(f)

        self.app_name.pack(fill="x", padx=18)

        self.app_name.insert(
            0,
            ConfigService.get(
                "app_name",
                "FUSIONA"
            )
        )

        ctk.CTkLabel(
            f,
            text="Versión"
        ).pack(anchor="w", padx=18, pady=(12,4))

        self.app_version = ctk.CTkEntry(f)

        self.app_version.pack(fill="x", padx=18)

        self.app_version.insert(
            0,
            ConfigService.get(
                "app_version",
                "1.0.0"
            )
        )

        ctk.CTkLabel(
            f,
            text="Build"
        ).pack(anchor="w", padx=18, pady=(12,4))

        self.app_build = ctk.CTkEntry(f)

        self.app_build.pack(fill="x", padx=18)

        self.app_build.insert(
            0,
            ConfigService.get(
                "app_build",
                "1000"
            )
        )

        ctk.CTkButton(
            f,
            text="Guardar configuración",
            command=self.save_general_configuration
        ).pack(anchor="w", padx=18, pady=18)

    def build_appearance(self):
        f = self.tabs.tab("Apariencia")
        ctk.CTkLabel(f, text="Tema").pack(anchor="w", padx=18, pady=(18,4))
        self.tema = ctk.CTkOptionMenu(f, values=["light", "dark", "system"])
        self.tema.pack(anchor="w", padx=18)
        self.tema.set(ConfigService.get("tema", "dark"))

        ctk.CTkLabel(f, text="Color principal").pack(anchor="w", padx=18, pady=(14,4))
        self.color = ctk.CTkOptionMenu(f, values=["green", "blue", "dark-blue"])
        self.color.pack(anchor="w", padx=18)
        self.color.set(ConfigService.get("color_principal", "green"))

        ctk.CTkLabel(f, text="Fondo de pantalla").pack(anchor="w", padx=18, pady=(14,4))
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(fill="x", padx=18)
        self.fondo = ctk.CTkEntry(row, placeholder_text="Ruta de imagen")
        self.fondo.pack(side="left", fill="x", expand=True)
        self.fondo.insert(0, ConfigService.get("fondo", ""))
        ctk.CTkButton(row, text="Elegir", width=80, command=self.pick_bg).pack(side="left", padx=8)

        ctk.CTkButton(
            f,
            text="Guardar y aplicar apariencia",
            command=self.apply_appearance
        ).pack(anchor="w", padx=18, pady=18)

    def build_fiscal(self):
        f = self.tabs.tab("Datos fiscales")
        self.fiscal = {}
        for label, key in [
            ("Razón social", "razon_social"),
            ("CUIT", "cuit"),
            ("Domicilio fiscal", "domicilio_fiscal"),
            ("Condición fiscal", "condicion_fiscal"),
        ]:
            ctk.CTkLabel(f, text=label).pack(anchor="w", padx=18, pady=(12,4))
            e = ctk.CTkEntry(f)
            e.pack(fill="x", padx=18)
            e.insert(0, ConfigService.get(key, ""))
            self.fiscal[key] = e

        ctk.CTkButton(
            f,
            text="Guardar datos fiscales",
            command=lambda: self.save_pairs(
                [(k, e.get().strip()) for k, e in self.fiscal.items()],
                "CONFIG_FISCAL"
            )
        ).pack(anchor="w", padx=18, pady=18)

    def build_conditions(self):
        f = self.tabs.tab("Condiciones")

        # Use a scrollable frame so all controls are visible on smaller screens
        scroll = ctk.CTkScrollableFrame(f, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(scroll, text="Longitud del código interno").pack(anchor="w", padx=18, pady=(18,4))
        self.code_len = ctk.CTkEntry(scroll, placeholder_text="Ej. 4")
        self.code_len.pack(anchor="w", padx=18)
        self.code_len.insert(0, ConfigService.get("codigo_interno_longitud", "4"))

        self.numeric = ctk.CTkCheckBox(scroll, text="Código interno solo numérico (ej. 0022)")
        self.numeric.pack(anchor="w", padx=18, pady=10)
        if ConfigService.get("codigo_interno_numerico", "1") == "1":
            self.numeric.select()

        ctk.CTkLabel(scroll, text="Longitud esperada del código de barras (0 = sin restricción)").pack(anchor="w", padx=18, pady=(12,4))
        self.bar_len = ctk.CTkEntry(scroll, placeholder_text="Ej. 13 o 0")
        self.bar_len.pack(anchor="w", padx=18)
        self.bar_len.insert(0, ConfigService.get("codigo_barras_longitud", "0"))

        ctk.CTkLabel(scroll, text="Unidades estandarizadas").pack(anchor="w", padx=18, pady=(16,4))
        row = ctk.CTkFrame(scroll, fg_color="transparent")
        row.pack(fill="x", padx=18)
        self.new_unit = ctk.CTkEntry(row, placeholder_text="Ej. kg")
        self.new_unit.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="Agregar unidad", command=self.add_unit).pack(side="left", padx=8)

        self.units = ctk.CTkTextbox(scroll, height=160)
        self.units.pack(fill="x", padx=18, pady=10)
        self.refresh_units()

        ctk.CTkLabel(scroll, text="Aviso de fondo bajo de caja").pack(anchor="w", padx=18, pady=(16,4))
        self.cash_low = ctk.CTkEntry(scroll, placeholder_text="Ej. 5000")
        self.cash_low.pack(anchor="w", padx=18)
        self.cash_low.insert(0, ConfigService.get("caja_fondo_bajo","5000"))

        ctk.CTkLabel(scroll, text="Resto objetivo de caja").pack(anchor="w", padx=18, pady=(12,4))
        self.cash_target = ctk.CTkEntry(scroll, placeholder_text="Ej. 20000")
        self.cash_target.pack(anchor="w", padx=18)
        self.cash_target.insert(0, ConfigService.get("caja_resto_objetivo","20000"))

        ctk.CTkButton(
            scroll,
            text="Guardar condiciones",
            command=lambda: self.save_pairs([
                ("codigo_interno_longitud", self.code_len.get().strip() or "4"),
                ("codigo_interno_numerico", "1" if self.numeric.get() else "0"),
                ("codigo_barras_longitud", self.bar_len.get().strip() or "0"),
                ("caja_fondo_bajo", self.cash_low.get().strip() or "5000"),
                ("caja_resto_objetivo", self.cash_target.get().strip() or "20000"),
            ], "CONFIG_CONDICIONES")
        ).pack(anchor="w", padx=18, pady=18)

    def build_devices(self):
        tab = self.tabs.tab("Dispositivos")

        scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            corner_radius=0
        )
        scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(
            scroll,
            text="Dispositivos y pruebas",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w", padx=18, pady=(18,10))

        ports_row = ctk.CTkFrame(scroll, fg_color="transparent")
        ports_row.pack(fill="x", padx=18, pady=(0,10))

        ctk.CTkButton(
            ports_row,
            text="Detectar puertos COM",
            command=self.detect_serial_ports
        ).pack(side="left")

        self.detected_ports_label = ctk.CTkLabel(
            ports_row,
            text="Todavía no se realizó la detección.",
            justify="left",
            wraplength=600
        )
        self.detected_ports_label.pack(side="left", padx=12)

        ctk.CTkLabel(
            scroll,
            text="IMPRESORA",
            font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w", padx=18, pady=(12,6))

        ctk.CTkLabel(scroll, text="Puerto COM impresora").pack(anchor="w", padx=18, pady=(8,4))
        self.com_printer = ctk.CTkEntry(scroll, placeholder_text="Ej. COM3")
        self.com_printer.pack(fill="x", padx=18)
        self.com_printer.insert(0, ConfigService.get("com_impresora", ""))

        ctk.CTkLabel(scroll, text="Baud impresora").pack(anchor="w", padx=18, pady=(12,4))
        self.baud_printer = ctk.CTkEntry(scroll, placeholder_text="Ej. 115200")
        self.baud_printer.pack(fill="x", padx=18)
        self.baud_printer.insert(0, ConfigService.get("baud_impresora", "115200"))

        ctk.CTkButton(
            scroll,
            text="Enviar página de prueba a la impresora",
            command=self.test_printer
        ).pack(anchor="w", padx=18, pady=(12,18))

        ctk.CTkLabel(
            scroll,
            text="LECTOR DE CÓDIGOS",
            font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w", padx=18, pady=(6,6))

        self.scanner_mode = ctk.CTkOptionMenu(
            scroll,
            values=["Teclado USB (HID)", "Puerto COM / USB-Serial"]
        )
        self.scanner_mode.pack(anchor="w", padx=18, pady=(4,8))
        self.scanner_mode.set(ConfigService.get("modo_lector_barras", "Teclado USB (HID)"))

        ctk.CTkLabel(scroll, text="Puerto COM lector").pack(anchor="w", padx=18, pady=(8,4))
        self.com_scanner = ctk.CTkEntry(scroll, placeholder_text="Solo si trabaja como COM")
        self.com_scanner.pack(fill="x", padx=18)
        self.com_scanner.insert(0, ConfigService.get("com_lector_barras", ""))

        ctk.CTkLabel(scroll, text="Baud lector").pack(anchor="w", padx=18, pady=(12,4))
        self.baud_scanner = ctk.CTkEntry(scroll, placeholder_text="Ej. 9600")
        self.baud_scanner.pack(fill="x", padx=18)
        self.baud_scanner.insert(0, ConfigService.get("baud_lector_barras", "9600"))

        ctk.CTkLabel(
            scroll,
            text=(
                "Tu MS837-U normalmente funciona como teclado USB: no aparece como COM. "
                "Cuando escaneás, escribe el código y suele enviar Enter."
            ),
            wraplength=700,
            justify="left"
        ).pack(anchor="w", padx=18, pady=(12,8))

        ctk.CTkButton(
            scroll,
            text="Probar lector de códigos",
            command=self.test_scanner
        ).pack(anchor="w", padx=18, pady=(4,18))

        ctk.CTkButton(
            scroll,
            text="Guardar dispositivos",
            command=lambda: self.save_pairs([
                ("com_impresora", self.com_printer.get().strip()),
                ("baud_impresora", self.baud_printer.get().strip() or "115200"),
                ("modo_lector_barras", self.scanner_mode.get()),
                ("com_lector_barras", self.com_scanner.get().strip()),
                ("baud_lector_barras", self.baud_scanner.get().strip() or "9600"),
                ("reinicio_pendiente", "1"),
            ], "CONFIG_DISPOSITIVOS")
        ).pack(anchor="w", padx=18, pady=(4,24))

    def detect_serial_ports(self):
        try:
            from serial.tools import list_ports
            ports = list(list_ports.comports())
        except Exception as exc:
            messagebox.showerror(
                "Puertos COM",
                f"No se pudieron detectar los puertos:\n{exc}"
            )
            return

        if not ports:
            self.detected_ports_label.configure(
                text="No se detectaron puertos COM. Un lector HID puede funcionar igualmente."
            )
            return

        text = " | ".join(
            f"{p.device}: {p.description}" for p in ports
        )
        self.detected_ports_label.configure(text=text)

    def test_scanner(self):
        win = ctk.CTkToplevel(self)
        win.title("Prueba de lector")
        win.geometry("620x360")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ctk.CTkLabel(
            win,
            text="Prueba del lector de códigos",
            font=ctk.CTkFont(size=21, weight="bold")
        ).pack(anchor="w", padx=18, pady=(18,8))

        status = ctk.CTkLabel(
            win,
            text="Hacé clic en el campo y escaneá un producto.",
            wraplength=560,
            justify="left"
        )
        status.pack(anchor="w", padx=18, pady=(0,10))

        entry = ctk.CTkEntry(
            win,
            placeholder_text="El código leído aparecerá aquí",
            height=42
        )
        entry.pack(fill="x", padx=18)

        result = ctk.CTkLabel(
            win,
            text="Esperando lectura...",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        result.pack(anchor="w", padx=18, pady=14)

        def accepted(event=None):
            code = entry.get().strip()
            if code:
                result.configure(
                    text=f"✓ Lector reconocido. Código recibido: {code}",
                    text_color="green"
                )
            else:
                result.configure(
                    text="No se recibió ningún código.",
                    text_color="red"
                )

        entry.bind("<Return>", accepted)

        if self.scanner_mode.get() == "Puerto COM / USB-Serial":
            com = self.com_scanner.get().strip()
            try:
                baud = int(self.baud_scanner.get().strip() or "9600")
            except ValueError:
                baud = 9600

            if not com:
                status.configure(
                    text="Configuraste modo COM, pero falta indicar el puerto."
                )
            else:
                status.configure(
                    text=f"Escaneá ahora. También se intentará leer {com} a {baud} baudios durante 8 segundos."
                )

                def read_serial():
                    try:
                        import serial
                        with serial.Serial(com, baudrate=baud, timeout=0.3) as ser:
                            deadline = time.time() + 8
                            received = b""
                            while time.time() < deadline and win.winfo_exists():
                                chunk = ser.read(ser.in_waiting or 1)
                                if chunk:
                                    received += chunk
                                    if b"\n" in received or b"\r" in received:
                                        break
                            text = received.decode(errors="replace").strip()
                            if text and win.winfo_exists():
                                win.after(0, lambda: (
                                    entry.delete(0, "end"),
                                    entry.insert(0, text),
                                    accepted()
                                ))
                    except Exception as exc:
                        if win.winfo_exists():
                            win.after(
                                0,
                                lambda: result.configure(
                                    text=f"No se pudo abrir el lector COM: {exc}",
                                    text_color="red"
                                )
                            )

                threading.Thread(target=read_serial, daemon=True).start()

        ctk.CTkButton(
            win,
            text="Cerrar",
            command=win.destroy
        ).pack(anchor="e", padx=18, pady=18)

        entry.focus_set()

    def test_printer(self):
        com = self.com_printer.get().strip()
        try:
            baud = int(self.baud_printer.get().strip() or "115200")
        except ValueError:
            messagebox.showerror("Impresora", "La velocidad configurada no es válida.")
            return

        if not com:
            messagebox.showwarning(
                "Impresora",
                "Indicá el puerto COM de la impresora antes de realizar la prueba."
            )
            return

        test_text = (
            "\x1b@"
            f"        {BrandingService.get_app_name()}\n"
            "     PAGINA DE PRUEBA\n"
            "--------------------------------\n"
            "Impresora configurada correctamente\n"
            f"Puerto: {com}\n"
            f"Velocidad: {baud}\n"
            "--------------------------------\n"
            "Fecha de prueba desde Configuracion\n\n\n"
            "\x1dV\x00"
        )

        try:
            import serial
            with serial.Serial(com, baudrate=baud, timeout=2) as ser:
                ser.write(test_text.encode("cp850", errors="replace"))
                ser.flush()
            messagebox.showinfo(
                "Impresora",
                "La página de prueba fue enviada a la impresora."
            )
        except Exception as exc:
            messagebox.showerror(
                "Impresora",
                f"No se pudo enviar la prueba:\n\n{exc}"
            )

    def build_test_data(self):
        
        f = self.tabs.tab("Datos de prueba")

        ctk.CTkLabel(
            f,
            text="Datos de prueba",
            font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w", padx=18, pady=(18,10))

        ctk.CTkLabel(
            f,
            text="Carga productos de ejemplo para probar ventas, stock, códigos de barras y filtros.",
            wraplength=650,
            justify="left"
        ).pack(anchor="w", padx=18, pady=(0,12))

        ctk.CTkButton(
            f,
            text="Cargar productos de prueba",
            command=self.load_test_data
        ).pack(anchor="w", padx=18, pady=6)

        ctk.CTkButton(
            f,
            text="Eliminar productos de prueba",
            command=self.delete_test_data
        ).pack(anchor="w", padx=18, pady=6)

    def load_test_data(self):

        TestDataService.load()

        messagebox.showinfo(
            "Datos de prueba",
            "Productos de prueba cargados."
        )

    def delete_test_data(self):
        TestDataService.delete()

        messagebox.showinfo(
            "Datos de prueba",
            "Productos de prueba eliminados."
        )

    def build_permissions(self):
        f = self.tabs.tab("Usuarios y permisos")
        ctk.CTkLabel(
            f,
            text="La edición granular de permisos queda visible y preparada para la siguiente revisión."
        ).pack(anchor="w", padx=18, pady=18)

    def build_security(self):
        f = self.tabs.tab("Seguridad")
        self.show_pw = ctk.CTkCheckBox(f, text="Permitir mostrar contraseñas con el botón 👁")
        self.show_pw.pack(anchor="w", padx=18, pady=(18,8))
        if ConfigService.get("permitir_mostrar_password", "1") == "1":
            self.show_pw.select()

        ctk.CTkButton(
            f,
            text="Guardar seguridad",
            command=lambda: self.save_pairs([
                ("permitir_mostrar_password", "1" if self.show_pw.get() else "0")
            ], "CONFIG_SEGURIDAD")
        ).pack(anchor="w", padx=18, pady=18)

    def save_general_configuration(self):

        app_name = self.app_name.get().strip()
        app_version = self.app_version.get().strip()
        app_build = self.app_build.get().strip()

        if not app_name:

            messagebox.showerror(
                "Branding",
                "Debe indicar un nombre para la aplicación."
            )

            return

        parts = app_version.split(".")

        if (
            len(parts) != 3
            or
            not all(
                p.isdigit()
                for p in parts
            )
        ):

            messagebox.showerror(
                "Branding",
                "La versión debe tener formato X.Y.Z"
            )

            return

        if not app_build.isdigit():

            messagebox.showerror(
                "Branding",
                "El build debe ser numérico."
            )

            return

        previous_name = ConfigService.get(
            "app_name",
            "FUSIONA"
        )

        previous_version = ConfigService.get(
            "app_version",
            "1.0.0"
        )

        ConfigService.set(
            "nombre_comercio",
            self.nombre.get().strip() or "Mi Comercio"
        )

        ConfigService.set(
            "app_name",
            app_name
        )

        ConfigService.set(
            "app_version",
            app_version
        )

        ConfigService.set(
            "app_build",
            app_build
        )

        ConfigService.set(
            "reinicio_pendiente",
            "1"
        )

        AuditService.log(
            self.user,
            "CONFIG_BRANDING",
            "Configuración",
            (
                f"{previous_name} v{previous_version}"
                f" → "
                f"{app_name} v{app_version}"
            )
        )

        root = self.winfo_toplevel()

        if hasattr(
            root,
            "refresh_restart_button"
        ):
            root.refresh_restart_button()

        messagebox.showinfo(
            "Branding actualizado",
            (
                "La configuración fue guardada.\n\n"
                "Reiniciá FUSIONA para aplicar "
                "el nuevo branding."
            )
        )

    def apply_appearance(self):
        ConfigService.set("tema", self.tema.get())
        ConfigService.set("color_principal", self.color.get())
        ConfigService.set("fondo", self.fondo.get().strip())
        ConfigService.set("reinicio_pendiente", "1")

        ctk.set_appearance_mode(self.tema.get())
        root = self.winfo_toplevel()
        if hasattr(root, "refresh_restart_button"):
            root.refresh_restart_button()
        messagebox.showinfo(
            "Apariencia aplicada",
            "El tema, el color principal y el fondo se guardaron correctamente.\n\n"
            f"El botón Reiniciar comenzará a parpadear hasta que reinicies {BrandingService.get_app_name()}."
        )
        AuditService.log(
            self.user,
            "CONFIG_APARIENCIA",
            "Configuración",
            "Apariencia actualizada"
        )

    def pick_bg(self):
        p = filedialog.askopenfilename(
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp"), ("Todos", "*.*")]
        )
        if p:
            self.fondo.delete(0, "end")
            self.fondo.insert(0, p)

    def save_pairs(self, pairs, action):

        for k, v in pairs:

            ConfigService.set(
                k,
                v
            )

        AuditService.log(
            self.user,
            action,
            "Configuración",
            "Configuración actualizada"
        )

        messagebox.showinfo(
            "Guardado",
            "Configuración guardada correctamente."
        )

    def add_unit(self):
        unit = self.new_unit.get().strip()
        if not unit:
            return
        try:
            UnitService.create(unit)
        except Exception:
            pass

        self.new_unit.delete(0, "end")
        self.refresh_units()

    def refresh_units(self):
        rows = UnitService.get_all_active()
        self.units.configure(state="normal")
        self.units.delete("1.0", "end")
        for r in rows:
            self.units.insert("end", r["nombre"] + "\n")
        self.units.configure(state="disabled")
