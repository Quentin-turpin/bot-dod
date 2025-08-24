import discord
from datetime import datetime
from typing import List, Dict, Any, Optional
from utils.helpers import format_ticket_status, format_priority, format_user_role, truncate_text

class EmbedBuilder:
    """Builder class for creating Discord embeds with consistent styling"""
    
    @staticmethod
    def create_ticket_list_embed(tickets: List[Dict[str, Any]]) -> discord.Embed:
        """Create embed for listing open tickets"""
        embed = discord.Embed(
            title="🎫 Tickets Ouverts",
            description=f"**{len(tickets)}** ticket(s) en cours" if tickets else "Aucun ticket ouvert",
            color=0x5865F2
        )
        
        if tickets:
            # Group tickets by priority
            urgent_tickets = [t for t in tickets if t['priority'] == 'urgent']
            high_tickets = [t for t in tickets if t['priority'] == 'high']
            normal_tickets = [t for t in tickets if t['priority'] == 'normal']
            low_tickets = [t for t in tickets if t['priority'] == 'low']
            
            ticket_groups = [
                ("🔴 Urgents", urgent_tickets),
                ("🟠 Priorité Élevée", high_tickets),
                ("🟡 Normaux", normal_tickets),
                ("🟢 Faibles", low_tickets)
            ]
            
            for group_name, group_tickets in ticket_groups:
                if group_tickets:
                    ticket_list = []
                    for ticket in group_tickets[:5]:  # Limit to 5 per group
                        assigned = ticket.get('assigned_username', 'Non assigné')
                        status_emoji = "🟡" if ticket['status'] == 'in_progress' else "🔵"
                        ticket_list.append(
                            f"{status_emoji} `{ticket['ticket_number']}` - {truncate_text(ticket['reason'], 30)}"
                            f"\n   👤 {ticket['discord_pseudo']} | 🛠️ {assigned}"
                        )
                    
                    embed.add_field(
                        name=group_name,
                        value="\n".join(ticket_list) if ticket_list else "Aucun",
                        inline=False
                    )
        
        embed.set_footer(text=f"Mis à jour • {datetime.now().strftime('%H:%M')}")
        return embed
    
    @staticmethod
    def create_ticket_info_embed(ticket: Dict[str, Any]) -> discord.Embed:
        """Create embed for ticket information"""
        embed = discord.Embed(
            title=f"🎫 Ticket {ticket['ticket_number']}",
            description=truncate_text(ticket['reason'], 200),
            color=0x5865F2
        )
        
        # Basic information
        embed.add_field(
            name="👤 Utilisateur",
            value=ticket['discord_pseudo'],
            inline=True
        )
        
        embed.add_field(
            name="📊 Statut",
            value=format_ticket_status(ticket['status']),
            inline=True
        )
        
        embed.add_field(
            name="⚡ Priorité",
            value=format_priority(ticket['priority']),
            inline=True
        )
        
        # Assignment information
        assigned_to = ticket.get('assigned_username', 'Non assigné')
        embed.add_field(
            name="🛠️ Assigné à",
            value=assigned_to,
            inline=True
        )
        
        # Timestamps
        created_at = ticket['created_at']
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        
        embed.add_field(
            name="📅 Créé le",
            value=f"<t:{int(created_at.timestamp())}:F>",
            inline=True
        )
        
        if ticket.get('closed_at'):
            closed_at = ticket['closed_at']
            if isinstance(closed_at, str):
                closed_at = datetime.fromisoformat(closed_at.replace('Z', '+00:00'))
            embed.add_field(
                name="🔒 Fermé le",
                value=f"<t:{int(closed_at.timestamp())}:F>",
                inline=True
            )
        
        return embed
    
    @staticmethod
    def create_user_info_embed(user: Dict[str, Any]) -> discord.Embed:
        """Create embed for user information"""
        status_color = 0xED4245 if user.get('is_suspended') else 0x57F287
        status_text = "🔴 Suspendu" if user.get('is_suspended') else "🟢 Actif"
        
        embed = discord.Embed(
            title=f"👤 {user['username']}",
            description=f"**Statut:** {status_text}",
            color=status_color
        )
        
        embed.add_field(
            name="📧 Email",
            value=user.get('email', 'Non défini'),
            inline=True
        )
        
        embed.add_field(
            name="🎖️ Grade",
            value=str(user.get('grade', 'Non défini')),
            inline=True
        )
        
        embed.add_field(
            name="🔰 Rôle",
            value=format_user_role(user.get('role', 'user')),
            inline=True
        )
        
        created_at = user.get('created_at')
        if created_at:
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            embed.add_field(
                name="📅 Créé le",
                value=f"<t:{int(created_at.timestamp())}:F>",
                inline=False
            )
        
        return embed
    
    @staticmethod
    def create_success_embed(title: str, description: str) -> discord.Embed:
        """Create success embed"""
        embed = discord.Embed(
            title=f"✅ {title}",
            description=description,
            color=0x57F287
        )
        return embed
    
    @staticmethod
    def create_error_embed(title: str, description: str) -> discord.Embed:
        """Create error embed"""
        embed = discord.Embed(
            title=f"❌ {title}",
            description=description,
            color=0xED4245
        )
        return embed
    
    @staticmethod
    def create_warning_embed(title: str, description: str) -> discord.Embed:
        """Create warning embed"""
        embed = discord.Embed(
            title=f"⚠️ {title}",
            description=description,
            color=0xFEE75C
        )
        return embed
    
    @staticmethod
    def create_account_requests_embed(requests: List[Dict[str, Any]]) -> discord.Embed:
        """Create embed for account requests"""
        embed = discord.Embed(
            title="📋 Demandes de Comptes en Attente",
            description=f"**{len(requests)}** demande(s) en attente" if requests else "Aucune demande en attente",
            color=0x5865F2
        )
        
        if requests:
            for i, request in enumerate(requests[:10], 1):  # Limit to 10 requests
                created_at = request.get('created_at')
                if created_at and isinstance(created_at, str):
                    created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    timestamp_str = f"<t:{int(created_at.timestamp())}:R>"
                else:
                    timestamp_str = "Non spécifié"
                
                embed.add_field(
                    name=f"{i}. {request['full_name']}",
                    value=(
                        f"**Discord:** {request['discord_handle']}\n"
                        f"**Grade:** {request.get('grade', 'Non spécifié')}\n"
                        f"**Pays:** {request.get('country', 'Non spécifié')}\n"
                        f"**Créé:** {timestamp_str}"
                    ),
                    inline=True
                )
        
        embed.set_footer(text=f"Utilisez les commandes pour approuver/rejeter • {datetime.now().strftime('%H:%M')}")
        return embed
