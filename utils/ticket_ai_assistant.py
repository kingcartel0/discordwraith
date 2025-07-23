"""
Advanced AI Assistant for Premium Ticket System
Integrates with Anthropic Claude for intelligent customer support
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
import psycopg2
from anthropic import Anthropic
from datetime import datetime, timezone
from typing import Optional, Dict, List
import json

logger = logging.getLogger(__name__)

class AdvancedTicketAI:
    """Advanced AI assistant with context awareness and learning capabilities"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.client = None
        self.conversation_cache = {}  # ticket_id -> conversation history
        
        # Initialize Anthropic client
        try:
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if api_key:
                self.client = Anthropic(api_key=api_key)
                logger.info("AI Assistant initialized with Anthropic Claude")
            else:
                logger.warning("ANTHROPIC_API_KEY not found - AI features disabled")
        except Exception as e:
            logger.error(f"Failed to initialize AI client: {e}")
    
    async def generate_intelligent_response(self, ticket_id: int, user_message: str, user: discord.Member) -> Optional[str]:
        """Generate contextually aware AI response"""
        if not self.client:
            return None
        
        try:
            # Get ticket context
            ticket_context = await self.get_ticket_context(ticket_id)
            if not ticket_context:
                return None
            
            # Get conversation history
            conversation_history = await self.get_conversation_history(ticket_id, limit=10)
            
            # Build comprehensive context
            system_prompt = self.build_system_prompt(ticket_context, user)
            conversation_context = self.build_conversation_context(conversation_history, user_message)
            
            # Generate response using Claude
            response = await self.call_claude_api(system_prompt, conversation_context)
            
            if response:
                # Store AI response in database
                await self.store_ai_response(ticket_id, user_message, response)
                
            return response
            
        except Exception as e:
            logger.error(f"AI response generation error: {e}")
            return "I apologize, but I'm experiencing technical difficulties. A staff member will assist you shortly."
    
    def build_system_prompt(self, ticket_context: dict, user: discord.Member) -> str:
        """Build system prompt with ticket context"""
        wealth_status = "High Net Worth Individual" if ticket_context.get('verified_wealth', 0) >= 1000000 else "Verified Member"
        
        return f"""You are an elite AI customer support specialist for an exclusive cryptocurrency community platform. 

CONTEXT:
- User: {user.display_name} ({wealth_status})
- Verified Wealth: ${ticket_context.get('verified_wealth', 0):,.2f} USD
- Ticket Category: {ticket_context.get('category', 'General').replace('_', ' ').title()}
- Ticket ID: #{ticket_context.get('ticket_id', 'Unknown')}
- Guild: {ticket_context.get('guild_name', 'Premium Community')}

PERSONALITY & TONE:
- Professional, sophisticated, and respectful
- Match the premium nature of the community
- Be concise but thorough (max 300 words)
- Use appropriate financial/crypto terminology
- Acknowledge their verified status subtly

CAPABILITIES:
- Answer questions about cryptocurrency, trading, DeFi
- Provide platform guidance and technical support
- Offer investment insights (general, not financial advice)
- Assist with account and security matters
- Escalate complex issues to human staff

LIMITATIONS:
- Cannot access external systems or perform account changes
- Cannot provide specific financial advice
- Cannot share other users' information
- Always suggest contacting staff for account modifications

Remember: This user has demonstrated significant crypto wealth and deserves premium-tier support."""

    def build_conversation_context(self, history: List[dict], current_message: str) -> str:
        """Build conversation context from history"""
        context_parts = ["CONVERSATION HISTORY:"]
        
        for msg in history:
            timestamp = msg['created_at'].strftime('%H:%M')
            author = "AI Assistant" if msg['is_ai_response'] else "User"
            content = msg['content'][:200] + "..." if len(msg['content']) > 200 else msg['content']
            context_parts.append(f"[{timestamp}] {author}: {content}")
        
        context_parts.append(f"\nCURRENT USER MESSAGE: {current_message}")
        
        return "\n".join(context_parts)
    
    async def call_claude_api(self, system_prompt: str, user_content: str) -> Optional[str]:
        """Call Anthropic Claude API"""
        try:
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=400,
                temperature=0.7,
                system=system_prompt,
                messages=[{"role": "user", "content": user_content}]
            )
            
            if response.content:
                return response.content[0].text
            return None
            
        except Exception as e:
            logger.error(f"Claude API error: {e}")
            return None
    
    async def get_ticket_context(self, ticket_id: int) -> Optional[dict]:
        """Get ticket context from database"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT pt.ticket_id, pt.guild_id, pt.user_id, pt.category, pt.verified_wealth, pt.status
                        FROM premium_tickets pt 
                        WHERE pt.ticket_id = %s
                    """, (ticket_id,))
                    
                    result = cur.fetchone()
                    if not result:
                        return None
                    
                    return {
                        'ticket_id': result[0],
                        'guild_id': result[1],
                        'user_id': result[2],
                        'category': result[3],
                        'verified_wealth': float(result[4]) if result[4] else 0.0,
                        'status': result[5]
                    }
                    
        except Exception as e:
            logger.error(f"Error getting ticket context: {e}")
            return None
    
    async def get_conversation_history(self, ticket_id: int, limit: int = 10) -> List[dict]:
        """Get recent conversation history"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT content, is_ai_response, created_at
                        FROM ticket_messages 
                        WHERE ticket_id = %s 
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (ticket_id, limit))
                    
                    results = cur.fetchall()
                    return [
                        {
                            'content': row[0],
                            'is_ai_response': row[1],
                            'created_at': row[2]
                        }
                        for row in reversed(results)  # Reverse to get chronological order
                    ]
                    
        except Exception as e:
            logger.error(f"Error getting conversation history: {e}")
            return []
    
    async def store_ai_response(self, ticket_id: int, user_message: str, ai_response: str):
        """Store AI interaction in database"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    # Store user message
                    cur.execute("""
                        INSERT INTO ticket_messages (ticket_id, user_id, content, is_ai_response)
                        VALUES (%s, 0, %s, false)
                    """, (ticket_id, user_message))
                    
                    # Store AI response
                    cur.execute("""
                        INSERT INTO ticket_messages (ticket_id, user_id, content, is_ai_response)
                        VALUES (%s, 0, %s, true)
                    """, (ticket_id, ai_response))
                    
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Error storing AI interaction: {e}")
    
    async def analyze_user_sentiment(self, message: str) -> str:
        """Analyze user sentiment for staff alerts"""
        if not self.client:
            return "neutral"
        
        try:
            prompt = f"""Analyze the sentiment of this customer message. Respond with only one word: positive, neutral, negative, or urgent.

Message: {message}"""
            
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}]
            )
            
            sentiment = response.content[0].text.strip().lower()
            return sentiment if sentiment in ['positive', 'neutral', 'negative', 'urgent'] else 'neutral'
            
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return "neutral"
    
    async def should_escalate_to_staff(self, ticket_id: int, message: str) -> tuple[bool, str]:
        """Determine if ticket should be escalated to human staff"""
        if not self.client:
            return False, ""
        
        try:
            # Get recent conversation context
            history = await self.get_conversation_history(ticket_id, limit=5)
            context = self.build_conversation_context(history, message)
            
            prompt = f"""Analyze this customer support conversation. Determine if human staff intervention is needed.

Escalate if:
- User is frustrated or angry
- Technical issues beyond basic help
- Account access or security concerns
- Payment or financial disputes
- Requests for account modifications
- Complex technical problems
- User explicitly asks for human help

Respond with JSON: {{"escalate": true/false, "reason": "brief reason"}}

{context}"""
            
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=100,
                messages=[{"role": "user", "content": prompt}]
            )
            
            try:
                result = json.loads(response.content[0].text)
                return result.get('escalate', False), result.get('reason', '')
            except json.JSONDecodeError:
                return False, ""
            
        except Exception as e:
            logger.error(f"Escalation analysis error: {e}")
            return False, ""

class AIResponseView(discord.ui.View):
    """View for AI response interactions"""
    
    def __init__(self, ai_assistant: AdvancedTicketAI, ticket_id: int):
        super().__init__(timeout=None)
        self.ai_assistant = ai_assistant
        self.ticket_id = ticket_id
    
    @discord.ui.button(label="👍 Helpful", style=discord.ButtonStyle.success, emoji="👍")
    async def helpful_response(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Mark AI response as helpful"""
        embed = discord.Embed(
            title="✅ Feedback Received",
            description="Thank you for the positive feedback! Is there anything else I can help you with?",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="👎 Not Helpful", style=discord.ButtonStyle.danger, emoji="👎")
    async def not_helpful_response(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Mark AI response as not helpful and escalate"""
        embed = discord.Embed(
            title="📞 Escalating to Staff",
            description="I'll notify our staff team to assist you personally. They'll be with you shortly.",
            color=0xFFD700
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
        # Escalate to staff (implement notification logic)
        await self.notify_staff_escalation(interaction)
    
    @discord.ui.button(label="🔄 Ask Follow-up", style=discord.ButtonStyle.primary, emoji="💭")
    async def ask_followup(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Ask a follow-up question"""
        modal = FollowUpModal(self.ai_assistant, self.ticket_id)
        await interaction.response.send_modal(modal)
    
    async def notify_staff_escalation(self, interaction: discord.Interaction):
        """Notify staff of escalation"""
        try:
            # Find staff notification channel or roles
            guild = interaction.guild
            for channel in guild.text_channels:
                if 'staff' in channel.name.lower() or 'admin' in channel.name.lower():
                    embed = discord.Embed(
                        title="🚨 Ticket Escalation",
                        description=f"Ticket #{self.ticket_id} requires staff attention.\nUser: {interaction.user.mention}\nChannel: {interaction.channel.mention}",
                        color=0xFF4500
                    )
                    await channel.send(embed=embed)
                    break
        except Exception as e:
            logger.error(f"Staff notification error: {e}")

class FollowUpModal(discord.ui.Modal):
    """Modal for follow-up questions"""
    
    def __init__(self, ai_assistant: AdvancedTicketAI, ticket_id: int):
        super().__init__(title="Ask Follow-up Question")
        self.ai_assistant = ai_assistant
        self.ticket_id = ticket_id
        
        self.question_input = discord.ui.TextInput(
            label="Your follow-up question",
            placeholder="Type your question here...",
            style=discord.TextStyle.paragraph,
            max_length=1000
        )
        self.add_item(self.question_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle follow-up question submission"""
        await interaction.response.defer()
        
        question = self.question_input.value
        response = await self.ai_assistant.generate_intelligent_response(
            self.ticket_id, question, interaction.user
        )
        
        if response:
            embed = discord.Embed(
                title="🤖 AI Assistant Response",
                description=response,
                color=0x3498DB,
                timestamp=datetime.now(timezone.utc)
            )
            
            view = AIResponseView(self.ai_assistant, self.ticket_id)
            await interaction.followup.send(embed=embed, view=view)
        else:
            embed = discord.Embed(
                title="❌ AI Unavailable",
                description="AI assistant is currently unavailable. Staff have been notified.",
                color=0xFF0000
            )
            await interaction.followup.send(embed=embed)

# Export classes
__all__ = ['AdvancedTicketAI', 'AIResponseView', 'FollowUpModal']