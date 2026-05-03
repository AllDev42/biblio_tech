"""
seed_db - populate the database with realistic test data using Faker.

Usage:
    python manage.py seed_db
    python manage.py seed_db --books 50 --authors 20 --genres 10 --users 8 --flush
"""
from __future__ import annotations

import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

try:
    from faker import Faker
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Faker is required for seed_db. Install with: pip install Faker"
    ) from exc

from biblioteka.models import Author, Book, BookCopy, Genre, Reservation


GENRES_BASE = [
    "Science Fiction", "Fantasy", "Mystery", "Thriller", "Romance",
    "Historical Fiction", "Biography", "Philosophy", "Poetry",
    "Young Adult", "Horror", "Non-fiction", "Adventure", "Drama",
]


class Command(BaseCommand):
    help = "Seed the database with realistic library data using Faker."

    def add_arguments(self, parser):
        parser.add_argument("--authors", type=int, default=15)
        parser.add_argument("--genres", type=int, default=10)
        parser.add_argument("--books", type=int, default=40)
        parser.add_argument("--users", type=int, default=5)
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete all existing library data first.",
        )
        parser.add_argument("--locale", default="en_US")

    @transaction.atomic
    def handle(self, *args, **opts):
        fake = Faker(opts["locale"])
        Faker.seed(42)
        random.seed(42)

        if opts["flush"]:
            self.stdout.write(self.style.WARNING("Flushing library data…"))
            Reservation.objects.all().delete()
            BookCopy.objects.all().delete()
            Book.objects.all().delete()
            Author.objects.all().delete()
            Genre.objects.all().delete()

        # ---- Genres -------------------------------------------------------
        target_genres = GENRES_BASE[: opts["genres"]]
        genres: list[Genre] = []
        for name in target_genres:
            g, _ = Genre.objects.get_or_create(
                slug=slugify(name),
                defaults={"name": name, "description": fake.sentence()},
            )
            genres.append(g)
        self.stdout.write(self.style.SUCCESS(f"Genres ready: {len(genres)}"))

        # ---- Authors ------------------------------------------------------
        authors: list[Author] = list(Author.objects.all())
        needed = max(0, opts["authors"] - len(authors))
        for _ in range(needed):
            authors.append(
                Author.objects.create(
                    first_name=fake.first_name(),
                    last_name=fake.last_name(),
                    birth_date=fake.date_of_birth(minimum_age=25, maximum_age=90),
                    biography=fake.paragraph(nb_sentences=4),
                )
            )
        self.stdout.write(self.style.SUCCESS(f"Authors ready: {len(authors)}"))

        # ---- Books --------------------------------------------------------
        existing_books = Book.objects.count()
        to_create = max(0, opts["books"] - existing_books)
        new_books: list[Book] = []
        for _ in range(to_create):
            title = fake.sentence(nb_words=random.randint(2, 5)).rstrip(".")
            isbn = fake.unique.isbn13()
            book = Book.objects.create(
                title=title,
                summary=fake.paragraph(nb_sentences=6),
                isbn=isbn,
                published_year=random.randint(1950, timezone.now().year),
                publisher=fake.company(),
                pages=random.randint(80, 900),
                language=random.choice(["English", "Polish", "German", "French"]),
            )
            book.authors.set(random.sample(authors, k=random.randint(1, 2)))
            book.genres.set(random.sample(genres, k=random.randint(1, 3)))
            new_books.append(book)

        all_books = list(Book.objects.all())
        self.stdout.write(self.style.SUCCESS(
            f"Books ready: {len(all_books)} ({len(new_books)} new)"
        ))

        # ---- Copies -------------------------------------------------------
        copy_total = 0
        for book in all_books:
            existing = book.copies.count()
            target = random.randint(1, 4)
            for i in range(existing, target):
                BookCopy.objects.create(
                    book=book,
                    inventory_id=f"BK-{book.pk:04d}-{i+1:02d}",
                    condition=random.choice(
                        [c[0] for c in BookCopy.Condition.choices]
                    ),
                    acquired_on=fake.date_between(start_date="-5y", end_date="today"),
                )
                copy_total += 1
        self.stdout.write(self.style.SUCCESS(
            f"Created {copy_total} new physical copies"
        ))

        # ---- Users --------------------------------------------------------
        users = list(User.objects.filter(is_superuser=False))
        needed_users = max(0, opts["users"] - len(users))
        for _ in range(needed_users):
            uname = fake.unique.user_name()
            user = User.objects.create_user(
                username=uname,
                email=fake.email(),
                password="test1234!",
                first_name=fake.first_name(),
                last_name=fake.last_name(),
            )
            users.append(user)
        self.stdout.write(self.style.SUCCESS(
            f"Users ready: {len(users)} (regular). Demo password: test1234!"
        ))

        # ---- Demo reservations -------------------------------------------
        reservation_count = 0
        if users:
            free_copies = list(
                BookCopy.objects.exclude(
                    reservations__status=Reservation.Status.ACTIVE
                )
            )
            random.shuffle(free_copies)
            sample = free_copies[: min(len(free_copies), len(users) * 2)]
            for copy in sample[: len(sample) // 2]:
                # Active reservation
                reserved = timezone.now() - timedelta(days=random.randint(0, 5))
                Reservation.objects.create(
                    user=random.choice(users),
                    copy=copy,
                    reserved_at=reserved,
                    due_at=reserved + timedelta(days=14),
                    status=Reservation.Status.ACTIVE,
                )
                reservation_count += 1
            for copy in sample[len(sample) // 2:]:
                # History (already returned)
                reserved = timezone.now() - timedelta(days=random.randint(40, 200))
                returned = reserved + timedelta(days=random.randint(2, 14))
                Reservation.objects.create(
                    user=random.choice(users),
                    copy=copy,
                    reserved_at=reserved,
                    due_at=reserved + timedelta(days=14),
                    returned_at=returned,
                    status=Reservation.Status.RETURNED,
                )
                reservation_count += 1
        self.stdout.write(self.style.SUCCESS(
            f"Reservations ready: created {reservation_count}"
        ))

        self.stdout.write(self.style.SUCCESS("\n✓ Database seeded."))
        self.stdout.write(
            "Tip: create a superuser with "
            "`python manage.py createsuperuser` to access /admin/."
        )
