import customtkinter as ctk
from tkinter import messagebox

from app.services.setup_service import SetupService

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

        card = ctk.CTkFrame(
            self,
            width=500,
            height=500,
            corner_radius=22
        )

        card.place(
            relx=0.5,
            rely=0.5,
            anchor="center"
        )

        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text="Configuración Inicial",
            font=ctk.CTkFont(
                size=28,
                weight="bold"
            )
        ).pack(pady=(30,15))

        self.name = ctk.CTkEntry(
            card,
            width=320,
            placeholder_text="Nombre del administrador"
        )
        self.name.pack(pady=8)

        self.username = ctk.CTkEntry(
            card,
            width=320,
            placeholder_text="Usuario"
        )
        self.username.pack(pady=8)

        self.password = ctk.CTkEntry(
            card,
            width=320,
            placeholder_text="Contraseña",
            show="*"
        )
        self.password.pack(pady=8)

        self.confirm = ctk.CTkEntry(
            card,
            width=320,
            placeholder_text="Confirmar contraseña",
            show="*"
        )
        self.confirm.pack(pady=8)

        ctk.CTkButton(
            card,
            text="Crear Administrador",
            width=320,
            command=self.create_admin
        ).pack(pady=25)

    def create_admin(self):

        if not self.username.get().strip():

            messagebox.showerror(
                "Error",
                "Debe ingresar usuario"
            )
            return

        if self.password.get() != self.confirm.get():

            messagebox.showerror(
                "Error",
                "Las contraseñas no coinciden"
            )
            return

        SetupService.create_first_admin(
            self.username.get().strip(),
            self.name.get().strip(),
            self.password.get()
        )

        messagebox.showinfo(
            "Correcto",
            "Administrador creado"
        )

        self.on_finish()