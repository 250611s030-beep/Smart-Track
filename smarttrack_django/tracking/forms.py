from django import forms
from django.contrib.auth import get_user_model
from .models import Shipment

User = get_user_model()


class RegisterForm(forms.Form):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    password = forms.CharField(min_length=6, widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("This email already has an account.")
        return email

    def save(self):
        d = self.cleaned_data
        return User.objects.create_user(username=d["email"], email=d["email"], password=d["password"], first_name=d["name"])


class ShipmentForm(forms.ModelForm):
    class Meta:
        model = Shipment
        fields = ["customer_name", "owner", "pickup", "delivery", "eta", "progress"]
        widgets = {"eta": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["owner"].queryset = User.objects.filter(is_staff=False)
        for f in self.fields.values():
            f.widget.attrs["class"] = "form-select" if isinstance(f.widget, forms.Select) else "form-control"

    def clean(self):
        d = super().clean()
        if d.get("pickup") and d.get("pickup") == d.get("delivery"):
            raise forms.ValidationError("Pickup and delivery city must be different.")
        return d
