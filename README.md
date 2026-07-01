# Subscription Lifecycle Management Platform

A full-stack multi-tenant subscription management system where businesses can create custom subscription plans and customers can purchase, manage, renew, upgrade, or cancel subscriptions through a unified platform.

Built as a production-style SaaS backend system with secure authentication, tenant isolation, lifecycle automation, and role-based dashboards.

---

## Project Overview

This platform simulates how real-world subscription businesses (gyms, edtech platforms, OTT services, wellness providers, etc.) manage their subscription lifecycle.

Two user roles exist:

### Business Owners
Businesses can:
- Register on the platform
- Create and manage custom subscription plans
- Configure pricing, duration, discounts, and plan features
- View customer base and active subscriptions
- Track invoices and revenue summaries

### Customers
Customers can:
- Browse available businesses
- View public subscription catalogs
- Purchase subscription plans
- Manage multiple subscriptions across different businesses
- Enable/disable auto-renew
- Schedule plan changes
- Cancel subscriptions

---

## Core Features

### Authentication & Security
- JWT Authentication (Access + Refresh Tokens)
- Refresh token stored in HttpOnly cookies
- Role-based authorization
- Protected routes for business and customer dashboards

### Multi-Tenant Architecture
- Strong tenant isolation between businesses
- Business users only access their own customers, plans, and subscriptions
- Customers can subscribe to multiple businesses simultaneously

### Subscription Lifecycle Management
- Plan purchase
- Renewal
- Auto-renew toggle
- Cancellation scheduling
- Plan change scheduling (next billing cycle)
- Billing history and invoice tracking

### Background Automation
Celery workers handle lifecycle automation such as:
- Auto-renewal checks
- Subscription expiry processing
- Scheduled lifecycle state transitions

---

## Tech Stack

### Backend
- Django
- Django REST Framework
- PostgreSQL
- Redis
- Celery
- JWT (SimpleJWT)
- drf-spectacular (Swagger/OpenAPI)

### Frontend
- React
- Vite
- Tailwind CSS
- Axios
- React Context API

---

## Architecture

System follows a full-stack client-server architecture:

```text
React Frontend
     |
Axios + JWT
     |
Django REST API
     |
PostgreSQL Database
     |
Celery + Redis
```

---

## Major Backend Modules

### Users
Handles:
- signup
- login
- role management
- token refresh
- logout

### Businesses
Handles:
- business profile
- plan creation
- plan updates
- customer analytics
- invoice summaries

### Customers
Handles:
- profile management
- customer dashboard

### Subscriptions
Handles:
- purchases
- renewals
- cancellations
- scheduled changes
- billing lifecycle

---

## API Documentation

Swagger UI available at:

```bash
/api/v1/schema/swagger/
```

Redoc available at:

```bash
/api/v1/schema/redoc/
```

---

## Testing

Comprehensive automated test suite built using Pytest.

Coverage includes:
- authentication flows
- permissions
- business operations
- customer lifecycle
- subscription transitions
- Celery tasks

### Test Summary
- 34 automated tests
- 88% overall coverage
- 89%+ subscription module coverage

---

## Local Setup

### Backend Setup

```bash
cd backend
python -m venv venv
pip install -r requirements.txt
```

Create `.env` from `.env.example`

Run migrations:

```bash
python manage.py migrate
```

Start backend:

```bash
python manage.py runserver
```

---

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

---

## Sample Business Categories Supported

- Gyms
- EdTech Platforms
- OTT Services
- Wellness Clubs
- Membership Programs

Each business can define custom plan categories dynamically.

Example:
- Basic
- Premium
- Gold
- Platinum
- Annual Pro

---

## Future Improvements

Potential upgrades:
- Payment gateway integration (Stripe/Razorpay)
- Email notifications
- Recommendation engine
- Subscription comparison system
- Revenue analytics dashboard
- Docker deployment
- CI/CD pipeline

---

## Key Learnings

This project helped deepen understanding of:

- Multi-tenant database design
- Secure JWT auth architecture
- Subscription state machine modeling
- Production-grade API design
- Background task orchestration using Celery
- Full-stack integration with React + Django

---

## Author

**Neelim Ranjan Deka**  
