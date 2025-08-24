import os
import logging

logger = logging.getLogger(__name__)
from typing import Optional

class Config:
    """Configuration class for the Discord bot"""
    
    def __init__(self):
        # Discord Configuration
        self.discord_token: str = os.getenv("DISCORD_TOKEN", "")
        if not self.discord_token:
            raise ValueError("DISCORD_TOKEN environment variable is required")
        
        # Database Configuration - Use Replit's built-in PostgreSQL
        # Check if we have Replit's built-in database URL
        self.database_url = os.getenv("DATABASE_URL", "")
        
        # Log the database configuration
        if self.database_url:
            logger.info(f"Using database URL: {self.database_url[:20]}...")
        else:
            # If no DATABASE_URL is available, this will cause an error
            logger.error("DATABASE_URL environment variable is not set")
            raise ValueError("DATABASE_URL environment variable is required")
        
        self.database_key: str = os.getenv("SUPABASE_SERVICE_KEY", "")
        
        # For Supabase URLs, we need the service key
        if ".supabase.co" in self.database_url and not self.database_key:
            logger.warning("SUPABASE_SERVICE_KEY not provided, will try without key")
        
        # Webhook URLs
        self.webhook_support: str = os.getenv(
            "WEBHOOK_SUPPORT", 
            "https://discord.com/api/webhooks/1393147982446071868/8JRefhX8whMp5cxsyyivJ3H2HNiJcNxCGtNwTVJpaU6TKdGzYXNUuvB6Ot9YTjoi2eBw"
        )
        self.webhook_user: str = os.getenv(
            "WEBHOOK_USER",
            "https://discord.com/api/webhooks/1405461540705931285/s4SizcIO_cMl0kJGMmJbCVTZvzQK72BbQKtJnAAj5EBJKPYdgF8lM_OcIG4eQykXo3Wu"
        )
        
        # Discord Channel IDs (Forum channel for tickets)
        self.ticket_channel_id: int = int(os.getenv("TICKET_CHANNEL_ID", "1392626696468959423"))
        logger.info(f"Using ticket channel ID: {self.ticket_channel_id}")
        
        # Support Team Members to ping
        self.support_members = ["<@556455932956246028>", "<@968947684155228210>"]
        
        # Discord Colors
        self.colors = {
            'primary': 0x5865F2,    # Discord blurple
            'success': 0x57F287,    # Discord green
            'warning': 0xFEE75C,    # Discord yellow
            'danger': 0xED4245,     # Discord red
            'background': 0x2F3136,  # Discord dark
        }
