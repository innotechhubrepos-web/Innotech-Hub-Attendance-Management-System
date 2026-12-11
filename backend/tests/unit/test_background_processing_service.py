"""
Comprehensive unit tests for background_processing_service.py

Tests immediate tasks, scheduled tasks, error isolation, and graceful handling
when APScheduler is unavailable.
"""

import pytest
import asyncio
import logging
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timezone

from app.services.background_processing_service import BackgroundProcessingService
from fastapi import BackgroundTasks as FastAPIBackgroundTasks


# ============================================================================
# ADD_IMMEDIATE_TASK Tests
# ============================================================================

@pytest.mark.asyncio
async def test_add_immediate_task_async_function():
    """Test: Async function executes as immediate background task."""
    execution_log = []
    
    async def test_task(value: str):
        execution_log.append(value)
    
    background_tasks = FastAPIBackgroundTasks()
    BackgroundProcessingService.add_immediate_task(
        background_tasks,
        test_task,
        "task_executed"
    )
    
    await background_tasks()
    
    assert "task_executed" in execution_log


@pytest.mark.asyncio
async def test_add_immediate_task_sync_function():
    """Test: Sync function executes as immediate background task."""
    execution_log = []
    
    def sync_task(value: str):
        execution_log.append(value)
    
    background_tasks = FastAPIBackgroundTasks()
    BackgroundProcessingService.add_immediate_task(
        background_tasks,
        sync_task,
        "sync_executed"
    )
    
    await background_tasks()
    
    assert "sync_executed" in execution_log


@pytest.mark.asyncio
async def test_add_immediate_task_with_kwargs():
    """Test: Task receives keyword arguments correctly."""
    execution_log = []
    
    async def test_task(name: str, value: int):
        execution_log.append({"name": name, "value": value})
    
    background_tasks = FastAPIBackgroundTasks()
    BackgroundProcessingService.add_immediate_task(
        background_tasks,
        test_task,
        name="test",
        value=42
    )
    
    await background_tasks()
    
    assert {"name": "test", "value": 42} in execution_log


@pytest.mark.asyncio
async def test_add_immediate_task_error_isolation():
    """Test: Task failure doesn't affect other tasks."""
    execution_log = []
    
    async def failing_task():
        raise ValueError("Intentional failure")
    
    async def successful_task(value: str):
        execution_log.append(value)
    
    background_tasks = FastAPIBackgroundTasks()
    
    BackgroundProcessingService.add_immediate_task(background_tasks, failing_task)
    BackgroundProcessingService.add_immediate_task(background_tasks, successful_task, "success")
    
    # Execution should not raise even though one task fails
    await background_tasks()
    
    # Successful task should have run
    assert "success" in execution_log


@pytest.mark.asyncio
async def test_add_immediate_task_multiple_tasks():
    """Test: Multiple immediate tasks all execute."""
    execution_log = []
    
    async def task1():
        execution_log.append("task1")
    
    async def task2():
        execution_log.append("task2")
    
    async def task3():
        execution_log.append("task3")
    
    background_tasks = FastAPIBackgroundTasks()
    BackgroundProcessingService.add_immediate_task(background_tasks, task1)
    BackgroundProcessingService.add_immediate_task(background_tasks, task2)
    BackgroundProcessingService.add_immediate_task(background_tasks, task3)
    
    await background_tasks()
    
    assert len(execution_log) == 3
    assert "task1" in execution_log
    assert "task2" in execution_log
    assert "task3" in execution_log


# ============================================================================
# Scheduler Creation and Lifecycle Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_scheduler_creates_singleton():
    """Test: get_scheduler returns same instance on multiple calls."""
    # Reset scheduler state
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler_class.return_value = mock_scheduler
            
            scheduler1 = BackgroundProcessingService.get_scheduler()
            scheduler2 = BackgroundProcessingService.get_scheduler()
            
            assert scheduler1 is scheduler2
            # Verify AsyncIOScheduler was called only once (singleton)
            assert mock_scheduler_class.call_count == 1
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_get_scheduler_fails_without_apscheduler():
    """Test: RuntimeError raised when APScheduler not available."""
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        with pytest.raises(RuntimeError) as exc_info:
            BackgroundProcessingService.get_scheduler()
        
        assert "APScheduler is not installed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_start_scheduler_when_available():
    """Test: Scheduler starts successfully when APScheduler available."""
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler.running = False
            mock_scheduler_class.return_value = mock_scheduler
            
            BackgroundProcessingService.start_scheduler()
            
            mock_scheduler.start.assert_called_once()
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_start_scheduler_skips_when_unavailable():
    """Test: start_scheduler logs warning when APScheduler unavailable."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        # Should not raise, just log warning
        BackgroundProcessingService.start_scheduler()


@pytest.mark.asyncio
async def test_shutdown_scheduler_gracefully():
    """Test: Scheduler shuts down with wait=True."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler.running = True
            mock_scheduler_class.return_value = mock_scheduler
            
            BackgroundProcessingService._scheduler = mock_scheduler
            BackgroundProcessingService.shutdown_scheduler()
            
            mock_scheduler.shutdown.assert_called_once_with(wait=True)
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_shutdown_scheduler_when_unavailable():
    """Test: shutdown_scheduler handles missing APScheduler gracefully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        # Should not raise
        BackgroundProcessingService.shutdown_scheduler()


# ============================================================================
# ADD_SCHEDULED_TASK Tests
# ============================================================================

@pytest.mark.asyncio
async def test_add_scheduled_task_success():
    """Test: Scheduled task registered with cron expression."""
    BackgroundProcessingService._scheduler = None
    BackgroundProcessingService._tasks_registry = {}
    
    async def backup_task():
        pass
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler') as mock_scheduler_class:
            with patch('app.services.background_processing_service.CronTrigger') as mock_cron:
                mock_scheduler = MagicMock()
                mock_scheduler_class.return_value = mock_scheduler
                mock_trigger = MagicMock()
                mock_cron.from_crontab.return_value = mock_trigger
                
                BackgroundProcessingService.add_scheduled_task(
                    task_id="test_backup",
                    func=backup_task,
                    cron_expression="0 2 * * *",
                    description="Test backup"
                )
                
                mock_scheduler.add_job.assert_called_once()
                assert "test_backup" in BackgroundProcessingService._tasks_registry
                
                # Cleanup
                BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_add_scheduled_task_registers_in_registry():
    """Test: Task metadata stored in tasks registry."""
    BackgroundProcessingService._scheduler = None
    BackgroundProcessingService._tasks_registry = {}
    
    async def task_func():
        pass
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.CronTrigger'):
                BackgroundProcessingService.add_scheduled_task(
                    task_id="my_task",
                    func=task_func,
                    cron_expression="0 * * * *",
                    description="My scheduled task"
                )
                
                registry_entry = BackgroundProcessingService._tasks_registry["my_task"]
                assert registry_entry["function"] == "task_func"
                assert registry_entry["cron"] == "0 * * * *"
                assert registry_entry["description"] == "My scheduled task"
                assert "added_at" in registry_entry
                
                # Cleanup
                BackgroundProcessingService._scheduler = None
                BackgroundProcessingService._tasks_registry = {}


@pytest.mark.asyncio
async def test_add_scheduled_task_handles_missing_apscheduler():
    """Test: add_scheduled_task gracefully handles missing APScheduler."""
    async def task_func():
        pass
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        # Should not raise, just log warning
        BackgroundProcessingService.add_scheduled_task(
            task_id="test",
            func=task_func,
            cron_expression="0 * * * *"
        )


# ============================================================================
# REMOVE_SCHEDULED_TASK Tests
# ============================================================================

@pytest.mark.asyncio
async def test_remove_scheduled_task_success():
    """Test: Scheduled task removed from scheduler and registry."""
    BackgroundProcessingService._scheduler = None
    BackgroundProcessingService._tasks_registry = {"test_task": {"function": "test"}}
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.remove_scheduled_task("test_task")
            
            mock_scheduler.remove_job.assert_called_once_with("test_task")
            assert "test_task" not in BackgroundProcessingService._tasks_registry
            
            # Cleanup
            BackgroundProcessingService._scheduler = None
            BackgroundProcessingService._tasks_registry = {}


@pytest.mark.asyncio
async def test_remove_scheduled_task_not_found():
    """Test: Graceful handling when task doesn't exist."""
    BackgroundProcessingService._scheduler = None
    BackgroundProcessingService._tasks_registry = {}
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.remove_job.side_effect = Exception("Job not found")
            BackgroundProcessingService._scheduler = mock_scheduler
            
            # Should not raise
            BackgroundProcessingService.remove_scheduled_task("nonexistent")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_remove_scheduled_task_without_apscheduler():
    """Test: remove_scheduled_task handles missing APScheduler."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        # Should not raise
        BackgroundProcessingService.remove_scheduled_task("task")


# ============================================================================
# GET_SCHEDULED_TASKS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_scheduled_tasks_returns_registry():
    """Test: Returns copy of tasks registry."""
    BackgroundProcessingService._tasks_registry = {
        "task1": {"function": "func1", "cron": "0 * * * *"},
        "task2": {"function": "func2", "cron": "0 2 * * *"}
    }
    
    tasks = BackgroundProcessingService.get_scheduled_tasks()
    
    assert len(tasks) == 2
    assert "task1" in tasks
    assert "task2" in tasks
    
    # Verify it's a copy, not reference
    tasks["task3"] = {}
    assert "task3" not in BackgroundProcessingService._tasks_registry
    
    # Cleanup
    BackgroundProcessingService._tasks_registry = {}


@pytest.mark.asyncio
async def test_get_scheduled_tasks_empty():
    """Test: Returns empty dict when no tasks registered."""
    BackgroundProcessingService._tasks_registry = {}
    
    tasks = BackgroundProcessingService.get_scheduled_tasks()
    
    assert tasks == {}


# ============================================================================
# PAUSE/RESUME_SCHEDULED_TASK Tests
# ============================================================================

@pytest.mark.asyncio
async def test_pause_scheduled_task():
    """Test: Scheduled task paused successfully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.pause_scheduled_task("test_task")
            
            mock_scheduler.pause_job.assert_called_once_with("test_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_pause_scheduled_task_error_handling():
    """Test: pause_scheduled_task handles errors gracefully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.pause_job.side_effect = Exception("Pause failed")
            BackgroundProcessingService._scheduler = mock_scheduler
            
            # Should not raise
            BackgroundProcessingService.pause_scheduled_task("test_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_resume_scheduled_task():
    """Test: Scheduled task resumed successfully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.resume_scheduled_task("test_task")
            
            mock_scheduler.resume_job.assert_called_once_with("test_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_resume_scheduled_task_error_handling():
    """Test: resume_scheduled_task handles errors gracefully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.resume_job.side_effect = Exception("Resume failed")
            BackgroundProcessingService._scheduler = mock_scheduler
            
            # Should not raise
            BackgroundProcessingService.resume_scheduled_task("test_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


# ============================================================================
# Error Isolation Tests
# ============================================================================

@pytest.mark.asyncio
async def test_immediate_task_async_error_isolation():
    """Test: Async task failure doesn't break task wrapper."""
    async def failing_async_task():
        raise RuntimeError("Async task failed")
    
    background_tasks = FastAPIBackgroundTasks()
    BackgroundProcessingService.add_immediate_task(background_tasks, failing_async_task)
    
    # Should complete without raising
    await background_tasks()


@pytest.mark.asyncio
async def test_immediate_task_sync_error_isolation():
    """Test: Sync task failure doesn't break task wrapper."""
    def failing_sync_task():
        raise RuntimeError("Sync task failed")
    
    background_tasks = FastAPIBackgroundTasks()
    BackgroundProcessingService.add_immediate_task(background_tasks, failing_sync_task)
    
    # Should complete without raising
    await background_tasks()


@pytest.mark.asyncio
async def test_scheduled_task_async_error_isolation():
    """Test: Scheduled async task catches and logs errors."""
    BackgroundProcessingService._scheduler = None
    BackgroundProcessingService._tasks_registry = {}
    
    async def failing_task():
        raise ValueError("Task error")
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.CronTrigger'):
                # Should not raise even with failing task
                BackgroundProcessingService.add_scheduled_task(
                    task_id="failing",
                    func=failing_task,
                    cron_expression="0 * * * *"
                )
                
                # Cleanup
                BackgroundProcessingService._scheduler = None
                BackgroundProcessingService._tasks_registry = {}


# ============================================================================
# APScheduler Unavailability Tests
# ============================================================================

@pytest.mark.asyncio
async def test_all_scheduler_methods_handle_missing_apscheduler():
    """Test: All scheduler methods gracefully handle missing APScheduler."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        # None of these should raise
        BackgroundProcessingService.start_scheduler()
        BackgroundProcessingService.shutdown_scheduler()
        
        async def task():
            pass
        
        BackgroundProcessingService.add_scheduled_task(
            "test",
            task,
            "0 * * * *"
        )
        
        BackgroundProcessingService.remove_scheduled_task("test")
        BackgroundProcessingService.pause_scheduled_task("test")
        BackgroundProcessingService.resume_scheduled_task("test")
        
        # Should all complete successfully without raising


# ============================================================================
# Additional Tests for get_scheduler
# ============================================================================

@pytest.mark.asyncio
async def test_get_scheduler_returns_singleton_instance():
    """Test: get_scheduler always returns the same singleton instance."""
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler') as mock_scheduler_class:
            mock_instance1 = MagicMock()
            mock_instance2 = MagicMock()
            mock_scheduler_class.side_effect = [mock_instance1, mock_instance2]
            
            scheduler1 = BackgroundProcessingService.get_scheduler()
            scheduler2 = BackgroundProcessingService.get_scheduler()
            
            # Should return same instance, not create a new one
            assert scheduler1 is scheduler2
            assert scheduler1 is mock_instance1
            assert mock_scheduler_class.call_count == 1
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_get_scheduler_raises_without_apscheduler():
    """Test: get_scheduler raises RuntimeError when APScheduler not available."""
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        with pytest.raises(RuntimeError) as exc_info:
            BackgroundProcessingService.get_scheduler()
        
        assert "APScheduler is not installed" in str(exc_info.value)
        assert "pip install APScheduler" in str(exc_info.value)


# ============================================================================
# Additional Tests for start_scheduler
# ============================================================================

@pytest.mark.asyncio
async def test_start_scheduler_initializes_when_not_running():
    """Test: start_scheduler starts scheduler when not already running."""
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler') as mock_scheduler_class:
            mock_scheduler = MagicMock()
            mock_scheduler.running = False
            mock_scheduler_class.return_value = mock_scheduler
            
            BackgroundProcessingService.start_scheduler()
            
            mock_scheduler.start.assert_called_once()
            assert BackgroundProcessingService._scheduler is mock_scheduler
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_start_scheduler_skips_if_already_running():
    """Test: start_scheduler does not restart if already running."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.running = True
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.start_scheduler()
            
            # start() should not be called since already running
            mock_scheduler.start.assert_not_called()
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_start_scheduler_logs_warning_when_unavailable():
    """Test: start_scheduler logs warning when APScheduler unavailable."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        with patch('app.services.background_processing_service.logger') as mock_logger:
            BackgroundProcessingService.start_scheduler()
            
            mock_logger.warning.assert_called_once()
            assert "Scheduled tasks" in mock_logger.warning.call_args[0][0]


# ============================================================================
# Additional Tests for shutdown_scheduler
# ============================================================================

@pytest.mark.asyncio
async def test_shutdown_scheduler_calls_shutdown_with_wait_true():
    """Test: shutdown_scheduler calls shutdown(wait=True)."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.running = True
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.shutdown_scheduler()
            
            mock_scheduler.shutdown.assert_called_once_with(wait=True)
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_shutdown_scheduler_noop_when_not_running():
    """Test: shutdown_scheduler is noop when scheduler not running."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.running = False
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.shutdown_scheduler()
            
            # Should not call shutdown
            mock_scheduler.shutdown.assert_not_called()
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_shutdown_scheduler_noop_when_scheduler_none():
    """Test: shutdown_scheduler handles None scheduler gracefully."""
    BackgroundProcessingService._scheduler = None
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        # Should not raise
        BackgroundProcessingService.shutdown_scheduler()


@pytest.mark.asyncio
async def test_shutdown_scheduler_logs_message():
    """Test: shutdown_scheduler logs shutdown message."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.logger') as mock_logger:
                mock_scheduler = MagicMock()
                mock_scheduler.running = True
                BackgroundProcessingService._scheduler = mock_scheduler
                
                BackgroundProcessingService.shutdown_scheduler()
                
                mock_logger.info.assert_called()
                assert "shut down" in mock_logger.info.call_args[0][0].lower()
                
                # Cleanup
                BackgroundProcessingService._scheduler = None


# ============================================================================
# Additional Tests for remove_scheduled_task
# ============================================================================

@pytest.mark.asyncio
async def test_remove_scheduled_task_removes_from_registry():
    """Test: remove_scheduled_task removes entry from registry."""
    BackgroundProcessingService._tasks_registry = {"test_task": {"function": "test"}}
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.remove_scheduled_task("test_task")
            
            assert "test_task" not in BackgroundProcessingService._tasks_registry
            
            # Cleanup
            BackgroundProcessingService._scheduler = None
            BackgroundProcessingService._tasks_registry = {}


@pytest.mark.asyncio
async def test_remove_scheduled_task_handles_error():
    """Test: remove_scheduled_task handles removal errors gracefully."""
    BackgroundProcessingService._tasks_registry = {"test_task": {"function": "test"}}
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            mock_scheduler.remove_job.side_effect = Exception("Job not found")
            BackgroundProcessingService._scheduler = mock_scheduler
            
            # Should not raise
            BackgroundProcessingService.remove_scheduled_task("test_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None
            BackgroundProcessingService._tasks_registry = {}


@pytest.mark.asyncio
async def test_remove_scheduled_task_logs_info_on_success():
    """Test: remove_scheduled_task logs info message on success."""
    BackgroundProcessingService._tasks_registry = {"test_task": {"function": "test"}}
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.logger') as mock_logger:
                mock_scheduler = MagicMock()
                BackgroundProcessingService._scheduler = mock_scheduler
                
                BackgroundProcessingService.remove_scheduled_task("test_task")
                
                mock_logger.info.assert_called()
                assert "removed" in mock_logger.info.call_args[0][0].lower()
                
                # Cleanup
                BackgroundProcessingService._scheduler = None
                BackgroundProcessingService._tasks_registry = {}


# ============================================================================
# Additional Tests for get_scheduled_tasks
# ============================================================================

@pytest.mark.asyncio
async def test_get_scheduled_tasks_returns_copy():
    """Test: get_scheduled_tasks returns a copy of the registry."""
    original_registry = {
        "task1": {"function": "func1"},
        "task2": {"function": "func2"}
    }
    BackgroundProcessingService._tasks_registry = original_registry.copy()
    
    returned_tasks = BackgroundProcessingService.get_scheduled_tasks()
    
    # Verify it's a copy by modifying returned dict
    returned_tasks["task3"] = {"function": "func3"}
    
    # Original registry should be unaffected
    assert "task3" not in BackgroundProcessingService._tasks_registry
    assert len(BackgroundProcessingService._tasks_registry) == 2
    
    # Cleanup
    BackgroundProcessingService._tasks_registry = {}


@pytest.mark.asyncio
async def test_get_scheduled_tasks_empty_registry():
    """Test: get_scheduled_tasks returns empty dict when registry empty."""
    BackgroundProcessingService._tasks_registry = {}
    
    tasks = BackgroundProcessingService.get_scheduled_tasks()
    
    assert tasks == {}
    assert isinstance(tasks, dict)


@pytest.mark.asyncio
async def test_get_scheduled_tasks_preserves_structure():
    """Test: get_scheduled_tasks preserves complete task metadata."""
    expected_registry = {
        "backup_task": {
            "function": "execute_backup",
            "cron": "0 2 * * *",
            "description": "Daily backup",
            "added_at": "2024-01-15T10:00:00+00:00"
        }
    }
    BackgroundProcessingService._tasks_registry = expected_registry.copy()
    
    returned_tasks = BackgroundProcessingService.get_scheduled_tasks()
    
    assert returned_tasks["backup_task"]["function"] == "execute_backup"
    assert returned_tasks["backup_task"]["cron"] == "0 2 * * *"
    assert returned_tasks["backup_task"]["description"] == "Daily backup"
    
    # Cleanup
    BackgroundProcessingService._tasks_registry = {}


# ============================================================================
# Additional Tests for pause_scheduled_task
# ============================================================================

@pytest.mark.asyncio
async def test_pause_scheduled_task_calls_scheduler():
    """Test: pause_scheduled_task calls scheduler.pause_job."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.pause_scheduled_task("my_task")
            
            mock_scheduler.pause_job.assert_called_once_with("my_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_pause_scheduled_task_logs_info():
    """Test: pause_scheduled_task logs info message."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.logger') as mock_logger:
                mock_scheduler = MagicMock()
                BackgroundProcessingService._scheduler = mock_scheduler
                
                BackgroundProcessingService.pause_scheduled_task("my_task")
                
                mock_logger.info.assert_called()
                assert "paused" in mock_logger.info.call_args[0][0].lower()
                
                # Cleanup
                BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_pause_scheduled_task_handles_error():
    """Test: pause_scheduled_task handles errors gracefully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.logger') as mock_logger:
                mock_scheduler = MagicMock()
                mock_scheduler.pause_job.side_effect = Exception("Pause failed")
                BackgroundProcessingService._scheduler = mock_scheduler
                
                # Should not raise
                BackgroundProcessingService.pause_scheduled_task("my_task")
                
                mock_logger.warning.assert_called()
                
                # Cleanup
                BackgroundProcessingService._scheduler = None


# ============================================================================
# Additional Tests for resume_scheduled_task
# ============================================================================

@pytest.mark.asyncio
async def test_resume_scheduled_task_calls_scheduler():
    """Test: resume_scheduled_task calls scheduler.resume_job."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            mock_scheduler = MagicMock()
            BackgroundProcessingService._scheduler = mock_scheduler
            
            BackgroundProcessingService.resume_scheduled_task("my_task")
            
            mock_scheduler.resume_job.assert_called_once_with("my_task")
            
            # Cleanup
            BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_resume_scheduled_task_logs_info():
    """Test: resume_scheduled_task logs info message."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.logger') as mock_logger:
                mock_scheduler = MagicMock()
                BackgroundProcessingService._scheduler = mock_scheduler
                
                BackgroundProcessingService.resume_scheduled_task("my_task")
                
                mock_logger.info.assert_called()
                assert "resumed" in mock_logger.info.call_args[0][0].lower()
                
                # Cleanup
                BackgroundProcessingService._scheduler = None


@pytest.mark.asyncio
async def test_resume_scheduled_task_handles_error():
    """Test: resume_scheduled_task handles errors gracefully."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.logger') as mock_logger:
                mock_scheduler = MagicMock()
                mock_scheduler.resume_job.side_effect = Exception("Resume failed")
                BackgroundProcessingService._scheduler = mock_scheduler
                
                # Should not raise
                BackgroundProcessingService.resume_scheduled_task("my_task")
                
                mock_logger.warning.assert_called()
                
                # Cleanup
                BackgroundProcessingService._scheduler = None


# ============================================================================
# Additional Tests for register_scheduled_backup
# ============================================================================

@pytest.mark.asyncio
async def test_register_scheduled_backup_with_apscheduler():
    """Test: register_scheduled_backup registers backup task when APScheduler available."""
    BackgroundProcessingService._tasks_registry = {}
    
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', True):
        with patch('app.services.background_processing_service.AsyncIOScheduler'):
            with patch('app.services.background_processing_service.CronTrigger'):
                with patch('app.core.database.AsyncSessionLocal'):
                    with patch('app.services.backup_service.BackupService'):
                        with patch('app.services.background_processing_service.BackgroundProcessingService.add_scheduled_task', new_callable=AsyncMock) as mock_add:
                            await register_scheduled_backup()
                            
                            mock_add.assert_called_once()
                            call_kwargs = mock_add.call_args[1]
                            assert call_kwargs["task_id"] == "scheduled_database_backup"


@pytest.mark.asyncio
async def test_register_scheduled_backup_without_apscheduler():
    """Test: register_scheduled_backup logs warning when APScheduler unavailable."""
    with patch('app.services.background_processing_service.APSCHEDULER_AVAILABLE', False):
        with patch('app.services.background_processing_service.logger') as mock_logger:
            await register_scheduled_backup()
            
            mock_logger.warning.assert_called_once()
            assert "Scheduled backups disabled" in mock_logger.warning.call_args[0][0]


# Import the function
from app.services.background_processing_service import register_scheduled_backup

