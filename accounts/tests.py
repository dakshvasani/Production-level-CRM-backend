from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from organizations.models import Organization
from .models import User, Role


class AuthTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="Test Org")
        self.user = User.objects.create_user(
            username="admin1", email="admin1@test.com", password="StrongPass123!",
            role=Role.ADMIN, organization=self.org,
        )

    def test_login_success(self):
        response = self.client.post(reverse("login"), {
            "username": "admin1", "password": "StrongPass123!",
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_invalid_credentials(self):
        response = self.client.post(reverse("login"), {
            "username": "admin1", "password": "wrong",
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_requires_auth(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "admin1")

    def test_change_password(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("change_password"), {
            "old_password": "StrongPass123!", "new_password": "NewStrongPass456!",
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass456!"))