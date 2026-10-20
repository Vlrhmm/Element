from django.db import models

# Create your models here.
# models.py
# Each class below becomes a table in the database. Each field becomes a column.

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


# ---------------------------------------------------------------------------
# FLEET: Brand -> Car
# ---------------------------------------------------------------------------

class Brand(models.Model):
    # Brand name such as "Toyota". unique=True stops the same brand being added twice.
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        # What shows in the admin and templates when a Brand is printed.
        return self.name


class Car(models.Model):
    # Each car belongs to one brand. A brand can have many cars.
    # PROTECT blocks deleting a brand that still has cars.
    # related_name="cars" lets you write brand.cars.all()
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="cars")

    # The licence/plate number. Django already gives every row its own automatic
    # id, so this is a normal field, marked unique so no car is entered twice.
    license_number = models.CharField(max_length=20, unique=True)

    color = models.CharField(max_length=30)

    # blank=True makes the note optional.
    note = models.TextField(blank=True)

    def __str__(self):
        return f"{self.brand} {self.license_number}"


# ---------------------------------------------------------------------------
# DRIVER
# ---------------------------------------------------------------------------

class Driver(models.Model):
    # A simple record of who drives. Drivers do not log in to the app.
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


# ---------------------------------------------------------------------------
# JOB (every job is also the history record)
# ---------------------------------------------------------------------------

class Job(models.Model):
    # The allowed values for the status field. The first value in each pair is
    # saved in the database, the second is the label people see.
    class Status(models.TextChoices):
        BOOKED = "booked", "Booked"
        ONGOING = "ongoing", "Ongoing"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    # Per your spec, the client name goes in the title.
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    # The car and driver used for this job. PROTECT stops deleting a car or
    # driver that still has jobs attached, so history is never lost.
    car = models.ForeignKey(Car, on_delete=models.PROTECT, related_name="jobs")
    driver = models.ForeignKey(Driver, on_delete=models.PROTECT, related_name="jobs")

    start_date = models.DateField()
    end_date = models.DateField()

    # Only the daily price is stored. The totals are calculated below.
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    location = models.CharField(max_length=100)

    # The app user (admin or regular user) who made the booking.
    # settings.AUTH_USER_MODEL points to Django's built-in User model.
    # Deactivate users in the admin instead of deleting them, so history stays.
    booked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings"
    )

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.BOOKED
    )

    # Filled in automatically when the booking is first saved.
    # This is when the booking was made, not when the job starts.
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        # Runs when a job is saved through the admin or a ModelForm.
        # Rejects jobs that end before they start.
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("End date cannot be before the start date.")

    @property
    def number_of_days(self):
        # Calculated, not stored, so it can never go out of sync with the dates.
        # The + 1 counts both the start day and the end day. Remove it if a job
        # from the 1st to the 3rd should count as 2 days.
        return (self.end_date - self.start_date).days + 1

    @property
    def total_price(self):
        # price per day * number of days. Use {{ job.total_price }} in templates.
        return self.price_per_day * self.number_of_days

    def __str__(self):
        return self.title