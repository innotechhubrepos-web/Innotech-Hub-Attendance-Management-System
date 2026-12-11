"""Tests for attendance photo upload API (offline synchronization)."""

import io
import pytest
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import status
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token


@pytest.fixture
async def admin_token(test_admin_user):
    """Create JWT token for admin user."""
    token = create_access_token(data={"sub": str(test_admin_user.id)})
    return token


@pytest.fixture
async def member_token(test_member_user):
    """Create JWT token for member user."""
    token = create_access_token(data={"sub": str(test_member_user.id)})
    return token


@pytest.fixture
async def member2_user(test_db):
    """Create a second test member user."""
    from app.core.security import hash_password
    from app.models.user import User
    
    user = User(
        id=uuid4(),
        full_name="Test Member 2",
        email="member2@test.com",
        password_hash=hash_password("MemberPass123!"),
        role="member"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def member2_token(member2_user):
    """Create JWT token for second member user."""
    token = create_access_token(data={"sub": str(member2_user.id)})
    return token


@pytest.fixture
async def test_session_open(test_db, test_admin_user):
    """Create an open test session."""
    from datetime import datetime, timezone, timedelta
    from app.models.session import Session, SessionStatus, BoundaryType
    
    now = datetime.now(timezone.utc)
    session = Session(
        id=uuid4(),
        title="Open Test Session",
        purpose="For testing",
        date=now.date(),
        start_time=now - timedelta(minutes=5),
        end_time=now + timedelta(hours=3),
        grace_period_minutes=10,
        boundary_type=BoundaryType.GEOJSON,
        geojson={
            "type": "Polygon",
            "coordinates": [[
                [76.9558, 11.0168],  # Coimbatore coordinates
                [76.9568, 11.0168],
                [76.9568, 11.0158],
                [76.9558, 11.0158],
                [76.9558, 11.0168],
            ]],
        },
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status=SessionStatus.OPEN,
        created_by=test_admin_user.id
    )
    print(f"DEBUG FIXTURE: Created session with start_time={session.start_time} (tzinfo={session.start_time.tzinfo}), end_time={session.end_time} (tzinfo={session.end_time.tzinfo})")
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    print(f"DEBUG FIXTURE: After DB refresh: start_time={session.start_time} (tzinfo={session.start_time.tzinfo}), end_time={session.end_time} (tzinfo={session.end_time.tzinfo})")
    return session


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency - creates fresh session per request."""
    # Access the async engine from the session's internal bind attribute
    # AsyncSession stores the engine in ._async_engine or .bind
    engine = getattr(test_db, '_async_engine', None) or getattr(test_db, 'bind', None)
    
    if engine is None:
        # Fallback: try to get from get_bind()
        bind = test_db.get_bind()
        if hasattr(bind, '_proxied'):
            # It's an AsyncConnection, get its engine
            engine = bind._proxied.engine if hasattr(bind._proxied, 'engine') else bind._proxied
        else:
            engine = bind
    
    async def _override_get_db():
        # Create a new session for each request (mimics production behavior)
        async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session_maker() as session:
            yield session
            await session.close()
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()



class TestAttendancePhotoUpload:
    """Test attendance photo upload for offline synchronization."""
    
    @pytest.mark.asyncio
    async def test_upload_photo_as_member_success(self, member_token, override_get_db):
        """Test successful photo upload by authenticated member."""
        # Create photo file
        photo_content = b"fake-jpeg-content"
        photo_file = ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/attendance/photos",
                files={"photo": photo_file},
                data={"device_id": device_id},
                headers={"Authorization": f"Bearer {member_token}"}
            )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert "photo_reference" in data
        assert "upload_id" in data
        assert "uploaded_at" in data
        assert data["photo_reference"].startswith("media/attendance/")
    
    @pytest.mark.asyncio
    async def test_upload_photo_unauthorized(self, override_get_db):
        """Test photo upload without authentication fails."""
        photo_content = b"fake-jpeg-content"
        photo_file = ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/attendance/photos",
                files={"photo": photo_file},
                data={"device_id": device_id}
            )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    @pytest.mark.asyncio
    async def test_upload_photo_admin_forbidden(self, admin_token, override_get_db):
        """Test photo upload as admin fails (member-only operation)."""
        photo_content = b"fake-jpeg-content"
        photo_file = ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/attendance/photos",
                files={"photo": photo_file},
                data={"device_id": device_id},
                headers={"Authorization": f"Bearer {admin_token}"}
            )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    @pytest.mark.asyncio
    async def test_upload_invalid_file_type(self, member_token, override_get_db):
        """Test uploading non-image file is rejected."""
        text_content = b"not an image"
        text_file = ("document.txt", io.BytesIO(text_content), "text/plain")
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/attendance/photos",
                files={"photo": text_file},
                data={"device_id": device_id},
                headers={"Authorization": f"Bearer {member_token}"}
            )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert response.json()["detail"]["code"] == "INVALID_FILE_TYPE"
    
    @pytest.mark.asyncio
    async def test_upload_file_too_large(self, member_token, override_get_db):
        """Test uploading photo larger than 5MB is rejected."""
        # Create 6MB file
        large_content = b"x" * (6 * 1024 * 1024)
        large_file = ("large.jpg", io.BytesIO(large_content), "image/jpeg")
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/attendance/photos",
                files={"photo": large_file},
                data={"device_id": device_id},
                headers={"Authorization": f"Bearer {member_token}"}
            )
        
        assert response.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
        assert response.json()["detail"]["code"] == "FILE_TOO_LARGE"
    
    @pytest.mark.asyncio
    async def test_upload_missing_device_id(self, member_token, override_get_db):
        """Test photo upload without device_id fails."""
        photo_content = b"fake-jpeg-content"
        photo_file = ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/attendance/photos",
                files={"photo": photo_file},
                headers={"Authorization": f"Bearer {member_token}"}
            )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY



class TestCheckinSyncWithPhotoReference:
    """Test CHECK_IN synchronization with photo reference."""
    
    @pytest.mark.asyncio
    async def test_checkin_sync_with_valid_photo_reference(
        self,
        member_token,
        test_session_open,
        override_get_db
    ):
        """Test successful CHECK_IN sync with valid photo reference."""
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # First upload photo
            photo_content = b"fake-jpeg-content"
            photo_file = ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")
            
            upload_response = await client.post(
                "/attendance/photos",
                files={"photo": photo_file},
                data={"device_id": device_id},
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert upload_response.status_code == status.HTTP_201_CREATED
            photo_reference = upload_response.json()["photo_reference"]
            
            # Sync CHECK_IN with photo reference
            sync_payload = {
                "deviceId": device_id,
                "lastSyncAt": None,
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "CHECK_IN",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {
                            "sessionId": str(test_session_open.id),
                            "latitude": 11.0163,
                            "longitude": 76.9563,
                            "gpsAccuracyMeters": 10.0,
                            "photoReference": photo_reference
                        }
                    }
                ]
            }
            
            response = await client.post(
                "/sync",
                json=sync_payload,
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            
            assert data["successful"] == 1
            assert data["failed"] == 0
            assert data["results"][0]["status"] == "SUCCESS"
    
    @pytest.mark.asyncio
    async def test_checkin_sync_missing_photo_reference(
        self,
        member_token,
        test_session_open,
        override_get_db
    ):
        """Test CHECK_IN sync without photo reference fails."""
        device_id = str(uuid4())
        
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                    "payload": {
                        "sessionId": str(test_session_open.id),
                        "latitude": 11.0168,
                        "longitude": 76.9558,
                        "gpsAccuracyMeters": 10.0
                        # Missing photoReference
                    }
                }
            ]
        }
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/sync",
                json=sync_payload,
                headers={"Authorization": f"Bearer {member_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["failed"] == 1
        assert data["results"][0]["status"] == "FAILED"
        # Check that the reason mentions photoReference
        assert "photoReference" in data["results"][0]["reason"] or "photo" in data["results"][0]["reason"].lower()
    
    @pytest.mark.asyncio
    async def test_checkin_sync_invalid_photo_reference(
        self,
        member_token,
        test_session_open,
        override_get_db
    ):
        """Test CHECK_IN sync with non-existent photo reference fails."""
        device_id = str(uuid4())
        fake_photo_ref = "media/attendance/2026/09/06/nonexistent.jpg"
        
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                    "payload": {
                        "sessionId": str(test_session_open.id),
                        "latitude": 11.0168,
                        "longitude": 76.9558,
                        "gpsAccuracyMeters": 10.0,
                        "photoReference": fake_photo_ref
                    }
                }
            ]
        }
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/sync",
                json=sync_payload,
                headers={"Authorization": f"Bearer {member_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["failed"] == 1
        assert data["results"][0]["status"] == "FAILED"
        # The specific error code depends on implementation
        # Should indicate photo not found or unauthorized
    
    @pytest.mark.asyncio
    async def test_checkin_sync_another_members_photo(
        self,
        member_token,
        member2_token,
        member2_user,
        test_session_open,
        override_get_db
    ):
        """Test CHECK_IN sync cannot use another member's photo."""
        device_id = str(uuid4())
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Member 1 uploads photo
            photo_content = b"fake-jpeg-content"
            photo_file = ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")
            
            upload_response = await client.post(
                "/attendance/photos",
                files={"photo": photo_file},
                data={"device_id": device_id},
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            photo_reference = upload_response.json()["photo_reference"]
            
            # Member 2 tries to use member 1's photo
            sync_payload = {
                "deviceId": device_id,
                "lastSyncAt": None,
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "CHECK_IN",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {
                            "sessionId": str(test_session_open.id),
                            "latitude": 11.0163,
                            "longitude": 76.9563,
                            "gpsAccuracyMeters": 10.0,
                            "photoReference": photo_reference
                        }
                    }
                ]
            }
            
            response = await client.post(
                "/sync",
                json=sync_payload,
                headers={"Authorization": f"Bearer {member2_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["failed"] == 1
            assert data["results"][0]["status"] == "FAILED"
            # Should indicate photo ownership/authorization failure

