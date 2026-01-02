# Booksetu - Property Management System PRD

## Original Problem Statement
Create a property management application called "Booksetu" for property owners who rent rooms to guests with:
- Inventory management (rooms)
- Rate management
- Invoice generation (PDF) with GST toggle and GSTIN for B2B
- OTA platform connections (simulated: Airbnb, Booking.com, Expedia, TripAdvisor, MakeMyTrip, Agoda)
- Booking calendar
- Subscription model with Razorpay after 6-month free trial
- All prices in Indian Rupees (INR)

## User Personas
1. **Property Owner** - Small hotel/vacation rental owner managing 1-50 rooms
2. **Admin** - Property manager handling day-to-day operations

## Core Requirements
- JWT-based authentication
- Razorpay subscription payments (UPI, Cards, Net Banking)
- Room CRUD operations
- Booking management with calendar view
- Rate management (base, seasonal, weekend, special)
- Invoice generation with PDF download, GST toggle, GSTIN for B2B
- OTA platform connection interface (simulated)
- Guest management
- Dashboard analytics

## Architecture
- **Frontend**: React + TailwindCSS + Shadcn/UI
- **Backend**: FastAPI + MongoDB
- **Payments**: Razorpay (requires API keys)
- **Auth**: JWT with bcrypt password hashing

## What's Been Implemented (January 2026)
- [x] User registration with 6-month free trial
- [x] User login with JWT authentication
- [x] Dashboard with stats and charts
- [x] Room management CRUD
- [x] Booking management CRUD
- [x] Calendar view with booking overlay
- [x] Rate management (base, seasonal, weekend, special)
- [x] Invoice creation with line items
- [x] Invoice PDF generation and download
- [x] GST toggle (on/off) with custom rate
- [x] GSTIN field for B2B invoices
- [x] Guest management (auto-created from bookings)
- [x] OTA connections interface (Airbnb, Booking.com, Expedia, TripAdvisor, MakeMyTrip, Agoda) - SIMULATED
- [x] Subscription plans with Razorpay checkout (Basic ₹4,999/year, Professional ₹8,999/year)
- [x] "Booksetu" branding throughout app

## Test Results (January 2, 2026)
- Backend: 100% (36/36 tests passed)
- Frontend: 100% (all pages load, all features working)

## Pending Items
### P0 - Blocked
- Razorpay payment processing (requires user to provide RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)

### P1 - High Priority
- Add custom logo for Booksetu
- Real OTA API integrations (requires partner access)
- Email notifications for bookings

### P2 - Medium Priority
- Reporting and analytics export
- Guest communication history
- Cleaning/maintenance scheduling
- Multi-property support

## Mocked/Simulated Features
- OTA integrations (Airbnb, Booking.com, etc.) - sync is simulated, no real API connections
- Razorpay payments - code ready, awaiting API keys

## Key Files
- `/app/backend/server.py` - All backend API logic
- `/app/frontend/src/pages/Subscription.jsx` - Razorpay checkout
- `/app/frontend/src/pages/Invoices.jsx` - Invoice creation with GSTIN
- `/app/tests/test_booksetu_api.py` - Backend test suite
