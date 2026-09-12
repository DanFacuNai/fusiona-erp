from app.repositories.dashboard_repository import (
    DashboardRepository
)


class DashboardService:

    @staticmethod
    def get_summary():
        return DashboardRepository.get_summary()

    @staticmethod
    def get_sales_aggregation(period):
        return DashboardRepository.get_sales_aggregation(
            period
        )

    @staticmethod
    def get_cashflow_recent():
        return DashboardRepository.get_cashflow_recent()

    @staticmethod
    def get_stock_monetized():
        return DashboardRepository.get_stock_monetized()