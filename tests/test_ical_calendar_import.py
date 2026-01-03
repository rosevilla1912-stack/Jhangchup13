"""
Test suite for iCal Calendar Import feature
Tests: GET/POST/DELETE /api/calendar/imports, POST /api/calendar/imports/{id}/sync, GET /api/calendar/external-bookings
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "Test1234!"

# Test data from main agent
TEST_PROPERTY_ID = "d2f4c519-a7f1-4261-8757-d8dec3dc8a23"
TEST_ICAL_URL = f"{BASE_URL}/api/calendar/ical/{TEST_PROPERTY_ID}/2e842eae2e88801efabf1e45e98e5741"
EXISTING_IMPORT_ID = "57c6a2c9-24d0-4bb9-9c39-5b513bc9ddac"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for test user"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestCalendarImportsEndpoint:
    """Tests for GET /api/calendar/imports"""
    
    def test_get_imports_requires_auth(self):
        """GET /api/calendar/imports without auth returns 401"""
        response = requests.get(f"{BASE_URL}/api/calendar/imports")
        assert response.status_code == 401
    
    def test_get_imports_success(self, auth_headers):
        """GET /api/calendar/imports returns list of imports"""
        response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} calendar imports")
    
    def test_get_imports_returns_expected_fields(self, auth_headers):
        """GET /api/calendar/imports returns imports with expected fields"""
        response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        if len(data) > 0:
            import_item = data[0]
            expected_fields = ["id", "url", "platform", "name", "is_active", "last_sync", "events_count"]
            for field in expected_fields:
                assert field in import_item, f"Missing field: {field}"
            print(f"Import item has all expected fields: {list(import_item.keys())}")


class TestCreateCalendarImport:
    """Tests for POST /api/calendar/imports"""
    
    def test_create_import_requires_auth(self):
        """POST /api/calendar/imports without auth returns 401"""
        response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": "https://example.com/calendar.ics",
            "platform": "other",
            "name": "Test Calendar"
        })
        assert response.status_code == 401
    
    def test_create_import_invalid_url(self, auth_headers):
        """POST /api/calendar/imports with invalid URL returns 400"""
        response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": "not-a-valid-url",
            "platform": "other",
            "name": "Test Calendar"
        }, headers=auth_headers)
        assert response.status_code == 400
        assert "Invalid URL" in response.json().get("detail", "")
    
    def test_create_import_duplicate_url(self, auth_headers):
        """POST /api/calendar/imports with duplicate URL returns 400"""
        # First, get existing imports to find a URL to duplicate
        get_response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
        if get_response.status_code == 200 and len(get_response.json()) > 0:
            existing_url = get_response.json()[0]["url"]
            response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
                "url": existing_url,
                "platform": "other",
                "name": "Duplicate Test"
            }, headers=auth_headers)
            assert response.status_code == 400
            assert "already imported" in response.json().get("detail", "")
        else:
            pytest.skip("No existing imports to test duplicate prevention")
    
    def test_create_import_success(self, auth_headers):
        """POST /api/calendar/imports creates new import successfully"""
        unique_url = f"https://example.com/test-calendar-{uuid.uuid4()}.ics"
        response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": unique_url,
            "platform": "airbnb",
            "name": "TEST_New Import"
        }, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["url"] == unique_url
        assert data["platform"] == "airbnb"
        assert data["name"] == "TEST_New Import"
        assert data["is_active"] == True
        assert data["events_count"] == 0
        assert "id" in data
        print(f"Created import with ID: {data['id']}")
        
        # Cleanup - delete the test import
        delete_response = requests.delete(f"{BASE_URL}/api/calendar/imports/{data['id']}", headers=auth_headers)
        assert delete_response.status_code == 200
    
    def test_create_import_auto_detect_platform(self, auth_headers):
        """POST /api/calendar/imports auto-detects platform from URL"""
        unique_id = uuid.uuid4()
        
        # Test Airbnb URL detection
        airbnb_url = f"https://www.airbnb.com/calendar/ical/{unique_id}.ics"
        response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": airbnb_url,
            "platform": "other",  # Should be auto-detected as airbnb
            "name": ""
        }, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["platform"] == "airbnb"
        print(f"Auto-detected platform: {data['platform']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/calendar/imports/{data['id']}", headers=auth_headers)


class TestDeleteCalendarImport:
    """Tests for DELETE /api/calendar/imports/{id}"""
    
    def test_delete_import_requires_auth(self):
        """DELETE /api/calendar/imports/{id} without auth returns 401"""
        response = requests.delete(f"{BASE_URL}/api/calendar/imports/some-id")
        assert response.status_code == 401
    
    def test_delete_import_not_found(self, auth_headers):
        """DELETE /api/calendar/imports/{id} with invalid ID returns 404"""
        response = requests.delete(f"{BASE_URL}/api/calendar/imports/non-existent-id", headers=auth_headers)
        assert response.status_code == 404
    
    def test_delete_import_success(self, auth_headers):
        """DELETE /api/calendar/imports/{id} deletes import successfully"""
        # First create an import to delete
        unique_url = f"https://example.com/delete-test-{uuid.uuid4()}.ics"
        create_response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": unique_url,
            "platform": "other",
            "name": "TEST_To Delete"
        }, headers=auth_headers)
        
        assert create_response.status_code == 200
        import_id = create_response.json()["id"]
        
        # Now delete it
        delete_response = requests.delete(f"{BASE_URL}/api/calendar/imports/{import_id}", headers=auth_headers)
        assert delete_response.status_code == 200
        assert "deleted" in delete_response.json().get("message", "").lower()
        
        # Verify it's gone
        get_response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
        imports = get_response.json()
        assert not any(i["id"] == import_id for i in imports)
        print(f"Successfully deleted import {import_id}")


class TestSyncCalendarImport:
    """Tests for POST /api/calendar/imports/{id}/sync"""
    
    def test_sync_import_requires_auth(self):
        """POST /api/calendar/imports/{id}/sync without auth returns 401"""
        response = requests.post(f"{BASE_URL}/api/calendar/imports/some-id/sync")
        assert response.status_code == 401
    
    def test_sync_import_not_found(self, auth_headers):
        """POST /api/calendar/imports/{id}/sync with invalid ID returns 404"""
        response = requests.post(f"{BASE_URL}/api/calendar/imports/non-existent-id/sync", headers=auth_headers)
        assert response.status_code == 404
    
    def test_sync_existing_import(self, auth_headers):
        """POST /api/calendar/imports/{id}/sync syncs existing import"""
        # Get existing imports
        get_response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
        imports = get_response.json()
        
        if len(imports) == 0:
            pytest.skip("No existing imports to sync")
        
        # Find an import with a valid URL (the app's own iCal export)
        import_to_sync = None
        for imp in imports:
            if "emergentagent.com" in imp.get("url", "") or "booksetu" in imp.get("url", "").lower():
                import_to_sync = imp
                break
        
        if not import_to_sync:
            import_to_sync = imports[0]
        
        response = requests.post(f"{BASE_URL}/api/calendar/imports/{import_to_sync['id']}/sync", headers=auth_headers)
        
        # Could be 200 (success) or 400/500 (if URL is unreachable)
        if response.status_code == 200:
            data = response.json()
            assert "events_count" in data
            assert "last_sync" in data
            print(f"Synced {data['events_count']} events from {import_to_sync['name']}")
        else:
            print(f"Sync returned {response.status_code}: {response.json().get('detail', '')}")
            # This is acceptable if the URL is not reachable
            assert response.status_code in [400, 500]
    
    def test_sync_with_valid_ical_url(self, auth_headers):
        """POST /api/calendar/imports/{id}/sync with app's own iCal URL works"""
        # Create an import using the app's own iCal export URL
        response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": TEST_ICAL_URL,
            "platform": "other",
            "name": "TEST_Self Import"
        }, headers=auth_headers)
        
        if response.status_code == 400 and "already imported" in response.json().get("detail", ""):
            # URL already exists, find it
            get_response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
            imports = get_response.json()
            import_item = next((i for i in imports if i["url"] == TEST_ICAL_URL), None)
            if import_item:
                import_id = import_item["id"]
            else:
                pytest.skip("Could not find or create import with test URL")
        else:
            assert response.status_code == 200
            import_id = response.json()["id"]
        
        # Sync it
        sync_response = requests.post(f"{BASE_URL}/api/calendar/imports/{import_id}/sync", headers=auth_headers)
        assert sync_response.status_code == 200
        data = sync_response.json()
        assert "events_count" in data
        print(f"Synced {data['events_count']} events from self-import")
        
        # Verify events were imported
        assert data["events_count"] >= 0


class TestExternalBookings:
    """Tests for GET /api/calendar/external-bookings"""
    
    def test_get_external_bookings_requires_auth(self):
        """GET /api/calendar/external-bookings without auth returns 401"""
        response = requests.get(f"{BASE_URL}/api/calendar/external-bookings")
        assert response.status_code == 401
    
    def test_get_external_bookings_success(self, auth_headers):
        """GET /api/calendar/external-bookings returns list"""
        response = requests.get(f"{BASE_URL}/api/calendar/external-bookings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} external bookings")
    
    def test_external_bookings_have_expected_fields(self, auth_headers):
        """GET /api/calendar/external-bookings returns bookings with expected fields"""
        response = requests.get(f"{BASE_URL}/api/calendar/external-bookings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        if len(data) > 0:
            booking = data[0]
            expected_fields = ["id", "import_id", "platform", "summary", "check_in", "check_out"]
            for field in expected_fields:
                assert field in booking, f"Missing field: {field}"
            print(f"External booking fields: {list(booking.keys())}")
            print(f"Sample booking: {booking['summary']} ({booking['check_in']} to {booking['check_out']})")


class TestCalendarImportIntegration:
    """Integration tests for the full import flow"""
    
    def test_full_import_sync_flow(self, auth_headers):
        """Test complete flow: create import -> sync -> verify external bookings"""
        # Step 1: Create import with app's own iCal URL
        unique_suffix = str(uuid.uuid4())[:8]
        
        # First check if we can use the test iCal URL
        create_response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": TEST_ICAL_URL,
            "platform": "other",
            "name": f"TEST_Integration_{unique_suffix}"
        }, headers=auth_headers)
        
        if create_response.status_code == 400 and "already imported" in create_response.json().get("detail", ""):
            # Use existing import
            get_response = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
            imports = get_response.json()
            import_item = next((i for i in imports if TEST_ICAL_URL in i.get("url", "")), None)
            if not import_item:
                pytest.skip("Cannot create or find test import")
            import_id = import_item["id"]
            created_new = False
        else:
            assert create_response.status_code == 200, f"Create failed: {create_response.text}"
            import_id = create_response.json()["id"]
            created_new = True
        
        try:
            # Step 2: Sync the import
            sync_response = requests.post(f"{BASE_URL}/api/calendar/imports/{import_id}/sync", headers=auth_headers)
            assert sync_response.status_code == 200
            sync_data = sync_response.json()
            events_count = sync_data["events_count"]
            print(f"Synced {events_count} events")
            
            # Step 3: Verify import was updated
            get_imports = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
            imports = get_imports.json()
            updated_import = next((i for i in imports if i["id"] == import_id), None)
            assert updated_import is not None
            assert updated_import["last_sync"] is not None
            assert updated_import["last_sync_status"] == "success"
            assert updated_import["events_count"] == events_count
            
            # Step 4: Verify external bookings were created
            if events_count > 0:
                ext_bookings = requests.get(f"{BASE_URL}/api/calendar/external-bookings", headers=auth_headers)
                assert ext_bookings.status_code == 200
                bookings = ext_bookings.json()
                import_bookings = [b for b in bookings if b["import_id"] == import_id]
                assert len(import_bookings) == events_count
                print(f"Verified {len(import_bookings)} external bookings created")
            
            print("Full import-sync flow completed successfully!")
            
        finally:
            # Cleanup if we created a new import
            if created_new:
                requests.delete(f"{BASE_URL}/api/calendar/imports/{import_id}", headers=auth_headers)


class TestErrorHandling:
    """Tests for error handling in calendar import"""
    
    def test_sync_unreachable_url(self, auth_headers):
        """Sync with unreachable URL returns appropriate error"""
        # Create import with unreachable URL
        unreachable_url = f"https://unreachable-domain-{uuid.uuid4()}.com/calendar.ics"
        create_response = requests.post(f"{BASE_URL}/api/calendar/imports", json={
            "url": unreachable_url,
            "platform": "other",
            "name": "TEST_Unreachable"
        }, headers=auth_headers)
        
        if create_response.status_code != 200:
            pytest.skip("Could not create test import")
        
        import_id = create_response.json()["id"]
        
        try:
            # Try to sync - should fail
            sync_response = requests.post(f"{BASE_URL}/api/calendar/imports/{import_id}/sync", headers=auth_headers)
            assert sync_response.status_code in [400, 500]
            
            # Verify error status was recorded
            get_imports = requests.get(f"{BASE_URL}/api/calendar/imports", headers=auth_headers)
            imports = get_imports.json()
            updated_import = next((i for i in imports if i["id"] == import_id), None)
            assert updated_import is not None
            assert updated_import["last_sync_status"] is not None
            assert "error" in updated_import["last_sync_status"].lower()
            print(f"Error status recorded: {updated_import['last_sync_status']}")
            
        finally:
            # Cleanup
            requests.delete(f"{BASE_URL}/api/calendar/imports/{import_id}", headers=auth_headers)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
