import customtkinter as ctk

class PlaceholderView(ctk.CTkFrame):
    def __init__(self, master, title):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            self,
            text="Módulo en desarrollo."
        ).pack(anchor="w", pady=12)
