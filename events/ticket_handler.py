import discord
from discord.ext import commands, tasks
import asyncio
import logging
from typing import Optional, Dict, Any
from utils.embeds import EmbedBuilder
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class TicketHandler:

    def __init__(self, bot):
        self.bot = bot
        self.ticket_channel_id = bot.config.ticket_channel_id  # Use config instead of hardcoded value
        # self.auto_update_panel.start()  # Commented out - method doesn't exist
        self.panel_message = None
        # Start the ticket monitoring task
        self.monitor_tickets.start()

    async def create_ticket_thread(
            self, ticket_data: Dict[str, Any]) -> Optional[discord.Thread]:
        """Create a forum post for a ticket in the forum channel"""
        try:
            logger.info(
                f"Attempting to create forum post for ticket {ticket_data.get('ticket_number')}"
            )
            logger.info(f"Ticket data received: {ticket_data}")

            # Get the forum channel
            forum = self.bot.get_channel(self.ticket_channel_id)
            if not forum:
                logger.error(
                    f"Forum channel {self.ticket_channel_id} not found")
                return None

            # Check if it's actually a forum channel
            logger.info(f"Channel type detected: {type(forum)} - {forum.type}")
            if not isinstance(forum, discord.ForumChannel):
                logger.error(
                    f"Channel {self.ticket_channel_id} is not a forum channel (type: {type(forum)}, channel_type: {forum.type})"
                )
                logger.info("Available forum channels in guild:")
                for channel in forum.guild.channels:
                    if isinstance(channel, discord.ForumChannel):
                        logger.info(f"  - {channel.name} (ID: {channel.id})")
                return None

            logger.info(f"Found forum channel: {forum.name} (ID: {forum.id})")

            # Check bot permissions
            permissions = forum.permissions_for(forum.guild.me)
            logger.info(
                f"Bot permissions in forum: send_messages={permissions.send_messages}, create_public_threads={permissions.create_public_threads}"
            )

            if not permissions.send_messages:
                logger.error(
                    "Bot doesn't have permission to send messages in forum")
                return None

            if not permissions.create_public_threads:
                logger.error(
                    "Bot doesn't have permission to create posts in forum")
                return None

            # Create post name and content
            discord_pseudo = ticket_data.get('discord_pseudo',
                                             'Utilisateur_inconnu')
            ticket_number = ticket_data.get('ticket_number', 'UNKNOWN')
            post_name = f"🎫 {ticket_number} - {discord_pseudo}"

            logger.info(f"Creating forum post with name: {post_name}")

            # Create initial embed for the post
            embed = EmbedBuilder.create_ticket_info_embed(ticket_data)
            embed.title = f"🎫 Nouveau Ticket - {ticket_number}"
            embed.add_field(
                name="📋 Instructions",
                value=
                "• Les réponses du support seront visibles ici\n• Le créateur sera notifié par DM\n• Vous pouvez répondre via DM au bot",
                inline=False)

            initial_content = f"🎫 **Nouveau ticket créé**\n**Numéro:** {ticket_number}\n**Utilisateur:** {discord_pseudo}"

            # Create the forum post (thread)
            logger.info("Creating forum post...")
            thread = await forum.create_thread(
                name=post_name,
                content=initial_content,
                embed=embed,
                auto_archive_duration=10080,  # 7 days
                # You can add tags here if you have them configured in your forum
                # applied_tags=[tag] if tag else None
            )
            logger.info(
                f"Forum post created successfully: {thread.thread.name} (ID: {thread.thread.id})"
            )

            logger.info(
                f"Forum post creation completed for ticket {ticket_number}")
            return thread.thread

        except discord.Forbidden as e:
            logger.error(f"Permission error creating ticket thread: {e}")
            return None
        except discord.HTTPException as e:
            logger.error(f"HTTP error creating ticket thread: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error creating ticket thread: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None

    async def notify_ticket_creator(self,
                                    ticket_data: Dict[str, Any],
                                    thread: Optional[discord.Thread] = None):
        """Notify the ticket creator via DM"""
        try:
            logger.info(f"Starting DM notification for ticket {ticket_data.get('ticket_number')}")
            logger.info(f"Ticket data keys: {list(ticket_data.keys())}")

            # Get creator discord_id from ticket data or database
            creator_discord_id = ticket_data.get('creator_discord_id')
            
            # Initialize with None to avoid unbound variable issues
            if creator_discord_id is None:
                creator_discord_id = None

            # Try different field names that might contain the discord ID
            if not creator_discord_id:
                creator_discord_id = ticket_data.get('discord_id')

            if not creator_discord_id and ticket_data.get('user_id'):
                logger.info(f"Searching user by user_id: {ticket_data['user_id']}")
                # Get user data by user_id to find their discord_id
                if self.bot.db.use_rest_api:
                    # Use REST API
                    users = await self.bot.db._rest_request("GET", "users", params={"id": f"eq.{ticket_data['user_id']}"})
                    if users:
                        creator_discord_id = users[0].get('discord_id')
                        logger.info(f"Found discord_id via REST API: {creator_discord_id}")
                else:
                    # Use direct database query
                    user_query = "SELECT discord_id FROM users WHERE id = $1"
                    user_result = await self.bot.db.execute_query(
                        user_query, ticket_data['user_id'])
                    if user_result:
                        creator_discord_id = user_result[0]['discord_id']
                        logger.info(f"Found discord_id via SQL: {creator_discord_id}")

            if not creator_discord_id:
                logger.error(
                    f"No discord_id found for ticket {ticket_data['ticket_number']} - ticket_data: {ticket_data}"
                )
                return

            logger.info(f"Attempting to send DM to discord_id: {creator_discord_id}")

            # Try to get the user
            try:
                user = await self.bot.fetch_user(int(creator_discord_id))
                logger.info(
                    f"Found user {user.id} ({user.display_name}) for ticket {ticket_data['ticket_number']}"
                )
            except (discord.NotFound, discord.HTTPException, ValueError) as e:
                logger.error(
                    f"Could not find user with discord_id {creator_discord_id}: {e}"
                )
                return

            # Create DM embed
            embed = discord.Embed(
                title="🎫 Votre ticket a été créé !",
                description=
                f"**Numéro:** {ticket_data['ticket_number']}\n**Statut:** {ticket_data['status'].title()}",
                color=0x5865F2)
            embed.add_field(name="Raison",
                            value=ticket_data['reason'][:200],
                            inline=False)

            if thread:
                embed.add_field(
                    name="📌 Suivi du ticket",
                    value=
                    f"Vous pouvez suivre les réponses du support dans {thread.mention}\nVous pouvez aussi me répondre ici par DM !",
                    inline=False)

            embed.add_field(
                name="💬 Comment répondre",
                value=
                "Envoyez-moi vos messages ici en DM et je les transmettrai au support !",
                inline=False)

            embed.timestamp = datetime.utcnow()
            embed.set_footer(text="Support DoD-Archive")

            await user.send(embed=embed)
            logger.info(
                f"Successfully sent DM to user {user.id} for ticket {ticket_data['ticket_number']}"
            )

        except discord.Forbidden:
            logger.warning(
                f"Cannot send DM to user {creator_discord_id if 'creator_discord_id' in locals() else 'unknown'} - DMs disabled")
        except Exception as e:
            logger.error(f"Error notifying ticket creator: {e}")

    async def handle_dm_message(self, message: discord.Message):
        """Handle DM messages from users"""
        try:
            # Check if user has an open ticket
            tickets = await self.bot.db.get_user_open_tickets(
                str(message.author.id))
            if not tickets:
                embed = discord.Embed(
                    title="❌ Aucun ticket ouvert",
                    description=
                    "Vous n'avez pas de ticket ouvert. Créez un ticket d'abord !",
                    color=0xED4245)
                await message.reply(embed=embed)
                return

            # Use the first open ticket
            ticket = tickets[0]
            
            # Skip saving to database - just forward the message directly to the forum
            # This avoids duplication since the message will be visible in the forum thread
            message_sent_to_forum = False
            
            # Find the forum post for this ticket and send message directly
            forum = self.bot.get_channel(self.ticket_channel_id)
            if forum and isinstance(forum, discord.ForumChannel):
                # Get active threads (forum posts) in the forum
                ticket_thread = None
                for thread in forum.threads:
                    if ticket['ticket_number'] in thread.name:
                        ticket_thread = thread
                        break

                # If not found in active threads, search archived ones
                if not ticket_thread:
                    async for thread in forum.archived_threads(limit=100):
                        if ticket['ticket_number'] in thread.name:
                            ticket_thread = thread
                            break

                if ticket_thread:
                    # Send message directly to thread (no database storage)
                    embed = discord.Embed(title="💬 Message du créateur",
                                          description=message.content,
                                          color=0x5865F2)
                    embed.set_author(
                        name=message.author.display_name,
                        icon_url=message.author.display_avatar.url
                        if message.author.display_avatar else None)
                    embed.timestamp = datetime.utcnow()

                    await ticket_thread.send(embed=embed)
                    message_sent_to_forum = True
                    logger.info(f"Message forwarded to forum thread for ticket {ticket['ticket_number']}")
                else:
                    logger.warning(f"No forum thread found for ticket {ticket['ticket_number']}")

            # Confirm to user if message was sent
            if message_sent_to_forum:

                embed = discord.Embed(
                    title="✅ Message envoyé !",
                    description=
                    f"Votre message a été transmis au support dans le forum pour le ticket **{ticket['ticket_number']}**",
                    color=0x57F287)
                await message.reply(embed=embed)
            else:
                embed = discord.Embed(
                    title="❌ Thread non trouvé",
                    description=
                    f"Impossible de trouver le thread du forum pour le ticket **{ticket['ticket_number']}**. Le thread sera créé automatiquement bientôt.",
                    color=0xFEE75C)
                await message.reply(embed=embed)

        except Exception as e:
            logger.error(f"Error handling DM message: {e}")

    @tasks.loop(seconds=15)
    async def auto_update_panel(self):
        """Auto-update the ticket panel every 15 seconds"""
        try:
            if not self.bot.is_ready():
                return

            channel = self.bot.get_channel(self.ticket_channel_id)
            if not channel:
                return

            # Skip panel updates for forum channels (they don't support panel messages)
            if isinstance(channel, discord.ForumChannel):
                return

            # Get open tickets
            tickets = await self.bot.db.get_open_tickets()

            if not tickets:
                # No tickets - don't update if no panel exists
                return

            # Create updated embed
            embed = EmbedBuilder.create_ticket_list_embed(tickets)
            embed.title = "📋 Panel Tickets - Mise à jour auto"
            embed.set_footer(
                text=
                f"Dernière MAJ: {datetime.now().strftime('%H:%M:%S')} • Auto-refresh 15s"
            )

            # Check if it's a forum channel - forums don't support panel messages
            if isinstance(channel, discord.ForumChannel):
                logger.info(
                    "Forum channel detected - skipping panel message creation")
                return

            # Update or create panel message for text channels only
            if self.panel_message:
                try:
                    await self.panel_message.edit(embed=embed)
                except discord.NotFound:
                    # Message was deleted, create new one
                    self.panel_message = await channel.send(embed=embed)
            else:
                # Create new panel message
                try:
                    # Look for existing panel in recent messages
                    async for message in channel.history(limit=20):
                        if message.author == self.bot.user and "Panel Tickets" in (
                                message.embeds[0].title
                                if message.embeds else ""):
                            self.panel_message = message
                            await message.edit(embed=embed)
                            return

                    # No existing panel found, create new one
                    self.panel_message = await channel.send(embed=embed)
                except Exception as e:
                    logger.error(f"Error creating panel message: {e}")

        except Exception as e:
            logger.error(f"Error in auto_update_panel: {e}")

    @auto_update_panel.before_loop
    async def before_auto_update(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=2)
    async def monitor_tickets(self):
        """Monitor support_tickets table and create threads for tickets without threads"""
        try:
            if not self.bot.is_ready():
                return
                
            logger.info("Checking for tickets without forum threads...")
            
            # Get forum channel
            forum = self.bot.get_channel(self.ticket_channel_id)
            if not forum or not isinstance(forum, discord.ForumChannel):
                logger.warning("Forum channel not found or invalid")
                return
            
            # Get all open tickets
            open_tickets = await self.bot.db.get_open_tickets()
            if not open_tickets:
                return
            
            # Get existing thread names to check what tickets already have threads
            existing_threads = set()
            # Check active threads
            for thread in forum.threads:
                existing_threads.add(thread.name)
            
            # Check archived threads (limited search)
            async for thread in forum.archived_threads(limit=50):
                existing_threads.add(thread.name)
            
            # Find tickets without threads
            tickets_without_threads = []
            for ticket in open_tickets:
                ticket_number = ticket['ticket_number']
                has_thread = any(ticket_number in thread_name for thread_name in existing_threads)
                
                if not has_thread:
                    tickets_without_threads.append(ticket)
            
            # Create threads for tickets without them
            for ticket in tickets_without_threads:
                logger.info(f"Creating thread for ticket {ticket['ticket_number']} (no thread found)")
                thread = await self.create_ticket_thread(ticket)
                if thread:
                    logger.info(f"Successfully created thread for orphaned ticket {ticket['ticket_number']}")
                    # Small delay to avoid rate limits
                    await asyncio.sleep(1)
                else:
                    logger.error(f"Failed to create thread for orphaned ticket {ticket['ticket_number']}")
            
            if tickets_without_threads:
                logger.info(f"Processed {len(tickets_without_threads)} tickets without threads")
            
        except Exception as e:
            logger.error(f"Error in ticket monitoring: {e}")

    @monitor_tickets.before_loop
    async def before_monitor_tickets(self):
        await self.bot.wait_until_ready()

    async def check_channel_permissions(self):
        """Check if bot has necessary permissions in forum channel"""
        try:
            forum = self.bot.get_channel(self.ticket_channel_id)
            if not forum:
                logger.error(
                    f"Forum channel {self.ticket_channel_id} not found")
                return False

            if not isinstance(forum, discord.ForumChannel):
                logger.error(
                    f"Channel {self.ticket_channel_id} is not a forum channel")
                return False

            permissions = forum.permissions_for(forum.guild.me)
            required_perms = {
                'send_messages': permissions.send_messages,
                'create_public_threads': permissions.create_public_threads,
                'read_messages': permissions.read_messages,
                'embed_links': permissions.embed_links,
                'send_messages_in_threads':
                permissions.send_messages_in_threads
            }

            logger.info(f"Bot permissions in forum channel: {required_perms}")

            missing_perms = [
                perm for perm, has_perm in required_perms.items()
                if not has_perm
            ]
            if missing_perms:
                logger.error(f"Bot is missing permissions: {missing_perms}")
                return False

            return True

        except Exception as e:
            logger.error(f"Error checking forum permissions: {e}")
            return False

    def cog_unload(self):
        self.auto_update_panel.cancel()
        self.monitor_tickets.cancel()


async def setup(bot):
    bot.ticket_handler = TicketHandler(bot)