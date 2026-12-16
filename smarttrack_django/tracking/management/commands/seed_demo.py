import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from tracking.models import City, Shipment, ShipmentEvent

CITIES = {"Jaipur": (26.91, 75.79), "Delhi": (28.61, 77.21), "Mumbai": (19.08, 72.88), "Kolkata": (22.57, 88.36),
          "Chennai": (13.08, 80.27), "Bengaluru": (12.97, 77.59), "Hyderabad": (17.39, 78.49),
          "Ahmedabad": (23.02, 72.57), "Pune": (18.52, 73.86), "Lucknow": (26.85, 80.95)}
NAMES = ["Aarav Sharma", "Priya Verma", "Rohan Mehta", "Sneha Iyer", "Karan Singh", "Anjali Gupta", "Vikram Rao", "Neha Joshi"]


class Command(BaseCommand):
    help = "Adds the 10 cities, an admin user (admin / admin@123) and 24 sample shipments"

    def handle(self, *a, **kw):
        User = get_user_model()
        for n, (la, ln) in CITIES.items():
            City.objects.get_or_create(name=n, defaults={"lat": la, "lng": ln})
        admin_user = User.objects.filter(username="admin").first()
        if admin_user is None:
            admin_user = User.objects.filter(username="admin@smart_track.in").first()
        if admin_user is None:
            admin_user = User.objects.create_superuser(
                "admin", "admin@smart_track.in", "admin@123", first_name="Admin"
            )
        admin_user.username = "admin"
        admin_user.email = "admin@smart_track.in"
        admin_user.first_name = "Admin"
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.is_active = True
        admin_user.set_password("admin@123")
        admin_user.save()
        if Shipment.objects.exists():
            return self.stdout.write("Shipments already exist; skipped sample data.")
        cities = list(City.objects.all())
        for i in range(24):
            f = random.choice(cities)
            t = random.choice([c for c in cities if c != f])
            status = random.choice(["Delivered", "Delivered", "In Transit", "In Transit", "Pending", "Cancelled"])
            age = i * 4 + random.randint(0, 3)
            s = Shipment.objects.create(customer_name=random.choice(NAMES), pickup=f, delivery=t, status=status,
                                        eta=timezone.localdate() + timedelta(days=5 - age),
                                        progress=100 if status == "Delivered" else (random.randint(20, 80) if status == "In Transit" else 0))
            when = timezone.now() - timedelta(days=age)
            Shipment.objects.filter(pk=s.pk).update(created_at=when)
            steps = [("Order placed", f.name)]
            if status in ("In Transit", "Delivered"):
                steps += [("Picked up", f.name), ("In transit", "Hub")]
            if status == "Delivered":
                steps.append(("Delivered", t.name))
            if status == "Cancelled":
                steps.append(("Cancelled by sender", f.name))
            for k, (ev, loc) in enumerate(steps):
                e = ShipmentEvent.objects.create(shipment=s, event=ev, location=loc)
                ShipmentEvent.objects.filter(pk=e.pk).update(created_at=when + timedelta(days=k))
        self.stdout.write(self.style.SUCCESS("Demo data created. Admin login: admin / admin@123"))
