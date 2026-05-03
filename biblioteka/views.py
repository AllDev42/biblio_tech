"""Library views: catalog list, search, detail, reservation, dashboard, registration."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import BookSearchForm, RegisterForm
from .models import Author, Book, BookCopy, Genre, Reservation


def catalog(request):
    """Home page / catalog list with text search and author/genre filtering."""

    form = BookSearchForm(request.GET or None)

    qs = (
        Book.objects.all()
        .prefetch_related("authors", "genres")
        .order_by("title")
    )

    q = author_id = genre_id = None
    if form.is_valid():
        q = (form.cleaned_data.get("q") or "").strip()
        author_id = form.cleaned_data.get("author")
        genre_id = form.cleaned_data.get("genre")

        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(isbn__icontains=q)
                | Q(summary__icontains=q)
                | Q(authors__first_name__icontains=q)
                | Q(authors__last_name__icontains=q)
            ).distinct()
        if author_id:
            qs = qs.filter(authors__id=author_id)
        if genre_id:
            qs = qs.filter(genres__id=genre_id)

    # Compute available copies efficiently in Python after the page is sliced.
    page = list(qs[:60])  # simple cap; you can replace with Paginator
    if page:
        active_reserved_copy_ids = set(
            Reservation.objects.filter(
                status=Reservation.Status.ACTIVE,
                copy__book__in=page,
            ).values_list("copy_id", flat=True)
        )
        copies_by_book: dict[int, list[BookCopy]] = {}
        for c in BookCopy.objects.filter(book__in=page):
            copies_by_book.setdefault(c.book_id, []).append(c)
        for b in page:
            copies = copies_by_book.get(b.id, [])
            b.total_count = len(copies)
            b.available_count = sum(
                1 for c in copies if c.id not in active_reserved_copy_ids
            )

    context = {
        "form": form,
        "books": page,
        "authors": Author.objects.order_by("last_name", "first_name"),
        "genres": Genre.objects.order_by("name"),
        "selected_author": int(author_id) if author_id else None,
        "selected_genre": int(genre_id) if genre_id else None,
        "search_term": q or "",
        "result_count": len(page),
    }
    return render(request, "biblioteka/catalog.html", context)


def book_detail(request, pk: int):
    book = get_object_or_404(
        Book.objects.prefetch_related(
            "authors",
            "genres",
            Prefetch(
                "copies",
                queryset=BookCopy.objects.prefetch_related("reservations"),
            ),
        ),
        pk=pk,
    )

    active_copy_ids = set(
        Reservation.objects.filter(
            copy__book=book, status=Reservation.Status.ACTIVE
        ).values_list("copy_id", flat=True)
    )
    copies = []
    for c in book.copies.all():
        copies.append(
            {
                "obj": c,
                "is_reserved": c.id in active_copy_ids,
                "active_reservation": next(
                    (
                        r
                        for r in c.reservations.all()
                        if r.status == Reservation.Status.ACTIVE
                    ),
                    None,
                ),
            }
        )

    context = {
        "book": book,
        "copies": copies,
        "available_count": sum(1 for c in copies if not c["is_reserved"]),
        "total_count": len(copies),
    }
    return render(request, "biblioteka/book_detail.html", context)


@login_required
def reserve_book(request, pk: int):
    """Reserve the first available copy of the book for the current user."""

    book = get_object_or_404(Book, pk=pk)

    if request.method != "POST":
        return redirect("biblioteka:book_detail", pk=pk)

    requested_copy_id = request.POST.get("copy_id")

    try:
        with transaction.atomic():
            qs = BookCopy.objects.select_for_update().filter(book=book)
            if requested_copy_id:
                qs = qs.filter(pk=requested_copy_id)

            taken_ids = set(
                Reservation.objects.filter(
                    status=Reservation.Status.ACTIVE,
                    copy__book=book,
                ).values_list("copy_id", flat=True)
            )

            target = next((c for c in qs if c.id not in taken_ids), None)
            if target is None:
                messages.error(
                    request,
                    "Sorry, there are no available copies of this book right now.",
                )
                return redirect("biblioteka:book_detail", pk=pk)

            reservation = Reservation.objects.create(
                user=request.user,
                copy=target,
            )
    except IntegrityError:
        messages.error(
            request,
            "That copy was just reserved by someone else. Please try another.",
        )
        return redirect("biblioteka:book_detail", pk=pk)

    messages.success(
        request,
        f"You reserved “{book.title}” until "
        f"{reservation.due_at.strftime('%Y-%m-%d')}.",
    )
    return redirect("biblioteka:dashboard")


@login_required
def cancel_reservation(request, pk: int):
    reservation = get_object_or_404(
        Reservation, pk=pk, user=request.user, status=Reservation.Status.ACTIVE
    )
    if request.method == "POST":
        reservation.cancel()
        messages.info(request, "Reservation cancelled.")
    return redirect("biblioteka:dashboard")


@login_required
def dashboard(request):
    """User panel: active and historical reservations."""

    reservations = (
        Reservation.objects.filter(user=request.user)
        .select_related("copy", "copy__book")
        .prefetch_related("copy__book__authors")
        .order_by("-reserved_at")
    )
    active = [r for r in reservations if r.status == Reservation.Status.ACTIVE]
    history = [r for r in reservations if r.status != Reservation.Status.ACTIVE]
    return render(
        request,
        "biblioteka/dashboard.html",
        {"active": active, "history": history},
    )


class RegisterView(CreateView):
    """Self-service registration."""

    form_class = RegisterForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request, "Account created. You can now sign in."
        )
        return response
