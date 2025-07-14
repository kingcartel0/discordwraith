import discord
from discord.ext import commands
import random
import asyncio
from .interaction_fixes import safe_button_interaction
from .currency_config import CurrencyConfig

class NitroGamblingView(discord.ui.View):
    def __init__(self, nitro_system, casino_system, fake_currency_system):
        super().__init__(timeout=300)
        self.nitro_system = nitro_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
        self.currency_config = CurrencyConfig()
    
    @discord.ui.button(label="🪙 Play Coinflip", style=discord.ButtonStyle.primary, emoji="🪙")
    async def coinflip_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Check if there are any Nitro gifts available
        gift_count = self.nitro_system.get_gift_count()
        if gift_count == 0:
            await interaction.followup.send("❌ No Discord Nitro gifts available in stock! Please try again later.", ephemeral=True)
            return
        
        # Check daily limits
        limit_check = self.nitro_system.check_daily_limit(interaction.user.id, interaction.guild.id, "coinflip")
        if not limit_check["can_play"]:
            await interaction.followup.send(f"❌ Daily limit reached! You can play again {limit_check['reset_time']}.", ephemeral=True)
            return
        
        # Get guild settings for bet amount
        settings = self.nitro_system.get_guild_settings(interaction.guild.id)
        bet_amount = settings["coinflip_cost"]
        
        # Check both real and fake balances to determine currency mode
        user_balance_real = self.casino_system.get_balance(interaction.user.id).get("btc", 0.0)
        user_balance_fake = self.fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
        
        # Determine which currency to use (prioritize real money if available)
        use_real_money = user_balance_real >= bet_amount
        
        # If neither has enough balance, show error
        if not use_real_money and user_balance_fake < bet_amount:
            await interaction.followup.send(f"❌ Insufficient balance! Need {bet_amount:.6f} BTC or {bet_amount:.4f} self.currency_config.get_primary_currency_name() to play.", ephemeral=True)
            return
        
        # Deduct the bet amount from appropriate balance
        if use_real_money:
            # Check real money balance again for safety
            if user_balance_real < bet_amount:
                await interaction.followup.send(f"❌ Insufficient Bitcoin balance! Need {bet_amount:.6f} BTC to play.", ephemeral=True)
                return
            
            # Deduct from real cryptocurrency balance
            self.casino_system.subtract_balance(interaction.user.id, bet_amount, "btc")
            currency_display = f"{bet_amount:.6f} BTC"
        else:
            # Check fake money balance again for safety
            if user_balance_fake < bet_amount:
                await interaction.followup.send(f"❌ Insufficient self.currency_config.get_primary_currency_name() balance! Need {bet_amount:.4f} self.currency_config.get_primary_currency_name() to play.", ephemeral=True)
                return
            
            # Deduct from fake currency balance
            self.fake_currency_system.subtract_balance(interaction.user.id, interaction.guild.id, "btc", bet_amount, "Nitro coinflip bet")
            currency_display = f"{bet_amount:.4f} self.currency_config.get_primary_currency_name()"
        
        # Execute coinflip game
        user_choice = random.choice(["heads", "tails"])
        coin_result = random.choice(["heads", "tails"])
        won = user_choice == coin_result
        
        if won:
            # Player wins - give them a Nitro gift
            gift = self.nitro_system.get_random_unused_gift()
            if gift:
                self.nitro_system.mark_gift_as_used(gift["id"], interaction.user.id)
                
                # Calculate USD/EUR values
                usd_eur_values = self.nitro_system.calculate_usd_eur_value(bet_amount, "BTC" if use_real_money else "CARTEL")
                
                embed = discord.Embed(
                    title="🎉 NITRO WINNER!",
                    description=f"**{interaction.user.mention} WON!**\n\n"
                               f"🪙 **Coinflip Result:** {coin_result.title()}\n"
                               f"💰 **Bet Amount:** {currency_display}\n"
                               f"💵 **USD Value:** ${usd_eur_values['usd']:.2f}\n"
                               f"💶 **EUR Value:** €{usd_eur_values['eur']:.2f}\n\n"
                               f"🎁 **Prize:** Discord Nitro Gift\n"
                               f"📨 Check your DMs for the gift link!",
                    color=0x00ff00
                )
                
                # Send DM with gift link
                try:
                    dm_embed = discord.Embed(
                        title="🎁 Your Discord Nitro Gift!",
                        description=f"Congratulations! You won a Discord Nitro gift from the coinflip game!\n\n"
                                   f"**Gift Link:** {gift['link']}\n\n"
                                   f"Click the link above to redeem your Discord Nitro!",
                        color=0x5865f2
                    )
                    await interaction.user.send(embed=dm_embed)
                except:
                    embed.add_field(name="⚠️ DM Failed", value="Could not send DM. Check your privacy settings.", inline=False)
                
                # Record gambling attempt
                self.nitro_system.record_gambling_attempt(
                    interaction.user.id, interaction.guild.id, "coinflip", 
                    bet_amount, "BTC" if use_real_money else "CARTEL", 
                    user_choice, coin_result, True, gift["id"]
                )
                
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("❌ Error claiming Nitro gift. Please contact administrators.", ephemeral=True)
        else:
            # Player loses
            usd_eur_values = self.nitro_system.calculate_usd_eur_value(bet_amount, "BTC" if use_real_money else "CARTEL")
            
            embed = discord.Embed(
                title="💸 Better Luck Next Time!",
                description=f"**{interaction.user.mention} Lost**\n\n"
                           f"🪙 **Coinflip Result:** {coin_result.title()}\n"
                           f"💰 **Lost Amount:** {currency_display}\n"
                           f"💵 **USD Value:** ${usd_eur_values['usd']:.2f}\n"
                           f"💶 **EUR Value:** €{usd_eur_values['eur']:.2f}\n\n"
                           f"Try again tomorrow!",
                color=0xff0000
            )
            
            # Record gambling attempt
            self.nitro_system.record_gambling_attempt(
                interaction.user.id, interaction.guild.id, "coinflip", 
                bet_amount, "BTC" if use_real_money else "CARTEL", 
                user_choice, coin_result, False
            )
            
            # Apply punishment if enabled
            settings = self.nitro_system.get_guild_settings(interaction.guild.id)
            if settings["punishment_enabled"]:
                try:
                    await self.nitro_system.apply_punishment(
                        interaction.guild, 
                        interaction.user, 
                        settings["punishment_type"], 
                        settings.get("punishment_duration")
                    )
                    embed.add_field(name="⚖️ Punishment Applied", value=f"Applied {settings['punishment_type']} punishment", inline=False)
                except Exception as e:
                    print(f"Error applying punishment: {e}")
            
            await interaction.followup.send(embed=embed)
        
        # Record daily attempt
        self.nitro_system.record_daily_attempt(interaction.user.id, interaction.guild.id, "coinflip")

    @discord.ui.button(label="🔢 Number Guessing", style=discord.ButtonStyle.secondary, emoji="🔢")
    async def number_guess_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Check if there are any Nitro gifts available
        gift_count = self.nitro_system.get_gift_count()
        if gift_count == 0:
            await interaction.response.send_message("❌ No Discord Nitro gifts available in stock! Please try again later.", ephemeral=True)
            return
        
        # Check daily limits
        limit_check = self.nitro_system.check_daily_limit(interaction.user.id, interaction.guild.id, "number_guess")
        if not limit_check["can_play"]:
            await interaction.response.send_message(f"❌ Daily limit reached! You can play again {limit_check['reset_time']}.", ephemeral=True)
            return
        
        # Get guild settings
        settings = self.nitro_system.get_guild_settings(interaction.guild.id)
        
        # Show number guessing modal
        modal = NumberGuessModal(self.nitro_system, self.casino_system, self.fake_currency_system, settings)
        await interaction.response.send_modal(modal)

class NumberGuessModal(discord.ui.Modal, title="🔢 Number Guessing Game"):
    def __init__(self, nitro_system, casino_system, fake_currency_system, settings):
        super().__init__()
        self.nitro_system = nitro_system
        self.casino_system = casino_system
        self.fake_currency_system = fake_currency_system
        self.settings = settings
    
    number_input = discord.ui.TextInput(
        label=f"Guess a number between 1-10",
        placeholder="Enter your number guess (1-10)",
        required=True,
        max_length=2
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            user_guess = int(self.number_input.value)
            if user_guess < self.settings["number_range_min"] or user_guess > self.settings["number_range_max"]:
                await interaction.followup.send(f"❌ Number must be between {self.settings['number_range_min']} and {self.settings['number_range_max']}!", ephemeral=True)
                return
        except ValueError:
            await interaction.followup.send("❌ Please enter a valid number!", ephemeral=True)
            return
        
        bet_amount = self.settings["number_guess_cost"]
        
        # Check both real and fake balances to determine currency mode
        user_balance_real = self.casino_system.get_balance(interaction.user.id).get("btc", 0.0)
        user_balance_fake = self.fake_currency_system.get_balance(interaction.user.id, interaction.guild.id)
        
        # Determine which currency to use (prioritize real money if available)
        use_real_money = user_balance_real >= bet_amount
        
        # If neither has enough balance, show error
        if not use_real_money and user_balance_fake < bet_amount:
            await interaction.followup.send(f"❌ Insufficient balance! Need {bet_amount:.6f} BTC or {bet_amount:.4f} self.currency_config.get_primary_currency_name() to play.", ephemeral=True)
            return
        
        # Deduct the bet amount from appropriate balance
        if use_real_money:
            # Check real money balance again for safety
            if user_balance_real < bet_amount:
                await interaction.followup.send(f"❌ Insufficient Bitcoin balance! Need {bet_amount:.6f} BTC to play.", ephemeral=True)
                return
            
            # Deduct from real cryptocurrency balance
            self.casino_system.subtract_balance(interaction.user.id, bet_amount, "btc")
            currency_display = f"{bet_amount:.6f} BTC"
        else:
            # Check fake money balance again for safety
            if user_balance_fake < bet_amount:
                await interaction.followup.send(f"❌ Insufficient self.currency_config.get_primary_currency_name() balance! Need {bet_amount:.4f} self.currency_config.get_primary_currency_name() to play.", ephemeral=True)
                return
            
            # Deduct from fake currency balance
            self.fake_currency_system.subtract_balance(interaction.user.id, interaction.guild.id, "btc", bet_amount, "Nitro number guess bet")
            currency_display = f"{bet_amount:.4f} self.currency_config.get_primary_currency_name()"
        
        # Generate winning number
        winning_number = random.randint(self.settings["number_range_min"], self.settings["number_range_max"])
        won = user_guess == winning_number
        
        if won:
            # Player wins - give them a Nitro gift
            gift = self.nitro_system.get_random_unused_gift()
            if gift:
                self.nitro_system.mark_gift_as_used(gift["id"], interaction.user.id)
                
                # Calculate USD/EUR values
                usd_eur_values = self.nitro_system.calculate_usd_eur_value(bet_amount, "BTC" if use_real_money else "CARTEL")
                
                embed = discord.Embed(
                    title="🎉 NITRO WINNER!",
                    description=f"**{interaction.user.mention} WON!**\n\n"
                               f"🔢 **Your Guess:** {user_guess}\n"
                               f"🎯 **Winning Number:** {winning_number}\n"
                               f"💰 **Bet Amount:** {currency_display}\n"
                               f"💵 **USD Value:** ${usd_eur_values['usd']:.2f}\n"
                               f"💶 **EUR Value:** €{usd_eur_values['eur']:.2f}\n\n"
                               f"🎁 **Prize:** Discord Nitro Gift\n"
                               f"📨 Check your DMs for the gift link!",
                    color=0x00ff00
                )
                
                # Send DM with gift link
                try:
                    dm_embed = discord.Embed(
                        title="🎁 Your Discord Nitro Gift!",
                        description=f"Congratulations! You won a Discord Nitro gift from the number guessing game!\n\n"
                                   f"**Gift Link:** {gift['link']}\n\n"
                                   f"Click the link above to redeem your Discord Nitro!",
                        color=0x5865f2
                    )
                    await interaction.user.send(embed=dm_embed)
                except:
                    embed.add_field(name="⚠️ DM Failed", value="Could not send DM. Check your privacy settings.", inline=False)
                
                # Record gambling attempt
                self.nitro_system.record_gambling_attempt(
                    interaction.user.id, interaction.guild.id, "number_guess", 
                    bet_amount, "BTC" if use_real_money else "CARTEL", 
                    str(user_guess), str(winning_number), True, gift["id"]
                )
                
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("❌ Error claiming Nitro gift. Please contact administrators.", ephemeral=True)
        else:
            # Player loses
            usd_eur_values = self.nitro_system.calculate_usd_eur_value(bet_amount, "BTC" if use_real_money else "CARTEL")
            
            embed = discord.Embed(
                title="💸 Better Luck Next Time!",
                description=f"**{interaction.user.mention} Lost**\n\n"
                           f"🔢 **Your Guess:** {user_guess}\n"
                           f"🎯 **Winning Number:** {winning_number}\n"
                           f"💰 **Lost Amount:** {currency_display}\n"
                           f"💵 **USD Value:** ${usd_eur_values['usd']:.2f}\n"
                           f"💶 **EUR Value:** €{usd_eur_values['eur']:.2f}\n\n"
                           f"Try again tomorrow!",
                color=0xff0000
            )
            
            # Record gambling attempt
            self.nitro_system.record_gambling_attempt(
                interaction.user.id, interaction.guild.id, "number_guess", 
                bet_amount, "BTC" if use_real_money else "CARTEL", 
                str(user_guess), str(winning_number), False
            )
            
            # Apply punishment if enabled
            if self.settings["punishment_enabled"]:
                try:
                    await self.nitro_system.apply_punishment(
                        interaction.guild, 
                        interaction.user, 
                        self.settings["punishment_type"], 
                        self.settings.get("punishment_duration")
                    )
                    embed.add_field(name="⚖️ Punishment Applied", value=f"Applied {self.settings['punishment_type']} punishment", inline=False)
                except Exception as e:
                    print(f"Error applying punishment: {e}")
            
            await interaction.followup.send(embed=embed)
        
        # Record daily attempt
        self.nitro_system.record_daily_attempt(interaction.user.id, interaction.guild.id, "number_guess")

class NitroSettingsView(discord.ui.View):
    def __init__(self, nitro_system):
        super().__init__(timeout=300)
        self.nitro_system = nitro_system
    
    @discord.ui.button(label="⚙️ Basic Settings", style=discord.ButtonStyle.secondary, emoji="⚙️")
    async def configure_settings(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = NitroSettingsModal(self.nitro_system, interaction.guild.id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⏱️ Cooldown Settings", style=discord.ButtonStyle.primary, emoji="⏱️")
    async def cooldown_settings(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = NitroCooldownModal(self.nitro_system, interaction.guild.id)
        await interaction.response.send_modal(modal)

class NitroSettingsModal(discord.ui.Modal, title="⚙️ Nitro Gambling Settings"):
    def __init__(self, nitro_system, guild_id):
        super().__init__()
        self.nitro_system = nitro_system
        self.guild_id = guild_id
    
    punishment_enabled = discord.ui.TextInput(
        label="Enable Punishment (true/false)",
        placeholder="true or false",
        required=True,
        max_length=5
    )
    
    punishment_type = discord.ui.TextInput(
        label="Punishment Type",
        placeholder="ban, kick, timeout",
        required=True,
        max_length=10
    )
    
    coinflip_cost = discord.ui.TextInput(
        label="Coinflip Cost (BTC)",
        placeholder="0.01",
        required=True,
        max_length=10
    )
    
    number_guess_cost = discord.ui.TextInput(
        label="Number Guess Cost (BTC)",
        placeholder="0.02",
        required=True,
        max_length=10
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Parse inputs
            punishment_enabled = self.punishment_enabled.value.lower() == "true"
            punishment_type = self.punishment_type.value.lower()
            coinflip_cost = float(self.coinflip_cost.value)
            number_guess_cost = float(self.number_guess_cost.value)
            
            # Validate punishment type
            if punishment_type not in ["ban", "kick", "timeout"]:
                await interaction.followup.send("❌ Invalid punishment type. Use: ban, kick, or timeout", ephemeral=True)
                return
            
            # Update settings
            success = self.nitro_system.update_guild_settings(
                self.guild_id,
                updated_by=interaction.user.id,
                punishment_enabled=punishment_enabled,
                punishment_type=punishment_type,
                coinflip_cost=coinflip_cost,
                number_guess_cost=number_guess_cost
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Settings Updated",
                    description="Nitro gambling settings have been updated successfully!",
                    color=0x00ff00
                )
                embed.add_field(name="Punishment Enabled", value=str(punishment_enabled), inline=True)
                embed.add_field(name="Punishment Type", value=punishment_type.title(), inline=True)
                embed.add_field(name="Coinflip Cost", value=f"{coinflip_cost:.6f} BTC", inline=True)
                embed.add_field(name="Number Guess Cost", value=f"{number_guess_cost:.6f} BTC", inline=True)
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send("❌ Failed to update settings. Please try again.", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Invalid number format. Please check your inputs.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error updating settings: {str(e)}", ephemeral=True)

class NitroCooldownModal(discord.ui.Modal, title="⏱️ Cooldown & Limits Settings"):
    def __init__(self, nitro_system, guild_id):
        super().__init__()
        self.nitro_system = nitro_system
        self.guild_id = guild_id
        
        # Get current settings to pre-fill
        settings = nitro_system.get_guild_settings(guild_id)
    
    coinflip_daily_limit = discord.ui.TextInput(
        label="Coinflip Daily Limit",
        placeholder="1",
        required=True,
        max_length=2
    )
    
    number_guess_daily_limit = discord.ui.TextInput(
        label="Number Guess Daily Limit",
        placeholder="1", 
        required=True,
        max_length=2
    )
    
    cooldown_hours = discord.ui.TextInput(
        label="Cooldown Hours (between attempts)",
        placeholder="24",
        required=True,
        max_length=3
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Parse inputs
            coinflip_limit = int(self.coinflip_daily_limit.value)
            number_guess_limit = int(self.number_guess_daily_limit.value)
            cooldown_hrs = int(self.cooldown_hours.value)
            
            # Validate ranges
            if coinflip_limit < 1 or coinflip_limit > 10:
                await interaction.followup.send("❌ Coinflip daily limit must be between 1-10", ephemeral=True)
                return
            
            if number_guess_limit < 1 or number_guess_limit > 10:
                await interaction.followup.send("❌ Number guess daily limit must be between 1-10", ephemeral=True)
                return
                
            if cooldown_hrs < 1 or cooldown_hrs > 168:  # Max 1 week
                await interaction.followup.send("❌ Cooldown hours must be between 1-168 (1 week)", ephemeral=True)
                return
            
            # Update cooldown settings
            success = self.nitro_system.update_guild_settings(
                self.guild_id,
                updated_by=interaction.user.id,
                coinflip_daily_limit=coinflip_limit,
                number_guess_daily_limit=number_guess_limit,
                cooldown_hours=cooldown_hrs
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Cooldown Settings Updated",
                    description="Nitro gambling cooldown settings have been updated successfully!",
                    color=0x00ff00
                )
                embed.add_field(name="Coinflip Daily Limit", value=str(coinflip_limit), inline=True)
                embed.add_field(name="Number Guess Daily Limit", value=str(number_guess_limit), inline=True)
                embed.add_field(name="Cooldown Period", value=f"{cooldown_hrs} hours", inline=True)
                embed.add_field(name="How It Works", 
                              value=f"Users can play each game {coinflip_limit}/{number_guess_limit} times, "
                                   f"then wait {cooldown_hrs} hours before playing again", 
                              inline=False)
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send("❌ Failed to update cooldown settings. Please try again.", ephemeral=True)
                
        except ValueError:
            await interaction.followup.send("❌ Invalid number format. Please enter whole numbers only.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error updating cooldown settings: {str(e)}", ephemeral=True)