# Booksetu - Property Management System PRD

## Original Problem Statement
Create a property management application called "Booksetu" for property owners who rent rooms to guests.

## Current Status: PRODUCTION READY ✅

### Active Integrations
- ✅ **Razorpay Payments** - Configured with user-provided test keys (UPI, Cards, Net Banking)
- ✅ **Resend Email** - Configured with user-provided API key for booking confirmations
- ✅ **iCal Calendar Export** - One-way sync with OTA platforms (Airbnb, Booking.com, VRBO, etc.)

## Subscription Plans (INR)
| Feature | Basic (₹4,999/year) | Professional (₹8,999/year) |
|---------|---------------------|---------------------------|
| Properties | 1 | Unlimited |
| Rooms | 10 | 50 per property |
| Team Members | None | Unlimited |
| OTA Integrations | ✓ | ✓ |
| Booking Calendar | ✓ | ✓ |
| Invoice Generation | ✓ | ✓ |
| WhatsApp Messaging | ✓ | ✓ |

## Features Implemented
- [x] User authentication (JWT)
- [x] 6-month free trial
- [x] Multi-property management (Pro only)
- [x] Multiple admin users (Pro only)
- [x] Room management CRUD
- [x] Booking management with calendar
- [x] Rate management
- [x] Invoice generation with GST/GSTIN
- [x] PDF invoice download
- [x] Guest management
- [x] **iCal Calendar Export for OTA integration** ✅ (Completed 2026-01-03)
- [x] Razorpay subscription payments
- [x] Resend email notifications
- [x] WhatsApp messaging for bookings/invoices
- [x] Custom Booksetu logo

## iCal Calendar Export Feature (NEW)
- **Endpoint**: `GET /api/calendar/export/token` - Returns unique calendar URL
- **iCal Feed**: `GET /api/calendar/ical/{property_id}/{token}` - Returns iCal format
- **Security**: Token-based access, no authentication required for iCal endpoint
- **Compatible with**: Airbnb, Booking.com, VRBO, Google Calendar
- **UI Location**: OTA Connections page (`/ota-connections`)

## Environment Variables (/app/backend/.env)
```
RAZORPAY_KEY_ID=rzp_test_*** ✅
RAZORPAY_KEY_SECRET=*** ✅
RESEND_API_KEY=re_*** ✅
BACKEND_URL=https://homestay-hub-32.preview.emergentagent.com ✅
```

## Test Credentials
- Test User: `test@example.com` / `Test1234!`
- Pro User: `team_owner@test.com` / `TestPass123!`
- Admin User: `new_admin@test.com` / `TestPass123!`

## Key Files
- Backend: `/app/backend/server.py`
- Frontend: `/app/frontend/src/`
- Tests: `/app/tests/`, `/app/backend/tests/`

## Future/Backlog Tasks
- **P1**: Two-way OTA API connections (real-time sync with Airbnb, Booking.com APIs)
- **P2**: Guest-facing self-service portal
- **P2**: Granular team member roles (view-only, etc.)
- **P2**: Refactor monolithic server.py into modular routes

## Test Reports
- `/app/test_reports/iteration_6.json` - iCal export tests (16/16 passed)
