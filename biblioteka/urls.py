from django.urls import path
from django.conf.urls.static import static
from django.conf import settings
from . import views

app_name = "biblioteka"

urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("books/<int:pk>/", views.book_detail, name="book_detail"),
    path("books/<int:pk>/reserve/", views.reserve_book, name="reserve_book"),
    path(
        "reservations/<int:pk>/cancel/",
        views.cancel_reservation,
        name="cancel_reservation",
    ),
    path("me/", views.dashboard, name="dashboard"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

