import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.asyncio import AsyncioIntegration
import logging
import os

logger = logging.getLogger(__name__)

def initialize_sentry():
    """Initialize Sentry error monitoring with comprehensive configuration"""
    
    sentry_dsn = os.getenv("SENTRY_DSN")
    if not sentry_dsn:
        logger.warning("SENTRY_DSN not found - error monitoring disabled")
        return False
    
    try:
        # Configure logging integration
        sentry_logging = LoggingIntegration(
            level=logging.INFO,        # Capture info and above as breadcrumbs
            event_level=logging.ERROR  # Send errors as events
        )
        
        # Initialize Sentry with comprehensive configuration
        sentry_sdk.init(
            dsn=sentry_dsn,
            integrations=[
                sentry_logging,
                AsyncioIntegration()
            ],
            traces_sample_rate=0.1,  # 10% performance monitoring
            send_default_pii=False,  # Privacy protection
            environment=os.getenv("ENVIRONMENT", "production"),
            release=f"discord-bot@{os.getenv('REPL_ID', 'unknown')}",
            
            # Error filtering
            ignore_errors=[
                # Discord-specific errors to ignore
                "discord.errors.NotFound",
                "discord.errors.Forbidden", 
                "ConnectionResetError",
                "asyncio.TimeoutError",
                # Network errors that are expected
                "aiohttp.client_exceptions.ClientConnectorError",
                "aiohttp.client_exceptions.ServerTimeoutError"
            ],
            
            # Performance monitoring  
            profiles_sample_rate=0.1,
            
            # Custom before_send filter
            before_send=filter_sentry_events
        )
        
        # Set user context and tags
        sentry_sdk.set_context("bot_info", {
            "bot_id": os.getenv("DISCORD_BOT_ID", "unknown"),
            "environment": os.getenv("ENVIRONMENT", "production"),
            "version": "2025.1"
        })
        
        sentry_sdk.set_tag("component", "discord-bot")
        sentry_sdk.set_tag("service", "cartel-bot") 
        sentry_sdk.set_tag("platform", "replit")
        
        logger.info("Sentry error monitoring initialized successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize Sentry: {e}")
        return False

def filter_sentry_events(event, hint):
    """Filter Sentry events to reduce noise and focus on actionable errors"""
    
    # Don't send rate limit errors - these are expected
    if "rate" in str(event.get("message", "")).lower():
        return None
    
    # Don't send Discord permission errors - these are user configuration issues
    if "permission" in str(event.get("message", "")).lower():
        return None
    
    # Don't send temporary network errors
    if "timeout" in str(event.get("message", "")).lower():
        return None
    
    # Add custom fingerprinting for better grouping
    if event.get("exception"):
        exc_info = event["exception"]["values"][0]
        if exc_info.get("type") == "NameError":
            event["fingerprint"] = ["name-error", exc_info.get("value", "")]
        elif exc_info.get("type") == "AttributeError":
            event["fingerprint"] = ["attribute-error", exc_info.get("value", "")]
    
    return event

def capture_bot_error(error, context=None):
    """Capture bot-specific errors with additional context"""
    try:
        with sentry_sdk.push_scope() as scope:
            if context:
                scope.set_context("error_context", context)
            
            # Add bot-specific tags
            scope.tag("error_type", "bot_error")
            scope.tag("component", context.get("component", "unknown") if context else "unknown")
            
            sentry_sdk.capture_exception(error)
            
    except Exception as e:
        logger.error(f"Failed to capture error in Sentry: {e}")

def capture_custom_event(message, level="info", extra_data=None):
    """Capture custom events for monitoring bot behavior"""
    try:
        with sentry_sdk.push_scope() as scope:
            if extra_data:
                scope.set_context("custom_data", extra_data)
            
            scope.set_tag("event_type", "custom")
            scope.level = level
            
            sentry_sdk.capture_message(message)
            
    except Exception as e:
        logger.error(f"Failed to capture custom event in Sentry: {e}")

def monitor_performance(operation_name):
    """Context manager for monitoring operation performance"""
    return sentry_sdk.start_transaction(op="bot_operation", name=operation_name)

# Bot-specific error monitoring decorators
def monitor_command(func):
    """Decorator to monitor Discord command performance and errors"""
    async def wrapper(*args, **kwargs):
        with monitor_performance(f"command_{func.__name__}"):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                capture_bot_error(e, {
                    "component": "discord_command",
                    "command": func.__name__,
                    "args_count": len(args),
                    "kwargs_keys": list(kwargs.keys())
                })
                raise
    return wrapper

def monitor_task(func):
    """Decorator to monitor background task performance and errors"""
    async def wrapper(*args, **kwargs):
        with monitor_performance(f"task_{func.__name__}"):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                capture_bot_error(e, {
                    "component": "background_task",
                    "task": func.__name__
                })
                # Don't re-raise for background tasks to prevent crashes
                logger.error(f"Background task {func.__name__} failed: {e}")
    return wrapper