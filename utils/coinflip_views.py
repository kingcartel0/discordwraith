import discord
from .currency_config import CurrencyConfig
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
        self.currency_config = CurrencyConfig()
    
    @discord.ui.button(label="Accept Challenge", style=discord.ButtonStyle.green, emoji="✅")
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
            # Check configured currency balance
            balance = self.fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
            if balance < challenge['amount']:
                await interaction.response.send_message(
                    f"❌ Insufficient CARTEL Dollar balance. You need {challenge['amount']:.2f} "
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
                    wager_text = f"{challenge['amount']:.2f} CARTEL Dollar{'s' if challenge['amount'] != 1 else ''}"
            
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
                    wager_text = f"{challenge['amount']:.2f} CARTEL Dollar{'s' if challenge['amount'] != 1 else ''}"
            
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
        self.currency_config = CurrencyConfig()
        self.choices_made = set()
    
    @discord.ui.button(label="Choose Heads", style=discord.ButtonStyle.primary, emoji="🔵")
    async def choose_heads(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose heads"""
        await self.handle_choice(interaction, "heads")
    
    @discord.ui.button(label="Choose Tails", style=discord.ButtonStyle.primary, emoji="🔴")
    async def choose_tails(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose tails"""
        await self.handle_choice(interaction, "tails")
    
    async def handle_choice(self, interaction: discord.Interaction, choice: str):
        """Handle user choice selection with locking mechanism"""
        challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if not challenge or challenge['status'] != 'accepted':
            await interaction.response.send_message("❌ This challenge is no longer active.", ephemeral=True)
            return
        
        # Check if user is part of this challenge
        if interaction.user.id not in [challenge['challenger_id'], challenge['challenged_id']]:
            await interaction.response.send_message("❌ You are not part of this challenge.", ephemeral=True)
            return
        
        # Check if user already made a choice (database-level check for reliability)
        existing_choice = None
        if interaction.user.id == challenge['challenger_id']:
            existing_choice = challenge.get('challenger_choice')
        elif interaction.user.id == challenge['challenged_id']:
            existing_choice = challenge.get('challenged_choice')
        
        if existing_choice:
            await interaction.response.send_message(
                f"❌ You have already chosen **{existing_choice.title()}**. Your choice is locked in and cannot be changed.", 
                ephemeral=True
            )
            return
        
        # Lock in the choice (this finalizes the user's decision)
        if self.coinflip_system.set_choice(self.challenge_id, interaction.user.id, choice):
            self.choices_made.add(interaction.user.id)
            
            # Get updated challenge info
            updated_challenge = self.coinflip_system.get_challenge(self.challenge_id)
            
            # Get conversion rates for display
            conversion_info = ""
            if updated_challenge['mode'] == 'real' and updated_challenge['amount'] > 0.01:
                try:
                    # Get current crypto prices
                    from utils.casino_system import CryptoCasinoSystem
                    temp_casino = CryptoCasinoSystem()
                    prices = temp_casino.get_crypto_prices()
                    
                    currency = updated_challenge['currency'].lower()
                    if currency in prices:
                        usd_value = updated_challenge['amount'] * prices[currency]['usd']
                        eur_value = updated_challenge['amount'] * prices[currency]['eur']
                        conversion_info = f"\n💱 **Value:** ${usd_value:.2f} USD / €{eur_value:.2f} EUR"
                except Exception as e:
                    logger.error(f"Error getting conversion rates: {e}")
            
            # Check if both players have made their choices
            if updated_challenge['challenger_choice'] and updated_challenge['challenged_choice']:
                # Both choices locked in - finalize balances and execute the flip
                await self.finalize_and_execute(interaction, updated_challenge, conversion_info)
            else:
                # One choice locked in - wait for other player
                embed = discord.Embed(
                    title="🔒 Choice Locked In",
                    description=f"<@{interaction.user.id}> has chosen **{choice.title()}** and it's now locked in!\nWaiting for the other player to make their choice...",
                    color=0x3498db
                )
                
                # Show wager details with conversion
                wager_text = self.format_wager_display(updated_challenge, conversion_info)
                embed.add_field(name="💰 Wager Details", value=wager_text, inline=False)
                
                choices_status = ""
                if updated_challenge['challenger_choice']:
                    choices_status += f"<@{updated_challenge['challenger_id']}>: 🔒 **{updated_challenge['challenger_choice'].title()}**\n"
                else:
                    choices_status += f"<@{updated_challenge['challenger_id']}>: ⏳ Choosing...\n"
                
                if updated_challenge['challenged_choice']:
                    choices_status += f"<@{updated_challenge['challenged_id']}>: 🔒 **{updated_challenge['challenged_choice'].title()}**"
                else:
                    choices_status += f"<@{updated_challenge['challenged_id']}>: ⏳ Choosing..."
                
                embed.add_field(name="📊 Player Status", value=choices_status, inline=False)
                embed.set_footer(text="Choices are final and cannot be changed once locked in")
                
                # Update buttons based on current user choices
                await self.update_buttons_for_choices(updated_challenge)
                
                await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.send_message("❌ Failed to record your choice.", ephemeral=True)
    
    async def update_buttons_for_choices(self, challenge: dict):
        """Update button states based on current player choices"""
        challenger_choice = challenge.get('challenger_choice')
        challenged_choice = challenge.get('challenged_choice')
        
        for item in self.children:
            if hasattr(item, 'label') and 'Choose' in item.label:
                # Reset button state first
                item.disabled = False
                item.style = discord.ButtonStyle.primary
                
                # Disable selected buttons and style them differently
                if challenger_choice and 'Heads' in item.label and challenger_choice.lower() == 'heads':
                    item.style = discord.ButtonStyle.success
                    item.label = f"✅ Heads (Challenger)"
                elif challenger_choice and 'Tails' in item.label and challenger_choice.lower() == 'tails':
                    item.style = discord.ButtonStyle.success
                    item.label = f"✅ Tails (Challenger)"
                elif challenged_choice and 'Heads' in item.label and challenged_choice.lower() == 'heads':
                    item.style = discord.ButtonStyle.success
                    item.label = f"✅ Heads (Challenged)"
                elif challenged_choice and 'Tails' in item.label and challenged_choice.lower() == 'tails':
                    item.style = discord.ButtonStyle.success
                    item.label = f"✅ Tails (Challenged)"
                
                # If both choices are made, disable all buttons
                if challenger_choice and challenged_choice:
                    item.disabled = True
    
    def format_wager_display(self, challenge: dict, conversion_info: str = "") -> str:
        """Format wager display with USD/EUR conversion for larger amounts"""
        if challenge['amount'] < 0.001:
            return "**All Balance** (Winner Takes Everything)"
        
        if challenge['mode'] == 'real':
            # Format with proper precision for real money
            amount = float(challenge['amount'])
            base_text = f"**{amount:.8f} {challenge['currency'].upper()}**"
            if conversion_info:
                return base_text + conversion_info
            return base_text
        else:
            # Format for fake currency (configured currency)
            amount = float(challenge['amount'])
            return f"**{amount:.2f} CARTEL Dollar{'s' if amount != 1 else ''}**"
    
    async def finalize_and_execute(self, interaction: discord.Interaction, challenge: dict, conversion_info: str):
        """Finalize balances and execute coinflip with both choices locked in"""
        challenger_id = challenge['challenger_id']
        challenged_id = challenge['challenged_id']
        amount = challenge['amount']
        currency = challenge['currency']
        mode = challenge['mode']
        
        # Create loading embed
        embed = discord.Embed(
            title="🔒 Both Choices Locked In!",
            description="Finalizing balances and flipping coin...",
            color=0xf39c12
        )
        
        choices_display = f"<@{challenger_id}>: 🔒 **{challenge['challenger_choice'].title()}**\n"
        choices_display += f"<@{challenged_id}>: 🔒 **{challenge['challenged_choice'].title()}**"
        embed.add_field(name="📊 Final Choices", value=choices_display, inline=False)
        
        wager_text = self.format_wager_display(challenge, conversion_info)
        embed.add_field(name="💰 Final Wager", value=wager_text, inline=False)
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.response.edit_message(embed=embed, view=self)
        
        # Wait a moment for dramatic effect
        await asyncio.sleep(2)
        
        # Now execute the actual coinflip
        await self.execute_coinflip_final(interaction, challenge, conversion_info)
    
    async def execute_coinflip_final(self, interaction: discord.Interaction, challenge: dict, conversion_info: str):
        """Execute the final coinflip with balance deduction and winner determination"""
        challenger_id = challenge['challenger_id']
        challenged_id = challenge['challenged_id']
        amount = challenge['amount']
        currency = challenge['currency']
        mode = challenge['mode']
        
        try:
            # Verify and deduct balances from both players
            if mode == 'real':
                challenger_balance = self.casino_system.get_balance(challenger_id)
                challenged_balance = self.casino_system.get_balance(challenged_id)
                
                if amount == 0:  # Balance vs balance mode
                    challenger_amount = challenger_balance.get(currency, 0)
                    challenged_amount = challenged_balance.get(currency, 0)
                    
                    if challenger_amount <= 0 or challenged_amount <= 0:
                        await interaction.edit_original_response(
                            embed=discord.Embed(
                                title="❌ Coinflip Failed",
                                description="One player no longer has any balance for versus mode.",
                                color=0xe74c3c
                            ),
                            view=None
                        )
                        return
                    
                    # Deduct all balances
                    self.casino_system.subtract_balance(challenger_id, challenger_amount, currency)
                    self.casino_system.subtract_balance(challenged_id, challenged_amount, currency)
                    transfer_amount = challenger_amount + challenged_amount
                else:
                    # Regular amount mode
                    if (challenger_balance.get(currency, 0) < amount or 
                        challenged_balance.get(currency, 0) < amount):
                        await interaction.edit_original_response(
                            embed=discord.Embed(
                                title="❌ Coinflip Failed",
                                description="One player no longer has sufficient balance.",
                                color=0xe74c3c
                            ),
                            view=None
                        )
                        return
                    
                    # Deduct amounts
                    self.casino_system.subtract_balance(challenger_id, amount, currency)
                    self.casino_system.subtract_balance(challenged_id, amount, currency)
                    transfer_amount = amount * 2
            else:
                # Fake currency mode
                challenger_balance = self.fake_currency_system.get_balance(challenger_id, challenge['guild_id'])
                challenged_balance = self.fake_currency_system.get_balance(challenged_id, challenge['guild_id'])
                
                if amount == 0:  # Balance vs balance mode
                    if challenger_balance <= 0 or challenged_balance <= 0:
                        await interaction.edit_original_response(
                            embed=discord.Embed(
                                title="❌ Coinflip Failed",
                                description="One player no longer has any configured currency for versus mode.",
                                color=0xe74c3c
                            ),
                            view=None
                        )
                        return
                    
                    # Deduct all balances
                    self.fake_currency_system.subtract_balance(challenger_id, challenge['guild_id'], "btc", challenger_balance, "Coinflip versus challenge")
                    self.fake_currency_system.subtract_balance(challenged_id, challenge['guild_id'], "btc", challenged_balance, "Coinflip versus challenge")
                    transfer_amount = challenger_balance + challenged_balance
                else:
                    # Regular amount mode
                    if challenger_balance < amount or challenged_balance < amount:
                        await interaction.edit_original_response(
                            embed=discord.Embed(
                                title="❌ Coinflip Failed",
                                description="One player no longer has sufficient configured currency.",
                                color=0xe74c3c
                            ),
                            view=None
                        )
                        return
                    
                    # Deduct amounts
                    self.fake_currency_system.subtract_balance(challenger_id, challenge['guild_id'], "btc", amount, "Coinflip challenge")
                    self.fake_currency_system.subtract_balance(challenged_id, challenge['guild_id'], "btc", amount, "Coinflip challenge")
                    transfer_amount = amount * 2
            
            # Execute the flip
            result = self.coinflip_system.execute_flip(self.challenge_id, transfer_amount)
            if result is None:
                # Refund on failure
                if mode == 'real':
                    if amount == 0:
                        self.casino_system.add_balance(challenger_id, challenger_amount, currency)
                        self.casino_system.add_balance(challenged_id, challenged_amount, currency)
                    else:
                        self.casino_system.add_balance(challenger_id, amount, currency)
                        self.casino_system.add_balance(challenged_id, amount, currency)
                else:
                    if amount == 0:
                        self.fake_currency_system.add_balance(challenger_id, challenge['guild_id'], "btc", challenger_balance, "Coinflip refund")
                        self.fake_currency_system.add_balance(challenged_id, challenge['guild_id'], "btc", challenged_balance, "Coinflip refund")
                    else:
                        self.fake_currency_system.add_balance(challenger_id, challenge['guild_id'], "btc", amount, "Coinflip refund")
                        self.fake_currency_system.add_balance(challenged_id, challenge['guild_id'], "btc", amount, "Coinflip refund")
                
                await interaction.edit_original_response(
                    embed=discord.Embed(
                        title="❌ Coinflip Failed",
                        description="Failed to execute coinflip. Balances have been refunded.",
                        color=0xe74c3c
                    ),
                    view=None
                )
                return
            
            # Award winnings to winner
            if mode == 'real':
                self.casino_system.add_balance(result['winner_id'], transfer_amount, currency)
            else:
                self.fake_currency_system.add_balance(result['winner_id'], challenge['guild_id'], "btc", transfer_amount, "Coinflip win")
            
            # Create final result embed
            coin_emoji = "🔵" if result['coin_result'] == "heads" else "🔴"
            winner_mention = f"<@{result['winner_id']}>"
            loser_mention = f"<@{result['loser_id']}>"
            
            embed = discord.Embed(
                title=f"🪙 Coinflip Result: {result['coin_result'].title()}! {coin_emoji}",
                description=f"**🎉 Winner:** {winner_mention}\n**😔 Loser:** {loser_mention}",
                color=0x27ae60
            )
            
            # Show final wager with conversion if applicable
            final_wager_text = self.format_wager_display(challenge, conversion_info)
            embed.add_field(name="💰 Total Prize", value=final_wager_text, inline=True)
            
            # Show player choices
            choices_text = f"{winner_mention}: **{challenge['challenger_choice' if result['winner_id'] == challenger_id else 'challenged_choice'].title()}** ✅\n"
            choices_text += f"{loser_mention}: **{challenge['challenged_choice' if result['winner_id'] == challenger_id else 'challenger_choice'].title()}** ❌"
            embed.add_field(name="🎯 Player Choices", value=choices_text, inline=True)
            
            embed.add_field(
                name="📊 Result",
                value=f"Coin landed on **{result['coin_result'].title()}** {coin_emoji}",
                inline=False
            )
            
            if conversion_info and mode == 'real':
                embed.set_footer(text=f"Conversion rates at time of flip{conversion_info.replace('💱 **Value:**', ' •')}")
            
            await interaction.edit_original_response(embed=embed, view=None)
            
            # Send lifecycle event for audit compliance
            await self.coinflip_system._send_coinflip_lifecycle_event(
                result['challenger_id'], result['challenged_id'], challenge['guild_id'],
                transfer_amount, currency, mode, result['coin_result'],
                result['winner_id'], f"Coinflip completed - {transfer_amount:.8f if mode == 'real' else transfer_amount:.2f} {currency.upper() if mode == 'real' else self.currency_config.get_primary_currency_name()} won"
            )
            
        except Exception as e:
            logger.error(f"Error executing coinflip: {e}")
            await interaction.edit_original_response(
                embed=discord.Embed(
                    title="❌ Coinflip Error",
                    description="An error occurred during the coinflip. Please try again.",
                    color=0xe74c3c
                ),
                view=None
            )
    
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
                        "❌ One of the players no longer has sufficient CARTEL Dollar balance.", ephemeral=True)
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
                    self.fake_currency_system.add_balance(challenger_id, challenge['guild_id'], "btc", amount, "Coinflip refund")
                    self.fake_currency_system.add_balance(challenged_id, challenge['guild_id'], "btc", amount, "Coinflip refund")
                
                await interaction.response.send_message("❌ Failed to execute coinflip.", ephemeral=True)
                return
            
            # Award winnings to winner (2x the bet amount)
            winner_amount = amount * 2
            if mode == 'real':
                self.casino_system.add_balance(result['winner_id'], winner_amount, currency)
            else:
                self.fake_currency_system.add_balance(result['winner_id'], challenge['guild_id'], "btc", winner_amount, "Coinflip win")
            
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
        self.currency_config = CurrencyConfig()
    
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
    
    @discord.ui.button(label="Primary Currency", style=discord.ButtonStyle.blurple, emoji="🪙")
    @safe_button_interaction
    async def show_fake_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show statistics for CARTEL Dollar games"""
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
            mode_text = "Real Money" if mode == 'real' else self.currency_config.get_primary_currency_name()
        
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
                name=f"🪙 {self.currency_config.get_primary_currency_name()}",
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
                    (mode == 'fake' and item.label == self.currency_config.get_primary_currency_name())):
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
        self.currency_config = CurrencyConfig()
    
    @discord.ui.button(label="Accept Challenge", style=discord.ButtonStyle.green, emoji="✅")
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
            # Check configured currency balances
            challenger_balance = self.fake_currency_system.get_balance(challenge['challenger_id'], challenge['guild_id'])
            challenged_balance = self.fake_currency_system.get_balance(interaction.user.id, challenge['guild_id'])
            
            if challenger_balance <= 0:
                await interaction.response.send_message("❌ Challenger no longer has CARTEL Dollars to wager.", ephemeral=True)
                return
            
            if challenged_balance <= 0:
                await interaction.response.send_message("❌ You no longer have CARTEL Dollars to wager.", ephemeral=True)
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
                value=f"**Winner takes:** All {self.currency_config.get_primary_currency_name()} from loser\n**Mode:** Practice Mode",
                inline=False
            )
        
        embed.add_field(
            name="🎯 Next Step",
            value="Both players must choose heads or tails using the buttons below",
            inline=False
        )
        
        await interaction.response.edit_message(embed=embed, view=choice_view)
    
    @discord.ui.button(label="Decline Challenge", style=discord.ButtonStyle.red, emoji="❌")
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
        self.currency_config = CurrencyConfig()
        self.choices_made = set()
    
    @discord.ui.button(label="Choose Heads", style=discord.ButtonStyle.primary, emoji="🔵")
    async def choose_heads_versus(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose heads in versus challenge"""
        # Check if user already made a choice
        if interaction.user.id in self.choices_made:
            await interaction.response.send_message("❌ You have already made your choice and cannot change it.", ephemeral=True)
            return
        await self.handle_versus_choice(interaction, "heads")
    
    @discord.ui.button(label="Choose Tails", style=discord.ButtonStyle.primary, emoji="🔴")
    async def choose_tails_versus(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose tails in versus challenge"""
        # Check if user already made a choice
        if interaction.user.id in self.choices_made:
            await interaction.response.send_message("❌ You have already made your choice and cannot change it.", ephemeral=True)
            return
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
            await interaction.response.send_message("❌ You have already made your choice and buttons are locked.", ephemeral=True)
            return
        
        # Check if the other player already picked the same choice
        other_user_id = challenge['challenged_id'] if interaction.user.id == challenge['challenger_id'] else challenge['challenger_id']
        other_choice = challenge['challenged_choice'] if interaction.user.id == challenge['challenger_id'] else challenge['challenger_choice']
        
        if other_choice and other_choice.lower() == choice.lower():
            await interaction.response.send_message(f"❌ The other player already chose {choice.title()}! You must choose the opposite option.", ephemeral=True)
            return
        
        # Set the choice
        success = self.coinflip_system.set_choice(self.challenge_id, interaction.user.id, choice)
        if not success:
            await interaction.response.send_message("❌ Failed to set choice.", ephemeral=True)
            return
        
        self.choices_made.add(interaction.user.id)
        
        # Update the embed to show choice status and lock buttons for this user
        await self.update_choice_display(interaction, choice)
        
        # Check if both users have made their choices
        updated_challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if updated_challenge['challenger_choice'] and updated_challenge['challenged_choice']:
            # For versus mode, calculate actual transfer amount (total of both balances)
            transfer_amount = None
            if updated_challenge['amount'] < 0.001:  # Versus mode
                # Get balances for both users
                if updated_challenge['mode'] == 'real':
                    challenger_balance = self.casino_system.get_balance(updated_challenge['challenger_id']).get(updated_challenge['currency'], 0)
                    challenged_balance = self.casino_system.get_balance(updated_challenge['challenged_id']).get(updated_challenge['currency'], 0)
                else:
                    challenger_balance = self.fake_currency_system.get_balance(updated_challenge['challenger_id'], updated_challenge['guild_id'])
                    challenged_balance = self.fake_currency_system.get_balance(updated_challenge['challenged_id'], updated_challenge['guild_id'])
                
                transfer_amount = challenger_balance + challenged_balance
            
            # Execute the flip with balance transfer
            result = self.coinflip_system.execute_flip(self.challenge_id, transfer_amount)
            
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
                        value=f"**{result['amount']:.2f} {self.currency_config.get_primary_currency_name()}** transferred from {loser.display_name if hasattr(loser, 'display_name') else loser} to {winner.display_name if hasattr(winner, 'display_name') else winner}",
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
    
    async def update_choice_display(self, interaction: discord.Interaction, choice: str):
        """Update the embed to show choice status and lock buttons for users who have made choices"""
        challenge = self.coinflip_system.get_challenge(self.challenge_id)
        if not challenge:
            return
        
        # Get user display names
        try:
            bot = interaction.client
            challenger = await bot.fetch_user(challenge['challenger_id'])
            challenged = await bot.fetch_user(challenge['challenged_id'])
            challenger_name = challenger.display_name
            challenged_name = challenged.display_name
        except:
            challenger_name = f"User {challenge['challenger_id']}"
            challenged_name = f"User {challenge['challenged_id']}"
        
        # Create updated embed showing choice status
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
                value=f"**Winner takes:** All {self.currency_config.get_primary_currency_name()} from loser\n**Mode:** Practice Mode",
                inline=False
            )
        
        # Show choice status
        challenger_status = "✅ LOCKED" if challenge['challenger_choice'] else "⏳ Waiting..."
        challenged_status = "✅ LOCKED" if challenge['challenged_choice'] else "⏳ Waiting..."
        
        embed.add_field(
            name="🎯 Choice Status",
            value=f"**{challenger_name}:** {challenger_status}\n**{challenged_name}:** {challenged_status}",
            inline=False
        )
        
        # If user just made a choice, show confirmation
        if interaction.user.id == challenge['challenger_id'] and challenge['challenger_choice']:
            embed.add_field(
                name="✅ Your Choice Locked",
                value=f"You chose **{challenge['challenger_choice'].title()}** - buttons are now locked for you!",
                inline=False
            )
        elif interaction.user.id == challenge['challenged_id'] and challenge['challenged_choice']:
            embed.add_field(
                name="✅ Your Choice Locked",
                value=f"You chose **{challenge['challenged_choice'].title()}** - buttons are now locked for you!",
                inline=False
            )
        else:
            embed.add_field(
                name="🎯 Next Step",
                value="Use the buttons below to make your choice. Once locked, you cannot change it!",
                inline=False
            )
        
        # Note: Button states are managed per-user through the choices_made set
        # Discord views are shared, so we use the interaction checks at button level
        # to prevent users from clicking after making a choice
        
        await interaction.response.send_message(f"✅ You chose {choice.title()}! Your choice is now locked.", ephemeral=True)
        
        # Update the main message for everyone to see the status
        try:
            await interaction.edit_original_response(embed=embed, view=self)
        except:
            # If we can't edit the original message, that's ok
            pass