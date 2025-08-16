"""
Centralized Sentry configuration for all CARTEL Discord bot workflows
"""

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.asyncio import AsyncioIntegration
import os
import logging

def init_sentry(workflow_name: str = "Unknown"):
    """
    Initialize Sentry for error tracking and performance monitoring
    
    Args:
        workflow_name: Name of the workflow (e.g., "Main Discord Bot", "Price Refresh")
    """
    sentry_dsn = os.environ.get('SENTRY_DSN')
    
    if not sentry_dsn:
        print(f"⚠️ SENTRY_DSN not found - Sentry monitoring disabled for {workflow_name}")
        return False
    
    try:
        # Configure logging integration
        logging_integration = LoggingIntegration(
            level=logging.INFO,        # Capture info and above as breadcrumbs
            event_level=logging.ERROR  # Send errors and above as events
        )
        
        # Configure asyncio integration for Discord.py
        asyncio_integration = AsyncioIntegration()
        
        sentry_sdk.init(
            dsn=sentry_dsn,
            integrations=[
                logging_integration,
                asyncio_integration,
            ],
            
            # Performance Monitoring
            traces_sample_rate=0.1,  # 10% of transactions for performance monitoring
            
            # Release tracking
            release=f"cartel-bot@1.0.0",
            
            # Environment
            environment="production",
            
            # Tags for workflow identification
            before_send=lambda event, hint: add_workflow_context(event, workflow_name),
            
            # Error filtering
            ignore_errors=[
                # Discord.py common errors that aren't critical
                "discord.errors.NotFound",
                "discord.errors.Forbidden", 
                "aiohttp.client_exceptions.ClientTimeout",
                # Rate limiting errors (expected)
                "429",
                "Too Many Requests"
            ],
            
            # Sample rate for error events
            sample_rate=1.0,  # Capture 100% of errors
        )
        
        # Set workflow-specific tags
        sentry_sdk.set_tag("workflow", workflow_name)
        sentry_sdk.set_tag("project", "cartel-discord-bot")
        
        print(f"✅ Sentry monitoring initialized for {workflow_name}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to initialize Sentry for {workflow_name}: {e}")
        return False

def add_workflow_context(event, workflow_name):
    """Add workflow-specific context to Sentry events"""
    event.setdefault('tags', {})
    event['tags']['workflow'] = workflow_name
    event['tags']['component'] = 'discord-bot'
    
    # Add user context (Discord server info)
    event.setdefault('contexts', {})
    event['contexts']['workflow'] = {
        'name': workflow_name,
        'type': 'discord_bot_workflow'
    }
    
    return event

def capture_workflow_exception(exception, workflow_name: str | None = None, extra_context: dict | None = None):
    """
    Capture an exception with workflow-specific context
    
    Args:
        exception: The exception to capture
        workflow_name: Name of the workflow where the error occurred
        extra_context: Additional context to include
    """
    with sentry_sdk.push_scope() as scope:
        if workflow_name:
            scope.set_tag("workflow", workflow_name)
        
        if extra_context:
            for key, value in extra_context.items():
                scope.set_extra(key, value)
        
        sentry_sdk.capture_exception(exception)

def capture_workflow_message(message: str, level: str = "info", workflow_name: str | None = None):
    """
    Capture a message with workflow context
    
    Args:
        message: The message to capture
        level: Severity level (debug, info, warning, error, fatal)
        workflow_name: Name of the workflow
    """
    with sentry_sdk.push_scope() as scope:
        if workflow_name:
            scope.set_tag("workflow", workflow_name)
        
        sentry_sdk.capture_message(message, level=level if level in ["debug", "info", "warning", "error", "fatal"] else "info")

def set_workflow_user_context(user_id: str | None = None, username: str | None = None, guild_id: str | None = None):
    """Set user context for Discord-related operations"""
    sentry_sdk.set_user({
        "id": user_id,
        "username": username,
        "guild_id": guild_id
    })

def add_breadcrumb(message: str, category: str = "workflow", level: str = "info", data: dict | None = None):
    """Add a breadcrumb for debugging context"""
    sentry_sdk.add_breadcrumb(
        message=message,
        category=category,
        level=level,
        data=data or {}
    )

# Workflow-specific Sentry configurations
WORKFLOW_CONFIGS = {
    "Main Discord Bot": {
        "sample_rate": 1.0,  # Capture all errors for main bot
        "traces_sample_rate": 0.2  # Higher performance monitoring
    },
    "Price Refresh Workflow": {
        "sample_rate": 0.8,  # Capture most errors
        "traces_sample_rate": 0.1
    },
    "Server Name Rotator": {
        "sample_rate": 0.8,
        "traces_sample_rate": 0.1
    },
    "Server Background Rotator": {
        "sample_rate": 0.6,
        "traces_sample_rate": 0.05
    },
    "Server Description Rotator": {
        "sample_rate": 0.6,
        "traces_sample_rate": 0.05
    },
    "City Monitor System": {
        "sample_rate": 0.7,
        "traces_sample_rate": 0.1
    },
    "Star Citizen Update Tracker": {
        "sample_rate": 0.7,
        "traces_sample_rate": 0.1
    },
    "12 Hour Verification Announcements": {
        "sample_rate": 0.5,
        "traces_sample_rate": 0.05
    },
    "Isolated Lootbox Bot": {
        "sample_rate": 0.6,
        "traces_sample_rate": 0.05
    }
}