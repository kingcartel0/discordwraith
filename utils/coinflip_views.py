import discord
from discord.ext import commands
import asyncio
import logging
from datetime import datetime
from typing import Optional
from utils.interaction_fixes import safe_button_interaction

logger = logging.getLogger(__name__)

class CoinflipChallengeView(discord.ui.View):
    def __init__(self, challenge_id: int, coinflip_system, casino_system, fake_currency_system):
        super().__init__(timeout=300)  # 5 minutes timeout
        self.challenge_id = challenge_id
        self.coinflip_system = coinflip_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
    
    @discord.ui.button(label="Accept Challenge", style=discord.ButtonStyle.green, emoji="✅")
    @safe_button_interaction
    async def accept_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Accept the coinflip challenge"""
        # Get challenge info
        challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if not challenge or challenge['status'] != 'pending':
            await interaction.response.send_message("❌ This challenge is no longer available.", ephemeral=True)
            return
        
        # Check if user is trying to accept their own challenge
        if challenge['challenger_id'] == interaction.user.id:
            await interaction.response.send_message("❌ You cannot accept your own challenge.", ephemeral=True)
            return
        
        # Check if challenge has expired
        if datetime.now().timestamp() > challenge['expires_at']:
            await interaction.response.send_message("❌ This challenge has expired.", ephemeral=True)
            return
        
        # Check balance for real money mode
        if challenge['mode'] == 'real':
            # Check if user has enough balance
            balance = self.casino_system.get_balance(interaction.user.id)
            currency_balance = balance.get(challenge['currency'], 0)
            if currency_balance < challenge['amount']:
                await interaction.response.send_message(
                    f"❌ Insufficient balance. You need {challenge['amount']:.8f} {challenge['currency'].upper()} "
                    f"but only have {currency_balance:.8f}.", 
                    ephemeral=True
                )
                return
        else:
            # Check fake currency balance
            balance = self.fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
            if balance < challenge['amount']:
                await interaction.response.send_message(
                    f"❌ Insufficient fake currency balance. You need {challenge['amount']:.2f} "
                    f"but only have {balance:.2f}.", 
                    ephemeral=True
                )
                return
        
        # Accept the challenge
        if self.coinflip_system.accept_challenge(self.challenge_id, interaction.user.id):
            # Create choice selection view
            choice_view = CoinflipChoiceView(self.challenge_id, self.coinflip_system, 
                                           self.casino_system, self.fake_currency_system)
            
            embed = discord.Embed(
                title="🪙 Coinflip Challenge Accepted!",
                description=f"<@{interaction.user.id}> has accepted the challenge from <@{challenge['challenger_id']}>",
                color=0xf39c12
            )
            
            embed.add_field(
                name="💰 Wager",
                value=f"{challenge['amount']:.8f if challenge['mode'] == 'real' else challenge['amount']:.2f} "
                      f"{'Real' if challenge['mode'] == 'real' else 'Fake'} "
                      f"{challenge['currency'].upper() if challenge['mode'] == 'real' else 'Currency'}",
                inline=True
            )
            
            embed.add_field(
                name="🎯 Next Step",
                value="Both players must choose heads or tails",
                inline=True
            )
            
            embed.set_footer(text="Both players have 2 minutes to make their choice")
            
            await interaction.response.edit_message(embed=embed, view=choice_view)
        else:
            await interaction.response.send_message("❌ Failed to accept challenge.", ephemeral=True)
    
    @discord.ui.button(label="Cancel Challenge", style=discord.ButtonStyle.red, emoji="❌")
    @safe_button_interaction
    async def cancel_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel the coinflip challenge (challenger only)"""
        challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if not challenge:
            await interaction.response.send_message("❌ Challenge not found.", ephemeral=True)
            return
        
        if challenge['challenger_id'] != interaction.user.id:
            await interaction.response.send_message("❌ Only the challenger can cancel this challenge.", ephemeral=True)
            return
        
        if self.coinflip_system.cancel_challenge(self.challenge_id, interaction.user.id):
            embed = discord.Embed(
                title="🪙 Coinflip Challenge Cancelled",
                description="The challenge has been cancelled by the challenger.",
                color=0xe74c3c
            )
            
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.send_message("❌ Failed to cancel challenge.", ephemeral=True)

class CoinflipChoiceView(discord.ui.View):
    def __init__(self, challenge_id: int, coinflip_system, casino_system, fake_currency_system):
        super().__init__(timeout=120)  # 2 minutes timeout
        self.challenge_id = challenge_id
        self.coinflip_system = coinflip_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
        self.choices_made = set()
    
    @discord.ui.button(label="Choose Heads", style=discord.ButtonStyle.primary, emoji="🔵")
    @safe_button_interaction
    async def choose_heads(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose heads"""
        await self.handle_choice(interaction, "heads")
    
    @discord.ui.button(label="Choose Tails", style=discord.ButtonStyle.primary, emoji="🔴")
    @safe_button_interaction
    async def choose_tails(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose tails"""
        await self.handle_choice(interaction, "tails")
    
    async def handle_choice(self, interaction: discord.Interaction, choice: str):
        """Handle user choice selection"""
        challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if not challenge or challenge['status'] != 'accepted':
            await interaction.response.send_message("❌ This challenge is no longer active.", ephemeral=True)
            return
        
        # Check if user is part of this challenge
        if interaction.user.id not in [challenge['challenger_id'], challenge['challenged_id']]:
            await interaction.response.send_message("❌ You are not part of this challenge.", ephemeral=True)
            return
        
        # Check if user already made a choice
        if interaction.user.id in self.choices_made:
            await interaction.response.send_message("❌ You have already made your choice.", ephemeral=True)
            return
        
        # Set the choice
        if self.coinflip_system.set_choice(self.challenge_id, interaction.user.id, choice):
            self.choices_made.add(interaction.user.id)
            
            # Get updated challenge info
            updated_challenge = self.coinflip_system.get_challenge(self.challenge_id)
            
            # Check if both players have made their choices
            if updated_challenge['challenger_choice'] and updated_challenge['challenged_choice']:
                # Execute the flip
                await self.execute_coinflip(interaction, updated_challenge)
            else:
                # Wait for other player
                embed = discord.Embed(
                    title="🪙 Choice Recorded",
                    description=f"<@{interaction.user.id}> has made their choice. Waiting for the other player...",
                    color=0x3498db
                )
                
                choices_status = ""
                if updated_challenge['challenger_choice']:
                    choices_status += f"<@{updated_challenge['challenger_id']}>: ✅\n"
                else:
                    choices_status += f"<@{updated_challenge['challenger_id']}>: ⏳\n"
                
                if updated_challenge['challenged_choice']:
                    choices_status += f"<@{updated_challenge['challenged_id']}>: ✅"
                else:
                    choices_status += f"<@{updated_challenge['challenged_id']}>: ⏳"
                
                embed.add_field(name="📊 Player Status", value=choices_status, inline=False)
                
                await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.send_message("❌ Failed to record your choice.", ephemeral=True)
    
    async def execute_coinflip(self, interaction: discord.Interaction, challenge: dict):
        """Execute the coinflip and determine winner"""
        # First, deduct balances from both players
        challenger_id = challenge['challenger_id']
        challenged_id = challenge['challenged_id']
        amount = challenge['amount']
        currency = challenge['currency']
        mode = challenge['mode']
        
        try:
            if mode == 'real':
                # Deduct from both players' real balances
                challenger_balance = self.casino_system.get_balance(challenger_id)
                challenged_balance = self.casino_system.get_balance(challenged_id)
                
                if (challenger_balance.get(currency, 0) < amount or 
                    challenged_balance.get(currency, 0) < amount):
                    await interaction.response.send_message(
                        "❌ One of the players no longer has sufficient balance.", ephemeral=True)
                    return
                
                # Deduct amounts
                self.casino_system.subtract_balance(challenger_id, amount, currency)
                self.casino_system.subtract_balance(challenged_id, amount, currency)
            else:
                # Deduct from both players' fake balances
                challenger_balance = self.fake_currency_system.get_balance(challenger_id, challenge['guild_id'])
                challenged_balance = self.fake_currency_system.get_balance(challenged_id, challenge['guild_id'])
                
                if challenger_balance < amount or challenged_balance < amount:
                    await interaction.response.send_message(
                        "❌ One of the players no longer has sufficient fake currency balance.", ephemeral=True)
                    return
                
                # Deduct amounts
                self.fake_currency_system.subtract_balance(challenger_id, challenge['guild_id'], amount)
                self.fake_currency_system.subtract_balance(challenged_id, challenge['guild_id'], amount)
            
            # Execute the flip
            result = self.coinflip_system.execute_flip(self.challenge_id)
            if not result:
                # Refund if flip failed
                if mode == 'real':
                    self.casino_system.add_balance(challenger_id, amount, currency)
                    self.casino_system.add_balance(challenged_id, amount, currency)
                else:
                    self.fake_currency_system.add_balance(challenger_id, challenge['guild_id'], amount)
                    self.fake_currency_system.add_balance(challenged_id, challenge['guild_id'], amount)
                
                await interaction.response.send_message("❌ Failed to execute coinflip.", ephemeral=True)
                return
            
            # Award winnings to winner (2x the bet amount)
            winner_amount = amount * 2
            if mode == 'real':
                self.casino_system.add_balance(result['winner_id'], winner_amount, currency)
            else:
                self.fake_currency_system.add_balance(result['winner_id'], challenge['guild_id'], winner_amount)
            
            # Create result embed
            coin_emoji = "🔵" if result['coin_result'] == "heads" else "🔴"
            winner_mention = f"<@{result['winner_id']}>"
            loser_mention = f"<@{result['loser_id']}>"
            
            embed = discord.Embed(
                title=f"🪙 Coinflip Result: {result['coin_result'].title()}! {coin_emoji}",
                description=f"**Winner:** {winner_mention}\n**Loser:** {loser_mention}",
                color=0x27ae60
            )
            
            embed.add_field(
                name="💰 Wager",
                value=f"{amount:.8f if mode == 'real' else amount:.2f} "
                      f"{'Real' if mode == 'real' else 'Fake'} "
                      f"{currency.upper() if mode == 'real' else 'Currency'}",
                inline=True
            )
            
            embed.add_field(
                name="🏆 Winnings",
                value=f"{winner_amount:.8f if mode == 'real' else winner_amount:.2f} "
                      f"{'Real' if mode == 'real' else 'Fake'} "
                      f"{currency.upper() if mode == 'real' else 'Currency'}",
                inline=True
            )
            
            embed.add_field(
                name="🎯 Player Choices",
                value=f"<@{challenger_id}>: {result['challenger_choice'].title()}\n"
                      f"<@{challenged_id}>: {result['challenged_choice'].title()}",
                inline=False
            )
            
            embed.set_footer(text=f"Coin landed on {result['coin_result']} • Challenge ID: {self.challenge_id}")
            
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            logger.error(f"Error executing coinflip: {e}")
            await interaction.response.send_message("❌ An error occurred during the coinflip.", ephemeral=True)

class CoinflipStatsView(discord.ui.View):
    def __init__(self, user_id: int, coinflip_system):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.coinflip_system = coinflip_system
        self.current_mode = 'all'
    
    @discord.ui.button(label="All Games", style=discord.ButtonStyle.secondary, emoji="📊")
    @safe_button_interaction
    async def show_all_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show statistics for all games"""
        await self.update_stats(interaction, 'all')
    
    @discord.ui.button(label="Real Money", style=discord.ButtonStyle.green, emoji="💰")
    @safe_button_interaction
    async def show_real_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show statistics for real money games"""
        await self.update_stats(interaction, 'real')
    
    @discord.ui.button(label="Fake Currency", style=discord.ButtonStyle.blurple, emoji="🪙")
    @safe_button_interaction
    async def show_fake_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show statistics for fake currency games"""
        await self.update_stats(interaction, 'fake')
    
    async def update_stats(self, interaction: discord.Interaction, mode: str):
        """Update statistics display"""
        self.current_mode = mode
        
        # Get stats
        if mode == 'all':
            stats = self.coinflip_system.get_user_stats(self.user_id)
            mode_text = "All Games"
        else:
            stats = self.coinflip_system.get_user_stats(self.user_id, mode)
            mode_text = "Real Money" if mode == 'real' else "Fake Currency"
        
        embed = discord.Embed(
            title=f"🪙 Coinflip Statistics - {mode_text}",
            description=f"Statistics for <@{self.user_id}>",
            color=0x3498db
        )
        
        embed.add_field(
            name="🎮 Games Played",
            value=f"**Total:** {stats['total_games']}\n"
                  f"**Wins:** {stats['wins']}\n"
                  f"**Losses:** {stats['losses']}",
            inline=True
        )
        
        embed.add_field(
            name="📈 Win Rate",
            value=f"**{stats['win_rate']:.1f}%**",
            inline=True
        )
        
        if mode != 'fake':
            embed.add_field(
                name="💰 Profits",
                value=f"**Won:** {stats['total_won']:.8f}\n"
                      f"**Lost:** {stats['total_lost']:.8f}\n"
                      f"**Net:** {stats['net_profit']:.8f}",
                inline=True
            )
        else:
            embed.add_field(
                name="🪙 Fake Currency",
                value=f"**Won:** {stats['total_won']:.2f}\n"
                      f"**Lost:** {stats['total_lost']:.2f}\n"
                      f"**Net:** {stats['net_profit']:.2f}",
                inline=True
            )
        
        # Update button styles
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                if ((mode == 'all' and item.label == "All Games") or
                    (mode == 'real' and item.label == "Real Money") or
                    (mode == 'fake' and item.label == "Fake Currency")):
                    item.style = discord.ButtonStyle.primary
                else:
                    item.style = discord.ButtonStyle.secondary
        
        await interaction.response.edit_message(embed=embed, view=self)