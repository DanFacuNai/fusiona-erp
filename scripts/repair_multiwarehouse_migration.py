from pathlib import Path
import sys

PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(PROJECT_ROOT)
    )

from app.database import get_connection

def pause():

    try:
        input(
            "\nPresione ENTER para finalizar..."
        )
    except KeyboardInterrupt:
        pass


def get_main_warehouse(conn):

    return conn.execute(
        """
        SELECT
            id,
            codigo,
            nombre
        FROM depositos
        WHERE es_principal = 1
        LIMIT 1
        """
    ).fetchone()


def get_products_to_migrate(conn):

    return conn.execute(
        """
        SELECT
            p.id,
            p.codigo,
            p.nombre,
            p.stock
        FROM productos p
        WHERE p.stock > 0
        AND NOT EXISTS (
            SELECT 1
            FROM stock_deposito sd
            WHERE sd.producto_id = p.id
        )
        ORDER BY p.nombre
        """
    ).fetchall()


def get_raw_materials_to_migrate(conn):

    return conn.execute(
        """
        SELECT
            id,
            codigo,
            nombre,
            stock
        FROM materias_primas
        WHERE stock > 0
        AND NOT EXISTS (
            SELECT 1
            FROM stock_deposito sd
            WHERE sd.materia_prima_id = materias_primas.id
        )
        ORDER BY nombre
        """
    ).fetchall()


def get_finished_products_to_migrate(conn):

    return conn.execute(
        """
        SELECT
            id,
            codigo,
            nombre,
            stock
        FROM productos_terminados
        WHERE stock > 0
        AND producto_comercial_id IS NULL
        AND NOT EXISTS (
            SELECT 1
            FROM stock_deposito sd
            WHERE sd.producto_terminado_id =
                  productos_terminados.id
        )
        ORDER BY nombre
        """
    ).fetchall()


def preview(products, raws, finished):

    print("\n" + "=" * 60)
    print("MODO SIMULACION")
    print("=" * 60)

    print(
        f"\nProductos a migrar: "
        f"{len(products)}"
    )

    print(
        f"Materias primas a migrar: "
        f"{len(raws)}"
    )

    print(
        f"Productos terminados a migrar: "
        f"{len(finished)}"
    )

    print("\nPrimeros registros detectados:\n")

    for row in products[:10]:
        print(
            f"[PRODUCTO] "
            f"{row['id']} | "
            f"{row['nombre']} | "
            f"Stock={row['stock']}"
        )

    for row in raws[:10]:
        print(
            f"[MP] "
            f"{row['id']} | "
            f"{row['nombre']} | "
            f"Stock={row['stock']}"
        )

    for row in finished[:10]:
        print(
            f"[PT] "
            f"{row['id']} | "
            f"{row['nombre']} | "
            f"Stock={row['stock']}"
        )

    print("\nNo se realizaron cambios.")
    print("=" * 60)


def ask_confirmation():

    print(
        "\nATENCION:"
        "\nEsta operación copiará stock histórico"
        "\na stock_deposito únicamente"
        "\npara registros faltantes."
    )

    response = input(
        "\nEscriba MIGRAR para continuar: "
    ).strip()

    return response == "MIGRAR"


def migrate_products(
    conn,
    warehouse_id
):

    cur = conn.execute(
        """
        INSERT OR IGNORE INTO stock_deposito(
            deposito_id,
            producto_id,
            cantidad
        )
        SELECT
            ?,
            p.id,
            p.stock
        FROM productos p
        WHERE p.stock > 0
        AND NOT EXISTS(
            SELECT 1
            FROM stock_deposito sd
            WHERE sd.producto_id = p.id
        )
        """,
        (warehouse_id,)
    )

    return cur.rowcount


def migrate_raw_materials(
    conn,
    warehouse_id
):

    cur = conn.execute(
        """
        INSERT OR IGNORE INTO stock_deposito(
            deposito_id,
            materia_prima_id,
            cantidad
        )
        SELECT
            ?,
            m.id,
            m.stock
        FROM materias_primas m
        WHERE m.stock > 0
        AND NOT EXISTS(
            SELECT 1
            FROM stock_deposito sd
            WHERE sd.materia_prima_id = m.id
        )
        """,
        (warehouse_id,)
    )

    return cur.rowcount


def migrate_finished_products(
    conn,
    warehouse_id
):

    cur = conn.execute(
        """
        INSERT OR IGNORE INTO stock_deposito(
            deposito_id,
            producto_terminado_id,
            cantidad
        )
        SELECT
            ?,
            pt.id,
            pt.stock
        FROM productos_terminados pt
        WHERE pt.stock > 0
        AND pt.producto_comercial_id IS NULL
        AND NOT EXISTS(
            SELECT 1
            FROM stock_deposito sd
            WHERE sd.producto_terminado_id = pt.id
        )
        """,
        (warehouse_id,)
    )

    return cur.rowcount


def main():

    print(
        "\nFUSIONA ERP"
        "\nHOTFIX BETA-001"
        "\nReparacion Multi Deposito"
    )

    with get_connection() as conn:

        warehouse = get_main_warehouse(conn)

        if not warehouse:

            raise RuntimeError(
                "No existe deposito principal."
            )

        print(
            f"\nDeposito principal:"
            f" {warehouse['nombre']}"
        )

        products = get_products_to_migrate(conn)
        raws = get_raw_materials_to_migrate(conn)
        finished = get_finished_products_to_migrate(conn)

        print(
            "\nDEBUG MIGRACION"
        )

        print(
            "Productos pendientes:",
            len(products)
        )

        print(
            "Materias primas pendientes:",
            len(raws)
        )

        print(
            "Productos terminados pendientes:",
            len(finished)
        )

        input(
            "\nENTER para continuar..."
        )
        
        preview(
            products,
            raws,
            finished
        )

        total_pending = (
            len(products)
            + len(raws)
            + len(finished)
        )

        if total_pending == 0:

            print(
                "\nNo se detectaron elementos pendientes."
            )

            pause()
            
            return

        if not ask_confirmation():

            print(
                "\nOperacion cancelada."
            )

            pause()
            
            return

        migrated_products = migrate_products(
            conn,
            warehouse["id"]
        )

        migrated_raws = migrate_raw_materials(
            conn,
            warehouse["id"]
        )

        migrated_finished = (
            migrate_finished_products(
                conn,
                warehouse["id"]
            )
        )

        conn.commit()

        print("\n" + "=" * 60)
        print("MIGRACION COMPLETADA")
        print("=" * 60)

        print(
            f"Productos migrados: "
            f"{migrated_products}"
        )

        print(
            f"Materias primas migradas: "
            f"{migrated_raws}"
        )

        print(
            f"Productos terminados migrados: "
            f"{migrated_finished}"
        )

        print("\nProceso finalizado.")
        
        pause()


if __name__ == "__main__":
    main()