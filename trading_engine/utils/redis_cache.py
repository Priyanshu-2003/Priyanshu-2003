import redis
import json
import logging
from typing import Any, Dict, Optional

log = logging.getLogger(__name__)

class RedisCache:
    """
    A Redis client for caching, real-time data messaging, and state management.

    This class provides a simple interface to a Redis server for storing,
    retrieving, and publishing data. It handles JSON serialization
    for complex data types like dictionaries and lists.
    """

    def __init__(self, host: str = 'localhost', port: int = 6379, db: int = 0):
        """
        Initializes the Redis connection pool and client.

        Args:
            host: The Redis server host.
            port: The Redis server port.
            db: The Redis database number.
        """
        try:
            # Use a connection pool for efficient connection management
            self.pool = redis.ConnectionPool(
                host=host,
                port=port,
                db=db,
                decode_responses=True  # Decode all responses from bytes to UTF-8
            )
            self.client = redis.Redis(connection_pool=self.pool)
            # Ping the server to ensure the connection is alive
            self.client.ping()
            log.info(f"Successfully connected to Redis at {host}:{port}, db {db}")
        except redis.exceptions.ConnectionError as e:
            log.error(f"Could not connect to Redis: {e}", exc_info=True)
            raise

    def set(self, key: str, value: Any, expiry_seconds: Optional[int] = None):
        """
        Sets a value in Redis, with optional expiry.
        Serializes Python objects to JSON strings.
        """
        try:
            value_str = json.dumps(value) if isinstance(value, (dict, list, tuple)) else str(value)
            self.client.set(key, value_str, ex=expiry_seconds)
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to SET key '{key}': {e}", exc_info=True)

    def get(self, key: str) -> Any:
        """
        Gets a value from Redis.
        Deserializes JSON strings back into Python objects if possible.
        """
        try:
            value_str = self.client.get(key)
            if value_str is None:
                return None
            try:
                return json.loads(value_str)
            except json.JSONDecodeError:
                return value_str  # Return as plain string if not JSON
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to GET key '{key}': {e}", exc_info=True)
            return None

    def hset(self, hash_key: str, field: str, value: Any):
        """Sets a field in a Redis hash."""
        try:
            value_str = json.dumps(value) if isinstance(value, (dict, list, tuple)) else str(value)
            self.client.hset(hash_key, field, value_str)
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to HSET field '{field}' in hash '{hash_key}': {e}", exc_info=True)

    def hget(self, hash_key: str, field: str) -> Any:
        """Gets a field from a Redis hash."""
        try:
            value_str = self.client.hget(hash_key, field)
            if value_str is None:
                return None
            try:
                return json.loads(value_str)
            except json.JSONDecodeError:
                return value_str
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to HGET field '{field}' from hash '{hash_key}': {e}", exc_info=True)
            return None

    def hgetall(self, hash_key: str) -> Dict[str, Any]:
        """Gets all fields and values from a Redis hash."""
        try:
            raw_dict = self.client.hgetall(hash_key)
            parsed_dict = {}
            for k, v in raw_dict.items():
                try:
                    parsed_dict[k] = json.loads(v)
                except json.JSONDecodeError:
                    parsed_dict[k] = v
            return parsed_dict
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to HGETALL from hash '{hash_key}': {e}", exc_info=True)
            return {}

    def publish(self, channel: str, message: Any):
        """Publishes a message to a Redis channel."""
        try:
            message_str = json.dumps(message) if isinstance(message, (dict, list, tuple)) else str(message)
            self.client.publish(channel, message_str)
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to PUBLISH to channel '{channel}': {e}", exc_info=True)

    def delete(self, *keys: str):
        """Deletes one or more keys from Redis."""
        if not keys:
            return
        try:
            self.client.delete(*keys)
        except redis.exceptions.RedisError as e:
            log.error(f"Failed to DELETE keys '{keys}': {e}", exc_info=True)

    def close_connection(self):
        """Closes the connection pool."""
        self.pool.disconnect()
        log.info("Redis connection pool disconnected.")
