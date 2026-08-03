from rest_framework.test import APITestCase
from rest_framework import status
from organizations.models import Organization
from accounts.models import User, Role
from .models import Customer


class CustomerTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="Test Org")
        self.admin = User.objects.create_user(
            username="admin1", email="admin1@test.com", password="pass1234",
            role=Role.ADMIN, organization=self.org,
        )
        self.sales = User.objects.create_user(
            username="sales1", email="sales1@test.com", password="pass1234",
            role=Role.SALES_EXECUTIVE, organization=self.org,
        )
        self.client.force_authenticate(user=self.admin)

    def test_create_customer(self):
        response = self.client.post("/api/customers/", {
            "company_name": "Acme Inc", "contact_person": "Jane Doe", "email": "jane@acme.com",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Customer.objects.count(), 1)

    def test_duplicate_email_rejected(self):
        Customer.objects.create(
            organization=self.org, company_name="Acme Inc",
            contact_person="Jane Doe", email="jane@acme.com", owner=self.admin,
        )
        response = self.client.post("/api/customers/", {
            "company_name": "Other Co", "contact_person": "John Smith", "email": "jane@acme.com",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sales_executive_sees_only_own_customers(self):
        Customer.objects.create(
            organization=self.org, company_name="Admin's Customer",
            contact_person="X", owner=self.admin,
        )
        Customer.objects.create(
            organization=self.org, company_name="Sales's Customer",
            contact_person="Y", owner=self.sales,
        )
        self.client.force_authenticate(user=self.sales)
        response = self.client.get("/api/customers/")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["company_name"], "Sales's Customer")

    def test_search_by_company_name(self):
        Customer.objects.create(
            organization=self.org, company_name="Searchable Corp",
            contact_person="Z", owner=self.admin,
        )
        response = self.client.get("/api/customers/?search=Searchable")
        self.assertEqual(response.data["count"], 1)