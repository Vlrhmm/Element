# views.py
# A view receives a web request, gets data from the database, and hands it to
# a template to display. Every view passes a "page" name so the template knows
# which sections to show.

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils.dateparse import parse_date

from .forms import JobForm
from .models import Brand, Car, Job

# Jobs with these statuses are finished, so they belong on the History page.
# Everything else (booked, ongoing) counts as active.
HISTORY_STATUSES = [Job.Status.COMPLETED, Job.Status.CANCELLED]


def _visible_jobs(user):
    # Helper, not a page itself (the underscore marks it private).
    # select_related fetches the related car, brand, driver and booker in the
    # same database query, which keeps the pages fast.
    jobs = Job.objects.select_related("car__brand", "driver", "booked_by")

    # The admin (superuser) sees every job. Regular users only see their own.
    if not user.is_superuser:
        jobs = jobs.filter(booked_by=user)
    return jobs


def _apply_job_search(jobs, request):
    # Helper shared by the Jobs and History pages.
    # Reads ?q=...&date=... from the URL, which their search forms send.
    q = request.GET.get("q", "").strip()
    date_text = request.GET.get("date", "")
    date = parse_date(date_text)  # Returns None if empty or not a valid date.

    if q:
        # Q objects with | mean "match this OR that". icontains ignores upper
        # and lower case. The client name lives in title, so title covers client search.
        jobs = jobs.filter(
            Q(title__icontains=q)
            | Q(car__brand__name__icontains=q)
            | Q(car__license_number__icontains=q)
        )

    if date:
        # Returns every job that covers this day, not only jobs that start on it.
        jobs = jobs.filter(start_date__lte=date, end_date__gte=date)

    return jobs, q, date_text


def signup(request):
    # The sign up page. Not protected by login_required, because the visitor has no account yet.
    if request.user.is_authenticated:
        return redirect("dashboard")  # Already logged in, nothing to sign up for.

    if request.method == "POST":
        # UserCreationForm is Django's built-in sign up form: username plus two password fields.
        # It checks the username is free and the password is strong enough.
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()        # Creates the user as a regular user, not an admin.
            login(request, user)      # Logs them in straight away.
            return redirect("dashboard")
    else:
        form = UserCreationForm()
    return render(request, "auth.html", {
        "page": "signup",
        "page_title": "Sign up",
        "form": form,
    })


@login_required  # Sends anyone who is not logged in to the login page.
def dashboard(request):
    # The main page. Shows the logged-in user's own active bookings plus a few totals.
    jobs = (
        Job.objects.select_related("car__brand", "driver", "booked_by")
        .filter(booked_by=request.user)
        .exclude(status__in=HISTORY_STATUSES)
        .order_by("start_date")
    )
    return render(request, "jobs.html", {
        "page": "dashboard",
        "page_title": "Dashboard",
        "jobs_heading": "My bookings",
        "show_jobs": True,
        "jobs": jobs,
        "active_count": jobs.count(),
        "ongoing_count": jobs.filter(status=Job.Status.ONGOING).count(),
        "car_count": Car.objects.count(),
    })


@login_required
def book_job(request):
    # The New booking page. GET shows an empty form. POST checks and saves it.
    if request.method == "POST":
        form = JobForm(request.POST)  # Fill the form with what was submitted.
        if form.is_valid():           # Runs the checks in forms.py and models.py.
            job = form.save(commit=False)   # Build the Job without saving yet.
            job.booked_by = request.user    # The booker is always the logged-in user.
            job.save()                      # Status defaults to Booked.
            return redirect("dashboard")    # Back to the main page, where the booking now appears.
    else:
        form = JobForm()
    # If the form had errors, it is shown again with the error messages.
    return render(request, "jobs.html", {
        "page": "book",
        "page_title": "New booking",
        "form": form,
    })


@login_required
def job_list(request):
    # The Jobs page. Active jobs only (booked or ongoing), with its own search.
    # The admin sees everyone's jobs, regular users see their own.
    jobs = _visible_jobs(request.user).exclude(status__in=HISTORY_STATUSES)
    jobs, q, date_text = _apply_job_search(jobs, request)
    return render(request, "jobs.html", {
        "page": "jobs",
        "page_title": "Jobs",
        "show_jobs": True,
        "jobs": jobs.order_by("start_date"),
        "q": q,                # Sent back so the search box keeps what was typed.
        "date_value": date_text,
    })


@login_required
def history(request):
    # The History page. Finished jobs only (completed or cancelled), newest first,
    # with the same search as the Jobs page. Same visibility rules as the Jobs page.
    jobs = _visible_jobs(request.user).filter(status__in=HISTORY_STATUSES)
    jobs, q, date_text = _apply_job_search(jobs, request)
    return render(request, "jobs.html", {
        "page": "history",
        "page_title": "History",
        "show_jobs": True,
        "jobs": jobs.order_by("-end_date"),
        "q": q,
        "date_value": date_text,
    })


@login_required
def all_bookings(request):
    # The All bookings page. Every booking from every user, whatever its status
    # (booked, ongoing, completed, cancelled), newest first. Admin only.
    if not request.user.is_superuser:
        return redirect("dashboard")  # Regular users are sent back to the main page.

    jobs = Job.objects.select_related("car__brand", "driver", "booked_by")
    jobs, q, date_text = _apply_job_search(jobs, request)  # Same search as Jobs and History.
    return render(request, "jobs.html", {
        "page": "all_bookings",
        "page_title": "All bookings",
        "show_jobs": True,
        "jobs": jobs.order_by("-start_date"),
        "q": q,
        "date_value": date_text,
    })


@login_required
def fleet(request):
    # Every brand with its cars. prefetch_related loads all the cars in one
    # extra query instead of one query per brand.
    brands = Brand.objects.prefetch_related("cars").order_by("name")
    return render(request, "jobs.html", {
        "page": "fleet",
        "page_title": "Fleet",
        "show_fleet": True,
        "brands": brands,
    })


@login_required
def search(request):
    # Car and brand search only. No jobs are shown here.
    q = request.GET.get("q", "").strip()

    brands = Brand.objects.none()  # Brands whose name matches, shown with ALL their cars.
    cars = Car.objects.none()      # Cars matched by licence plate only.
    if q:
        # prefetch_related loads every matching brand's cars in one extra query.
        brands = Brand.objects.filter(name__icontains=q).prefetch_related("cars")
        cars = Car.objects.select_related("brand").filter(license_number__icontains=q)

    return render(request, "jobs.html", {
        "page": "search",
        "page_title": "Search results",
        "show_cars": True,
        "brands": brands,
        "cars": cars,
        "q": q,
    })