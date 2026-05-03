"""Domain models for the library catalog and reservation system."""
from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


def _reservation_default_due() -> "timezone.datetime":
    """Default due date = today + RESERVATION_DURATION_DAYS."""
    return timezone.now() + timedelta(days=settings.RESERVATION_DURATION_DAYS)


class Genre(models.Model):
    """A literary genre / category (Sci-Fi, Fantasy, Romance...)."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Author(models.Model):
    """A book author with optional photo and biography."""

    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    birth_date = models.DateField(null=True, blank=True)
    biography = models.TextField(blank=True)
    photo = models.ImageField(upload_to="authors/", blank=True, null=True)

    class Meta:
        ordering = ("last_name", "first_name")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __str__(self) -> str:
        return self.full_name


class Book(models.Model):
    """A library book (title-level metadata, may have multiple physical copies)."""

    title = models.CharField(max_length=255)
    authors = models.ManyToManyField(Author, related_name="books")
    genres = models.ManyToManyField(Genre, related_name="books", blank=True)
    summary = models.TextField(blank=True)
    isbn = models.CharField(
        "ISBN",
        max_length=17,
        unique=True,
        help_text="13-character ISBN; dashes allowed.",
    )
    published_year = models.PositiveSmallIntegerField(null=True, blank=True)
    publisher = models.CharField(max_length=120, blank=True)
    pages = models.PositiveIntegerField(null=True, blank=True)
    language = models.CharField(max_length=40, default="English")
    cover = models.ImageField(upload_to="covers/", blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("title",)
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["isbn"]),
        ]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("biblioteka:book_detail", kwargs={"pk": self.pk})

    # ---------- helpers -------------------------------------------------

    def authors_display(self) -> str:
        return ", ".join(a.full_name for a in self.authors.all())

    def genres_display(self) -> str:
        return ", ".join(g.name for g in self.genres.all())

    def total_copies(self) -> int:
        return self.copies.count()

    def available_copies(self):
        """QuerySet of copies that are not currently reserved out."""
        active = Reservation.objects.filter(
            copy=models.OuterRef("pk"),
            status=Reservation.Status.ACTIVE,
        )
        return self.copies.annotate(
            _has_active=models.Exists(active)
        ).filter(_has_active=False)

    def available_count(self) -> int:
        return self.available_copies().count()

    def is_available(self) -> bool:
        return self.available_count() > 0


class BookCopy(models.Model):
    """A single physical copy of a book held by the library."""

    class Condition(models.TextChoices):
        NEW = "new", "New"
        GOOD = "good", "Good"
        FAIR = "fair", "Fair"
        POOR = "poor", "Poor"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="copies")
    inventory_id = models.CharField(
        max_length=30,
        unique=True,
        help_text="Internal label, e.g. shelf code.",
    )
    condition = models.CharField(
        max_length=10, choices=Condition.choices, default=Condition.GOOD
    )
    acquired_on = models.DateField(default=timezone.now)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ("book__title", "inventory_id")
        verbose_name = "Book copy"
        verbose_name_plural = "Book copies"

    def __str__(self) -> str:
        return f"{self.book.title} [{self.inventory_id}]"

    def is_reserved(self) -> bool:
        return self.reservations.filter(status=Reservation.Status.ACTIVE).exists()

    def active_reservation(self):
        return self.reservations.filter(status=Reservation.Status.ACTIVE).first()


class Reservation(models.Model):
    """A user's reservation of a single book copy for a fixed period."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        RETURNED = "returned", "Returned"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    copy = models.ForeignKey(
        BookCopy, on_delete=models.CASCADE, related_name="reservations"
    )
    reserved_at = models.DateTimeField(default=timezone.now)
    due_at = models.DateTimeField(default=_reservation_default_due)
    returned_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ACTIVE
    )

    class Meta:
        ordering = ("-reserved_at",)
        constraints = [
            # A given copy can only have one ACTIVE reservation at a time.
            models.UniqueConstraint(
                fields=["copy"],
                condition=models.Q(status="active"),
                name="uniq_active_reservation_per_copy",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.copy} reserved by {self.user} ({self.status})"

    # ---------- behavior ------------------------------------------------

    def clean(self) -> None:
        super().clean()
        if self.status == self.Status.ACTIVE and self.copy_id:
            qs = Reservation.objects.filter(
                copy_id=self.copy_id, status=self.Status.ACTIVE
            )
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(
                    "This copy already has an active reservation."
                )

    def save(self, *args, **kwargs):
        # Ensure due_at is consistent for newly-created active reservations.
        if not self.pk and not self.due_at:
            self.due_at = self.reserved_at + timedelta(
                days=settings.RESERVATION_DURATION_DAYS
            )
        super().save(*args, **kwargs)

    def mark_returned(self):
        self.status = self.Status.RETURNED
        self.returned_at = timezone.now()
        self.save(update_fields=["status", "returned_at"])

    def cancel(self):
        self.status = self.Status.CANCELLED
        self.save(update_fields=["status"])

    @property
    def is_active(self) -> bool:
        return self.status == self.Status.ACTIVE

    @property
    def is_overdue(self) -> bool:
        return self.is_active and self.due_at < timezone.now()
