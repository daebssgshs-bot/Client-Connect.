from datetime import timedelta
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import connection, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers as s
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import *

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    connection.ensure_connection()
    return Response({"status": "ok"})

class Register(s.Serializer):
    username = s.CharField(max_length=150)
    password = s.CharField(validators=[validate_password])
    business_name = s.CharField(required=False, max_length=120)
    category = s.CharField(required=False, max_length=60)

def model_serializer(model_, fields_):
    class S(s.ModelSerializer):
        class Meta:
            model, fields = model_, ["id", *fields_]
    return S

ServiceS = model_serializer(Service, ["name", "price", "minutes", "active"])
ClientS = model_serializer(Client, ["name", "phone", "notes"])

class AppointmentS(s.ModelSerializer):
    business_name = s.CharField(source="business.name", read_only=True)
    client_name = s.CharField(source="client.name", read_only=True)
    service_name = s.CharField(source="service.name", read_only=True)
    staff_name = s.CharField(source="staff.user.username", read_only=True)

    class Meta:
        model = Appointment
        fields = ["id", "business", "client", "service", "staff", "start", "end", "price", "status",
                  "business_name", "client_name", "service_name", "staff_name"]

RELATED = ["business", "client", "service", "staff__user"]

class Booking(s.Serializer):
    service = s.IntegerField()
    staff = s.IntegerField()
    start = s.DateTimeField()
    client = s.IntegerField(required=False)

def member(request, bid, owner=False):
    """The only route to a workspace. Non-members get 404."""
    ms = get_object_or_404(Membership, business_id=bid, user=request.user)
    if owner and ms.role != "owner":
        raise PermissionDenied()
    return ms

def valid(serializer, data):
    x = serializer(data=data)
    x.is_valid(raise_exception=True)
    return x

@api_view(["POST"])
@permission_classes([AllowAny])
@transaction.atomic
def register(request):
    d = valid(Register, request.data).validated_data
    if User.objects.filter(username=d["username"]).exists():
        raise ValidationError("Username taken.")
    user = User.objects.create_user(d["username"], password=d["password"])
    business = None
    if d.get("business_name"):
        business = Business.objects.create(name=d["business_name"], category=d.get("category", ""))
        Membership.objects.create(business=business, user=user, role="owner")
    return Response({"user": user.id, "business": business and business.id}, 201)

def records(request, bid, model, serializer, owner_writes):
    member(request, bid, owner=owner_writes and request.method == "POST")
    if request.method == "POST":
        x = valid(serializer, request.data)
        x.save(business_id=bid)
        return Response(x.data, 201)
    return Response(serializer(model.objects.filter(business_id=bid).order_by("id"), many=True).data)

@api_view(["GET", "POST"])
def services(request, bid):
    return records(request, bid, Service, ServiceS, True)

@api_view(["GET", "POST"])
def clients(request, bid):
    return records(request, bid, Client, ClientS, False)

@api_view(["POST"])
def staff(request, bid):
    member(request, bid, owner=True)
    user = get_object_or_404(User, username=request.data.get("username"))
    ms, _ = Membership.objects.get_or_create(business_id=bid, user=user, defaults={"role": "staff"})
    return Response({"staff": ms.id}, 201)

@api_view(["GET"])
def me(request):
    ms = Membership.objects.filter(user=request.user).select_related("business").order_by("id")
    return Response({"username": request.user.username, "memberships": [
        {"business": m.business_id, "name": m.business.name, "role": m.role} for m in ms]})

@api_view(["GET"])
def businesses(request):
    return Response(list(Business.objects.values("id", "name", "category")))

@api_view(["GET"])
def catalogue(request, bid):
    b = get_object_or_404(Business, pk=bid)
    return Response({
        "services": list(b.service_set.filter(active=True).values("id", "name", "price", "minutes")),
        "staff": list(b.membership_set.values("id", "user__username"))})

@transaction.atomic
def book(user, bid, d, client):
    service = get_object_or_404(Service, pk=d["service"], business_id=bid, active=True)
    # Row lock serialises bookings for one staff member (enforced by PostgreSQL)
    ms = get_object_or_404(Membership.objects.select_for_update(), pk=d["staff"], business_id=bid)
    start, end = d["start"], d["start"] + timedelta(minutes=service.minutes)
    if start <= timezone.now():
        raise ValidationError("Choose a future time.")
    if Appointment.objects.filter(staff=ms, start__lt=end, end__gt=start,
                                  status__in=["pending", "confirmed"]).exists():
        raise ValidationError("That time is already booked.")
    a = Appointment.objects.create(business_id=bid, client=client, service=service,
        staff=ms, start=start, end=end, price=service.price)
    StatusHistory.objects.create(business_id=bid, appointment=a, status=a.status, changed_by=user)
    return Response(AppointmentS(a).data, 201)

@api_view(["POST"])
def client_book(request, bid):
    business = get_object_or_404(Business, pk=bid)
    d = valid(Booking, request.data).validated_data
    client, _ = Client.objects.get_or_create(business=business, user=request.user,
        defaults={"name": request.user.username})
    return book(request.user, bid, d, client)

@api_view(["GET", "POST"])
def appointments(request, bid):
    ms = member(request, bid)
    if request.method == "POST":
        d = valid(Booking, request.data).validated_data
        client = get_object_or_404(Client, pk=d.get("client"), business_id=bid)
        return book(request.user, bid, d, client)
    qs = Appointment.objects.filter(business_id=bid).select_related(*RELATED).order_by("start")
    if ms.role == "staff":
        qs = qs.filter(staff=ms)
    return Response(AppointmentS(qs, many=True).data)

@api_view(["GET"])
def mine(request):
    qs = Appointment.objects.filter(client__user=request.user).select_related(*RELATED).order_by("start")
    return Response(AppointmentS(qs, many=True).data)

NEXT = {"pending": {"confirmed", "rejected", "cancelled"}, "confirmed": {"completed", "cancelled"}}

@api_view(["POST"])
@transaction.atomic
def set_status(request, pk):
    a = get_object_or_404(Appointment.objects.select_for_update(), pk=pk)
    ms = Membership.objects.filter(business_id=a.business_id, user=request.user).first()
    works_on_it = ms and (ms.role == "owner" or a.staff_id == ms.id)
    is_client = a.client.user_id == request.user.id
    if not (works_on_it or is_client):
        return Response(status=404)
    new = request.data.get("status")
    if not works_on_it and new != "cancelled":
        raise PermissionDenied()
    if not isinstance(new, str) or new not in NEXT.get(a.status, ()):
        raise ValidationError("Status change not allowed.")
    a.status = new
    a.save(update_fields=["status"])
    StatusHistory.objects.create(business_id=a.business_id, appointment=a, status=new, changed_by=request.user)
    return Response(AppointmentS(a).data)
