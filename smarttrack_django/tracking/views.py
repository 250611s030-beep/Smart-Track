import io
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.db.models import Count
from django.db.models.functions import TruncDate, TruncMonth
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import RegisterForm, ShipmentForm
from .models import Shipment

staff_required = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="login")


# ---------- public pages ----------
def home(request):
    return render(request, "home.html", {"total": Shipment.objects.count(), "rate": success_rate(),
                                         "transit": Shipment.objects.filter(status=Shipment.TRANSIT).count()})


def about(request):
    return render(request, "about.html")


def contact(request):
    if request.method == "POST" and request.POST.get("message", "").strip():
        messages.success(request, "Thanks, we received your message.")  # demo: not stored or emailed
        return redirect("contact")
    return render(request, "contact.html")


def track(request):
    tid = request.GET.get("id", "").strip().upper()
    shipment = None
    if tid:
        shipment = Shipment.objects.filter(tracking_id=tid).select_related("pickup", "delivery").first()
        if not shipment:
            messages.error(request, f"No parcel found for {tid}. Check the ID and try again.")
    return render(request, "track.html", {"tid": tid, "s": shipment})


# ---------- accounts ----------
class SmartLoginView(LoginView):
    template_name = "login.html"

    def get_success_url(self):
        return self.get_redirect_url() or ("/dashboard/" if self.request.user.is_staff else "/track/")


def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("track")
    return render(request, "register.html", {"form": form})


# ---------- stats ----------
def success_rate():
    d = Shipment.objects.filter(status=Shipment.DELIVERED).count()
    c = Shipment.objects.filter(status=Shipment.CANCELLED).count()
    return round(d / (d + c) * 100) if d + c else 0


def stats():
    by = dict(Shipment.objects.values_list("status").annotate(n=Count("id")))
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    per_day = dict(Shipment.objects.filter(created_at__date__gte=days[0])
                   .annotate(d=TruncDate("created_at")).values_list("d").annotate(n=Count("id")))
    per_month = Shipment.objects.annotate(m=TruncMonth("created_at")).values_list("m").annotate(n=Count("id")).order_by("m")
    return {
        "total": sum(by.values()), "pending": by.get("Pending", 0), "transit": by.get("In Transit", 0),
        "delivered": by.get("Delivered", 0), "cancelled": by.get("Cancelled", 0), "rate": success_rate(),
        "status_data": [by.get(s, 0) for s in ("Pending", "In Transit", "Delivered", "Cancelled")],
        "daily_labels": [d.strftime("%d %b") for d in days], "daily_data": [per_day.get(d, 0) for d in days],
        "monthly_labels": [m.strftime("%b %Y") for m, _ in per_month], "monthly_data": [n for _, n in per_month],
    }


@staff_required
def dashboard(request):
    ctx = stats()
    ctx["latest"] = Shipment.objects.select_related("pickup", "delivery")[:6]
    return render(request, "dashboard.html", ctx)


@staff_required
def reports(request):
    return render(request, "reports.html", stats())


# ---------- shipment management (admin) ----------
@staff_required
def shipments(request):
    q = request.GET.get("q", "").strip()
    qs = Shipment.objects.select_related("pickup", "delivery")
    if q:
        qs = qs.filter(tracking_id__icontains=q) | qs.filter(customer_name__icontains=q)
    return render(request, "shipments.html", {"items": qs, "q": q, "statuses": Shipment.STATUSES})


@staff_required
def shipment_edit(request, tid=None):
    obj = get_object_or_404(Shipment, tracking_id=tid) if tid else None
    form = ShipmentForm(request.POST or None, instance=obj)
    if form.is_valid():
        s = form.save()
        if not obj:
            s.add_event("Order placed", s.pickup)
        messages.success(request, f"Shipment {s.tracking_id} saved.")
        return redirect("shipments")
    return render(request, "shipment_form.html", {"form": form, "obj": obj})


@staff_required
@require_POST
def shipment_status(request, tid):
    s = get_object_or_404(Shipment, tracking_id=tid)
    status = request.POST.get("status")
    if status in dict(Shipment.STATUSES):
        s.set_status(status)
        messages.success(request, f"{s.tracking_id} is now {status}.")
    return redirect("shipments")


@staff_required
@require_POST
def shipment_delete(request, tid):
    get_object_or_404(Shipment, tracking_id=tid).delete()
    messages.success(request, f"Shipment {tid} deleted.")
    return redirect("shipments")


# ---------- map ----------
@login_required
def tracking_map(request):
    return render(request, "map.html")


@login_required
def map_data(request):
    qs = Shipment.objects.exclude(status__in=[Shipment.DELIVERED, Shipment.CANCELLED]).select_related("pickup", "delivery")
    if not request.user.is_staff:
        qs = qs.filter(owner=request.user)   # customers only see their own parcels
    out = []
    for s in qs:
        lat, lng = s.position()
        out.append({"id": s.tracking_id, "status": s.status, "eta": s.eta.isoformat(), "progress": s.progress,
                    "from": {"name": s.pickup.name, "lat": float(s.pickup.lat), "lng": float(s.pickup.lng)},
                    "to": {"name": s.delivery.name, "lat": float(s.delivery.lat), "lng": float(s.delivery.lng)},
                    "now": {"lat": lat, "lng": lng}})
    return JsonResponse(out, safe=False)


# ---------- exports ----------
ROWS_HEAD = ["Tracking ID", "Customer", "Pickup", "Delivery", "Status", "ETA", "Created"]


def rows():
    return [[s.tracking_id, s.customer_name, s.pickup.name, s.delivery.name, s.status, s.eta.isoformat(),
             timezone.localtime(s.created_at).strftime("%Y-%m-%d")]
            for s in Shipment.objects.select_related("pickup", "delivery").order_by("id")]


@staff_required
def export_xlsx(request):
    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active; ws.title = "Shipments"
    ws.append(ROWS_HEAD)
    for r in rows():
        ws.append(r)
    buf = io.BytesIO(); wb.save(buf)
    resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = 'attachment; filename="smart_track_report.xlsx"'
    return resp


@staff_required
def export_pdf(request):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
    st = stats()
    t = Table([ROWS_HEAD] + rows(), repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0e4a4f")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8)]))
    styles = getSampleStyleSheet()
    doc.build([Paragraph("Smart Track delivery report", styles["Title"]),
               Paragraph(f"Total {st['total']} | Delivered {st['delivered']} | In transit {st['transit']} | "
                         f"Pending {st['pending']} | Cancelled {st['cancelled']} | Success rate {st['rate']}%", styles["Normal"]), t])
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = 'attachment; filename="smart_track_report.pdf"'
    return resp
