from app.application import FusionaApp

try:
    app = FusionaApp()
    print('App initialized successfully')
    print('views:', sorted(app.views.keys()))
    print('current view:', app.active_view_name)
    if 'stock' in app.views:
        app.show_view('stock')
        print('show_view stock success')
    app.destroy()
except Exception as e:
    import traceback
    traceback.print_exc()
    raise
