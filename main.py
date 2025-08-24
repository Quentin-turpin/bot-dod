import asyncio
import discord
from discord.ext import commands
import logging
import os
from config import Config
from database import Database

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdminBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        self.config = Config()
        self.db = None
        
    async def setup_hook(self):
        """Called when the bot is starting up"""
        # Initialize database
        self.db = Database(self.config.database_url, self.config.database_key)
        await self.db.initialize()
        
        # Only create tables if using local database, not Supabase
        if self.config.database_url.startswith("postgresql://") and "supabase" not in self.config.database_url:
            await self.db.create_tables()
        
        # Load cogs
        await self.load_extension('commands.tickets')
        await self.load_extension('commands.users')
        await self.load_extension('commands.admin')
        await self.load_extension('events.on_ready')
        await self.load_extension('events.on_message')
        await self.load_extension('events.ticket_handler')
        
        # Sync slash commands
        try:
            synced = await self.tree.sync()
            logger.info(f"Synced {len(synced)} command(s)")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")

    async def close(self):
        """Called when the bot is shutting down"""
        if self.db:
            await self.db.close()
        await super().close()

async def main():
    bot = AdminBot()
    
    try:
        await bot.start(bot.config.discord_token)
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down...")
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())
