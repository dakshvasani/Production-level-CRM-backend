from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from accounts.models import Role, User
from customers.models import Customer
from leads.models import Lead
from deals.models import Deal
from dashboard.views import scope_owner_field

from .utils import export_response


class BaseReportView(APIView):
    permission_classes = [IsAuthenticated]
    report_headers = []
    filename = "report"

    def get_rows(self, request):
        raise NotImplementedError

    def get(self, request):
        print("REPORT GET HIT:", request.path, request.query_params)

        export_format = request.query_params.get(
            "export_format",
            "csv",
        )

        rows = self.get_rows(request)

        print("REPORT HEADERS:", self.report_headers)
        print("ROWS:", rows)
        print("FORMAT:", export_format)
        print("FILENAME:", self.filename)

        return export_response(
            self.report_headers,
            rows,
            export_format,
            self.filename,
        )

class RevenueReportView(BaseReportView):
    report_headers = ["Month", "Revenue"]
    filename = "revenue_report"

    def get_rows(self, request):
        deals = scope_owner_field(
            Deal.objects.filter(
                organization=request.user.organization,
                stage__is_won=True,
            ),
            request.user,
        )

        monthly = (
            deals
            .annotate(month=TruncMonth("updated_at"))
            .values("month")
            .annotate(total=Sum("value"))
            .order_by("month")
        )

        return [
            [
                row["month"].strftime("%b %Y"),
                row["total"] or 0,
            ]
            for row in monthly
        ]
    

class SalesReportView(BaseReportView):
    report_headers  = [
        "Deal Title",
        "Customer",
        "Stage",
        "Value",
        "Probability",
        "Expected Closing",
        "Owner",
    ]
    filename = "sales_report"

    def get_rows(self, request):
        deals = scope_owner_field(
            Deal.objects
            .select_related("customer", "stage", "owner")
            .filter(organization=request.user.organization),
            request.user,
        )

        return [
            [
                d.title,
                d.customer.company_name if d.customer else "",
                d.stage.name if d.stage else "",
                d.value,
                f"{d.probability}%",
                d.expected_closing or "",
                d.owner.get_full_name() if d.owner else "",
            ]
            for d in deals
        ]



class CustomersReportView(BaseReportView):
    report_headers  = [
        "Company",
        "Contact",
        "Email",
        "Phone",
        "Industry",
        "Owner",
        "Created At",
    ]
    filename = "customers_report"

    def get_rows(self, request):
        customers = scope_owner_field(
            Customer.objects
            .select_related("owner")
            .filter(organization=request.user.organization),
            request.user,
        )

        return [
            [
                c.company_name,
                c.contact_person,
                c.email,
                c.phone,
                c.industry,
                c.owner.get_full_name() if c.owner else "",
                c.created_at.strftime("%Y-%m-%d"),
            ]
            for c in customers
        ]


class LeadSourceReportView(BaseReportView):
    report_headers  = [
        "Source",
        "Lead Count",
        "Converted Count",
    ]
    filename = "lead_source_report"

    def get_rows(self, request):
        leads = scope_owner_field(
            Lead.objects.filter(
                organization=request.user.organization
            ),
            request.user,
        )

        grouped = (
            leads
            .values("source__name")
            .annotate(
                count=Count("id"),
                converted=Count(
                    "id",
                    filter=Q(status="CONVERTED"),
                ),
            )
            .order_by("-count")
        )

        return [
            [
                row["source__name"] or "Unknown",
                row["count"],
                row["converted"],
            ]
            for row in grouped
        ]



class EmployeePerformanceReportView(BaseReportView):
    report_headers  = [
        "Employee",
        "Deals Won",
        "Revenue Won",
        "Leads Owned",
        "Customers Owned",
    ]
    filename = "employee_performance_report"

    def get_rows(self, request):
        org = request.user.organization

        employees = User.objects.filter(
            organization=org
        )

        if request.user.role == Role.MANAGER:
            employees = employees.filter(
                manager=request.user
            )

        elif request.user.role not in (
            Role.SUPER_ADMIN,
            Role.ADMIN,
        ):
            employees = employees.filter(
                id=request.user.id
            )

        rows = []

        for emp in employees:
            won = Deal.objects.filter(
                organization=org,
                owner=emp,
                stage__is_won=True,
            )

            rows.append(
                [
                    emp.get_full_name() or emp.username,
                    won.count(),
                    won.aggregate(
                        total=Sum("value")
                    )["total"] or 0,
                    Lead.objects.filter(
                        organization=org,
                        owner=emp,
                    ).count(),
                    Customer.objects.filter(
                        organization=org,
                        owner=emp,
                    ).count(),
                ]
            )

        return rows
    
