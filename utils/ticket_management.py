"""
Advanced Ticket Management System
Handles ticket lifecycle, staff interactions, and administrative functions
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Tuple
import json

from .ticket_ai_assistant import AdvancedTicketAI, AIResponseView

logger = logging.getLogger(__name__)

class TicketManager:
    """Advanced ticket management system"""
    
    def __init__(self, bot, database_url: str):
        self.bot = bot
        self.database_url = database_url
        self.ai_assistant = AdvancedTicketAI(database_url)
        self.active_tickets = {}  # guild_id -> {ticket_id: info}
    
    async def close_ticket(self, interaction: discord.Interaction, ticket_id: int):
        """Close a ticket with transcript generation"""
        try:
            # Check permissions
            if not isinstance(interaction.user, discord.Member):
                return
                
            if not await self._has_ticket_permissions(interaction.user, ticket_id):
                embed = discord.Embed(
                    title="❌ Permission Denied",
                    description="You don't have permission to close this ticket.",
                    color=0xFF0000
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Generate transcript
            if not isinstance(interaction.channel, discord.TextChannel):
                return
                
            transcript = await self._generate_transcript(ticket_id, interaction.channel)
            
            # Update database
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE premium_tickets 
                        SET status = 'closed', closed_at = CURRENT_TIMESTAMP
                        WHERE ticket_id = %s
                    """, (ticket_id,))
                    conn.commit()
            
            # Send closure confirmation
            embed = discord.Embed(
                title="🔒 Ticket Closed",
                description=f"Ticket #{ticket_id:04d} has been closed.\n\nA transcript has been generated and will be sent to relevant parties.",
                color=0x95A5A6,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="📋 Closure Summary",
                value=f"• Closed by: {interaction.user.mention}\n• Total messages: {len(transcript)}\n• Duration: {await self._calculate_ticket_duration(ticket_id)}",
                inline=False
            )
            
            view = ClosedTicketView(self, ticket_id)
            await interaction.response.send_message(embed=embed, view=view)
            
            # Send transcript to user
            await self._send_transcript_to_user(ticket_id, transcript)
            
            # Archive channel after delay
            if isinstance(interaction.channel, discord.TextChannel):
                await asyncio.sleep(300)  # 5 minutes
                await self._archive_ticket_channel(interaction.channel)
            
        except Exception as e:
            logger.error(f"Error closing ticket {ticket_id}: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to close ticket. Please try again.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def claim_ticket(self, interaction: discord.Interaction, ticket_id: int):
        """Claim a ticket for support"""
        try:
            # Check if user is staff
            if not isinstance(interaction.user, discord.Member):
                return
                
            if not await self._is_staff_member(interaction.user):
                embed = discord.Embed(
                    title="❌ Staff Only",
                    description="Only staff members can claim tickets.",
                    color=0xFF0000
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Update database
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE premium_tickets 
                        SET claimed_by = %s, status = 'claimed'
                        WHERE ticket_id = %s
                    """, (interaction.user.id, ticket_id))
                    conn.commit()
            
            # Update channel permissions
            if isinstance(interaction.channel, discord.TextChannel):
                overwrites = interaction.channel.overwrites
                overwrites[interaction.user] = discord.PermissionOverwrite(
                    read_messages=True, 
                    send_messages=True, 
                    manage_messages=True
                )
                await interaction.channel.edit(overwrites=overwrites)
            
            # Send claim notification
            embed = discord.Embed(
                title="🙋 Ticket Claimed",
                description=f"{interaction.user.mention} has claimed this ticket and will assist you.",
                color=0x3498DB,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_footer(text=f"Staff Member: {interaction.user.display_name}")
            await interaction.response.send_message(embed=embed)
            
            # Update channel topic
            if isinstance(interaction.channel, discord.TextChannel):
                new_topic = f"Premium Ticket #{ticket_id} | Claimed by {interaction.user.display_name}"
                await interaction.channel.edit(topic=new_topic)
            
        except Exception as e:
            logger.error(f"Error claiming ticket {ticket_id}: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to claim ticket. Please try again.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def toggle_ai_assistance(self, interaction: discord.Interaction, ticket_id: int):
        """Toggle AI assistance for a ticket"""
        try:
            # Get current AI status
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT ai_enabled FROM premium_tickets WHERE ticket_id = %s
                    """, (ticket_id,))
                    result = cur.fetchone()
                    
                    if not result:
                        raise ValueError("Ticket not found")
                    
                    current_status = result[0]
                    new_status = not current_status
                    
                    # Update status
                    cur.execute("""
                        UPDATE premium_tickets SET ai_enabled = %s WHERE ticket_id = %s
                    """, (new_status, ticket_id))
                    conn.commit()
            
            status_text = "enabled" if new_status else "disabled"
            emoji = "🤖" if new_status else "🚫"
            
            embed = discord.Embed(
                title=f"{emoji} AI Assistant {status_text.title()}",
                description=f"AI assistance has been {status_text} for this ticket.",
                color=0x00FF00 if new_status else 0xFF0000
            )
            
            if new_status:
                embed.add_field(
                    name="💡 AI Features",
                    value="• Instant responses to common questions\n• Intelligent escalation to staff\n• 24/7 availability",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            logger.error(f"Error toggling AI for ticket {ticket_id}: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to toggle AI assistance.",
                color=0xFF0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def handle_ticket_message(self, message: discord.Message):
        """Handle messages in ticket channels with AI integration"""
        if message.author.bot:
            return
        
        # Check if this is a ticket channel
        if isinstance(message.channel, discord.TextChannel):
            ticket_id = await self._get_ticket_id_from_channel(message.channel)
            if not ticket_id:
                return
        else:
            return
        
        # Check if AI is enabled for this ticket
        if not await self._is_ai_enabled(ticket_id):
            return
        
        # Store message in database
        await self._store_ticket_message(ticket_id, message)
        
        # Check if message should trigger AI response
        should_respond = await self._should_ai_respond(message.content)
        if not should_respond:
            return
        
        # Generate AI response
        if isinstance(message.author, discord.Member):
            ai_response = await self.ai_assistant.generate_intelligent_response(
                ticket_id, message.content, message.author
            )
        else:
            return
        
        if ai_response:
            # Check if escalation is needed
            should_escalate, escalation_reason = await self.ai_assistant.should_escalate_to_staff(
                ticket_id, message.content
            )
            
            if should_escalate and isinstance(message.channel, discord.TextChannel):
                await self._escalate_to_staff(message.channel, ticket_id, escalation_reason)
                return
            
            # Send AI response
            embed = discord.Embed(
                title="🤖 AI Assistant",
                description=ai_response,
                color=0x3498DB,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_footer(text="AI Assistant • Premium Support")
            
            view = AIResponseView(self.ai_assistant, ticket_id)
            await message.channel.send(embed=embed, view=view)
    
    async def get_ticket_statistics(self, guild_id: int) -> Dict:
        """Get ticket statistics for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    # Total tickets
                    cur.execute("""
                        SELECT COUNT(*) FROM premium_tickets WHERE guild_id = %s
                    """, (guild_id,))
                    result = cur.fetchone()
                    total_tickets = result[0] if result else 0
                    
                    # Open tickets
                    cur.execute("""
                        SELECT COUNT(*) FROM premium_tickets 
                        WHERE guild_id = %s AND status IN ('open', 'claimed')
                    """, (guild_id,))
                    result = cur.fetchone()
                    open_tickets = result[0] if result else 0
                    
                    # Average wealth
                    cur.execute("""
                        SELECT AVG(verified_wealth) FROM premium_tickets 
                        WHERE guild_id = %s AND verified_wealth > 0
                    """, (guild_id,))
                    result = cur.fetchone()
                    avg_wealth = result[0] if result and result[0] else 0
                    
                    # Total verified wealth
                    cur.execute("""
                        SELECT SUM(verified_wealth) FROM premium_tickets 
                        WHERE guild_id = %s
                    """, (guild_id,))
                    result = cur.fetchone()
                    total_wealth = result[0] if result and result[0] else 0
                    
                    return {
                        'total_tickets': total_tickets,
                        'open_tickets': open_tickets,
                        'closed_tickets': total_tickets - open_tickets,
                        'average_wealth': float(avg_wealth),
                        'total_wealth': float(total_wealth)
                    }
                    
        except Exception as e:
            logger.error(f"Error getting ticket statistics: {e}")
            return {}
    
    # Private helper methods
    async def _has_ticket_permissions(self, user: discord.Member, ticket_id: int) -> bool:
        """Check if user has permissions for ticket"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT user_id, claimed_by FROM premium_tickets 
                        WHERE ticket_id = %s
                    """, (ticket_id,))
                    result = cur.fetchone()
                    
                    if not result:
                        return False
                    
                    ticket_user_id, claimed_by = result
                    
                    # Ticket owner or staff member
                    return (user.id == ticket_user_id or 
                            user.id == claimed_by or 
                            await self._is_staff_member(user))
                    
        except Exception as e:
            logger.error(f"Error checking ticket permissions: {e}")
            return False
    
    async def _is_staff_member(self, user: discord.Member) -> bool:
        """Check if user is a staff member"""
        staff_keywords = ['admin', 'staff', 'support', 'moderator', 'helper']
        
        # Check permissions
        if user.guild_permissions.administrator:
            return True
        
        # Check roles
        for role in user.roles:
            if any(keyword in role.name.lower() for keyword in staff_keywords):
                return True
        
        return False
    
    async def _generate_transcript(self, ticket_id: int, channel: discord.TextChannel) -> List[Dict]:
        """Generate ticket transcript"""
        transcript = []
        
        async for message in channel.history(limit=None, oldest_first=True):
            transcript.append({
                'author': message.author.display_name,
                'content': message.content,
                'timestamp': message.created_at.isoformat(),
                'is_bot': message.author.bot
            })
        
        return transcript
    
    async def _calculate_ticket_duration(self, ticket_id: int) -> str:
        """Calculate ticket duration"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT created_at, closed_at FROM premium_tickets 
                        WHERE ticket_id = %s
                    """, (ticket_id,))
                    result = cur.fetchone()
                    
                    if not result or not result[1]:
                        return "Unknown"
                    
                    created_at, closed_at = result[0], result[1]
                    duration = closed_at - created_at
                    
                    days = duration.days
                    hours = duration.seconds // 3600
                    minutes = (duration.seconds % 3600) // 60
                    
                    if days > 0:
                        return f"{days}d {hours}h {minutes}m"
                    elif hours > 0:
                        return f"{hours}h {minutes}m"
                    else:
                        return f"{minutes}m"
                        
        except Exception as e:
            logger.error(f"Error calculating duration: {e}")
            return "Unknown"
    
    async def _send_transcript_to_user(self, ticket_id: int, transcript: List[Dict]):
        """Send transcript to ticket owner"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT user_id FROM premium_tickets WHERE ticket_id = %s
                    """, (ticket_id,))
                    result = cur.fetchone()
                    if not result:
                        return
                    user_id = result[0]
            
            user = self.bot.get_user(user_id)
            if not user:
                return
            
            # Create transcript file
            transcript_text = f"Premium Ticket #{ticket_id:04d} Transcript\n"
            transcript_text += "=" * 50 + "\n\n"
            
            for msg in transcript:
                timestamp = datetime.fromisoformat(msg['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                transcript_text += f"[{timestamp}] {msg['author']}: {msg['content']}\n"
            
            # Send as file
            file = discord.File(
                fp=transcript_text.encode(),
                filename=f"ticket-{ticket_id:04d}-transcript.txt"
            )
            
            embed = discord.Embed(
                title="📋 Ticket Transcript",
                description=f"Your ticket #{ticket_id:04d} has been closed. Here's the complete transcript.",
                color=0x3498DB
            )
            
            await user.send(embed=embed, file=file)
            
        except Exception as e:
            logger.error(f"Error sending transcript: {e}")
    
    async def _archive_ticket_channel(self, channel: discord.TextChannel):
        """Archive ticket channel"""
        try:
            # Move to archive category if it exists
            archive_category = None
            for category in channel.guild.categories:
                if 'archive' in category.name.lower():
                    archive_category = category
                    break
            
            if archive_category:
                await channel.edit(category=archive_category)
            
            # Lock channel
            overwrites = channel.overwrites
            for target, overwrite in overwrites.items():
                if isinstance(target, discord.Member):
                    overwrite.send_messages = False
                    overwrites[target] = overwrite
            
            await channel.edit(overwrites=overwrites)
            
        except Exception as e:
            logger.error(f"Error archiving channel: {e}")
    
    async def _get_ticket_id_from_channel(self, channel: discord.TextChannel) -> Optional[int]:
        """Get ticket ID from channel"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT ticket_id FROM premium_tickets WHERE channel_id = %s
                    """, (channel.id,))
                    result = cur.fetchone()
                    return result[0] if result else None
                    
        except Exception as e:
            logger.error(f"Error getting ticket ID: {e}")
            return None
    
    async def _is_ai_enabled(self, ticket_id: int) -> bool:
        """Check if AI is enabled for ticket"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT ai_enabled FROM premium_tickets WHERE ticket_id = %s
                    """, (ticket_id,))
                    result = cur.fetchone()
                    return result[0] if result else False
                    
        except Exception as e:
            logger.error(f"Error checking AI status: {e}")
            return False
    
    async def _store_ticket_message(self, ticket_id: int, message: discord.Message):
        """Store ticket message in database"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO ticket_messages (message_id, ticket_id, user_id, content)
                        VALUES (%s, %s, %s, %s)
                    """, (message.id, ticket_id, message.author.id, message.content))
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Error storing message: {e}")
    
    async def _should_ai_respond(self, content: str) -> bool:
        """Determine if AI should respond to message"""
        # Simple heuristics for now
        question_indicators = ['?', 'how', 'what', 'when', 'where', 'why', 'help', 'issue', 'problem']
        return any(indicator in content.lower() for indicator in question_indicators)
    
    async def _escalate_to_staff(self, channel: discord.TextChannel, ticket_id: int, reason: str):
        """Escalate ticket to staff"""
        embed = discord.Embed(
            title="🚨 Escalated to Staff",
            description=f"This ticket has been escalated to human staff.\n\n**Reason:** {reason}",
            color=0xFF4500
        )
        
        embed.add_field(
            name="⏰ Response Time",
            value="A staff member will assist you within 24 hours.",
            inline=False
        )
        
        await channel.send(embed=embed)
        
        # Notify staff in admin channel
        for ch in channel.guild.text_channels:
            if 'staff' in ch.name.lower() or 'admin' in ch.name.lower():
                staff_embed = discord.Embed(
                    title="🚨 Ticket Escalation",
                    description=f"Ticket #{ticket_id:04d} requires immediate staff attention.\n\nChannel: {channel.mention}\nReason: {reason}",
                    color=0xFF4500
                )
                await ch.send(embed=staff_embed)
                break

class ClosedTicketView(discord.ui.View):
    """View for closed tickets"""
    
    def __init__(self, ticket_manager: TicketManager, ticket_id: int):
        super().__init__(timeout=None)
        self.ticket_manager = ticket_manager
        self.ticket_id = ticket_id
    
    @discord.ui.button(label="📋 View Transcript", style=discord.ButtonStyle.secondary)
    async def view_transcript(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View ticket transcript"""
        if not isinstance(interaction.user, discord.Member) or not await self.ticket_manager._is_staff_member(interaction.user):
            await interaction.response.send_message("Only staff can view transcripts.", ephemeral=True)
            return
        
        if not isinstance(interaction.channel, discord.TextChannel):
            return
            
        transcript = await self.ticket_manager._generate_transcript(self.ticket_id, interaction.channel)
        
        transcript_text = f"**Ticket #{self.ticket_id:04d} Transcript**\n"
        for msg in transcript[-10:]:  # Last 10 messages
            timestamp = datetime.fromisoformat(msg['timestamp']).strftime('%H:%M')
            transcript_text += f"`{timestamp}` **{msg['author']}**: {msg['content'][:100]}...\n"
        
        embed = discord.Embed(
            title="📋 Recent Messages",
            description=transcript_text,
            color=0x3498DB
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🔄 Reopen", style=discord.ButtonStyle.success)
    async def reopen_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Reopen the ticket"""
        if not isinstance(interaction.user, discord.Member) or not await self.ticket_manager._is_staff_member(interaction.user):
            await interaction.response.send_message("Only staff can reopen tickets.", ephemeral=True)
            return
        
        try:
            with psycopg2.connect(self.ticket_manager.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE premium_tickets 
                        SET status = 'open', closed_at = NULL
                        WHERE ticket_id = %s
                    """, (self.ticket_id,))
                    conn.commit()
            
            embed = discord.Embed(
                title="🔄 Ticket Reopened",
                description=f"Ticket #{self.ticket_id:04d} has been reopened by {interaction.user.mention}",
                color=0x00FF00
            )
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            logger.error(f"Error reopening ticket: {e}")
            await interaction.response.send_message("Failed to reopen ticket.", ephemeral=True)

# Export classes
__all__ = ['TicketManager', 'ClosedTicketView']