from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.models import Role
from customers.models import Customer
from leads.models import Lead
from deals.models import Deal, Stage


def scope_owner_field(queryset, user, field="owner"):
    """Shared role-based scoping, mirroring the pattern used across other apps."""
    if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
        return queryset
    if user.role == Role.MANAGER:
        return queryset.filter(**{f"{field}__manager": user}) | queryset.filter(**{field: user})
    return queryset.filter(**{field: user})


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        org = user.organization
        today = timezone.localdate()
        month_start = today.replace(day=1)
        six_months_ago = (month_start - timedelta(days=180)).replace(day=1)

        deals = scope_owner_field(Deal.objects.filter(organization=org), user)
        leads = scope_owner_field(Lead.objects.filter(organization=org), user)
        customers = scope_owner_field(Customer.objects.filter(organization=org), user)

        won_deals = deals.filter(stage__is_won=True)
        lost_deals = deals.filter(stage__is_lost=True)

        # ---- KPI cards ----
        cards = {
            "revenue": won_deals.aggregate(total=Sum("value"))["total"] or 0,
            "deals": deals.count(),
            "leads": leads.count(),
            "conversion_rate": round(
                (won_deals.count() / deals.count() * 100) if deals.count() else 0, 1
            ),
            "lost_deals": lost_deals.count(),
            "new_customers": customers.filter(created_at__date__gte=month_start).count(),
        }

        # ---- Sales funnel (deal count + value per stage) ----
        funnel = list(
            deals.values("stage__id", "stage__name", "stage__order")
            .annotate(count=Count("id"), total_value=Sum("value"))
            .order_by("stage__order")
        )

        # ---- Monthly revenue (won deals, last 6 months) ----
        monthly_revenue = list(
            won_deals.filter(updated_at__date__gte=six_months_ago)
            .annotate(month=TruncMonth("updated_at"))
            .values("month")
            .annotate(total=Sum("value"))
            .order_by("month")
        )
        monthly_revenue = [
            {"month": row["month"].strftime("%b %Y"), "total": row["total"] or 0}
            for row in monthly_revenue
        ]

        # ---- Lead sources ----
        lead_sources = list(
            leads.values("source__name")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        lead_sources = [
            {"source": row["source__name"] or "Unknown", "count": row["count"]}
            for row in lead_sources
        ]

        # ---- Team performance (won value per owner) ----
        team_performance = list(
            won_deals.values("owner__id", "owner__first_name", "owner__last_name")
            .annotate(total=Sum("value"), deal_count=Count("id"))
            .order_by("-total")
        )
        team_performance = [
            {
                "owner": f"{row['owner__first_name']} {row['owner__last_name']}".strip() or "Unassigned",
                "total": row["total"] or 0,
                "deal_count": row["deal_count"],
            }
            for row in team_performance
        ]

        # ---- Win ratio ----
        win_ratio = {
            "won": won_deals.count(),
            "lost": lost_deals.count(),
        }

        return Response({
            "cards": cards,
            "funnel": funnel,
            "monthly_revenue": monthly_revenue,
            "lead_sources": lead_sources,
            "team_performance": team_performance,
            "win_ratio": win_ratio,
        })