import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
from utils.embeds import EmbedBuilder
from utils.helpers import validate_role
import logging

logger = logging.getLogger(__name__)

class UserCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="user-create", description="Crée un nouvel utilisateur")
    @app_commands.describe(
        username="Nom d'utilisateur",
        email="Adresse email",
        grade="Grade numérique",
        role="Rôle (admin, support, user)"
    )
    @app_commands.choices(role=[
        app_commands.Choice(name="Administrateur", value="admin"),
        app_commands.Choice(name="Support", value="support"),
        app_commands.Choice(name="Utilisateur", value="user")
    ])
    async def user_create(self, interaction: discord.Interaction, username: str, email: str, grade: int, role: Optional[str] = "user"):
        """Create a new user"""
        await interaction.response.defer()
        
        try:
            # Check if user already exists
            existing_user = await self.bot.db.get_user_by_username(username)
            if existing_user:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur existant",
                    f"L'utilisateur `{username}` existe déjà."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Validate email format (basic validation)
            if "@" not in email or "." not in email:
                embed = EmbedBuilder.create_error_embed(
                    "Email invalide",
                    "Veuillez fournir une adresse email valide."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create the user
            success = await self.bot.db.create_user(username, email, grade, role)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur créé",
                    f"L'utilisateur **{username}** a été créé avec succès."
                )
                embed.add_field(name="Email", value=email, inline=True)
                embed.add_field(name="Grade", value=str(grade), inline=True)
                embed.add_field(name="Rôle", value=role.capitalize() if role else "user", inline=True)
                
                await interaction.followup.send(embed=embed)
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de création",
                    "Une erreur est survenue lors de la création de l'utilisateur."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in user-create command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la création de l'utilisateur."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="user-info", description="Affiche les informations d'un utilisateur")
    @app_commands.describe(username="Nom d'utilisateur")
    async def user_info(self, interaction: discord.Interaction, username: str):
        """Get user information"""
        await interaction.response.defer()
        
        try:
            user = await self.bot.db.get_user_by_username(username)
            
            if not user:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur non trouvé",
                    f"L'utilisateur `{username}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            embed = EmbedBuilder.create_user_info_embed(user)
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in user-info command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la récupération des informations."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="user-modify", description="Modifie un champ d'un utilisateur")
    @app_commands.describe(
        username="Nom d'utilisateur",
        champ="Champ à modifier",
        nouvelle_valeur="Nouvelle valeur"
    )
    @app_commands.choices(champ=[
        app_commands.Choice(name="Email", value="email"),
        app_commands.Choice(name="Grade", value="grade"),
        app_commands.Choice(name="Rôle", value="role")
    ])
    async def user_modify(self, interaction: discord.Interaction, username: str, champ: str, nouvelle_valeur: str):
        """Modify a user field"""
        await interaction.response.defer()
        
        try:
            # Check if user exists
            user = await self.bot.db.get_user_by_username(username)
            if not user:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur non trouvé",
                    f"L'utilisateur `{username}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Validate and convert value based on field
            processed_value = nouvelle_valeur
            if champ == "grade":
                try:
                    processed_value = int(nouvelle_valeur)
                except ValueError:
                    embed = EmbedBuilder.create_error_embed(
                        "Valeur invalide",
                        "Le grade doit être un nombre entier."
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    return
            elif champ == "role":
                if not validate_role(nouvelle_valeur):
                    embed = EmbedBuilder.create_error_embed(
                        "Rôle invalide",
                        "Les rôles valides sont: admin, support, user"
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    return
            elif champ == "email":
                if "@" not in nouvelle_valeur or "." not in nouvelle_valeur:
                    embed = EmbedBuilder.create_error_embed(
                        "Email invalide",
                        "Veuillez fournir une adresse email valide."
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    return
            
            # Update the field
            success = await self.bot.db.update_user_field(username, champ, processed_value)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur modifié",
                    f"Le champ **{champ}** de l'utilisateur **{username}** a été mis à jour."
                )
                embed.add_field(name="Nouvelle valeur", value=str(nouvelle_valeur), inline=True)
                await interaction.followup.send(embed=embed)
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de modification",
                    "Une erreur est survenue lors de la modification de l'utilisateur."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in user-modify command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la modification de l'utilisateur."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="user-suspend", description="Suspend un utilisateur")
    @app_commands.describe(
        username="Nom d'utilisateur",
        raison="Raison de la suspension (optionnel)"
    )
    async def user_suspend(self, interaction: discord.Interaction, username: str, raison: Optional[str] = None):
        """Suspend a user"""
        await interaction.response.defer()
        
        try:
            # Check if user exists
            user = await self.bot.db.get_user_by_username(username)
            if not user:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur non trouvé",
                    f"L'utilisateur `{username}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check if user is already suspended
            if user.get('is_suspended'):
                embed = EmbedBuilder.create_warning_embed(
                    "Utilisateur déjà suspendu",
                    f"L'utilisateur `{username}` est déjà suspendu."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Suspend the user
            success = await self.bot.db.suspend_user(username)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur suspendu",
                    f"L'utilisateur **{username}** a été suspendu avec succès."
                )
                if raison:
                    embed.add_field(name="Raison", value=raison, inline=False)
                await interaction.followup.send(embed=embed)
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de suspension",
                    "Une erreur est survenue lors de la suspension de l'utilisateur."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in user-suspend command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la suspension de l'utilisateur."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="user-activate", description="Réactive un utilisateur")
    @app_commands.describe(username="Nom d'utilisateur")
    async def user_activate(self, interaction: discord.Interaction, username: str):
        """Activate a user"""
        await interaction.response.defer()
        
        try:
            # Check if user exists
            user = await self.bot.db.get_user_by_username(username)
            if not user:
                embed = EmbedBuilder.create_error_embed(
                    "Utilisateur non trouvé",
                    f"L'utilisateur `{username}` n'existe pas."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check if user is not suspended
            if not user.get('is_suspended'):
                embed = EmbedBuilder.create_warning_embed(
                    "Utilisateur déjà actif",
                    f"L'utilisateur `{username}` n'est pas suspendu."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Activate the user
            success = await self.bot.db.activate_user(username)
            
            if success:
                embed = EmbedBuilder.create_success_embed(
                    "Utilisateur réactivé",
                    f"L'utilisateur **{username}** a été réactivé avec succès."
                )
                await interaction.followup.send(embed=embed)
                
            else:
                embed = EmbedBuilder.create_error_embed(
                    "Erreur de réactivation",
                    "Une erreur est survenue lors de la réactivation de l'utilisateur."
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error in user-activate command: {e}")
            embed = EmbedBuilder.create_error_embed(
                "Erreur",
                "Une erreur est survenue lors de la réactivation de l'utilisateur."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(UserCommands(bot))
