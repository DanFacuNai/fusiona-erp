def format_money(value) -> str:
    if value is None:
        value = 0

    whole, decimals = f"{float(value):,.2f}".split(".")
    return f"$ {whole.replace(',', '.')},{decimals}"


def format_qty(value) -> str:
    """
    Formatea cantidades eliminando ceros innecesarios.

    Ejemplos:
        1.000 -> "1"
        1.800 -> "1.8"
        0.100 -> "0.1"
        48.000 -> "48"
    """

    if value is None:
        return "0"

    try:
        value = float(value)

        if value.is_integer():
            return str(int(value))

        return (
            f"{value:.6f}"
            .rstrip("0")
            .rstrip(".")
        )

    except (ValueError, TypeError):
        return str(value)