import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
from utils.embeds import EmbedBuilder
from utils.helpers import send_webhook_notification, create_ticket_thread, validate_priority
import logging

logger = logging.getLogger(__name__)

class TicketCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="tickets-ouverts", description="Affiche tous les tickets ouverts")
    async def tickets_ouverts(self, interaction: discord.Interaction):
        """List all open tickets"""
        await interaction.response.defer()
        
        try:
            tickets = await self.bot.db.get_open_tickets()
            embed = EmbedBuilder.create_ticket_list_embed(tickets)
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in tickets-ouverts command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la récupération des tickets."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="ticket-info", description="Affiche les informations d'un ticket")
    @app_commands.describe(ticket_number="Numéro du ticket")
    async def ticket_info(self, interaction: discord.Interaction, ticket_number: str):
        """Get information about a specific ticket"""
        await interaction.response.defer()
        
        try:
            ticket = await self.bot.db.get_ticket_by_number(ticket_number)
            
            if not ticket:
                embed = EmbedBuilder.create_error_embed(
                    "Ticket non trouvé",
                    f"Le ticket `{ticket_number}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            embed = EmbedBuilder.create_ticket_info_embed(ticket)
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in ticket-info command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la récupération du ticket."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="ticket-assigner", description="Assigne un ticket à un utilisateur")
    @app_commands.describe(
        ticket_number="Numéro du ticket",
        user="Nom d'utilisateur à assigner"
    )
    async def ticket_assigner(self, interaction: discord.Interaction, ticket_number: str, user: str):
        """Assign a ticket to a user"""
        await interaction.response.defer()
        
        try:
            # Check if ticket exists
            ticket = await self.bot.db.get_ticket_by_number(ticket_number)
            if not ticket:
                embed = EmbedBuilder.create_error_embed(
                    "Ticket non trouvé",
                    f"Le ticket `{ticket_number}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check if user exists
            user_info = await self.bot.db.get_user_by_username(user)
            if not user_info:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur non trouvé",
                    f"L'utilisateur `{user}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Assign the ticket
            success = await self.bot.db.assign_ticket(ticket_number, user)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Ticket assigné",
                    f"Le ticket `{ticket_number}` a été assigné à **{user}**."
                )
                await interaction.followup.send(embed=embed)
                
                # Send webhook notification
                notification_embed = discord.Embed(
                    title="🎫 Ticket Assigné",
                    description=f"**Ticket:** {ticket_number}\n**Assigné à:** {user}",
                    color=0x57F287
                )
                notification_embed.add_field(
                    name="Utilisateur",
                    value=ticket['discord_pseudo'],
                    inline=True
                )
                notification_embed.add_field(
                    name="Raison",
                    value=ticket['reason'][:100] + "..." if len(ticket['reason']) > 100 else ticket['reason'],
                    inline=False
                )
                
                await send_webhook_notification(
                    self.bot.config.webhook_support,
                    notification_embed,
                    f"{' '.join(self.bot.config.support_members)} Ticket assigné"
                )
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur d'assignation",
                    "Une erreur est survenue lors de l'assignation du ticket."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in ticket-assigner command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'assignation du ticket."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="ticket-fermer", description="Ferme un ticket")
    @app_commands.describe(
        ticket_number="Numéro du ticket",
        raison="Raison de la fermeture (optionnel)"
    )
    async def ticket_fermer(self, interaction: discord.Interaction, ticket_number: str, raison: Optional[str] = None):
        """Close a ticket"""
        await interaction.response.defer()
        
        try:
            # Check if ticket exists
            ticket = await self.bot.db.get_ticket_by_number(ticket_number)
            if not ticket:
                embed = EmbedBuilder.create_error_embed(
                    "Ticket non trouvé",
                    f"Le ticket `{ticket_number}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check if ticket is already closed
            if ticket['status'] == 'closed':
                embed = EmbedBuilder.create_warning_embed(
                    "Ticket déjà fermé",
                    f"Le ticket `{ticket_number}` est déjà fermé."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Close the ticket
            success = await self.bot.db.close_ticket(ticket_number, interaction.user.display_name, raison)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Ticket fermé",
                    f"Le ticket `{ticket_number}` a été fermé avec succès."
                )
                if raison:
                    embed.add_field(name="Raison", value=raison, inline=False)
                await interaction.followup.send(embed=embed)
                
                # Send webhook notification
                notification_embed = discord.Embed(
                    title="🔒 Ticket Fermé",
                    description=f"**Ticket:** {ticket_number}\n**Fermé par:** {interaction.user.display_name}",
                    color=0xED4245
                )
                if raison:
                    notification_embed.add_field(name="Raison", value=raison, inline=False)
                
                await send_webhook_notification(
                    self.bot.config.webhook_support,
                    notification_embed
                )
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de fermeture",
                    "Une erreur est survenue lors de la fermeture du ticket."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in ticket-fermer command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la fermeture du ticket."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="ticket-priorite", description="Change la priorité d'un ticket")
    @app_commands.describe(
        ticket_number="Numéro du ticket",
        priorite="Nouvelle priorité (low, normal, high, urgent)"
    )
    @app_commands.choices(priorite=[
        app_commands.Choice(name="Faible", value="low"),
        app_commands.Choice(name="Normal", value="normal"),
        app_commands.Choice(name="Élevée", value="high"),
        app_commands.Choice(name="Urgente", value="urgent")
    ])
    async def ticket_priorite(self, interaction: discord.Interaction, ticket_number: str, priorite: str):
        """Change ticket priority"""
        await interaction.response.defer()
        
        try:
            # Check if ticket exists
            ticket = await self.bot.db.get_ticket_by_number(ticket_number)
            if not ticket:
                embed = EmbedBuilder.create_error_embed(
                    "Ticket non trouvé",
                    f"Le ticket `{ticket_number}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Update priority
            success = await self.bot.db.update_ticket_priority(ticket_number, priorite)
            
            if success:
                priority_names = {
                    'low': 'Faible',
                    'normal': 'Normal',
                    'high': 'Élevée',
                    'urgent': 'Urgente'
                }
                
                embed = EmbedBuilder.create_success_embed(
                    "Priorité mise à jour",
                    f"La priorité du ticket `{ticket_number}` a été changée à **{priority_names[priorite]}**."
                )
                await interaction.followup.send(embed=embed)
                
                # Send webhook notification
                notification_embed = discord.Embed(
                    title="⚡ Priorité Modifiée",
                    description=f"**Ticket:** {ticket_number}\n**Nouvelle priorité:** {priority_names[priorite]}",
                    color=0xFEE75C
                )
                
                await send_webhook_notification(
                    self.bot.config.webhook_support,
                    notification_embed
                )
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de mise à jour",
                    "Une erreur est survenue lors de la mise à jour de la priorité."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in ticket-priorite command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la mise à jour de la priorité."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="panel-tickets", description="Affiche le panel interactif de gestion des tickets")
    async def panel_tickets(self, interaction: discord.Interaction):
        """Display interactive ticket management panel"""
        await interaction.response.defer()
        
        try:
            from views.ticket_panel import TicketPanel
            
            tickets = await self.bot.db.get_open_tickets()
            embed = EmbedBuilder.create_ticket_list_embed(tickets)
            
            view = TicketPanel(self.bot)
            await interaction.followup.send(embed=embed, view=view)
            
        except Exception as e:
            logger.error(f"Error in panel-tickets command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'affichage du panel."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="debug-forums", description="Liste les canaux forum disponibles")
    async def debug_forums(self, interaction: discord.Interaction):
        """List available forum channels for debugging"""
        await interaction.response.defer()
        
        try:
            forum_channels = []
            for channel in interaction.guild.channels:
                if isinstance(channel, discord.ForumChannel):
                    forum_channels.append(f"**{channel.name}** - ID: `{channel.id}`")
            
            if forum_channels:
                embed = EmbedBuilder.create_success_embed(
                    "🔍 Canaux Forum Disponibles",
                    "\n".join(forum_channels)
                )
            else:
                embed = EmbedBuilder.create_warning_embed(
                    "⚠️ Aucun Canal Forum",
                    "Aucun canal forum trouvé dans ce serveur."
                )
            
            embed.add_field(
                name="📋 Canal Configuré",
                value=f"ID: `{self.bot.config.ticket_channel_id}`",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in debug-forums command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors du debug."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="ticket-creer", description="Créer un nouveau ticket")
    @app_commands.describe(
        user="Utilisateur Discord qui crée le ticket",
        raison="Raison du ticket",
        priorite="Priorité du ticket"
    )
    @app_commands.choices(priorite=[
        app_commands.Choice(name="Faible", value="low"),
        app_commands.Choice(name="Normal", value="normal"),
        app_commands.Choice(name="Élevée", value="high"),
        app_commands.Choice(name="Urgente", value="urgent")
    ])
    async def ticket_creer(self, interaction: discord.Interaction, user: discord.Member, raison: str, priorite: str = "normal"):
        """Create a new ticket"""
        await interaction.response.defer()
        
        try:
            # Check if user exists in database
            db_user = await self.bot.db.get_user_by_discord_id(str(user.id))
            if not db_user:
                # Create user if not exists
                success = await self.bot.db.create_user(
                    username=user.display_name,
                    email=f"{user.id}@discord.temp", 
                    grade=1,
                    role="user",
                    discord_id=str(user.id)
                )
                if not success:
                    embed = EmbedBuilder.create_error_embed(
                        "Erreur",
                        "Impossible de créer l'utilisateur en base de données."
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    return
                
                db_user = await self.bot.db.get_user_by_discord_id(str(user.id))
            
            # Create the ticket
            ticket = await self.bot.db.create_ticket(
                user_id=db_user['id'],
                discord_pseudo=user.display_name,
                reason=raison,
                priority=priorite
            )
            
            if not ticket:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur",
                    "Impossible de créer le ticket."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create thread if ticket handler exists
            thread = None
            if hasattr(self.bot, 'ticket_handler'):
                logger.info(f"Ticket handler found, creating thread for ticket {ticket['ticket_number']}")
                thread = await self.bot.ticket_handler.create_ticket_thread(ticket)
                if thread:
                    logger.info(f"Thread created successfully: {thread.id}")
                else:
                    logger.error(f"Failed to create thread for ticket {ticket['ticket_number']}")
                
                # Notify creator
                logger.info("Attempting to notify ticket creator...")
                await self.bot.ticket_handler.notify_ticket_creator(ticket, thread)
            else:
                logger.error("Ticket handler not found on bot instance")
            
            # Success response
            embed = EmbedBuilder.create_success_embed(
                "Ticket créé !",
                f"Le ticket **{ticket['ticket_number']}** a été créé avec succès."
            )
            embed.add_field(name="Utilisateur", value=user.display_name, inline=True)
            embed.add_field(name="Priorité", value=priorite.title(), inline=True)
            if thread:
                embed.add_field(name="Thread", value=thread.mention, inline=True)
            embed.add_field(name="Raison", value=raison[:200], inline=False)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in ticket-creer command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la création du ticket."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(TicketCommands(bot))
