import customtkinter as ctk
from tkinter import messagebox
from app.services.user_service import (
    UserService
)
from app.infrastructure.security import (
    hash_password
)
from app.services.audit_service import AuditService

class AccountsView(ctk.CTkFrame):
    def __init__(self, master, current_user, allow_show_password=True):
        super().__init__(master, fg_color="transparent")
        self.current_user = current_user
        self.visible = False

        ctk.CTkLabel(
            self,
            text="Cuentas de usuarios",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0, 14))

        form = ctk.CTkFrame(self, corner_radius=16)
        form.pack(fill="x", pady=(0, 14))

        frame = ctk.CTkFrame(form, fg_color="transparent")
        frame.pack(fill="x", padx=14, pady=14)

        ctk.CTkLabel(frame, text="Nombre completo").grid(row=0, column=0, sticky="w", padx=6)
        ctk.CTkLabel(frame, text="Usuario").grid(row=0, column=1, sticky="w", padx=6)
        ctk.CTkLabel(frame, text="Contraseña").grid(row=0, column=2, sticky="w", padx=6)
        ctk.CTkLabel(frame, text="Rol").grid(row=0, column=4, sticky="w", padx=6)

        self.name = ctk.CTkEntry(frame, placeholder_text="Ej. Juan Pérez", width=180)
        self.name.grid(row=1, column=0, padx=6, pady=6)

        self.user = ctk.CTkEntry(frame, placeholder_text="Ej. juan", width=150)
        self.user.grid(row=1, column=1, padx=6, pady=6)

        self.password = ctk.CTkEntry(frame, placeholder_text="Mínimo 6 caracteres", show="*", width=180)
        self.password.grid(row=1, column=2, padx=6, pady=6)

        if allow_show_password:
            self.toggle_button = ctk.CTkButton(frame, text="👁", width=42, command=self.toggle)
            self.toggle_button.grid(row=1, column=3, padx=4)
            self.update_toggle_button()

        self.role = ctk.CTkOptionMenu(frame, values=["empleado", "dueno"], width=130)
        self.role.grid(row=1, column=4, padx=6)
        self.role.set("empleado")

        ctk.CTkButton(frame, text="Crear cuenta", command=self.create).grid(row=1, column=5, padx=8)

        ctk.CTkLabel(
            form,
            text="Todos los campos son obligatorios. La contraseña debe tener al menos 6 caracteres.",
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", padx=22, pady=(0, 12))

        ctk.CTkLabel(
            self,
            text="Permisos del usuario seleccionado",
            font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w", pady=(8,4))

        self.perm_user = ctk.CTkEntry(self, placeholder_text="Usuario exacto")
        self.perm_user.pack(fill="x", pady=(0,6))

        self.perm_checks = {}
        for label, key in [
            ("Puede configurar", "puede_configurar"),
            ("Puede editar productos", "puede_editar_productos"),
            ("Puede editar stock", "puede_editar_stock"),
            ("Puede ver movimientos", "puede_ver_movimientos"),
            ("Puede abrir/cerrar caja", "puede_abrir_cerrar_caja"),
            ("Puede registrar egresos", "puede_registrar_egresos"),
        ]:
            cb = ctk.CTkCheckBox(self, text=label)
            cb.pack(anchor="w", pady=2)
            self.perm_checks[key] = cb

        ctk.CTkButton(
            self,
            text="Guardar permisos",
            command=self.save_permissions
        ).pack(anchor="w", pady=8)

        self.list = ctk.CTkTextbox(self)
        self.list.pack(fill="both", expand=True)
        self.refresh()

    def update_toggle_button(self):
        if hasattr(self, "toggle_button") and self.toggle_button.winfo_exists():
            self.toggle_button.configure(
                fg_color="#2563EB" if self.visible else "#374151",
                hover_color="#1D4ED8" if self.visible else "#1F2937",
                text_color="#FFFFFF"
            )

    def toggle(self):
        self.visible = not self.visible
        self.password.configure(show="" if self.visible else "*")
        self.update_toggle_button()

    def create(self):
        name = self.name.get().strip()
        username = self.user.get().strip()
        password = self.password.get()
        role = self.role.get()

        missing = []
        if not name:
            missing.append("Nombre completo")
        if not username:
            missing.append("Usuario")
        if not password:
            missing.append("Contraseña")
        if missing:
            messagebox.showwarning(
                "Datos incompletos",
                "Faltan completar:\n\n- " + "\n- ".join(missing)
            )
            return

        if len(password) < 6:
            messagebox.showwarning(
                "Contraseña demasiado corta",
                "La contraseña debe tener al menos 6 caracteres."
            )
            return

        salt, ph = hash_password(password)

        try:

            uid = UserService.create(
                username,
                name,
                role,
                salt,
                ph
            )

            all_yes = (
                1
                if role == "dueno"
                else 0
            )

            UserService.save_permissions(
                uid,
                all_yes,
                all_yes,
                all_yes,
                all_yes,
                all_yes,
                all_yes
            )
        except Exception as exc:
            messagebox.showerror(
                "No se pudo crear",
                f"Verificá que el usuario no esté repetido.\n\n{exc}"
            )
            return

        AuditService.log(self.current_user, "CREAR_USUARIO", "Cuentas", f"{username} ({role})")
        self.name.delete(0, "end")
        self.user.delete(0, "end")
        self.password.delete(0, "end")
        self.refresh()
        messagebox.showinfo("Usuario creado", f"Se creó la cuenta '{username}'.")

    def refresh(self):
        rows = UserService.get_all()

        self.list.configure(state="normal")
        self.list.delete("1.0", "end")
        for r in rows:
            self.list.insert(
                "end",
                f"{r['nombre']} | Usuario: {r['usuario']} | Rol: {r['rol']} | "
                f"{'Activo' if r['activo'] else 'Inactivo'} | {r['creado_en']}\n"
            )
        self.list.configure(state="disabled")


    def save_permissions(self):
        if self.current_user.get("rol") != "dueno":
            messagebox.showerror(
                "Sin permiso",
                "Solo el dueño puede otorgar o quitar permisos."
            )
            return

        username = self.perm_user.get().strip()
        if not username:
            messagebox.showwarning("Usuario", "Ingresá el usuario exacto.")
            return

        user_data = UserService.get_by_username(
            username
        )

        values = [
            1 if self.perm_checks[key].get() else 0
            for key in [
                "puede_configurar",
                "puede_editar_productos",
                "puede_editar_stock",
                "puede_ver_movimientos",
                "puede_abrir_cerrar_caja",
                "puede_registrar_egresos",
            ]
        ]

        if not user_data:

            messagebox.showerror(
                "Usuario",
                "No se encontró ese usuario."
            )

            return

        UserService.save_permissions(
            user_data["id"],
            values[0],
            values[1],
            values[2],
            values[3],
            values[4],
            values[5]
        )

        AuditService.log(
            self.current_user,
            "MODIFICAR_PERMISOS",
            "Cuentas",
            f"Permisos actualizados para {username}"
        )
        messagebox.showinfo("Permisos", "Permisos guardados.")
