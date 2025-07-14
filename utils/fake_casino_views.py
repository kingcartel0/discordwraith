"""
Fake Casino Views for Practice Gambling Mode
Completely separate from real cryptocurrency casino system
"""

import discord
from .currency_config import CurrencyConfig
import asyncio
import random
from typing import Dict, Optional
from .fake_currency_system import fake_currency_system
import logging

logger = logging.getLogger(__name__)

class FakeCasinoMainView(discord.ui.View):
    """Main fake casino dashboard view"""
    
    def __init__(self, user_id: int, guild_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.guild_id = guild_id
    
    @discord.ui.button(label="🃏 Blackjack", style=discord.ButtonStyle.primary, row=0)
    async def fake_blackjack_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start fake blackjack game"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        modal = FakeGameWagerModal("blackjack", self.user_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎰 Slots", style=discord.ButtonStyle.primary, row=0)
    async def fake_slots_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start fake slots game"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        modal = FakeGameWagerModal("slots", self.user_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎲 Dice", style=discord.ButtonStyle.primary, row=0)
    async def fake_dice_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start fake dice game"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        modal = FakeGameWagerModal("dice", self.user_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🪙 Coinflip", style=discord.ButtonStyle.primary, row=0)
    async def fake_coinflip_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start fake coinflip game"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        modal = FakeGameWagerModal("coinflip", self.user_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="💰 Check Balance", style=discord.ButtonStyle.secondary, row=1)
    async def fake_balance_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Check fake currency balance"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        wallet = fake_currency_system.get_fake_wallet(self.user_id, self.guild_id)
        
        embed = discord.Embed(
            title="💰 Your Fake Currency Balance",
            color=0x00ff00
        )
        
        embed.add_field(
            name="Fake Bitcoin (BTC)",
            value=f"{wallet['primary_currency']:.8f} {currency_config.get_primary_currency_name()}",
            inline=True
        )
        
        embed.add_field(
            name="Fake Ethereum (ETH)", 
            value=f"{wallet.get('secondary_currency', 0.0):.8f} {currency_config.get_secondary_currency_name()}",
            inline=True
        )
        
        embed.add_field(
            name="Statistics",
            value=f"Total Earned: {wallet['total_earned']:.8f}\nTotal Lost: {wallet['total_lost']:.8f}",
            inline=False
        )
        
        embed.set_footer(text="This is practice money - not real cryptocurrency")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🎁 Daily Bonus", style=discord.ButtonStyle.success, row=1)
    async def fake_daily_bonus_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Claim daily fake currency bonus"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        # Handle the tuple return from claim_daily_bonus properly
        bonus_result = fake_currency_system.claim_daily_bonus(self.user_id, self.guild_id)
        
        # Check if result is a tuple with 3 elements
        if isinstance(bonus_result, tuple) and len(bonus_result) == 3:
            success, message, bonus_info = bonus_result
        else:
            # Fallback handling if return format is unexpected
            success = False
            message = "Error claiming bonus"
            bonus_info = {}
        
        if success and bonus_info:
            embed = discord.Embed(
                title="🎁 Daily Bonus Claimed!",
                description=f"You received {bonus_info.get('btc_amount', 0):.8f} Fake BTC and {bonus_info.get('eth_amount', 0):.8f} Fake ETH!",
                color=0x00ff00
            )
            embed.add_field(name="Streak", value=f"{bonus_info.get('streak_count', 1)} days", inline=True)
            embed.add_field(name="Multiplier", value=f"{bonus_info.get('multiplier', 1.0):.1f}x", inline=True)
            embed.set_footer(text="Come back tomorrow for another bonus!")
        else:
            # Check if we can get time remaining
            can_claim, time_remaining = fake_currency_system.can_claim_daily_bonus(self.user_id, self.guild_id)
            
            embed = discord.Embed(
                title="⏰ Daily Bonus Cooldown",
                description=f"Next bonus available in: {time_remaining or 'Less than 1 hour'}",
                color=0xff9900
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📊 Statistics", style=discord.ButtonStyle.secondary, row=1)
    async def fake_stats_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View fake casino statistics"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        stats = fake_currency_system.get_user_stats(self.user_id, self.guild_id)
        
        embed = discord.Embed(
            title="📊 Your Fake Casino Statistics",
            color=0x9b59b6
        )
        
        embed.add_field(
            name="Game Activity",
            value=f"Total Games: {stats['total_games']:,}\n"
                  f"Games Won: {stats['games_won']:,}\n"
                  f"Win Rate: {stats['win_rate']:.1f}%",
            inline=True
        )
        
        embed.add_field(
            name="Fake Currency Stats",
            value=f"Total Wagered: {stats['total_wagered']:.8f}\n"
                  f"Total Won: {stats['total_won']:.8f}\n"
                  f"Net Profit: {stats['net_profit']:+.8f}",
            inline=True
        )
        
        embed.set_footer(text="Practice statistics - no real money involved")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="❌ Close", style=discord.ButtonStyle.danger, row=2)
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Close the casino view"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This is not your casino session!", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🎰 Casino Session Ended",
            description="Thanks for practicing! Remember, this was fake money.",
            color=0x666666
        )
        
        await interaction.response.edit_message(embed=embed, view=None)


class FakeGameWagerModal(discord.ui.Modal):
    """Modal for placing fake wagers in casino games"""
    
    def __init__(self, game_type: str, user_id: int, guild_id: int):
        super().__init__(title=f"🎲 Fake {game_type.title()} Wager")
        self.game_type = game_type
        self.user_id = user_id
        self.guild_id = guild_id
        
        self.currency_input = discord.ui.TextInput(
            label="Currency (btc or eth)",
            placeholder="btc",
            default="btc",
            max_length=3
        )
        
        self.amount_input = discord.ui.TextInput(
            label="Wager Amount",
            placeholder="0.0001",
            max_length=20
        )
        
        # Game-specific inputs
        if game_type == "dice":
            self.prediction_input = discord.ui.TextInput(
                label="Prediction (1-6)",
                placeholder="3",
                max_length=1
            )
            self.add_item(self.prediction_input)
        elif game_type == "coinflip":
            self.choice_input = discord.ui.TextInput(
                label="Choice (heads or tails)",
                placeholder="heads",
                max_length=5
            )
            self.add_item(self.choice_input)
        
        self.add_item(self.currency_input)
        self.add_item(self.amount_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Process the fake game wager"""
        try:
            currency = self.currency_input.value.lower().strip()
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("Invalid currency! Use 'btc' or 'eth'.", ephemeral=True)
                return
            
            try:
                amount = float(self.amount_input.value)
                if amount <= 0:
                    await interaction.response.send_message("Amount must be greater than 0!", ephemeral=True)
                    return
            except ValueError:
                await interaction.response.send_message("Invalid amount format!", ephemeral=True)
                return
            
            # Check balance
            wallet = fake_currency_system.get_fake_wallet(self.user_id, self.guild_id)
            balance_key = f'fake_{currency}'
            
            if wallet[balance_key] < amount:
                await interaction.response.send_message(
                    f"Insufficient fake {currency.upper()} balance! You have {wallet[balance_key]:.8f} {currency.upper()}",
                    ephemeral=True
                )
                return
            
            # Play the fake game
            game_result = await self.play_fake_game(currency, amount)
            
            # Update fake balance
            balance_change = game_result['winnings'] - amount
            fake_currency_system.update_fake_balance(
                self.user_id, self.guild_id, currency, balance_change,
                "game_result", f"Fake {self.game_type} game"
            )
            
            # Create result embed
            embed = discord.Embed(
                title=f"🎲 Fake {self.game_type.title()} Result",
                color=0x00ff00 if game_result['won'] else 0xff0000
            )
            
            embed.add_field(
                name="Game Outcome",
                value=game_result['description'],
                inline=False
            )
            
            embed.add_field(
                name="Wager",
                value=f"{amount:.8f} {currency.upper()}",
                inline=True
            )
            
            embed.add_field(
                name="Result",
                value=f"{'Won' if game_result['won'] else 'Lost'}: {game_result['winnings']:.8f} {currency.upper()}",
                inline=True
            )
            
            embed.add_field(
                name="Balance Change",
                value=f"{balance_change:+.8f} {currency.upper()}",
                inline=True
            )
            
            embed.set_footer(text="Practice game with fake currency - no real money involved")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in fake game wager: {e}")
            await interaction.response.send_message("An error occurred while processing your fake wager.", ephemeral=True)
    
    async def play_fake_game(self, currency: str, amount: float) -> Dict:
        """Simulate fake casino games"""
        if self.game_type == "slots":
            # Simple slots simulation
            symbols = ["🍎", "🍊", "🍋", "🍇", "🍒", "⭐"]
            reels = [random.choice(symbols) for _ in range(3)]
            
            if len(set(reels)) == 1:  # All same
                multiplier = 5.0
                won = True
            elif len(set(reels)) == 2:  # Two same
                multiplier = 2.0
                won = True
            else:
                multiplier = 0.0
                won = False
            
            return {
                'won': won,
                'winnings': amount * multiplier,
                'description': f"Reels: {' '.join(reels)}\n{'Jackpot!' if multiplier == 5.0 else 'Match!' if won else 'No match'}"
            }
        
        elif self.game_type == "dice":
            prediction = int(self.prediction_input.value) if hasattr(self, 'prediction_input') else random.randint(1, 6)
            roll = random.randint(1, 6)
            won = prediction == roll
            
            return {
                'won': won,
                'winnings': amount * 6.0 if won else 0.0,
                'description': f"You predicted: {prediction}\nRolled: {roll}\n{'Correct!' if won else 'Wrong!'}"
            }
        
        elif self.game_type == "coinflip":
            choice = self.choice_input.value.lower() if hasattr(self, 'choice_input') else "heads"
            flip = random.choice(["heads", "tails"])
            won = choice == flip
            
            return {
                'won': won,
                'winnings': amount * 2.0 if won else 0.0,
                'description': f"You chose: {choice}\nCoin landed: {flip}\n{'You win!' if won else 'You lose!'}"
            }
        
        elif self.game_type == "blackjack":
            # Simplified blackjack
            player_total = random.randint(17, 21)
            dealer_total = random.randint(17, 21)
            
            if player_total > 21:
                won = False
                result = "Bust!"
            elif dealer_total > 21:
                won = True
                result = "Dealer bust!"
            elif player_total > dealer_total:
                won = True
                result = "You win!"
            elif dealer_total > player_total:
                won = False
                result = "Dealer wins!"
            else:
                won = False
                result = "Push (tie)!"
            
            return {
                'won': won,
                'winnings': amount * 2.0 if won else 0.0,
                'description': f"Your total: {player_total}\nDealer total: {dealer_total}\n{result}"
            }
        
        # Default fallback
        return {
            'won': random.choice([True, False]),
            'winnings': amount * 2.0 if random.choice([True, False]) else 0.0,
            'description': f"Fake {self.game_type} game completed!"
        }