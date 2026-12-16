# SaaS Starter

The open-source Django starter kit for building SaaS applications. Auth, payments, dashboard, and deployment — all wired up.

<div align="center">
  <img src="https://img.shields.io/badge/Django-%3E%3D6.0%2C%3C6.2-092E20?style=for-the-badge&logo=django&logoColor=white" alt="Django >=6.0,<6.2"/>
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12+"/>
  <img src="https://img.shields.io/badge/Tailwind_CSS-CDN-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white" alt="Tailwind CSS"/>
  <img src="https://img.shields.io/badge/Stripe-Payments-6772E5?style=for-the-badge&logo=stripe&logoColor=white" alt="Stripe"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge" alt="License: MIT"/>
</div>

---

## What this is

A small, finished SaaS starter. Sign up, log in, land on a dashboard, pay with a
card, and manage team.

Everything below works out of the box.

- **Custom user model** — email-only login, no username
- **Authentication** — signup, login, email verification, password reset (django-allauth), 21 styled templates
- **Stripe subscriptions** — Payment Methods API, pinned API version, signed webhook, subscription status on the user
- **Subscription plans** — admin-managed plans with trial support
- **Security headers** — HSTS, SSL redirect, secure cookies (auto-enabled in production)
- **PostgreSQL support** — `DATABASE_URL` with SQLite fallback
- **Static files** — WhiteNoise, no nginx needed
- **Deployment** — Gunicorn + Procfile, ready for Railway/Heroku/VPS
- **Linting** — Ruff with Django-specific rules
- **Tests** — landing pages, auth, dashboard, models, Stripe checkout and webhook
- **Seed data** — one command to populate demo data

## Tech stack

| Layer        | Technology                            |
| ------------ | ------------------------------------- |
| Backend      | Django >=6.0,<6.2, Python 3.12+       |
| Payments     | Stripe SDK 15.x (Payment Methods API) |
| Frontend     | React, Tailwind CSS (CDN), Astryx     |
| Database     | SQLite (dev) / PostgreSQL (prod)      |
| Static files | WhiteNoise                            |
| Server       | Gunicorn                              |
| Linting      | Ruff                                  |

## Quick start

Requires **Python 3.12+**. On Debian or Ubuntu you also need the venv package,
or `make install` fails with `ensurepip is not available`:

```bash
sudo apt install python3.12-venv
```

```bash
git clone https://github.com/eriktaveras/django-saas-boilerplate.git
cd django-saas-boilerplate
make install
cp .env.example .env
make migrate
make run
```

```bash
stripe listen --all-snapshot --forward-to http://127.0.0.1:8000/api/accounts/stripe-webhook
```
