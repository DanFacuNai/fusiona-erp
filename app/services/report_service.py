from app.repositories.report_repository import ReportRepository


class ReportService:

    @staticmethod
    def get_dashboard_summary(start_date=None, end_date=None):
        return ReportRepository.get_dashboard_summary(
            start_date=start_date,
            end_date=end_date,
        )

    @staticmethod
    def get_sales_report(start_date=None, end_date=None, forma_pago=None):
        return ReportRepository.get_sales_report(
            start_date=start_date,
            end_date=end_date,
            forma_pago=forma_pago,
        )

    @staticmethod
    def get_sales_report_summary(start_date=None, end_date=None, forma_pago=None):
        return ReportRepository.get_sales_report_summary(
            start_date=start_date,
            end_date=end_date,
            forma_pago=forma_pago,
        )

    @staticmethod
    def get_inventory_report(estado=None):
        return ReportRepository.get_inventory_report(estado=estado)

    @staticmethod
    def get_inventory_report_summary(estado=None):
        return ReportRepository.get_inventory_report_summary(estado=estado)

    @staticmethod
    def get_purchase_report(start_date=None, end_date=None, estado=None):
        return ReportRepository.get_purchase_report(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )

    @staticmethod
    def get_purchase_report_summary(start_date=None, end_date=None, estado=None):
        return ReportRepository.get_purchase_report_summary(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )

    @staticmethod
    def get_production_report(start_date=None, end_date=None, estado=None):
        return ReportRepository.get_production_report(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )

    @staticmethod
    def get_production_report_summary(start_date=None, end_date=None, estado=None):
        return ReportRepository.get_production_report_summary(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )

    @staticmethod
    def get_quality_report(start_date=None, end_date=None, estado=None):
        return ReportRepository.get_quality_report(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )

    @staticmethod
    def get_quality_report_summary(start_date=None, end_date=None, estado=None):
        return ReportRepository.get_quality_report_summary(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )

    @staticmethod
    def get_traceability_report(start_date=None, end_date=None, producto=None):
        return ReportRepository.get_traceability_report(
            start_date=start_date,
            end_date=end_date,
            producto=producto,
        )

    @staticmethod
    def get_traceability_report_summary(start_date=None, end_date=None, producto=None):
        return ReportRepository.get_traceability_report_summary(
            start_date=start_date,
            end_date=end_date,
            producto=producto,
        )

    @staticmethod
    def build_export_filename():
        return ReportRepository.build_export_filename()

    @staticmethod
    def export_dashboard_excel(file_path=None):
        return ReportRepository.export_dashboard_excel(file_path)
