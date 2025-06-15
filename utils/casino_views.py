"""
Discord views and UI components for the Casino System
"""

import discord
from discord.ext import commands
import asyncio
import logging
from typing import Dict, List, Optional
from utils.casino_system import casino_system

logger = logging.getLogger(__name__)

class CasinoMainView(discord.ui.View):
    """Main casino dashboard view"""
    
    def __init__(self, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.user_id = user_id
        
    @discord.ui.button(label="💰 Balance", style=discord.ButtonStyle.green, emoji="💰", custom_id="casino_balance")
    async def check_balance(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("You can only view your own casino dashboard.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
                
            account = casino_system.get_user_account(self.user_id)
            
            embed = discord.Embed(
                title="🏦 Casino Balance",
                color=0x00ff00
            )
            embed.add_field(
                name="Bitcoin (BTC)",
                value=f"{account['btc_balance']:.8f} BTC",
                inline=True
            )
            embed.add_field(
                name="Ethereum (ETH)",
                value=f"{account['eth_balance']:.8f} ETH",
                inline=True
            )
            # Check authorization status instead of activation
            is_authorized = casino_system.is_user_authorized(self.user_id)
            embed.add_field(
                name="Account Status",
                value="✅ Authorized" if is_authorized else "❌ Not Authorized",
                inline=True
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error in check_balance: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while checking balance.", ephemeral=True)
    
    @discord.ui.button(label="🎮 Games", style=discord.ButtonStyle.primary, emoji="🎮", custom_id="casino_games")
    async def show_games(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("You can only access your own casino.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
                
            view = GameSelectionView(self.user_id)
            
            embed = discord.Embed(
                title="🎮 Casino Games",
                description="Choose a game to play:",
                color=0x3498db
            )
            embed.add_field(
                name="🃏 Blackjack",
                value="Beat the dealer to 21",
                inline=True
            )
            embed.add_field(
                name="🎰 Slots",
                value="Spin to win big",
                inline=True
            )
            embed.add_field(
                name="🎲 Dice",
                value="Roll over or under",
                inline=True
            )
            embed.add_field(
                name="🪙 Coinflip",
                value="Heads or tails",
                inline=True
            )
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        except Exception as e:
            logger.error(f"Error in show_games: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading games.", ephemeral=True)
    
    @discord.ui.button(label="💳 Deposit", style=discord.ButtonStyle.secondary, emoji="💳", custom_id="casino_deposit")
    async def show_deposit(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("You can only access your own casino.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
                
            view = DepositView(self.user_id)
            
            embed = discord.Embed(
                title="💳 Cryptocurrency Deposit",
                description="Select cryptocurrency to deposit:",
                color=0xf39c12
            )
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        except Exception as e:
            logger.error(f"Error in show_deposit: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading deposit options.", ephemeral=True)
    
    @discord.ui.button(label="💸 Withdraw", style=discord.ButtonStyle.secondary, emoji="💸", custom_id="casino_withdraw")
    async def show_withdraw(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("You can only access your own casino.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
                
            view = WithdrawView(self.user_id)
            
            embed = discord.Embed(
                title="💸 Cryptocurrency Withdrawal",
                description="Select cryptocurrency to withdraw:",
                color=0xe74c3c
            )
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        except Exception as e:
            logger.error(f"Error in show_withdraw: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading withdrawal options.", ephemeral=True)
    
    @discord.ui.button(label="📊 Stats", style=discord.ButtonStyle.secondary, emoji="📊", custom_id="casino_stats")
    async def show_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("You can only view your own stats.", ephemeral=True)
                return
            
            # Immediate acknowledgment to prevent timeout
            await interaction.response.defer(ephemeral=True)
                
            stats = casino_system.get_user_stats(self.user_id)
            
            embed = discord.Embed(
                title="📊 Your Casino Statistics",
                color=0x9b59b6
            )
            embed.add_field(
                name="Total Games",
                value=f"{stats['total_games']:,}",
                inline=True
            )
            embed.add_field(
                name="Total Wagered",
                value=f"{stats['total_wagered']:.8f}",
                inline=True
            )
            embed.add_field(
                name="Net Profit/Loss",
                value=f"{stats['net_profit']:+.8f}",
                inline=True
            )
            
            if stats['game_breakdown']:
                game_text = ""
                for game, data in stats['game_breakdown'].items():
                    game_text += f"**{game.title()}:** {data['games']} games, {data['profit']:+.8f} profit\n"
                embed.add_field(
                    name="Game Breakdown",
                    value=game_text or "No games played yet",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error in show_stats: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading statistics.", ephemeral=True)

class GameSelectionView(discord.ui.View):
    """View for selecting casino games"""
    
    def __init__(self, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.user_id = user_id
    
    @discord.ui.button(label="🃏 Blackjack", style=discord.ButtonStyle.primary, custom_id="game_blackjack")
    async def play_blackjack(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only play your own games.", ephemeral=True)
            return
            
        modal = BetModal("blackjack", self.user_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎰 Slots", style=discord.ButtonStyle.primary, custom_id="game_slots")
    async def play_slots(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only play your own games.", ephemeral=True)
            return
            
        modal = BetModal("slots", self.user_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎲 Dice", style=discord.ButtonStyle.primary, custom_id="game_dice")
    async def play_dice(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only play your own games.", ephemeral=True)
            return
            
        modal = DiceModal(self.user_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🪙 Coinflip", style=discord.ButtonStyle.primary, custom_id="game_coinflip")
    async def play_coinflip(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only play your own games.", ephemeral=True)
            return
            
        modal = CoinflipModal(self.user_id)
        await interaction.response.send_modal(modal)

class BetModal(discord.ui.Modal):
    """Modal for placing bets"""
    
    def __init__(self, game_type: str, user_id: int):
        super().__init__(title=f"Place Bet - {game_type.title()}")
        self.game_type = game_type
        self.user_id = user_id
        
        self.bet_amount = discord.ui.TextInput(
            label="Bet Amount",
            placeholder="Enter bet amount (e.g., 0.001)",
            required=True,
            max_length=20
        )
        self.add_item(self.bet_amount)
        
        self.currency = discord.ui.TextInput(
            label="Currency",
            placeholder="btc or eth",
            required=True,
            max_length=3
        )
        self.add_item(self.currency)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.bet_amount.value)
            currency = self.currency.value.lower()
            
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("Invalid currency. Use 'btc' or 'eth'.", ephemeral=True)
                return
            
            # Check if user is authorized for real money
            if not casino_system.is_user_authorized(self.user_id):
                await interaction.response.send_message(
                    "❌ **Account Not Activated**\n"
                    "Your account needs to be activated by an administrator to use real money gambling.\n"
                    "Contact a bot manager for account activation.",
                    ephemeral=True
                )
                return
            
            account = casino_system.get_user_account(self.user_id)
            balance_key = f"{currency}_balance"
            
            if account[balance_key] < amount:
                await interaction.response.send_message(
                    f"Insufficient {currency.upper()} balance. You have {account[balance_key]:.8f} {currency.upper()}",
                    ephemeral=True
                )
                return
            
            # Play the game
            if self.game_type == "blackjack":
                result = casino_system.play_blackjack(self.user_id, amount, currency)
                embed = self.create_blackjack_embed(result, amount, currency)
            elif self.game_type == "slots":
                result = casino_system.play_slots(self.user_id, amount, currency)
                embed = self.create_slots_embed(result, amount, currency)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Log casino event to configured events channel
            try:
                # Get user info for logging
                user = interaction.user
                username = user.display_name or user.name
                
                # Create game result dict with all necessary info
                game_result = {
                    'bet_amount': amount,
                    'payout': result.get('payout', 0),
                    'currency': currency,
                    'game_type': self.game_type,
                    'result': result.get('result', 'unknown')
                }
                
                # Send event log (async call)
                if interaction.guild:
                    await casino_system.send_event_log(
                        interaction.client, 
                        interaction.guild.id, 
                        self.user_id, 
                        username, 
                        game_result
                    )
            except Exception as e:
                logger.error(f"Error logging casino event: {e}")
                # Don't fail the game interaction if logging fails
            
        except ValueError:
            await interaction.response.send_message("Invalid bet amount. Please enter a valid number.", ephemeral=True)
        except Exception as e:
            logger.error(f"Error in bet modal: {e}")
            await interaction.response.send_message("An error occurred while processing your bet.", ephemeral=True)
    
    def create_blackjack_embed(self, result: Dict, amount: float, currency: str) -> discord.Embed:
        """Create embed for blackjack results"""
        if result['result'] == "win" or result['result'] == "blackjack":
            color = 0x00ff00
            title = "🃏 Blackjack - You Win!"
        elif result['result'] == "push":
            color = 0xffff00
            title = "🃏 Blackjack - Push"
        else:
            color = 0xff0000
            title = "🃏 Blackjack - You Lose"
        
        embed = discord.Embed(title=title, color=color)
        embed.add_field(
            name="Your Cards",
            value=f"Cards: {result['player_cards']}\nValue: {result['player_value']}",
            inline=True
        )
        embed.add_field(
            name="Dealer Cards",
            value=f"Cards: {result['dealer_cards']}\nValue: {result['dealer_value']}",
            inline=True
        )
        embed.add_field(
            name="Result",
            value=f"Bet: {amount:.8f} {currency.upper()}\nPayout: {result['payout']:.8f} {currency.upper()}",
            inline=False
        )
        
        return embed
    
    def create_slots_embed(self, result: Dict, amount: float, currency: str) -> discord.Embed:
        """Create embed for slots results"""
        if result['result'] == "jackpot":
            color = 0xffd700
            title = "🎰 JACKPOT! 🎰"
        elif result['result'] == "win":
            color = 0x00ff00
            title = "🎰 Slots - You Win!"
        else:
            color = 0xff0000
            title = "🎰 Slots - Try Again"
        
        embed = discord.Embed(title=title, color=color)
        embed.add_field(
            name="Reels",
            value=" | ".join(result['reels']),
            inline=False
        )
        embed.add_field(
            name="Result",
            value=f"Bet: {amount:.8f} {currency.upper()}\nPayout: {result['payout']:.8f} {currency.upper()}",
            inline=False
        )
        
        return embed

class DiceModal(discord.ui.Modal):
    """Modal for dice game"""
    
    def __init__(self, user_id: int):
        super().__init__(title="Dice Game")
        self.user_id = user_id
        
        self.bet_amount = discord.ui.TextInput(
            label="Bet Amount",
            placeholder="Enter bet amount",
            required=True
        )
        self.add_item(self.bet_amount)
        
        self.currency = discord.ui.TextInput(
            label="Currency",
            placeholder="btc or eth",
            required=True,
            max_length=3
        )
        self.add_item(self.currency)
        
        self.target = discord.ui.TextInput(
            label="Target Number (1-99)",
            placeholder="Enter target number",
            required=True
        )
        self.add_item(self.target)
        
        self.over_under = discord.ui.TextInput(
            label="Over or Under",
            placeholder="over or under",
            required=True
        )
        self.add_item(self.over_under)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.bet_amount.value)
            currency = self.currency.value.lower()
            target = int(self.target.value)
            over_under = self.over_under.value.lower()
            
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("Invalid currency.", ephemeral=True)
                return
            
            if target < 1 or target > 99:
                await interaction.response.send_message("Target must be between 1 and 99.", ephemeral=True)
                return
            
            if over_under not in ['over', 'under']:
                await interaction.response.send_message("Choose 'over' or 'under'.", ephemeral=True)
                return
            
            if not casino_system.is_user_authorized(self.user_id):
                await interaction.response.send_message("Account not activated for real money gambling.", ephemeral=True)
                return
            
            result = casino_system.play_dice(self.user_id, amount, currency, target, over_under)
            
            color = 0x00ff00 if result['win'] else 0xff0000
            title = "🎲 Dice - You Win!" if result['win'] else "🎲 Dice - You Lose"
            
            embed = discord.Embed(title=title, color=color)
            embed.add_field(
                name="Roll Result",
                value=f"Rolled: {result['roll']}\nTarget: {over_under} {target}",
                inline=True
            )
            embed.add_field(
                name="Payout",
                value=f"Bet: {amount:.8f} {currency.upper()}\nPayout: {result['payout']:.8f} {currency.upper()}",
                inline=True
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message("Error processing dice game.", ephemeral=True)

class CoinflipModal(discord.ui.Modal):
    """Modal for coinflip game"""
    
    def __init__(self, user_id: int):
        super().__init__(title="Coinflip Game")
        self.user_id = user_id
        
        self.bet_amount = discord.ui.TextInput(
            label="Bet Amount",
            placeholder="Enter bet amount",
            required=True
        )
        self.add_item(self.bet_amount)
        
        self.currency = discord.ui.TextInput(
            label="Currency",
            placeholder="btc or eth",
            required=True,
            max_length=3
        )
        self.add_item(self.currency)
        
        self.choice = discord.ui.TextInput(
            label="Choice",
            placeholder="heads or tails",
            required=True
        )
        self.add_item(self.choice)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.bet_amount.value)
            currency = self.currency.value.lower()
            choice = self.choice.value.lower()
            
            if currency not in ['btc', 'eth']:
                await interaction.response.send_message("Invalid currency.", ephemeral=True)
                return
            
            if choice not in ['heads', 'tails']:
                await interaction.response.send_message("Choose 'heads' or 'tails'.", ephemeral=True)
                return
            
            if not casino_system.is_user_authorized(self.user_id):
                await interaction.response.send_message("Account not activated for real money gambling.", ephemeral=True)
                return
            
            result = casino_system.play_coinflip(self.user_id, amount, currency, choice)
            
            color = 0x00ff00 if result['result'] == 'win' else 0xff0000
            title = "🪙 Coinflip - You Win!" if result['result'] == 'win' else "🪙 Coinflip - You Lose"
            
            embed = discord.Embed(title=title, color=color)
            embed.add_field(
                name="Result",
                value=f"Coin: {result['flip'].title()}\nYour choice: {result['choice'].title()}",
                inline=True
            )
            embed.add_field(
                name="Payout",
                value=f"Bet: {amount:.8f} {currency.upper()}\nPayout: {result['payout']:.8f} {currency.upper()}",
                inline=True
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message("Error processing coinflip.", ephemeral=True)

class DepositView(discord.ui.View):
    """View for cryptocurrency deposits"""
    
    def __init__(self, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.user_id = user_id
    
    @discord.ui.button(label="₿ Bitcoin", style=discord.ButtonStyle.primary, custom_id="deposit_btc")
    async def deposit_btc(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only manage your own deposits.", ephemeral=True)
            return
        
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(self.user_id)
        
        if not is_authorized:
            embed = discord.Embed(
                title="❌ Authorization Required",
                description="You must be authorized for real money gambling to deposit cryptocurrency.",
                color=0xff0000
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money gambling\n"
                      "• Contact bot managers for real money authorization\n"
                      "• Practice with fake currency while waiting for authorization",
                inline=False
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        try:
            address = await casino_system.generate_deposit_address(self.user_id, "btc")
            
            embed = discord.Embed(
                title="₿ Bitcoin Deposit",
                description="Send Bitcoin to this address:",
                color=0xf7931a
            )
            embed.add_field(
                name="Deposit Address",
                value=f"`{address}`",
                inline=False
            )
            embed.add_field(
                name="Important Notes",
                value="• Minimum deposit: 0.0001 BTC\n• Deposits are credited after 3 confirmations\n• Only send Bitcoin to this address",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message("Error generating deposit address.", ephemeral=True)
    
    @discord.ui.button(label="Ξ Ethereum", style=discord.ButtonStyle.primary, custom_id="deposit_eth")
    async def deposit_eth(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only manage your own deposits.", ephemeral=True)
            return
        
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(self.user_id)
        
        if not is_authorized:
            embed = discord.Embed(
                title="❌ Authorization Required",
                description="You must be authorized for real money gambling to deposit cryptocurrency.",
                color=0xff0000
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money gambling\n"
                      "• Contact bot managers for real money authorization\n"
                      "• Practice with fake currency while waiting for authorization",
                inline=False
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        try:
            address = await casino_system.generate_deposit_address(self.user_id, "eth")
            
            embed = discord.Embed(
                title="Ξ Ethereum Deposit",
                description="Send Ethereum to this address:",
                color=0x627eea
            )
            embed.add_field(
                name="Deposit Address",
                value=f"`{address}`",
                inline=False
            )
            embed.add_field(
                name="Important Notes",
                value="• Minimum deposit: 0.001 ETH\n• Deposits are credited after 12 confirmations\n• Only send Ethereum to this address",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message("Error generating deposit address.", ephemeral=True)

class WithdrawView(discord.ui.View):
    """View for cryptocurrency withdrawals"""
    
    def __init__(self, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.user_id = user_id
    
    @discord.ui.button(label="₿ Bitcoin", style=discord.ButtonStyle.danger, custom_id="withdraw_btc")
    async def withdraw_btc(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only manage your own withdrawals.", ephemeral=True)
            return
        
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(self.user_id)
        
        if not is_authorized:
            embed = discord.Embed(
                title="❌ Authorization Required",
                description="You must be authorized for real money gambling to withdraw cryptocurrency.",
                color=0xff0000
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money gambling\n"
                      "• Contact bot managers for real money authorization\n"
                      "• Only authorized users can withdraw real cryptocurrency",
                inline=False
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        modal = WithdrawModal("btc", self.user_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="Ξ Ethereum", style=discord.ButtonStyle.danger, custom_id="withdraw_eth")
    async def withdraw_eth(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only manage your own withdrawals.", ephemeral=True)
            return
        
        # Check if user is authorized for real money gambling
        is_authorized = casino_system.is_user_authorized(self.user_id)
        
        if not is_authorized:
            embed = discord.Embed(
                title="❌ Authorization Required",
                description="You must be authorized for real money gambling to withdraw cryptocurrency.",
                color=0xff0000
            )
            embed.add_field(
                name="What You Can Do",
                value="• Use `/casino` to access fake money gambling\n"
                      "• Contact bot managers for real money authorization\n"
                      "• Only authorized users can withdraw real cryptocurrency",
                inline=False
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        modal = WithdrawModal("eth", self.user_id)
        await interaction.response.send_modal(modal)

class WithdrawModal(discord.ui.Modal):
    """Modal for withdrawal requests"""
    
    def __init__(self, currency: str, user_id: int):
        super().__init__(title=f"{currency.upper()} Withdrawal")
        self.currency = currency
        self.user_id = user_id
        
        self.amount = discord.ui.TextInput(
            label="Withdrawal Amount",
            placeholder=f"Enter {currency.upper()} amount",
            required=True
        )
        self.add_item(self.amount)
        
        self.address = discord.ui.TextInput(
            label="Withdrawal Address",
            placeholder=f"Enter your {currency.upper()} address",
            required=True,
            max_length=100
        )
        self.add_item(self.address)
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.amount.value)
            address = self.address.value.strip()
            
            if amount <= 0:
                await interaction.response.send_message("Amount must be greater than 0.", ephemeral=True)
                return
            
            account = casino_system.get_user_account(self.user_id)
            balance_key = f"{self.currency}_balance"
            
            if account[balance_key] < amount:
                await interaction.response.send_message(
                    f"Insufficient balance. You have {account[balance_key]:.8f} {self.currency.upper()}",
                    ephemeral=True
                )
                return
            
            tx_hash = await casino_system.process_withdrawal(self.user_id, self.currency, amount, address)
            
            embed = discord.Embed(
                title=f"✅ {self.currency.upper()} Withdrawal Initiated",
                color=0x00ff00
            )
            embed.add_field(
                name="Amount",
                value=f"{amount:.8f} {self.currency.upper()}",
                inline=True
            )
            embed.add_field(
                name="Address",
                value=f"`{address}`",
                inline=False
            )
            embed.add_field(
                name="Transaction Hash",
                value=f"`{tx_hash}`",
                inline=False
            )
            embed.add_field(
                name="Status",
                value="⏳ Processing - Please allow 10-30 minutes for completion",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError as e:
            await interaction.response.send_message(f"Error: {str(e)}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message("Error processing withdrawal request.", ephemeral=True)