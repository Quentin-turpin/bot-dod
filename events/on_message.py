import discord
from discord.ext import commands
from utils.helpers import send_webhook_notification
from utils.embeds import EmbedBuilder
import logging

logger = logging.getLogger(__name__)

class OnMessage(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.Cog.listener()
    async def on_message(self, message):
        """Handle incoming messages for ticket system"""
        # Ignore bot messages
        if message.author.bot:
            return
        
        # Handle DMs to the bot
        if isinstance(message.channel, discord.DMChannel):
            await self._handle_dm_message(message)
            return
            
        # Handle messages in forum threads (for support responses)
        if isinstance(message.channel, discord.Thread) and message.channel.parent:
            # Check if this is a forum thread in the ticket channel
            if hasattr(self.bot, 'config') and message.channel.parent.id == self.bot.config.ticket_channel_id:
                await self._handle_forum_thread_message(message)
            return
        
    async def _handle_dm_message(self, message):
        """Handle DM messages to the bot"""
        try:
            # Handle DM through ticket handler if available
            if hasattr(self.bot, 'ticket_handler'):
                await self.bot.ticket_handler.handle_dm_message(message)
            else:
                # Fallback to basic response
                embed = discord.Embed(
                    title="💬 Message reçu",
                    description="Votre message a été reçu. Si vous avez un ticket ouvert, il sera transmis à notre équipe support.",
                    color=0x57F287
                )
                
                embed.add_field(
                    name="📝 Votre message",
                    value=message.content[:500] + "..." if len(message.content) > 500 else message.content,
                    inline=False
                )
                
                embed.add_field(
                    name="ℹ️ Information",
                    value=(
                        "Si vous n'avez pas encore de ticket, veuillez en créer un sur notre serveur Discord.\n"
                        "Notre équipe vous répondra dans les plus brefs délais."
                    ),
                    inline=False
                )
                
                embed.set_footer(text="Équipe Support • Réponse sous 24h")
                
                await message.author.send(embed=embed)
                
                # Send notification to support team via webhook
                support_embed = discord.Embed(
                    title="💬 Nouveau message DM",
                    description=f"Message reçu de {message.author.display_name} ({message.author.id})",
                    color=0x5865F2
                )
                
                support_embed.add_field(
                    name="Message",
                    value=message.content[:500] + "..." if len(message.content) > 500 else message.content,
                    inline=False
                )
                
                support_embed.add_field(
                    name="Utilisateur",
                    value=f"{message.author.mention} ({message.author.display_name})",
                    inline=True
                )
                
                await send_webhook_notification(
                    self.bot.config.webhook_support,
                    support_embed,
                    f"{' '.join(self.bot.config.support_members)} Nouveau message DM"
                )
                
                logger.info(f"Processed DM from {message.author.display_name} ({message.author.id})")
            
        except Exception as e:
            logger.error(f"Error processing DM: {e}")
            
            # Send error response to user
            try:
                error_embed = EmbedBuilder.create_error_embed(
                    "Erreur temporaire",
                    "Une erreur temporaire s'est produite. Veuillez réessayer plus tard ou contacter directement notre équipe support."
                )
                await message.author.send(embed=error_embed)
            except:
                pass  # If we can't send error message, just log it
    
    async def _handle_forum_thread_message(self, message):
        """Handle messages in forum threads - forward to ticket creator"""
        try:
            # Extract ticket number from thread name (format: 🎫 T20250824-XXX - Username)
            thread_name = message.channel.name
            logger.info(f"Processing forum thread message in: {thread_name}")
            
            # Look for ticket number pattern in thread name
            import re
            ticket_pattern = r'T\d{8}-[A-Z0-9]+'
            match = re.search(ticket_pattern, thread_name)
            
            if not match:
                logger.warning(f"No ticket number found in thread name: {thread_name}")
                return
                
            ticket_number = match.group()
            logger.info(f"Found ticket number: {ticket_number}")
            
            # Get ticket info from database to find the creator
            ticket_info = await self.bot.db.get_ticket_by_number(ticket_number)
            if not ticket_info:
                logger.error(f"Ticket {ticket_number} not found in database")
                return
            
            # Get discord_id from ticket info (already included in get_ticket_by_number)
            discord_id = ticket_info.get('creator_discord_id')
            if not discord_id:
                logger.error(f"No creator discord_id found for ticket {ticket_number}")
                return
            logger.info(f"Sending support response to user {discord_id} for ticket {ticket_number}")
            
            # Get the user object to send DM
            try:
                user = self.bot.get_user(int(discord_id))
                if not user:
                    user = await self.bot.fetch_user(int(discord_id))
                    
                if user:
                    # Create embed for the response
                    embed = discord.Embed(
                        title=f"💬 Réponse du support - {ticket_number}",
                        description=message.content,
                        color=0x57F287
                    )
                    embed.set_author(
                        name=f"Support - {message.author.display_name}",
                        icon_url=message.author.display_avatar.url if message.author.display_avatar else None
                    )
                    embed.set_footer(text=f"Ticket: {ticket_number} • Vous pouvez répondre en MP à ce bot")
                    embed.timestamp = message.created_at
                    
                    await user.send(embed=embed)
                    logger.info(f"Support response sent to {user.display_name} ({discord_id}) for ticket {ticket_number}")
                    
                    # Add reaction to original message to confirm it was sent
                    try:
                        await message.add_reaction("✅")
                    except:
                        pass
                        
                else:
                    logger.error(f"Could not find Discord user with ID {discord_id}")
                    # Add error reaction
                    try:
                        await message.add_reaction("❌")
                    except:
                        pass
                    
            except Exception as user_error:
                logger.error(f"Error sending DM to user {discord_id}: {user_error}")
                try:
                    await message.add_reaction("❌")
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error handling forum thread message: {e}")

async def setup(bot):
    await bot.add_cog(OnMessage(bot))
