import sys, time
sys.path.insert(0, r'C:\Users\leandro.anaquin\Documents\VerduGest_v0.9.5 (1)\VerduGest_v0.9.5')
from app.views.dashboard import DashboardView, _ensure_matplotlib
import tkinter as tk
from pathlib import Path

# ensure matplotlib available
_ensure_matplotlib()

root = tk.Tk()
root.geometry('1000x700')
view = DashboardView(root, {'nombre':'Captura'})
view.pack(fill='both', expand=True)
root.update_idletasks(); root.update()
# allow time for figures to render and save
time.sleep(1)
root.destroy()

images_dir = Path('.') / 'data' / 'dashboard_images'
for name in ['ventas.png','cashflow.png','stock.png']:
    p = images_dir / name
    print(name, '->', p.exists())
