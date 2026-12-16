from django.contrib.auth import views as auth
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("track/", views.track, name="track"),
    path("login/", views.SmartLoginView.as_view(), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("password-reset/", auth.PasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", auth.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", auth.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("shipments/", views.shipments, name="shipments"),
    path("shipments/new/", views.shipment_edit, name="shipment_new"),
    path("shipments/<str:tid>/edit/", views.shipment_edit, name="shipment_edit"),
    path("shipments/<str:tid>/status/", views.shipment_status, name="shipment_status"),
    path("shipments/<str:tid>/delete/", views.shipment_delete, name="shipment_delete"),
    path("map/", views.tracking_map, name="map"),
    path("api/map-data/", views.map_data, name="map_data"),
    path("reports/", views.reports, name="reports"),
    path("reports/export.xlsx", views.export_xlsx, name="export_xlsx"),
    path("reports/export.pdf", views.export_pdf, name="export_pdf"),
]
