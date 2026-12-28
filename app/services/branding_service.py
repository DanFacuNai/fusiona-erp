from app.services.config_service import ConfigService


class BrandingService:

    @staticmethod
    def get_app_name():
        return ConfigService.get(
            "app_name",
            "FUSIONA"
        )

    @staticmethod
    def get_app_version():
        return ConfigService.get(
            "app_version",
            "1.1.0-beta.1"
        )

    @staticmethod
    def get_app_build():
        return ConfigService.get(
            "app_build",
            "1100"
        )

    @staticmethod
    def get_full_name():
        return (
            f"{BrandingService.get_app_name()} ERP"
        )

    @staticmethod
    def get_version_string():
        return (
            f"v{BrandingService.get_app_version()}"
        )

    @staticmethod
    def get_full_branding():
        return (
            f"{BrandingService.get_app_name()} ERP\n"
            f"v{BrandingService.get_app_version()}\n"
            f"Build {BrandingService.get_app_build()}"
        )