# KaziFlex frontend (React)

This is the website people see: visitors, workers, employers and the administrator.
It is a **page-for-page port of your Django templates**:

- your `kaziflex.css` is copied **unchanged** (`src/styles/kaziflex.css`, byte-for-byte identical);
- Bootstrap 5.3.7 and Bootstrap Icons 1.13.1 (the same versions your `base.html` loaded) and Inter from Google Fonts;
- every page keeps the same HTML structure and class names, so the look does not change;
- all data comes from the Django REST API in **kaziflex_backend**. This project has no database and no business rules.

```
this project (React)  --- fetch("/api/...") --->  kaziflex_backend (Django REST API)  --->  database
```

## Run it (start the backend first)
```
# 1. in kaziflex_backend:   python manage.py migrate    then    python manage.py runserver     (http://127.0.0.1:8000)
# 2. here:
npm install
npm run dev          # open http://localhost:5173
```
`vite.config.js` forwards `/api`, `/media`, `/static` and `/django-admin` to Django (port 8000), so there is no CORS setup.
Log in with the same phone numbers and passwords you used on the old website.

## Which template became which page
| Django template | React file |
|---|---|
| `base.html`, `includes/navbar.html`, `includes/footer.html` | `components/Layouts.jsx` (`PublicLayout`) |
| `portal_base.html`, `includes/sidebar.html`, `includes/portal_topbar.html` | `components/Layouts.jsx` (`PortalLayout`) |
| `includes/messages.html` | `flash.jsx` + `Messages` in `components/common.jsx` |
| `includes/job_card.html`, `share_platform.html` | `components/JobCard.jsx`, `components/SharePlatform.jsx` |
| `includes/stat_card / status_filter / pagination.html`, `logo.html` | `components/common.jsx` |
| `accounts/form_page.html` (generic form) | `components/forms.jsx` |
| `core/home.html` | `pages/Home.jsx` |
| `jobs/job_list.html`, `jobs/job_detail.html` | `pages/JobList.jsx`, `pages/JobDetail.jsx` |
| login, register, worker and employer profile (all use `form_page.html`) | `pages/AuthPages.jsx`, `pages/Profile.jsx` |
| `accounts/notifications.html`, `worker_detail.html` | `pages/Notifications.jsx`, `pages/WorkerDetail.jsx` |
| `jobs/worker/dashboard.html`, `my_jobs.html` | `pages/worker/Dashboard.jsx`, `MyJobs.jsx` |
| `jobs/employer/*.html` | `pages/employer/Dashboard, MyJobs, JobForm, ConfirmJob, Applicants, FindWorkers.jsx` |
| `workforce/workforce.html`, `attendance.html` | `pages/employer/Workforce.jsx`, `Attendance.jsx` |
| payment and rating forms | `pages/employer/RecordPayment.jsx`, `pages/Rate.jsx` |
| `billing/plans.html` | `pages/employer/Subscription.jsx` |
| complaint form | `pages/Complaint.jsx` |
| `core/admin/dashboard, users, jobs, subscriptions, complaints.html` | `pages/admin/*.jsx` |

(`core/admin/plans.html` had no URL pointing at it, so it was not ported.)

## How the pieces work
- `src/api.js`: the one function every page uses to call Django. It adds the login token and turns errors into readable messages.
- `src/auth.jsx`: who is logged in. `RequireRole` in `Layouts.jsx` does what `@worker_required` / `@employer_required` did.
- `src/App.jsx`: every page address. They are the **same addresses as your Django URLs** (`/jobs/5`, `/employer/jobs/5/applicants`, `/portal/users`), so the links saved inside notifications still open the right page.
- `src/format.js`: JavaScript versions of the Django filters the templates used (`date`, `floatformat`, `intcomma`, `naturaltime`, `pluralize`...).
- `src/hooks.js`: `useApi(path)` loads data; `useTitle(...)` sets the page title.

## Changes made after the port (all in `src/styles/overrides.css` and three small components)
`kaziflex.css` is still byte-for-byte your original. These changes live in `overrides.css`, which loads after it; delete a block there to undo it.
- **Full-width pages:** Bootstrap's `.container` stopped at 1320px and sat in the middle. It now stretches across the page (with side padding that grows with the screen, capped at 1920px), so the hero, trust bar and every section fill the width.
- **Share star:** the big "Know someone who needs work or workers?" section is gone from the home page and the worker dashboard. A small orange "Share KaziFlex" button (`components/ShareFab.jsx`) floats at the bottom right; clicking it opens WhatsApp, Facebook, X, Telegram, SMS, e-mail, copy link.
- **Lists stay short:** `components/ShowMore.jsx` shows the first few items and hides the rest behind a "Show N more" button. Used for home categories (10) and featured jobs (3), the worker dashboard lists (3 each), the notifications page (10), the employer "Recent applicants" (4) and the admin "Recent activity" (4). Change the `limit` number to show more or fewer.

- **Colours (round 2):** the sidebar is now a blue gradient with yellow icons and an orange selected item (it was near-black navy with white text and a blue highlight); filter chips, tabs (My Jobs, Workforce/Payments/Attendance) and link titles are soft blue with a solid-blue or orange hover instead of dark-on-white.
- **Employer dashboard:** the "Grow your business with KaziFlex" banner is pinned to the bottom of the page (`.dash-page` in `overrides.css`).
- **Home page colours ("navy and sunrise"):** built only from the colours the worker, employer and admin pages already use: deep navy with a warm orange glow in the hero (the photo now spans the full width), and sections that move gently between white, warm cream (#FFF8EE) and the portal's soft grey (#F6F8FC). No more bright blue or pale-blue bands. Hero and final buttons are orange + white-outline.

- **Round 4 fixes:** the hero is taller and shows the photo from the top (heads are no longer cut off); the "How KaziFlex works" rows are one fixed height so both columns line up; the worker dashboard's "Jobs for you" is a grid with three jobs per row.

## Small, unavoidable differences from the Django version
- A small spinner shows for a moment while a page loads its data (Django sent pages already filled in).
- Messages such as "Your profile has been saved." use the same alert markup, but are shown by React (`flash("success", "...")`).
- Pages that Django built with a form POST now call the API, then show the same message.

## Build for deployment
```
npm run build        # creates dist/ : plain files you can host anywhere
```
Host `dist/` with any web server and send `/api`, `/media` and `/static` to the Django backend (or use one domain with nginx).
If the two live on different domains, add `django-cors-headers` to the backend and set the API address in `src/api.js` (`BASE`).
