import discord
from discord.ext import commands
from utils.embeds import EmbedBuilder
import logging

logger = logging.getLogger(__name__)

class TicketPanel(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)  # 5 minute timeout
        self.bot = bot
    
    @discord.ui.button(label="🔄 Actualiser", style=discord.ButtonStyle.primary, emoji="🔄")
    async def refresh_tickets(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Refresh the ticket list"""
        await interaction.response.defer()
        
        try:
            tickets = await self.bot.db.get_open_tickets()
            embed = EmbedBuilder.create_ticket_list_embed(tickets)
            await interaction.edit_original_response(embed=embed, view=self)
            
        except Exception as e:
            logger.error(f"Error refreshing tickets: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'actualisation."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📊 Statistiques", style=discord.ButtonStyle.secondary, emoji="📊")
    async def show_statistics(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show ticket statistics"""
        await interaction.response.defer()
        
        try:
            tickets = await self.bot.db.get_open_tickets()
            
            # Count by status
            open_count = len([t for t in tickets if t['status'] == 'open'])
            in_progress_count = len([t for t in tickets if t['status'] == 'in_progress'])
            
            # Count by priority
            urgent_count = len([t for t in tickets if t['priority'] == 'urgent'])
            high_count = len([t for t in tickets if t['priority'] == 'high'])
            normal_count = len([t for t in tickets if t['priority'] == 'normal'])
            low_count = len([t for t in tickets if t['priority'] == 'low'])
            
            embed = discord.Embed(
                title="📊 Statistiques des Tickets",
                color=0x5865F2
            )
            
            embed.add_field(
                name="📈 Par Statut",
                value=(
                    f"🔵 **Ouverts:** {open_count}\n"
                    f"🟡 **En cours:** {in_progress_count}\n"
                    f"📊 **Total:** {len(tickets)}"
                ),
                inline=True
            )
            
            embed.add_field(
                name="⚡ Par Priorité",
                value=(
                    f"🔴 **Urgents:** {urgent_count}\n"
                    f"🟠 **Élevée:** {high_count}\n"
                    f"🟡 **Normaux:** {normal_count}\n"
                    f"🟢 **Faibles:** {low_count}"
                ),
                inline=True
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing statistics: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'affichage des statistiques."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🎫 Détails Ticket", style=discord.ButtonStyle.secondary, emoji="🎫")
    async def ticket_details(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show modal to get ticket details"""
        modal = TicketDetailsModal(self.bot)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⚙️ Actions Rapides", style=discord.ButtonStyle.secondary, emoji="⚙️")
    async def quick_actions(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show quick actions menu"""
        view = QuickActionsView(self.bot)
        
        embed = discord.Embed(
            title="⚙️ Actions Rapides",
            description="Sélectionnez une action à effectuer",
            color=0x5865F2
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class TicketDetailsModal(discord.ui.Modal, title="Détails du Ticket"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    ticket_number = discord.ui.TextInput(
        label="Numéro du Ticket",
        placeholder="Entrez le numéro du ticket...",
        max_length=50
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            ticket = await self.bot.db.get_ticket_by_number(self.ticket_number.value)
            
            if not ticket:
                embed = EmbedBuilder.create_error_embed(
                    "Ticket non trouvé",
                    f"Le ticket `{self.ticket_number.value}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            embed = EmbedBuilder.create_ticket_info_embed(ticket)
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in ticket details modal: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la récupération du ticket."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class QuickActionsView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=120)
        self.bot = bot
    
    @discord.ui.select(
        placeholder="Choisissez une action...",
        options=[
            discord.SelectOption(
                label="Assigner un ticket",
                description="Assigner un ticket à un utilisateur",
                emoji="👤",
                value="assign"
            ),
            discord.SelectOption(
                label="Changer la priorité",
                description="Modifier la priorité d'un ticket",
                emoji="⚡",
                value="priority"
            ),
            discord.SelectOption(
                label="Fermer un ticket",
                description="Fermer un ticket",
                emoji="🔒",
                value="close"
            )
        ]
    )
    async def quick_action_select(self, interaction: discord.Interaction, select: discord.ui.Select):
        action = select.values[0]
        
        if action == "assign":
            modal = AssignTicketModal(self.bot)
            await interaction.response.send_modal(modal)
        elif action == "priority":
            modal = ChangePriorityModal(self.bot)
            await interaction.response.send_modal(modal)
        elif action == "close":
            modal = CloseTicketModal(self.bot)
            await interaction.response.send_modal(modal)

class AssignTicketModal(discord.ui.Modal, title="Assigner un Ticket"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    ticket_number = discord.ui.TextInput(
        label="Numéro du Ticket",
        placeholder="Entrez le numéro du ticket...",
        max_length=50
    )
    
    username = discord.ui.TextInput(
        label="Nom d'utilisateur",
        placeholder="Entrez le nom d'utilisateur...",
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.assign_ticket(self.ticket_number.value, self.username.value)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Ticket assigné",
                    f"Le ticket `{self.ticket_number.value}` a été assigné à **{self.username.value}**."
                )
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur d'assignation",
                    "Vérifiez que le ticket et l'utilisateur existent."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in assign ticket modal: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'assignation."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class ChangePriorityModal(discord.ui.Modal, title="Changer la Priorité"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    ticket_number = discord.ui.TextInput(
        label="Numéro du Ticket",
        placeholder="Entrez le numéro du ticket...",
        max_length=50
    )
    
    priority = discord.ui.TextInput(
        label="Nouvelle Priorité",
        placeholder="low, normal, high, urgent",
        max_length=20
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            valid_priorities = ['low', 'normal', 'high', 'urgent']
            if self.priority.value.lower() not in valid_priorities:
                embed = EmbedBuilder.create_error_embed(
                    "Priorité invalide",
                    "Les priorités valides sont: low, normal, high, urgent"
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            success = await self.bot.db.update_ticket_priority(self.ticket_number.value, self.priority.value.lower())
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Priorité mise à jour",
                    f"La priorité du ticket `{self.ticket_number.value}` a été changée à **{self.priority.value}**."
                )
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de mise à jour",
                    "Vérifiez que le ticket existe."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in change priority modal: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la mise à jour de la priorité."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class CloseTicketModal(discord.ui.Modal, title="Fermer un Ticket"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    ticket_number = discord.ui.TextInput(
        label="Numéro du Ticket",
        placeholder="Entrez le numéro du ticket...",
        max_length=50
    )
    
    reason = discord.ui.TextInput(
        label="Raison de fermeture (optionnel)",
        placeholder="Entrez la raison...",
        max_length=500,
        required=False,
        style=discord.TextStyle.paragraph
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.close_ticket(
                self.ticket_number.value, 
                interaction.user.display_name, 
                self.reason.value if self.reason.value else None
            )
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Ticket fermé",
                    f"Le ticket `{self.ticket_number.value}` a été fermé avec succès."
                )
                if self.reason.value:
                    embed.add_field(name="Raison", value=self.reason.value, inline=False)
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de fermeture",
                    "Vérifiez que le ticket existe et n'est pas déjà fermé."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in close ticket modal: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la fermeture du ticket."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
