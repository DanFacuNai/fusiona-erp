from datetime import date, datetime, time, timedelta


class LicensingService:
    DEFAULT_PLAN = "GRATUITO"
    DEFAULT_VALIDITY_DAYS = 30
    PRE_WARNING_DAYS = 15

    CORE_CAPABILITIES = {
        "core",
        "seguridad",
        "auditoria",
        "backup_restore",
        "integridad_transaccional",
        "movimientos_internos",
    }

    PLAN_CAPABILITIES = {
        "GRATUITO": {
            "ventas",
            "caja",
            "catalogo",
            "stock_basico",
            "configuracion_basica",
            "unidades",
            "dispositivos",
            "clientes_basicos",
            "seguridad",
            "auditoria",
            "backup_restore",
            "integridad_transaccional",
        },
        "NEGOCIO": {
            "ventas",
            "caja",
            "catalogo",
            "stock_basico",
            "configuracion_basica",
            "reportes",
            "permisos_empleados",
            "multi_deposito",
            "clientes",
            "cuentas_corrientes",
            "proveedores",
            "compras",
            "historial_ventas",
            "dashboard",
            "tareas",
            "facturacion",
            "alertas_avanzadas",
            "datos_fiscales",
            "condiciones_avanzadas",
            "seguridad",
            "auditoria",
            "backup_restore",
            "integridad_transaccional",
        },
        "INTEGRAL": {
            "ventas",
            "caja",
            "catalogo",
            "stock_basico",
            "configuracion_basica",
            "reportes",
            "permisos_empleados",
            "multi_deposito",
            "clientes",
            "cuentas_corrientes",
            "proveedores",
            "compras",
            "historial_ventas",
            "dashboard",
            "tareas",
            "facturacion",
            "alertas_avanzadas",
            "datos_fiscales",
            "condiciones_avanzadas",
            "materias_primas",
            "compras_mp",
            "productos_terminados",
            "bom",
            "produccion",
            "lotes",
            "trazabilidad",
            "calidad",
            "seguridad",
            "auditoria",
            "backup_restore",
            "integridad_transaccional",
        },
    }

    @staticmethod
    def normalize_plan(plan):
        if not plan:
            return LicensingService.DEFAULT_PLAN

        normalized = str(plan).strip().upper()
        if normalized in LicensingService.PLAN_CAPABILITIES:
            return normalized

        return LicensingService.DEFAULT_PLAN

    @staticmethod
    def get_capabilities(plan):
        normalized = LicensingService.normalize_plan(plan)
        base = set(LicensingService.CORE_CAPABILITIES)
        base.update(LicensingService.PLAN_CAPABILITIES.get(normalized, set()))
        return sorted(base)

    @staticmethod
    def has_capability(plan, capability):
        normalized_capability = str(capability).strip().lower()
        if not normalized_capability:
            return False

        capabilities = set(LicensingService.get_capabilities(plan))
        return normalized_capability in capabilities

    @staticmethod
    def get_minimum_plan_for_capability(capability):
        normalized_capability = str(capability).strip().lower()
        for plan in ("GRATUITO", "NEGOCIO", "INTEGRAL"):
            if normalized_capability in LicensingService.PLAN_CAPABILITIES[plan]:
                return plan
        if normalized_capability in LicensingService.CORE_CAPABILITIES:
            return "GRATUITO"
        return None

    @staticmethod
    def get_upgrade_message(user, capability):
        current_plan = LicensingService.resolve_user_plan(user)
        current_status = LicensingService.resolve_user_status(user)
        if current_status == "VENCIDA":
            return (
                f"Tu licencia {current_plan} está vencida. "
                "Contacta a Administración FUSIONA para renovarla."
            )
        if current_status in {"SUSPENDIDA", "TRANSFERIDA", "INVALIDA"}:
            return (
                f"Tu licencia {current_plan} está {current_status.lower()}. "
                "Contacta a Administración FUSIONA."
            )

        required_plan = LicensingService.get_minimum_plan_for_capability(
            capability
        )
        if required_plan is None:
            return "Esta funcionalidad no está disponible para la cuenta actual."
        return (
            f"Este módulo no está incluido en tu plan {current_plan}. "
            f"Está disponible en {required_plan}. "
            "Contacta a Administración FUSIONA para adquirirlo."
        )

    @staticmethod
    def get_plan_matrix():
        return {
            plan: sorted(capabilities)
            for plan, capabilities in LicensingService.PLAN_CAPABILITIES.items()
        }

    @staticmethod
    def get_default_plan_for_user(user):
        if not user:
            return LicensingService.DEFAULT_PLAN

        plan = user.get("plan")
        return LicensingService.normalize_plan(plan)

    @staticmethod
    def resolve_user_plan(user):
        if not user:
            return LicensingService.DEFAULT_PLAN

        lic = user.get("licencia") or {}
        if lic.get("plan"):
            return LicensingService.normalize_plan(lic.get("plan"))

        return LicensingService.get_default_plan_for_user(user)

    @staticmethod
    def resolve_user_status(user):
        if not user:
            return "ACTIVA"

        lic = user.get("licencia") or {}
        if lic.get("estado"):
            return str(lic.get("estado")).upper()

        return "ACTIVA"

    @staticmethod
    def get_access_summary(user):
        if not user:
            return {
                "plan": LicensingService.DEFAULT_PLAN,
                "estado": "ACTIVA",
                "base_mode": True,
                "premium_blocked": False,
                "available_capabilities": LicensingService.get_capabilities(LicensingService.DEFAULT_PLAN),
            }

        plan = LicensingService.resolve_user_plan(user)
        status = LicensingService.resolve_user_status(user)
        base_capabilities = LicensingService.get_capabilities(LicensingService.DEFAULT_PLAN)
        premium_blocked = status in {
            "VENCIDA",
            "SUSPENDIDA",
            "TRANSFERIDA",
            "INVALIDA",
        }
        available = base_capabilities if premium_blocked else LicensingService.get_capabilities(plan)

        return {
            "plan": plan,
            "estado": status,
            "base_mode": premium_blocked,
            "premium_blocked": premium_blocked,
            "available_capabilities": available,
            "warning_days": LicensingService.PRE_WARNING_DAYS,
        }

    @staticmethod
    def user_has_capability(user, capability):
        if not user:
            return False

        normalized_capability = str(capability).strip().lower()
        if not normalized_capability:
            return False

        status = LicensingService.resolve_user_status(user)
        if status in {
            "VENCIDA",
            "SUSPENDIDA",
            "TRANSFERIDA",
            "INVALIDA",
        }:
            base_capabilities = set(LicensingService.get_capabilities(LicensingService.DEFAULT_PLAN))
            return normalized_capability in base_capabilities

        plan = LicensingService.resolve_user_plan(user)
        return LicensingService.has_capability(plan, normalized_capability)

    @staticmethod
    def get_default_validity_date(days=None):
        days = days or LicensingService.DEFAULT_VALIDITY_DAYS
        return (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def validate_plan(plan):
        normalized = LicensingService.normalize_plan(plan)
        if normalized not in LicensingService.PLAN_CAPABILITIES:
            raise ValueError(f"Plan no soportado: {plan}")
        return normalized

    @staticmethod
    def validate_status(estado):
        normalized = (estado or "ACTIVA").strip().upper()
        if normalized not in {"ACTIVA", "PREAVISO", "VENCIDA"}:
            raise ValueError(f"Estado de licencia no soportado: {estado}")
        return normalized

    @staticmethod
    @staticmethod
    def get_license_status(vigencia_hasta):
        if not vigencia_hasta:
            return "VENCIDA"

        try:
            expiry = LicensingService._parse_vigencia(vigencia_hasta)
        except (TypeError, ValueError) as exc:
            raise ValueError("La fecha de vencimiento de licencia no es válida.") from exc

        now = datetime.now()
        if expiry <= now:
            return "VENCIDA"

        warning = expiry - timedelta(days=LicensingService.PRE_WARNING_DAYS)
        if now >= warning:
            return "PREAVISO"

        return "ACTIVA"

    @staticmethod
    def _parse_vigencia(vigencia_hasta):
        if len(vigencia_hasta) == 10:
            expiry_date = date.fromisoformat(vigencia_hasta)
            return datetime.combine(expiry_date, time.max)
        return datetime.fromisoformat(vigencia_hasta)

    @staticmethod
    def build_license_snapshot(plan, vigencia_hasta=None, estado=None):
        normalized_plan = LicensingService.normalize_plan(plan)
        if normalized_plan == "GRATUITO":
            return {
                "plan": normalized_plan,
                "vigencia_hasta": None,
                "estado": "ACTIVA",
                "dias_restantes": None,
                "preaviso_dias": LicensingService.PRE_WARNING_DAYS,
                "capabilities": LicensingService.get_capabilities(normalized_plan),
            }

        if not vigencia_hasta:
            return {
                "plan": "GRATUITO",
                "vigencia_hasta": None,
                "estado": "VENCIDA",
                "dias_restantes": 0,
                "preaviso_dias": LicensingService.PRE_WARNING_DAYS,
                "capabilities": LicensingService.get_capabilities("GRATUITO"),
            }
        else:
            computed_vigencia = vigencia_hasta
            try:
                expiry = LicensingService._parse_vigencia(computed_vigencia)
            except (TypeError, ValueError):
                return {
                    "plan": "GRATUITO",
                    "vigencia_hasta": computed_vigencia,
                    "estado": "VENCIDA",
                    "dias_restantes": 0,
                    "error": "La fecha de vencimiento almacenada no es válida.",
                    "preaviso_dias": LicensingService.PRE_WARNING_DAYS,
                    "capabilities": LicensingService.get_capabilities("GRATUITO"),
                }

            days_remaining = max((expiry - datetime.now()).days, 0)
            if estado in {"SUSPENDIDA", "TRANSFERIDA", "INVALIDA"}:
                status = estado
            else:
                status = LicensingService.get_license_status(computed_vigencia)
        return {
            "plan": normalized_plan,
            "vigencia_hasta": computed_vigencia,
            "estado": status,
            "dias_restantes": days_remaining,
            "preaviso_dias": LicensingService.PRE_WARNING_DAYS,
            "capabilities": LicensingService.get_capabilities(normalized_plan),
        }
