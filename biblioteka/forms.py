from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class BookSearchForm(forms.Form):
    """Filter & search bar for the catalog list view."""

    q = forms.CharField(
        required=False,
        max_length=120,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Search by title, author, ISBN, summary…",
                "autocomplete": "off",
            }
        ),
        label="Search",
    )
    author = forms.IntegerField(required=False, widget=forms.HiddenInput)
    genre = forms.IntegerField(required=False, widget=forms.HiddenInput)


class RegisterForm(UserCreationForm):
    """Standard Django UserCreationForm + email field, Bootstrap-styled."""

    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (css + " form-control").strip()
