import customtkinter as ctk
from tkinter import messagebox

from app.services.setup_service import (
    SetupService
)


class FirstRunSetupView(ctk.CTkFrame):

    def __init__(
        self,
        master,
        on_finish
    ):
        super().__init__(
            master,
            fg_color="transparent"
        )

        self.on_finish = on_finish

        self.step = 1

        self.company_name = ctk.StringVar()
        self.company_cuit = ctk.StringVar()

        self.admin_name = ctk.StringVar()
        self.admin_user = ctk.StringVar()
        self.admin_password = ctk.StringVar()
        self.admin_confirm = ctk.StringVar()

        self.card = ctk.CTkFrame(
            self,
            width=620,
            height=700,
            corner_radius=22
        )

        self.card.place(
            relx=0.5,
            rely=0.5,
            anchor="center"
        )

        self.card.pack_propagate(False)

        self.render_step()

    def clear_card(self):

        for widget in self.card.winfo_children():
            widget.destroy()

    def render_step(self):

        self.clear_card()

        if self.step == 1:

            self.render_company_step()

        elif self.step == 2:

            self.render_admin_step()

        else:

            self.render_summary_step()

    # --------------------------------------------------
    # PASO 1
    # --------------------------------------------------

    def render_company_step(self):

        ctk.CTkLabel(
            self.card,
            text="Bienvenido a FUSIONA ERP",
            font=ctk.CTkFont(
                size=28,
                weight="bold"
            )
        ).pack(
            pady=(25, 10)
        )

        ctk.CTkLabel(
            self.card,
            text="Paso 1 de 3 • Datos de la Empresa"
        ).pack(
            pady=(0, 20)
        )
        ctk.CTkLabel(
            self.card,
            text="Nombre comercial *"
        ).pack(
            anchor="w",
            padx=120,
            pady=(8, 0)
        )
        
        self.company_name_entry = ctk.CTkEntry(
            self.card,
            width=380,
            textvariable=self.company_name,
            placeholder_text="Ej: Panificadora Don José"
        )

        self.company_name_entry.pack(
            pady=8
        )

        ctk.CTkLabel(
            self.card,
            text="CUIT (opcional)"
        ).pack(
            anchor="w",
            padx=120,
            pady=(8, 0)
        )

        self.company_cuit_entry = ctk.CTkEntry(
            self.card,
            width=380,
            textvariable=self.company_cuit,
            placeholder_text="Ej: 30-12345678-9"
        )

        self.company_cuit_entry.pack(
            pady=8
        )

        ctk.CTkLabel(
            self.card,
            text=(
                "El nombre comercial se mostrara en todo el sistema.\n"
                "El CUIT es opcional y puede completarse mas adelante."
            ),
            justify="center"
        ).pack(
            pady=(12, 20)
        )

        ctk.CTkButton(
            self.card,
            text="Siguiente",
            width=250,
            command=self.next_from_company
        ).pack(
            pady=8
        )

    def next_from_company(self):

        if len(
            self.company_name.get().strip()
        ) < 3:

            messagebox.showerror(
                "Empresa",
                "Ingresá un nombre comercial válido."
            )

            return

        self.step = 2

        self.render_step()

    # --------------------------------------------------
    # PASO 2
    # --------------------------------------------------

    def render_admin_step(self):

        ctk.CTkLabel(
            self.card,
            text="Administrador Principal",
            font=ctk.CTkFont(
                size=28,
                weight="bold"
            )
        ).pack(
            pady=(25, 10)
        )

        ctk.CTkLabel(
            self.card,
            text="Paso 2 de 3 • Usuario Administrador"
        ).pack(
            pady=(0, 20)
        )

        ctk.CTkLabel(
            self.card,
            text="Nombre completo del administrador *"
        ).pack(
            anchor="w",
            padx=120,
            pady=(5, 0)
        )

        self.admin_name_entry = ctk.CTkEntry(
            self.card,
            width=380,
            textvariable=self.admin_name,
            placeholder_text="Ej: Juan Pérez"
        )

        self.admin_name_entry.pack(
            pady=8
        )

        ctk.CTkLabel(
            self.card,
            text="Usuario de acceso *"
        ).pack(
            anchor="w",
            padx=120,
            pady=(8, 0)
        )

        self.admin_user_entry = ctk.CTkEntry(
            self.card,
            width=380,
            textvariable=self.admin_user,
            placeholder_text="Ej: admin"
        )

        self.admin_user_entry.pack(
            pady=8
        )

        ctk.CTkLabel(
            self.card,
            text="Contraseña *"
        ).pack(
            anchor="w",
            padx=120,
            pady=(8, 0)
        )

        self.admin_password_entry = ctk.CTkEntry(
            self.card,
            width=380,
            textvariable=self.admin_password,
            placeholder_text="Contraseña",
            show="*"
        )

        self.admin_password_entry.pack(
            pady=8
        )

        ctk.CTkLabel(
            self.card,
            text="Confirmar contraseña *"
        ).pack(
            anchor="w",
            padx=120,
            pady=(8, 0)
        )
        
        self.admin_confirm_entry = ctk.CTkEntry(
            self.card,
            width=380,
            textvariable=self.admin_confirm,
            placeholder_text="Confirmar contraseña",
            show="*"
        )

        self.admin_confirm_entry.pack(
            pady=8
        )

        ctk.CTkLabel(
            self.card,
            text=(
                "Requisitos:\n"
                "• Nombre: minimo 3 caracteres\n"
                "• Usuario: minimo 4 caracteres\n"
                "• Contraseña: minimo 6 caracteres"
            ),
            justify="left"
        ).pack(
            pady=(10, 10)
        )

        buttons = ctk.CTkFrame(
            self.card,
            fg_color="transparent"
        )

        buttons.pack(
            pady=(5, 15)
        )

        ctk.CTkButton(
            buttons,
            text="Volver",
            width=180,
            command=self.back_to_company
        ).pack(
            side="left",
            padx=8
        )

        ctk.CTkButton(
            buttons,
            text="Siguiente",
            width=180,
            command=self.next_from_admin
        ).pack(
            side="left",
            padx=8
        )

        
    def back_to_company(self):

        self.step = 1

        self.render_step()

    def next_from_admin(self):

        if len(
            self.admin_name.get().strip()
        ) < 3:

            messagebox.showerror(
                "Administrador",
                "Ingresá un nombre válido."
            )

            return

        if len(
            self.admin_user.get().strip()
        ) < 4:

            messagebox.showerror(
                "Usuario",
                "El usuario debe tener al menos 4 caracteres."
            )

            return

        if len(
            self.admin_password.get()
        ) < 6:

            messagebox.showerror(
                "Contraseña",
                "La contraseña debe tener al menos 6 caracteres."
            )

            return

        if (
            self.admin_password.get()
            !=
            self.admin_confirm.get()
        ):

            messagebox.showerror(
                "Contraseña",
                "Las contraseñas no coinciden."
            )

            return

        self.step = 3

        self.render_step()

    # --------------------------------------------------
    # PASO 3
    # --------------------------------------------------

    def render_summary_step(self):

        ctk.CTkLabel(
            self.card,
            text="Resumen",
            font=ctk.CTkFont(
                size=28,
                weight="bold"
            )
        ).pack(
            pady=(25, 15)
        )

        summary = (
            f"Nombre Comercial\n"
            f"{self.company_name.get()}\n\n"
            f"CUIT\n"
            f"{self.company_cuit.get() or 'No informado'}\n\n"
            f"Administrador\n"
            f"{self.admin_name.get()}\n\n"
            f"Usuario de acceso\n"
            f"{self.admin_user.get()}"
        )

        ctk.CTkLabel(
            self.card,
            text=summary,
            justify="left"
        ).pack(
            pady=15
        )
        ctk.CTkLabel(
            self.card,
            text=(
                "Revise la informacion antes de finalizar.\n"
                "El usuario administrador tendra acceso completo."
            )
        ).pack(
            pady=(0, 15)
        )

        buttons = ctk.CTkFrame(
            self.card,
            fg_color="transparent"
        )

        buttons.pack(
            pady=25
        )

        ctk.CTkButton(
            buttons,
            text="Volver",
            width=180,
            command=self.back_to_admin
        ).pack(
            side="left",
            padx=8
        )

        ctk.CTkButton(
            buttons,
            text="Finalizar Configuración",
            width=220,
            command=self.finish_setup
        ).pack(
            side="left",
            padx=8
        )

    def back_to_admin(self):

        self.step = 2

        self.render_step()

    # --------------------------------------------------
    # GUARDADO FINAL
    # --------------------------------------------------

    def finish_setup(self):

        SetupService.create_first_admin(
            self.company_name.get().strip(),
            self.company_cuit.get().strip(),
            self.admin_user.get().strip(),
            self.admin_name.get().strip(),
            self.admin_password.get()
        )

        messagebox.showinfo(
            "Configuración Inicial",
            "FUSIONA ERP fue configurado correctamente."
        )

        self.on_finish()