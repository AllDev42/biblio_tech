#!/bin/bash

# Skrypt entrypoint dla kontenera Django

set -e

echo "Waiting for PostgreSQL..."
while ! pg_isready -h db -p 5432 -U bb_tech_user; do
  sleep 1
done
echo "PostgreSQL is ready!"

# Wykonaj migracje
echo "Running migrations..."
python manage.py migrate --noinput

# Zbierz pliki statyczne
echo "Collecting static files..."
python manage.py collectstatic --noinput --clear

# Stwórz superusera jeśli nie istnieje (opcjonalnie)
echo "Creating superuser if not exists..."
python manage.py shell << END
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('Superuser created: admin / admin123')
else:
    print('Superuser already exists')
END

# Załaduj dane testowe (opcjonalnie - odkomentuj jeśli chcesz)
 echo "Seeding database..."
 python manage.py seed_db --books 30 --authors 15 --genres 10 --users 5

echo "Starting application..."
exec "$@"
