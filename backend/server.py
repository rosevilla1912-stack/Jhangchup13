from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Header
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import razorpay

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET')
if not JWT_SECRET:
    raise ValueError("JWT_SECRET environment variable is required")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Razorpay Configuration
RAZORPAY_KEY_ID = os.environ.get('RAZORPAY_KEY_ID', '')
RAZORPAY_KEY_SECRET = os.environ.get('RAZORPAY_KEY_SECRET', '')
razorpay_client = None
if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET:
    razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

# Subscription Plans (in INR - Yearly)
SUBSCRIPTION_PLANS = {
    "basic": {"name": "Basic", "price": 4999.00, "rooms_limit": 10, "currency": "inr", "period": "year"},
    "professional": {"name": "Professional", "price": 8999.00, "rooms_limit": 50, "currency": "inr", "period": "year"},
}

# Default GST rate (can be customized by admin)
DEFAULT_GST_RATE = 18.0

FREE_TRIAL_DAYS = 180  # 6 months

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ==================== MODELS ====================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    property_name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    property_name: Optional[str]
    created_at: str
    subscription_status: str
    trial_ends_at: Optional[str]
    subscription_plan: Optional[str]

class RoomCreate(BaseModel):
    name: str
    room_type: str
    description: Optional[str] = ""
    amenities: List[str] = []
    max_guests: int = 2
    base_rate: float
    images: List[str] = []
    status: str = "available"

class RoomUpdate(BaseModel):
    name: Optional[str] = None
    room_type: Optional[str] = None
    description: Optional[str] = None
    amenities: Optional[List[str]] = None
    max_guests: Optional[int] = None
    base_rate: Optional[float] = None
    images: Optional[List[str]] = None
    status: Optional[str] = None

class BookingCreate(BaseModel):
    room_id: str
    guest_name: str
    guest_email: str
    guest_phone: Optional[str] = ""
    check_in: str
    check_out: str
    num_guests: int = 1
    special_requests: Optional[str] = ""
    source: str = "direct"  # direct, airbnb, booking, etc.
    total_amount: float

class BookingUpdate(BaseModel):
    status: Optional[str] = None
    guest_name: Optional[str] = None
    guest_email: Optional[str] = None
    guest_phone: Optional[str] = None
    special_requests: Optional[str] = None
    total_amount: Optional[float] = None

class RateCreate(BaseModel):
    room_id: str
    name: str
    rate_type: str  # base, seasonal, special, weekend
    amount: float
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    days_of_week: Optional[List[int]] = None  # 0=Monday, 6=Sunday

class RateUpdate(BaseModel):
    name: Optional[str] = None
    rate_type: Optional[str] = None
    amount: Optional[float] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    days_of_week: Optional[List[int]] = None
    is_active: Optional[bool] = None

class GuestCreate(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = ""
    address: Optional[str] = ""
    notes: Optional[str] = ""

class OTAConnectionCreate(BaseModel):
    platform: str  # airbnb, booking, expedia, etc.
    api_key: Optional[str] = ""
    property_id: Optional[str] = ""
    is_active: bool = True

class InvoiceCreate(BaseModel):
    booking_id: str
    items: List[Dict[str, Any]]
    tax_rate: float = 18.0  # Default GST rate in India
    notes: Optional[str] = ""
    include_gst: bool = True
    gstin: Optional[str] = ""  # GSTIN for registered businesses
    business_name: Optional[str] = ""  # Business name for B2B invoices
    business_address: Optional[str] = ""  # Business address

class SubscriptionCreate(BaseModel):
    plan: str

# ==================== AUTH HELPERS ====================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

def create_token(user_id: str, email: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    trial_ends = now + timedelta(days=FREE_TRIAL_DAYS)
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "property_name": user_data.property_name or f"{user_data.name}'s Property",
        "created_at": now.isoformat(),
        "subscription_status": "trial",
        "trial_ends_at": trial_ends.isoformat(),
        "subscription_plan": None
    }
    
    await db.users.insert_one(user)
    token = create_token(user_id, user_data.email)
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name,
            "property_name": user["property_name"],
            "subscription_status": "trial",
            "trial_ends_at": trial_ends.isoformat()
        }
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user["id"], user["email"])
    
    return {
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "property_name": user.get("property_name"),
            "subscription_status": user.get("subscription_status", "trial"),
            "trial_ends_at": user.get("trial_ends_at"),
            "subscription_plan": user.get("subscription_plan")
        }
    }

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return user

# ==================== ROOMS ROUTES ====================

@api_router.post("/rooms")
async def create_room(room_data: RoomCreate, user: dict = Depends(get_current_user)):
    room_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    room = {
        "id": room_id,
        "user_id": user["id"],
        **room_data.model_dump(),
        "created_at": now,
        "updated_at": now
    }
    
    await db.rooms.insert_one(room)
    room.pop("_id", None)
    return room

@api_router.get("/rooms")
async def get_rooms(user: dict = Depends(get_current_user)):
    rooms = await db.rooms.find({"user_id": user["id"]}, {"_id": 0}).to_list(1000)
    return rooms

@api_router.get("/rooms/{room_id}")
async def get_room(room_id: str, user: dict = Depends(get_current_user)):
    room = await db.rooms.find_one({"id": room_id, "user_id": user["id"]}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room

@api_router.put("/rooms/{room_id}")
async def update_room(room_id: str, room_data: RoomUpdate, user: dict = Depends(get_current_user)):
    update_data = {k: v for k, v in room_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.rooms.update_one(
        {"id": room_id, "user_id": user["id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Room not found")
    
    room = await db.rooms.find_one({"id": room_id}, {"_id": 0})
    return room

@api_router.delete("/rooms/{room_id}")
async def delete_room(room_id: str, user: dict = Depends(get_current_user)):
    result = await db.rooms.delete_one({"id": room_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Room not found")
    return {"message": "Room deleted successfully"}

# ==================== BOOKINGS ROUTES ====================

@api_router.post("/bookings")
async def create_booking(booking_data: BookingCreate, user: dict = Depends(get_current_user)):
    # Verify room exists and belongs to user
    room = await db.rooms.find_one({"id": booking_data.room_id, "user_id": user["id"]})
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    booking_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    booking = {
        "id": booking_id,
        "user_id": user["id"],
        **booking_data.model_dump(),
        "status": "confirmed",
        "created_at": now,
        "updated_at": now
    }
    
    await db.bookings.insert_one(booking)
    
    # Also add/update guest
    existing_guest = await db.guests.find_one({"email": booking_data.guest_email, "user_id": user["id"]})
    if not existing_guest:
        guest = {
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "name": booking_data.guest_name,
            "email": booking_data.guest_email,
            "phone": booking_data.guest_phone,
            "created_at": now,
            "total_bookings": 1,
            "total_spent": booking_data.total_amount
        }
        await db.guests.insert_one(guest)
    else:
        await db.guests.update_one(
            {"id": existing_guest["id"]},
            {"$inc": {"total_bookings": 1, "total_spent": booking_data.total_amount}}
        )
    
    return {**booking, "_id": None}

@api_router.get("/bookings")
async def get_bookings(
    status: Optional[str] = None,
    room_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    query = {"user_id": user["id"]}
    if status:
        query["status"] = status
    if room_id:
        query["room_id"] = room_id
    if start_date:
        query["check_in"] = {"$gte": start_date}
    if end_date:
        query["check_out"] = {"$lte": end_date}
    
    bookings = await db.bookings.find(query, {"_id": 0}).to_list(1000)
    return bookings

@api_router.get("/bookings/{booking_id}")
async def get_booking(booking_id: str, user: dict = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id, "user_id": user["id"]}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking

@api_router.put("/bookings/{booking_id}")
async def update_booking(booking_id: str, booking_data: BookingUpdate, user: dict = Depends(get_current_user)):
    update_data = {k: v for k, v in booking_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.bookings.update_one(
        {"id": booking_id, "user_id": user["id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    booking = await db.bookings.find_one({"id": booking_id}, {"_id": 0})
    return booking

@api_router.delete("/bookings/{booking_id}")
async def delete_booking(booking_id: str, user: dict = Depends(get_current_user)):
    result = await db.bookings.delete_one({"id": booking_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Booking not found")
    return {"message": "Booking deleted successfully"}

# ==================== RATES ROUTES ====================

@api_router.post("/rates")
async def create_rate(rate_data: RateCreate, user: dict = Depends(get_current_user)):
    # Verify room exists
    room = await db.rooms.find_one({"id": rate_data.room_id, "user_id": user["id"]})
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    rate_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    rate = {
        "id": rate_id,
        "user_id": user["id"],
        **rate_data.model_dump(),
        "is_active": True,
        "created_at": now,
        "updated_at": now
    }
    
    await db.rates.insert_one(rate)
    return {**rate, "_id": None}

@api_router.get("/rates")
async def get_rates(room_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"user_id": user["id"]}
    if room_id:
        query["room_id"] = room_id
    
    rates = await db.rates.find(query, {"_id": 0}).to_list(1000)
    return rates

@api_router.put("/rates/{rate_id}")
async def update_rate(rate_id: str, rate_data: RateUpdate, user: dict = Depends(get_current_user)):
    update_data = {k: v for k, v in rate_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.rates.update_one(
        {"id": rate_id, "user_id": user["id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Rate not found")
    
    rate = await db.rates.find_one({"id": rate_id}, {"_id": 0})
    return rate

@api_router.delete("/rates/{rate_id}")
async def delete_rate(rate_id: str, user: dict = Depends(get_current_user)):
    result = await db.rates.delete_one({"id": rate_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Rate not found")
    return {"message": "Rate deleted successfully"}

# ==================== GUESTS ROUTES ====================

@api_router.post("/guests")
async def create_guest(guest_data: GuestCreate, user: dict = Depends(get_current_user)):
    existing = await db.guests.find_one({"email": guest_data.email, "user_id": user["id"]})
    if existing:
        raise HTTPException(status_code=400, detail="Guest with this email already exists")
    
    guest_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    guest = {
        "id": guest_id,
        "user_id": user["id"],
        **guest_data.model_dump(),
        "created_at": now,
        "total_bookings": 0,
        "total_spent": 0.0
    }
    
    await db.guests.insert_one(guest)
    return {**guest, "_id": None}

@api_router.get("/guests")
async def get_guests(user: dict = Depends(get_current_user)):
    guests = await db.guests.find({"user_id": user["id"]}, {"_id": 0}).to_list(1000)
    return guests

@api_router.get("/guests/{guest_id}")
async def get_guest(guest_id: str, user: dict = Depends(get_current_user)):
    guest = await db.guests.find_one({"id": guest_id, "user_id": user["id"]}, {"_id": 0})
    if not guest:
        raise HTTPException(status_code=404, detail="Guest not found")
    return guest

# ==================== INVOICES ROUTES ====================

@api_router.post("/invoices")
async def create_invoice(invoice_data: InvoiceCreate, user: dict = Depends(get_current_user)):
    # Verify booking exists
    booking = await db.bookings.find_one({"id": invoice_data.booking_id, "user_id": user["id"]})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    invoice_id = str(uuid.uuid4())
    invoice_number = f"INV-{datetime.now().strftime('%Y%m%d')}-{invoice_id[:8].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Calculate totals
    subtotal = sum(item.get("amount", 0) * item.get("quantity", 1) for item in invoice_data.items)
    tax_amount = subtotal * (invoice_data.tax_rate / 100) if invoice_data.include_gst else 0
    cgst = tax_amount / 2  # Central GST
    sgst = tax_amount / 2  # State GST
    total = subtotal + tax_amount
    
    invoice = {
        "id": invoice_id,
        "invoice_number": invoice_number,
        "user_id": user["id"],
        "booking_id": invoice_data.booking_id,
        "guest_name": booking["guest_name"],
        "guest_email": booking["guest_email"],
        "items": invoice_data.items,
        "subtotal": subtotal,
        "tax_rate": invoice_data.tax_rate,
        "tax_amount": tax_amount,
        "cgst": cgst,
        "sgst": sgst,
        "include_gst": invoice_data.include_gst,
        "gstin": invoice_data.gstin,
        "business_name": invoice_data.business_name,
        "business_address": invoice_data.business_address,
        "total": total,
        "notes": invoice_data.notes,
        "status": "pending",
        "created_at": now,
        "due_date": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    }
    
    await db.invoices.insert_one(invoice)
    return {**invoice, "_id": None}

@api_router.get("/invoices")
async def get_invoices(status: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"user_id": user["id"]}
    if status:
        query["status"] = status
    
    invoices = await db.invoices.find(query, {"_id": 0}).to_list(1000)
    return invoices

@api_router.get("/invoices/{invoice_id}")
async def get_invoice(invoice_id: str, user: dict = Depends(get_current_user)):
    invoice = await db.invoices.find_one({"id": invoice_id, "user_id": user["id"]}, {"_id": 0})
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice

@api_router.put("/invoices/{invoice_id}/status")
async def update_invoice_status(invoice_id: str, status: str, user: dict = Depends(get_current_user)):
    result = await db.invoices.update_one(
        {"id": invoice_id, "user_id": user["id"]},
        {"$set": {"status": status}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    invoice = await db.invoices.find_one({"id": invoice_id}, {"_id": 0})
    return invoice

@api_router.delete("/invoices/{invoice_id}")
async def delete_invoice(invoice_id: str, user: dict = Depends(get_current_user)):
    result = await db.invoices.delete_one({"id": invoice_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return {"message": "Invoice deleted successfully"}

@api_router.get("/invoices/{invoice_id}/pdf")
async def download_invoice_pdf(invoice_id: str, user: dict = Depends(get_current_user)):
    invoice = await db.invoices.find_one({"id": invoice_id, "user_id": user["id"]}, {"_id": 0})
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    # Get user info for property name
    user_info = await db.users.find_one({"id": user["id"]}, {"_id": 0})
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, spaceAfter=30)
    elements.append(Paragraph(f"INVOICE", title_style))
    
    # Property info
    elements.append(Paragraph(f"<b>{user_info.get('property_name', 'Property')}</b>", styles['Normal']))
    elements.append(Spacer(1, 20))
    
    # Invoice details
    elements.append(Paragraph(f"<b>Invoice Number:</b> {invoice['invoice_number']}", styles['Normal']))
    elements.append(Paragraph(f"<b>Date:</b> {invoice['created_at'][:10]}", styles['Normal']))
    elements.append(Paragraph(f"<b>Due Date:</b> {invoice['due_date'][:10]}", styles['Normal']))
    elements.append(Spacer(1, 20))
    
    # Guest info
    elements.append(Paragraph(f"<b>Bill To:</b>", styles['Normal']))
    if invoice.get('business_name'):
        elements.append(Paragraph(f"<b>{invoice['business_name']}</b>", styles['Normal']))
    elements.append(Paragraph(f"{invoice['guest_name']}", styles['Normal']))
    elements.append(Paragraph(f"{invoice['guest_email']}", styles['Normal']))
    if invoice.get('business_address'):
        elements.append(Paragraph(f"{invoice['business_address']}", styles['Normal']))
    if invoice.get('gstin'):
        elements.append(Paragraph(f"<b>GSTIN:</b> {invoice['gstin']}", styles['Normal']))
    elements.append(Spacer(1, 20))
    
    # Items table
    table_data = [['Description', 'Quantity', 'Unit Price', 'Amount']]
    for item in invoice['items']:
        amount = item.get('amount', 0) * item.get('quantity', 1)
        table_data.append([
            item.get('description', ''),
            str(item.get('quantity', 1)),
            f"₹{item.get('amount', 0):.2f}",
            f"₹{amount:.2f}"
        ])
    
    table = Table(table_data, colWidths=[250, 70, 80, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2d5a3d')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))
    
    # Totals
    elements.append(Paragraph(f"<b>Subtotal:</b> ₹{invoice['subtotal']:.2f}", styles['Normal']))
    if invoice.get('include_gst', True):
        elements.append(Paragraph(f"<b>CGST ({invoice['tax_rate']/2}%):</b> ₹{invoice.get('cgst', invoice['tax_amount']/2):.2f}", styles['Normal']))
        elements.append(Paragraph(f"<b>SGST ({invoice['tax_rate']/2}%):</b> ₹{invoice.get('sgst', invoice['tax_amount']/2):.2f}", styles['Normal']))
    elements.append(Paragraph(f"<b>Total:</b> ₹{invoice['total']:.2f}", styles['Heading2']))
    
    if invoice.get('notes'):
        elements.append(Spacer(1, 20))
        elements.append(Paragraph(f"<b>Notes:</b> {invoice['notes']}", styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={invoice['invoice_number']}.pdf"}
    )

# ==================== OTA CONNECTIONS ROUTES ====================

@api_router.post("/ota-connections")
async def create_ota_connection(connection_data: OTAConnectionCreate, user: dict = Depends(get_current_user)):
    # Check if connection already exists for this platform
    existing = await db.ota_connections.find_one({
        "platform": connection_data.platform,
        "user_id": user["id"]
    })
    if existing:
        raise HTTPException(status_code=400, detail=f"Connection for {connection_data.platform} already exists")
    
    connection_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    connection = {
        "id": connection_id,
        "user_id": user["id"],
        **connection_data.model_dump(),
        "status": "connected" if connection_data.api_key else "pending",
        "last_sync": None,
        "created_at": now
    }
    
    await db.ota_connections.insert_one(connection)
    return {**connection, "_id": None}

@api_router.get("/ota-connections")
async def get_ota_connections(user: dict = Depends(get_current_user)):
    connections = await db.ota_connections.find({"user_id": user["id"]}, {"_id": 0}).to_list(100)
    return connections

@api_router.put("/ota-connections/{connection_id}")
async def update_ota_connection(connection_id: str, connection_data: OTAConnectionCreate, user: dict = Depends(get_current_user)):
    update_data = connection_data.model_dump()
    update_data["status"] = "connected" if connection_data.api_key else "pending"
    
    result = await db.ota_connections.update_one(
        {"id": connection_id, "user_id": user["id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    connection = await db.ota_connections.find_one({"id": connection_id}, {"_id": 0})
    return connection

@api_router.delete("/ota-connections/{connection_id}")
async def delete_ota_connection(connection_id: str, user: dict = Depends(get_current_user)):
    result = await db.ota_connections.delete_one({"id": connection_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Connection not found")
    return {"message": "Connection deleted successfully"}

@api_router.post("/ota-connections/{connection_id}/sync")
async def sync_ota_connection(connection_id: str, user: dict = Depends(get_current_user)):
    connection = await db.ota_connections.find_one({"id": connection_id, "user_id": user["id"]})
    if not connection:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    # Simulated sync - in production would call actual OTA APIs
    now = datetime.now(timezone.utc).isoformat()
    await db.ota_connections.update_one(
        {"id": connection_id},
        {"$set": {"last_sync": now, "status": "connected"}}
    )
    
    return {"message": f"Synced with {connection['platform']}", "last_sync": now}

# ==================== SUBSCRIPTION ROUTES ====================

@api_router.get("/subscription/plans")
async def get_subscription_plans():
    return SUBSCRIPTION_PLANS

@api_router.get("/subscription/status")
async def get_subscription_status(user: dict = Depends(get_current_user)):
    user_data = await db.users.find_one({"id": user["id"]}, {"_id": 0, "password": 0})
    
    trial_ends = user_data.get("trial_ends_at")
    is_trial_active = False
    days_remaining = 0
    
    if trial_ends:
        trial_end_date = datetime.fromisoformat(trial_ends.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        is_trial_active = now < trial_end_date
        days_remaining = max(0, (trial_end_date - now).days)
    
    return {
        "status": user_data.get("subscription_status", "trial"),
        "plan": user_data.get("subscription_plan"),
        "trial_ends_at": trial_ends,
        "is_trial_active": is_trial_active,
        "days_remaining": days_remaining
    }

@api_router.post("/subscription/checkout")
async def create_subscription_checkout(request: Request, subscription_data: SubscriptionCreate, user: dict = Depends(get_current_user)):
    plan = subscription_data.plan
    if plan not in SUBSCRIPTION_PLANS:
        raise HTTPException(status_code=400, detail="Invalid subscription plan")
    
    plan_details = SUBSCRIPTION_PLANS[plan]
    
    # Get host URL from request
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    # Get origin from request headers
    origin = request.headers.get("origin", host_url)
    success_url = f"{origin}/subscription?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/subscription"
    
    checkout_request = CheckoutSessionRequest(
        amount=plan_details["price"],
        currency="inr",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": user["id"],
            "plan": plan,
            "type": "subscription"
        }
    )
    
    session = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Create payment transaction record
    transaction = {
        "id": str(uuid.uuid4()),
        "session_id": session.session_id,
        "user_id": user["id"],
        "amount": plan_details["price"],
        "currency": "inr",
        "plan": plan,
        "payment_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payment_transactions.insert_one(transaction)
    
    return {"url": session.url, "session_id": session.session_id}

@api_router.get("/subscription/checkout/status/{session_id}")
async def get_checkout_status(session_id: str, request: Request, user: dict = Depends(get_current_user)):
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        status = await stripe_checkout.get_checkout_status(session_id)
        
        # Update transaction if payment successful
        if status.payment_status == "paid":
            transaction = await db.payment_transactions.find_one({"session_id": session_id})
            if transaction and transaction.get("payment_status") != "paid":
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {"payment_status": "paid", "updated_at": datetime.now(timezone.utc).isoformat()}}
                )
                
                # Update user subscription
                await db.users.update_one(
                    {"id": transaction["user_id"]},
                    {"$set": {
                        "subscription_status": "active",
                        "subscription_plan": transaction["plan"],
                        "subscription_updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
        
        return {
            "status": status.status,
            "payment_status": status.payment_status,
            "amount_total": status.amount_total,
            "currency": status.currency
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        if webhook_response.payment_status == "paid":
            session_id = webhook_response.session_id
            transaction = await db.payment_transactions.find_one({"session_id": session_id})
            
            if transaction and transaction.get("payment_status") != "paid":
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {"payment_status": "paid", "updated_at": datetime.now(timezone.utc).isoformat()}}
                )
                
                await db.users.update_one(
                    {"id": transaction["user_id"]},
                    {"$set": {
                        "subscription_status": "active",
                        "subscription_plan": transaction["plan"],
                        "subscription_updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
        
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error", "message": str(e)}

# ==================== DASHBOARD STATS ====================

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    # Get counts
    rooms_count = await db.rooms.count_documents({"user_id": user["id"]})
    bookings_count = await db.bookings.count_documents({"user_id": user["id"]})
    guests_count = await db.guests.count_documents({"user_id": user["id"]})
    
    # Get revenue this month
    first_day = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_bookings = await db.bookings.find({
        "user_id": user["id"],
        "created_at": {"$gte": first_day.isoformat()}
    }, {"_id": 0, "total_amount": 1}).to_list(1000)
    monthly_revenue = sum(b.get("total_amount", 0) for b in monthly_bookings)
    
    # Get upcoming bookings
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    upcoming_bookings = await db.bookings.find({
        "user_id": user["id"],
        "check_in": {"$gte": today},
        "status": {"$in": ["confirmed", "pending"]}
    }, {"_id": 0}).sort("check_in", 1).to_list(5)
    
    # Get recent activity
    recent_bookings = await db.bookings.find(
        {"user_id": user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(10)
    
    # Get occupancy rate
    total_rooms = rooms_count or 1
    today_bookings = await db.bookings.count_documents({
        "user_id": user["id"],
        "check_in": {"$lte": today},
        "check_out": {"$gte": today},
        "status": "confirmed"
    })
    occupancy_rate = (today_bookings / total_rooms) * 100 if total_rooms > 0 else 0
    
    return {
        "rooms_count": rooms_count,
        "bookings_count": bookings_count,
        "guests_count": guests_count,
        "monthly_revenue": monthly_revenue,
        "occupancy_rate": round(occupancy_rate, 1),
        "upcoming_bookings": upcoming_bookings,
        "recent_activity": recent_bookings
    }

# ==================== CALENDAR DATA ====================

@api_router.get("/calendar/bookings")
async def get_calendar_bookings(
    start: str,
    end: str,
    user: dict = Depends(get_current_user)
):
    bookings = await db.bookings.find({
        "user_id": user["id"],
        "$or": [
            {"check_in": {"$gte": start, "$lte": end}},
            {"check_out": {"$gte": start, "$lte": end}},
            {"$and": [{"check_in": {"$lte": start}}, {"check_out": {"$gte": end}}]}
        ]
    }, {"_id": 0}).to_list(1000)
    
    # Get room names
    room_ids = list(set(b["room_id"] for b in bookings))
    rooms = await db.rooms.find({"id": {"$in": room_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    room_map = {r["id"]: r["name"] for r in rooms}
    
    for booking in bookings:
        booking["room_name"] = room_map.get(booking["room_id"], "Unknown Room")
    
    return bookings

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
