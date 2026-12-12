"""Unit tests for app/api/notifications.py - Notifications API endpoints with persistent read state."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.models.user import User, UserRole
from app.models.notification import Notification, NotificationStatus, NotificationType


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_user():
    """Create mock authenticated user."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.role = UserRole.MEMBER
    return user


def create_mock_notification(
    user_id: uuid4,
    title: str,
    message: str,
    status: NotificationStatus = NotificationStatus.UNREAD,
    read_at = None
):
    """Helper to create a mock Notification."""
    notification = MagicMock(spec=Notification)
    notification.id = uuid4()
    notification.user_id = user_id
    notification.type = NotificationType.SYSTEM
    notification.title = title
    notification.message = message
    notification.status = status
    notification.read_at = read_at
    notification.created_at = datetime.now(timezone.utc)
    return notification


# ============================================================================
# Tests: list_notifications
# ============================================================================

def test_list_notifications_empty(mock_user):
    """Test list_notifications returns empty list."""
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        return []
    
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"] == []
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications


def test_list_notifications_returns_unread_and_read(mock_user):
    """Test list_notifications returns both unread and read notifications."""
    unread = create_mock_notification(
        mock_user.id,
        "Activity Assigned",
        "You have been assigned to activity X",
        status=NotificationStatus.UNREAD
    )
    read = create_mock_notification(
        mock_user.id,
        "Attendance Confirmed",
        "Your attendance has been confirmed",
        status=NotificationStatus.READ,
        read_at=datetime.now(timezone.utc)
    )
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        class MockDB:
            pass
        return MockDB()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    # Mock the NotificationService
    original_init = NotificationService.__init__
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        if status_filter is None:
            return [unread, read]
        elif status_filter == NotificationStatus.UNREAD:
            return [unread]
        elif status_filter == NotificationStatus.READ:
            return [read]
        return []
    
    NotificationService.__init__ = lambda self, db: original_init(self, db)
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 2
        assert data["data"][0]["status"] == "UNREAD"
        assert data["data"][1]["status"] == "READ"
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications


def test_list_notifications_filters_by_unread(mock_user):
    """Test list_notifications filters by UNREAD status."""
    unread = create_mock_notification(
        mock_user.id,
        "Test Notification",
        "Test message",
        status=NotificationStatus.UNREAD
    )
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        if status_filter == NotificationStatus.UNREAD:
            return [unread]
        return []
    
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications?status=UNREAD")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 1
        assert data["data"][0]["status"] == "UNREAD"
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications


def test_list_notifications_filters_by_type_block_applied(mock_user):
    """Test list_notifications filters by BLOCK_APPLIED type."""
    block_notif = create_mock_notification(
        mock_user.id,
        "Blocking Action",
        "You have been blocked",
        status=NotificationStatus.UNREAD
    )
    block_notif.type = NotificationType.BLOCK_APPLIED
    
    check_in_notif = create_mock_notification(
        mock_user.id,
        "Check In",
        "You checked in",
        status=NotificationStatus.UNREAD
    )
    check_in_notif.type = NotificationType.CHECK_IN
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        all_notifs = [block_notif, check_in_notif]
        if type_filter:
            return [n for n in all_notifs if n.type == type_filter]
        return all_notifs
    
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications?type=BLOCK_APPLIED")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 1
        assert data["data"][0]["type"] == "BLOCK_APPLIED"
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications


def test_list_notifications_filters_by_type_check_in(mock_user):
    """Test list_notifications filters by CHECK_IN type."""
    block_notif = create_mock_notification(
        mock_user.id,
        "Blocking Action",
        "You have been blocked",
        status=NotificationStatus.UNREAD
    )
    block_notif.type = NotificationType.BLOCK_APPLIED
    
    check_in_notif = create_mock_notification(
        mock_user.id,
        "Check In",
        "You checked in",
        status=NotificationStatus.UNREAD
    )
    check_in_notif.type = NotificationType.CHECK_IN
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        all_notifs = [block_notif, check_in_notif]
        if type_filter:
            return [n for n in all_notifs if n.type == type_filter]
        return all_notifs
    
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications?type=CHECK_IN")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 1
        assert data["data"][0]["type"] == "CHECK_IN"
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications


def test_list_notifications_filters_by_type_activity_assigned(mock_user):
    """Test list_notifications filters by ACTIVITY_ASSIGNED type."""
    activity_notif = create_mock_notification(
        mock_user.id,
        "Activity Assigned",
        "You have been assigned to an activity",
        status=NotificationStatus.UNREAD
    )
    activity_notif.type = NotificationType.ACTIVITY_ASSIGNED
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        if type_filter == NotificationType.ACTIVITY_ASSIGNED:
            return [activity_notif]
        return []
    
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications?type=ACTIVITY_ASSIGNED")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 1
        assert data["data"][0]["type"] == "ACTIVITY_ASSIGNED"
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications


def test_list_notifications_invalid_type_returns_400(mock_user):
    """Test list_notifications returns 400 for invalid type."""
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    try:
        client = TestClient(app)
        response = client.get("/notifications?type=INVALID_TYPE")
        
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_TYPE"
    finally:
        app.dependency_overrides.clear()


def test_list_notifications_requires_auth():
    """Test list_notifications requires authentication."""
    client = TestClient(app)
    response = client.get("/notifications")
    assert response.status_code in [401, 403, 422]


# ============================================================================
# Tests: mark_notification_read
# ============================================================================

def test_mark_notification_read_success(mock_user):
    """Test mark_notification_read persists READ status."""
    notification_id = uuid4()
    read_notif = create_mock_notification(
        mock_user.id,
        "Test",
        "Test message",
        status=NotificationStatus.READ,
        read_at=datetime.now(timezone.utc)
    )
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_mark_as_read = NotificationService.mark_as_read
    
    async def mock_mark_as_read(self, notif_id, user_id):
        if notif_id == notification_id and user_id == mock_user.id:
            return read_notif
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    
    NotificationService.mark_as_read = mock_mark_as_read
    
    try:
        client = TestClient(app)
        response = client.patch(f"/notifications/{notification_id}/read")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "Notification marked as read."
    finally:
        app.dependency_overrides.clear()
        NotificationService.mark_as_read = original_mark_as_read


def test_mark_notification_read_not_found(mock_user):
    """Test mark_notification_read returns 404 for non-existent notification."""
    notification_id = uuid4()
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    from fastapi import HTTPException, status
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_mark_as_read = NotificationService.mark_as_read
    
    async def mock_mark_as_read(self, notif_id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Notification not found"}
        )
    
    NotificationService.mark_as_read = mock_mark_as_read
    
    try:
        client = TestClient(app)
        response = client.patch(f"/notifications/{notification_id}/read")
        
        assert response.status_code == 404
    finally:
        app.dependency_overrides.clear()
        NotificationService.mark_as_read = original_mark_as_read


def test_mark_notification_read_requires_auth():
    """Test mark_notification_read requires authentication."""
    client = TestClient(app)
    response = client.patch(f"/notifications/{uuid4()}/read")
    assert response.status_code in [401, 403, 422]


# ============================================================================
# Tests: mark_all_notifications_read
# ============================================================================

def test_mark_all_notifications_read_success(mock_user):
    """Test mark_all_notifications_read updates all unread to READ."""
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_mark_all_as_read = NotificationService.mark_all_as_read
    
    async def mock_mark_all_as_read(self, user_id):
        if user_id == mock_user.id:
            return 3  # Count of updated notifications
        return 0
    
    NotificationService.mark_all_as_read = mock_mark_all_as_read
    
    try:
        client = TestClient(app)
        response = client.patch("/notifications/read-all")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "All notifications marked as read."
    finally:
        app.dependency_overrides.clear()
        NotificationService.mark_all_as_read = original_mark_all_as_read


def test_mark_all_notifications_read_requires_auth():
    """Test mark_all_notifications_read requires authentication."""
    client = TestClient(app)
    response = client.patch("/notifications/read-all")
    assert response.status_code in [401, 403, 422]


# ============================================================================
# Response structure tests
# ============================================================================

def test_list_notifications_response_structure(mock_user):
    """Test list_notifications returns correct response structure per Phase 1."""
    notif = create_mock_notification(
        mock_user.id,
        "Notification Title",
        "Notification description",
        status=NotificationStatus.UNREAD
    )
    
    async def override_get_current_user():
        return mock_user
    
    async def mock_get_db():
        return MagicMock()
    
    from app.core.database import get_db
    from app.services.notification_service import NotificationService
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = mock_get_db
    
    original_get_notifications = NotificationService.get_notifications
    
    async def mock_get_notifications(self, user_id, status_filter=None, type_filter=None):
        return [notif]
    
    NotificationService.get_notifications = mock_get_notifications
    
    try:
        client = TestClient(app)
        response = client.get("/notifications")
        data = response.json()
        
        # Verify response structure per API_contract.md
        assert "success" in data
        assert "message" in data
        assert "data" in data
        assert isinstance(data["data"], list)
        
        # Verify item structure
        item = data["data"][0]
        assert "id" in item
        assert "type" in item
        assert "title" in item
        assert "message" in item
        assert "status" in item
        assert "created_at" in item
        assert item["status"] == "UNREAD"
    finally:
        app.dependency_overrides.clear()
        NotificationService.get_notifications = original_get_notifications
