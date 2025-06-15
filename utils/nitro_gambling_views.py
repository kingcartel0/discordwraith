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
    async def coinflip_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start a coinflip challenge for Nitro"""
        await interaction.response.defer()
        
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
        
        # Check if user wants to use real money or fake money
        user_balance_real = self.casino_system.get_balance(interaction.user.id, "BTC")
        user_balance_fake = self.fake_currency_system.get_balance(interaction.user.id)
        
        # Determine gambling mode - allow both real and fake money
        use_real_money = False
        if self.casino_system.is_user_authorized(interaction.user.id) and user_balance_real >= bet_amount:
            use_real_money = True
        elif user_balance_fake >= bet_amount:
            use_real_money = False
        else:
            await interaction.followup.send(f"❌ Insufficient balance! Need {bet_amount:.6f} BTC or {bet_amount:.4f} CARTEL Dollars to play.", ephemeral=True)
            return
        
        # Deduct the bet amount from appropriate balance
        if use_real_money:
            # Check real money balance again for safety
            if user_balance_real < bet_amount:
                await interaction.followup.send(f"❌ Insufficient Bitcoin balance! Need {bet_amount:.6f} BTC to play.", ephemeral=True)
                return
            
            # Deduct from real cryptocurrency balance
            self.casino_system.subtract_balance(interaction.user.id, "BTC", bet_amount)
            currency_display = f"{bet_amount:.6f} BTC"
        else:
            # Check fake money balance again for safety
            if user_balance_fake < bet_amount:
                await interaction.followup.send(f"❌ Insufficient CARTEL Dollars balance! Need {bet_amount:.4f} CARTEL Dollars to play.", ephemeral=True)
                return
            
            # Deduct from fake currency balance
            self.fake_currency_system.subtract_balance(interaction.user.id, bet_amount)
            currency_display = f"{bet_amount:.4f} CARTEL Dollars"
        
        # Execute coinflip game
        user_choice = random.choice(["heads", "tails"])
        coin_result = random.choice(["heads", "tails"])
        won = user_choice == coin_result
        
        if won:
            # Player wins - give them a Nitro gift
            gift = self.nitro_system.get_random_unused_gift()
            if gift:
                # Mark gift as used and send to user
                self.nitro_system.mark_gift_used(gift['id'], interaction.user.id)
                
                # Send DM with gift link
                try:
                    dm_embed = discord.Embed(
                        title="🎉 Nitro Coinflip Victory!",
                        description=f"Congratulations! You won Discord Nitro!\n\n**Your Gift Link:**\n{gift['gift_link']}",
                        color=0x5865F2
                    )
                    dm_embed.add_field(name="Coin Result", value=f"🪙 {coin_result.title()}", inline=True)
                    dm_embed.add_field(name="Your Choice", value=f"🎯 {user_choice.title()}", inline=True)
                    dm_embed.add_field(name="Bet Amount", value=currency_display, inline=True)
                    dm_embed.set_footer(text="Redeem this gift link in Discord to claim your Nitro!")
                    
                    await interaction.user.send(embed=dm_embed)
                    dm_status = "✅ Gift sent via DM"
                except:
                    dm_status = "⚠️ Could not send DM - check your privacy settings"
                
                result_embed = discord.Embed(
                    title="🎉 Coinflip Victory!",
                    description=f"**Winner:** {interaction.user.mention}\n**Result:** {coin_result.title()}\n**Your Choice:** {user_choice.title()}\n\n{dm_status}",
                    color=0x00FF00
                )
            else:
                # No gift available - refund bet
                if use_real_money:
                    self.casino_system.add_balance(interaction.user.id, "BTC", bet_amount)
                else:
                    self.fake_currency_system.add_balance(interaction.user.id, bet_amount)
                
                result_embed = discord.Embed(
                    title="⚠️ Gift Unavailable",
                    description=f"You won the coinflip but no gifts are available! Your bet has been refunded.",
                    color=0xFFFF00
                )
        else:
            # Player loses - no refund
            result_embed = discord.Embed(
                title="💸 Coinflip Loss",
                description=f"**Player:** {interaction.user.mention}\n**Result:** {coin_result.title()}\n**Your Choice:** {user_choice.title()}\n\nBetter luck next time!",
                color=0xFF0000
            )
        
        result_embed.add_field(name="Bet Amount", value=currency_display, inline=True)
        result_embed.add_field(name="Game Mode", value="Real Money" if use_real_money else "Practice Mode", inline=True)
        
        # Record daily limit usage
        self.nitro_system.record_daily_play(interaction.user.id, interaction.guild_id, "coinflip")
        
        await interaction.followup.send(embed=result_embed)
    
    @discord.ui.button(label="🎯 Number Guess", style=discord.ButtonStyle.secondary, emoji="🔢")
    async def number_guess_challenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start a number guessing challenge for Nitro"""
        await interaction.response.defer()
        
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
        
        # Check if user wants to use real money or fake money
        user_balance_real = self.casino_system.get_balance(interaction.user.id, "BTC")
        user_balance_fake = self.fake_currency_system.get_balance(interaction.user.id)
        
        # Determine gambling mode - allow both real and fake money
        use_real_money = False
        if self.casino_system.is_user_authorized(interaction.user.id) and user_balance_real >= bet_amount:
            use_real_money = True
        elif user_balance_fake >= bet_amount:
            use_real_money = False
        else:
            await interaction.followup.send(f"❌ Insufficient balance! Need {bet_amount:.6f} BTC or {bet_amount:.4f} CARTEL Dollars to play.", ephemeral=True)
            return
        
        # Deduct the bet amount from appropriate balance
        if use_real_money:
            # Check real money balance again for safety
            if user_balance_real < bet_amount:
                await interaction.followup.send(f"❌ Insufficient Bitcoin balance! Need {bet_amount:.6f} BTC to play.", ephemeral=True)
                return
            
            # Deduct from real cryptocurrency balance
            self.casino_system.subtract_balance(interaction.user.id, "BTC", bet_amount)
            currency_display = f"{bet_amount:.6f} BTC"
        else:
            # Check fake money balance again for safety
            if user_balance_fake < bet_amount:
                await interaction.followup.send(f"❌ Insufficient CARTEL Dollars balance! Need {bet_amount:.4f} CARTEL Dollars to play.", ephemeral=True)
                return
            
            # Deduct from fake currency balance
            self.fake_currency_system.subtract_balance(interaction.user.id, bet_amount)
            currency_display = f"{bet_amount:.4f} CARTEL Dollars"
        
        # Get USD/EUR conversion for display
        conversion = self.nitro_system.calculate_usd_eur_value(bet_amount, "BTC" if use_real_money else "CARTEL")
        
        # Show number guessing modal for user input
        modal = NumberGuessModal(
            self.nitro_system, 
            self.casino_system, 
            self.fake_currency_system,
            bet_amount, 
            "BTC" if use_real_money else "CARTEL", 
            conversion, 
            settings,
            use_real_money,
            interaction.user.id,
            interaction.guild_id
        )
        await interaction.response.send_modal(modal)
        return
        
        if won:
            # Player wins - give them a Nitro gift
            gift = self.nitro_system.get_random_unused_gift()
            if gift:
                # Mark gift as used and send to user
                self.nitro_system.mark_gift_used(gift['id'], interaction.user.id)
                
                # Send DM with gift link
                try:
                    dm_embed = discord.Embed(
                        title="🎉 Number Guess Victory!",
                        description=f"Congratulations! You won Discord Nitro!\n\n**Your Gift Link:**\n{gift['gift_link']}",
                        color=0x5865F2
                    )
                    dm_embed.add_field(name="Winning Number", value=f"🎯 {winning_number}", inline=True)
                    dm_embed.add_field(name="Your Guess", value=f"🔢 {user_guess}", inline=True)
                    dm_embed.add_field(name="Bet Amount", value=currency_display, inline=True)
                    dm_embed.set_footer(text="Redeem this gift link in Discord to claim your Nitro!")
                    
                    await interaction.user.send(embed=dm_embed)
                    dm_status = "✅ Gift sent via DM"
                except:
                    dm_status = "⚠️ Could not send DM - check your privacy settings"
                
                result_embed = discord.Embed(
                    title="🎉 Number Guess Victory!",
                    description=f"**Winner:** {interaction.user.mention}\n**Winning Number:** {winning_number}\n**Your Guess:** {user_guess}\n\n{dm_status}",
                    color=0x00FF00
                )
            else:
                # No gift available - refund bet
                if use_real_money:
                    self.casino_system.add_balance(interaction.user.id, "BTC", bet_amount)
                else:
                    self.fake_currency_system.add_balance(interaction.user.id, bet_amount)
                
                result_embed = discord.Embed(
                    title="⚠️ Gift Unavailable",
                    description=f"You won the number guess but no gifts are available! Your bet has been refunded.",
                    color=0xFFFF00
                )
        else:
            # Player loses - no refund
            result_embed = discord.Embed(
                title="💸 Number Guess Loss",
                description=f"**Player:** {interaction.user.mention}\n**Winning Number:** {winning_number}\n**Your Guess:** {user_guess}\n\nBetter luck next time!",
                color=0xFF0000
            )
        
        result_embed.add_field(name="Bet Amount", value=currency_display, inline=True)
        result_embed.add_field(name="Game Mode", value="Real Money" if use_real_money else "Practice Mode", inline=True)
        
        # Record daily limit usage
        self.nitro_system.record_daily_play(interaction.user.id, interaction.guild_id, "number_guess")
        
        await interaction.followup.send(embed=result_embed)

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
    def __init__(self, nitro_system, casino_system, fake_currency_system, bet_amount: float, currency: str, conversion: dict, settings: dict, use_real_money: bool, user_id: int, guild_id: int):
        super().__init__(title="🎯 Guess the Number")
        self.nitro_system = nitro_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
        self.bet_amount = bet_amount
        self.currency = currency
        self.conversion = conversion
        self.settings = settings
        self.use_real_money = use_real_money
        self.user_id = user_id
        self.guild_id = guild_id
        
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
        self.nitro_system.record_daily_attempt(self.user_id, self.guild_id, "number_guess")
        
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
        
        # Deduct bet amount from appropriate system
        if self.use_real_money:
            # Deduct from real cryptocurrency balance
            current_balance = self.casino_system.get_balance(self.user_id, "BTC")
            if current_balance < self.bet_amount:
                await interaction.followup.send("❌ Insufficient Bitcoin balance!", ephemeral=True)
                return
            self.casino_system.subtract_balance(self.user_id, "BTC", self.bet_amount)
        else:
            # Deduct from fake currency balance
            current_balance = self.fake_currency_system.get_balance(self.user_id)
            if current_balance < self.bet_amount:
                await interaction.followup.send("❌ Insufficient CARTEL Dollars balance!", ephemeral=True)
                return
            self.fake_currency_system.subtract_balance(self.user_id, self.bet_amount)
        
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
            self.user_id, self.guild_id, "number_guess",
            self.bet_amount, "BTC" if self.use_real_money else "CARTEL", str(user_guess), str(winning_number), won, gift_id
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