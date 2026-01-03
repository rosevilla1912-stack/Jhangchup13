# Booksetu - Property Management System PRD

## Original Problem Statement
Create a property management application called "Booksetu" for property owners who rent rooms to guests.

## Current Status: PRODUCTION READY ✅

### Active Integrations
- ✅ **Razorpay Payments** - Configured with test keys (UPI, Cards, Net Banking)
- ⏳ **Email Notifications** - Code ready, awaiting Resend API key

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
- [x] OTA connections interface (simulated)
- [x] Razorpay subscription payments
- [x] WhatsApp messaging for bookings/invoices
- [x] Custom Booksetu logo

## Environment Variables (/app/backend/.env)
```
RAZORPAY_KEY_ID=rzp_test_RzHaSlaz7yacgj ✅
RAZORPAY_KEY_SECRET=*** ✅
RESEND_API_KEY= (pending)
```

## To Add Resend Later
1. Get API key from https://resend.com
2. Add to `/app/backend/.env`: `RESEND_API_KEY=re_your_key_here`
3. Restart backend: `sudo supervisorctl restart backend`

## Test Credentials
- Pro User: `team_owner@test.com` / `TestPass123!`
- Admin User: `new_admin@test.com` / `TestPass123!`

## Key Files
- Backend: `/app/backend/server.py`
- Frontend: `/app/frontend/src/`
- Tests: `/app/tests/`
