import discord
from discord.ext import commands
from utils.embeds import EmbedBuilder
import logging

logger = logging.getLogger(__name__)

class AdminPanel(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)  # 5 minute timeout
        self.bot = bot
    
    @discord.ui.button(label="🎫 Gestion Tickets", style=discord.ButtonStyle.primary, emoji="🎫")
    async def manage_tickets(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open ticket management panel"""
        await interaction.response.defer()
        
        try:
            from views.ticket_panel import TicketPanel
            
            tickets = await self.bot.db.get_open_tickets()
            embed = EmbedBuilder.create_ticket_list_embed(tickets)
            
            view = TicketPanel(self.bot)
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error opening ticket management: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'ouverture de la gestion des tickets."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="👥 Gestion Utilisateurs", style=discord.ButtonStyle.secondary, emoji="👥")
    async def manage_users(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open user management options"""
        view = UserManagementView(self.bot)
        
        embed = discord.Embed(
            title="👥 Gestion des Utilisateurs",
            description="Sélectionnez une action pour la gestion des utilisateurs",
            color=0x5865F2
        )
        
        embed.add_field(
            name="Actions Disponibles",
            value=(
                "• Créer un nouvel utilisateur\n"
                "• Rechercher un utilisateur\n"
                "• Modifier un utilisateur\n"
                "• Suspendre/Activer un utilisateur"
            ),
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @discord.ui.button(label="📋 Demandes de Comptes", style=discord.ButtonStyle.secondary, emoji="📋")
    async def account_requests(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show account requests"""
        await interaction.response.defer()
        
        try:
            requests = await self.bot.db.get_pending_account_requests()
            embed = EmbedBuilder.create_account_requests_embed(requests)
            
            if requests:
                view = AccountRequestsView(self.bot, requests)
                await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            else:
                await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing account requests: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la récupération des demandes."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📊 Statistiques", style=discord.ButtonStyle.success, emoji="📊")
    async def show_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show system statistics"""
        await interaction.response.defer()
        
        try:
            tickets = await self.bot.db.get_open_tickets()
            requests = await self.bot.db.get_pending_account_requests()
            
            embed = discord.Embed(
                title="📊 Statistiques du Système",
                color=0x57F287
            )
            
            # Ticket statistics
            open_tickets = len([t for t in tickets if t['status'] == 'open'])
            in_progress_tickets = len([t for t in tickets if t['status'] == 'in_progress'])
            urgent_tickets = len([t for t in tickets if t['priority'] == 'urgent'])
            
            embed.add_field(
                name="🎫 Tickets",
                value=(
                    f"**Total ouverts:** {len(tickets)}\n"
                    f"**Nouveaux:** {open_tickets}\n"
                    f"**En cours:** {in_progress_tickets}\n"
                    f"**Urgents:** {urgent_tickets}"
                ),
                inline=True
            )
            
            embed.add_field(
                name="📋 Demandes",
                value=(
                    f"**En attente:** {len(requests)}\n"
                    f"**À traiter:** {len(requests)}"
                ),
                inline=True
            )
            
            embed.add_field(
                name="🤖 Système",
                value=(
                    f"**Statut:** 🟢 En ligne\n"
                    f"**Serveurs:** {len(self.bot.guilds)}\n"
                    f"**Latence:** {round(self.bot.latency * 1000)}ms"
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

class UserManagementView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=120)
        self.bot = bot
    
    @discord.ui.select(
        placeholder="Choisissez une action utilisateur...",
        options=[
            discord.SelectOption(
                label="Créer un utilisateur",
                description="Créer un nouveau compte utilisateur",
                emoji="➕",
                value="create"
            ),
            discord.SelectOption(
                label="Rechercher un utilisateur",
                description="Afficher les informations d'un utilisateur",
                emoji="🔍",
                value="search"
            ),
            discord.SelectOption(
                label="Modifier un utilisateur",
                description="Modifier les informations d'un utilisateur",
                emoji="✏️",
                value="modify"
            ),
            discord.SelectOption(
                label="Suspendre un utilisateur",
                description="Suspendre un compte utilisateur",
                emoji="🔒",
                value="suspend"
            ),
            discord.SelectOption(
                label="Activer un utilisateur",
                description="Réactiver un compte suspendu",
                emoji="🔓",
                value="activate"
            )
        ]
    )
    async def user_action_select(self, interaction: discord.Interaction, select: discord.ui.Select):
        action = select.values[0]
        
        if action == "create":
            modal = CreateUserModal(self.bot)
            await interaction.response.send_modal(modal)
        elif action == "search":
            modal = SearchUserModal(self.bot)
            await interaction.response.send_modal(modal)
        elif action == "modify":
            modal = ModifyUserModal(self.bot)
            await interaction.response.send_modal(modal)
        elif action == "suspend":
            modal = SuspendUserModal(self.bot)
            await interaction.response.send_modal(modal)
        elif action == "activate":
            modal = ActivateUserModal(self.bot)
            await interaction.response.send_modal(modal)

class AccountRequestsView(discord.ui.View):
    def __init__(self, bot, requests):
        super().__init__(timeout=120)
        self.bot = bot
        self.requests = requests
    
    @discord.ui.button(label="✅ Approuver", style=discord.ButtonStyle.success, emoji="✅")
    async def approve_request(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Approve an account request"""
        modal = ApproveRequestModal(self.bot)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="❌ Rejeter", style=discord.ButtonStyle.danger, emoji="❌")
    async def reject_request(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Reject an account request"""
        modal = RejectRequestModal(self.bot)
        await interaction.response.send_modal(modal)

# User Management Modals
class CreateUserModal(discord.ui.Modal, title="Créer un Utilisateur"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    username = discord.ui.TextInput(label="Nom d'utilisateur", max_length=100)
    email = discord.ui.TextInput(label="Email", max_length=200)
    grade = discord.ui.TextInput(label="Grade (numérique)", max_length=10)
    role = discord.ui.TextInput(label="Rôle (admin/support/user)", max_length=20, default="user")
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            grade_num = int(self.grade.value)
            success = await self.bot.db.create_user(self.username.value, self.email.value, grade_num, self.role.value)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur créé",
                    f"L'utilisateur **{self.username.value}** a été créé avec succès."
                )
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de création",
                    "Vérifiez que l'utilisateur n'existe pas déjà."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except ValueError:
            embed = EmbedBuilder.create_error_embed(
                "Grade invalide",
                "Le grade doit être un nombre entier."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la création."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class SearchUserModal(discord.ui.Modal, title="Rechercher un Utilisateur"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    username = discord.ui.TextInput(label="Nom d'utilisateur", max_length=100)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            user = await self.bot.db.get_user_by_username(self.username.value)
            
            if user:
                embed = EmbedBuilder.create_user_info_embed(user)
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur non trouvé",
                    f"L'utilisateur `{self.username.value}` n'existe pas."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error searching user: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la recherche."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

# Additional modals would follow similar patterns...
class ModifyUserModal(discord.ui.Modal, title="Modifier un Utilisateur"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    username = discord.ui.TextInput(label="Nom d'utilisateur", max_length=100)
    field = discord.ui.TextInput(label="Champ (email/grade/role)", max_length=20)
    value = discord.ui.TextInput(label="Nouvelle valeur", max_length=200)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            # Convert value if needed
            if self.field.value == "grade":
                value = int(self.value.value)
            else:
                value = self.value.value
            
            success = await self.bot.db.update_user_field(self.username.value, self.field.value, value)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur modifié",
                    f"Le champ **{self.field.value}** de **{self.username.value}** a été mis à jour."
                )
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de modification",
                    "Vérifiez que l'utilisateur existe et que le champ est valide."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error modifying user: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la modification."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class SuspendUserModal(discord.ui.Modal, title="Suspendre un Utilisateur"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    username = discord.ui.TextInput(label="Nom d'utilisateur", max_length=100)
    reason = discord.ui.TextInput(label="Raison (optionnel)", max_length=500, required=False, style=discord.TextStyle.paragraph)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.suspend_user(self.username.value)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur suspendu",
                    f"L'utilisateur **{self.username.value}** a été suspendu."
                )
                if self.reason.value:
                    embed.add_field(name="Raison", value=self.reason.value, inline=False)
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de suspension",
                    "Vérifiez que l'utilisateur existe et n'est pas déjà suspendu."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error suspending user: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la suspension."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class ActivateUserModal(discord.ui.Modal, title="Activer un Utilisateur"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    username = discord.ui.TextInput(label="Nom d'utilisateur", max_length=100)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.activate_user(self.username.value)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur activé",
                    f"L'utilisateur **{self.username.value}** a été réactivé."
                )
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur d'activation",
                    "Vérifiez que l'utilisateur existe et est suspendu."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error activating user: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'activation."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class ApproveRequestModal(discord.ui.Modal, title="Approuver une Demande"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    request_id = discord.ui.TextInput(label="ID de la demande", max_length=100)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.approve_account_request(self.request_id.value, interaction.user.display_name)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Demande approuvée",
                    f"La demande `{self.request_id.value}` a été approuvée."
                )
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur d'approbation",
                    "Vérifiez que l'ID de la demande est correct."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error approving request: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'approbation."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class RejectRequestModal(discord.ui.Modal, title="Rejeter une Demande"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot
    
    request_id = discord.ui.TextInput(label="ID de la demande", max_length=100)
    reason = discord.ui.TextInput(label="Raison du rejet (optionnel)", max_length=500, required=False, style=discord.TextStyle.paragraph)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.reject_account_request(self.request_id.value, interaction.user.display_name)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Demande rejetée",
                    f"La demande `{self.request_id.value}` a été rejetée."
                )
                if self.reason.value:
                    embed.add_field(name="Raison", value=self.reason.value, inline=False)
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de rejet",
                    "Vérifiez que l'ID de la demande est correct."
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error rejecting request: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors du rejet."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
