import aiohttp
import discord
import json
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

async def send_webhook_notification(webhook_url: str, embed: discord.Embed, content: Optional[str] = None):
    """Send a notification via Discord webhook"""
    try:
        async with aiohttp.ClientSession() as session:
            webhook_data = {
                "embeds": [embed.to_dict()]
            }
            if content:
                webhook_data["content"] = content
            
            async with session.post(webhook_url, json=webhook_data) as response:
                if response.status == 204:
                    logger.info("Webhook notification sent successfully")
                else:
                    logger.error(f"Webhook failed with status {response.status}")
    except Exception as e:
        logger.error(f"Error sending webhook notification: {e}")

async def create_ticket_thread(bot, channel_id: int, ticket_number: str, discord_pseudo: str) -> Optional[discord.Thread]:
    """Create a thread for a ticket"""
    try:
        channel = bot.get_channel(channel_id)
        if not channel:
            logger.error(f"Channel {channel_id} not found")
            return None
        
        thread_name = f"Ticket {ticket_number} - {discord_pseudo}"
        
        # Create a simple message to start the thread
        message = await channel.send(f"🎫 **Nouveau ticket créé**\n**Numéro:** {ticket_number}\n**Utilisateur:** {discord_pseudo}")
        
        # Create thread from the message
        thread = await message.create_thread(
            name=thread_name,
            auto_archive_duration=10080  # 7 days
        )
        
        logger.info(f"Created thread for ticket {ticket_number}")
        return thread
        
    except Exception as e:
        logger.error(f"Error creating ticket thread: {e}")
        return None

async def send_ticket_dm(bot, user_id: int, ticket_number: str):
    """Send DM to ticket creator with instructions"""
    try:
        user = await bot.fetch_user(user_id)
        if not user:
            logger.error(f"User {user_id} not found")
            return
        
        embed = discord.Embed(
            title="🎫 Votre ticket a été créé",
            description=f"Votre ticket **{ticket_number}** a été créé avec succès.",
            color=0x57F287
        )
        
        embed.add_field(
            name="📝 Comment utiliser le bot",
            value=(
                "• Vous pouvez m'envoyer des messages ici en DM qui seront ajoutés à votre ticket\n"
                "• Notre équipe support sera notifiée et vous répondra rapidement\n"
                "• Vous recevrez les réponses ici même en DM"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔢 Numéro de votre ticket",
            value=f"`{ticket_number}`",
            inline=True
        )
        
        embed.set_footer(text="Équipe Support • Réponse sous 24h")
        
        await user.send(embed=embed)
        logger.info(f"Sent DM instructions to user {user_id} for ticket {ticket_number}")
        
    except discord.Forbidden:
        logger.warning(f"Cannot send DM to user {user_id} (DMs disabled)")
    except Exception as e:
        logger.error(f"Error sending ticket DM: {e}")

def format_ticket_status(status: str) -> str:
    """Format ticket status with emoji"""
    status_map = {
        'open': '🔵 Ouvert',
        'in_progress': '🟡 En cours',
        'closed': '🔴 Fermé'
    }
    return status_map.get(status, status)

def format_priority(priority: str) -> str:
    """Format priority with emoji"""
    priority_map = {
        'low': '🟢 Faible',
        'normal': '🟡 Normal',
        'high': '🟠 Élevée',
        'urgent': '🔴 Urgente'
    }
    return priority_map.get(priority, priority)

def format_user_role(role: str) -> str:
    """Format user role with emoji"""
    role_map = {
        'admin': '👑 Administrateur',
        'support': '🛠️ Support',
        'user': '👤 Utilisateur'
    }
    return role_map.get(role, role)

def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to specified length"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."

def validate_priority(priority: str) -> bool:
    """Validate if priority is valid"""
    valid_priorities = ['low', 'normal', 'high', 'urgent']
    return priority.lower() in valid_priorities

def validate_role(role: str) -> bool:
    """Validate if role is valid"""
    valid_roles = ['admin', 'support', 'user']
    return role.lower() in valid_roles
