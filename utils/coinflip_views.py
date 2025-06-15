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
            
            # Fix wager display for both modes
            if challenge['amount'] == 0:
                # Versus mode - show "All Balance" instead of 0.00
                wager_text = "All Balance (Winner Takes Everything)"
            else:
                # Regular wager mode
                if challenge['mode'] == 'real':
                    wager_text = f"{challenge['amount']:.8f} {challenge['currency'].upper()}"
                else:
                    wager_text = f"{challenge['amount']:.2f} Fake Currency"
            
            embed.add_field(
                name="💰 Wager",
                value=wager_text,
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
            
            # Show original wager information
            if challenge['amount'] == 0:
                wager_text = "All Balance (Winner Takes Everything)"
            else:
                if challenge['mode'] == 'real':
                    wager_text = f"{challenge['amount']:.8f} {challenge['currency'].upper()}"
                else:
                    wager_text = f"{challenge['amount']:.2f} Fake Currency"
            
            embed.add_field(
                name="💰 Cancelled Wager",
                value=wager_text,
                inline=True
            )
            
            embed.add_field(
                name="⏰ Cancelled At",
                value=f"<t:{int(datetime.now().timestamp())}:R>",
                inline=True
            )
            
            embed.set_footer(text="Challenge has been cancelled and cannot be accepted")
            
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
            
            # Send lifecycle event
            await self.coinflip_system._send_coinflip_lifecycle_event(
                result['challenger_id'], result['challenged_id'], challenge['guild_id'],
                result['amount'], result['currency'], result['mode'], result['coin_result'],
                result['winner_id'], f"Regular coinflip completed - {result['amount']:.8f if mode == 'real' else result['amount']:.2f} {currency.upper() if mode == 'real' else 'Currency'} won"
            )
            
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

class CoinflipVersusView(discord.ui.View):
    def __init__(self, challenge_id: int, challenged_user_id: int, coinflip_system, casino_system, fake_currency_system):
        super().__init__(timeout=300)  # 5 minutes timeout
        self.challenge_id = challenge_id
        self.challenged_user_id = challenged_user_id
        self.coinflip_system = coinflip_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
    
    @discord.ui.button(label="Accept Challenge", style=discord.ButtonStyle.green, emoji="✅")
    @safe_button_interaction
    async def accept_versus_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Accept the versus coinflip challenge"""
        # Only the challenged user can accept
        if interaction.user.id != self.challenged_user_id:
            await interaction.response.send_message("❌ Only the challenged user can accept this challenge.", ephemeral=True)
            return
        
        # Get challenge info
        challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if not challenge or challenge['status'] != 'pending':
            await interaction.response.send_message("❌ This challenge is no longer available.", ephemeral=True)
            return
        
        # Check if challenge has expired
        if datetime.now().timestamp() > challenge['expires_at']:
            await interaction.response.send_message("❌ This challenge has expired.", ephemeral=True)
            return
        
        # Final balance checks before accepting
        if challenge['mode'] == 'real':
            # Check both users still have enough balance
            challenger_balance = self.casino_system.get_balance(challenge['challenger_id'])
            challenged_balance = self.casino_system.get_balance(interaction.user.id)
            
            challenger_amount = challenger_balance.get(challenge['currency'], 0)
            challenged_amount = challenged_balance.get(challenge['currency'], 0)
            
            if challenger_amount <= 0:
                await interaction.response.send_message("❌ Challenger no longer has balance to wager.", ephemeral=True)
                return
            
            if challenged_amount <= 0:
                await interaction.response.send_message("❌ You no longer have balance to wager.", ephemeral=True)
                return
        else:
            # Check fake currency balances
            challenger_balance = self.fake_currency_system.get_balance(challenge['challenger_id'], challenge['guild_id'])
            challenged_balance = self.fake_currency_system.get_balance(interaction.user.id, challenge['guild_id'])
            
            if challenger_balance <= 0:
                await interaction.response.send_message("❌ Challenger no longer has fake currency to wager.", ephemeral=True)
                return
            
            if challenged_balance <= 0:
                await interaction.response.send_message("❌ You no longer have fake currency to wager.", ephemeral=True)
                return
        
        # Accept the challenge
        success = self.coinflip_system.accept_challenge(self.challenge_id, interaction.user.id)
        if not success:
            await interaction.response.send_message("❌ Failed to accept challenge.", ephemeral=True)
            return
        
        # Create choice view for both players
        choice_view = CoinflipVersusChoiceView(self.challenge_id, self.coinflip_system, self.casino_system, self.fake_currency_system)
        
        # Update embed
        embed = discord.Embed(
            title="🪙 Balance vs Balance Coinflip - Choose Your Side!",
            description=f"Both players must choose heads or tails. Winner takes all!",
            color=discord.Color.blue()
        )
        
        if challenge['mode'] == 'real':
            embed.add_field(
                name="💰 Stakes",
                value=f"**Winner takes:** All {challenge['currency'].upper()} from loser\n**Mode:** Real Cryptocurrency",
                inline=False
            )
            # Add Bitcoin/Ethereum logo based on currency
            if challenge['currency'] == "btc":
                embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
            elif challenge['currency'] == "eth":
                embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
        else:
            embed.add_field(
                name="💰 Stakes",
                value=f"**Winner takes:** All fake currency from loser\n**Mode:** Practice Mode",
                inline=False
            )
        
        embed.add_field(
            name="🎯 Next Step",
            value="Both players must choose heads or tails using the buttons below",
            inline=False
        )
        
        await interaction.response.edit_message(embed=embed, view=choice_view)
    
    @discord.ui.button(label="Decline Challenge", style=discord.ButtonStyle.red, emoji="❌")
    @safe_button_interaction
    async def decline_versus_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Decline the versus coinflip challenge"""
        # Only the challenged user can decline
        if interaction.user.id != self.challenged_user_id:
            await interaction.response.send_message("❌ Only the challenged user can decline this challenge.", ephemeral=True)
            return
        
        # Cancel the challenge
        success = self.coinflip_system.cancel_challenge(self.challenge_id, interaction.user.id)
        if success:
            embed = discord.Embed(
                title="❌ Challenge Declined",
                description=f"{interaction.user.display_name} declined the coinflip challenge.",
                color=discord.Color.red()
            )
            
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.send_message("❌ Failed to decline challenge.", ephemeral=True)

class CoinflipVersusChoiceView(discord.ui.View):
    def __init__(self, challenge_id: int, coinflip_system, casino_system, fake_currency_system):
        super().__init__(timeout=120)  # 2 minutes timeout
        self.challenge_id = challenge_id
        self.coinflip_system = coinflip_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
        self.choices_made = set()
    
    @discord.ui.button(label="Choose Heads", style=discord.ButtonStyle.primary, emoji="🔵")
    @safe_button_interaction
    async def choose_heads_versus(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose heads in versus challenge"""
        await self.handle_versus_choice(interaction, "heads")
    
    @discord.ui.button(label="Choose Tails", style=discord.ButtonStyle.primary, emoji="🔴")
    @safe_button_interaction
    async def choose_tails_versus(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose tails in versus challenge"""
        await self.handle_versus_choice(interaction, "tails")
    
    async def handle_versus_choice(self, interaction: discord.Interaction, choice: str):
        """Handle user choice selection in versus challenge"""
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
        success = self.coinflip_system.set_choice(self.challenge_id, interaction.user.id, choice)
        if not success:
            await interaction.response.send_message("❌ Failed to set choice.", ephemeral=True)
            return
        
        self.choices_made.add(interaction.user.id)
        
        await interaction.response.send_message(f"✅ You chose {choice.title()}!", ephemeral=True)
        
        # Check if both users have made their choices
        updated_challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if updated_challenge['challenger_choice'] and updated_challenge['challenged_choice']:
            # Execute the flip with balance transfer
            result = await self.coinflip_system.execute_flip(self.challenge_id)
            
            if result:
                # Get user objects for display
                try:
                    bot = interaction.client
                    challenger = await bot.fetch_user(result['challenger_id'])
                    challenged = await bot.fetch_user(result['challenged_id'])
                    winner = await bot.fetch_user(result['winner_id'])
                    loser = await bot.fetch_user(result['loser_id'])
                except:
                    challenger = f"User {result['challenger_id']}"
                    challenged = f"User {result['challenged_id']}"
                    winner = f"User {result['winner_id']}"
                    loser = f"User {result['loser_id']}"
                
                # Create result embed
                embed = discord.Embed(
                    title="🪙 Coinflip Results - Winner Takes All!",
                    color=discord.Color.gold()
                )
                
                embed.add_field(
                    name="🎯 Choices",
                    value=f"{challenger.display_name if hasattr(challenger, 'display_name') else challenger}: {result['challenger_choice'].title()}\n"
                          f"{challenged.display_name if hasattr(challenged, 'display_name') else challenged}: {result['challenged_choice'].title()}",
                    inline=True
                )
                
                embed.add_field(
                    name="🪙 Coin Result",
                    value=f"**{result['coin_result'].title()}**",
                    inline=True
                )
                
                embed.add_field(
                    name="🏆 Winner",
                    value=f"**{winner.display_name if hasattr(winner, 'display_name') else winner}**\nTakes all balance!",
                    inline=True
                )
                
                if result['mode'] == 'real':
                    embed.add_field(
                        name="💰 Balance Transfer",
                        value=f"**{result['amount']:.8f} {result['currency'].upper()}** transferred from {loser.display_name if hasattr(loser, 'display_name') else loser} to {winner.display_name if hasattr(winner, 'display_name') else winner}",
                        inline=False
                    )
                    # Add Bitcoin/Ethereum logo based on currency
                    if result['currency'] == "btc":
                        embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
                    elif result['currency'] == "eth":
                        embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
                else:
                    embed.add_field(
                        name="💰 Balance Transfer",
                        value=f"**{result['amount']:.2f} Fake Currency** transferred from {loser.display_name if hasattr(loser, 'display_name') else loser} to {winner.display_name if hasattr(winner, 'display_name') else winner}",
                        inline=False
                    )
                
                embed.set_footer(text=f"Challenge ID: {result['challenge_id']}")
                
                # Disable all buttons
                for item in self.children:
                    item.disabled = True
                
                await interaction.edit_original_response(embed=embed, view=self)
                
                # Send lifecycle event
                await self.coinflip_system._send_coinflip_lifecycle_event(
                    result['challenger_id'], result['challenged_id'], updated_challenge['guild_id'],
                    result['amount'], result['currency'], result['mode'], result['coin_result'],
                    result['winner_id'], f"Balance vs Balance coinflip completed - {winner.display_name if hasattr(winner, 'display_name') else winner} wins all!"
                )
            else:
                await interaction.followup.send("❌ Failed to execute coinflip.", ephemeral=True)