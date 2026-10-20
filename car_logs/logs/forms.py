# forms.py (new file, inside your app folder)
# A form turns a model into an HTML form and checks what the user typed
# before anything is saved.

from django import forms
from django.core.exceptions import ValidationError

from .models import Job


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        # Only these fields are shown. booked_by and status are NOT in the form:
        # the view sets booked_by from the logged-in user, and status starts as Booked.
        fields = [
            "title", "description", "car", "driver",
            "start_date", "end_date", "price_per_day", "location",
        ]
        labels = {
            "title": "Title (client name)",
            "price_per_day": "Price per day",
        }
        widgets = {
            # type="date" gives a calendar picker in the browser.
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        # Runs after each field is checked on its own. Used here to stop double
        # booking: the same car or driver cannot be on two active jobs on the same days.
        cleaned = super().clean()
        car = cleaned.get("car")
        driver = cleaned.get("driver")
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")

        # Only check when all four values are present and the dates are in order.
        # (The end-before-start check itself lives in the Job model.)
        if car and driver and start and end and end >= start:
            # Active jobs whose dates overlap the requested dates.
            overlapping = Job.objects.filter(
                status__in=[Job.Status.BOOKED, Job.Status.ONGOING],
                start_date__lte=end,
                end_date__gte=start,
            )
            if overlapping.filter(car=car).exists():
                self.add_error("car", "This car is already booked for some of these dates.")
            if overlapping.filter(driver=driver).exists():
                self.add_error("driver", "This driver is already booked for some of these dates.")

        return cleaned