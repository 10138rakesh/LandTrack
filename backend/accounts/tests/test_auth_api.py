from accounts.roles import get_role
from accounts.testutils import PASSWORD, BaseTestCase
from rest_framework.test import APIClient


class JwtAuthTests(BaseTestCase):
    def test_obtain_refresh_and_me(self):
        client = APIClient()
        res = client.post("/api/auth/token/", {"username": "officer_n", "password": PASSWORD})
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        refreshed = client.post("/api/auth/token/refresh/", {"refresh": res.data["refresh"]})
        self.assertEqual(refreshed.status_code, 200)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        me = client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["role"], "District Officer")
        self.assertEqual(me.data["district"]["code"], "NORTH")

    def test_bad_credentials_are_401_with_error_envelope(self):
        res = APIClient().post("/api/auth/token/", {"username": "officer_n", "password": "wrong"})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.json()["error"]["code"], "authentication_failed")

    def test_protected_endpoint_requires_token(self):
        res = APIClient().get("/api/parcels/")
        self.assertEqual(res.status_code, 401)
        self.assertIn("error", res.json())

    def test_register_creates_citizen(self):
        res = APIClient().post("/api/auth/register/", {
            "username": "newbie", "password": "Another-Str0ng-1", "email": "n@example.test", "first_name": "New"})
        self.assertEqual(res.status_code, 201)
        from django.contrib.auth import get_user_model
        self.assertEqual(get_role(get_user_model().objects.get(username="newbie")), "Citizen")

    def test_register_rejects_weak_password(self):
        res = APIClient().post("/api/auth/register/", {
            "username": "weak", "password": "123", "email": "w@example.test", "first_name": "W"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("password", res.json()["error"]["details"])

    def test_unknown_api_path_is_json_404(self):
        res = self.client.get("/api/nope/")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json()["error"]["code"], "not_found")
