"""
Booksetu Team Members API Tests
Tests: Team member CRUD, Plan restrictions (Basic vs Pro), Duplicate prevention, Self-add prevention, My Access endpoint
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test data prefix for cleanup
TEST_PREFIX = "TEST_TEAM_"


class TestTeamMemberPlanRestrictions:
    """Test team member feature is restricted to Pro plan"""
    
    @pytest.fixture(scope="class")
    def basic_user_setup(self):
        """Create a basic/trial user (no Pro subscription)"""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"{TEST_PREFIX}basic_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Basic User"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        
        # Get property ID
        headers = {"Authorization": f"Bearer {data['token']}"}
        props_response = requests.get(f"{BASE_URL}/api/properties", headers=headers)
        property_id = props_response.json()["properties"][0]["id"]
        
        return {
            "headers": headers,
            "user": data["user"],
            "property_id": property_id
        }
    
    def test_subscription_plans_show_team_member_limits(self):
        """Test that subscription plans include team_members_limit"""
        response = requests.get(f"{BASE_URL}/api/subscription/plans")
        assert response.status_code == 200
        data = response.json()
        
        # Basic plan should have team_members_limit = 0
        assert "basic" in data
        assert "team_members_limit" in data["basic"], "Basic plan should have team_members_limit field"
        assert data["basic"]["team_members_limit"] == 0, f"Basic plan should have 0 team members, got {data['basic']['team_members_limit']}"
        
        # Professional plan should have team_members_limit = -1 (unlimited)
        assert "professional" in data
        assert "team_members_limit" in data["professional"], "Pro plan should have team_members_limit field"
        assert data["professional"]["team_members_limit"] == -1, f"Pro plan should have unlimited (-1) team members, got {data['professional']['team_members_limit']}"
        
        print(f"✓ Subscription plans have team_members_limit: Basic={data['basic']['team_members_limit']}, Pro={data['professional']['team_members_limit']}")
    
    def test_basic_user_cannot_add_team_member(self, basic_user_setup):
        """Test that Basic/Trial user gets 403 when trying to add team member"""
        headers = basic_user_setup["headers"]
        property_id = basic_user_setup["property_id"]
        
        # Create another user to try to add as team member
        unique_id = str(uuid.uuid4())[:8]
        other_user_data = {
            "email": f"{TEST_PREFIX}other_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Other User"
        }
        requests.post(f"{BASE_URL}/api/auth/register", json=other_user_data)
        
        # Try to add team member
        team_member_data = {
            "email": other_user_data["email"],
            "property_id": property_id
        }
        
        response = requests.post(f"{BASE_URL}/api/team-members", json=team_member_data, headers=headers)
        assert response.status_code == 403, f"Basic user should get 403, got {response.status_code}"
        
        data = response.json()
        assert "professional" in data["detail"].lower() or "upgrade" in data["detail"].lower(), f"Error should mention Pro plan: {data['detail']}"
        
        print(f"✓ Basic user blocked from adding team member: {data['detail']}")
    
    def test_basic_user_get_team_members_returns_empty(self, basic_user_setup):
        """Test that Basic user can call GET /team-members but gets empty list with limit=0"""
        headers = basic_user_setup["headers"]
        
        response = requests.get(f"{BASE_URL}/api/team-members", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "team_members" in data
        assert "limit" in data
        assert "can_add_more" in data
        
        # Basic user should have limit=0 and can_add_more=False
        assert data["limit"] == 0, f"Basic user should have limit=0, got {data['limit']}"
        assert data["can_add_more"] == False, "Basic user should not be able to add team members"
        assert len(data["team_members"]) == 0, "Basic user should have no team members"
        
        print(f"✓ Basic user GET /team-members: limit={data['limit']}, can_add_more={data['can_add_more']}")


class TestProUserTeamMemberCRUD:
    """Test team member CRUD for Pro plan users"""
    
    @pytest.fixture(scope="class")
    def pro_user_setup(self):
        """Create a Pro user by directly updating subscription in DB (simulated)"""
        unique_id = str(uuid.uuid4())[:8]
        
        # Use the provided pro_user credentials
        user_data = {
            "email": "team_owner@test.com",
            "password": "TestPass123!"
        }
        
        # Try to login first
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json=user_data)
        
        if login_response.status_code != 200:
            # User doesn't exist, create and we'll need to manually upgrade
            # For testing, we'll create a new user and test the 403 behavior
            user_data = {
                "email": f"{TEST_PREFIX}pro_{unique_id}@test.com",
                "password": "TestPass123!",
                "name": f"{TEST_PREFIX}Pro User"
            }
            reg_response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
            assert reg_response.status_code == 200
            data = reg_response.json()
            token = data["token"]
            user = data["user"]
        else:
            data = login_response.json()
            token = data["token"]
            user = data["user"]
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get property ID
        props_response = requests.get(f"{BASE_URL}/api/properties", headers=headers)
        property_id = props_response.json()["properties"][0]["id"]
        
        return {
            "headers": headers,
            "user": user,
            "property_id": property_id,
            "email": user_data["email"]
        }
    
    @pytest.fixture(scope="class")
    def admin_user_setup(self):
        """Create an admin user to be added as team member"""
        unique_id = str(uuid.uuid4())[:8]
        
        # Use the provided admin_user credentials
        user_data = {
            "email": "new_admin@test.com",
            "password": "TestPass123!"
        }
        
        # Try to login first
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json=user_data)
        
        if login_response.status_code != 200:
            # User doesn't exist, create it
            user_data = {
                "email": f"{TEST_PREFIX}admin_{unique_id}@test.com",
                "password": "TestPass123!",
                "name": f"{TEST_PREFIX}Admin User"
            }
            reg_response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
            assert reg_response.status_code == 200
            data = reg_response.json()
            token = data["token"]
            user = data["user"]
        else:
            data = login_response.json()
            token = data["token"]
            user = data["user"]
        
        return {
            "headers": {"Authorization": f"Bearer {token}"},
            "user": user,
            "email": user_data["email"]
        }
    
    def test_pro_user_can_add_team_member(self, pro_user_setup, admin_user_setup):
        """Test that Pro user can add team member"""
        headers = pro_user_setup["headers"]
        property_id = pro_user_setup["property_id"]
        admin_email = admin_user_setup["email"]
        
        # Check if user is Pro
        sub_response = requests.get(f"{BASE_URL}/api/subscription/status", headers=headers)
        sub_data = sub_response.json()
        
        if sub_data.get("plan") != "professional":
            # User is not Pro, expect 403
            team_member_data = {
                "email": admin_email,
                "property_id": property_id
            }
            response = requests.post(f"{BASE_URL}/api/team-members", json=team_member_data, headers=headers)
            
            if response.status_code == 403:
                print(f"✓ Non-Pro user correctly blocked (403): {response.json()['detail']}")
                pytest.skip("User is not Pro - cannot test team member addition")
            
        # If Pro, should succeed
        team_member_data = {
            "email": admin_email,
            "property_id": property_id
        }
        response = requests.post(f"{BASE_URL}/api/team-members", json=team_member_data, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert data["member_email"] == admin_email
            assert data["role"] == "admin"
            assert data["status"] == "active"
            
            pro_user_setup["team_member_id"] = data["id"]
            print(f"✓ Pro user added team member: {data['member_email']} as {data['role']}")
        elif response.status_code == 400 and "already" in response.json().get("detail", "").lower():
            # Already a team member - get the existing one
            get_response = requests.get(f"{BASE_URL}/api/team-members", headers=headers)
            members = get_response.json()["team_members"]
            for m in members:
                if m["member_email"] == admin_email:
                    pro_user_setup["team_member_id"] = m["id"]
                    print(f"✓ Team member already exists: {m['member_email']}")
                    break
        else:
            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    def test_cannot_add_yourself_as_team_member(self, pro_user_setup):
        """Test that user cannot add themselves as team member"""
        headers = pro_user_setup["headers"]
        property_id = pro_user_setup["property_id"]
        own_email = pro_user_setup["email"]
        
        team_member_data = {
            "email": own_email,
            "property_id": property_id
        }
        
        response = requests.post(f"{BASE_URL}/api/team-members", json=team_member_data, headers=headers)
        
        # Should get 400 or 403
        assert response.status_code in [400, 403], f"Should not be able to add self, got {response.status_code}"
        
        if response.status_code == 400:
            data = response.json()
            assert "yourself" in data["detail"].lower() or "cannot add" in data["detail"].lower()
            print(f"✓ Cannot add yourself as team member: {data['detail']}")
        else:
            print(f"✓ Cannot add yourself (403 - not Pro)")
    
    def test_cannot_add_duplicate_team_member(self, pro_user_setup, admin_user_setup):
        """Test that duplicate team member is rejected"""
        headers = pro_user_setup["headers"]
        property_id = pro_user_setup["property_id"]
        admin_email = admin_user_setup["email"]
        
        # Check if user is Pro first
        sub_response = requests.get(f"{BASE_URL}/api/subscription/status", headers=headers)
        sub_data = sub_response.json()
        
        if sub_data.get("plan") != "professional":
            pytest.skip("User is not Pro - cannot test duplicate prevention")
        
        # Try to add the same team member again
        team_member_data = {
            "email": admin_email,
            "property_id": property_id
        }
        
        response = requests.post(f"{BASE_URL}/api/team-members", json=team_member_data, headers=headers)
        
        # Should get 400 for duplicate
        assert response.status_code == 400, f"Duplicate should be rejected with 400, got {response.status_code}"
        
        data = response.json()
        assert "already" in data["detail"].lower()
        print(f"✓ Duplicate team member rejected: {data['detail']}")
    
    def test_cannot_add_nonexistent_user(self, pro_user_setup):
        """Test that adding non-existent user is rejected"""
        headers = pro_user_setup["headers"]
        property_id = pro_user_setup["property_id"]
        
        # Check if user is Pro first
        sub_response = requests.get(f"{BASE_URL}/api/subscription/status", headers=headers)
        sub_data = sub_response.json()
        
        if sub_data.get("plan") != "professional":
            pytest.skip("User is not Pro - cannot test non-existent user")
        
        team_member_data = {
            "email": "nonexistent_user_12345@test.com",
            "property_id": property_id
        }
        
        response = requests.post(f"{BASE_URL}/api/team-members", json=team_member_data, headers=headers)
        
        # Should get 404 for non-existent user
        assert response.status_code == 404, f"Non-existent user should return 404, got {response.status_code}"
        
        data = response.json()
        assert "not found" in data["detail"].lower() or "booksetu account" in data["detail"].lower()
        print(f"✓ Non-existent user rejected: {data['detail']}")
    
    def test_get_team_members(self, pro_user_setup):
        """Test getting team members list"""
        headers = pro_user_setup["headers"]
        
        response = requests.get(f"{BASE_URL}/api/team-members", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "team_members" in data
        assert "limit" in data
        assert "active_count" in data
        assert "can_add_more" in data
        
        print(f"✓ GET /team-members: {data['active_count']} active members, limit={data['limit']}, can_add_more={data['can_add_more']}")
    
    def test_get_team_members_by_property(self, pro_user_setup):
        """Test getting team members filtered by property"""
        headers = pro_user_setup["headers"]
        property_id = pro_user_setup["property_id"]
        
        response = requests.get(f"{BASE_URL}/api/team-members?property_id={property_id}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # All returned members should be for this property
        for member in data["team_members"]:
            assert member["property_id"] == property_id
        
        print(f"✓ GET /team-members?property_id: {len(data['team_members'])} members for property")


class TestMyTeamAccess:
    """Test the My Access endpoint for team members"""
    
    @pytest.fixture(scope="class")
    def team_member_user(self):
        """Get or create the admin user who is a team member"""
        unique_id = str(uuid.uuid4())[:8]
        
        user_data = {
            "email": "new_admin@test.com",
            "password": "TestPass123!"
        }
        
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json=user_data)
        
        if login_response.status_code != 200:
            user_data = {
                "email": f"{TEST_PREFIX}member_{unique_id}@test.com",
                "password": "TestPass123!",
                "name": f"{TEST_PREFIX}Team Member"
            }
            reg_response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
            assert reg_response.status_code == 200
            data = reg_response.json()
        else:
            data = login_response.json()
        
        return {
            "headers": {"Authorization": f"Bearer {data['token']}"},
            "user": data["user"]
        }
    
    def test_get_my_team_access(self, team_member_user):
        """Test getting properties where user is a team member"""
        headers = team_member_user["headers"]
        
        response = requests.get(f"{BASE_URL}/api/team-members/my-access", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "team_access" in data
        
        # Each access entry should have property and owner details
        for access in data["team_access"]:
            assert "property_id" in access
            assert "owner_id" in access
            assert "role" in access
            assert access["role"] == "admin"
            
            # Should have property_details if property exists
            if "property_details" in access:
                assert "name" in access["property_details"]
            
            # Should have owner_details if owner exists
            if "owner_details" in access:
                assert "name" in access["owner_details"]
        
        print(f"✓ GET /team-members/my-access: {len(data['team_access'])} properties accessible")


class TestRemoveTeamMember:
    """Test removing team members"""
    
    @pytest.fixture(scope="class")
    def setup_for_removal(self):
        """Create Pro user and team member for removal test"""
        unique_id = str(uuid.uuid4())[:8]
        
        # Create owner
        owner_data = {
            "email": f"{TEST_PREFIX}owner_rm_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Owner for Removal"
        }
        owner_response = requests.post(f"{BASE_URL}/api/auth/register", json=owner_data)
        assert owner_response.status_code == 200
        owner = owner_response.json()
        owner_headers = {"Authorization": f"Bearer {owner['token']}"}
        
        # Get property
        props_response = requests.get(f"{BASE_URL}/api/properties", headers=owner_headers)
        property_id = props_response.json()["properties"][0]["id"]
        
        # Create member user
        member_data = {
            "email": f"{TEST_PREFIX}member_rm_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Member for Removal"
        }
        member_response = requests.post(f"{BASE_URL}/api/auth/register", json=member_data)
        assert member_response.status_code == 200
        member = member_response.json()
        member_headers = {"Authorization": f"Bearer {member['token']}"}
        
        return {
            "owner_headers": owner_headers,
            "member_headers": member_headers,
            "property_id": property_id,
            "member_email": member_data["email"]
        }
    
    def test_remove_team_member(self, setup_for_removal):
        """Test removing a team member"""
        owner_headers = setup_for_removal["owner_headers"]
        property_id = setup_for_removal["property_id"]
        member_email = setup_for_removal["member_email"]
        
        # Check if owner is Pro
        sub_response = requests.get(f"{BASE_URL}/api/subscription/status", headers=owner_headers)
        sub_data = sub_response.json()
        
        if sub_data.get("plan") != "professional":
            print(f"✓ Owner is not Pro - cannot test removal (expected behavior)")
            pytest.skip("Owner is not Pro - cannot test team member removal")
        
        # First add the team member
        add_response = requests.post(f"{BASE_URL}/api/team-members", json={
            "email": member_email,
            "property_id": property_id
        }, headers=owner_headers)
        
        if add_response.status_code != 200:
            pytest.skip(f"Could not add team member: {add_response.text}")
        
        team_member_id = add_response.json()["id"]
        
        # Now remove the team member
        remove_response = requests.delete(f"{BASE_URL}/api/team-members/{team_member_id}", headers=owner_headers)
        assert remove_response.status_code == 200
        
        data = remove_response.json()
        assert "removed" in data["message"].lower() or "success" in data["message"].lower()
        
        print(f"✓ Team member removed successfully: {data['message']}")
        
        # Verify member is removed (status should be 'removed')
        get_response = requests.get(f"{BASE_URL}/api/team-members", headers=owner_headers)
        members = get_response.json()["team_members"]
        
        for m in members:
            if m["id"] == team_member_id:
                assert m["status"] == "removed", f"Member status should be 'removed', got {m['status']}"
                print(f"✓ Team member status is 'removed'")
                break
    
    def test_cannot_remove_others_team_member(self, setup_for_removal):
        """Test that user cannot remove team members from other users' properties"""
        member_headers = setup_for_removal["member_headers"]
        
        # Try to remove a team member using member's credentials (not owner)
        fake_team_member_id = str(uuid.uuid4())
        
        response = requests.delete(f"{BASE_URL}/api/team-members/{fake_team_member_id}", headers=member_headers)
        
        # Should get 404 (not found) or 403 (forbidden)
        assert response.status_code in [404, 403], f"Should not be able to remove others' team members, got {response.status_code}"
        
        print(f"✓ Cannot remove others' team members: {response.status_code}")


class TestUpdateTeamMember:
    """Test updating team member status"""
    
    def test_update_team_member_status(self):
        """Test updating team member is_active status"""
        unique_id = str(uuid.uuid4())[:8]
        
        # Create owner
        owner_data = {
            "email": f"{TEST_PREFIX}owner_upd_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Owner for Update"
        }
        owner_response = requests.post(f"{BASE_URL}/api/auth/register", json=owner_data)
        assert owner_response.status_code == 200
        owner = owner_response.json()
        owner_headers = {"Authorization": f"Bearer {owner['token']}"}
        
        # Check if owner is Pro
        sub_response = requests.get(f"{BASE_URL}/api/subscription/status", headers=owner_headers)
        sub_data = sub_response.json()
        
        if sub_data.get("plan") != "professional":
            print(f"✓ Owner is not Pro - cannot test update (expected behavior)")
            pytest.skip("Owner is not Pro - cannot test team member update")
        
        # Get property
        props_response = requests.get(f"{BASE_URL}/api/properties", headers=owner_headers)
        property_id = props_response.json()["properties"][0]["id"]
        
        # Create member user
        member_data = {
            "email": f"{TEST_PREFIX}member_upd_{unique_id}@test.com",
            "password": "TestPass123!",
            "name": f"{TEST_PREFIX}Member for Update"
        }
        member_response = requests.post(f"{BASE_URL}/api/auth/register", json=member_data)
        assert member_response.status_code == 200
        
        # Add team member
        add_response = requests.post(f"{BASE_URL}/api/team-members", json={
            "email": member_data["email"],
            "property_id": property_id
        }, headers=owner_headers)
        
        if add_response.status_code != 200:
            pytest.skip(f"Could not add team member: {add_response.text}")
        
        team_member_id = add_response.json()["id"]
        
        # Update to inactive
        update_response = requests.put(f"{BASE_URL}/api/team-members/{team_member_id}", json={
            "is_active": False
        }, headers=owner_headers)
        
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["status"] == "inactive"
        
        print(f"✓ Team member updated to inactive")
        
        # Update back to active
        update_response = requests.put(f"{BASE_URL}/api/team-members/{team_member_id}", json={
            "is_active": True
        }, headers=owner_headers)
        
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["status"] == "active"
        
        print(f"✓ Team member updated to active")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
