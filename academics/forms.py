"""Forms for Academic Structure and Academic Terms. The services validate again (DEC-330)."""

from django import forms
from django.core.validators import MaxLengthValidator

from accounts.forms import AccessibleErrorsMixin


class NamedEntryForm(AccessibleErrorsMixin, forms.Form):
    value = forms.CharField(widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}))

    def __init__(self, *args, label="Name", max_length=50, help_text="", **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["value"]
        field.label = label
        field.help_text = help_text
        field.validators.append(MaxLengthValidator(max_length))
        field.widget.attrs["maxlength"] = str(max_length)


class SemesterEntryForm(AccessibleErrorsMixin, forms.Form):
    value = forms.IntegerField(min_value=1, max_value=32767,
                               widget=forms.NumberInput(attrs={"class": "form-control", "inputmode": "numeric"}))

    def __init__(self, *args, label="Semester number", max_length=None, help_text="", **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["value"].label = label
        self.fields["value"].help_text = help_text


class TermForm(AccessibleErrorsMixin, forms.Form):
    name = forms.CharField(max_length=50, help_text="For example: Fall 2026.",
                           widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}))
    start_date = forms.DateField(label="First day", widget=forms.DateInput(
        format="%Y-%m-%d", attrs={"class": "form-control", "type": "date"}))
    end_date = forms.DateField(label="Last day", help_text="Included in the term.", widget=forms.DateInput(
        format="%Y-%m-%d", attrs={"class": "form-control", "type": "date"}))

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end and end <= start:
            self.add_error("end_date", "The last day must be after the first day.")
        return cleaned


class DepartmentForm(AccessibleErrorsMixin, forms.Form):
    """Add (code and name) or Edit (name only: the code never changes, DEC-348)."""

    code = forms.CharField(max_length=10, help_text="2 to 10 lowercase letters or digits. It can't be changed later.",
                           widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "off",
                                                         "autocapitalize": "none", "pattern": "[a-z0-9]{2,10}",
                                                         "data-pattern-message": "Use 2 to 10 lowercase letters or digits."}))
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}))

    def __init__(self, *args, editing=False, **kwargs):
        super().__init__(*args, **kwargs)
        if editing:
            del self.fields["code"]

    def clean_code(self):
        return self.cleaned_data["code"].strip().lower()
