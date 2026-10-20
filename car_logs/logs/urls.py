# urls.py (inside your app folder)
# Connects each web address to the view that handles it.

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # http://127.0.0.1:8000/login/  Django's built-in login view, using our auth.html template.
    # redirect_authenticated_user sends people who are already logged in to the main page.
    path("login/", auth_views.LoginView.as_view(
        template_name="auth.html",
        redirect_authenticated_user=True,
        extra_context={"page": "login", "page_title": "Log in"},
    ), name="login"),

    # http://127.0.0.1:8000/logout/  Django's built-in logout view. It only accepts POST,
    # which is why the nav bar uses a small form with a button instead of a link.
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    # http://127.0.0.1:8000/signup/
    path("signup/", views.signup, name="signup"),

    # "" is the main page, e.g. http://127.0.0.1:8000/
    # name="..." lets templates link with the url tag and lets views redirect by name.
    path("", views.dashboard, name="dashboard"),

    # http://127.0.0.1:8000/book/  (the form for making a new booking)
    path("book/", views.book_job, name="book_job"),

    # http://127.0.0.1:8000/jobs/  (active jobs with their own search)
    path("jobs/", views.job_list, name="jobs"),

    # http://127.0.0.1:8000/history/  (completed and cancelled jobs)
    path("history/", views.history, name="history"),

    # http://127.0.0.1:8000/all/  (every user's bookings, admin only, enforced in the view)
    path("all/", views.all_bookings, name="all_bookings"),

    # http://127.0.0.1:8000/fleet/
    path("fleet/", views.fleet, name="fleet"),

    # http://127.0.0.1:8000/search/?q=toyota  (cars and brands only)
    path("search/", views.search, name="search"),
]

# ---------------------------------------------------------------------------
# The project's own urls.py (the one next to settings.py) must include this
# file, otherwise Django never sees these addresses:
#
#   from django.contrib import admin
#   from django.urls import include, path
#
#   urlpatterns = [
#       path("admin/", admin.site.urls),
#       path("", include("logs.urls")),
#   ]
# ---------------------------------------------------------------------------