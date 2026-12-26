from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from .models import *

class CoreTests(APITestCase):
    def setUp(self):
        self.a, self.ua = self.shop("a")
        self.b, self.ub = self.shop("b")
        self.svc = Service.objects.create(business=self.a, name="Cut", price="50.00", minutes=60)
        self.staff = Membership.objects.get(business=self.a)
        self.client_user = User.objects.create_user("ama")
        self.data = {"service": self.svc.id, "staff": self.staff.id,
                     "start": (timezone.now() + timedelta(days=1)).isoformat()}

    def shop(self, n):
        b, u = Business.objects.create(name=n, category="salon"), User.objects.create_user(n)
        Membership.objects.create(business=b, user=u, role="owner")
        return b, u

    def post(self, user, url, data):
        self.client.force_authenticate(user)
        return self.client.post(url, data, format="json")

    def test_health_endpoint_checks_database(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"status": "ok"})

    def book(self):
        return self.post(self.client_user, f"/api/businesses/{self.a.id}/book", self.data)

    def test_double_booking_rejected(self):
        self.assertEqual(self.book().status_code, 201)
        self.assertEqual(self.book().status_code, 400)

    def test_other_business_is_blocked(self):
        appt = self.book().data["id"]
        self.client.force_authenticate(self.ub)
        for name in ["services", "clients", "appointments"]:
            self.assertEqual(self.client.get(f"/api/businesses/{self.a.id}/{name}").status_code, 404)
        r = self.post(self.ub, f"/api/appointments/{appt}/status", {"status": "confirmed"})
        self.assertEqual(r.status_code, 404)

    def test_cannot_link_other_business_records(self):
        r = self.post(self.ub, f"/api/businesses/{self.b.id}/book", self.data)
        self.assertEqual(r.status_code, 404)

    def test_client_cannot_confirm_but_owner_can(self):
        url = f"/api/appointments/{self.book().data['id']}/status"
        self.assertEqual(self.post(self.client_user, url, {"status": "confirmed"}).status_code, 403)
        self.assertEqual(self.post(self.ua, url, {"status": "confirmed"}).status_code, 200)

    def test_web_app_is_served(self):
        for path, kind in [("/", "text/html"), ("/app.js", "text/javascript"), ("/styles.css", "text/css")]:
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200)
            self.assertIn(kind, r["Content-Type"])

    def test_me_and_appointment_names(self):
        self.book()
        self.client.force_authenticate(self.ua)
        self.assertEqual(self.client.get("/api/me").data["memberships"][0]["role"], "owner")
        row = self.client.get(f"/api/businesses/{self.a.id}/appointments").data[0]
        self.assertEqual((row["client_name"], row["service_name"], row["staff_name"]), ("ama", "Cut", "a"))
