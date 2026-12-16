from django.contrib import admin
from .models import City, Shipment, ShipmentEvent

admin.site.register(City)
admin.site.register(ShipmentEvent)


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ("tracking_id", "customer_name", "pickup", "delivery", "status", "eta")
    list_filter = ("status",)
    search_fields = ("tracking_id", "customer_name")
