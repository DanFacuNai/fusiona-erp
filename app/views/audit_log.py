import customtkinter as ctk
from app.services.audit_service import (
    AuditService
)

class AuditLogView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(
            self,
            text="Movimientos",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w")
        self.box = ctk.CTkTextbox(self)
        self.box.pack(fill="both", expand=True, pady=12)
        self.refresh()

    def refresh(self):
        rows = AuditService.get_recent(
            1000
        )
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        for r in rows:
            self.box.insert(
                "end",
                f"{r['fecha']} | {r['usuario']} | {r['modulo']} | {r['accion']}\n"
                f"    {r['detalle'] or ''}\n\n"
            )
        self.box.configure(state="disabled")
