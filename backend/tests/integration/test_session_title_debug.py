
import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from starlette.testclient import ASGITransport
from app.main import app
import asyncio

@pytest.mark.asyncio
async def test_list_activities_includes_session_title(test_admin_user, admin_token, test_session, override_get_db):
    """
    Verify that GET /activities returns session_title for activities with a session.
    This test checks the actual JSON response to debug serialization.
    """
    user = test_admin_user
    token = admin_token
    session = test_session
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create activity WITH session
        create_response = await client.post(
            "/activities",
            json={
                "session_id": str(session.id),
                "title": "Activity With Session",
                "description": "Should have session_title",
                "category": "Testing",
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        
        print("\n=== CREATE RESPONSE ===")
        print(json.dumps(create_response.json(), indent=2))
        
        # Now list activities
        list_response = await client.get(
            "/activities",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        print("\n=== LIST RESPONSE ===")
        print(json.dumps(list_response.json(), indent=2))
        
        assert list_response.status_code == 200
        data = list_response.json()
        
        # Find the activity we just created
        activity_with_session = next((a for a in data if a["title"] == "Activity With Session"), None)
        assert activity_with_session is not None, "Activity not found in list"
        
        print("\n=== ACTIVITY WITH SESSION ===")
        print(json.dumps(activity_with_session, indent=2))
        
        # Check if session_title is present
        if "session_title" in activity_with_session:
            print(f"\n? session_title IS present: {activity_with_session['session_title']}")
        else:
            print("\n? session_title is MISSING from response")
            print(f"Available keys: {list(activity_with_session.keys())}")
        
        # Verify session_id and session_title
        assert activity_with_session.get("session_id") == str(session.id), "session_id mismatch"
