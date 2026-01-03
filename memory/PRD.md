# Booksetu - Property Management System PRD

## Original Problem Statement
Create a property management application called "Booksetu" for property owners who rent rooms to guests.

## Current Status: PRODUCTION READY ✅

### Active Integrations
- ✅ **Razorpay Payments** - Configured with user-provided test keys (UPI, Cards, Net Banking)
- ✅ **Resend Email** - Configured with user-provided API key for booking confirmations
- ✅ **iCal Calendar Export** - One-way sync: Share bookings with OTA platforms
- ✅ **iCal Calendar Import** - Two-way sync: Import OTA bookings to prevent double-booking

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
- [x] **iCal Calendar Import for two-way sync** ✅ (Completed 2026-01-03)
- [x] Razorpay subscription payments
- [x] Resend email notifications
- [x] WhatsApp messaging for bookings/invoices
- [x] Custom Booksetu logo

## Calendar Sync Features (NEW)

### Export (Share Your Bookings)
- **Endpoint**: `GET /api/calendar/export/token` - Returns unique calendar URL
- **iCal Feed**: `GET /api/calendar/ical/{property_id}/{token}` - Returns iCal format
- **Security**: Token-based access, no authentication required for iCal endpoint
- **Compatible with**: Airbnb, Booking.com, VRBO, Google Calendar

### Import (Get OTA Bookings)
- **Endpoint**: `GET /api/calendar/imports` - List imported calendars
- **Endpoint**: `POST /api/calendar/imports` - Add new iCal import URL
- **Endpoint**: `DELETE /api/calendar/imports/{id}` - Remove imported calendar
- **Endpoint**: `POST /api/calendar/imports/{id}/sync` - Fetch & parse external iCal
- **Endpoint**: `GET /api/calendar/external-bookings` - Get imported bookings
- **Auto-detection**: Platform auto-detected from URL (Airbnb, Booking.com, VRBO, Google)
- **Duplicate Prevention**: Same URL cannot be imported twice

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
- **P1**: Direct OTA API connections (real-time two-way sync with Airbnb/Booking.com APIs using API keys)
- **P2**: Guest-facing self-service portal
- **P2**: Granular team member roles (view-only, etc.)
- **P2**: Refactor monolithic server.py into modular routes
- **P2**: Show external bookings on the booking calendar view

## Mobile App Setup (Capacitor) ✅
- **Android**: `/app/frontend/android/` - Ready for Android Studio
- **iOS**: `/app/frontend/ios/` - Ready for Xcode
- **Guide**: `/app/frontend/MOBILE_BUILD_GUIDE.md`
- **Commands**:
  - `yarn build:mobile` - Build web + sync to native
  - `npx cap open android` - Open Android Studio
  - `npx cap open ios` - Open Xcode (Mac required)

## Test Reports
- `/app/test_reports/iteration_6.json` - iCal export tests (16/16 passed)
- `/app/test_reports/iteration_7.json` - iCal import tests (20/20 passed)

## Database Collections
- `users` - User accounts with subscription info
- `properties` - Properties owned by users
- `rooms` - Rooms within properties
- `bookings` - Direct bookings
- `calendar_imports` - Imported iCal feed URLs
- `external_bookings` - Bookings imported from external iCal feeds
- `guests`, `rates`, `invoices`, `ota_connections`, `team_members`
