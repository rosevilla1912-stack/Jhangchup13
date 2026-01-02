#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime, timedelta
import uuid

class PropertyManagementAPITester:
    def __init__(self, base_url="https://room-manager-17.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.created_resources = {
            'rooms': [],
            'bookings': [],
            'rates': [],
            'guests': [],
            'invoices': [],
            'ota_connections': []
        }

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {method} {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json() if response.content else {}
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json() if response.content else {}
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_user_registration(self):
        """Test user registration with 6-month trial"""
        timestamp = datetime.now().strftime('%H%M%S')
        test_data = {
            "name": f"Test User {timestamp}",
            "email": f"test{timestamp}@example.com",
            "password": "TestPass123!",
            "property_name": f"Test Property {timestamp}"
        }
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data=test_data
        )
        
        if success and 'token' in response:
            self.token = response['token']
            self.user_id = response['user']['id']
            print(f"   ✓ Token received: {self.token[:20]}...")
            print(f"   ✓ User ID: {self.user_id}")
            print(f"   ✓ Trial status: {response['user']['subscription_status']}")
            return True
        return False

    def test_user_login(self):
        """Test user login"""
        # First register a user for login test
        timestamp = datetime.now().strftime('%H%M%S') + "login"
        register_data = {
            "name": f"Login Test User {timestamp}",
            "email": f"login{timestamp}@example.com",
            "password": "LoginPass123!",
            "property_name": f"Login Test Property {timestamp}"
        }
        
        # Register user
        success, _ = self.run_test(
            "Register User for Login Test",
            "POST",
            "auth/register",
            200,
            data=register_data
        )
        
        if not success:
            return False
        
        # Now test login
        login_data = {
            "email": register_data["email"],
            "password": register_data["password"]
        }
        
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and 'token' in response:
            print(f"   ✓ Login successful with token: {response['token'][:20]}...")
            return True
        return False

    def test_get_current_user(self):
        """Test getting current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        
        if success:
            print(f"   ✓ User info retrieved: {response.get('name', 'Unknown')}")
            return True
        return False

    def test_room_crud(self):
        """Test room CRUD operations"""
        # Create room
        room_data = {
            "name": "Test Room 101",
            "room_type": "Deluxe",
            "description": "A beautiful test room",
            "amenities": ["WiFi", "AC", "TV"],
            "max_guests": 2,
            "base_rate": 150.00,
            "status": "available"
        }
        
        success, response = self.run_test(
            "Create Room",
            "POST",
            "rooms",
            200,
            data=room_data
        )
        
        if not success:
            return False
        
        room_id = response.get('id')
        if room_id:
            self.created_resources['rooms'].append(room_id)
            print(f"   ✓ Room created with ID: {room_id}")
        
        # Get all rooms
        success, response = self.run_test(
            "Get All Rooms",
            "GET",
            "rooms",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} rooms")
        
        # Get specific room
        if room_id:
            success, response = self.run_test(
                "Get Specific Room",
                "GET",
                f"rooms/{room_id}",
                200
            )
            
            if not success:
                return False
            
            print(f"   ✓ Retrieved room: {response.get('name', 'Unknown')}")
        
        # Update room
        if room_id:
            update_data = {
                "name": "Updated Test Room 101",
                "base_rate": 175.00
            }
            
            success, response = self.run_test(
                "Update Room",
                "PUT",
                f"rooms/{room_id}",
                200,
                data=update_data
            )
            
            if not success:
                return False
            
            print(f"   ✓ Room updated: {response.get('name', 'Unknown')}")
        
        return True

    def test_booking_crud(self):
        """Test booking CRUD operations"""
        # Need a room first
        if not self.created_resources['rooms']:
            print("   ⚠️ No rooms available for booking test")
            return False
        
        room_id = self.created_resources['rooms'][0]
        
        # Create booking
        booking_data = {
            "room_id": room_id,
            "guest_name": "John Doe",
            "guest_email": "john.doe@example.com",
            "guest_phone": "+1234567890",
            "check_in": (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'),
            "check_out": (datetime.now() + timedelta(days=3)).strftime('%Y-%m-%d'),
            "num_guests": 2,
            "special_requests": "Late check-in",
            "source": "direct",
            "total_amount": 300.00
        }
        
        success, response = self.run_test(
            "Create Booking",
            "POST",
            "bookings",
            200,
            data=booking_data
        )
        
        if not success:
            return False
        
        booking_id = response.get('id')
        if booking_id:
            self.created_resources['bookings'].append(booking_id)
            print(f"   ✓ Booking created with ID: {booking_id}")
        
        # Get all bookings
        success, response = self.run_test(
            "Get All Bookings",
            "GET",
            "bookings",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} bookings")
        
        # Get specific booking
        if booking_id:
            success, response = self.run_test(
                "Get Specific Booking",
                "GET",
                f"bookings/{booking_id}",
                200
            )
            
            if not success:
                return False
            
            print(f"   ✓ Retrieved booking for: {response.get('guest_name', 'Unknown')}")
        
        # Update booking
        if booking_id:
            update_data = {
                "status": "confirmed",
                "special_requests": "Updated: Late check-in requested"
            }
            
            success, response = self.run_test(
                "Update Booking",
                "PUT",
                f"bookings/{booking_id}",
                200,
                data=update_data
            )
            
            if not success:
                return False
            
            print(f"   ✓ Booking updated: {response.get('status', 'Unknown')}")
        
        return True

    def test_rate_management(self):
        """Test rate management"""
        if not self.created_resources['rooms']:
            print("   ⚠️ No rooms available for rate test")
            return False
        
        room_id = self.created_resources['rooms'][0]
        
        # Create rate
        rate_data = {
            "room_id": room_id,
            "name": "Weekend Special",
            "rate_type": "weekend",
            "amount": 200.00,
            "days_of_week": [5, 6]  # Saturday, Sunday
        }
        
        success, response = self.run_test(
            "Create Rate",
            "POST",
            "rates",
            200,
            data=rate_data
        )
        
        if not success:
            return False
        
        rate_id = response.get('id')
        if rate_id:
            self.created_resources['rates'].append(rate_id)
            print(f"   ✓ Rate created with ID: {rate_id}")
        
        # Get all rates
        success, response = self.run_test(
            "Get All Rates",
            "GET",
            "rates",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} rates")
        
        return True

    def test_guest_management(self):
        """Test guest management"""
        # Create guest
        guest_data = {
            "name": "Jane Smith",
            "email": "jane.smith@example.com",
            "phone": "+1987654321",
            "address": "123 Main St, City, State",
            "notes": "VIP guest"
        }
        
        success, response = self.run_test(
            "Create Guest",
            "POST",
            "guests",
            200,
            data=guest_data
        )
        
        if not success:
            return False
        
        guest_id = response.get('id')
        if guest_id:
            self.created_resources['guests'].append(guest_id)
            print(f"   ✓ Guest created with ID: {guest_id}")
        
        # Get all guests
        success, response = self.run_test(
            "Get All Guests",
            "GET",
            "guests",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} guests")
        
        return True

    def test_invoice_management(self):
        """Test invoice management"""
        if not self.created_resources['bookings']:
            print("   ⚠️ No bookings available for invoice test")
            return False
        
        booking_id = self.created_resources['bookings'][0]
        
        # Create invoice
        invoice_data = {
            "booking_id": booking_id,
            "items": [
                {
                    "description": "Room Accommodation",
                    "quantity": 2,
                    "amount": 150.00
                },
                {
                    "description": "Cleaning Fee",
                    "quantity": 1,
                    "amount": 25.00
                }
            ],
            "tax_rate": 10.0,
            "notes": "Thank you for your stay!"
        }
        
        success, response = self.run_test(
            "Create Invoice",
            "POST",
            "invoices",
            200,
            data=invoice_data
        )
        
        if not success:
            return False
        
        invoice_id = response.get('id')
        if invoice_id:
            self.created_resources['invoices'].append(invoice_id)
            print(f"   ✓ Invoice created with ID: {invoice_id}")
            print(f"   ✓ Invoice number: {response.get('invoice_number', 'Unknown')}")
            print(f"   ✓ Total amount: ${response.get('total', 0):.2f}")
        
        # Get all invoices
        success, response = self.run_test(
            "Get All Invoices",
            "GET",
            "invoices",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} invoices")
        
        # Test PDF download
        if invoice_id:
            success, response = self.run_test(
                "Download Invoice PDF",
                "GET",
                f"invoices/{invoice_id}/pdf",
                200
            )
            
            if success:
                print(f"   ✓ PDF download successful")
        
        return True

    def test_ota_connections(self):
        """Test OTA connections (mocked)"""
        # Create OTA connection
        ota_data = {
            "platform": "airbnb",
            "api_key": "test_api_key_123",
            "property_id": "test_property_456",
            "is_active": True
        }
        
        success, response = self.run_test(
            "Create OTA Connection",
            "POST",
            "ota-connections",
            200,
            data=ota_data
        )
        
        if not success:
            return False
        
        connection_id = response.get('id')
        if connection_id:
            self.created_resources['ota_connections'].append(connection_id)
            print(f"   ✓ OTA connection created with ID: {connection_id}")
            print(f"   ✓ Platform: {response.get('platform', 'Unknown')}")
            print(f"   ✓ Status: {response.get('status', 'Unknown')}")
        
        # Get all connections
        success, response = self.run_test(
            "Get All OTA Connections",
            "GET",
            "ota-connections",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} OTA connections")
        
        # Test sync (mocked)
        if connection_id:
            success, response = self.run_test(
                "Sync OTA Connection",
                "POST",
                f"ota-connections/{connection_id}/sync",
                200
            )
            
            if success:
                print(f"   ✓ OTA sync successful: {response.get('message', 'Unknown')}")
        
        return True

    def test_subscription_management(self):
        """Test subscription management"""
        # Get subscription plans
        success, response = self.run_test(
            "Get Subscription Plans",
            "GET",
            "subscription/plans",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} subscription plans")
        for plan_key, plan_data in response.items():
            print(f"     - {plan_data['name']}: ${plan_data['price']}/month")
        
        # Get subscription status
        success, response = self.run_test(
            "Get Subscription Status",
            "GET",
            "subscription/status",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Subscription status: {response.get('status', 'Unknown')}")
        print(f"   ✓ Trial active: {response.get('is_trial_active', False)}")
        print(f"   ✓ Days remaining: {response.get('days_remaining', 0)}")
        
        return True

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        success, response = self.run_test(
            "Get Dashboard Stats",
            "GET",
            "dashboard/stats",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Rooms count: {response.get('rooms_count', 0)}")
        print(f"   ✓ Bookings count: {response.get('bookings_count', 0)}")
        print(f"   ✓ Guests count: {response.get('guests_count', 0)}")
        print(f"   ✓ Monthly revenue: ${response.get('monthly_revenue', 0):.2f}")
        print(f"   ✓ Occupancy rate: {response.get('occupancy_rate', 0)}%")
        
        return True

    def test_calendar_bookings(self):
        """Test calendar bookings"""
        start_date = datetime.now().strftime('%Y-%m-%d')
        end_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        
        success, response = self.run_test(
            "Get Calendar Bookings",
            "GET",
            f"calendar/bookings?start={start_date}&end={end_date}",
            200
        )
        
        if not success:
            return False
        
        print(f"   ✓ Retrieved {len(response)} calendar bookings")
        
        return True

    def cleanup_resources(self):
        """Clean up created test resources"""
        print("\n🧹 Cleaning up test resources...")
        
        # Delete in reverse order of dependencies
        for invoice_id in self.created_resources['invoices']:
            self.run_test(f"Delete Invoice {invoice_id}", "DELETE", f"invoices/{invoice_id}", 200)
        
        for connection_id in self.created_resources['ota_connections']:
            self.run_test(f"Delete OTA Connection {connection_id}", "DELETE", f"ota-connections/{connection_id}", 200)
        
        for rate_id in self.created_resources['rates']:
            self.run_test(f"Delete Rate {rate_id}", "DELETE", f"rates/{rate_id}", 200)
        
        for booking_id in self.created_resources['bookings']:
            self.run_test(f"Delete Booking {booking_id}", "DELETE", f"bookings/{booking_id}", 200)
        
        for room_id in self.created_resources['rooms']:
            self.run_test(f"Delete Room {room_id}", "DELETE", f"rooms/{room_id}", 200)

def main():
    print("🏨 Property Management System API Testing")
    print("=" * 50)
    
    tester = PropertyManagementAPITester()
    
    # Test sequence
    test_functions = [
        ("User Registration", tester.test_user_registration),
        ("User Login", tester.test_user_login),
        ("Get Current User", tester.test_get_current_user),
        ("Room CRUD Operations", tester.test_room_crud),
        ("Booking CRUD Operations", tester.test_booking_crud),
        ("Rate Management", tester.test_rate_management),
        ("Guest Management", tester.test_guest_management),
        ("Invoice Management", tester.test_invoice_management),
        ("OTA Connections", tester.test_ota_connections),
        ("Subscription Management", tester.test_subscription_management),
        ("Dashboard Statistics", tester.test_dashboard_stats),
        ("Calendar Bookings", tester.test_calendar_bookings),
    ]
    
    failed_tests = []
    
    for test_name, test_func in test_functions:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if not test_func():
                failed_tests.append(test_name)
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {str(e)}")
            failed_tests.append(test_name)
    
    # Cleanup
    tester.cleanup_resources()
    
    # Print results
    print(f"\n{'='*50}")
    print(f"📊 Test Results Summary")
    print(f"{'='*50}")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if failed_tests:
        print(f"\n❌ Failed test categories:")
        for test in failed_tests:
            print(f"   - {test}")
    else:
        print(f"\n✅ All test categories passed!")
    
    return 0 if len(failed_tests) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())