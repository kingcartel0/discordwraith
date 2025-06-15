import discord
import random
import asyncio
from typing import Optional
from utils.interaction_fixes import safe_button_interaction

class NitroGamblingView(discord.ui.View):
    def __init__(self, nitro_system, casino_system, fake_currency_system):
        super().__init__(timeout=300)
        self.nitro_system = nitro_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
    
    @discord.ui.button(label="🪙 Coinflip Challenge", style=discord.ButtonStyle.primary, emoji="🎲")
    @safe_button_interaction
    async def coinflip_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start a coinflip challenge for Nitro"""
        
        # Check daily limit first
        limit_check = self.nitro_system.check_daily_limit(interaction.user.id, interaction.guild_id, "coinflip")
        if not limit_check["can_play"]:
            attempts = limit_check["attempts_today"]
            reset_time = limit_check["reset_time"]
            await interaction.followup.send(
                f"❌ **Daily Limit Reached!**\n"
                f"You've already played {attempts}/1 coinflip challenge today.\n"
                f"Reset time: `{reset_time}`", 
                ephemeral=True
            )
            return
        
        # Check if there are any gifts available in stock
        gift_count = self.nitro_system.get_gift_count()
        if gift_count == 0:
            await interaction.followup.send("❌ No Nitro gifts available in stock! Bot managers need to add gift links before gambling can begin.", ephemeral=True)
            return
        
        # Verify there's actually an unused gift available
        test_gift = self.nitro_system.get_random_unused_gift()
        if not test_gift:
            await interaction.followup.send("❌ No unused Nitro gifts available in stock! All gifts may have been claimed.", ephemeral=True)
            return
        
        # Get guild settings
        settings = self.nitro_system.get_guild_settings(interaction.guild_id)
        bet_amount = settings['coinflip_cost']
        
        # Check user balance (real money only for Nitro gambling)
        if not self.casino_system.is_user_authorized(interaction.user.id):
            await interaction.followup.send("❌ You must be authorized for real money gambling to participate in Nitro challenges!", ephemeral=True)
            return
        
        user_balance = self.casino_system.get_balance(interaction.user.id)
        btc_balance = user_balance.get('BTC', 0)
        eth_balance = user_balance.get('ETH', 0)
        
        if btc_balance < bet_amount and eth_balance < bet_amount:
            await interaction.followup.send(f"❌ Insufficient balance! You need at least {bet_amount:.6f} BTC or ETH to play.", ephemeral=True)
            return
        
        # Choose currency (prefer BTC)
        currency = "BTC" if btc_balance >= bet_amount else "ETH"
        
        # Calculate USD/EUR values
        conversion = self.nitro_system.calculate_usd_eur_value(bet_amount, currency)
        
        # Create coinflip challenge view
        view = NitroCoinflipView(self.nitro_system, self.casino_system, bet_amount, currency, conversion)
        
        embed = discord.Embed(
            title="🎲 Nitro Coinflip Challenge",
            description=f"**Bet Amount:** {bet_amount:.6f} {currency}\n"
                       f"**USD Value:** ${conversion['usd']:.2f}\n"
                       f"**EUR Value:** €{conversion['eur']:.2f}\n\n"
                       f"**Win:** Get a Discord Nitro gift!\n"
                       f"**Lose:** {settings['punishment_type'].title()} punishment\n\n"
                       f"**Available Gifts:** {gift_count}",
            color=discord.Color.gold()
        )
        embed.set_footer(text="Choose heads or tails to begin the challenge!")
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    
    @discord.ui.button(label="🎯 Number Guess", style=discord.ButtonStyle.secondary, emoji="🔢")
    async def number_guess_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start a number guessing challenge for Nitro"""
        await interaction.response.defer(ephemeral=True)
        
        # Check daily limit first
        limit_check = self.nitro_system.check_daily_limit(interaction.user.id, interaction.guild_id, "number_guess")
        if not limit_check["can_play"]:
            attempts = limit_check["attempts_today"]
            reset_time = limit_check["reset_time"]
            await interaction.followup.send(
                f"❌ **Daily Limit Reached!**\n"
                f"You've already played {attempts}/1 number guess challenge today.\n"
                f"Reset time: `{reset_time}`", 
                ephemeral=True
            )
            return
        
        # Check if there are any gifts available in stock
        gift_count = self.nitro_system.get_gift_count()
        if gift_count == 0:
            await interaction.followup.send("❌ No Nitro gifts available in stock! Bot managers need to add gift links before gambling can begin.", ephemeral=True)
            return
        
        # Verify there's actually an unused gift available
        test_gift = self.nitro_system.get_random_unused_gift()
        if not test_gift:
            await interaction.followup.send("❌ No unused Nitro gifts available in stock! All gifts may have been claimed.", ephemeral=True)
            return
        
        # Get guild settings
        settings = self.nitro_system.get_guild_settings(interaction.guild_id)
        bet_amount = settings['number_guess_cost']
        
        # Check user balance (real money only for Nitro gambling)
        if not self.casino_system.is_user_authorized(interaction.user.id):
            await interaction.followup.send("❌ You must be authorized for real money gambling to participate in Nitro challenges!", ephemeral=True)
            return
        
        user_balance = self.casino_system.get_balance(interaction.user.id)
        btc_balance = user_balance.get('BTC', 0)
        eth_balance = user_balance.get('ETH', 0)
        
        if btc_balance < bet_amount and eth_balance < bet_amount:
            await interaction.followup.send(f"❌ Insufficient balance! You need at least {bet_amount:.6f} BTC or ETH to play.", ephemeral=True)
            return
        
        # Choose currency (prefer BTC)
        currency = "BTC" if btc_balance >= bet_amount else "ETH"
        
        # Calculate USD/EUR values
        conversion = self.nitro_system.calculate_usd_eur_value(bet_amount, currency)
        
        # Create number guess modal
        modal = NumberGuessModal(self.nitro_system, self.casino_system, bet_amount, currency, conversion, settings)
        await interaction.response.send_modal(modal)

class NitroCoinflipView(discord.ui.View):
    def __init__(self, nitro_system, casino_system, bet_amount: float, currency: str, conversion: dict):
        super().__init__(timeout=300)
        self.nitro_system = nitro_system
        self.casino_system = casino_system
        self.bet_amount = bet_amount
        self.currency = currency
        self.conversion = conversion
    
    @discord.ui.button(label="Heads", style=discord.ButtonStyle.primary, emoji="🪙")
    @safe_button_interaction
    async def choose_heads(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose heads"""
        await self.handle_coinflip(interaction, "heads")
    
    @discord.ui.button(label="Tails", style=discord.ButtonStyle.primary, emoji="🪙")
    @safe_button_interaction
    async def choose_tails(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Choose tails"""
        await self.handle_coinflip(interaction, "tails")
    
    async def handle_coinflip(self, interaction: discord.Interaction, choice: str):
        """Handle coinflip logic"""
        await interaction.response.defer()
        
        # Record daily attempt first (before any processing)
        self.nitro_system.record_daily_attempt(interaction.user.id, interaction.guild_id, "coinflip")
        
        # Deduct bet amount first
        success = self.casino_system.deduct_balance(interaction.user.id, self.bet_amount, self.currency)
        if not success:
            await interaction.followup.send("❌ Failed to deduct bet amount!", ephemeral=True)
            return
        
        # Generate random result
        result = random.choice(["heads", "tails"])
        won = choice == result
        
        # Record gambling attempt
        gift_id = None
        if won:
            gift = self.nitro_system.get_random_unused_gift()
            if gift:
                gift_id = gift['id']
                self.nitro_system.mark_gift_as_used(gift_id, interaction.user.id)
        
        record_id = self.nitro_system.record_gambling_attempt(
            interaction.user.id, interaction.guild_id, "coinflip",
            self.bet_amount, self.currency, choice, result, won, gift_id
        )
        
        # Create result embed
        embed = discord.Embed(
            title="🎲 Coinflip Result",
            color=discord.Color.green() if won else discord.Color.red()
        )
        
        embed.add_field(
            name="🪙 Coinflip",
            value=f"**Your Choice:** {choice.title()}\n**Result:** {result.title()}",
            inline=False
        )
        
        embed.add_field(
            name="💰 Bet Details",
            value=f"**Amount:** {self.bet_amount:.6f} {self.currency}\n"
                  f"**USD Value:** ${self.conversion['usd']:.2f}\n"
                  f"**EUR Value:** €{self.conversion['eur']:.2f}",
            inline=False
        )
        
        if won:
            embed.add_field(
                name="🎉 You Won!",
                value="Check your DMs for your Nitro gift!",
                inline=False
            )
            
            # Send Nitro gift via DM
            if gift:
                try:
                    dm_embed = discord.Embed(
                        title="🎉 Nitro Gift Won!",
                        description=f"Congratulations! You won a Discord Nitro gift!\n\n**Gift Link:** {gift['link']}",
                        color=discord.Color.gold()
                    )
                    await interaction.user.send(embed=dm_embed)
                except:
                    embed.add_field(
                        name="⚠️ DM Failed",
                        value=f"Couldn't send DM. Your gift: {gift['link']}",
                        inline=False
                    )
        else:
            embed.add_field(
                name="❌ You Lost!",
                value="Applying punishment...",
                inline=False
            )
            
            # Apply punishment
            settings = self.nitro_system.get_guild_settings(interaction.guild_id)
            if settings['punishment_enabled']:
                punishment_success = await self.nitro_system.apply_punishment(
                    interaction.guild, interaction.user, 
                    settings['punishment_type'], settings.get('punishment_duration')
                )
                if punishment_success:
                    embed.set_field_at(2, 
                        name="⚖️ Punishment Applied",
                        value=f"{settings['punishment_type'].title()} has been applied.",
                        inline=False
                    )
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.edit_original_response(embed=embed, view=self)
        
        # Send lifecycle event
        await self.send_lifecycle_event(interaction, won, choice, result, gift_id)
    
    async def send_lifecycle_event(self, interaction: discord.Interaction, won: bool, choice: str, result: str, gift_id: Optional[int]):
        """Send lifecycle event to casino events channel"""
        embed = discord.Embed(
            title="🎲 Nitro Coinflip Event",
            color=discord.Color.green() if won else discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(
            name="👤 Player",
            value=f"{interaction.user.mention} ({interaction.user.id})",
            inline=True
        )
        
        embed.add_field(
            name="🎲 Game",
            value=f"**Choice:** {choice.title()}\n**Result:** {result.title()}\n**Outcome:** {'Won' if won else 'Lost'}",
            inline=True
        )
        
        embed.add_field(
            name="💰 Bet",
            value=f"{self.bet_amount:.6f} {self.currency}\n${self.conversion['usd']:.2f} USD\n€{self.conversion['eur']:.2f} EUR",
            inline=True
        )
        
        if won and gift_id:
            embed.add_field(
                name="🎁 Prize",
                value=f"Nitro Gift #{gift_id}\nSent via DM",
                inline=False
            )
        
        await self.nitro_system.send_lifecycle_event(interaction.guild_id, embed)

class NumberGuessModal(discord.ui.Modal):
    def __init__(self, nitro_system, casino_system, bet_amount: float, currency: str, conversion: dict, settings: dict):
        super().__init__(title="🎯 Guess the Number")
        self.nitro_system = nitro_system
        self.casino_system = casino_system
        self.bet_amount = bet_amount
        self.currency = currency
        self.conversion = conversion
        self.settings = settings
        
        self.number_input = discord.ui.TextInput(
            label=f"Guess a number ({settings['number_range_min']}-{settings['number_range_max']})",
            placeholder=f"Enter a number between {settings['number_range_min']} and {settings['number_range_max']}",
            min_length=1,
            max_length=3
        )
        self.add_item(self.number_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Record daily attempt first (before any processing)
        self.nitro_system.record_daily_attempt(interaction.user.id, interaction.guild_id, "number_guess")
        
        try:
            user_guess = int(self.number_input.value)
            if user_guess < self.settings['number_range_min'] or user_guess > self.settings['number_range_max']:
                await interaction.followup.send(
                    f"❌ Number must be between {self.settings['number_range_min']} and {self.settings['number_range_max']}!",
                    ephemeral=True
                )
                return
        except ValueError:
            await interaction.followup.send("❌ Please enter a valid number!", ephemeral=True)
            return
        
        # Deduct bet amount first
        success = self.casino_system.deduct_balance(interaction.user.id, self.bet_amount, self.currency)
        if not success:
            await interaction.followup.send("❌ Failed to deduct bet amount!", ephemeral=True)
            return
        
        # Generate random winning number
        winning_number = random.randint(self.settings['number_range_min'], self.settings['number_range_max'])
        won = user_guess == winning_number
        
        # Record gambling attempt
        gift_id = None
        if won:
            gift = self.nitro_system.get_random_unused_gift()
            if gift:
                gift_id = gift['id']
                self.nitro_system.mark_gift_as_used(gift_id, interaction.user.id)
        
        record_id = self.nitro_system.record_gambling_attempt(
            interaction.user.id, interaction.guild_id, "number_guess",
            self.bet_amount, self.currency, str(user_guess), str(winning_number), won, gift_id
        )
        
        # Create result embed
        embed = discord.Embed(
            title="🎯 Number Guess Result",
            color=discord.Color.green() if won else discord.Color.red()
        )
        
        embed.add_field(
            name="🔢 Numbers",
            value=f"**Your Guess:** {user_guess}\n**Winning Number:** {winning_number}\n**Range:** {self.settings['number_range_min']}-{self.settings['number_range_max']}",
            inline=False
        )
        
        embed.add_field(
            name="💰 Bet Details",
            value=f"**Amount:** {self.bet_amount:.6f} {self.currency}\n"
                  f"**USD Value:** ${self.conversion['usd']:.2f}\n"
                  f"**EUR Value:** €{self.conversion['eur']:.2f}",
            inline=False
        )
        
        if won:
            embed.add_field(
                name="🎉 You Won!",
                value="Check your DMs for your Nitro gift!",
                inline=False
            )
            
            # Send Nitro gift via DM
            if gift:
                try:
                    dm_embed = discord.Embed(
                        title="🎉 Nitro Gift Won!",
                        description=f"Congratulations! You won a Discord Nitro gift!\n\n**Gift Link:** {gift['link']}",
                        color=discord.Color.gold()
                    )
                    await interaction.user.send(embed=dm_embed)
                except:
                    embed.add_field(
                        name="⚠️ DM Failed",
                        value=f"Couldn't send DM. Your gift: {gift['link']}",
                        inline=False
                    )
        else:
            embed.add_field(
                name="❌ You Lost!",
                value="Applying punishment...",
                inline=False
            )
            
            # Apply punishment
            if self.settings['punishment_enabled']:
                punishment_success = await self.nitro_system.apply_punishment(
                    interaction.guild, interaction.user, 
                    self.settings['punishment_type'], self.settings.get('punishment_duration')
                )
                if punishment_success:
                    embed.set_field_at(2, 
                        name="⚖️ Punishment Applied",
                        value=f"{self.settings['punishment_type'].title()} has been applied.",
                        inline=False
                    )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
        # Send lifecycle event
        await self.send_lifecycle_event(interaction, won, user_guess, winning_number, gift_id)
    
    async def send_lifecycle_event(self, interaction: discord.Interaction, won: bool, user_guess: int, winning_number: int, gift_id: Optional[int]):
        """Send lifecycle event to casino events channel"""
        embed = discord.Embed(
            title="🎯 Nitro Number Guess Event",
            color=discord.Color.green() if won else discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        
        embed.add_field(
            name="👤 Player",
            value=f"{interaction.user.mention} ({interaction.user.id})",
            inline=True
        )
        
        embed.add_field(
            name="🎯 Game",
            value=f"**Guess:** {user_guess}\n**Winning:** {winning_number}\n**Range:** {self.settings['number_range_min']}-{self.settings['number_range_max']}\n**Outcome:** {'Won' if won else 'Lost'}",
            inline=True
        )
        
        embed.add_field(
            name="💰 Bet",
            value=f"{self.bet_amount:.6f} {self.currency}\n${self.conversion['usd']:.2f} USD\n€{self.conversion['eur']:.2f} EUR",
            inline=True
        )
        
        if won and gift_id:
            embed.add_field(
                name="🎁 Prize",
                value=f"Nitro Gift #{gift_id}\nSent via DM",
                inline=False
            )
        
        await self.nitro_system.send_lifecycle_event(interaction.guild_id, embed)

class NitroSettingsView(discord.ui.View):
    def __init__(self, nitro_system, guild_id: int):
        super().__init__(timeout=300)
        self.nitro_system = nitro_system
        self.guild_id = guild_id
    
    @discord.ui.button(label="⚙️ Punishment Settings", style=discord.ButtonStyle.secondary)
    @safe_button_interaction
    async def punishment_settings(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure punishment settings"""
        modal = PunishmentSettingsModal(self.nitro_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="💰 Bet Amounts", style=discord.ButtonStyle.secondary)
    @safe_button_interaction
    async def bet_settings(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure bet amounts"""
        modal = BetSettingsModal(self.nitro_system, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🎯 Number Range", style=discord.ButtonStyle.secondary)
    @safe_button_interaction
    async def range_settings(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Configure number guessing range"""
        modal = RangeSettingsModal(self.nitro_system, self.guild_id)
        await interaction.response.send_modal(modal)

class PunishmentSettingsModal(discord.ui.Modal):
    def __init__(self, nitro_system, guild_id: int):
        super().__init__(title="⚖️ Punishment Settings")
        self.nitro_system = nitro_system
        self.guild_id = guild_id
        
        settings = nitro_system.get_guild_settings(guild_id)
        
        self.enabled = discord.ui.TextInput(
            label="Enable Punishment (true/false)",
            placeholder="true or false",
            default=str(settings['punishment_enabled']).lower(),
            max_length=5
        )
        
        self.punishment_type = discord.ui.TextInput(
            label="Punishment Type",
            placeholder="ban, kick, or timeout",
            default=settings['punishment_type'],
            max_length=10
        )
        
        self.duration = discord.ui.TextInput(
            label="Timeout Duration (minutes, for timeout only)",
            placeholder="60",
            default=str(settings['punishment_duration'] or ''),
            required=False,
            max_length=4
        )
        
        self.add_item(self.enabled)
        self.add_item(self.punishment_type)
        self.add_item(self.duration)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            enabled = self.enabled.value.lower() == 'true'
            punishment_type = self.punishment_type.value.lower()
            
            if punishment_type not in ['ban', 'kick', 'timeout']:
                await interaction.followup.send("❌ Punishment type must be 'ban', 'kick', or 'timeout'!", ephemeral=True)
                return
            
            duration = None
            if self.duration.value:
                duration = int(self.duration.value)
            
            current_settings = self.nitro_system.get_guild_settings(self.guild_id)
            current_settings.update({
                'punishment_enabled': enabled,
                'punishment_type': punishment_type,
                'punishment_duration': duration
            })
            
            success = self.nitro_system.update_guild_settings(self.guild_id, current_settings, interaction.user.id)
            
            if success:
                await interaction.followup.send("✅ Punishment settings updated successfully!", ephemeral=True)
            else:
                await interaction.followup.send("❌ Failed to update settings!", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Invalid duration value!", ephemeral=True)

class BetSettingsModal(discord.ui.Modal):
    def __init__(self, nitro_system, guild_id: int):
        super().__init__(title="💰 Bet Amount Settings")
        self.nitro_system = nitro_system
        self.guild_id = guild_id
        
        settings = nitro_system.get_guild_settings(guild_id)
        
        self.coinflip_cost = discord.ui.TextInput(
            label="Coinflip Bet Amount (BTC/ETH)",
            placeholder="0.01",
            default=str(settings['coinflip_cost']),
            max_length=10
        )
        
        self.number_cost = discord.ui.TextInput(
            label="Number Guess Bet Amount (BTC/ETH)",
            placeholder="0.02",
            default=str(settings['number_guess_cost']),
            max_length=10
        )
        
        self.add_item(self.coinflip_cost)
        self.add_item(self.number_cost)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            coinflip_cost = float(self.coinflip_cost.value)
            number_cost = float(self.number_cost.value)
            
            if coinflip_cost <= 0 or number_cost <= 0:
                await interaction.followup.send("❌ Bet amounts must be greater than 0!", ephemeral=True)
                return
            
            current_settings = self.nitro_system.get_guild_settings(self.guild_id)
            current_settings.update({
                'coinflip_cost': coinflip_cost,
                'number_guess_cost': number_cost
            })
            
            success = self.nitro_system.update_guild_settings(self.guild_id, current_settings, interaction.user.id)
            
            if success:
                await interaction.followup.send("✅ Bet amount settings updated successfully!", ephemeral=True)
            else:
                await interaction.followup.send("❌ Failed to update settings!", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Invalid bet amount values!", ephemeral=True)

class RangeSettingsModal(discord.ui.Modal):
    def __init__(self, nitro_system, guild_id: int):
        super().__init__(title="🎯 Number Range Settings")
        self.nitro_system = nitro_system
        self.guild_id = guild_id
        
        settings = nitro_system.get_guild_settings(guild_id)
        
        self.min_number = discord.ui.TextInput(
            label="Minimum Number",
            placeholder="1",
            default=str(settings['number_range_min']),
            max_length=3
        )
        
        self.max_number = discord.ui.TextInput(
            label="Maximum Number",
            placeholder="10",
            default=str(settings['number_range_max']),
            max_length=3
        )
        
        self.add_item(self.min_number)
        self.add_item(self.max_number)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            min_num = int(self.min_number.value)
            max_num = int(self.max_number.value)
            
            if min_num >= max_num:
                await interaction.followup.send("❌ Minimum number must be less than maximum number!", ephemeral=True)
                return
            
            if min_num < 1 or max_num > 100:
                await interaction.followup.send("❌ Numbers must be between 1 and 100!", ephemeral=True)
                return
            
            current_settings = self.nitro_system.get_guild_settings(self.guild_id)
            current_settings.update({
                'number_range_min': min_num,
                'number_range_max': max_num
            })
            
            success = self.nitro_system.update_guild_settings(self.guild_id, current_settings, interaction.user.id)
            
            if success:
                await interaction.followup.send("✅ Number range settings updated successfully!", ephemeral=True)
            else:
                await interaction.followup.send("❌ Failed to update settings!", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Invalid number values!", ephemeral=True)