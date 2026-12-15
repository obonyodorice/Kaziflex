<h1 align="center">KaziFlex</h1>
<p align="center"><b>Work · Hire · Grow</b></p>
<p align="center">
  A platform that connects people who need casual workers with people looking for casual work in Kenya.<br>
  Employers post jobs, choose workers, confirm attendance and pay wages through M-Pesa.
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Django-REST-092E20?logo=django&logoColor=white" alt="Django">
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white" alt="Vite">
  <img src="https://img.shields.io/badge/M--Pesa-Daraja-4CAF50" alt="M-Pesa Daraja">
</p>


## Features

| 👷 Workers | 🏢 Employers | 🛡️ Admins |
|---|---|---|
| Find and apply for jobs | Post jobs and review applicants | Verify National ID photos |
| See days worked, paid and owed | Mark attendance for each day | Approve or remove jobs |
| Build a profile and get verified | Pay wages by M-Pesa or record cash | Manage subscriptions |
| Get notifications and ratings | Rate workers and view payment history | Handle complaints |

**Jobs and wages**

- Pay per **hour, day or week**, with an optional last work day for multi-day jobs.
- Each job shows its working days and when workers are paid (daily, weekly or at the end).
- Wages are calculated from every day marked **Present**. Weekly pay = weekly rate × days present ÷ working days.
- Days that are still unmarked are highlighted and are not counted in pay.

**ID verification:** workers and both employer types enter an ID number and upload a photo. The photo is stored privately and approved by an admin.

### Two employer experiences, one account system

| 🧑 One-time / occasional | 🏭 Regular / business |
|---|---|
| Simple job list and short job form | Full dashboard and navigation |
| One page per job for attendance and pay | Workforce, attendance and payment pages |

Employers choose at registration and can switch in their profile at any time without losing any records.

### Pricing

Defaults, editable in the admin:

| Pay per job (first posting free) | Fee |
|---|---|
| 1–2 workers | KES 100 |
| 3–5 workers | KES 200 |
| 6–10 workers | KES 350 |
| 11 or more | KES 500 |

| Subscription (30 days) | Price | Postings |
|---|---|---|
| Basic | KES 299 | 10 |
| Business | KES 999 | Unlimited |

Wages are separate and never part of any fee.

---

## How payments work

| Payment | Method |
|---|---|
| Job posting fee | STK Push |
| Subscription | STK Push |
| Worker wages | STK Push from the employer, then B2C to the worker |

**STK Push** (fees and subscriptions): the employer enters a phone number and gets a PIN prompt. Daraja sends the result to KaziFlex, and on success the job is published or the plan activated.

**Wages: STK Push, then B2C**

```
Employer taps Pay
      |
      v
KaziFlex --- STK Push ---> Daraja --- PIN prompt ---> Employer's phone
      ^                                                      |
      |<------------- STK callback (paid) <------------------+
      |
      +--- B2C request ---> Daraja ---> money sent to Worker's phone
      ^                         |
      |<--- B2C callback -------+
      |
      v
Payment recorded; employer and worker notified
```

| Status | Meaning |
|---|---|
| Pending | Waiting for M-Pesa to confirm |
| Successful | Confirmed. For wages, the money has reached the worker |
| Failed | The payment failed or was not confirmed |

- If no B2C result arrives within 3 minutes, it shows Failed and the employer can retry without paying again.
- A new payment is refused while an earlier one is still pending, to prevent double payment.
- Callbacks: `POST /api/billing/mpesa/callback/<id>/` (STK) and `POST /api/billing/mpesa/payout/<id>/` (B2C). They need a public HTTPS address, so **ngrok must be running** or B2C stays on "Sending to worker".

> **Sandbox:** no real money moves. B2C goes to `MPESA_SANDBOX_PAYOUT_PHONE` if set, otherwise to the worker's number. B2C has a KES 10 minimum.

---

## Setup

Requires Python 3.10+, Node 18+ and ngrok.

**1. Backend**

```bash
cd kaziflex_backend
python -m venv venv
source venv/Scripts/activate           # Windows (Git Bash). PowerShell: venv\Scripts\Activate.ps1. Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_kaziflex         # categories, fee bands, plans
python manage.py createsuperuser       # becomes an admin. Use your phone number as the username so you can log in with it
python manage.py runserver
```

**2. Frontend** (new terminal)

```bash
cd kaziflex_frontend
npm install
npm run dev                            # http://localhost:5173
```

**3. M-Pesa callbacks** (new terminal)

```bash
ngrok http 8000
```

<details>
<summary><b>Environment variables (<code>kaziflex_backend/.env</code>)</b></summary>

<br>

Never commit this file. Restart Django after changing it.

```
MPESA_CALLBACK_BASE_URL=https://your-address.ngrok-free.dev
MPESA_CONSUMER_KEY=...
MPESA_CONSUMER_SECRET=...
MPESA_SHORTCODE=174379
MPESA_PASSKEY=...
MPESA_B2C_SHORTCODE=...
MPESA_INITIATOR_USERNAME=testapi
MPESA_INITIATOR_PASSWORD=...
MPESA_SECURITY_CREDENTIAL=...
MPESA_SANDBOX_PAYOUT_PHONE=254708374149   # sandbox only
```

See `kaziflex_backend/MPESA_SETUP.md` for the B2C certificate and credentials.

</details>

---

## Demo data

```bash
python manage.py seed_kaziflex --demo           # add sample data
python manage.py seed_kaziflex --demo --reset   # recreate the sample jobs
```

Password for all demo accounts: `demo1234` (local testing only).

| Phone | Role |
|---|---|
| `0700000001` | Business employer |
| `0700000010` | One-time employer |
| `0700000002` to `0700000005` | Workers |

Each employer gets 4 jobs: 2 already started (unmarked days and unpaid wages, for testing attendance and payment) and 2 upcoming with applicants.

## Tests

```bash
python manage.py test
```

---

## Before you push to GitHub

- [ ] Add a root `.gitignore` with: `venv/`, `__pycache__/`, `.env`, `db.sqlite3`, `private_media/`, `media/`, `node_modules/`, `dist/`. `private_media/` holds ID photos.
- [ ] `config/settings.py` has sandbox M-Pesa keys written in as defaults. Move them to `.env` and regenerate any key that has been shared.

## Going live

Get Safaricom production approval for STK Push and B2C, use production credentials, change the Daraja URL in `billing/daraja.py`, replace ngrok with a permanent HTTPS address, **leave `MPESA_SANDBOX_PAYOUT_PHONE` empty**, and set `DEBUG = False` with a strong `SECRET_KEY`.
