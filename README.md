# bb_tech Library Management System

A modern library management system built with Django 6.0, enabling management of books, authors, genres, and user reservations.

## Table of Contents

- [Features](#features)
- [Technologies](#technologies)
- [Requirements](#requirements)
- [Installation](#installation)
  - [Method 1: Docker (Recommended)](#method-1-docker-recommended)
  - [Method 2: Local Installation](#method-2-local-installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [Project Structure](#project-structure)
- [Available Commands](#available-commands)
- [Testing](#testing)
- [API Endpoints](#api-endpoints)
- [Troubleshooting](#troubleshooting)
- [Production Deployment](#production-deployment)
- [License](#license)

## Features

- **Book Catalog** - browse, search, and filter books
- **Reservation System** - users can reserve available copies
- **Admin Panel** - manage books, authors, genres, and reservations
- **User Dashboard** - reservation history, active loans
- **Authentication** - registration, login, account management
- **Automatic Test Data Generation** - `seed_db` command
- **Responsive Interface** - works on mobile and desktop devices

## Technologies

- **Backend**: Python 3.13, Django 6.0
- **Database**: PostgreSQL 16 (production), SQLite (development)
- **Web Server**: Nginx (reverse proxy)
- **WSGI**: Gunicorn
- **Containerization**: Docker, Docker Compose
- **Frontend**: Django Templates, Bootstrap (built-in styles)
- **Other**: Pillow (images), Faker (test data), python-dotenv

## Requirements

### Docker (Recommended)
- Docker Engine 20.10+
- Docker Compose 2.0+

### Local Installation
- Python 3.13+
- PostgreSQL 16+ (optional, can use SQLite)
- pip 23+
- virtualenv (optional)

## Installation

### Method 1: Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone https://github.com/AllDev42/biblio_tech.git
   cd bb_tech
   ```

2. **Start the containers**
   ```bash
   docker-compose up --build
   ```

3. **Application is ready!**
   - Homepage: http://localhost
   - Admin panel: http://localhost/admin
   - Login: `admin` / Password: `admin123`

4. **(Optional) Load test data**
   ```bash
   docker-compose exec web python manage.py seed_db --books 50 --authors 20 --users 10
   ```

### Method 2: Local Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/AllDev42/biblio_tech.git
   cd bb_tech
   ```

2. **Create and activate virtual environment**
   ```bash
   # Windows
   python -m venv .venv
   .venv\Scripts\activate

   # Linux/Mac
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure database**

   Edit `bb_tech/settings.py` or create `.env` file:
   ```env
   # .env
   ENV_SECRET_KEY=your-secret-django-key
   DEBUG=True
   DATABASE_URL=postgresql://user:password@localhost:5432/bb_tech_db
   ```

   **For SQLite (development)** - leave default settings in `settings.py`

5. **Run migrations**
   ```bash
   python manage.py migrate
   ```

6. **Collect static files**
   ```bash
   python manage.py collectstatic --noinput
   ```

7. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

8. **(Optional) Load test data**
   ```bash
   python manage.py seed_db --books 50 --authors 20 --genres 12 --users 10
   ```

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Django
ENV_SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (optional, defaults to SQLite)
DATABASE_URL=postgresql://user:password@localhost:5432/bb_tech_db

# Email (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-password
```

### Database

**PostgreSQL (production):**
```python
# Already configured in docker-compose.yml:
# Database: bb_tech_db
# User: bb_tech_user
# Password: secure_password_123
```

**SQLite (development):**
```python
# Used by default in settings.py
# File: db.sqlite3 in root directory
```

## Running the Application

### With Docker

```bash
# Start all services
docker-compose up

# Start in detached mode
docker-compose up -d

# Stop services
docker-compose down

# Stop and remove volumes (deletes database!)
docker-compose down -v

# View logs
docker-compose logs -f web

# Restart specific service
docker-compose restart web
```

### Locally

```bash
# Run development server
python manage.py runserver

# Or with specific port
python manage.py runserver 0.0.0.0:8000
```

Application will be available at: **http://localhost:8000**

## Project Structure

```
bb_tech/
├── bb_tech/                    # Main project directory
│   ├── settings.py            # Django configuration
│   ├── urls.py                # Main URLs
│   └── wsgi.py                # WSGI config for Gunicorn
├── biblioteka/                 # Library application
│   ├── management/
│   │   └── commands/
│   │       └── seed_db.py     # Command to generate test data
│   ├── migrations/            # Database migrations
│   ├── templatetags/          # Custom template tags
│   ├── admin.py               # Admin panel configuration
│   ├── models.py              # Models: Book, Author, Genre, BookCopy, Reservation
│   ├── views.py               # Application views
│   ├── forms.py               # Forms
│   ├── urls.py                # Application URLs
│   └── tests.py               # Unit tests
├── templates/                  # HTML templates
├── static/                     # Static files (CSS, JS, images)
├── media/                      # Uploaded files (covers, photos)
├── nginx/                      # Nginx configuration
│   └── nginx.conf
├── Dockerfile                  # Docker image definition
├── docker-compose.yml          # Container orchestration
├── entrypoint.sh              # Container startup script
├── requirements.txt            # Python dependencies
├── manage.py                   # Django CLI
└── README.md                   # This file
```

## Available Commands

### Django Management Commands

```bash
# Database migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic

# Open Django shell
python manage.py shell

# Custom command: generate test data
python manage.py seed_db [options]

# Options for seed_db:
#   --authors N      Number of authors (default: 15)
#   --genres N       Number of genres (default: 10)
#   --books N        Number of books (default: 40)
#   --users N        Number of users (default: 5)
#   --flush          Delete all data before seeding
#   --no-covers      Skip downloading covers (faster)
#   --locale LOC     Faker locale (default: en_US)

# Examples:
python manage.py seed_db --books 100 --authors 30 --flush
python manage.py seed_db --no-covers  # Fast seeding without images
```

### Docker Commands

```bash
# Execute Django command in container
docker-compose exec web python manage.py [command]

# Examples:
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py seed_db --books 50

# Access PostgreSQL database
docker-compose exec db psql -U bb_tech_user -d bb_tech_db

# Open shell in container
docker-compose exec web bash

# Rebuild images
docker-compose build --no-cache

# View resource usage
docker-compose stats
```

## Testing

The project includes unit and integration tests.

```bash
# Run all tests
python manage.py test

# Test only biblioteka app
python manage.py test biblioteka

# Tests with more verbosity
python manage.py test -v 2

# Specific test class
python manage.py test biblioteka.tests.ModelTests

# Keep test database (faster on subsequent runs)
python manage.py test --keepdb

# With Docker
docker-compose exec web python manage.py test
```

### Test Coverage

Tests cover:
- ✅ Model creation (Book, Author, Genre, BookCopy, Reservation)
- ✅ Reservation business logic
- ✅ Public views (catalog, book details)
- ✅ Authentication and authorization
- ✅ Search and filtering
- ✅ User registration

## API Endpoints

### Public Pages

| URL | Description |
|-----|-------------|
| `/` | Homepage |
| `/biblioteka/` | Book catalog |
| `/biblioteka/book/<id>/` | Book details |
| `/register/` | User registration |
| `/login/` | Login |
| `/logout/` | Logout |

### Authenticated Pages

| URL | Description |
|-----|-------------|
| `/biblioteka/dashboard/` | User dashboard |
| `/biblioteka/reserve/<id>/` | Reserve book (POST) |
| `/biblioteka/cancel/<id>/` | Cancel reservation (POST) |

### Admin Panel

| URL | Description |
|-----|-------------|
| `/admin/` | Django admin panel |

## Troubleshooting

### Issue: `web` container won't start

**Solution:**
```bash
# Check logs
docker-compose logs web

# Ensure database is ready
docker-compose ps
```

### Issue: `format_html()` error in admin panel

**Cause:** `format_html()` requires placeholders.

**Solution:** Already fixed in `biblioteka/admin.py:148-156`

### Issue: Cover images not downloading in `seed_db`

**Solution:**
```bash
# Use --no-covers flag if network issues
python manage.py seed_db --no-covers

# Or check connection to dummyimage.com
```

### Issue: Migrations not working

**Solution:**
```bash
# Delete all migration files (WARNING: will lose data!)
find . -path "*/migrations/*.py" -not -name "__init__.py" -delete
python manage.py makemigrations
python manage.py migrate

# With Docker
docker-compose exec web python manage.py migrate --run-syncdb
```

### Issue: Permission error for `entrypoint.sh`

**Solution:**
```bash
# On Windows with Git Bash
git update-index --chmod=+x entrypoint.sh

# On Linux/Mac
chmod +x entrypoint.sh
```

### Issue: Port 80 already in use

**Solution:** Change port in `docker-compose.yml`:
```yaml
nginx:
  ports:
    - "8080:80"  # Use port 8080 instead of 80
```

## Production Deployment

### Pre-deployment Checklist

- [ ] Change `SECRET_KEY` to random, secure value
- [ ] Set `DEBUG=False` in `.env`
- [ ] Configure `ALLOWED_HOSTS` (production domains)
- [ ] Use strong passwords for PostgreSQL
- [ ] Configure SSL/HTTPS (Nginx + Let's Encrypt)
- [ ] Set up database backups
- [ ] Change default admin password
- [ ] Configure monitoring (optional)
- [ ] Configure email (SMTP)

### Generating SECRET_KEY

```python
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## License

This project is available under the MIT License.

## Authors

- **Marek Grzelak** - Educational library system project

## Contact

For questions or issues, please open an [issue on GitHub](https://github.com/your-repo/bb_tech/issues).
