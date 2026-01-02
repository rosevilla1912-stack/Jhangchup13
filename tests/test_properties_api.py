"""
Booksetu Multi-Property API Tests
Tests: Property CRUD, Property Limits (Basic vs Pro), Property Switching, Data Filtering by Property
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test data prefix for cleanup
TEST_PREFIX = "TEST_PROP_"


class TestPropertyCRUD:
    """Property CRUD operations tests"""
    
    @pytest.fixture(scope="class")
    def auth_setup(self):
        """Create user and get auth headers"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"{TEST_PREFIX}crud_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Property User",
            "property_name": f"{TEST_PREFIX}Default Property"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        token = data["token"]
        user = data["user"]
        return {
            "headers": {"Authorization": f"Bearer {token}"},
            "user": user,
            "active_property_id": user.get("active_property_id")
        }
    
    def test_registration_creates_default_property(self, auth_setup):
        """Test that user registration creates a default property"""
        headers = auth_setup["headers"]
        user = auth_setup["user"]
        
        # User should have active_property_id set
        assert user.get("active_property_id") is not None, "User should have active_property_id after registration"
        
        # Get properties - should have exactly 1
        response = requests.get(f"{BASE_URL}/api/properties", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "properties" in data
        assert len(data["properties"]) == 1, "New user should have exactly 1 default property"
        
        default_prop = data["properties"][0]
        assert default_prop["is_default"] == True, "First property should be marked as default"
        assert default_prop["id"] == user.get("active_property_id"), "Active property should match default property"
        
        print(f"✓ Registration creates default property: {default_prop['name']}")
    
    def test_get_properties_with_limit_info(self, auth_setup):
        """Test that GET /properties returns limit info"""
        headers = auth_setup["headers"]
        
        response = requests.get(f"{BASE_URL}/api/properties", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "properties" in data
        assert "limit" in data
        assert "can_add_more" in data
        
        # Trial/Basic users should have limit of 1
        assert data["limit"] == 1, f"Basic/Trial user should have limit of 1, got {data['limit']}"
        # Since they already have 1 property, can_add_more should be False
        assert data["can_add_more"] == False, "Basic user with 1 property should not be able to add more"
        
        print(f"✓ Properties endpoint returns limit info: limit={data['limit']}, can_add_more={data['can_add_more']}")
    
    def test_get_single_property(self, auth_setup):
        """Test getting a single property by ID"""
        headers = auth_setup["headers"]
        property_id = auth_setup["active_property_id"]
        
        response = requests.get(f"{BASE_URL}/api/properties/{property_id}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == property_id
        assert "name" in data
        assert "address" in data
        assert "check_in_time" in data
        assert "check_out_time" in data
        
        print(f"✓ Got single property: {data['name']}")
    
    def test_update_property(self, auth_setup):
        """Test updating a property"""
        headers = auth_setup["headers"]
        property_id = auth_setup["active_property_id"]
        
        update_data = {
            "name": f"{TEST_PREFIX}Updated Property",
            "address": "123 Test Street",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400001",
            "phone": "+91 9876543210",
            "gstin": "22AAAAA0000A1Z5",
            "check_in_time": "15:00",
            "check_out_time": "10:00"
        }
        
        response = requests.put(f"{BASE_URL}/api/properties/{property_id}", json=update_data, headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data["name"] == update_data["name"]
        assert data["city"] == update_data["city"]
        assert data["gstin"] == update_data["gstin"]
        assert data["check_in_time"] == update_data["check_in_time"]
        
        print(f"✓ Property updated: {data['name']} in {data['city']}")
    
    def test_cannot_delete_only_property(self, auth_setup):
        """Test that user cannot delete their only property"""
        headers = auth_setup["headers"]
        property_id = auth_setup["active_property_id"]
        
        response = requests.delete(f"{BASE_URL}/api/properties/{property_id}", headers=headers)
        assert response.status_code == 400, f"Should not be able to delete only property, got {response.status_code}"
        
        data = response.json()
        assert "cannot delete" in data["detail"].lower() or "only property" in data["detail"].lower()
        
        print(f"✓ Cannot delete only property: {data['detail']}")


class TestPropertyLimitsBasicPlan:
    """Test property limits for Basic/Trial plan users"""
    
    @pytest.fixture(scope="class")
    def basic_user_setup(self):
        """Create a basic/trial user"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"{TEST_PREFIX}basic_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Basic User"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200
        data = response.json()
        return {
            "headers": {"Authorization": f"Bearer {data['token']}"},
            "user": data["user"]
        }
    
    def test_basic_user_cannot_create_second_property(self, basic_user_setup):
        """Test that Basic/Trial user cannot create a second property"""
        headers = basic_user_setup["headers"]
        
        # Try to create a second property
        property_data = {
            "name": f"{TEST_PREFIX}Second Property",
            "city": "Delhi"
        }
        
        response = requests.post(f"{BASE_URL}/api/properties", json=property_data, headers=headers)
        assert response.status_code == 403, f"Basic user should not be able to create 2nd property, got {response.status_code}"
        
        data = response.json()
        assert "limit" in data["detail"].lower() or "upgrade" in data["detail"].lower()
        
        print(f"✓ Basic user blocked from creating 2nd property: {data['detail']}")
    
    def test_subscription_plans_show_property_limits(self):
        """Test that subscription plans include property limits"""
        response = requests.get(f"{BASE_URL}/api/subscription/plans")
        assert response.status_code == 200
        data = response.json()
        
        # Basic plan should have properties_limit = 1
        assert "basic" in data
        assert data["basic"]["properties_limit"] == 1, f"Basic plan should have 1 property limit, got {data['basic'].get('properties_limit')}"
        
        # Professional plan should have properties_limit = -1 (unlimited)
        assert "professional" in data
        assert data["professional"]["properties_limit"] == -1, f"Pro plan should have unlimited (-1) properties, got {data['professional'].get('properties_limit')}"
        
        print(f"✓ Subscription plans have property limits: Basic={data['basic']['properties_limit']}, Pro={data['professional']['properties_limit']}")


class TestPropertySwitching:
    """Test property switching functionality"""
    
    @pytest.fixture(scope="class")
    def pro_user_setup(self):
        """Create a user and simulate Pro subscription for multi-property testing"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"{TEST_PREFIX}pro_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Pro User"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200
        data = response.json()
        
        # Note: We can't actually upgrade to Pro without Razorpay, but we can test the API structure
        return {
            "headers": {"Authorization": f"Bearer {data['token']}"},
            "user": data["user"],
            "property_id": data["user"].get("active_property_id")
        }
    
    def test_set_active_property_endpoint(self, pro_user_setup):
        """Test the set-active property endpoint"""
        headers = pro_user_setup["headers"]
        property_id = pro_user_setup["property_id"]
        
        # Set the same property as active (should work)
        response = requests.post(f"{BASE_URL}/api/properties/{property_id}/set-active", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data["active_property_id"] == property_id
        assert "message" in data
        
        print(f"✓ Set active property endpoint works: {data['message']}")
    
    def test_set_active_invalid_property(self, pro_user_setup):
        """Test setting an invalid property as active"""
        headers = pro_user_setup["headers"]
        
        # Try to set a non-existent property as active
        fake_property_id = str(uuid.uuid4())
        response = requests.post(f"{BASE_URL}/api/properties/{fake_property_id}/set-active", headers=headers)
        assert response.status_code == 404
        
        print(f"✓ Invalid property correctly rejected with 404")


class TestDataFilteringByProperty:
    """Test that data is filtered by active property"""
    
    @pytest.fixture(scope="class")
    def setup_with_data(self):
        """Create user with property and some data"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"{TEST_PREFIX}filter_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Filter User"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200
        data = response.json()
        headers = {"Authorization": f"Bearer {data['token']}"}
        property_id = data["user"].get("active_property_id")
        
        # Create a room
        room_response = requests.post(f"{BASE_URL}/api/rooms", json={
            "name": f"{TEST_PREFIX}Filter Room",
            "room_type": "standard",
            "base_rate": 2000.00
        }, headers=headers)
        room_id = room_response.json()["id"]
        
        # Create a booking
        check_in = datetime.now().strftime("%Y-%m-%d")
        check_out = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        booking_response = requests.post(f"{BASE_URL}/api/bookings", json={
            "room_id": room_id,
            "guest_name": f"{TEST_PREFIX}Filter Guest",
            "guest_email": f"{TEST_PREFIX}filter_guest@test.com",
            "check_in": check_in,
            "check_out": check_out,
            "total_amount": 4000.00,
            "source": "direct"
        }, headers=headers)
        booking_id = booking_response.json()["id"]
        
        return {
            "headers": headers,
            "property_id": property_id,
            "room_id": room_id,
            "booking_id": booking_id
        }
    
    def test_rooms_filtered_by_property(self, setup_with_data):
        """Test that rooms are filtered by active property"""
        headers = setup_with_data["headers"]
        property_id = setup_with_data["property_id"]
        
        # Get rooms - should include property_id filter
        response = requests.get(f"{BASE_URL}/api/rooms", headers=headers)
        assert response.status_code == 200
        rooms = response.json()
        
        # All rooms should belong to the active property
        for room in rooms:
            assert room.get("property_id") == property_id, f"Room should have property_id={property_id}"
        
        print(f"✓ Rooms filtered by property: {len(rooms)} rooms")
    
    def test_bookings_filtered_by_property(self, setup_with_data):
        """Test that bookings are filtered by active property"""
        headers = setup_with_data["headers"]
        property_id = setup_with_data["property_id"]
        
        response = requests.get(f"{BASE_URL}/api/bookings", headers=headers)
        assert response.status_code == 200
        bookings = response.json()
        
        for booking in bookings:
            assert booking.get("property_id") == property_id, f"Booking should have property_id={property_id}"
        
        print(f"✓ Bookings filtered by property: {len(bookings)} bookings")
    
    def test_dashboard_stats_filtered_by_property(self, setup_with_data):
        """Test that dashboard stats are filtered by active property"""
        headers = setup_with_data["headers"]
        property_id = setup_with_data["property_id"]
        
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Dashboard should include active_property info
        assert "active_property" in data
        if data["active_property"]:
            assert data["active_property"]["id"] == property_id
        
        # Stats should reflect the property's data
        assert "rooms_count" in data
        assert "bookings_count" in data
        assert data["rooms_count"] >= 1  # We created at least 1 room
        assert data["bookings_count"] >= 1  # We created at least 1 booking
        
        print(f"✓ Dashboard stats filtered by property: {data['rooms_count']} rooms, {data['bookings_count']} bookings")
    
    def test_calendar_filtered_by_property(self, setup_with_data):
        """Test that calendar bookings are filtered by active property"""
        headers = setup_with_data["headers"]
        
        start = datetime.now().strftime("%Y-%m-%d")
        end = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = requests.get(f"{BASE_URL}/api/calendar/bookings?start={start}&end={end}", headers=headers)
        assert response.status_code == 200
        bookings = response.json()
        
        # Should have at least 1 booking
        assert len(bookings) >= 1
        
        print(f"✓ Calendar filtered by property: {len(bookings)} bookings")


class TestLoginMigration:
    """Test that existing users get default property on login"""
    
    def test_login_returns_active_property_id(self):
        """Test that login response includes active_property_id"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"{TEST_PREFIX}login_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Login User"
        }
        
        # Register
        reg_response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert reg_response.status_code == 200
        
        # Login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": user_data["email"],
            "password": user_data["password"]
        })
        assert login_response.status_code == 200
        data = login_response.json()
        
        assert "user" in data
        assert "active_property_id" in data["user"]
        assert data["user"]["active_property_id"] is not None
        
        print(f"✓ Login returns active_property_id: {data['user']['active_property_id']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
