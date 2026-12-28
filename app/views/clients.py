import customtkinter as ctk
from tkinter import messagebox
from app.services.client_service import ClientService
from app.services.audit_service import AuditService

class ClientsView(ctk.CTkFrame):

    def __init__(self, master, current_user):

        super().__init__(
            master,
            fg_color="transparent"
        )

        self.user = current_user
        self.selected_id = None

        ctk.CTkLabel(
            self,
            text="Clientes",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            )
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        body = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        body.pack(
            fill="both",
            expand=True
        )

        body.grid_columnconfigure(
            (0, 1),
            weight=1
        )

        body.grid_rowconfigure(
            0,
            weight=1
        )

        form = ctk.CTkScrollableFrame(
            body,
            corner_radius=16
        )

        form.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 8)
        )

        ctk.CTkLabel(
            form,
            text="Ficha de cliente",
            font=ctk.CTkFont(
                size=20,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=14,
            pady=(14, 10)
        )

        self.fields = {}

        def field(label, key):
            ctk.CTkLabel(
                form,
                text=label
            ).pack(
                anchor="w",
                padx=14,
                pady=(7, 3)
            )

            e = ctk.CTkEntry(form)

            e.pack(
                fill="x",
                padx=14
            )

            self.fields[key] = e

        field("Nombre / Razón social", "nombre")
        field("Teléfono", "telefono")
        field("Email", "email")
        field("DNI / CUIT", "dni_cuit")
        field("Dirección", "direccion")

        ctk.CTkLabel(
            form,
            text="Observaciones"
        ).pack(
            anchor="w",
            padx=14,
            pady=(7, 3)
        )

        self.notes = ctk.CTkTextbox(
            form,
            height=100
        )

        self.notes.pack(
            fill="x",
            padx=14
        )

        buttons = ctk.CTkFrame(
            form,
            fg_color="transparent"
        )

        buttons.pack(
            fill="x",
            padx=14,
            pady=14
        )

        btn_defs = [
            ("Guardar", self.save),
            ("Nuevo", self.clear),
            ("Desactivar", lambda: self.set_active(False)),
            ("Reactivar", lambda: self.set_active(True)),
        ]

        for i, (txt, cmd) in enumerate(btn_defs):
            ctk.CTkButton(
                buttons,
                text=txt,
                width=100,
                command=cmd
            ).pack(
                side="left",
                padx=(0 if i == 0 else 6)
            )

        right = ctk.CTkFrame(
            body,
            corner_radius=16
        )

        right.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(8, 0)
        )

        right.grid_rowconfigure(
            2,
            weight=1
        )

        right.grid_columnconfigure(
            0,
            weight=1
        )

        ctk.CTkLabel(
            right,
            text="Listado de clientes",
            font=ctk.CTkFont(
                size=20,
                weight="bold"
            )
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=14,
            pady=(14, 10)
        )

        self.search = ctk.CTkEntry(
            right,
            placeholder_text="Buscar por nombre, teléfono o DNI/CUIT"
        )

        self.search.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=14,
            pady=(0, 8)
        )

        self.search.bind(
            "<KeyRelease>",
            lambda e: self.refresh()
        )

        self.box = ctk.CTkTextbox(right)

        self.box.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=14,
            pady=(0, 14)
        )

        self.box.bind(
            "<Button-1>",
            self.select_line
        )

        self.refresh()

    def can_manage_clients(self):

        if self.user.get("rol") == "dueno":
            return True

        permissions = self.user.get(
            "permisos",
            {}
        )

        return bool(

            permissions.get(
                "puede_configurar",
                0
            )

            or

            permissions.get(
                "puede_administrar_clientes",
                0
            )

        )

    def refresh(self):
        q = self.search.get().strip() if hasattr(self, "search") else ""
        rows = ClientService.search(q)

        self.box.configure(state="normal")
        self.box.delete("1.0","end")
        for r in rows:
            self.box.insert(
                "end",
                f"ID {r['id']} | {'ACTIVO' if r['activo'] else 'INACTIVO'} | "
                f"{r['nombre']} | Tel {r['telefono'] or '-'} | DNI/CUIT {r['dni_cuit'] or '-'}\n"
            )
        self.box.configure(state="disabled")

    def select_line(self, event):
        idx = self.box.index(f"@{event.x},{event.y} linestart")
        line = self.box.get(idx, f"{idx} lineend")

        self.box.tag_remove("selected","1.0","end")

        if not line.startswith("ID "):
            return

        try:
            self.selected_id = int(line.split("|")[0].replace("ID","").strip())
        except:
            self.selected_id = None
            return

        line_no = int(float(idx))
        self.box.tag_add("selected",f"{line_no}.0",f"{line_no}.end")
        self.box.tag_config("selected",background="#3b4a5a")

        r = ClientService.get_by_id(
            self.selected_id
        )

        if not r:
            return

        self.clear(keep=True)
        for key in self.fields:
            self.fields[key].insert(0, r[key] or "")
        self.notes.insert("1.0", r["observaciones"] or "")

    def save(self):
        if not self.can_manage_clients():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar clientes."
            )

            return
        name = self.fields["nombre"].get().strip()
        if not name:
            messagebox.showwarning("Nombre","Ingresá el nombre del cliente.")
            return

        data = {
            "nombre": name,
            "telefono": self.fields["telefono"].get().strip(),
            "email": self.fields["email"].get().strip(),
            "dni_cuit": self.fields["dni_cuit"].get().strip(),
            "direccion": self.fields["direccion"].get().strip(),
            "observaciones": self.notes.get(
                "1.0",
                "end"
            ).strip()
        }

        if self.selected_id:

            ClientService.update(
                self.user,
                self.selected_id,
                data
            )

            action = "MODIFICAR_CLIENTE"

        else:

            ClientService.create(
                self.user,
                data
            )

            action = "CREAR_CLIENTE"


        AuditService.log(
            self.user,
            action,
            "Clientes",
            name
        )

        self.clear()
        self.refresh()

    def set_active(self, active):
        
        if not self.can_manage_clients():

            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para administrar clientes."
            )

            return

        if not self.selected_id:

            messagebox.showwarning(
                "Seleccionar",
                "Seleccioná un cliente."
            )

            return

        client = ClientService.get_by_id(
            self.selected_id
        )

        ClientService.set_active(
            self.user,
            self.selected_id,
            active
        )

        AuditService.log(
            self.user,
            "REACTIVAR_CLIENTE" if active else "DESACTIVAR_CLIENTE",
            "Clientes",
            client["nombre"] if client else str(self.selected_id)
        )

        self.refresh()

    def clear(self, keep=False):
        if not keep:
            self.selected_id = None
        for e in self.fields.values():
            e.delete(0,"end")
        self.notes.delete("1.0","end")
