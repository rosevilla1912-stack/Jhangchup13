# RentGenius - Property Management System PRD

## Original Problem Statement
Create a property management application for property owners who rent rooms to guests with:
- Inventory management
- Rate management
- Invoice generation (PDF)
- OTA platform connections (Airbnb, Booking.com - simulated)
- Booking calendar
- Subscription model after 6-month free trial

## User Personas
1. **Property Owner** - Small hotel/vacation rental owner managing 1-50 rooms
2. **Admin** - Property manager handling day-to-day operations

## Core Requirements
- JWT-based authentication
- Stripe subscription payments
- Room CRUD operations
- Booking management with calendar view
- Rate management (base, seasonal, weekend, special)
- Invoice generation with PDF download
- OTA platform connection interface
- Guest management
- Dashboard analytics

## Architecture
- **Frontend**: React + TailwindCSS + Shadcn/UI
- **Backend**: FastAPI + MongoDB
- **Payments**: Stripe (emergentintegrations library)
- **Auth**: JWT with bcrypt password hashing

## What's Been Implemented (December 2025)
- [x] User registration with 6-month trial
- [x] User login with JWT authentication
- [x] Dashboard with stats and charts
- [x] Room management CRUD
- [x] Booking management CRUD
- [x] Calendar view with booking overlay
- [x] Rate management (base, seasonal, weekend, special)
- [x] Invoice creation with line items
- [x] Invoice PDF generation and download
- [x] Guest management (auto-created from bookings)
- [x] OTA connections interface (Airbnb, Booking.com, Expedia, TripAdvisor)
- [x] Subscription plans with Stripe checkout
- [x] Payment status polling

## Test Results
- Backend: 96.8% (30/31 tests passed)
- Frontend: 90% (9/10 major features working)

## Prioritized Backlog
### P0 - Critical (Done)
- All core features implemented

### P1 - High Priority
- Real OTA API integrations (requires partner access)
- Email notifications for bookings
- Multi-property support

### P2 - Medium Priority
- Reporting and analytics export
- Guest communication history
- Cleaning/maintenance scheduling

## Next Tasks
1. Add email notifications for new bookings
2. Implement reporting dashboard with export
3. Add multi-currency support
4. Integrate real OTA APIs when partner access available
