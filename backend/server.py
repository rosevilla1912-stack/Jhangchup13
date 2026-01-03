from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Header
from fastapi.responses import StreamingResponse, Response
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import asyncio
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
import resend
import hashlib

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

# Resend Email Configuration
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
EMAIL_CONFIGURED = False
if RESEND_API_KEY and not RESEND_API_KEY.startswith('sk-emergent'):
    resend.api_key = RESEND_API_KEY
    EMAIL_CONFIGURED = True

# Subscription Plans (in INR - Yearly)
SUBSCRIPTION_PLANS = {
    "basic": {"name": "Basic", "price": 4999.00, "rooms_limit": 10, "properties_limit": 1, "team_members_limit": 0, "currency": "inr", "period": "year"},
    "professional": {"name": "Professional", "price": 8999.00, "rooms_limit": 50, "properties_limit": -1, "team_members_limit": -1, "currency": "inr", "period": "year"},  # -1 = unlimited
}

# Default GST rate (can be customized by admin)
DEFAULT_GST_RATE = 18.0

FREE_TRIAL_DAYS = 180  # 6 months

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Health check endpoint - MUST BE FIRST for Kubernetes probes
@app.get("/health")
async def health_check():
    """Health check endpoint for Kubernetes liveness/readiness probes"""
    return {"status": "healthy"}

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

class PropertyCreate(BaseModel):
    name: str
    address: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    pincode: Optional[str] = ""
    phone: Optional[str] = ""
    email: Optional[EmailStr] = None
    gstin: Optional[str] = ""  # Property-level GSTIN
    check_in_time: Optional[str] = "14:00"
    check_out_time: Optional[str] = "11:00"

class PropertyUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    gstin: Optional[str] = None
    check_in_time: Optional[str] = None
    check_out_time: Optional[str] = None

class TeamMemberAdd(BaseModel):
    email: EmailStr
    property_id: str  # Which property to grant access to

class TeamMemberUpdate(BaseModel):
    is_active: Optional[bool] = None

class CalendarImportCreate(BaseModel):
    url: str
    platform: str  # airbnb, booking, vrbo, google, other
    name: Optional[str] = ""  # Optional custom name

class CalendarImportUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None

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

async def get_user_property_limit(user: dict) -> int:
    """Get the property limit based on user's subscription plan"""
    plan = user.get("subscription_plan")
    status = user.get("subscription_status", "trial")
    
    # Trial users get Basic plan limits
    if status == "trial" or not plan:
        return SUBSCRIPTION_PLANS["basic"]["properties_limit"]
    
    return SUBSCRIPTION_PLANS.get(plan, SUBSCRIPTION_PLANS["basic"])["properties_limit"]

async def check_property_limit(user: dict) -> bool:
    """Check if user can create more properties"""
    limit = await get_user_property_limit(user)
    if limit == -1:  # Unlimited
        return True
    
    current_count = await db.properties.count_documents({"user_id": user["id"]})
    return current_count < limit

async def get_active_property_id(user: dict, property_id: Optional[str] = None) -> str:
    """Get the active property ID for a user, or their default property"""
    if property_id:
        # Verify user owns this property
        prop = await db.properties.find_one({"id": property_id, "user_id": user["id"]})
        if prop:
            return property_id
    
    # Get user's default/first property
    prop = await db.properties.find_one({"user_id": user["id"], "is_default": True}, {"_id": 0})
    if prop:
        return prop["id"]
    
    # Fallback to first property
    prop = await db.properties.find_one({"user_id": user["id"]}, {"_id": 0})
    if prop:
        return prop["id"]
    
    return None

async def get_user_team_member_limit(user: dict) -> int:
    """Get the team member limit based on user's subscription plan"""
    plan = user.get("subscription_plan")
    status = user.get("subscription_status", "trial")
    
    # Trial users get Basic plan limits (no team members)
    if status == "trial" or not plan:
        return SUBSCRIPTION_PLANS["basic"]["team_members_limit"]
    
    return SUBSCRIPTION_PLANS.get(plan, SUBSCRIPTION_PLANS["basic"])["team_members_limit"]

async def check_team_member_limit(user: dict, property_id: str) -> bool:
    """Check if user can add more team members"""
    limit = await get_user_team_member_limit(user)
    if limit == -1:  # Unlimited
        return True
    if limit == 0:  # Not allowed
        return False
    
    current_count = await db.team_members.count_documents({
        "owner_id": user["id"],
        "property_id": property_id,
        "status": "active"
    })
    return current_count < limit

async def get_user_with_team_access(authorization: str = Header(None)):
    """Get current user, checking both owned properties and team member access"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Get properties user has access to (owned + team member)
        owned_properties = await db.properties.find({"user_id": user_id}, {"_id": 0, "id": 1}).to_list(100)
        owned_property_ids = [p["id"] for p in owned_properties]
        
        team_access = await db.team_members.find({
            "member_id": user_id,
            "status": "active"
        }, {"_id": 0, "property_id": 1, "owner_id": 1}).to_list(100)
        
        team_property_ids = [t["property_id"] for t in team_access]
        
        user["accessible_property_ids"] = list(set(owned_property_ids + team_property_ids))
        user["is_team_member"] = len(team_access) > 0
        user["team_access"] = team_access
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ==================== EMAIL HELPERS ====================

async def send_email_async(to_email: str, subject: str, html_content: str):
    """Send email asynchronously using Resend"""
    if not EMAIL_CONFIGURED:
        logging.info(f"Email not sent to {to_email} - RESEND_API_KEY not configured (requires Resend API key from resend.com)")
        return None
    
    params = {
        "from": SENDER_EMAIL,
        "to": [to_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        result = await asyncio.to_thread(resend.Emails.send, params)
        logging.info(f"Email sent to {to_email}: {result.get('id')}")
        return result
    except Exception as e:
        logging.error(f"Failed to send email to {to_email}: {str(e)}")
        return None

def generate_booking_confirmation_email(booking: dict, room: dict, property_name: str) -> str:
    """Generate HTML email for guest booking confirmation"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background: linear-gradient(135deg, #2d5a3d 0%, #1a3d2a 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 28px;">Booking Confirmed!</h1>
            <p style="color: #a8d5ba; margin: 10px 0 0 0;">{property_name}</p>
        </div>
        
        <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px;">
            <p style="font-size: 16px;">Dear <strong>{booking['guest_name']}</strong>,</p>
            <p>Thank you for your booking! We're excited to host you.</p>
            
            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #2d5a3d;">
                <h3 style="margin: 0 0 15px 0; color: #2d5a3d;">Booking Details</h3>
                <table style="width: 100%; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Room</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{room['name']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Check-in</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{booking['check_in']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Check-out</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{booking['check_out']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Guests</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{booking['num_guests']}</td>
                    </tr>
                    <tr style="border-top: 1px solid #eee;">
                        <td style="padding: 12px 0 8px 0; color: #666;">Total Amount</td>
                        <td style="padding: 12px 0 8px 0; text-align: right; font-weight: bold; font-size: 18px; color: #2d5a3d;">₹{booking['total_amount']:,.2f}</td>
                    </tr>
                </table>
            </div>
            
            {f'<p style="background: #fff3cd; padding: 12px; border-radius: 6px; color: #856404;"><strong>Special Requests:</strong> {booking["special_requests"]}</p>' if booking.get('special_requests') else ''}
            
            <p style="color: #666; font-size: 14px; margin-top: 20px;">
                If you have any questions, please don't hesitate to contact us.
            </p>
            
            <p style="margin-top: 30px;">
                Best regards,<br>
                <strong>{property_name}</strong>
            </p>
        </div>
        
        <div style="text-align: center; padding: 20px; color: #999; font-size: 12px;">
            <p>Powered by Booksetu</p>
        </div>
    </body>
    </html>
    """

def generate_owner_notification_email(booking: dict, room: dict, property_name: str) -> str:
    """Generate HTML email for owner new booking notification"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background: linear-gradient(135deg, #2d5a3d 0%, #1a3d2a 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 28px;">New Booking!</h1>
            <p style="color: #a8d5ba; margin: 10px 0 0 0;">{property_name}</p>
        </div>
        
        <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px;">
            <p style="font-size: 16px;">You have received a new booking.</p>
            
            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #2d5a3d;">
                <h3 style="margin: 0 0 15px 0; color: #2d5a3d;">Guest Information</h3>
                <table style="width: 100%; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Name</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{booking['guest_name']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Email</td>
                        <td style="padding: 8px 0; text-align: right;">{booking['guest_email']}</td>
                    </tr>
                    {f'<tr><td style="padding: 8px 0; color: #666;">Phone</td><td style="padding: 8px 0; text-align: right;">{booking["guest_phone"]}</td></tr>' if booking.get('guest_phone') else ''}
                </table>
            </div>
            
            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #f0ad4e;">
                <h3 style="margin: 0 0 15px 0; color: #f0ad4e;">Booking Details</h3>
                <table style="width: 100%; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Room</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{room['name']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Check-in</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{booking['check_in']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Check-out</td>
                        <td style="padding: 8px 0; text-align: right; font-weight: bold;">{booking['check_out']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Guests</td>
                        <td style="padding: 8px 0; text-align: right;">{booking['num_guests']}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; color: #666;">Source</td>
                        <td style="padding: 8px 0; text-align: right;"><span style="background: #e7f5ff; padding: 2px 8px; border-radius: 4px; font-size: 12px;">{booking.get('source', 'direct').upper()}</span></td>
                    </tr>
                    <tr style="border-top: 1px solid #eee;">
                        <td style="padding: 12px 0 8px 0; color: #666;">Total Amount</td>
                        <td style="padding: 12px 0 8px 0; text-align: right; font-weight: bold; font-size: 18px; color: #2d5a3d;">₹{booking['total_amount']:,.2f}</td>
                    </tr>
                </table>
            </div>
            
            {f'<p style="background: #fff3cd; padding: 12px; border-radius: 6px; color: #856404;"><strong>Special Requests:</strong> {booking["special_requests"]}</p>' if booking.get('special_requests') else ''}
            
            <p style="color: #666; font-size: 14px; margin-top: 20px;">
                Log in to Booksetu to manage this booking.
            </p>
        </div>
        
        <div style="text-align: center; padding: 20px; color: #999; font-size: 12px;">
            <p>Powered by Booksetu</p>
        </div>
    </body>
    </html>
    """

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    property_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    trial_ends = now + timedelta(days=FREE_TRIAL_DAYS)
    
    property_name = user_data.property_name or f"{user_data.name}'s Property"
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "property_name": property_name,  # Kept for backward compatibility
        "active_property_id": property_id,
        "created_at": now.isoformat(),
        "subscription_status": "trial",
        "trial_ends_at": trial_ends.isoformat(),
        "subscription_plan": None
    }
    
    # Create default property
    default_property = {
        "id": property_id,
        "user_id": user_id,
        "name": property_name,
        "address": "",
        "city": "",
        "state": "",
        "pincode": "",
        "phone": "",
        "email": user_data.email,
        "gstin": "",
        "check_in_time": "14:00",
        "check_out_time": "11:00",
        "is_default": True,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat()
    }
    
    await db.users.insert_one(user)
    await db.properties.insert_one(default_property)
    token = create_token(user_id, user_data.email)
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name,
            "property_name": property_name,
            "active_property_id": property_id,
            "subscription_status": "trial",
            "trial_ends_at": trial_ends.isoformat()
        }
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Migrate existing users: create default property if none exists
    if not user.get("active_property_id"):
        property_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        property_name = user.get("property_name", f"{user['name']}'s Property")
        
        default_property = {
            "id": property_id,
            "user_id": user["id"],
            "name": property_name,
            "address": "",
            "city": "",
            "state": "",
            "pincode": "",
            "phone": "",
            "email": user["email"],
            "gstin": "",
            "check_in_time": "14:00",
            "check_out_time": "11:00",
            "is_default": True,
            "created_at": now,
            "updated_at": now
        }
        
        await db.properties.insert_one(default_property)
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {"active_property_id": property_id}}
        )
        
        # Update existing rooms, bookings, etc. to link to this property
        await db.rooms.update_many(
            {"user_id": user["id"], "property_id": {"$exists": False}},
            {"$set": {"property_id": property_id}}
        )
        await db.bookings.update_many(
            {"user_id": user["id"], "property_id": {"$exists": False}},
            {"$set": {"property_id": property_id}}
        )
        await db.guests.update_many(
            {"user_id": user["id"], "property_id": {"$exists": False}},
            {"$set": {"property_id": property_id}}
        )
        await db.invoices.update_many(
            {"user_id": user["id"], "property_id": {"$exists": False}},
            {"$set": {"property_id": property_id}}
        )
        await db.rates.update_many(
            {"user_id": user["id"], "property_id": {"$exists": False}},
            {"$set": {"property_id": property_id}}
        )
        await db.ota_connections.update_many(
            {"user_id": user["id"], "property_id": {"$exists": False}},
            {"$set": {"property_id": property_id}}
        )
        
        user["active_property_id"] = property_id
    
    token = create_token(user["id"], user["email"])
    
    return {
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "property_name": user.get("property_name"),
            "active_property_id": user.get("active_property_id"),
            "subscription_status": user.get("subscription_status", "trial"),
            "trial_ends_at": user.get("trial_ends_at"),
            "subscription_plan": user.get("subscription_plan")
        }
    }

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return user

# ==================== PROPERTIES ROUTES ====================

@api_router.post("/properties")
async def create_property(property_data: PropertyCreate, user: dict = Depends(get_current_user)):
    # Check if user can create more properties
    can_create = await check_property_limit(user)
    if not can_create:
        plan = user.get("subscription_plan") or "basic"
        limit = SUBSCRIPTION_PLANS.get(plan, SUBSCRIPTION_PLANS["basic"])["properties_limit"]
        raise HTTPException(
            status_code=403, 
            detail=f"Property limit reached ({limit}). Upgrade to Professional plan for unlimited properties."
        )
    
    property_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Check if this is the first property (make it default)
    existing_count = await db.properties.count_documents({"user_id": user["id"]})
    
    new_property = {
        "id": property_id,
        "user_id": user["id"],
        **property_data.model_dump(),
        "is_default": existing_count == 0,
        "created_at": now,
        "updated_at": now
    }
    
    await db.properties.insert_one(new_property)
    new_property.pop("_id", None)
    return new_property

@api_router.get("/properties")
async def get_properties(user: dict = Depends(get_current_user)):
    properties = await db.properties.find({"user_id": user["id"]}, {"_id": 0}).to_list(100)
    
    # Get property limit info
    limit = await get_user_property_limit(user)
    
    return {
        "properties": properties,
        "limit": limit,
        "can_add_more": limit == -1 or len(properties) < limit
    }

@api_router.get("/properties/{property_id}")
async def get_property(property_id: str, user: dict = Depends(get_current_user)):
    prop = await db.properties.find_one({"id": property_id, "user_id": user["id"]}, {"_id": 0})
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop

@api_router.put("/properties/{property_id}")
async def update_property(property_id: str, property_data: PropertyUpdate, user: dict = Depends(get_current_user)):
    update_data = {k: v for k, v in property_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.properties.update_one(
        {"id": property_id, "user_id": user["id"]},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Property not found")
    
    prop = await db.properties.find_one({"id": property_id}, {"_id": 0})
    return prop

@api_router.delete("/properties/{property_id}")
async def delete_property(property_id: str, user: dict = Depends(get_current_user)):
    # Can't delete the default property if it's the only one
    prop = await db.properties.find_one({"id": property_id, "user_id": user["id"]})
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    
    property_count = await db.properties.count_documents({"user_id": user["id"]})
    if property_count <= 1:
        raise HTTPException(status_code=400, detail="Cannot delete your only property")
    
    # Delete property and all related data
    await db.properties.delete_one({"id": property_id, "user_id": user["id"]})
    await db.rooms.delete_many({"property_id": property_id, "user_id": user["id"]})
    await db.bookings.delete_many({"property_id": property_id, "user_id": user["id"]})
    await db.guests.delete_many({"property_id": property_id, "user_id": user["id"]})
    await db.invoices.delete_many({"property_id": property_id, "user_id": user["id"]})
    await db.rates.delete_many({"property_id": property_id, "user_id": user["id"]})
    await db.ota_connections.delete_many({"property_id": property_id, "user_id": user["id"]})
    
    # If this was the active property, switch to another
    if user.get("active_property_id") == property_id:
        new_default = await db.properties.find_one({"user_id": user["id"]}, {"_id": 0})
        if new_default:
            await db.users.update_one(
                {"id": user["id"]},
                {"$set": {"active_property_id": new_default["id"]}}
            )
    
    # If this was the default, make another one default
    if prop.get("is_default"):
        await db.properties.update_one(
            {"user_id": user["id"]},
            {"$set": {"is_default": True}}
        )
    
    return {"message": "Property deleted successfully"}

@api_router.post("/properties/{property_id}/set-active")
async def set_active_property(property_id: str, user: dict = Depends(get_current_user)):
    prop = await db.properties.find_one({"id": property_id, "user_id": user["id"]})
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"active_property_id": property_id}}
    )
    
    return {"message": "Active property updated", "active_property_id": property_id}

# ==================== TEAM MEMBERS ROUTES ====================

@api_router.post("/team-members")
async def add_team_member(member_data: TeamMemberAdd, user: dict = Depends(get_current_user)):
    """Add an existing Booksetu user as a team member to a property (Pro plan only)"""
    
    # Check if user has Pro plan
    can_add = await check_team_member_limit(user, member_data.property_id)
    if not can_add:
        raise HTTPException(
            status_code=403,
            detail="Team members feature is only available on Professional plan. Upgrade to add admin users."
        )
    
    # Verify property belongs to user
    prop = await db.properties.find_one({"id": member_data.property_id, "user_id": user["id"]})
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found or you don't own it")
    
    # Find the user to add by email
    member_user = await db.users.find_one({"email": member_data.email}, {"_id": 0, "password": 0})
    if not member_user:
        raise HTTPException(status_code=404, detail="User not found. They must have a Booksetu account first.")
    
    # Can't add yourself
    if member_user["id"] == user["id"]:
        raise HTTPException(status_code=400, detail="You cannot add yourself as a team member")
    
    # Check if already a team member
    existing = await db.team_members.find_one({
        "owner_id": user["id"],
        "member_id": member_user["id"],
        "property_id": member_data.property_id
    })
    if existing:
        if existing["status"] == "active":
            raise HTTPException(status_code=400, detail="This user is already a team member for this property")
        else:
            # Reactivate
            await db.team_members.update_one(
                {"id": existing["id"]},
                {"$set": {"status": "active", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            return {"message": "Team member reactivated", "id": existing["id"]}
    
    # Create team member record
    team_member_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    team_member = {
        "id": team_member_id,
        "owner_id": user["id"],
        "member_id": member_user["id"],
        "member_email": member_user["email"],
        "member_name": member_user.get("name", ""),
        "property_id": member_data.property_id,
        "property_name": prop.get("name", ""),
        "role": "admin",  # Limited admin - bookings & guests only
        "status": "active",
        "created_at": now,
        "updated_at": now
    }
    
    await db.team_members.insert_one(team_member)
    team_member.pop("_id", None)
    
    return team_member

@api_router.get("/team-members")
async def get_team_members(property_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get all team members for user's properties"""
    
    query = {"owner_id": user["id"]}
    if property_id:
        query["property_id"] = property_id
    
    team_members = await db.team_members.find(query, {"_id": 0}).to_list(100)
    
    # Get team member limit info
    limit = await get_user_team_member_limit(user)
    active_count = len([t for t in team_members if t["status"] == "active"])
    
    return {
        "team_members": team_members,
        "limit": limit,
        "active_count": active_count,
        "can_add_more": limit == -1 or active_count < limit
    }

@api_router.get("/team-members/my-access")
async def get_my_team_access(user: dict = Depends(get_current_user)):
    """Get properties where current user is a team member (not owner)"""
    
    team_access = await db.team_members.find({
        "member_id": user["id"],
        "status": "active"
    }, {"_id": 0}).to_list(100)
    
    # Get property details
    for access in team_access:
        prop = await db.properties.find_one({"id": access["property_id"]}, {"_id": 0, "name": 1, "city": 1})
        if prop:
            access["property_details"] = prop
        
        owner = await db.users.find_one({"id": access["owner_id"]}, {"_id": 0, "name": 1, "email": 1})
        if owner:
            access["owner_details"] = owner
    
    return {"team_access": team_access}

@api_router.delete("/team-members/{team_member_id}")
async def remove_team_member(team_member_id: str, user: dict = Depends(get_current_user)):
    """Remove a team member from a property"""
    
    # Find the team member record
    team_member = await db.team_members.find_one({"id": team_member_id})
    if not team_member:
        raise HTTPException(status_code=404, detail="Team member not found")
    
    # Verify ownership
    if team_member["owner_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="You can only remove team members from your own properties")
    
    # Soft delete - set status to removed
    await db.team_members.update_one(
        {"id": team_member_id},
        {"$set": {"status": "removed", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Team member removed successfully"}

@api_router.put("/team-members/{team_member_id}")
async def update_team_member(team_member_id: str, update_data: TeamMemberUpdate, user: dict = Depends(get_current_user)):
    """Update a team member's status"""
    
    team_member = await db.team_members.find_one({"id": team_member_id})
    if not team_member:
        raise HTTPException(status_code=404, detail="Team member not found")
    
    if team_member["owner_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="You can only update team members for your own properties")
    
    update_dict = {}
    if update_data.is_active is not None:
        update_dict["status"] = "active" if update_data.is_active else "inactive"
    
    if update_dict:
        update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.team_members.update_one({"id": team_member_id}, {"$set": update_dict})
    
    updated = await db.team_members.find_one({"id": team_member_id}, {"_id": 0})
    return updated

# ==================== ROOMS ROUTES ====================

@api_router.post("/rooms")
async def create_room(room_data: RoomCreate, property_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    # Use provided property_id or user's active property
    active_property = property_id or user.get("active_property_id")
    if not active_property:
        active_property = await get_active_property_id(user)
    
    if not active_property:
        raise HTTPException(status_code=400, detail="No property found. Please create a property first.")
    
    room_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    room = {
        "id": room_id,
        "user_id": user["id"],
        "property_id": active_property,
        **room_data.model_dump(),
        "created_at": now,
        "updated_at": now
    }
    
    await db.rooms.insert_one(room)
    room.pop("_id", None)
    return room

@api_router.get("/rooms")
async def get_rooms(property_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    # Filter by property if specified, otherwise use active property
    active_property = property_id or user.get("active_property_id")
    
    query = {"user_id": user["id"]}
    if active_property:
        query["property_id"] = active_property
    
    rooms = await db.rooms.find(query, {"_id": 0}).to_list(1000)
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
    
    # Get property_id from room
    property_id = room.get("property_id") or user.get("active_property_id")
    
    booking_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    booking = {
        "id": booking_id,
        "user_id": user["id"],
        "property_id": property_id,
        **booking_data.model_dump(),
        "status": "confirmed",
        "created_at": now,
        "updated_at": now
    }
    
    await db.bookings.insert_one(booking)
    
    # Also add/update guest
    existing_guest = await db.guests.find_one({"email": booking_data.guest_email, "user_id": user["id"], "property_id": property_id})
    if not existing_guest:
        guest = {
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "property_id": property_id,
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
    
    # Get property name for email
    prop = await db.properties.find_one({"id": property_id}, {"_id": 0, "name": 1})
    property_name = prop.get("name") if prop else user.get("property_name", "Your Property")
    room_info = {"name": room.get("name", "Room"), **room}
    
    # Email to guest (booking confirmation)
    if booking_data.guest_email:
        guest_email_html = generate_booking_confirmation_email(booking, room_info, property_name)
        asyncio.create_task(send_email_async(
            booking_data.guest_email,
            f"Booking Confirmed - {property_name}",
            guest_email_html
        ))
    
    # Email to owner (new booking notification)
    owner_email_html = generate_owner_notification_email(booking, room_info, property_name)
    asyncio.create_task(send_email_async(
        user["email"],
        f"New Booking: {booking_data.guest_name} - {room_info['name']}",
        owner_email_html
    ))
    
    return {**booking, "_id": None}

@api_router.get("/bookings")
async def get_bookings(
    status: Optional[str] = None,
    room_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    property_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    active_property = property_id or user.get("active_property_id")
    
    query = {"user_id": user["id"]}
    if active_property:
        query["property_id"] = active_property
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

# ==================== CALENDAR EXPORT (iCal) ====================

def generate_calendar_token(user_id: str, property_id: str) -> str:
    """Generate a unique token for calendar access"""
    secret = os.environ.get('JWT_SECRET', 'default-secret')
    data = f"{user_id}:{property_id}:{secret}"
    return hashlib.sha256(data.encode()).hexdigest()[:32]

@api_router.get("/calendar/export/token")
async def get_calendar_export_token(property_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get the calendar export URL with token for sharing with OTA platforms"""
    active_property = property_id or user.get("active_property_id")
    
    if not active_property:
        raise HTTPException(status_code=400, detail="No property selected")
    
    # Verify property belongs to user
    prop = await db.properties.find_one({"id": active_property, "user_id": user["id"]})
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    
    token = generate_calendar_token(user["id"], active_property)
    
    # Get base URL from environment
    base_url = os.environ.get('BACKEND_URL', '')
    if not base_url:
        raise HTTPException(status_code=500, detail="Server URL not configured")
    
    calendar_url = f"{base_url}/api/calendar/ical/{active_property}/{token}"
    
    return {
        "calendar_url": calendar_url,
        "property_id": active_property,
        "property_name": prop.get("name"),
        "instructions": "Copy this URL and paste it into your OTA platform's calendar sync settings"
    }

@api_router.get("/calendar/ical/{property_id}/{token}")
async def export_ical_calendar(property_id: str, token: str):
    """Export bookings as iCal format for OTA platforms"""
    
    # Find the property and verify token
    prop = await db.properties.find_one({"id": property_id})
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    
    user_id = prop["user_id"]
    expected_token = generate_calendar_token(user_id, property_id)
    
    if token != expected_token:
        raise HTTPException(status_code=403, detail="Invalid calendar token")
    
    # Get all bookings for this property
    bookings = await db.bookings.find({
        "user_id": user_id,
        "property_id": property_id,
        "status": {"$in": ["confirmed", "pending"]}
    }, {"_id": 0}).to_list(1000)
    
    # Get room names
    room_ids = list(set(b["room_id"] for b in bookings))
    rooms = await db.rooms.find({"id": {"$in": room_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    room_map = {r["id"]: r["name"] for r in rooms}
    
    # Generate iCal content
    now = datetime.now(timezone.utc)
    property_name = prop.get("name", "Property")
    
    ical_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:-//Booksetu//{property_name}//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{property_name} Bookings",
        f"X-WR-TIMEZONE:Asia/Kolkata",
    ]
    
    for booking in bookings:
        room_name = room_map.get(booking["room_id"], "Room")
        check_in = booking["check_in"].replace("-", "")
        check_out = booking["check_out"].replace("-", "")
        
        # Create unique ID for event
        event_uid = f"{booking['id']}@booksetu.com"
        
        # Format created_at for DTSTAMP
        created = booking.get("created_at", now.isoformat())
        if isinstance(created, str):
            try:
                created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                dtstamp = created_dt.strftime("%Y%m%dT%H%M%SZ")
            except:
                dtstamp = now.strftime("%Y%m%dT%H%M%SZ")
        else:
            dtstamp = now.strftime("%Y%m%dT%H%M%SZ")
        
        ical_lines.extend([
            "BEGIN:VEVENT",
            f"UID:{event_uid}",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART;VALUE=DATE:{check_in}",
            f"DTEND;VALUE=DATE:{check_out}",
            f"SUMMARY:{room_name} - {booking['guest_name']}",
            f"DESCRIPTION:Guest: {booking['guest_name']}\\nEmail: {booking.get('guest_email', 'N/A')}\\nPhone: {booking.get('guest_phone', 'N/A')}\\nGuests: {booking.get('num_guests', 1)}\\nAmount: ₹{booking.get('total_amount', 0):,.2f}",
            f"LOCATION:{property_name}",
            f"STATUS:CONFIRMED",
            "TRANSP:OPAQUE",
            "END:VEVENT",
        ])
    
    ical_lines.append("END:VCALENDAR")
    
    ical_content = "\r\n".join(ical_lines)
    
    return Response(
        content=ical_content,
        media_type="text/calendar",
        headers={
            "Content-Disposition": f'attachment; filename="{property_name.replace(" ", "_")}_bookings.ics"'
        }
    )

# ==================== CALENDAR IMPORT (iCal) ====================

import httpx

def parse_ical_content(ical_content: str) -> List[Dict[str, Any]]:
    """Parse iCal content and extract events"""
    events = []
    current_event = None
    
    lines = ical_content.replace('\r\n ', '').replace('\r\n\t', '').split('\r\n')
    if len(lines) == 1:
        lines = ical_content.replace('\n ', '').replace('\n\t', '').split('\n')
    
    for line in lines:
        line = line.strip()
        if line == "BEGIN:VEVENT":
            current_event = {}
        elif line == "END:VEVENT" and current_event is not None:
            events.append(current_event)
            current_event = None
        elif current_event is not None and ":" in line:
            # Handle properties with parameters (e.g., DTSTART;VALUE=DATE:20260110)
            if ";" in line.split(":")[0]:
                key = line.split(";")[0]
                value = line.split(":")[-1]
            else:
                key, value = line.split(":", 1)
            current_event[key.upper()] = value
    
    return events

def parse_ical_date(date_str: str) -> Optional[str]:
    """Parse iCal date format to YYYY-MM-DD"""
    try:
        # Handle DATE format (YYYYMMDD)
        if len(date_str) == 8:
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
        # Handle DATETIME format (YYYYMMDDTHHMMSS or YYYYMMDDTHHMMSSZ)
        if len(date_str) >= 15:
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
        return None
    except:
        return None

@api_router.get("/calendar/imports")
async def get_calendar_imports(user: dict = Depends(get_current_user)):
    """Get all calendar imports for the current property"""
    active_property = user.get("active_property_id")
    if not active_property:
        return []
    
    imports = await db.calendar_imports.find(
        {"user_id": user["id"], "property_id": active_property},
        {"_id": 0}
    ).to_list(100)
    
    return imports

@api_router.post("/calendar/imports")
async def create_calendar_import(import_data: CalendarImportCreate, user: dict = Depends(get_current_user)):
    """Add a new calendar import URL"""
    active_property = user.get("active_property_id")
    if not active_property:
        raise HTTPException(status_code=400, detail="No property selected")
    
    # Validate URL
    if not import_data.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid URL format")
    
    # Check for duplicate
    existing = await db.calendar_imports.find_one({
        "user_id": user["id"],
        "property_id": active_property,
        "url": import_data.url
    })
    if existing:
        raise HTTPException(status_code=400, detail="This calendar URL is already imported")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Auto-detect platform from URL
    platform = import_data.platform.lower()
    if not platform or platform == "other":
        url_lower = import_data.url.lower()
        if "airbnb" in url_lower:
            platform = "airbnb"
        elif "booking.com" in url_lower:
            platform = "booking"
        elif "vrbo" in url_lower or "homeaway" in url_lower:
            platform = "vrbo"
        elif "google" in url_lower:
            platform = "google"
        elif "tripadvisor" in url_lower:
            platform = "tripadvisor"
        else:
            platform = "other"
    
    calendar_import = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "property_id": active_property,
        "url": import_data.url,
        "platform": platform,
        "name": import_data.name or f"{platform.title()} Calendar",
        "is_active": True,
        "last_sync": None,
        "last_sync_status": None,
        "events_count": 0,
        "created_at": now,
        "updated_at": now
    }
    
    await db.calendar_imports.insert_one(calendar_import)
    del calendar_import["_id"]
    
    return calendar_import

@api_router.delete("/calendar/imports/{import_id}")
async def delete_calendar_import(import_id: str, user: dict = Depends(get_current_user)):
    """Delete a calendar import and its external bookings"""
    cal_import = await db.calendar_imports.find_one({
        "id": import_id,
        "user_id": user["id"]
    })
    
    if not cal_import:
        raise HTTPException(status_code=404, detail="Calendar import not found")
    
    # Delete associated external bookings
    await db.external_bookings.delete_many({"import_id": import_id})
    
    # Delete the import
    await db.calendar_imports.delete_one({"id": import_id})
    
    return {"message": "Calendar import deleted successfully"}

@api_router.post("/calendar/imports/{import_id}/sync")
async def sync_calendar_import(import_id: str, user: dict = Depends(get_current_user)):
    """Fetch and sync events from an imported calendar"""
    cal_import = await db.calendar_imports.find_one({
        "id": import_id,
        "user_id": user["id"]
    })
    
    if not cal_import:
        raise HTTPException(status_code=404, detail="Calendar import not found")
    
    now = datetime.now(timezone.utc).isoformat()
    
    try:
        # Fetch the iCal content
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(cal_import["url"])
            response.raise_for_status()
            ical_content = response.text
        
        # Parse the iCal content
        events = parse_ical_content(ical_content)
        
        # Delete old external bookings from this import
        await db.external_bookings.delete_many({"import_id": import_id})
        
        # Create new external bookings
        imported_count = 0
        for event in events:
            dtstart = event.get("DTSTART")
            dtend = event.get("DTEND")
            
            if not dtstart:
                continue
            
            check_in = parse_ical_date(dtstart)
            check_out = parse_ical_date(dtend) if dtend else check_in
            
            if not check_in:
                continue
            
            # Skip past events (more than 30 days ago)
            try:
                check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
                if check_in_date < datetime.now() - timedelta(days=30):
                    continue
            except:
                pass
            
            summary = event.get("SUMMARY", "External Booking")
            uid = event.get("UID", str(uuid.uuid4()))
            
            external_booking = {
                "id": str(uuid.uuid4()),
                "external_uid": uid,
                "import_id": import_id,
                "user_id": user["id"],
                "property_id": cal_import["property_id"],
                "platform": cal_import["platform"],
                "summary": summary,
                "check_in": check_in,
                "check_out": check_out,
                "description": event.get("DESCRIPTION", ""),
                "created_at": now
            }
            
            await db.external_bookings.insert_one(external_booking)
            imported_count += 1
        
        # Update import status
        await db.calendar_imports.update_one(
            {"id": import_id},
            {"$set": {
                "last_sync": now,
                "last_sync_status": "success",
                "events_count": imported_count,
                "updated_at": now
            }}
        )
        
        return {
            "message": f"Successfully synced {imported_count} events",
            "events_count": imported_count,
            "last_sync": now
        }
        
    except httpx.HTTPError as e:
        await db.calendar_imports.update_one(
            {"id": import_id},
            {"$set": {
                "last_sync": now,
                "last_sync_status": f"error: {str(e)}",
                "updated_at": now
            }}
        )
        raise HTTPException(status_code=400, detail=f"Failed to fetch calendar: {str(e)}")
    except Exception as e:
        await db.calendar_imports.update_one(
            {"id": import_id},
            {"$set": {
                "last_sync": now,
                "last_sync_status": f"error: {str(e)}",
                "updated_at": now
            }}
        )
        raise HTTPException(status_code=500, detail=f"Failed to sync calendar: {str(e)}")

@api_router.get("/calendar/external-bookings")
async def get_external_bookings(user: dict = Depends(get_current_user)):
    """Get all external bookings (imported from OTA calendars) for the current property"""
    active_property = user.get("active_property_id")
    if not active_property:
        return []
    
    # Get external bookings
    external_bookings = await db.external_bookings.find(
        {"user_id": user["id"], "property_id": active_property},
        {"_id": 0}
    ).to_list(500)
    
    return external_bookings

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
    
    if not razorpay_client:
        raise HTTPException(status_code=503, detail="Payment gateway not configured. Please add Razorpay API keys.")
    
    plan_details = SUBSCRIPTION_PLANS[plan]
    amount_paise = int(plan_details["price"] * 100)  # Razorpay expects amount in paise
    
    # Create Razorpay order
    order_data = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": f"sub_{user['id'][:8]}_{plan}",
        "notes": {
            "user_id": user["id"],
            "plan": plan,
            "type": "subscription"
        }
    }
    
    try:
        order = razorpay_client.order.create(data=order_data)
        
        # Create payment transaction record
        transaction = {
            "id": str(uuid.uuid4()),
            "order_id": order["id"],
            "user_id": user["id"],
            "amount": plan_details["price"],
            "currency": "inr",
            "plan": plan,
            "payment_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.payment_transactions.insert_one(transaction)
        
        return {
            "order_id": order["id"],
            "amount": amount_paise,
            "currency": "INR",
            "key_id": RAZORPAY_KEY_ID,
            "plan": plan,
            "plan_name": plan_details["name"],
            "user_name": user.get("name", ""),
            "user_email": user.get("email", "")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create order: {str(e)}")

@api_router.post("/subscription/verify-payment")
async def verify_razorpay_payment(request: Request, user: dict = Depends(get_current_user)):
    data = await request.json()
    order_id = data.get("razorpay_order_id")
    payment_id = data.get("razorpay_payment_id")
    signature = data.get("razorpay_signature")
    
    if not all([order_id, payment_id, signature]):
        raise HTTPException(status_code=400, detail="Missing payment details")
    
    if not razorpay_client:
        raise HTTPException(status_code=503, detail="Payment gateway not configured")
    
    # Verify signature
    try:
        razorpay_client.utility.verify_payment_signature({
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        })
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Payment verification failed")
    
    # Update transaction
    transaction = await db.payment_transactions.find_one({"order_id": order_id})
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    await db.payment_transactions.update_one(
        {"order_id": order_id},
        {"$set": {
            "payment_id": payment_id,
            "payment_status": "paid",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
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
    
    return {"status": "success", "message": "Payment verified and subscription activated"}

@api_router.get("/subscription/checkout/status/{order_id}")
async def get_checkout_status(order_id: str, request: Request, user: dict = Depends(get_current_user)):
    transaction = await db.payment_transactions.find_one({"order_id": order_id, "user_id": user["id"]})
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    return {
        "status": transaction.get("payment_status", "pending"),
        "payment_status": transaction.get("payment_status", "pending"),
        "amount_total": transaction.get("amount", 0),
        "currency": transaction.get("currency", "inr"),
        "plan": transaction.get("plan")
    }

@api_router.get("/subscription/razorpay-status")
async def get_razorpay_status():
    """Check if Razorpay is configured"""
    return {
        "configured": razorpay_client is not None,
        "key_id": RAZORPAY_KEY_ID if razorpay_client else None
    }

@api_router.get("/settings/email-status")
async def get_email_status():
    """Check if email notifications are configured"""
    return {
        "configured": EMAIL_CONFIGURED,
        "sender_email": SENDER_EMAIL if EMAIL_CONFIGURED else None,
        "message": "Email notifications enabled" if EMAIL_CONFIGURED else "Add RESEND_API_KEY to enable email notifications (get key from resend.com)"
    }

# ==================== DASHBOARD STATS ====================

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(property_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    active_property = property_id or user.get("active_property_id")
    
    # Build query filter
    base_query = {"user_id": user["id"]}
    if active_property:
        base_query["property_id"] = active_property
    
    # Get counts
    rooms_count = await db.rooms.count_documents(base_query)
    bookings_count = await db.bookings.count_documents(base_query)
    guests_count = await db.guests.count_documents(base_query)
    
    # Get revenue this month
    first_day = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_query = {**base_query, "created_at": {"$gte": first_day.isoformat()}}
    monthly_bookings = await db.bookings.find(monthly_query, {"_id": 0, "total_amount": 1}).to_list(1000)
    monthly_revenue = sum(b.get("total_amount", 0) for b in monthly_bookings)
    
    # Get upcoming bookings
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    upcoming_query = {
        **base_query,
        "check_in": {"$gte": today},
        "status": {"$in": ["confirmed", "pending"]}
    }
    upcoming_bookings = await db.bookings.find(upcoming_query, {"_id": 0}).sort("check_in", 1).to_list(5)
    
    # Get recent activity
    recent_bookings = await db.bookings.find(base_query, {"_id": 0}).sort("created_at", -1).to_list(10)
    
    # Get occupancy rate
    total_rooms = rooms_count or 1
    today_query = {
        **base_query,
        "check_in": {"$lte": today},
        "check_out": {"$gte": today},
        "status": "confirmed"
    }
    today_bookings = await db.bookings.count_documents(today_query)
    occupancy_rate = (today_bookings / total_rooms) * 100 if total_rooms > 0 else 0
    
    # Get active property info
    active_property_info = None
    if active_property:
        active_property_info = await db.properties.find_one({"id": active_property}, {"_id": 0, "id": 1, "name": 1})
    
    return {
        "rooms_count": rooms_count,
        "bookings_count": bookings_count,
        "guests_count": guests_count,
        "monthly_revenue": monthly_revenue,
        "occupancy_rate": round(occupancy_rate, 1),
        "upcoming_bookings": upcoming_bookings,
        "recent_activity": recent_bookings,
        "active_property": active_property_info
    }

# ==================== CALENDAR DATA ====================

@api_router.get("/calendar/bookings")
async def get_calendar_bookings(
    start: str,
    end: str,
    property_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    active_property = property_id or user.get("active_property_id")
    
    query = {"user_id": user["id"]}
    if active_property:
        query["property_id"] = active_property
    
    query["$or"] = [
        {"check_in": {"$gte": start, "$lte": end}},
        {"check_out": {"$gte": start, "$lte": end}},
        {"$and": [{"check_in": {"$lte": start}}, {"check_out": {"$gte": end}}]}
    ]
    
    bookings = await db.bookings.find(query, {"_id": 0}).to_list(1000)
    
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
