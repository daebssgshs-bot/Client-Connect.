from django.contrib.auth.models import User
from django.db import models as m

class Business(m.Model):
    name = m.CharField(max_length=120)
    category = m.CharField(max_length=60)

class Membership(m.Model):
    business = m.ForeignKey(Business, m.CASCADE)
    user = m.ForeignKey(User, m.CASCADE)
    role = m.CharField(max_length=10, choices=[("owner", "Owner"), ("staff", "Staff")])
    class Meta:
        constraints = [m.UniqueConstraint(fields=["business", "user"], name="one_membership")]

class Client(m.Model):
    business = m.ForeignKey(Business, m.CASCADE)
    user = m.ForeignKey(User, m.SET_NULL, null=True, blank=True)
    name = m.CharField(max_length=120)
    phone = m.CharField(max_length=30, blank=True)
    notes = m.TextField(blank=True)
    class Meta:
        constraints = [m.UniqueConstraint(fields=["business", "user"], name="one_client")]

class Service(m.Model):
    business = m.ForeignKey(Business, m.CASCADE)
    name = m.CharField(max_length=120)
    price = m.DecimalField(max_digits=10, decimal_places=2)
    minutes = m.PositiveIntegerField()
    active = m.BooleanField(default=True)

class Appointment(m.Model):
    business = m.ForeignKey(Business, m.CASCADE)
    client = m.ForeignKey(Client, m.PROTECT)
    service = m.ForeignKey(Service, m.PROTECT)
    staff = m.ForeignKey(Membership, m.PROTECT)
    start = m.DateTimeField()
    end = m.DateTimeField()
    price = m.DecimalField(max_digits=10, decimal_places=2)
    status = m.CharField(max_length=10, default="pending")

class StatusHistory(m.Model):
    business = m.ForeignKey(Business, m.CASCADE)
    appointment = m.ForeignKey(Appointment, m.CASCADE)
    status = m.CharField(max_length=10)
    changed_by = m.ForeignKey(User, m.PROTECT)
    at = m.DateTimeField(auto_now_add=True)
