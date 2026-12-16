import random
from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models


class City(models.Model):
    name = models.CharField(max_length=60, unique=True)
    lat = models.DecimalField(max_digits=8, decimal_places=5)
    lng = models.DecimalField(max_digits=8, decimal_places=5)

    class Meta:
        verbose_name_plural = "cities"
        ordering = ["name"]

    def __str__(self):
        return self.name


def new_tracking_id():
    while True:
        tid = f"ST{random.randint(10000, 99999)}"
        if not Shipment.objects.filter(tracking_id=tid).exists():
            return tid


class Shipment(models.Model):
    PENDING, TRANSIT, DELIVERED, CANCELLED = "Pending", "In Transit", "Delivered", "Cancelled"
    STATUSES = [(s, s) for s in (PENDING, TRANSIT, DELIVERED, CANCELLED)]

    tracking_id = models.CharField(max_length=12, unique=True, default=new_tracking_id, editable=False)
    customer_name = models.CharField(max_length=100)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              help_text="Optional: customer account that can see this shipment on the map")
    pickup = models.ForeignKey(City, on_delete=models.PROTECT, related_name="+")
    delivery = models.ForeignKey(City, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=12, choices=STATUSES, default=PENDING)
    eta = models.DateField("estimated delivery")
    progress = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return self.tracking_id

    def add_event(self, event, city):
        ShipmentEvent.objects.create(shipment=self, event=event, location=city.name)

    def set_status(self, status):
        self.status = status
        if status == self.DELIVERED:
            self.progress = 100
        elif status == self.TRANSIT and self.progress < 10:
            self.progress = 10
        self.save()
        self.add_event("Cancelled by sender" if status == self.CANCELLED else status,
                       self.delivery if status == self.DELIVERED else self.pickup)

    def position(self):
        """Parcel position on the straight line pickup -> delivery, from progress %."""
        p = self.progress / 100
        a, b = self.pickup, self.delivery
        return (float(a.lat) + (float(b.lat) - float(a.lat)) * p,
                float(a.lng) + (float(b.lng) - float(a.lng)) * p)


class ShipmentEvent(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="events")
    event = models.CharField(max_length=80)
    location = models.CharField(max_length=60)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
