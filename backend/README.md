# Advocates Complaints Commission - Case System (Step 1: Authentication)

## Run it (needs Python 3.12 or newer; run inside the backend folder)
    python -m venv venv
    venv\Scripts\activate            (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py test accounts   (expect: Ran 5 tests ... OK)
    python manage.py runserver

Admin: http://127.0.0.1:8000/admin/  (set each staff member's role here)

## How a request flows
URL (config/urls.py -> accounts/urls.py) -> view -> serializer -> model -> database -> JSON back

## Files, in the order to read them
1. accounts/models.py       User = Django's user plus email, phone, role
2. accounts/serializers.py  checks incoming data, hashes passwords, hides them in replies
3. accounts/views.py        register, login, logout, me
4. accounts/urls.py         maps addresses to views
5. config/settings.py       JWT, CORS, "locked by default" permissions, rate limit
6. accounts/tests.py        proof that the above works

## Endpoints (all under /api/auth/)
| Method | Path      | Send                              | Get back          |
|--------|-----------|-----------------------------------|-------------------|
| POST   | register/ | username, email, names, phone, password | the new user |
| POST   | login/    | username, password                | access + refresh  |
| POST   | refresh/  | refresh                           | new access        |
| POST   | logout/   | refresh (+ access token header)   | 204               |
| GET    | me/       | access token header               | your profile      |

Header format: Authorization: Bearer <access>

## Key ideas
- Access token: short-lived (15 min) proof of who you are.
- Refresh token: gets new access tokens. Logout blacklists it. An access token
  already issued still works until it expires (at most 15 minutes).
- Public sign-up always creates a complainant. Only an admin assigns staff roles.

## Not done yet
Email verification, password reset, production database and deployment.

## Plan (30 Nov - 10 Dec)
| Date      | Build |
|-----------|-------|
| 30 Nov    | Auth backend (done) |
| 1 Dec     | React: register, login, logout, protected pages (Bootstrap) |
| 2-3 Dec   | Complaints, evidence upload, role permissions, tracking |
| 4 Dec     | Assign investigators, schedule hearings, audit log |
| 5-6 Dec   | M-Pesa STK push (sandbox) and callback |
| 7 Dec     | AI complaint analysis, notifications |
| 8 Dec     | Reports dashboard |
| 9 Dec     | Deploy, test on phones |
| 10 Dec    | Rehearse the demo |
