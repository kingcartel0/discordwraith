import discord
from .currency_config import CurrencyConfig
import asyncio
import json
import io
from datetime import datetime
from typing import Optional, List

class LootboxOpenView(discord.ui.View):
    def __init__(self, lootbox_system, lootbox_config: dict, user: discord.Member):
        super().__init__(timeout=None)  # No timeout for persistent views
        self.lootbox_system = lootbox_system
        self.lootbox_config = lootbox_config
        self.user = user
        self.is_opening = False

        # Currency configuration for unified currency system
        self.currency_config = CurrencyConfig()

        # Add the view to the bot's persistent views
        if hasattr(lootbox_system, 'bot'):
            lootbox_system.bot.add_view(self)

    @discord.ui.button(label="[OPEN] Open Lootbox", style=discord.ButtonStyle.primary, custom_id="lootbox_open_button")
    async def open_lootbox(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"DEBUG: Lootbox button clicked by user {interaction.user.id}")

        # IMMEDIATE response within 3 seconds to prevent Discord timeout
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
                print(f"DEBUG: Interaction deferred successfully")
        except discord.InteractionResponded:
            # Interaction already responded, use followup
            print(f"DEBUG: Interaction already responded")
            pass
        except discord.NotFound:
            # Interaction expired or invalid
            print(f"DEBUG: Interaction not found - expired or invalid")
            return
        except Exception as e:
            print(f"DEBUG: Error deferring interaction: {e}")
            return

        # Quick user validation
        if interaction.user.id != self.user.id:
            try:
                await interaction.followup.send("This lootbox can only be opened by the user who requested it!", ephemeral=True)
            except:
                pass
            return

        if self.is_opening:
            try:
                await interaction.followup.send("Please wait for the current opening to finish!", ephemeral=True)
            except:
                pass
            return

        self.is_opening = True

        # Perform opening in background task to avoid blocking
        try:
            print(f"DEBUG: Starting perform_opening for user {interaction.user.id}")
            await self.perform_opening(interaction)
            print(f"DEBUG: perform_opening completed successfully")
        except Exception as e:
            print(f"DEBUG: Error in perform_opening: {e}")
            try:
                await interaction.followup.send(f"Error opening lootbox: {str(e)}", ephemeral=True)
            except:
                pass
        finally:
            self.is_opening = False

    async def perform_opening(self, interaction: discord.Interaction):
        """Perform the lootbox opening with sophisticated animation"""
        try:
            print(f"DEBUG: perform_opening started for user {interaction.user.id}")

            # Force clear Discord cache before opening
            try:
                if hasattr(self.lootbox_system.bot, '_connection') and hasattr(self.lootbox_system.bot._connection, '_messages'):
                    self.lootbox_system.bot._connection._messages.clear()
                if hasattr(self.lootbox_system.bot, 'cached_messages'):
                    self.lootbox_system.bot.cached_messages.clear()
            except:
                pass

            # Send opening message with spinning animation
            opening_embed = discord.Embed(
                title="Opening Lootbox",
                description=f"**{self.user.mention}** is opening a **{self.lootbox_config['name']}** lootbox...\n\nSpinning the wheel...",
                color=0xFFD700
            )
            opening_embed.set_thumbnail(url=self.lootbox_config.get('custom_image_url', 'https://i.ibb.co/gsSdmWb/C1-removebg-preview.png'))

            print(f"DEBUG: Sending opening message...")
            opening_message = await interaction.followup.send(embed=opening_embed, ephemeral=False)
            print(f"DEBUG: Opening message sent successfully")

            # Use the new comprehensive opening system with fallback
            try:
                print(f"DEBUG: Calling lootbox_system.open_lootbox...")
                result = await self.lootbox_system.open_lootbox(
                    self.user.id, interaction.guild_id, self.lootbox_config['id']
                )
                print(f"DEBUG: open_lootbox returned: {result}")

                # Try animated result first, fallback to immediate if it fails
                try:
                    print(f"DEBUG: Attempting animated result...")
                    await self.show_animated_result(interaction, opening_message, result)
                    print(f"DEBUG: Animated result completed successfully")
                except Exception as anim_error:
                    print(f"DEBUG: Animated result failed: {anim_error}, falling back to immediate result")
                    await self.show_immediate_result(interaction, opening_message, result)
                    print(f"DEBUG: Immediate result fallback completed")

            except ValueError as e:
                print(f"DEBUG: ValueError in opening: {e}")
                # Handle expected errors (insufficient balance, daily limit, etc.)
                await opening_message.edit(embed=discord.Embed(
                    title="Cannot Open Lootbox",
                    description=str(e),
                    color=0xFF0000
                ))

        except Exception as e:
            print(f"DEBUG: Exception in perform_opening: {e}")
            await interaction.followup.send(f"An error occurred: {str(e)}", ephemeral=True)
        finally:
            self.is_opening = False

    async def show_immediate_result(self, interaction: discord.Interaction, message: discord.Message, result: dict):
        """Show immediate lootbox result without timeout issues"""
        try:
            # Debug: Check what we got in the result
            print(f"DEBUG: Result data: {result}")

            if not result or 'prize' not in result:
                await message.edit(embed=discord.Embed(
                    title="Error",
                    description="Missing result data - please try again",
                    color=0xFF0000
                ))
                return

            prize = result['prize']
            if not prize:
                await message.edit(embed=discord.Embed(
                    title="Error", 
                    description="Missing prize data - please try again",
                    color=0xFF0000
                ))
                return

            print(f"DEBUG: Prize data: {prize}")

            rarity = self.lootbox_system.rarities.get(prize['rarity'], self.lootbox_system.rarities['common'])

            # Create result embed with rarity colors
            result_embed = discord.Embed(
                title="Lootbox Opened Successfully!",
                description=f"**{self.user.mention}** opened a **{result['lootbox_name']}** lootbox!",
                color=rarity['color']
            )

            # Add prize information
            result_embed.add_field(
                name=f"Prize Won: {prize['name']}",
                value=f"**Rarity:** {rarity['name']}\n**Type:** {prize['prize_type'].title()}",
                inline=False
            )

            # Add prize details based on type
            if prize['prize_type'] == 'currency':
                prize_value = prize['prize_value']
                currency_name = self.currency_config.get_currency_name(interaction.guild_id)
                currency_symbol = '$'  # Text symbol only, no emojis
                result_embed.add_field(
                    name="Currency Awarded",
                    value=f"You received **{currency_symbol} {prize_value['amount']:.8f} {currency_name}**!",
                    inline=True
                )
            elif prize['prize_type'] == 'role':
                prize_value = prize['prize_value']
                result_embed.add_field(
                    name="Role Awarded",
                    value=f"You received the role: **{prize_value.get('role_name', 'Unknown Role')}**!",
                    inline=True
                )
            elif prize['prize_type'] == 'item':
                prize_value = prize['prize_value']
                result_embed.add_field(
                    name="Item Awarded",
                    value=f"You received: **{prize_value.get('item_name', 'Unknown Item')}**!",
                    inline=True
                )
            elif prize['prize_type'] == 'nothing':
                result_embed.add_field(
                    name="Better Luck Next Time",
                    value="You received nothing this time, but keep trying!",
                    inline=True
                )

            # Add remaining opens info
            if 'remaining_opens' in result and result['remaining_opens'] >= 0:
                result_embed.add_field(
                    name="Daily Limit",
                    value=f"Remaining opens today: **{result['remaining_opens']}**",
                    inline=True
                )

            result_embed.set_thumbnail(url=self.lootbox_config.get('custom_image_url', 'https://i.ibb.co/gsSdmWb/C1-removebg-preview.png'))
            result_embed.set_footer(text=f"Cost: {result.get('cost_paid', 0):.8f} {self.currency_config.get_currency_name(interaction.guild_id)}")

            await message.edit(embed=result_embed)

        except Exception as e:
            print(f"DEBUG: Error in show_immediate_result: {e}")
            await message.edit(embed=discord.Embed(
                title="❌ Error",
                description=f"Failed to display result: {str(e)}",
                color=0xFF0000
            ))

    async def show_animated_result(self, interaction: discord.Interaction, message: discord.Message, result: dict):
        """Show the animated lootbox result with sophisticated animations"""
        try:
            print(f"DEBUG: show_animated_result called with result keys: {list(result.keys()) if result else 'None'}")

            # First, show the spinning animation if available
            animation_displayed = False
            if result.get('animation_gif'):
                print(f"DEBUG: Animation_gif exists, checking data type...")
                animation_data = result['animation_gif']
                print(f"DEBUG: Animation data type: {type(animation_data)}")
                
                if isinstance(animation_data, bytes) and len(animation_data) > 0:
                    print(f"DEBUG: Animation_gif is valid bytes data, size: {len(animation_data)} bytes")
                    
                    try:
                        # Create spinning animation embed for full message display
                        spinning_embed = discord.Embed(
                            title=f"🎰 Opening {self.lootbox_config.get('name', 'Lootbox')}",
                            description=f"**{self.user.mention}** is opening a lootbox! 🎯\n\n*Horizontal reel animation playing...*",
                            color=0xFFD700
                        )
                        spinning_embed.set_thumbnail(url=self.lootbox_config.get('custom_image_url', 'https://i.ibb.co/gsSdmWb/C1-removebg-preview.png'))
                        spinning_embed.set_footer(text="🎮 Premium lootbox experience with AI-generated artwork!")

                        # Try Discord attachment first (more reliable)
                        gif_size = len(animation_data)
                        print(f"DEBUG: Animated GIF size: {gif_size/1024/1024:.1f}MB")

                        if gif_size <= 20 * 1024 * 1024:  # 20MB limit
                            try:
                                gif_file = discord.File(
                                    io.BytesIO(animation_data),
                                    filename="lootbox_spinning.gif"
                                )
                                spinning_embed.set_image(url="attachment://lootbox_spinning.gif")
                                await message.edit(embed=spinning_embed, attachments=[gif_file])
                                print(f"DEBUG: Spinning animation displayed via Discord attachment")
                                animation_displayed = True
                            except Exception as attach_error:
                                print(f"DEBUG: Discord attachment failed: {attach_error}")
                                
                                # Try CDN upload as fallback
                                try:
                                    from utils.image_host import ImageHostManager
                                    image_host = ImageHostManager()
                                    cdn_url = await image_host.upload_lootbox_animation(animation_data)
                                    if cdn_url:
                                        spinning_embed.set_image(url=cdn_url)
                                        await message.edit(embed=spinning_embed)
                                        print(f"DEBUG: Spinning animation displayed via CDN")
                                        animation_displayed = True
                                except Exception as cdn_error:
                                    print(f"DEBUG: CDN upload also failed: {cdn_error}")
                        else:
                            print(f"DEBUG: GIF too large ({gif_size/1024/1024:.1f}MB), trying CDN upload")
                            try:
                                from utils.image_host import ImageHostManager
                                image_host = ImageHostManager()
                                cdn_url = await image_host.upload_lootbox_animation(animation_data)
                                if cdn_url:
                                    spinning_embed.set_image(url=cdn_url)
                                    await message.edit(embed=spinning_embed)
                                    print(f"DEBUG: Large GIF displayed via CDN")
                                    animation_displayed = True
                            except Exception as cdn_error:
                                print(f"DEBUG: CDN upload failed for large GIF: {cdn_error}")

                    except Exception as spin_error:
                        print(f"DEBUG: Error showing spinning animation: {spin_error}")
                        import traceback
                        traceback.print_exc()
                else:
                    print(f"DEBUG: Animation_gif is not valid bytes data or is empty")
            else:
                print(f"DEBUG: No animation_gif found in result")

            # Wait for animation to play, then show winner display
            if animation_displayed:
                print(f"DEBUG: Waiting for animation to play for 7 seconds...")
                await asyncio.sleep(7.0)  # Let animation play for 7 seconds
                print(f"DEBUG: Animation complete, now showing winner...")
                
                # Show winner display with screenshot
                await self.show_winner_display(interaction, message, result)
            else:
                print(f"DEBUG: No animation displayed, showing immediate result")
                await self.show_immediate_result(interaction, message, result)

        except Exception as e:
            print(f"DEBUG: Error in show_animated_result: {e}")
            import traceback
            traceback.print_exc()
            await self.show_immediate_result(interaction, message, result)

    async def show_winner_display(self, interaction: discord.Interaction, message: discord.Message, result: dict):
        """Show the winner display with professional gaming stage screenshot"""
        try:
            # Get prize information
            if not result or 'prize' not in result:
                print(f"DEBUG: Missing prize data in result")
                raise ValueError("Missing result data - no prize information found")

            prize = result['prize']
            if not prize:
                print(f"DEBUG: Prize is None or empty")
                raise ValueError("Missing prize data")

            print(f"DEBUG: Prize data: {prize}")
            rarity = self.lootbox_system.rarities.get(prize['rarity'], self.lootbox_system.rarities['common'])

            # Create WINNER display with clear prize information
            winner_embed = discord.Embed(
                title="🏆 LOOTBOX WINNER! 🏆",
                description=f"**{self.user.mention}** won from **{result['lootbox_name']}**!",
                color=rarity['color']
            )

            # Add the prize they won prominently
            winner_embed.add_field(
                name=f"🎁 **{prize['name']}**",
                value=f"**Rarity:** {rarity['name']} ({rarity['chance']}% chance)\n**Description:** {prize['description']}",
                inline=False
            )

            # Add what they actually received
            if prize['prize_type'] == 'currency':
                prize_value = prize['prize_value']
                currency_name = self.currency_config.get_currency_name(interaction.guild_id)
                currency_symbol = '$'
                winner_embed.add_field(
                    name="💰 You Received",
                    value=f"**{currency_symbol} {prize_value['amount']:.8f} {currency_name}**",
                    inline=True
                )
            elif prize['prize_type'] == 'role':
                prize_value = prize['prize_value']
                winner_embed.add_field(
                    name="👑 You Received",
                    value=f"**{prize_value.get('role_name', 'Unknown Role')}** role",
                    inline=True
                )
            elif prize['prize_type'] == 'item':
                prize_value = prize['prize_value']
                winner_embed.add_field(
                    name="🎯 You Received",
                    value=f"**{prize_value.get('item_name', 'Unknown Item')}**",
                    inline=True
                )
            elif prize['prize_type'] == 'gift_card':
                prize_value = prize['prize_value']
                winner_embed.add_field(
                    name="🎁 You Received",
                    value=f"**{prize_value.get('raw_value', 'Gift Card')}**",
                    inline=True
                )
            elif prize['prize_type'] == 'nothing':
                winner_embed.add_field(
                    name="😔 You Received",
                    value="**Nothing** - Better luck next time!",
                    inline=True
                )

            # Add cost and remaining info
            winner_embed.add_field(
                name="💸 Cost",
                value=f"{result['cost_paid']:.8f} {self.currency_config.get_currency_name(interaction.guild_id)}",
                inline=True
            )

            winner_embed.add_field(
                name="🎯 Remaining Today",
                value=f"{result['remaining_opens']} opens left",
                inline=True
            )

            winner_embed.set_footer(text=f"Rarity: {rarity['name']} • Type: {prize['prize_type'].title()}")
            winner_embed.set_thumbnail(url=self.lootbox_config.get('custom_image_url', 'https://i.ibb.co/gsSdmWb/C1-removebg-preview.png'))

            print(f"DEBUG: About to generate winner card screenshot...")
            winner_shown = False

            # Generate the professional gaming stage winner display
            try:
                final_screenshot = await self.lootbox_system.create_final_screenshot(
                    reel_items=[],
                    final_offset=0.0,
                    final_prize=prize,
                    guild_id=interaction.guild_id,
                    lootbox_id=self.lootbox_config.get('id', 0)
                )

                if final_screenshot:
                    print(f"DEBUG: Professional gaming stage screenshot generated successfully")

                    # Try to upload to CDN first
                    try:
                        from utils.image_host import ImageHostManager
                        image_host = ImageHostManager()
                        cdn_url = await image_host.upload_animation(final_screenshot)

                        if cdn_url:
                            winner_embed.set_image(url=cdn_url)
                            await message.edit(content="", embed=winner_embed, attachments=[])
                            print(f"DEBUG: Winner display with screenshot shown via CDN")
                            winner_shown = True
                        else:
                            raise Exception("CDN upload failed")

                    except Exception as cdn_error:
                        print(f"DEBUG: CDN upload failed, trying Discord attachment...")

                        # Try Discord attachment
                        try:
                            screenshot_file = discord.File(
                                io.BytesIO(final_screenshot),
                                filename="winner_display.png"
                            )
                            winner_embed.set_image(url="attachment://winner_display.png")
                            await message.edit(content="", embed=winner_embed, attachments=[screenshot_file])
                            print(f"DEBUG: Winner display with screenshot shown via Discord attachment")
                            winner_shown = True
                        except Exception as attach_error:
                            print(f"DEBUG: Discord attachment failed: {attach_error}")

                else:
                    print(f"DEBUG: Failed to generate final screenshot")

            except Exception as screenshot_error:
                print(f"DEBUG: Error generating winner screenshot: {screenshot_error}")

            # If screenshot failed, show winner embed without image
            if not winner_shown:
                try:
                    await message.edit(content="", embed=winner_embed, attachments=[])
                    print(f"DEBUG: Winner display shown without screenshot")
                    winner_shown = True
                except Exception as fallback_error:
                    print(f"DEBUG: Fallback winner display failed: {fallback_error}")

            if winner_shown:
                print(f"DEBUG: Winner display successfully shown!")
            else:
                print(f"DEBUG: All winner display methods failed!")

        except Exception as e:
            print(f"DEBUG: Error in show_winner_display: {e}")
            # Fallback to immediate result display
            await self.show_immediate_result(interaction, message, result)

            prize = result['prize']
            if not prize:
                print(f"DEBUG: Prize is None or empty")
                raise ValueError("Missing prize data")

            print(f"DEBUG: Prize data: {prize}")
            rarity = self.lootbox_system.rarities.get(prize['rarity'], self.lootbox_system.rarities['common'])

            # Create WINNER display with clear prize information
            winner_embed = discord.Embed(
                title="LOOTBOX WINNER!",
                description=f"**{self.user.mention}** won from **{result['lootbox_name']}**!",
                color=rarity['color']
            )

            # Add the prize they won prominently
            winner_embed.add_field(
                name=f"**{prize['name']}**",
                value=f"**Rarity:** {rarity['name']} ({rarity['chance']}% chance)\n**Description:** {prize['description']}",
                inline=False
            )

            # Add what they actually received
            if prize['prize_type'] == 'currency':
                prize_value = prize['prize_value']
                currency_name = self.currency_config.get_currency_name(interaction.guild_id)
                currency_symbol = '$'  # Text symbol only, no emojis
                winner_embed.add_field(
                    name="You Received",
                    value=f"**{currency_symbol} {prize_value['amount']:.8f} {currency_name}**",
                    inline=True
                )
            elif prize['prize_type'] == 'role':
                prize_value = prize['prize_value']
                winner_embed.add_field(
                    name="You Received",
                    value=f"**{prize_value.get('role_name', 'Unknown Role')}** role",
                    inline=True
                )
            elif prize['prize_type'] == 'item':
                prize_value = prize['prize_value']
                winner_embed.add_field(
                    name="You Received",
                    value=f"**{prize_value.get('item_name', 'Unknown Item')}**",
                    inline=True
                )
            elif prize['prize_type'] == 'nothing':
                winner_embed.add_field(
                    name="You Received",
                    value="**Nothing** - Better luck next time!",
                    inline=True
                )

            # Add cost and remaining info
            winner_embed.add_field(
                name="Cost",
                value=f"{result['cost_paid']:.8f} {self.currency_config.get_currency_name(interaction.guild_id)}",
                inline=True
            )

            winner_embed.add_field(
                name="Remaining Today",
                value=f"{result['remaining_opens']} opens left",
                inline=True
            )

            winner_embed.set_footer(text=f"Rarity: {rarity['name']} • Type: {prize['prize_type'].title()}")
            winner_embed.set_thumbnail(url=self.lootbox_config.get('custom_image_url', 'https://i.ibb.co/gsSdmWb/C1-removebg-preview.png'))

            print(f"DEBUG: About to generate winner card screenshot...")

            print(f"DEBUG: About to show winner display with professional gaming stage...")
            winner_shown = False

            # Generate the professional gaming stage winner display
            try:
                # Use the lootbox system's final screenshot method with stage generator
                final_screenshot = await self.lootbox_system.create_final_screenshot(
                    reel_items=[],  # Not needed for final screenshot
                    final_offset=0.0,  # Not needed for final screenshot
                    final_prize=prize,
                    guild_id=interaction.guild_id,
                    lootbox_id=self.lootbox_config.get('id', 0)
                )

                if final_screenshot:
                    print(f"DEBUG: Professional gaming stage screenshot generated successfully")

                    # Try to upload to CDN first
                    try:
                        from utils.image_host import ImageHostManager
                        image_host = ImageHostManager()
                        cdn_url = await image_host.upload_animation(final_screenshot)

                        if cdn_url:
                            winner_embed.set_image(url=cdn_url)
                            await message.edit(content="", embed=winner_embed, attachments=[])
                            print(f"DEBUG: Winner display with screenshot shown via CDN")
                            winner_shown = True
                        else:
                            raise Exception("CDN upload failed")

                    except Exception as cdn_error:
                        print(f"DEBUG: CDN upload failed, trying Discord attachment...")

                        # Try Discord attachment
                        try:
                            # Ensure final_screenshot is bytes
                            screenshot_data = final_screenshot
                            if isinstance(screenshot_data, str):
                                print(f"DEBUG: Converting string screenshot data to bytes")
                                screenshot_data = screenshot_data.encode('latin-1')
                            
                            winner_file = discord.File(
                                io.BytesIO(screenshot_data),
                                filename="winner_screenshot.png"
                            )
                            winner_embed.set_image(url="attachment://winner_screenshot.png")
                            await message.edit(content="", embed=winner_embed, attachments=[winner_file])
                            print(f"DEBUG: Winner display with screenshot shown via Discord attachment")
                            winner_shown = True
                        except Exception as attach_error:
                            print(f"DEBUG: Discord attachment failed: {attach_error}")

                else:
                    print(f"DEBUG: Final screenshot generation failed - no data returned")

            except Exception as screenshot_error:
                print(f"DEBUG: Final screenshot generation failed: {screenshot_error}")
                import traceback
                traceback.print_exc()

            # Method 2: Fallback to embed only if card failed
            if not winner_shown:
                try:
                    await message.edit(content="", embed=winner_embed, attachments=[])
                    print(f"DEBUG: Winner display shown successfully via embed only")
                    winner_shown = True
                except Exception as embed_error:
                    print(f"DEBUG: Embed display failed: {embed_error}")

                    # Method 3: Text fallback
                    try:
                        prize_text = f"**WINNER!** {self.user.mention} won **{prize['name']}** ({rarity['name']} rarity)!"
                        if prize['prize_type'] == 'currency':
                            prize_value = prize['prize_value']
                            currency_name = self.currency_config.get_currency_name() if hasattr(self.currency_config, 'get_currency_name') else "Currency"
                            prize_text += f"\nReceived: **{prize_value['amount']:.8f} {currency_name}**"
                        prize_text += f"\nRemaining opens: {result['remaining_opens']}"
                        await message.edit(content=prize_text, embed=None, attachments=[])
                        print(f"DEBUG: Winner display shown via text fallback")
                        winner_shown = True
                    except Exception as text_error:
                        print(f"DEBUG: All display methods failed: {text_error}")

            if not winner_shown:
                print(f"DEBUG: CRITICAL - Winner display failed with all methods!")
            else:
                print(f"DEBUG: Winner display successfully shown!")

            print(f"DEBUG: show_animated_result completed successfully")

        except Exception as e:
            print(f"DEBUG: Error in show_animated_result: {e}")
            error_embed = discord.Embed(
                title="❌ Error Displaying Result", 
                description=f"An error occurred while displaying the result: {str(e)}",
                color=0xFF0000
            )
            await message.edit(embed=error_embed)
    async def show_spinning_animation(self, interaction: discord.Interaction, 
                                    final_prize: dict, all_prizes: List[dict]):
        """Show the spinning animation with multiple frames"""
        # Generate animation frames
        frames = await self.lootbox_system.generate_spinning_animation(
            interaction.guild_id, self.lootbox_config, final_prize, all_prizes
        )

        # Show animation frames
        for i, frame_data in enumerate(frames):
            # Create file from frame data
            file = discord.File(io.BytesIO(frame_data), filename=f"spin_frame_{i}.png")

            # Create embed for this frame
            embed = discord.Embed(
                title=f"Opening {self.lootbox_config['name']}",
                description=f"Spinning... ({i+1}/{len(frames)})",
                color=0xFFD700
            )
            embed.set_image(url=f"attachment://spin_frame_{i}.png")

            # Update message with new frame
            try:
                await interaction.edit_original_response(
                    content=f"**{self.user.mention}** is opening a **{self.lootbox_config['name']}** lootbox!",
                    embed=embed,
                    attachments=[file]
                )
            except:
                pass  # Continue animation even if one frame fails

            # Wait between frames for animation effect
            await asyncio.sleep(0.2)

    async def award_prize(self, interaction: discord.Interaction, prize: dict):
        """Award the prize to the user and show final result"""
        # Create result embed
        result_embed = await self.lootbox_system.create_result_embed(
            self.user, self.lootbox_config, prize, self.lootbox_config['cost_amount']
        )

        # Award the actual prize
        prize_value = json.loads(prize['prize_value']) if isinstance(prize['prize_value'], str) else prize['prize_value']

        if prize['prize_type'] == 'currency':
            self.add_user_balance(
                self.user.id, interaction.guild_id, 
                prize_value['currency'], prize_value['amount']
            )

        elif prize['prize_type'] == 'role':
            try:
                role = interaction.guild.get_role(prize_value['role_id'])
                if role:
                    await self.user.add_roles(role)
                    result_embed.add_field(
                        name="Role Awarded",
                        value=f"You now have the {role.mention} role!",
                        inline=False
                    )
            except:
                result_embed.add_field(
                    name="❌ Role Error",
                    value="Could not award the role. Please contact an admin.",
                    inline=False
                )

        # Show final result
        await interaction.edit_original_response(
            content=f"**{self.user.mention}** opened a **{self.lootbox_config['name']}** lootbox!",
            embed=result_embed,
            attachments=[]
        )

    def get_user_balance(self, user_id: int, guild_id: int, currency: str) -> float:
        """Get user's balance for the specified currency"""
        try:
            if currency.startswith('fake_') or currency == 'cartel_dollars':
                # Use fake currency system
                if hasattr(self.lootbox_system.bot, 'fake_currency_system'):
                    wallet = self.lootbox_system.bot.fake_currency_system.get_fake_wallet(user_id, guild_id)
                    # All currencies use the single primary currency
                    return wallet.get('primary_currency', 0.0)
                return 0.0
            else:
                # Use real currency system
                if hasattr(self.lootbox_system.bot, 'casino_system'):
                    balance = self.lootbox_system.bot.casino_system.get_balance(user_id, guild_id)
                    if isinstance(balance, dict):
                        if currency == 'btc':
                            return balance.get('btc', 0.0)
                        elif currency == 'eth':
                            return balance.get('eth', 0.0)
                        else:
                            return balance.get('btc', 0.0) + balance.get('eth', 0.0)
                    elif isinstance(balance, (int, float)):
                        # If balance is a single number, return it for any currency
                        return float(balance)
                    return 0.0
                return 0.0
        except Exception as e:
            print(f"Error getting balance: {e}")
            return 0.0

    def deduct_user_balance(self, user_id: int, guild_id: int, currency: str, amount: float):
        """Deduct amount from user's balance"""
        try:
            if currency.startswith('fake_') or currency == 'cartel_dollars':
                # Use fake currency system
                if hasattr(self.lootbox_system.bot, 'fake_currency_system'):
                    # All currencies use the single primary currency
                    self.lootbox_system.bot.fake_currency_system.subtract_balance(user_id, guild_id, 'primary_currency', amount)
            else:
                # Use real currency system
                if hasattr(self.lootbox_system.bot, 'casino_system'):
                    if currency == 'btc':
                        self.lootbox_system.bot.casino_system.subtract_balance(user_id, guild_id, amount, 0.0)
                    elif currency == 'eth':
                        self.lootbox_system.bot.casino_system.subtract_balance(user_id, guild_id, 0.0, amount)
        except Exception as e:
            print(f"Error deducting balance: {e}")
            # Continue even if deduction fails

    def add_user_balance(self, user_id: int, guild_id: int, currency: str, amount: float):
        """Add amount to user's balance"""
        try:
            if currency.startswith('fake_') or currency == 'cartel_dollars':
                # Use fake currency system
                if hasattr(self.lootbox_system.bot, 'fake_currency_system'):
                    # All currencies use the single primary currency
                    self.lootbox_system.bot.fake_currency_system.add_balance(user_id, guild_id, 'primary_currency', amount)
            else:
                # Use real currency system
                if hasattr(self.lootbox_system.bot, 'casino_system'):
                    if currency == 'btc':
                        self.lootbox_system.bot.casino_system.add_balance(user_id, guild_id, amount, 0.0)
                    elif currency == 'eth':
                        self.lootbox_system.bot.casino_system.add_balance(user_id, guild_id, 0.0, amount)
        except Exception as e:
            print(f"Error adding balance: {e}")
            # Continue even if addition fails

class LootboxManagementView(discord.ui.View):
    def __init__(self, lootbox_system, guild_id: int):
        super().__init__(timeout=None)  # No timeout for persistent views
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id

        # Currency configuration for unified currency system
        self.currency_config = CurrencyConfig()

    @discord.ui.button(label="Create Lootbox", style=discord.ButtonStyle.primary, custom_id="lootbox_create_button")
    async def create_lootbox(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            print(f"DEBUG: Create lootbox button clicked by user {interaction.user.id}")
            if not interaction.response.is_done():
                print("DEBUG: Sending lootbox creation modal")
                modal = CreateLootboxModal(self.lootbox_system, self.guild_id)
                await interaction.response.send_modal(modal)
                print("DEBUG: Modal sent successfully")
        except discord.NotFound:
            # Interaction expired or invalid
            print("DEBUG: Interaction not found (expired)")
            return
        except Exception as e:
            print(f"DEBUG: Error sending modal: {e}")
            import traceback
            traceback.print_exc()
            return

    @discord.ui.button(label="Manage Prizes", style=discord.ButtonStyle.secondary, custom_id="lootbox_manage_prizes_button")
    async def manage_prizes(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                view = LootboxSelectView(self.lootbox_system, self.guild_id, "prizes")
                await view.update_options()
                await interaction.response.send_message("Select a lootbox to manage prizes:", view=view, ephemeral=True)
        except discord.NotFound:
            # Interaction expired or invalid
            return
        except Exception as e:
            print(f"Error managing prizes: {e}")
            return

    @discord.ui.button(label="View Statistics", style=discord.ButtonStyle.secondary, custom_id="lootbox_view_stats_button")
    async def view_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                await self.show_statistics(interaction)
        except discord.NotFound:
            # Interaction expired or invalid
            return
        except Exception as e:
            print(f"Error viewing statistics: {e}")
            return

    @discord.ui.button(label="Delete Lootbox", style=discord.ButtonStyle.danger, custom_id="lootbox_delete_button")
    async def delete_lootbox(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                view = LootboxSelectView(self.lootbox_system, self.guild_id, "delete")
                await view.update_options()
                await interaction.response.send_message("Select a lootbox to delete:", view=view, ephemeral=True)
        except discord.NotFound:
            # Interaction expired or invalid
            return
        except Exception as e:
            print(f"Error deleting lootbox: {e}")
            return

    async def show_statistics(self, interaction: discord.Interaction):
        """Show lootbox statistics for the guild"""
        # Get all lootboxes
        lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)

        if not lootboxes:
            await interaction.response.send_message("No lootboxes configured for this server!", ephemeral=True)
            return

        embed = discord.Embed(
            title="Lootbox Statistics",
            description=f"Statistics for {len(lootboxes)} lootboxes",
            color=0x00ff00
        )

        for lootbox in lootboxes:
            # Get prize count for this lootbox
            try:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                prize_count = len(prizes)
            except Exception as e:
                print(f"Error getting prize count for lootbox {lootbox['id']}: {e}")
                prize_count = 0
            
            currency_name = self.lootbox_system.currency_config.get_primary_currency_name()
            embed.add_field(
                name=f"{lootbox['name']}",
                value=f"Cost: {lootbox['cost_amount']:.8f} {currency_name}\n"
                      f"Prizes: {prize_count}\n"
                      f"Daily Limit: {lootbox['max_daily_opens']}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

class CreateLootboxModal(discord.ui.Modal):
    def __init__(self, lootbox_system, guild_id: int):
        super().__init__(title="Create New Lootbox")
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id

        self.name_input = discord.ui.TextInput(
            label="Lootbox Name",
            placeholder="Enter lootbox name (e.g., 'Common Crate', 'Legendary Box')",
            max_length=50,
            required=True
        )

        self.description_input = discord.ui.TextInput(
            label="Description",
            placeholder="Enter description of this lootbox",
            style=discord.TextStyle.paragraph,
            max_length=200,
            required=False
        )

        self.cost_input = discord.ui.TextInput(
            label="Cost (amount currency)",
            placeholder="0.001 " + self.lootbox_system.currency_config.get_primary_currency_code(),
            max_length=50,
            required=True
        )

        self.daily_limit_input = discord.ui.TextInput(
            label="Daily Open Limit",
            placeholder="10",
            max_length=3,
            required=True
        )

        self.image_url_input = discord.ui.TextInput(
            label="Custom Image URL (optional)",
            placeholder="https://example.com/image.png",
            max_length=200,
            required=False
        )

        self.add_item(self.name_input)
        self.add_item(self.description_input)
        self.add_item(self.cost_input)
        self.add_item(self.daily_limit_input)
        self.add_item(self.image_url_input)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            print(f"DEBUG: Lootbox creation started by user {interaction.user.id}")

            # Check if interaction is still valid
            if interaction.response.is_done():
                print("DEBUG: Interaction already done, returning")
                return

            # Parse cost input
            cost_parts = self.cost_input.value.split()
            if len(cost_parts) != 2:
                print(f"DEBUG: Invalid cost format: {self.cost_input.value}")
                if not interaction.response.is_done():
                    await interaction.response.send_message(f"❌ Invalid cost format! Use format: `0.001 {self.lootbox_system.currency_config.get_primary_currency_code()}`", ephemeral=True)
                return

            cost_amount = float(cost_parts[0])
            cost_currency = cost_parts[1]
            print(f"DEBUG: Parsed cost: {cost_amount} {cost_currency}")

            # Validate currency
            valid_currencies = ['primary_currency', 'cartel_dollars']
            if cost_currency not in valid_currencies:
                print(f"DEBUG: Invalid currency: {cost_currency}")
                if not interaction.response.is_done():
                    await interaction.response.send_message(f"❌ Invalid currency! Use one of: {', '.join(valid_currencies)}", ephemeral=True)
                return

            # Parse daily limit
            daily_limit = int(self.daily_limit_input.value)
            if daily_limit < 1 or daily_limit > 100:
                print(f"DEBUG: Invalid daily limit: {daily_limit}")
                await interaction.response.send_message("❌ Daily limit must be between 1 and 100!", ephemeral=True)
                return

            print(f"DEBUG: Creating lootbox with params: guild_id={self.guild_id}, name={self.name_input.value}, description={self.description_input.value}, creator_id={interaction.user.id}, cost_currency={cost_currency}, cost_amount={cost_amount}, daily_limit={daily_limit}")

            # Create lootbox
            lootbox_id = await self.lootbox_system.create_lootbox(
                self.guild_id,
                self.name_input.value,
                self.description_input.value,
                interaction.user.id,
                cost_currency,
                cost_amount,
                daily_limit,
                self.image_url_input.value or None
            )

            print(f"DEBUG: Lootbox created successfully with ID: {lootbox_id}")

            embed = discord.Embed(
                title="Lootbox Created Successfully!",
                description=f"**{self.name_input.value}** has been created.",
                color=0x00ff00
            )

            currency_name = self.lootbox_system.currency_config.get_primary_currency_name()
            embed.add_field(
                name="Configuration",
                value=f"Cost: {cost_amount:.8f} {currency_name}\n"
                      f"Daily Limit: {daily_limit}\n"
                      f"ID: {lootbox_id}",
                inline=False
            )

            embed.add_field(
                name="Next Steps",
                value="Use the **Manage Prizes** button to add prizes to your lootbox!",
                inline=False
            )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except ValueError as e:
            print(f"DEBUG: ValueError in lootbox creation: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)
        except Exception as e:
            print(f"DEBUG: Exception in lootbox creation: {e}")
            import traceback
            traceback.print_exc()
            if not interaction.response.is_done():
                await interaction.response.send_message(f"❌ An error occurred: {str(e)}", ephemeral=True)

class LootboxSelectView(discord.ui.View):
    def __init__(self, lootbox_system, guild_id: int, action: str):
        super().__init__(timeout=None)  # No timeout for persistent views
        self.lootbox_system = lootbox_system
        self.guild_id = guild_id
        self.action = action

        # Add placeholder select with custom ID
        self.select = discord.ui.Select(placeholder="Select a lootbox...", custom_id=f"lootbox_select_{action}")
        self.select.callback = self.select_callback
        self.add_item(self.select)

    async def select_callback(self, interaction: discord.Interaction):
        if self.select.values[0] == "none":
            await interaction.response.send_message("No lootboxes available!", ephemeral=True)
            return

        lootbox_id = int(self.select.values[0])

        if self.action == "prizes":
            # Get lootbox config
            lootbox_config = await self.lootbox_system.get_lootbox_config_by_id(lootbox_id)
            if not lootbox_config:
                await interaction.response.send_message("Lootbox not found!", ephemeral=True)
                return

            # Show prize management view
            from utils.lootbox_prize_management import PrizeManagementView
            prize_view = PrizeManagementView(self.lootbox_system, self.guild_id, lootbox_id)

            # Get current prizes for display
            prizes = await self.lootbox_system.get_lootbox_prizes(lootbox_id)

            embed = discord.Embed(
                title=f"Prize Management - {lootbox_config['name']}",
                description=f"Manage prizes for this lootbox\n\n**Current Prizes:** {len(prizes)}",
                color=discord.Color.gold()
            )

            if prizes:
                # Show rarity distribution
                rarity_counts = {}
                for prize in prizes:
                    rarity = prize['rarity']
                    rarity_counts[rarity] = rarity_counts.get(rarity, 0) + 1

                rarity_text = []
                for rarity, count in rarity_counts.items():
                    rarity_text.append(f"{rarity.title()}: {count}")

                embed.add_field(
                    name="Rarity Distribution",
                    value="\n".join(rarity_text),
                    inline=False
                )
            else:
                embed.add_field(
                    name="No Prizes Yet",
                    value="Click 'Add Prize' to add your first prize!",
                    inline=False
                )

            await interaction.response.send_message(embed=embed, view=prize_view, ephemeral=True)

        elif self.action == "delete":
            await interaction.response.send_message("Delete functionality coming soon!", ephemeral=True)

    async def update_options(self):
        """Update the select options with current lootboxes"""
        lootboxes = await self.lootbox_system.get_guild_lootboxes(self.guild_id)

        options = []
        for lootbox in lootboxes:
            options.append(discord.SelectOption(
                label=lootbox['name'],
                description=f"Cost: {lootbox['cost_amount']:.8f} {lootbox['cost_currency'].upper()}",
                value=str(lootbox['id'])
            ))

        if options:
            self.select.options = options
        else:
            self.select.options = [discord.SelectOption(
                label="No lootboxes found",
                description="Create a lootbox first",
                value="none"
            )]
            self.select.disabled = True

class LootboxHistoryView(discord.ui.View):
    def __init__(self, lootbox_system, user_id: int, guild_id: int):
        super().__init__(timeout=None)  # No timeout for persistent views
        self.lootbox_system = lootbox_system
        self.user_id = user_id
        self.guild_id = guild_id

    @discord.ui.button(label="View History", style=discord.ButtonStyle.secondary, custom_id="view_history")
    async def view_history(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("You can only view your own history!", ephemeral=True)
            return

        history = await self.lootbox_system.get_user_history(self.user_id, self.guild_id)

        if not history:
            await interaction.response.send_message("You haven't opened any lootboxes yet!", ephemeral=True)
            return

        embed = discord.Embed(
            title="Your Lootbox History",
            description=f"Recent openings (last {len(history)})",
            color=0x00ff00
        )

        for entry in history:
            rarity_info = self.lootbox_system.rarities.get(entry['rarity'], {'name': 'Unknown', 'color': 0x808080})

            embed.add_field(
                name=f"{entry['lootbox_name']}",
                value=f"**{entry['prize_name']}** ({rarity_info['name']})\n"
                      f"Cost: {entry['cost_paid']:.8f}\n"
                      f"{entry['opened_at'][:16]}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)