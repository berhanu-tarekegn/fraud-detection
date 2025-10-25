"""In-memory token bucket rate limiter"""
import time
import threading
from typing import Dict


class TokenBucket:
    """Thread-safe token bucket for rate limiting"""
    
    def __init__(self, rate: float, capacity: int = None):
        """
        Args:
            rate: Tokens per second
            capacity: Maximum tokens (defaults to rate)
        """
        self.rate = rate
        self.capacity = capacity or int(rate)
        self.tokens = float(self.capacity)
        self.last_update = time.time()
        self.lock = threading.Lock()
    
    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            True if tokens were consumed, False if rate limited
        """
        with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            
            # Add tokens based on elapsed time
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.rate
            )
            self.last_update = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False


class RateLimiter:
    """Global rate limiter with per-key buckets"""
    
    def __init__(self):
        self.buckets: Dict[str, TokenBucket] = {}
        self.lock = threading.Lock()
    
    def get_bucket(self, key: str, rate: float) -> TokenBucket:
        """Get or create a token bucket for a key"""
        with self.lock:
            if key not in self.buckets:
                self.buckets[key] = TokenBucket(rate)
            return self.buckets[key]
    
    def check_rate_limit(self, key: str, rate: float) -> bool:
        """
        Check if request should be rate limited.
        
        Args:
            key: Unique key for the bucket
            rate: Requests per second
            
        Returns:
            True if allowed, False if rate limited
        """
        bucket = self.get_bucket(key, rate)
        return bucket.consume(1)


# Global rate limiter instance
rate_limiter = RateLimiter()

