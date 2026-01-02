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
- Email notifications for bookings (via Resend)
- Multi-property support (Pro plan only)

## User Personas
1. **Property Owner** - Small hotel/vacation rental owner managing 1-50 rooms
2. **Admin** - Property manager handling day-to-day operations

## Core Requirements
- JWT-based authentication
- Razorpay subscription payments (UPI, Cards, Net Banking)
- Multi-property management (1 for Basic, unlimited for Pro)
- Room CRUD operations (per property)
- Booking management with calendar view (per property)
- Rate management (base, seasonal, weekend, special)
- Invoice generation with PDF download, GST toggle, GSTIN for B2B
- OTA platform connection interface (simulated)
- Guest management (per property)
- Dashboard analytics (per property)
- Email notifications for bookings

## Architecture
- **Frontend**: React + TailwindCSS + Shadcn/UI
- **Backend**: FastAPI + MongoDB
- **Payments**: Razorpay (requires API keys)
- **Auth**: JWT with bcrypt password hashing
- **Emails**: Resend (requires API key)

## Subscription Plans
| Feature | Basic (₹4,999/year) | Professional (₹8,999/year) |
|---------|---------------------|---------------------------|
| Properties | 1 | Unlimited |
| Rooms | 10 | 50 per property |
| OTA Integrations | ✓ | ✓ |
| Booking Calendar | ✓ | ✓ |
| Invoice Generation | ✓ | ✓ |
| Email Notifications | ✓ | ✓ |
| Priority Support | - | ✓ |

## What's Been Implemented (January 2026)
- [x] User registration with 6-month free trial
- [x] User login with JWT authentication
- [x] **Multi-property support**
  - [x] Property CRUD operations
  - [x] Property switcher in sidebar
  - [x] Data isolation per property
  - [x] Basic plan: 1 property limit
  - [x] Pro plan: unlimited properties
  - [x] Upgrade prompts for Basic users
- [x] Dashboard with stats (filtered by active property)
- [x] Room management CRUD (per property)
- [x] Booking management CRUD (per property)
- [x] Calendar view with booking overlay
- [x] Rate management (base, seasonal, weekend, special)
- [x] Invoice creation with line items
- [x] Invoice PDF generation and download
- [x] GST toggle (on/off) with custom rate
- [x] GSTIN field for B2B invoices (property-level)
- [x] Guest management (per property)
- [x] OTA connections interface (SIMULATED)
- [x] Subscription plans with Razorpay checkout
- [x] Email notifications for bookings
- [x] "Booksetu" branding throughout app

## Test Results (January 2, 2026)
- Backend: 100% (51/51 tests passed)
- Frontend: 100% (all pages load, all features working)

## Pending Configuration
### P0 - Requires User Action
1. **Razorpay API Keys** - Payment processing ready but needs:
   - `RAZORPAY_KEY_ID`
   - `RAZORPAY_KEY_SECRET`
   - Get from: https://dashboard.razorpay.com → Settings → API Keys

2. **Resend API Key** - Email notifications ready but needs:
   - `RESEND_API_KEY`
   - Get from: https://resend.com → Dashboard → API Keys

## Backlog
### P1 - High Priority
- Add custom logo for Booksetu
- Real OTA API integrations (requires partner access)

### P2 - Medium Priority
- Reporting and analytics export
- Guest communication history
- Cleaning/maintenance scheduling

## Mocked/Simulated Features
- OTA integrations (Airbnb, Booking.com, etc.) - sync is simulated
- Razorpay payments - code ready, awaiting API keys
- Email notifications - code ready, awaiting Resend API key

## Key Files
- `/app/backend/server.py` - All backend API logic
- `/app/frontend/src/pages/Properties.jsx` - Property management
- `/app/frontend/src/pages/Subscription.jsx` - Razorpay checkout
- `/app/frontend/src/pages/Invoices.jsx` - Invoice creation with GSTIN
- `/app/frontend/src/components/Layout.jsx` - Property switcher
- `/app/tests/test_properties_api.py` - Property tests
- `/app/tests/test_booksetu_api.py` - Main test suite

## Database Schema
- `users`: {id, email, password, name, active_property_id, subscription_plan}
- `properties`: {id, user_id, name, address, gstin, check_in_time, check_out_time, is_default}
- `rooms`: {id, user_id, property_id, name, room_type, base_rate, max_guests}
- `bookings`: {id, user_id, property_id, room_id, guest_name, check_in, check_out, total_amount}
- `invoices`: {id, user_id, property_id, items, gst_rate, gstin, status}
- `guests`: {id, user_id, property_id, name, email, phone, total_bookings}
- `rates`: {id, user_id, property_id, name, rate_type, multiplier}
- `ota_connections`: {id, user_id, property_id, platform, status}
