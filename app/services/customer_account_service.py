from app.repositories.customer_account_repository import (
    CustomerAccountRepository
)

from app.services.audit_service import AuditService
from app.utils.formatters import format_money


class CustomerAccountService:

    @staticmethod
    def parse_combined_payment_breakdown(breakdown, total_amount):
        if not breakdown:
            raise ValueError("Debe indicar al menos un medio para el pago combinado.")

        normalized = []
        total = 0.0

        for item in breakdown:
            if not item:
                continue

            medium = str(item.get("medio") or "").strip()
            if not medium:
                raise ValueError("Falta el medio de pago en una línea combinada.")

            try:
                importe = float(str(item.get("importe", "")).replace(",", "."))
            except Exception as exc:
                raise ValueError(f"Importe inválido para {medium}.") from exc

            if importe <= 0:
                raise ValueError(f"El importe de {medium} debe ser mayor a cero.")

            normalized.append({
                "medio": "Tarjeta" if medium == "Tarjetas" else medium,
                "importe": importe
            })
            total += importe

        if round(total, 2) != round(float(total_amount), 2):
            raise ValueError(
                "La suma de los medios combinados no coincide con el total del cobro."
            )

        return normalized

    @staticmethod
    def can_manage_accounts(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        permissions = user.get(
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
                "puede_administrar_cuentas_corrientes",
                0
            )

        )

    @staticmethod
    def create_account(
        user,
        cliente_id,
        venta_id,
        total_venta,
        importe_pagado
    ):
        if not CustomerAccountService.can_manage_accounts(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar cuentas corrientes."
            )

        saldo = total_venta - importe_pagado

        if saldo <= 0:
            return None

        account_id = (
            CustomerAccountRepository.create(
                cliente_id,
                venta_id,
                total_venta,
                importe_pagado,
                saldo
            )
        )

        AuditService.log(
            user,
            "CUENTA_CORRIENTE_CREADA",
            "Cuentas Corrientes",
            f"Cuenta {account_id} | Saldo {format_money(saldo)}"
        )

        return account_id

    @staticmethod
    def get_open_accounts():
        return (
            CustomerAccountRepository
            .get_open_accounts()
        )

    @staticmethod
    def get_by_id(account_id):

        return (
            CustomerAccountRepository
            .get_by_id(account_id)
        )

    @staticmethod
    def get_movements(account_id):

        return (
            CustomerAccountRepository
            .get_movements(account_id)
        )

    @staticmethod
    def register_payment(
        user,
        account_id,
        amount,
        medium,
        observation="",
        breakdown=None
    ):
        if not CustomerAccountService.can_manage_accounts(
            user
        ):
            raise PermissionError(
                "No posee permisos para registrar cobros."
            )

        if medium == "Combinado":
            parts = CustomerAccountService.parse_combined_payment_breakdown(
                breakdown or [],
                amount
            )
            for part in parts:
                CustomerAccountRepository.add_payment(
                    account_id,
                    part["importe"],
                    part["medio"],
                    user["usuario"],
                    f"{observation or 'Cobro combinado'} | {part['medio']}"
                )
        else:
            CustomerAccountRepository.add_payment(
                account_id,
                amount,
                medium,
                user["usuario"],
                observation
            )
            parts = [{"medio": medium, "importe": amount}]

        account = (
            CustomerAccountRepository
            .get_by_id(account_id)
        )

        details = ", ".join(
            f"{part['medio']} {format_money(part['importe'])}"
            for part in parts
        )

        AuditService.log(
            user,
            "PAGO_CUENTA_CORRIENTE",
            "Cuentas Corrientes",
            (
                f"Cuenta {account_id}"
                f" | Pago {format_money(amount)}"
                f" | Detalle: {details}"
                f" | Saldo {format_money(account['saldo_pendiente'])}"
            )
        )

        return account