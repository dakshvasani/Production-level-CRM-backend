from django.urls import path
from .views import (
    RevenueReportView, SalesReportView, CustomersReportView,
    LeadSourceReportView, EmployeePerformanceReportView,
)

urlpatterns = [
    path("reports/revenue/", RevenueReportView.as_view(), name="report-revenue"),
    path("reports/sales/", SalesReportView.as_view(), name="report-sales"),
    path("reports/customers/", CustomersReportView.as_view(), name="report-customers"),
    path("reports/lead-source/", LeadSourceReportView.as_view(), name="report-lead-source"),
    path("reports/employee-performance/", EmployeePerformanceReportView.as_view(), name="report-employee-performance"),
]