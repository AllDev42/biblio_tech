"""Unit tests for the biblioteka app.

Covers: model creation, reservation business rules, view status codes,
authentication enforcement.
"""
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from biblioteka.models import Author, Book, BookCopy, Genre, Reservation


# ---------------------------------------------------------------------------
# Fixtures helper
# ---------------------------------------------------------------------------

def make_book(title="Test Book", isbn="9780000000001", with_copies=1):
    author = Author.objects.create(first_name="Jane", last_name="Doe")
    genre = Genre.objects.create(name=f"Genre-{isbn}", slug=f"genre-{isbn}")
    book = Book.objects.create(title=title, isbn=isbn, language="English")
    book.authors.add(author)
    book.genres.add(genre)
    for i in range(with_copies):
        BookCopy.objects.create(book=book, inventory_id=f"{isbn}-{i+1}")
    return book


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

class ModelTests(TestCase):
    def test_models_create_correctly(self):
        book = make_book()
        self.assertEqual(str(book), "Test Book")
        self.assertEqual(book.authors.count(), 1)
        self.assertEqual(book.genres.count(), 1)
        self.assertEqual(book.copies.count(), 1)
        self.assertTrue(book.is_available())
        self.assertEqual(book.available_count(), 1)

    def test_author_full_name(self):
        a = Author.objects.create(first_name="Olga", last_name="Tokarczuk")
        self.assertEqual(a.full_name, "Olga Tokarczuk")
        self.assertEqual(str(a), "Olga Tokarczuk")

    def test_reservation_default_due_is_two_weeks(self):
        book = make_book(isbn="9780000000002")
        copy = book.copies.first()
        user = User.objects.create_user("u1", password="pw")
        before = timezone.now()
        r = Reservation.objects.create(user=user, copy=copy)
        after = timezone.now()
        delta = r.due_at - r.reserved_at
        # Should be approximately 14 days (allow tiny clock skew).
        self.assertAlmostEqual(delta.total_seconds(),
                               timedelta(days=14).total_seconds(),
                               delta=10)
        self.assertGreaterEqual(r.due_at, before + timedelta(days=14) - timedelta(seconds=10))
        self.assertLessEqual(r.due_at, after + timedelta(days=14) + timedelta(seconds=10))

    def test_reservation_blocks_unavailable_copy(self):
        book = make_book(isbn="9780000000003", with_copies=1)
        copy = book.copies.first()
        u1 = User.objects.create_user("u_a", password="pw")
        u2 = User.objects.create_user("u_b", password="pw")
        Reservation.objects.create(user=u1, copy=copy)
        # Book has 0 available now
        self.assertEqual(book.available_count(), 0)
        self.assertFalse(book.is_available())
        # The unique constraint should reject a second active reservation
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Reservation.objects.create(user=u2, copy=copy)

    def test_reservation_returned_frees_copy(self):
        book = make_book(isbn="9780000000004", with_copies=1)
        copy = book.copies.first()
        user = User.objects.create_user("u_c", password="pw")
        r = Reservation.objects.create(user=user, copy=copy)
        r.mark_returned()
        self.assertFalse(copy.is_reserved())
        self.assertTrue(book.is_available())


# ---------------------------------------------------------------------------
# View tests
# ---------------------------------------------------------------------------

class PublicViewTests(TestCase):
    def setUp(self):
        self.book = make_book(isbn="9780000000010")
        self.client = Client()

    def test_catalog_returns_200(self):
        response = self.client.get(reverse("biblioteka:catalog"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.book.title)

    def test_book_detail_returns_200(self):
        response = self.client.get(
            reverse("biblioteka:book_detail", args=[self.book.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.book.title)

    def test_book_detail_404_for_unknown(self):
        response = self.client.get(
            reverse("biblioteka:book_detail", args=[99999])
        )
        self.assertEqual(response.status_code, 404)

    def test_catalog_search_filters(self):
        make_book(title="Another Story", isbn="9780000000011")
        response = self.client.get(
            reverse("biblioteka:catalog"), {"q": "Another"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Another Story")
        self.assertNotContains(response, "Test Book")


class AuthRequiredTests(TestCase):
    def setUp(self):
        self.book = make_book(isbn="9780000000020")
        self.user = User.objects.create_user("alice", password="hunter2!")
        self.client = Client()

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("biblioteka:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_reserve_requires_login(self):
        url = reverse("biblioteka:reserve_book", args=[self.book.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_authenticated_user_can_reserve(self):
        self.client.login(username="alice", password="hunter2!")
        url = reverse("biblioteka:reserve_book", args=[self.book.pk])
        response = self.client.post(url)
        self.assertRedirects(response, reverse("biblioteka:dashboard"))
        self.assertEqual(
            Reservation.objects.filter(user=self.user, status="active").count(), 1
        )

    def test_authenticated_dashboard_returns_200(self):
        self.client.login(username="alice", password="hunter2!")
        response = self.client.get(reverse("biblioteka:dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_cannot_reserve_when_no_copies_available(self):
        # Reserve the only copy first
        self.client.login(username="alice", password="hunter2!")
        url = reverse("biblioteka:reserve_book", args=[self.book.pk])
        self.client.post(url)
        # Try to reserve again -> redirected to detail with error message
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(
            reverse("biblioteka:book_detail", args=[self.book.pk]),
            response.url,
        )


class RegistrationTests(TestCase):
    def test_register_view_get(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)

    def test_register_creates_user(self):
        data = {
            "username": "newbie",
            "email": "newbie@example.com",
            "first_name": "New",
            "last_name": "Bie",
            "password1": "complexpass!42",
            "password2": "complexpass!42",
        }
        response = self.client.post(reverse("register"), data)
        self.assertEqual(response.status_code, 302)  # redirect to login
        self.assertTrue(User.objects.filter(username="newbie").exists())
