# Charcha — Social Networking & Microblogging Platform

[![Live Demo](https://img.shields.io/badge/Live_Demo-Charcha-386760)](https://charcha-social-network.onrender.com)
![Tests](https://img.shields.io/badge/Tests-107_Passed-brightgreen)
![Database](https://img.shields.io/badge/Database-PostgreSQL-blue)

Charcha is a responsive, full-stack social networking and
microblogging application built with Django. It enables users
to share ideas, interact with content, build connections,
and participate in meaningful conversations.

The application features a premium glass-inspired interface,
optimized database queries, secure authentication,
and a production-oriented architecture.

## Project Highlights

- 107 automated test cases passed.
- 95.06% reduction in authenticated feed database queries.
- 94.20% reduction in guest feed database queries.
- 20 manual functionality checks passed.
- Responsive design verified across seven screen sizes.
- Environment-based security and database configuration.
- Production WSGI server integration.

## Features

### Authentication and Security

- User registration, login, and logout.
- Django password validation and hashing.
- CSRF protection.
- Ownership-based access control.
- Environment-based secret management.
- Production HTTPS and secure cookie configuration.

### Microblogging

- Create, edit, and delete tweets.
- Optional image attachments.
- 500-character tweet limit.
- Live character counter and progress bar.
- Automatic relative timestamps.
- Edited content indicators.
- Search tweets and users.
- Paginated feed with 12 tweets per page.

### Social Networking

- Like and unlike tweets.
- Create, edit, and delete comments.
- Nested comment replies.
- AJAX-based social interactions.
- Follow and unfollow users.
- Personalized following feed.
- Followers and following lists.

### User Profiles

- Public user profiles.
- Custom display names.
- Profile picture upload and removal.
- Personal biography with a live character counter.
- Followers, following, and tweet statistics.
- User-specific tweet history.

### UI/UX — Premium Glass Design

A modern, responsive interface focused on usability,
visual consistency, and user experience.

- Premium dark navy and teal visual theme.
- Glass-inspired interface components.
- Cinematic background artwork.
- Smooth hover effects and button animations.
- Responsive navigation and dashboard.
- Reduced-motion accessibility support.
- Mobile, tablet, laptop, and desktop layouts.

## Technology Stack

| Category | Technologies |
|----------|--------------|
| Programming Language | Python, JavaScript |
| Backend | Django |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript |
| Database | SQLite, PostgreSQL support |
| Database Access | Django ORM |
| Authentication | Django Authentication |
| Asynchronous Interactions | AJAX, Fetch API, JSON |
| Image Handling | Pillow |
| Production Server | Gunicorn |
| Static File Management | WhiteNoise |
| Environment Management | python-dotenv |
| PostgreSQL Driver | Psycopg |
| Testing | Django Test Framework |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Client Browser] --> B[Django Templates and JavaScript]
    B --> C[Django URL Routing]
    C --> D[Views and Authentication]
    D --> E[Django ORM]
    E --> F[SQLite - Local Development]
    E --> G[PostgreSQL - Production Configuration]
    D --> H[Media Storage]
    C --> I[Static Assets]
    I --> J[WhiteNoise]
```

The production configuration uses Gunicorn as the WSGI
application server and WhiteNoise for static file delivery.

## Database Design

The application uses relational database models to manage
users, profiles, tweets, comments, and social connections.

| Model | Responsibility |
|-------|----------------|
| User | Authentication and account information |
| Profile | Display name, biography, and profile picture |
| Tweet | User-generated posts and optional images |
| Comment | Comments and nested replies |
| Follow | Follower and following relationships |
| Tweet Likes | Many-to-many user interactions |

## Performance Optimization

The application was optimized to address repeated database
queries caused by related-object retrieval.

### Optimization Techniques

- Django ORM select_related().
- Django ORM prefetch_related().
- Bulk retrieval of related records.
- In-memory nested comment hierarchy.
- Pagination-based feed retrieval.

### Measured Results

| View | Before | After | Query Reduction |
|------|--------|-------|-----------------|
| Guest Feed | 69 | 4 | 94.20% |
| Authenticated Feed | 81 | 4 | 95.06% |
| Following Feed | 1 | 1 | 0% |
| User Profile | 9 | 9 | 0% |
| Combined Measurements | 160 | 18 | 88.75% |

Measurements were collected using Django's
CaptureQueriesContext with the same local dataset of
4 users, 13 tweets, and 3 comments.

These results represent database query-count reductions,
not production load-testing or page-latency measurements.

## Testing and Quality Assurance

The application passed 107 automated tests covering:

- Authentication and registration.
- Tweet CRUD operations.
- Ownership and access restrictions.
- Search functionality.
- Character-limit validation.
- Likes and unlikes.
- Comments and nested replies.
- User profiles.
- Follow and unfollow.
- Personalized feeds.
- Pagination.
- Timestamp functionality.

Additional manual functionality and responsive UI testing
were performed.

### Automated Test Results

- Total tests: 107
- Passed: 107
- Failed: 0
- Execution time: 22.818 seconds
- Last verified: December 14, 2026
- Environment: Local development

### Run Automated Tests

```bash
python manage.py test
```

### Run Django System Check

```bash
python manage.py check
```

## Project Structure

```text
tweetKre/
├── tweet/
│   ├── migrations/
│   ├── templates/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   └── tests.py
├── tweetKre/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── templates/
│   ├── registration/
│   └── layout.html
├── static/
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Local Installation and Setup

### 1. Prerequisites

- Python
- pip
- Git

The application has been tested locally with Python 3.14.7.

### 2. Clone the Repository

Clone this repository using the GitHub Code button,
then open the cloned directory in your terminal.

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on macOS or Linux:

```bash
source .venv/bin/activate
```

Activate on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure Environment Variables

For a fresh installation, create a local environment file:

```bash
cp .env.example .env
```

Generate a secure Django secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Replace the placeholder DJANGO_SECRET_KEY value in the
.env file with the generated key.

Never commit the actual .env file to GitHub.

### 6. Apply Database Migrations

```bash
python manage.py migrate
```

### 7. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### 8. Start the Development Server

```bash
python manage.py runserver
```

Open the application:

http://127.0.0.1:8000/tweet/

### 9. Optional: Create an Admin Account

```bash
python manage.py createsuperuser
```

Django Admin:

http://127.0.0.1:8000/admin/

## Environment Variables

| Variable | Purpose |
|----------|---------|
| DJANGO_SECRET_KEY | Django cryptographic secret |
| DJANGO_DEBUG | Development or production mode |
| DJANGO_ALLOWED_HOSTS | Permitted hostnames |
| DJANGO_CSRF_TRUSTED_ORIGINS | Trusted request origins |
| DATABASE_URL | PostgreSQL connection URL |
| DJANGO_MEDIA_ROOT | Configurable media storage path |
| DJANGO_HSTS_SECONDS | HSTS security policy duration |

SQLite is used for local development when DATABASE_URL
is not configured.

## Production Preparation

The application includes:

- Gunicorn WSGI server integration.
- WhiteNoise static file compression and caching.
- Environment-based PostgreSQL configuration.
- Secure cookie settings.
- HTTPS redirect configuration.
- Configurable HSTS policy.
- Sensitive file exclusion through .gitignore.

Production database connectivity, persistent media storage,
hosting-specific HTTPS settings, and email delivery require
configuration on the selected hosting platform.

## Future Enhancements

- Real-time notifications.
- Password reset through email.
- Bookmarks and saved tweets.
- Retweets and reposts.
- Continuous integration and deployment.
- Production load testing.


## Deployment Status

The application is successfully deployed and publicly accessible.

- **Live Website:** [Charcha](https://charcha-social-network.onrender.com)
- **Application Hosting:** Render
- **Production Database:** Neon PostgreSQL
- **Cloud Media Storage:** Neon S3-compatible Object Storage
- **Production Server:** Gunicorn
- **Static File Management:** WhiteNoise

### Deployment Verification

- 107 automated regression tests passed.
- Production database connectivity verified.
- Persistent cloud image storage verified.
- Data persistence after redeployment verified.
- Live functionality testing completed.
- HTTPS, HSTS, CSRF and secure session cookies verified.

Note: The free Render instance may experience an initial
loading delay after periods of inactivity.

## Developer

**Gaurav Mishra**

B.Tech in Computer Science and Engineering, 2026

Interested in Full-Stack Development, Software Engineering,
Backend Development, and AI-enabled Applications.

---

Charcha — A space for every voice. Made for connection.

Designed and Developed by Gaurav Mishra.
