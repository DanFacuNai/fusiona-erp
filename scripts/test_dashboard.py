import time
import tkinter as tk
from app.views.dashboard import DashboardView

root = tk.Tk()
root.geometry('800x600')
view = DashboardView(root, {'nombre':'Tester'})
view.pack(fill='both', expand=True)
root.update_idletasks()
root.update()
# wait briefly to let drawings render
time.sleep(2)
root.destroy()
print('OK')
