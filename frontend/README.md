# HakiTrack - React screens (Step 2)

Needs Node.js 22 (LTS) or newer. You need TWO terminals running at once.

Terminal 1 (backend folder, venv active):   python manage.py runserver
Terminal 2 (frontend folder):               npm install
                                            npm run dev

Open http://localhost:5173  (use "localhost", not 127.0.0.1, or Django blocks the request)

## Read in this order
1. src/main.jsx         starts React, wraps the app in the router and AuthProvider
2. src/App.jsx          routes, navbar, protected pages
3. src/api.js           every request to Django; adds the token; refreshes it
4. src/AuthContext.jsx  who is logged in; login and logout
5. src/pages/           Register, Login, Dashboard

## Login, step by step
Login.jsx submit -> AuthContext.login -> POST /api/auth/login/ -> tokens saved
-> GET /api/auth/me/ -> user stored in context -> App re-renders -> dashboard
