from rest_framework.test import APITestCase
from rest_framework import status
from organizations.models import Organization
from accounts.models import User, Role
from deals.models import Deal, Stage


class DealPipelineTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="Test Org")  # signal seeds default stages
        self.admin = User.objects.create_user(
            username="admin1", email="admin1@test.com", password="pass1234",
            role=Role.ADMIN, organization=self.org,
        )
        self.client.force_authenticate(user=self.admin)
        self.new_lead_stage = Stage.objects.get(organization=self.org, name="New Lead")
        self.won_stage = Stage.objects.get(organization=self.org, name="Won")

    def test_default_stages_created(self):
        self.assertEqual(Stage.objects.filter(organization=self.org).count(), 6)

    def test_move_deal_to_won_sets_probability_100(self):
        deal = Deal.objects.create(
            organization=self.org, title="Big Deal", stage=self.new_lead_stage,
            value=5000, owner=self.admin,
        )
        response = self.client.patch(f"/api/deals/{deal.id}/move_stage/", {"stage": self.won_stage.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        deal.refresh_from_db()
        self.assertEqual(deal.stage, self.won_stage)
        self.assertEqual(deal.probability, 100)

    def test_pipeline_summary(self):
        Deal.objects.create(organization=self.org, title="D1", stage=self.new_lead_stage, value=1000, owner=self.admin)
        Deal.objects.create(organization=self.org, title="D2", stage=self.new_lead_stage, value=2000, owner=self.admin)
        response = self.client.get("/api/deals/pipeline_summary/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        new_lead_row = next(r for r in response.data if r["stage__name"] == "New Lead")
        self.assertEqual(new_lead_row["count"], 2)
        self.assertEqual(float(new_lead_row["total_value"]), 3000)