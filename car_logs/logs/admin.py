# admin.py
# Chooses which models appear in the Django admin site at /admin.

from django.contrib import admin

from .models import Brand, Car, Driver, Job


# Shows a brand's cars as rows on the brand's own admin page,
# so cars can be added from inside the brand.
class CarInline(admin.TabularInline):
    model = Car
    extra = 1  # One empty row is always ready for a new car.


class BrandAdmin(admin.ModelAdmin):
    inlines = [CarInline]


# Brand uses the custom BrandAdmin above. The others use the default admin.
admin.site.register(Brand, BrandAdmin)
admin.site.register(Car)  # Still available to see every car in one list.
admin.site.register(Driver)
admin.site.register(Job)