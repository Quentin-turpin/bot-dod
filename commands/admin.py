import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
from utils.embeds import EmbedBuilder
import logging

logger = logging.getLogger(__name__)

class AdminCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="account-requests", description="Affiche les demandes de comptes en attente")
    async def account_requests(self, interaction: discord.Interaction):
        """List pending account requests"""
        await interaction.response.defer()
        
        try:
            requests = await self.bot.db.get_pending_account_requests()
            embed = EmbedBuilder.create_account_requests_embed(requests)
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in account-requests command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la récupération des demandes."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="account-approve", description="Approuve une demande de compte")
    @app_commands.describe(request_id="ID de la demande")
    async def account_approve(self, interaction: discord.Interaction, request_id: str):
        """Approve an account request"""
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.approve_account_request(request_id, interaction.user.display_name)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Demande approuvée",
                    f"La demande de compte `{request_id}` a été approuvée."
                )
                await interaction.followup.send(embed=embed)
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur d'approbation",
                    "Une erreur est survenue lors de l'approbation de la demande."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in account-approve command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'approbation de la demande."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="account-reject", description="Rejette une demande de compte")
    @app_commands.describe(
        request_id="ID de la demande",
        raison="Raison du rejet (optionnel)"
    )
    async def account_reject(self, interaction: discord.Interaction, request_id: str, raison: Optional[str] = None):
        """Reject an account request"""
        await interaction.response.defer()
        
        try:
            success = await self.bot.db.reject_account_request(request_id, interaction.user.display_name)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Demande rejetée",
                    f"La demande de compte `{request_id}` a été rejetée."
                )
                if raison:
                    embed.add_field(name="Raison", value=raison, inline=False)
                await interaction.followup.send(embed=embed)
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de rejet",
                    "Une erreur est survenue lors du rejet de la demande."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in account-reject command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors du rejet de la demande."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="panel-admin", description="Affiche le panel d'administration général")
    async def panel_admin(self, interaction: discord.Interaction):
        """Display general administration panel"""
        await interaction.response.defer()
        
        try:
            from views.admin_panel import AdminPanel
            
            # Get statistics
            open_tickets = await self.bot.db.get_open_tickets()
            pending_requests = await self.bot.db.get_pending_account_requests()
            
            embed = discord.Embed(
                title="🛠️ Panel d'Administration",
                description="Panel de contrôle principal pour l'administration du système",
                color=0x5865F2
            )
            
            # Statistics
            embed.add_field(
                name="📊 Statistiques",
                value=(
                    f"🎫 **Tickets ouverts:** {len(open_tickets)}\n"
                    f"📋 **Demandes en attente:** {len(pending_requests)}\n"
                    f"🤖 **Statut bot:** 🟢 En ligne"
                ),
                inline=False
            )
            
            # Quick actions
            embed.add_field(
                name="⚡ Actions Rapides",
                value=(
                    "• Utilisez les boutons ci-dessous pour accéder aux différentes sections\n"
                    "• Gestion des tickets et utilisateurs\n"
                    "• Traitement des demandes de comptes"
                ),
                inline=False
            )
            
            embed.set_footer(text=f"Administrateur: {interaction.user.display_name}")
            
            view = AdminPanel(self.bot)
            await interaction.followup.send(embed=embed, view=view)
            
        except Exception as e:
            logger.error(f"Error in panel-admin command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de l'affichage du panel d'administration."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(AdminCommands(bot))
