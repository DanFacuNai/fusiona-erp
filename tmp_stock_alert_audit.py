from app.database import get_connection

with get_connection() as conn:
    rows = conn.execute(
        "SELECT a.id,a.producto_id,a.tipo,a.nivel_activador,a.existencia_actual,a.estado,a.usuario_id,a.detalle,a.fecha_hora,p.nombre AS producto_nombre,p.stock,p.stock_minimo,sc.stock_critico FROM stock_alerts a LEFT JOIN productos p ON p.id=a.producto_id LEFT JOIN stock_config sc ON sc.producto_id=p.id WHERE a.estado='ACTIVA' ORDER BY a.fecha_hora"
    ).fetchall()
    print('ACTIVE', len(rows))
    for r in rows:
        print(dict(r))
    total = conn.execute('SELECT COUNT(*) c FROM stock_alerts').fetchone()[0]
    print('TOTAL', total)
