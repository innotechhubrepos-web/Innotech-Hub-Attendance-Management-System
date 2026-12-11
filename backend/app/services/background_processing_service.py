"""
Background Processing Service - M24 Production Hardening

Provides:
1. Immediate Background Tasks (via FastAPI BackgroundTasks)
2. Scheduled Background Tasks (via APScheduler)
3. Task isolation and error handling
4. Integration with M23 backup scheduling

Note: APScheduler is optional dependency. Scheduled tasks require APScheduler to be installed.
"""

import logging
import asyncio
from typing import Callable, Optional, Dict, Any
from datetime import datetime, timezone

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    AsyncIOScheduler = None
    CronTrigger = None

from fastapi import BackgroundTasks as FastAPIBackgroundTasks

from app.core.config import settings


logger = logging.getLogger(__name__)


class BackgroundProcessingService:
    """
    Service for managing background tasks (immediate and scheduled).
    
    M24 Implementation:
    - Immediate tasks: Execute async tasks in the background without blocking response
    - Scheduled tasks: Run recurring jobs (e.g., backups, cleanup) on a schedule
    - Task isolation: Errors in one task don't affect others
    - Graceful shutdown: Waits for running tasks before shutdown
    """
    
    _scheduler: Optional['AsyncIOScheduler'] = None
    _tasks_registry: Dict[str, Dict[str, Any]] = {}
    
    @classmethod
    def get_scheduler(cls) -> 'AsyncIOScheduler':
        """Get or create the singleton scheduler instance."""
        if not APSCHEDULER_AVAILABLE:
            raise RuntimeError(
                "APScheduler is not installed. Install it with: pip install APScheduler==3.10.4"
            )
        
        if cls._scheduler is None:
            cls._scheduler = AsyncIOScheduler(timezone="UTC")
            logger.info("APScheduler created")
        return cls._scheduler
    
    @classmethod
    def start_scheduler(cls):
        """Start the background task scheduler."""
        if not APSCHEDULER_AVAILABLE:
            logger.warning("APScheduler not available. Scheduled tasks will not run.")
            return
        
        scheduler = cls.get_scheduler()
        if not scheduler.running:
            scheduler.start()
            logger.info("APScheduler started")
    
    @classmethod
    def shutdown_scheduler(cls):
        """Gracefully shutdown the scheduler."""
        if not APSCHEDULER_AVAILABLE:
            return
        
        if cls._scheduler and cls._scheduler.running:
            cls._scheduler.shutdown(wait=True)
            logger.info("APScheduler shut down")
    
    @classmethod
    def add_immediate_task(
        cls,
        background_tasks: FastAPIBackgroundTasks,
        func: Callable,
        *args,
        **kwargs
    ):
        """
        Add an immediate background task (non-blocking).
        
        Task executes after the response is sent to client.
        Suitable for: sending emails, logging, cleanup operations.
        
        Args:
            background_tasks: FastAPI BackgroundTasks instance
            func: Async or sync function to execute
            *args, **kwargs: Arguments to pass to func
        """
        async def isolated_task():
            """Wrapper to provide task isolation."""
            try:
                if asyncio.iscoroutinefunction(func):
                    await func(*args, **kwargs)
                else:
                    func(*args, **kwargs)
            except Exception as e:
                logger.error(
                    f"Immediate background task {func.__name__} failed: {e}",
                    exc_info=True
                )
        
        background_tasks.add_task(isolated_task)
        logger.debug(f"Added immediate background task: {func.__name__}")
    
    @classmethod
    def add_scheduled_task(
        cls,
        task_id: str,
        func: Callable,
        cron_expression: str,
        description: str = "",
        replace_existing: bool = True,
        *args,
        **kwargs
    ):
        """
        Add a scheduled recurring task.
        
        Args:
            task_id: Unique identifier for the task
            func: Async function to execute
            cron_expression: Cron expression (e.g., "0 2 * * *" for 2 AM daily)
            description: Human-readable task description
            replace_existing: Replace task if it already exists
            *args, **kwargs: Arguments to pass to func
        """
        if not APSCHEDULER_AVAILABLE:
            logger.warning(f"Cannot add scheduled task {task_id}: APScheduler not installed")
            return
        
        scheduler = cls.get_scheduler()
        
        async def isolated_scheduled_task():
            """Wrapper to provide task isolation for scheduled tasks."""
            try:
                logger.info(f"Executing scheduled task: {task_id}")
                if asyncio.iscoroutinefunction(func):
                    await func(*args, **kwargs)
                else:
                    func(*args, **kwargs)
                logger.info(f"Scheduled task completed: {task_id}")
            except Exception as e:
                logger.error(
                    f"Scheduled task {task_id} failed: {e}",
                    exc_info=True
                )
        
        # Add task to scheduler
        trigger = CronTrigger.from_crontab(cron_expression)
        scheduler.add_job(
            isolated_scheduled_task,
            trigger=trigger,
            id=task_id,
            name=description or task_id,
            replace_existing=replace_existing
        )
        
        # Register in tasks registry
        cls._tasks_registry[task_id] = {
            "function": func.__name__,
            "cron": cron_expression,
            "description": description,
            "added_at": datetime.now(timezone.utc).isoformat()
        }
        
        logger.info(f"Scheduled task registered: {task_id} ({cron_expression})")
    
    @classmethod
    def remove_scheduled_task(cls, task_id: str):
        """Remove a scheduled task by ID."""
        if not APSCHEDULER_AVAILABLE:
            return
        
        scheduler = cls.get_scheduler()
        try:
            scheduler.remove_job(task_id)
            if task_id in cls._tasks_registry:
                del cls._tasks_registry[task_id]
            logger.info(f"Scheduled task removed: {task_id}")
        except Exception as e:
            logger.warning(f"Failed to remove scheduled task {task_id}: {e}")
    
    @classmethod
    def get_scheduled_tasks(cls) -> Dict[str, Dict[str, Any]]:
        """Get list of all registered scheduled tasks."""
        return cls._tasks_registry.copy()
    
    @classmethod
    def pause_scheduled_task(cls, task_id: str):
        """Pause a scheduled task."""
        if not APSCHEDULER_AVAILABLE:
            return
        
        scheduler = cls.get_scheduler()
        try:
            scheduler.pause_job(task_id)
            logger.info(f"Scheduled task paused: {task_id}")
        except Exception as e:
            logger.warning(f"Failed to pause scheduled task {task_id}: {e}")
    
    @classmethod
    def resume_scheduled_task(cls, task_id: str):
        """Resume a paused scheduled task."""
        if not APSCHEDULER_AVAILABLE:
            return
        
        scheduler = cls.get_scheduler()
        try:
            scheduler.resume_job(task_id)
            logger.info(f"Scheduled task resumed: {task_id}")
        except Exception as e:
            logger.warning(f"Failed to resume scheduled task {task_id}: {e}")


# M24 + M23 Integration: Register scheduled backup task on startup
async def register_scheduled_backup():
    """Register the scheduled backup task from M23."""
    if not APSCHEDULER_AVAILABLE:
        logger.warning("Scheduled backups disabled: APScheduler not installed")
        return
    
    from app.services.backup_service import BackupService
    from app.core.database import AsyncSessionLocal
    
    async def execute_scheduled_backup_task():
        """Execute scheduled backup using M23 BackupService."""
        async with AsyncSessionLocal() as db:
            backup_service = BackupService(db)
            try:
                await backup_service.execute_scheduled_backup()
                logger.info("Scheduled backup completed successfully")
            except Exception as e:
                logger.error(f"Scheduled backup failed: {e}", exc_info=True)
    
    BackgroundProcessingService.add_scheduled_task(
        task_id="scheduled_database_backup",
        func=execute_scheduled_backup_task,
        cron_expression=settings.BACKUP_SCHEDULE_CRON,
        description="Daily automated database backup (M23)"
    )
    
    logger.info(f"Scheduled backup task registered: {settings.BACKUP_SCHEDULE_CRON}")
