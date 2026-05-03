"""Rich admin configuration for the library app."""
from django.contrib import admin
from django.utils.html import format_html

from .models import Author, Book, BookCopy, Genre, Reservation


# ---------------------------------------------------------------------------
# Inlines
# ---------------------------------------------------------------------------

class BookCopyInline(admin.TabularInline):
    """Edit physical copies right inside the Book admin page."""

    model = BookCopy
    extra = 1
    fields = ("inventory_id", "condition", "acquired_on", "notes")
    show_change_link = True


class ReservationInline(admin.TabularInline):
    """See reservations attached to a copy directly on the BookCopy admin."""

    model = Reservation
    extra = 0
    fields = ("user", "status", "reserved_at", "due_at", "returned_at")
    readonly_fields = ("reserved_at",)
    autocomplete_fields = ("user",)
    show_change_link = True


# ---------------------------------------------------------------------------
# Genre / Author
# ---------------------------------------------------------------------------

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "books_count")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Books", ordering="books__count")
    def books_count(self, obj: Genre) -> int:
        return obj.books.count()


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("full_name_display", "birth_date", "books_count", "photo_thumb")
    search_fields = ("first_name", "last_name")
    list_filter = ("birth_date",)
    ordering = ("last_name", "first_name")
    fields = ("first_name", "last_name", "birth_date", "biography", "photo")

    @admin.display(description="Author", ordering="last_name")
    def full_name_display(self, obj: Author) -> str:
        return obj.full_name

    @admin.display(description="Books")
    def books_count(self, obj: Author) -> int:
        return obj.books.count()

    @admin.display(description="Photo")
    def photo_thumb(self, obj: Author) -> str:
        if obj.photo:
            return format_html(
                '<img src="{}" style="height:40px;border-radius:50%;" />',
                obj.photo.url,
            )
        return "—"


# ---------------------------------------------------------------------------
# Book
# ---------------------------------------------------------------------------

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "authors_display",
        "genres_display",
        "isbn",
        "published_year",
        "total_copies",
        "available_count",
        "cover_thumb",
    )
    list_filter = ("genres", "language", "published_year")
    search_fields = ("title", "isbn", "summary",
                     "authors__first_name", "authors__last_name")
    autocomplete_fields = ("authors", "genres")
    filter_horizontal = ()  # using autocomplete_fields instead
    inlines = [BookCopyInline]
    list_select_related = False
    save_on_top = True

    fieldsets = (
        (None, {
            "fields": ("title", "authors", "genres", "summary", "cover"),
        }),
        ("Publication", {
            "fields": ("isbn", "published_year", "publisher", "pages", "language"),
        }),
    )

    @admin.display(description="Authors")
    def authors_display(self, obj: Book) -> str:
        return obj.authors_display() or "—"

    @admin.display(description="Genres")
    def genres_display(self, obj: Book) -> str:
        return obj.genres_display() or "—"

    @admin.display(description="Cover")
    def cover_thumb(self, obj: Book) -> str:
        if obj.cover:
            return format_html(
                '<img src="{}" style="height:48px;border-radius:4px;" />',
                obj.cover.url,
            )
        return "—"


# ---------------------------------------------------------------------------
# BookCopy
# ---------------------------------------------------------------------------

@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = (
        "inventory_id",
        "book_link",
        "condition",
        "acquired_on",
        "current_status",
    )
    list_filter = ("condition", "acquired_on")
    search_fields = ("inventory_id", "book__title", "book__isbn")
    autocomplete_fields = ("book",)
    inlines = [ReservationInline]

    @admin.display(description="Book", ordering="book__title")
    def book_link(self, obj: BookCopy) -> str:
        return format_html("<a href='/admin/biblioteka/book/{}/change/'>{}</a>",
                           obj.book_id, obj.book.title)

    @admin.display(description="Status")
    def current_status(self, obj: BookCopy) -> str:
        if obj.is_reserved():
            return format_html(
                '<span style="color:{};font-weight:600;">{}</span>',
                '#a16207', 'Reserved'
            )
        return format_html('<span style="color:{};font-weight:600;">{}</span>',
                           '#15803d', 'Available')


# ---------------------------------------------------------------------------
# Reservation
# ---------------------------------------------------------------------------

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "book_title",
        "copy",
        "status",
        "reserved_at",
        "due_at",
        "overdue_flag",
    )
    list_filter = ("status", "reserved_at", "due_at")
    search_fields = (
        "user__username",
        "user__email",
        "copy__inventory_id",
        "copy__book__title",
    )
    autocomplete_fields = ("user", "copy")
    date_hierarchy = "reserved_at"
    actions = ("mark_returned_action", "cancel_action")

    @admin.display(description="Book", ordering="copy__book__title")
    def book_title(self, obj: Reservation) -> str:
        return obj.copy.book.title

    @admin.display(boolean=True, description="Overdue")
    def overdue_flag(self, obj: Reservation) -> bool:
        return obj.is_overdue

    @admin.action(description="Mark selected reservations as returned")
    def mark_returned_action(self, request, queryset):
        count = 0
        for r in queryset.filter(status=Reservation.Status.ACTIVE):
            r.mark_returned()
            count += 1
        self.message_user(request, f"Marked {count} reservation(s) as returned.")

    @admin.action(description="Cancel selected reservations")
    def cancel_action(self, request, queryset):
        count = queryset.filter(status=Reservation.Status.ACTIVE).update(
            status=Reservation.Status.CANCELLED
        )
        self.message_user(request, f"Cancelled {count} reservation(s).")


# Branding tweaks
admin.site.site_header = "bb_tech Library Admin"
admin.site.site_title = "bb_tech Library Admin"
admin.site.index_title = "Library administration"
