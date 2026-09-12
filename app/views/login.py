import customtkinter as ctk
from tkinter import messagebox
from app.services.user_service import UserService
from app.services.branding_service import BrandingService

class LoginView(ctk.CTkFrame):
    def __init__(self, master, on_login, allow_show_password=True):
        super().__init__(master, fg_color="transparent")
        self.on_login = on_login
        self.visible = False

        card = ctk.CTkFrame(self, width=430, height=430, corner_radius=22)
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text=BrandingService.get_app_name(),
            font=ctk.CTkFont(
                size=32,
                weight="bold"
            )
        ).pack(pady=(48, 24))

        self.username = ctk.CTkEntry(card, width=310, height=44, placeholder_text="Usuario")
        self.username.pack(pady=8)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(pady=8)

        self.password = ctk.CTkEntry(
            row,
            width=260 if allow_show_password else 310,
            height=44,
            placeholder_text="Contraseña",
            show="*"
        )
        self.password.pack(side="left")

        if allow_show_password:
            self.toggle_button = ctk.CTkButton(
                row,
                text="👁",
                width=42,
                height=44,
                command=self.toggle_password
            )
            self.toggle_button.pack(side="left", padx=(8, 0))
            self.update_toggle_button()

        self.password.bind("<Return>", lambda e: self.login())

        ctk.CTkButton(
            card,
            text="Ingresar",
            width=310,
            height=46,
            command=self.login
        ).pack(pady=(20, 10))

        ctk.CTkLabel(
            card,
            text="Solicite las credenciales al administrador del sistema",
            font=ctk.CTkFont(size=12)
        ).pack()

    def update_toggle_button(self):
        if hasattr(self, "toggle_button") and self.toggle_button.winfo_exists():
            self.toggle_button.configure(
                fg_color="#2563EB" if self.visible else "#374151",
                hover_color="#1D4ED8" if self.visible else "#1F2937",
                text_color="#FFFFFF"
            )

    def toggle_password(self):
        self.visible = not self.visible
        self.password.configure(show="" if self.visible else "*")
        self.update_toggle_button()

    def login(self):
        user = UserService.authenticate(
            self.username.get(),
            self.password.get()
        )
        if not user:
            messagebox.showerror("Acceso denegado", "Usuario o contraseña incorrectos.")
            return
        self.on_login(user)
