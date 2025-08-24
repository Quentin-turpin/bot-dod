import discord
from discord.ext import commands
import logging

logger = logging.getLogger(__name__)

class OnReady(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        """Called when the bot is ready"""
        logger.info(f'{self.bot.user} has logged in!')
        logger.info(f"Bot is in {len(self.bot.guilds)} guilds")

        # Check ticket channel permissions
        if hasattr(self.bot, 'ticket_handler'):
            perms_ok = await self.bot.ticket_handler.check_channel_permissions()
            if not perms_ok:
                logger.warning("Bot may not have sufficient permissions in ticket channel")

        # Set bot activity
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="les tickets | /panel-tickets"
        )
        await self.bot.change_presence(activity=activity, status=discord.Status.online)

        logger.info("Bot is ready and online!")

async def setup(bot):
    await bot.add_cog(OnReady(bot))