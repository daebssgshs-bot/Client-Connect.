from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from core import api, webpages
b = "api/businesses/<int:bid>/"
urlpatterns = [
    path("", webpages.page, {"name": "index.html"}),
    path("app.js", webpages.page, {"name": "app.js"}),
    path("styles.css", webpages.page, {"name": "styles.css"}),
    path("health/", api.health),
    path("api/me", api.me),
    path("api/register", api.register), path("api/login", obtain_auth_token),
    path("api/businesses", api.businesses), path(b + "catalogue", api.catalogue),
    path(b + "book", api.client_book), path(b + "services", api.services),
    path(b + "clients", api.clients), path(b + "staff", api.staff),
    path(b + "appointments", api.appointments),
    path("api/appointments/<int:pk>/status", api.set_status),
    path("api/my-appointments", api.mine),
]
