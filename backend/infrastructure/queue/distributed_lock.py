"""Distributed locking for preventing duplicate task processing."""
import uuid
from datetime import datetime, timedelta
import structlog

from infrastructure.cache.redis_client import redis_client

logger = structlog.get_logger()


class DistributedLock:
    """Redis-based distributed lock for task coordination."""
    
    def __init__(self, key: str, timeout: int = 300, auto_renew: bool = False):
        """
        Initialize distributed lock.
        
        Args:
            key: Lock key
            timeout: Lock timeout in seconds
            auto_renew: Automatically renew lock before expiration
        """
        self.key = f"lock:{key}"
        self.timeout = timeout
        self.auto_renew = auto_renew
        self.lock_id = str(uuid.uuid4())
        self.acquired = False
    
    async def acquire(self) -> bool:
        """
        Acquire lock.
        
        Returns:
            True if lock acquired, False if already locked
        """
        try:
            # Try to set lock with NX (only if not exists)
            result = await redis_client.set(
                self.key,
                self.lock_id,
                ex=self.timeout,
                nx=True
            )
            
            if result:
                self.acquired = True
                logger.info("lock_acquired", key=self.key, lock_id=self.lock_id)
                return True
            else:
                logger.warning("lock_already_held", key=self.key)
                return False
        except Exception as e:
            logger.error("lock_acquisition_failed", key=self.key, error=str(e))
            return False
    
    async def release(self) -> bool:
        """
        Release lock.
        
        Returns:
            True if lock released, False if lock not held or expired
        """
        try:
            # Only delete if we own the lock
            current_lock_id = await redis_client.get(self.key)
            
            if current_lock_id == self.lock_id:
                await redis_client.delete(self.key)
                self.acquired = False
                logger.info("lock_released", key=self.key)
                return True
            else:
                logger.warning("lock_not_owned", key=self.key)
                return False
        except Exception as e:
            logger.error("lock_release_failed", key=self.key, error=str(e))
            return False
    
    async def renew(self) -> bool:
        """
        Renew lock expiration.
        
        Returns:
            True if renewed, False if lock expired
        """
        try:
            current_lock_id = await redis_client.get(self.key)
            
            if current_lock_id == self.lock_id:
                await redis_client.expire(self.key, self.timeout)
                logger.info("lock_renewed", key=self.key)
                return True
            else:
                logger.warning("lock_expired", key=self.key)
                self.acquired = False
                return False
        except Exception as e:
            logger.error("lock_renewal_failed", key=self.key, error=str(e))
            return False
    
    async def __aenter__(self):
        """Async context manager entry."""
        if await self.acquire():
            return self
        else:
            raise RuntimeError(f"Failed to acquire lock: {self.key}")
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.release()


class TaskLockManager:
    """Manages locks for task processing."""
    
    @staticmethod
    async def acquire_task_lock(task_id: str, timeout: int = 300) -> DistributedLock:
        """Acquire lock for task processing."""
        lock = DistributedLock(f"task:{task_id}", timeout=timeout)
        if await lock.acquire():
            return lock
        else:
            raise RuntimeError(f"Task {task_id} is already being processed")
    
    @staticmethod
    async def is_task_locked(task_id: str) -> bool:
        """Check if task is locked."""
        lock_key = f"lock:task:{task_id}"
        return await redis_client.exists(lock_key) > 0
    
    @staticmethod
    async def force_unlock_task(task_id: str):
        """Force unlock task (use with caution)."""
        lock_key = f"lock:task:{task_id}"
        await redis_client.delete(lock_key)
        logger.warning("task_lock_forced_released", task_id=task_id)
