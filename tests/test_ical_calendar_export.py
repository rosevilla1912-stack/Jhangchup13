"""
Test suite for iCal Calendar Export feature
Tests the calendar export endpoints for OTA integration
"""
import pytest
import requests
import os
import re

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://homestay-hub-32.preview.emergentagent.com')

# Test credentials
TEST_USER_EMAIL = "test@example.com"
TEST_USER_PASSWORD = "Test1234!"

# Known test data
KNOWN_PROPERTY_ID = "d2f4c519-a7f1-4261-8757-d8dec3dc8a23"
KNOWN_CALENDAR_TOKEN = "2e842eae2e88801efabf1e45e98e5741"
KNOWN_BOOKING_ID = "777c102a-c693-4250-a97f-92c0b697e2cb"


class TestICalCalendarExport:
    """Tests for iCal Calendar Export feature"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD}
        )
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    # ==================== GET /api/calendar/export/token Tests ====================
    
    def test_get_calendar_export_token_success(self):
        """Test getting calendar export token for authenticated user"""
        response = self.session.get(f"{BASE_URL}/api/calendar/export/token")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "calendar_url" in data, "Response should contain calendar_url"
        assert "property_id" in data, "Response should contain property_id"
        assert "property_name" in data, "Response should contain property_name"
        assert "instructions" in data, "Response should contain instructions"
        
        # Validate calendar URL format
        calendar_url = data["calendar_url"]
        assert calendar_url.startswith("https://"), "Calendar URL should be HTTPS"
        assert "/api/calendar/ical/" in calendar_url, "Calendar URL should contain /api/calendar/ical/"
        assert data["property_id"] in calendar_url, "Calendar URL should contain property_id"
        
        print(f"✓ Calendar URL generated: {calendar_url}")
        print(f"✓ Property: {data['property_name']} ({data['property_id']})")
    
    def test_get_calendar_export_token_with_property_id(self):
        """Test getting calendar export token with specific property_id"""
        response = self.session.get(
            f"{BASE_URL}/api/calendar/export/token",
            params={"property_id": KNOWN_PROPERTY_ID}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["property_id"] == KNOWN_PROPERTY_ID, "Property ID should match requested"
        assert KNOWN_PROPERTY_ID in data["calendar_url"], "Calendar URL should contain the property_id"
        
        print(f"✓ Calendar token generated for specific property: {KNOWN_PROPERTY_ID}")
    
    def test_get_calendar_export_token_invalid_property(self):
        """Test getting calendar export token with invalid property_id"""
        response = self.session.get(
            f"{BASE_URL}/api/calendar/export/token",
            params={"property_id": "invalid-property-id-12345"}
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        assert "not found" in response.json().get("detail", "").lower()
        
        print("✓ Invalid property_id correctly returns 404")
    
    def test_get_calendar_export_token_unauthorized(self):
        """Test getting calendar export token without authentication"""
        # Create new session without auth
        unauth_session = requests.Session()
        response = unauth_session.get(f"{BASE_URL}/api/calendar/export/token")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        
        print("✓ Unauthenticated request correctly returns 401")
    
    # ==================== GET /api/calendar/ical/{property_id}/{token} Tests ====================
    
    def test_ical_export_success(self):
        """Test iCal export returns valid iCal format"""
        # No auth required for this endpoint
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Check content type
        content_type = response.headers.get("Content-Type", "")
        assert "text/calendar" in content_type, f"Expected text/calendar, got {content_type}"
        
        # Check Content-Disposition header
        content_disposition = response.headers.get("Content-Disposition", "")
        assert "attachment" in content_disposition, "Should have attachment disposition"
        assert ".ics" in content_disposition, "Filename should have .ics extension"
        
        ical_content = response.text
        
        # Validate iCal structure
        assert "BEGIN:VCALENDAR" in ical_content, "iCal should start with BEGIN:VCALENDAR"
        assert "END:VCALENDAR" in ical_content, "iCal should end with END:VCALENDAR"
        assert "VERSION:2.0" in ical_content, "iCal should have VERSION:2.0"
        assert "PRODID:" in ical_content, "iCal should have PRODID"
        assert "CALSCALE:GREGORIAN" in ical_content, "iCal should have CALSCALE:GREGORIAN"
        assert "METHOD:PUBLISH" in ical_content, "iCal should have METHOD:PUBLISH"
        
        print("✓ iCal export returns valid calendar format")
        print(f"✓ Content-Type: {content_type}")
        print(f"✓ Content-Disposition: {content_disposition}")
    
    def test_ical_export_contains_booking_events(self):
        """Test iCal export contains booking events with required fields"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200
        ical_content = response.text
        
        # Check for VEVENT structure
        assert "BEGIN:VEVENT" in ical_content, "iCal should contain VEVENT"
        assert "END:VEVENT" in ical_content, "iCal should have END:VEVENT"
        
        # Check for required VEVENT fields
        assert "UID:" in ical_content, "VEVENT should have UID"
        assert "DTSTAMP:" in ical_content, "VEVENT should have DTSTAMP"
        assert "DTSTART" in ical_content, "VEVENT should have DTSTART"
        assert "DTEND" in ical_content, "VEVENT should have DTEND"
        assert "SUMMARY:" in ical_content, "VEVENT should have SUMMARY"
        
        # Check for known booking
        assert KNOWN_BOOKING_ID in ical_content, f"iCal should contain known booking {KNOWN_BOOKING_ID}"
        assert "John Doe" in ical_content, "iCal should contain guest name 'John Doe'"
        
        print("✓ iCal contains booking events with required fields")
        print(f"✓ Known booking {KNOWN_BOOKING_ID} found in export")
    
    def test_ical_export_date_format(self):
        """Test iCal export has correct date format (YYYYMMDD)"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200
        ical_content = response.text
        
        # Check DTSTART format (should be YYYYMMDD for all-day events)
        dtstart_match = re.search(r'DTSTART;VALUE=DATE:(\d{8})', ical_content)
        assert dtstart_match, "DTSTART should have VALUE=DATE format"
        
        dtend_match = re.search(r'DTEND;VALUE=DATE:(\d{8})', ical_content)
        assert dtend_match, "DTEND should have VALUE=DATE format"
        
        # Validate date format (YYYYMMDD)
        dtstart = dtstart_match.group(1)
        dtend = dtend_match.group(1)
        
        assert len(dtstart) == 8, "DTSTART should be 8 digits"
        assert len(dtend) == 8, "DTEND should be 8 digits"
        assert dtstart.isdigit(), "DTSTART should be numeric"
        assert dtend.isdigit(), "DTEND should be numeric"
        
        print(f"✓ Date format correct: DTSTART={dtstart}, DTEND={dtend}")
    
    def test_ical_export_invalid_token(self):
        """Test iCal export with invalid token returns 403"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/invalid_token_12345"
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        assert "invalid" in response.json().get("detail", "").lower()
        
        print("✓ Invalid token correctly returns 403")
    
    def test_ical_export_invalid_property(self):
        """Test iCal export with invalid property_id returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/invalid-property-id/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        assert "not found" in response.json().get("detail", "").lower()
        
        print("✓ Invalid property_id correctly returns 404")
    
    def test_ical_export_no_auth_required(self):
        """Test iCal export endpoint does not require authentication"""
        # Create completely new session without any auth
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        # Should succeed without auth (token in URL is the auth)
        assert response.status_code == 200, f"Expected 200 without auth, got {response.status_code}"
        assert "BEGIN:VCALENDAR" in response.text
        
        print("✓ iCal endpoint works without authentication (uses URL token)")
    
    def test_ical_export_calendar_metadata(self):
        """Test iCal export contains proper calendar metadata"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200
        ical_content = response.text
        
        # Check for calendar name
        assert "X-WR-CALNAME:" in ical_content, "Should have calendar name"
        assert "Bookings" in ical_content, "Calendar name should mention Bookings"
        
        # Check for timezone
        assert "X-WR-TIMEZONE:" in ical_content, "Should have timezone"
        
        # Check for Booksetu branding in PRODID
        assert "Booksetu" in ical_content, "PRODID should mention Booksetu"
        
        print("✓ iCal contains proper calendar metadata")
    
    def test_ical_event_details(self):
        """Test iCal event contains detailed booking information"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200
        ical_content = response.text
        
        # Check DESCRIPTION contains guest details
        assert "DESCRIPTION:" in ical_content, "Should have DESCRIPTION"
        assert "Guest:" in ical_content, "Description should contain Guest info"
        assert "Email:" in ical_content, "Description should contain Email"
        
        # Check LOCATION
        assert "LOCATION:" in ical_content, "Should have LOCATION"
        
        # Check STATUS
        assert "STATUS:CONFIRMED" in ical_content, "Should have STATUS:CONFIRMED"
        
        # Check TRANSP (transparency)
        assert "TRANSP:OPAQUE" in ical_content, "Should have TRANSP:OPAQUE"
        
        print("✓ iCal events contain detailed booking information")
    
    # ==================== Integration Tests ====================
    
    def test_calendar_url_from_token_endpoint_works(self):
        """Test that the calendar URL returned from token endpoint actually works"""
        # Get the calendar URL from token endpoint
        token_response = self.session.get(f"{BASE_URL}/api/calendar/export/token")
        assert token_response.status_code == 200
        
        calendar_url = token_response.json()["calendar_url"]
        
        # Now fetch the iCal from that URL (no auth)
        ical_response = requests.get(calendar_url)
        
        assert ical_response.status_code == 200, f"Calendar URL should work, got {ical_response.status_code}"
        assert "BEGIN:VCALENDAR" in ical_response.text, "Should return valid iCal"
        
        print(f"✓ Calendar URL from token endpoint works: {calendar_url}")
    
    def test_token_is_deterministic(self):
        """Test that the same user/property always gets the same token"""
        # Get token twice
        response1 = self.session.get(f"{BASE_URL}/api/calendar/export/token")
        response2 = self.session.get(f"{BASE_URL}/api/calendar/export/token")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        url1 = response1.json()["calendar_url"]
        url2 = response2.json()["calendar_url"]
        
        assert url1 == url2, "Same user/property should get same calendar URL"
        
        print("✓ Calendar token is deterministic (same URL each time)")


class TestICalFormatValidation:
    """Additional tests for iCal format compliance"""
    
    def test_ical_line_endings(self):
        """Test iCal uses CRLF line endings as per RFC 5545"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200
        
        # RFC 5545 requires CRLF (\r\n) line endings
        content = response.content.decode('utf-8')
        assert "\r\n" in content, "iCal should use CRLF line endings"
        
        print("✓ iCal uses correct CRLF line endings")
    
    def test_ical_uid_format(self):
        """Test iCal UID is properly formatted"""
        response = requests.get(
            f"{BASE_URL}/api/calendar/ical/{KNOWN_PROPERTY_ID}/{KNOWN_CALENDAR_TOKEN}"
        )
        
        assert response.status_code == 200
        ical_content = response.text
        
        # UID should be unique and contain domain
        uid_match = re.search(r'UID:([^\r\n]+)', ical_content)
        assert uid_match, "Should have UID"
        
        uid = uid_match.group(1)
        assert "@" in uid, "UID should contain @ symbol"
        assert "booksetu.com" in uid, "UID should contain booksetu.com domain"
        
        print(f"✓ UID format correct: {uid}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
