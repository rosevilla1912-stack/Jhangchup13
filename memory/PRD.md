# Booksetu - Property Management System PRD

## Original Problem Statement
Create a property management application called "Booksetu" for property owners who rent rooms to guests with:
- Inventory management (rooms)
- Rate management
- Invoice generation (PDF) with GST toggle and GSTIN for B2B
- OTA platform connections (simulated)
- Booking calendar
- Subscription model with Razorpay after 6-month free trial
- All prices in Indian Rupees (INR)
- Email notifications for bookings
- Multi-property support (Pro plan only)
- WhatsApp messaging for booking confirmations and invoices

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
- WhatsApp messaging for guests

## Architecture
- **Frontend**: React + TailwindCSS + Shadcn/UI
- **Backend**: FastAPI + MongoDB
- **Payments**: Razorpay (requires API keys)
- **Auth**: JWT with bcrypt password hashing
- **Emails**: Resend (requires API key)
- **WhatsApp**: wa.me URL scheme (FREE, no API needed)

## Subscription Plans
| Feature | Basic (₹4,999/year) | Professional (₹8,999/year) |
|---------|---------------------|---------------------------|
| Properties | 1 | Unlimited |
| Rooms | 10 | 50 per property |
| OTA Integrations | ✓ | ✓ |
| Booking Calendar | ✓ | ✓ |
| Invoice Generation | ✓ | ✓ |
| Email Notifications | ✓ | ✓ |
| WhatsApp Messaging | ✓ | ✓ |
| Priority Support | - | ✓ |

## What's Been Implemented (January 2026)
- [x] User registration with 6-month free trial
- [x] User login with JWT authentication
- [x] **Custom Booksetu logo** on login, register, and sidebar
- [x] **Multi-property support**
  - [x] Property CRUD operations
  - [x] Property switcher in sidebar
  - [x] Data isolation per property
  - [x] Basic plan: 1 property limit
  - [x] Pro plan: unlimited properties
- [x] Dashboard with stats (filtered by active property)
- [x] Room management CRUD (per property)
- [x] Booking management CRUD (per property)
- [x] Calendar view with booking overlay
- [x] Rate management (base, seasonal, weekend, special)
- [x] Invoice creation with line items
- [x] Invoice PDF generation and download
- [x] GST toggle (on/off) with custom rate
- [x] GSTIN field for B2B invoices
- [x] Guest management (per property)
- [x] OTA connections interface (SIMULATED)
- [x] Subscription plans with Razorpay checkout
- [x] Email notifications for bookings (code ready, needs API key)
- [x] **WhatsApp messaging** for:
  - [x] Booking confirmations (opens WhatsApp with pre-filled message)
  - [x] Invoice sharing (opens WhatsApp with invoice details)
- [x] "Booksetu" branding throughout app

## Test Results (January 2, 2026)
- Backend: 100% (51/51 tests passed)
- Frontend: 100% (all pages load, all features working)
- WhatsApp: Verified working (wa.me links with pre-filled messages)

## Pending Configuration
### P0 - Requires User Action
1. **Razorpay API Keys** - Payment processing ready but needs:
   - `RAZORPAY_KEY_ID`
   - `RAZORPAY_KEY_SECRET`
   - Get from: https://dashboard.razorpay.com → Settings → API Keys

2. **Resend API Key** - Email notifications ready but needs:
   - `RESEND_API_KEY`
   - Get from: https://resend.com → API Keys

## Backlog
### P1 - High Priority
- Real OTA API integrations (requires partner access)

### P2 - Medium Priority
- Reporting and analytics export
- Guest communication history
- Cleaning/maintenance scheduling

## Key Files
- `/app/backend/server.py` - All backend API logic
- `/app/frontend/src/lib/whatsapp.js` - WhatsApp utility functions
- `/app/frontend/src/pages/Properties.jsx` - Property management
- `/app/frontend/src/pages/Bookings.jsx` - Bookings with WhatsApp button
- `/app/frontend/src/pages/Invoices.jsx` - Invoices with WhatsApp button
- `/app/frontend/src/components/Layout.jsx` - Sidebar with logo and property switcher
- `/app/frontend/public/logo.png` - Booksetu logo

## Mocked/Simulated Features
- OTA integrations (Airbnb, Booking.com, etc.) - sync is simulated
- Razorpay payments - code ready, awaiting API keys
- Email notifications - code ready, awaiting Resend API key

## WhatsApp Integration Details
The WhatsApp feature uses wa.me URL scheme (FREE, no API needed):
- **Booking Confirmation**: Sends property name, room, dates, amount, special requests
- **Invoice**: Sends invoice number, items, GST details, total amount
- Clicking WhatsApp button opens WhatsApp Web/App with pre-filled message
- User just clicks "Send" to deliver the message
- Works on both desktop and mobile
