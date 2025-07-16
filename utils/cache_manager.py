
import discord
import asyncio
import gc

class CacheManager:
    """Manages Discord bot cache clearing to ensure fresh content"""
    
    @staticmethod
    def clear_bot_cache(bot):
        """Clear all possible Discord bot caches"""
        try:
            # Clear message cache
            if hasattr(bot, '_connection') and hasattr(bot._connection, '_messages'):
                bot._connection._messages.clear()
            
            # Clear cached messages
            if hasattr(bot, 'cached_messages'):
                bot.cached_messages.clear()
            
            # Clear view cache
            if hasattr(bot, '_view_store'):
                bot._view_store._synced_message_views.clear()
            
            # Clear interaction cache
            if hasattr(bot, '_connection') and hasattr(bot._connection, '_interactions'):
                bot._connection._interactions.clear()
            
            # Clear emoji cache
            if hasattr(bot, '_connection') and hasattr(bot._connection, '_emojis'):
                bot._connection._emojis.clear()
            
            # Clear guild cache
            for guild in bot.guilds:
                if hasattr(guild, '_channels'):
                    guild._channels.clear()
                if hasattr(guild, '_members'):
                    guild._members.clear()
                if hasattr(guild, '_voice_states'):
                    guild._voice_states.clear()
            
            # Force garbage collection
            gc.collect()
            
            print("DEBUG: Bot cache cleared successfully")
            
        except Exception as e:
            print(f"DEBUG: Error clearing bot cache: {e}")
    
    @staticmethod
    async def clear_interaction_cache(interaction: discord.Interaction):
        """Clear cache specific to an interaction"""
        try:
            # Clear any cached response data
            if hasattr(interaction, '_response'):
                interaction._response = None
            
            # Clear followup cache
            if hasattr(interaction, 'followup') and hasattr(interaction.followup, '_state'):
                interaction.followup._state = None
            
            print("DEBUG: Interaction cache cleared")
            
        except Exception as e:
            print(f"DEBUG: Error clearing interaction cache: {e}")
    
    @staticmethod
    def clear_embed_cache():
        """Clear any embed-related caches"""
        try:
            # Force clear any cached embed data
            discord.Embed._from_data.cache_clear() if hasattr(discord.Embed._from_data, 'cache_clear') else None
            
            print("DEBUG: Embed cache cleared")
            
        except Exception as e:
            print(f"DEBUG: Error clearing embed cache: {e}")
