import customtkinter as ctk
from tkinter import messagebox
from app.services.task_service import (
    TaskService
)
from app.services.audit_service import AuditService

class TasksView(ctk.CTkFrame):
    def __init__(self, master, current_user):
        super().__init__(master, fg_color="transparent")
        self.user = current_user
        self.selected_id = None
        self.rows_cache = []

        ctk.CTkLabel(
            self,
            text="Tareas",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w", pady=(0,10))

        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.pack(fill="x", pady=(0,8))

        self.status_filter = ctk.CTkOptionMenu(
            filters,
            values=["Pendientes", "Resueltas", "Todas"],
            command=lambda _: self.refresh()
        )
        self.status_filter.set("Pendientes")
        self.status_filter.pack(side="left")

        self.type_filter = ctk.CTkOptionMenu(
            filters,
            values=["Todas", "Productos", "Pagos", "Comprobantes", "Códigos"],
            command=lambda _: self.refresh()
        )
        self.type_filter.set("Todas")
        self.type_filter.pack(side="left", padx=8)

        self.search = ctk.CTkEntry(
            filters,
            placeholder_text="Buscar por título o descripción"
        )
        self.search.pack(side="left", fill="x", expand=True, padx=8)
        self.search.bind("<KeyRelease>", lambda e: self.refresh())

        self.box = ctk.CTkTextbox(self)
        self.box.pack(fill="both", expand=True)
        self.box.bind("<Button-1>", self.select_line)

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", pady=10)

        ctk.CTkButton(
            actions,
            text="Resolver tarea",
            command=self.resolve_selected
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="Marcar resuelta",
            command=self.mark_resolved
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            actions,
            text="Eliminar tarea",
            command=self.delete_selected
        ).pack(side="right")

        self.detail = ctk.CTkLabel(
            self,
            text="Seleccioná una tarea para ver sus detalles.",
            justify="left",
            wraplength=900
        )
        self.detail.pack(anchor="w", pady=(0,8))

        self.refresh()

    def _type_group_match(self, tipo):
        selected = self.type_filter.get()
        if selected == "Todas":
            return True
        t = (tipo or "").lower()
        if selected == "Productos":
            return "producto" in t or "stock" in t
        if selected == "Pagos":
            return "pago" in t or "transfer" in t
        if selected == "Comprobantes":
            return "comprobante" in t or "posnet" in t
        if selected == "Códigos":
            return "codigo" in t or "barra" in t
        return True

    def refresh(self):
        status = self.status_filter.get() if hasattr(self, "status_filter") else "Pendientes"
        q = self.search.get().strip() if hasattr(self, "search") else ""

        rows = TaskService.get_tasks(
            status,
            q
        )

        self.rows_cache = [dict(r) for r in rows if self._type_group_match(r["tipo"])]

        self.box.configure(state="normal")
        self.box.delete("1.0", "end")

        for r in self.rows_cache:
            self.box.insert(
                "end",
                f"ID {r['id']} | {r['estado'].upper()} | [{r['tipo']}] {r['titulo']}\n"
                f"    {r['descripcion'] or ''}\n"
                f"    Origen: {r['origen_usuario'] or '-'} | Fecha: {r['fecha_creacion']}\n\n"
            )

        self.box.configure(state="disabled")
        self.selected_id = None
        self.detail.configure(text="Seleccioná una tarea para ver sus detalles.")

    def select_line(self, event):
        idx = self.box.index(f"@{event.x},{event.y} linestart")
        line = self.box.get(idx, f"{idx} lineend")

        if not line.startswith("ID "):
            return

        try:
            task_id = int(line.split("|")[0].replace("ID", "").strip())
        except ValueError:
            return

        self.selected_id = task_id

        self.box.tag_remove("selected", "1.0", "end")
        line_no = int(float(idx))

        # Highlight the task block (up to 3 lines)
        self.box.tag_add("selected", f"{line_no}.0", f"{line_no+2}.end")
        self.box.tag_config("selected", background="#3b4a5a")

        row = next((r for r in self.rows_cache if r["id"] == task_id), None)
        if row:
            self.detail.configure(
                text=(
                    f"Tarea seleccionada: {row['titulo']}\n"
                    f"Tipo: {row['tipo']} | Estado: {row['estado']}\n"
                    f"Descripción: {row['descripcion'] or '-'}\n"
                    f"Referencia: {row['referencia'] or '-'} | Código: {row['codigo_barras'] or '-'}"
                )
            )

    def _get_selected(self):

        if not self.selected_id:

            messagebox.showwarning(
                "Seleccionar tarea",
                "Seleccioná una tarea del listado."
            )

            return None

        return TaskService.get_by_id(
            self.selected_id
        )

    def resolve_selected(self):
        task = self._get_selected()
        if not task:
            return

        win = ctk.CTkToplevel(self)
        win.title("Resolver tarea")
        win.geometry("560x520")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            scroll,
            text="Resolver tarea",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", pady=(4,10))

        ctk.CTkLabel(
            scroll,
            text=task["titulo"],
            font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            scroll,
            text=f"Tipo: {task['tipo']}\nDescripción: {task['descripcion'] or '-'}",
            justify="left",
            wraplength=500
        ).pack(anchor="w", pady=(4,12))

        tipo = (task["tipo"] or "").lower()

        if "producto" in tipo:
            ctk.CTkLabel(
                scroll,
                text="Esta tarea corresponde a un artículo cargado manualmente en una venta."
            ).pack(anchor="w", pady=(6,8))

            ctk.CTkButton(
                scroll,
                text="Crear producto nuevo con estos datos",
                command=lambda: self._guide_product_create(task, win)
            ).pack(fill="x", pady=4)

            ctk.CTkButton(
                scroll,
                text="Asociar a producto existente",
                command=lambda: self._guide_product_existing(task, win)
            ).pack(fill="x", pady=4)

        elif "comprobante" in tipo:
            ctk.CTkLabel(
                scroll,
                text="Esta tarea corresponde a un comprobante pendiente."
            ).pack(anchor="w", pady=(6,8))

            ctk.CTkButton(
                scroll,
                text="Marcar comprobante asociado",
                command=lambda: self._resolve_now(task, win)
            ).pack(fill="x", pady=4)

        elif "transfer" in tipo or "pago" in tipo:
            ctk.CTkLabel(
                scroll,
                text="Revisá o completá los datos del pago relacionado y luego marcá la tarea como resuelta."
            ).pack(anchor="w", pady=(6,8))

            ctk.CTkButton(
                scroll,
                text="Marcar datos de pago completados",
                command=lambda: self._resolve_now(task, win)
            ).pack(fill="x", pady=4)

        elif "codigo" in tipo:
            ctk.CTkLabel(
                scroll,
                text="Revisá el código informado y corregilo en Productos antes de resolver."
            ).pack(anchor="w", pady=(6,8))

            ctk.CTkButton(
                scroll,
                text="Marcar código revisado",
                command=lambda: self._resolve_now(task, win)
            ).pack(fill="x", pady=4)

        else:
            ctk.CTkLabel(
                scroll,
                text="No hay un asistente específico para este tipo de tarea."
            ).pack(anchor="w", pady=(6,8))

        ctk.CTkButton(
            scroll,
            text="Marcar tarea como resuelta",
            command=lambda: self._resolve_now(task, win)
        ).pack(fill="x", pady=(14,4))

        ctk.CTkButton(
            scroll,
            text="Cancelar",
            command=win.destroy
        ).pack(fill="x", pady=4)

    def _guide_product_create(self, task, win):
        messagebox.showinfo(
            "Guía",
            "Ingresá a Productos > Producto nuevo.\n\n"
            f"Descripción sugerida: {task['descripcion'] or '-'}\n"
            f"Código de barras sugerido: {task['codigo_barras'] or '-'}\n\n"
            "Luego de crear el producto, volvé a Tareas y marcala como resuelta.",
            parent=win
        )

    def _guide_product_existing(self, task, win):
        messagebox.showinfo(
            "Guía",
            "Ingresá a Productos > Editar productos o Stock y buscá el producto existente.\n\n"
            "Cuando confirmes que el artículo ya está correctamente asociado, "
            "volvé a Tareas y marcala como resuelta.",
            parent=win
        )

    def _resolve_now(self, task, win=None):
        TaskService.resolve(
            task["id"],
            self.user["usuario"]
        )

        AuditService.log(
            self.user,
            "RESOLVER_TAREA",
            "Tareas",
            f"Tarea {task['id']} | {task['titulo']}"
        )

        if win:
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()

        self.refresh()

    def mark_resolved(self):
        task = self._get_selected()
        if task:
            self._resolve_now(task)

    def delete_selected(self):
        task = self._get_selected()
        if not task:
            return

        # Restrict delete to owner or users with config permission
        allowed = (
            self.user.get("rol") == "dueno"
            or bool(self.user.get("permisos", {}).get("puede_configurar", 0))
        )

        if not allowed:
            messagebox.showerror(
                "Sin permiso",
                "No tenés permiso para eliminar tareas."
            )
            return

        confirm = messagebox.askyesno(
            "Eliminar tarea",
            "¿Seguro que desea eliminar esta tarea?\n\n"
            "La tarea desaparecerá del listado, pero la venta o movimiento original no se eliminará."
        )

        if not confirm:
            return

        TaskService.delete(
            self.user,
            task["id"]
        )

        AuditService.log(
            self.user,
            "ELIMINAR_TAREA",
            "Tareas",
            f"Tarea {task['id']} | {task['titulo']}"
        )

        self.refresh()
