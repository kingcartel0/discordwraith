import discord
from .currency_config import CurrencyConfig
from discord.ext import commands
from discord import app_commands
import asyncio
import json
import io
import sqlite3
from typing import Optional
from .lootbox_system import LootboxSystem
from .lootbox_views import LootboxOpenView, LootboxManagementView, LootboxHistoryView

# Basic logger for demonstration purposes
import logging
logger = logging.getLogger(__name__)

class LootboxCommands:
    def __init__(self, bot):
        self.bot = bot
        self.lootbox_system = LootboxSystem(bot)
        
        # Role restrictions for specific lootboxes
        self.lootbox_role_restrictions = {
            'CARTEL Noble/Patron Case': [1042932763159974030, 887443375849091163],
            'CARTEL Initiates Case': [1043684407447392287],
            'CARTEL Staff Team Case': [915040622602227724, 1100154831714385954, 1042935274541420634]
        }

    async def check_role_permissions(self, interaction: discord.Interaction, lootbox_name: str) -> bool:
        """Check if user has required roles for specific lootboxes"""
        if not lootbox_name or lootbox_name not in self.lootbox_role_restrictions:
            return True  # No restrictions for other lootboxes
            
        required_roles = self.lootbox_role_restrictions[lootbox_name]
        user_role_ids = [role.id for role in interaction.user.roles] if hasattr(interaction.user, 'roles') else []
        
        # Check if user has any of the required roles
        has_permission = any(role_id in user_role_ids for role_id in required_roles)
        
        if not has_permission:
            if lootbox_name == 'CARTEL Noble/Patron Case':
                required_role_names = "CARTEL Noble or CARTEL Patron"
            elif lootbox_name == 'CARTEL Initiates Case':
                required_role_names = "CARTEL Initiates"
            elif lootbox_name == 'CARTEL Staff Team Case':
                required_role_names = "CARTEL Staff Team"
            else:
                required_role_names = "required roles"
                
            embed = discord.Embed(
                title="🚫 Access Restricted",
                description=f"You need the **{required_role_names}** role to open this lootbox.",
                color=0xFF4444
            )
            embed.add_field(
                name="Available Lootboxes",
                value="Use `/lootbox open` to see lootboxes you can access.",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            return False
            
        return True

    async def check_role_permissions_silent(self, interaction: discord.Interaction, lootbox_name: str) -> bool:
        """Check role permissions without sending error messages"""
        if not lootbox_name or lootbox_name not in self.lootbox_role_restrictions:
            return True  # No restrictions for other lootboxes
            
        required_roles = self.lootbox_role_restrictions[lootbox_name]
        user_role_ids = [role.id for role in interaction.user.roles] if hasattr(interaction.user, 'roles') else []
        
        return any(role_id in user_role_ids for role_id in required_roles)

    async def lootbox(self, interaction: discord.Interaction, action: str, lootbox_name: Optional[str]):
        """Main lootbox command"""
        # IMMEDIATE response to prevent Discord timeout
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=False)
        except Exception as e:
            print(f"Error deferring interaction: {e}")
            return

        # Ensure cache cleaning is started if not already
        try:
            if not self.lootbox_system.cache_clean_started:
                self.lootbox_system.start_cache_cleaning()
        except Exception as e:
            print(f"Cache cleaning start error (non-critical): {e}")

        try:
            if action == "open":
                await self.handle_lootbox_open(interaction, lootbox_name)
            elif action == "manage":
                await self.handle_manage_lootboxes(interaction)
            elif action == "history":
                await self.handle_view_history(interaction)
            elif action == "list":
                await self.handle_list_lootboxes(interaction)
            elif action == "cards":
                await self.handle_prize_cards(interaction)
            elif action == "generate_art":
                await self.handle_generate_card_art(interaction)
            elif action == "delivery":
                await self.handle_prize_delivery(interaction)
            elif action == "view_available": # Added action for viewing available lootboxes
                await self.handle_list_lootboxes(interaction)  # Use existing method
            else:
                # Unknown action
                try:
                    await interaction.followup.send(f"❌ Unknown action: {action}. Available actions: open, manage, history, list, cards, delivery, view_available", ephemeral=True)
                except:
                    pass
        except Exception as e:
            print(f"Error in lootbox command handler: {e}")
            import traceback
            traceback.print_exc()
            # Handle interaction errors gracefully
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(f"❌ An error occurred: {str(e)}", ephemeral=True)
                else:
                    await interaction.followup.send(f"❌ An error occurred: {str(e)}", ephemeral=True)
            except Exception as followup_error:
                print(f"Failed to send error message: {followup_error}")
                pass

    async def handle_lootbox_open(self, interaction: discord.Interaction, lootbox_name: Optional[str], amount: int = 1):
        """Handle opening a lootbox"""
        print(f"DEBUG: handle_lootbox_open called with lootbox_name='{lootbox_name}', guild_id={interaction.guild_id}")
        try:
            # Check if we're in a guild
            if interaction.guild_id is None:
                await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
                return

            if not lootbox_name:
                # Show available lootboxes
                lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)

                if not lootboxes:
                    await interaction.followup.send(
                        "No lootboxes are available in this server!\n"
                        "Ask a bot manager to create some lootboxes first.",
                        ephemeral=True
                    )
                    return

                embed = discord.Embed(
                    title="Available Lootboxes",
                    description="Select a lootbox to open:",
                    color=0xFFD700
                )

                for lootbox in lootboxes:
                    # Check if user has access to this lootbox
                    if not await self.check_role_permissions_silent(interaction, lootbox['name']):
                        continue  # Skip restricted lootboxes
                        
                    # Check user's daily limit
                    opens_today, max_opens = await self.lootbox_system.check_daily_limit(
                        interaction.user.id, interaction.guild_id, lootbox['id']
                    )

                    remaining = max_opens - opens_today
                    status = f"{remaining} left" if remaining > 0 else "❌ Daily limit reached"

                    # Get actual prize count for display
                    try:
                        prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                        actual_prize_count = len(prizes) if prizes else 0
                    except:
                        actual_prize_count = lootbox.get('prize_count', 0)

                    embed.add_field(
                        name=f"{lootbox['name']}",
                        value=f"Cost: {lootbox['cost_amount']:.8f} {lootbox['cost_currency'].upper()}\n"
                          f"Prizes: {actual_prize_count}\n"
                          f"Today: {status}",
                        inline=True
                    )

                embed.set_footer(text="Use: /lootbox open <name> to open a specific lootbox")
                await interaction.edit_original_response(content=None, embed=embed)
                return

            # Find the specific lootbox (case-insensitive)
            lootbox_config = await self.lootbox_system.get_lootbox_config(interaction.guild_id, lootbox_name.strip())

            # Check role restrictions for specific lootboxes
            if not await self.check_role_permissions(interaction, lootbox_name):
                return

            if not lootbox_config:
                await interaction.edit_original_response(
                    content=f"❌ Lootbox '{lootbox_name}' not found!\nUse `/lootbox list` to see available lootboxes."
                )
                return

            # Create the opening interface
            view = LootboxOpenView(self.lootbox_system, lootbox_config, interaction.user)

            # Create attractive lootbox embed
            embed = discord.Embed(
                title=f"{lootbox_config['name']}",
                description=lootbox_config['description'] or "A mysterious lootbox awaits!",
                color=0xFFD700
            )

            # Add lootbox info
            try:
                cost_amount = float(lootbox_config['cost_amount'])
                cost_currency = str(lootbox_config['cost_currency']).upper()
                cost_display = f"{cost_amount:.8f} {cost_currency}"
            except (ValueError, TypeError):
                cost_currency = str(lootbox_config['cost_currency']).upper()
                cost_display = f"{str(lootbox_config['cost_amount'])} {cost_currency}"

            embed.add_field(
                name="💰 Cost",
                value=cost_display,
                inline=True
            )

            # Check daily limit
            opens_today, max_opens = await self.lootbox_system.check_daily_limit(
                interaction.user.id, interaction.guild_id, lootbox_config['id']
            )

            embed.add_field(
                name="📅 Daily Limit",
                value=f"{opens_today}/{max_opens} used",
                inline=True
            )

            # Add prize count with debug info
            print(f"DEBUG: About to call get_lootbox_prizes for ID {lootbox_config['id']} ({lootbox_config['name']})")
            try:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox_config['id'])
                print(f"DEBUG: get_lootbox_prizes returned {len(prizes) if prizes else 0} prizes for lootbox {lootbox_config['id']} ({lootbox_config['name']})")
                if prizes:
                    print(f"DEBUG: First prize: {prizes[0]['name']} ({prizes[0]['rarity']})")
                    print(f"DEBUG: Prize rarities found: {[p['rarity'] for p in prizes]}")
                embed.add_field(
                    name="Prizes",
                    value=f"{len(prizes) if prizes else 0} different prizes",
                    inline=True
                )
            except Exception as prize_error:
                print(f"ERROR: Failed to get prizes for lootbox {lootbox_config['id']}: {prize_error}")
                prizes = []
                embed.add_field(
                    name="Prizes",
                    value="Error loading prizes",
                    inline=True
                )

            # Add rarity breakdown with proper odds display
            if prizes and len(prizes) > 0:
                rarity_counts = {}
                for prize in prizes:
                    rarity_counts[prize['rarity']] = rarity_counts.get(prize['rarity'], 0) + 1

                if rarity_counts:
                    rarity_text = []
                    for rarity in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
                        if rarity in rarity_counts:
                            rarity_info = self.lootbox_system.rarities[rarity]
                            emoji = rarity_info.get('emoji', '⭐')
                            rarity_text.append(f"{emoji} **{rarity_info['name']}**: {rarity_counts[rarity]} prizes ({rarity_info['chance']}% drop rate)")

                    if rarity_text:
                        embed.add_field(
                            name="🎯 Drop Rates & Prize Distribution",
                            value="\n".join(rarity_text),
                            inline=False
                        )
            else:
                print(f"DEBUG: No prizes found for lootbox {lootbox_config['id']}")
                embed.add_field(
                    name="⚠️ Prize Status",
                    value="No prizes configured for this lootbox yet.",
                    inline=False
                )

            # Custom image
            # Only set thumbnail if we have a valid URL
            custom_url = lootbox_config.get('custom_image_url')
            if custom_url and isinstance(custom_url, str) and custom_url.strip():
                try:
                    embed.set_thumbnail(url=custom_url.strip())
                except Exception:
                    # Skip thumbnail if URL is invalid
                    pass
            else:
                # Use fallback thumbnail only if it's a valid URL
                fallback_url = "https://i.ibb.co/gsSdmWb/C1-removebg-preview.png"
                try:
                    embed.set_thumbnail(url=fallback_url)
                except Exception:
                    # Skip thumbnail if fallback fails
                    pass

            # Send the lootbox interface - use edit_original_response instead of followup
            await interaction.edit_original_response(content=None, embed=embed, view=view)

        except Exception as e:
            try:
                await interaction.edit_original_response(content=f"❌ Error opening lootbox: {str(e)}")
            except:
                pass

    async def handle_manage_lootboxes(self, interaction: discord.Interaction):
        """Handle lootbox management (bot managers only)"""
        # Check if we're in a guild
        if interaction.guild_id is None:
            await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
            return

        # Check if user is a bot manager
        if not await self.is_bot_manager(interaction.user.id, interaction.guild_id):
            await interaction.followup.send(
                "❌ Only bot managers can manage lootboxes!",
                ephemeral=True
            )
            return

        view = LootboxManagementView(self.lootbox_system, interaction.guild_id)

        embed = discord.Embed(
            title="📦 Lootbox Management",
            description="Manage lootboxes for your server:",
            color=0x00ff00
        )

        # Get current lootbox count
        lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)

        embed.add_field(
            name="Current Status",
            value=f"📦 Active Lootboxes: {len(lootboxes)}\n"
                  f"Management Level: Bot Manager",
            inline=False
        )

        embed.add_field(
            name="🛠️ Available Actions",
            value="📦 **Create Lootbox** - Create a new lootbox\n"
                  "**Manage Prizes** - Add/edit prizes in lootboxes\n"
                  "**View Statistics** - See lootbox usage stats\n"
                  "🗑️ **Delete Lootbox** - Remove a lootbox",
            inline=False
        )

        await interaction.followup.send(embed=embed, view=view, ephemeral=True)

    async def handle_view_history(self, interaction: discord.Interaction):
        """Handle viewing lootbox history"""
        # Check if we're in a guild
        if interaction.guild_id is None:
            await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
            return

        view = LootboxHistoryView(self.lootbox_system, interaction.user.id, interaction.guild_id)

        # Get recent history for preview
        history = await self.lootbox_system.get_user_history(interaction.user.id, interaction.guild_id, 5)

        embed = discord.Embed(
            title="📖 Your Lootbox History",
            description="Your recent lootbox openings:",
            color=0x00ff00
        )

        if history:
            total_spent = sum(entry['cost_paid'] for entry in history)

            embed.add_field(
                name="Quick Stats",
                value=f"🎁 Recent Opens: {len(history)}\n"
                      f"💰 Total Spent: {total_spent:.8f}",
                inline=False
            )

            # Show last few openings
            for i, entry in enumerate(history[:3]):
                rarity_info = self.lootbox_system.rarities.get(entry['rarity'], {'name': 'Unknown'})
                embed.add_field(
                    name=f"#{i+1} {entry['lootbox_name']}",
                    value=f"{entry['prize_name']} ({rarity_info['name']})\n"
                          f"📅 {entry['opened_at'][:16]}",
                    inline=True
                )
        else:
            embed.add_field(
                name="📭 No History",
                value="You haven't opened any lootboxes yet!\n"
                      "Use `/lootbox open` to get started.",
                inline=False
            )

        await interaction.followup.send(embed=embed, view=view, ephemeral=True)

    async def handle_list_lootboxes(self, interaction: discord.Interaction):
        """Handle listing available lootboxes with role-based filtering"""
        if not interaction.guild or not interaction.guild_id:
            await interaction.followup.send("❌ This command can only be used in a server!", ephemeral=True)
            return
        guild_id = interaction.guild_id
        lootboxes = await self.lootbox_system.get_guild_lootboxes(guild_id)
        print(f"DEBUG: Got lootboxes for guild {guild_id}: {type(lootboxes)}, length: {len(lootboxes) if lootboxes else 'None'}")

        # Ensure lootboxes is a list (never None)
        if not lootboxes or not isinstance(lootboxes, list):
            await interaction.followup.send(
                "No lootboxes are available in this server!\n"
                "Ask a bot manager to create some lootboxes first.",
                ephemeral=True
            )
            return

        # Filter lootboxes based on user's role permissions
        accessible_lootboxes = []
        restricted_lootboxes = []
        
        for lootbox in lootboxes:
            # Skip if lootbox is None or doesn't have required fields
            if not lootbox or not isinstance(lootbox, dict):
                continue
            if not all(key in lootbox for key in ['id', 'name', 'cost_amount', 'cost_currency']):
                continue

            # Check if user has access to this lootbox
            if await self.check_role_permissions_silent(interaction, lootbox['name']):
                accessible_lootboxes.append(lootbox)
            else:
                # Add to restricted list with role requirements
                required_roles = await self.get_required_roles_for_lootbox(lootbox)
                lootbox['required_roles_display'] = required_roles
                restricted_lootboxes.append(lootbox)

        # Check if user has access to any lootboxes
        if not accessible_lootboxes:
            embed = discord.Embed(
                title="🔒 No Accessible Lootboxes",
                description="You don't have access to any lootboxes in this server.",
                color=0xFF4444
            )
            if restricted_lootboxes:
                embed.add_field(
                    name="Restricted Lootboxes",
                    value=f"{len(restricted_lootboxes)} lootboxes require special roles to access.",
                    inline=False
                )
                
                # Show what roles are needed for each restricted lootbox
                restrictions_text = []
                for restricted in restricted_lootboxes[:5]:  # Show max 5 to avoid embed limit
                    role_requirements = restricted.get('required_roles_display', 'Unknown roles required')
                    restrictions_text.append(f"**{restricted['name']}**: {role_requirements}")
                
                if restrictions_text:
                    embed.add_field(
                        name="Role Requirements",
                        value="\n".join(restrictions_text),
                        inline=False
                    )
                    
            embed.add_field(
                name="Need Access?",
                value="Contact server admins to get the required roles for lootbox access.",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        description = f"Lootboxes you can access in {interaction.guild.name}:"
        
        # Add restricted lootboxes count to description if any
        if restricted_lootboxes:
            description += f"\n\n🔒 {len(restricted_lootboxes)} additional lootboxes require special roles."
        
        embed = discord.Embed(
            title="Available Lootboxes",
            description=description,
            color=0xFFD700
        )

        # Limit to 24 lootboxes to stay within Discord's 25 field limit (saving 1 for instructions)
        display_lootboxes = accessible_lootboxes[:24]
        
        for lootbox in display_lootboxes:
            # Check user's daily limit
            try:
                opens_today, max_opens = await self.lootbox_system.check_daily_limit(
                    interaction.user.id, interaction.guild_id, lootbox['id']
                )
                if opens_today is not None and max_opens is not None:
                    remaining = max_opens - opens_today
                    status = f"{remaining} left" if remaining > 0 else "❌ Daily limit reached"
                else:
                    status = "Daily limit: Unknown"
            except Exception as e:
                print(f"Error checking daily limit: {e}")
                status = "Daily limit: Unknown"

            try:
                cost_amount = float(lootbox['cost_amount'])
                cost_display = f"{cost_amount:.8f}"
            except (ValueError, TypeError):
                cost_display = str(lootbox['cost_amount'])

            currency_str = str(lootbox['cost_currency']).upper()
            # Get actual prize count for this lootbox
            try:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                actual_prize_count = len(prizes) if prizes else 0
            except:
                actual_prize_count = lootbox.get('prize_count', 0)

            embed.add_field(
                name=f"{lootbox['name']}",
                value=f"Cost: {cost_display} {currency_str}\n"
                      f"Prizes: {actual_prize_count}\n"
                      f"Today: {status}\n"
                      f"📝 {(lootbox.get('description') or 'No description')[:50]}{'...' if len(lootbox.get('description') or '') > 50 else ''}",
                inline=True
            )
            
        # Add info if there are more lootboxes than displayed
        if len(accessible_lootboxes) > 24:
            embed.add_field(
                name="📋 More Available",
                value=f"Showing first 24 of {len(accessible_lootboxes)} available lootboxes.",
                inline=False
            )

        # Add restricted lootboxes section if any exist and user has access to some
        if restricted_lootboxes and accessible_lootboxes:
            embed.add_field(
                name="🔒 Restricted Lootboxes",
                value=f"{len(restricted_lootboxes)} lootboxes require special roles:",
                inline=False
            )
            
            # Show role requirements for restricted lootboxes
            restrictions_text = []
            for restricted in restricted_lootboxes[:3]:  # Show max 3 to avoid embed limit
                role_requirements = restricted.get('required_roles_display', 'Unknown roles required')
                restrictions_text.append(f"• **{restricted['name']}**: {role_requirements}")
            
            if restrictions_text:
                embed.add_field(
                    name="Role Requirements",
                    value="\n".join(restrictions_text),
                    inline=False
                )

        embed.set_footer(text="Use: /lootbox open <name> to open a specific lootbox")
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def handle_prize_delivery(self, interaction: discord.Interaction):
        """Handle prize delivery management"""
        try:
            if not interaction.guild or not interaction.guild_id:
                await interaction.followup.send("❌ This command can only be used in a server!", ephemeral=True)
                return
            # Check if user is a bot manager
            if not await self.is_bot_manager(interaction.user.id, interaction.guild_id):
                await interaction.followup.send(
                    "❌ Only bot managers can manage prize delivery!",
                    ephemeral=True
                )
                return

            from utils.prize_delivery_system import PrizeDeliverySystem
            from utils.prize_delivery_views import PrizeDeliveryManagementView

            prize_delivery = PrizeDeliverySystem(self.bot)
            view = PrizeDeliveryManagementView(prize_delivery, interaction.guild_id)

            embed = discord.Embed(
                title="🎁 Prize Delivery Management",
                description="Manage external prizes, role configurations, and delivery settings",
                color=discord.Color.purple()
            )

            embed.add_field(
                name="🎫 External Prizes",
                value="• Gift cards & codes\n• Discord Nitro gifts\n• Steam/Amazon cards\n• Karuta gems\n• Custom prizes",
                inline=True
            )

            embed.add_field(
                name="🎭 Role Management",
                value="• Automatic role assignment\n• Temporary role duration\n• Role-to-prize mapping\n• Permission controls",
                inline=True
            )

            embed.add_field(
                name="📬 Delivery Features",
                value="• Automatic DM notifications\n• Delivery tracking\n• Failed delivery retry\n• Statistics & monitoring",
                inline=True
            )

            await interaction.followup.send(embed=embed, view=view, ephemeral=True)

        except Exception as e:
            await interaction.followup.send(f"❌ Error loading prize delivery: {e}", ephemeral=True)

    async def handle_prize_cards(self, interaction: discord.Interaction):
        """Handle prize card visualization"""
        try:
            if not interaction.guild or not interaction.guild_id:
                await interaction.followup.send("❌ This command can only be used in a server!", ephemeral=True)
                return
            # Check if user is a bot manager
            if not await self.is_bot_manager(interaction.user.id, interaction.guild_id):
                await interaction.followup.send(
                    "❌ Only bot managers can generate prize cards!",
                    ephemeral=True
                )
                return

            # Get available lootboxes first
            lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)

            if not lootboxes:
                await interaction.followup.send(
                    "No lootboxes are available in this server!\n"
                    "Create a lootbox first using `/lootbox manage`.",
                    ephemeral=True
                )
                return

            # Import prize card generator system
            from .prize_card_generator import PrizeCardGenerator
            
            # Try to import the card views, but provide fallback
            try:
                from .prize_card_views_new import PrizeCardControlView
            except ImportError:
                # Fallback to basic card generation if views not available
                await interaction.followup.send(
                    "❌ Error loading prize cards: Prize card views system not available.\n"
                    "Please make sure you have bot manager permissions and lootboxes are created.",
                    ephemeral=True
                )
                return

            # Create card generator
            card_generator = PrizeCardGenerator()

            # Create view with the new system
            view = PrizeCardControlView(self.lootbox_system, interaction.guild_id, card_generator)
            
            # Update dropdown with actual lootboxes
            await view.update_lootbox_options()

            embed = discord.Embed(
                title="🎴 Prize Card Visualization",
                description="Generate beautiful trading card-style visualizations of your prizes!",
                color=discord.Color.purple()
            )

            embed.add_field(
                name="🎨 Card Features",
                value="• Rarity-based color schemes\n• Game-themed designs\n• Professional card layouts\n• Glow effects for rare items",
                inline=True
            )

            embed.add_field(
                name="Visualization Options",
                value="• Single prize cards\n• Collection galleries\n• Rarity showcases\n• Random card displays",
                inline=True
            )

            embed.add_field(
                name="📋 Available Lootboxes",
                value=f"Found {len(lootboxes)} lootboxes with prizes ready for card generation",
                inline=False
            )

            embed.set_footer(text="Only bot managers can generate prize cards")

            await interaction.followup.send(embed=embed, view=view, ephemeral=True)

        except Exception as e:
            await interaction.followup.send(
                f"❌ Error loading prize cards: {str(e)}\n"
                f"Please make sure you have bot manager permissions and lootboxes are created.",
                ephemeral=True
            )

    async def handle_generate_card_art(self, interaction: discord.Interaction):
        """Handle batch AI card art generation for all prizes"""
        try:
            if interaction.guild_id is None:
                await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
                return

            # Get all lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)
            
            if not lootboxes:
                await interaction.followup.send(
                    "❌ No lootboxes found in this server. Create some lootboxes first!",
                    ephemeral=True
                )
                return

            # Start generating artwork for all prizes
            embed = discord.Embed(
                title="🎨 Generating AI Card Artwork",
                description="Starting batch AI artwork generation for all prize cards...",
                color=discord.Color.blue()
            )
            
            total_prizes = 0
            for lootbox in lootboxes:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                total_prizes += len(prizes) if prizes else 0
            
            embed.add_field(
                name="📊 Generation Stats",
                value=f"• **{len(lootboxes)}** lootboxes\n• **{total_prizes}** total prizes\n• Using **5 AI models** for variety",
                inline=False
            )
            
            embed.set_footer(text="This may take a few minutes for large collections...")
            await interaction.followup.send(embed=embed)

            # Generate artwork for each lootbox
            generated_count = 0
            for lootbox in lootboxes:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                if prizes:
                    artwork_paths = await self.lootbox_system.ai_artwork.generate_artwork_for_all_prizes(
                        interaction.guild_id, lootbox['id'], prizes
                    )
                    generated_count += len(artwork_paths)

            # Send completion message
            completion_embed = discord.Embed(
                title="✅ AI Artwork Generation Complete",
                description=f"Successfully generated **{generated_count}** prize card artworks!",
                color=discord.Color.green()
            )
            
            completion_embed.add_field(
                name="🎨 Features Generated",
                value="• Rarity-based color schemes\n• AI-powered artwork\n• Discord theme integration\n• High-quality card designs",
                inline=False
            )
            
            await interaction.followup.send(embed=completion_embed)

        except Exception as e:
            logger.error(f"❌ Error in handle_generate_card_art: {e}")
            await interaction.followup.send(
                f"❌ Error generating card artwork: {str(e)}",
                ephemeral=True
            )

    async def handle_create_lootbox(self, interaction: discord.Interaction, lootbox_name: str, 
                                  cost: float = 0.0, currency: str = "free", daily_limit: int = 10):
        """Handle creating a new lootbox - ALL LOOTBOXES ARE FREE"""
        try:
            await interaction.response.defer()
            
            # Force all lootboxes to be FREE as requested
            cost = 0.0
            currency = "free"
            
            # Create the lootbox using simple method
            success = await self.lootbox_system.create_lootbox_simple(
                guild_id=interaction.guild_id,
                name=lootbox_name,
                cost_amount=cost,
                cost_currency=currency,
                daily_limit=daily_limit
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Lootbox Created",
                    description=f"Successfully created lootbox **{lootbox_name}**",
                    color=0x00ff00
                )
                embed.add_field(name="💰 Cost", value="**FREE**", inline=True)
                embed.add_field(name="📅 Daily Limit", value=f"{daily_limit} opens per user", inline=True)
                embed.add_field(name="🎁 Note", value="All lootboxes are completely free!", inline=False)
                
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(
                    f"❌ Failed to create lootbox '{lootbox_name}'. It may already exist.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"❌ Error in handle_create_lootbox: {e}")
            await interaction.followup.send(
                "❌ An error occurred while creating the lootbox.",
                ephemeral=True
            )

    async def handle_delete_lootbox(self, interaction: discord.Interaction, lootbox_name: str):
        """Handle deleting a lootbox"""
        try:
            await interaction.response.defer()
            
            # Delete the lootbox using simple method
            success = await self.lootbox_system.delete_lootbox_simple(
                guild_id=interaction.guild_id,
                name=lootbox_name
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Lootbox Deleted",
                    description=f"Successfully deleted lootbox **{lootbox_name}**",
                    color=0xff0000
                )
                
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(
                    f"❌ Failed to delete lootbox '{lootbox_name}'. It may not exist.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"❌ Error in handle_delete_lootbox: {e}")
            await interaction.followup.send(
                "❌ An error occurred while deleting the lootbox.",
                ephemeral=True
            )

    async def get_required_roles_for_lootbox(self, lootbox: dict) -> str:
        """Get formatted string of required roles for a lootbox"""
        try:
            # Check database for role requirements first
            import psycopg2
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT required_role_names, required_role_ids 
                FROM lootbox_configs 
                WHERE id = %s
            ''', (lootbox['id'],))
            
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0]:
                # Parse role names from database
                role_names = [name.strip() for name in result[0].split(',') if name.strip()]
                if role_names:
                    return f"Requires: {', '.join(role_names)}"
            
            # Fallback to name-based role checking for existing lootboxes
            lootbox_name = lootbox.get('name', '').lower()
            
            if 'initiate' in lootbox_name:
                return "Requires: Initiates role"
            elif 'noble' in lootbox_name or 'patron' in lootbox_name:
                return "Requires: Noble or Patron role"
            elif 'staff' in lootbox_name or 'admin' in lootbox_name:
                return "Requires: Staff Team, Admin, or Moderator role"
            else:
                return "Requires special roles"
                
        except Exception as e:
            print(f"Error getting required roles: {e}")
            return "Role requirements unknown"

    async def handle_view_available(self, interaction: discord.Interaction):
        """Handle viewing available lootboxes"""
        try:
            # Don't defer here - it's already been deferred in the main lootbox method

            # Get available lootboxes for this guild using the correct method
            guild_id = interaction.guild_id
            if guild_id is None:
                await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
                return

            lootboxes = await self.lootbox_system.get_guild_lootboxes(guild_id)
            print(f"DEBUG: Got lootboxes for guild {guild_id}: {type(lootboxes)}, length: {len(lootboxes) if lootboxes else 'None'}")

            # Ensure lootboxes is a list (never None)
            if not lootboxes or not isinstance(lootboxes, list):
                embed = discord.Embed(
                    title="📦 No Lootboxes Available",
                    description="There are currently no lootboxes available in this server.\nAsk a bot manager to create some lootboxes first.",
                    color=0xff6b6b
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            # Create embed showing available lootboxes
            embed = discord.Embed(
                title="📦 Available Lootboxes",
                description="Here are the lootboxes you can open:",
                color=0x4ecdc4
            )

            # Limit to 20 lootboxes to prevent Discord field limit error
            for lootbox in lootboxes[:20]:
                # Skip if lootbox is None or doesn't have required fields
                if not lootbox or not isinstance(lootbox, dict):
                    continue
                if not all(key in lootbox for key in ['id', 'name', 'cost_amount', 'cost_currency']):
                    continue

                # Check user's daily limit
                try:
                    opens_today, max_opens = await self.lootbox_system.check_daily_limit(
                        interaction.user.id, guild_id, lootbox['id']
                    )
                    if opens_today is not None and max_opens is not None:
                        remaining = max_opens - opens_today
                        status = f"{remaining} left" if remaining > 0 else "❌ Daily limit reached"
                    else:
                        status = "Daily limit: Unknown"
                except Exception as e:
                    print(f"Error checking daily limit: {e}")
                    status = "Daily limit: Unknown"

                try:
                    cost_amount = float(lootbox['cost_amount'])
                    cost_display = f"{cost_amount:.8f}"
                except (ValueError, TypeError):
                    cost_display = str(lootbox.get('cost_amount', '0'))

                currency_str = str(lootbox.get('cost_currency', 'UNKNOWN')).upper()
                lootbox_name = lootbox.get('name', 'Unknown Lootbox')
                description = lootbox.get('description', 'No description')

                embed.add_field(
                    name=f"📦 {lootbox_name}",
                    value=f"**Cost:** {cost_display} {currency_str}\n"
                          f"**Description:** {description[:50]}{'...' if len(description) > 50 else ''}\n"
                          f"**Today:** {status}",
                    inline=True
                )

            embed.set_footer(text="Use: /lootbox open <name> to open a specific lootbox")
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            print(f"Error viewing available lootboxes: {e}")
            await interaction.followup.send("❌ An error occurred while viewing lootboxes.", ephemeral=True)

    async def lootbox_admin(self, interaction: discord.Interaction):
        """Placeholder for potential future admin commands or a main admin panel"""
        # This function might be used for a more comprehensive admin panel
        # For now, it's a placeholder. The 'manage' action in /lootbox handles
        # the main management tasks for bot managers.
        await interaction.response.send_message("This is the lootbox admin panel. Management options are available via `/lootbox manage`.", ephemeral=True)


    async def lootbox_prizes(self, interaction: discord.Interaction, lootbox_name: str, action: str,
                           prize_name: Optional[str] = None, rarity: Optional[str] = None,
                           prize_type: Optional[str] = None, prize_data: Optional[str] = None):
        """Manage prizes in lootboxes"""
        if not interaction.guild or not interaction.guild_id:
            await interaction.response.send_message("❌ This command can only be used in a server!", ephemeral=True)
            return
        # Check if user is a bot manager
        if not await self.is_bot_manager(interaction.user.id, interaction.guild_id):
            await interaction.response.send_message(
                "❌ Only bot managers can manage lootbox prizes!",
                ephemeral=True
            )
            return

        # Get lootbox config (case-insensitive)
        lootbox_config = await self.lootbox_system.get_lootbox_config(interaction.guild_id, lootbox_name.strip())

        if not lootbox_config:
            await interaction.response.send_message(
                f"❌ Lootbox '{lootbox_name}' not found!",
                ephemeral=True
            )
            return

        if action == "add":
            await self.handle_add_prize(interaction, lootbox_config, prize_name, rarity, prize_type, prize_data)
        elif action == "list":
            await self.handle_list_prizes(interaction, lootbox_config)
        elif action == "remove":
            await self.handle_remove_prize(interaction, lootbox_config, prize_name)

    async def handle_add_prize(self, interaction: discord.Interaction, lootbox_config: dict,
                              prize_name: str, rarity: str, prize_type: str, prize_data: str):
        """Handle adding a prize to a lootbox"""
        if not all([prize_name, rarity, prize_type]):
            await interaction.response.send_message(
                "❌ Missing required parameters: prize_name, rarity, and prize_type are required!",
                ephemeral=True
            )
            return

        # Parse prize data
        try:
            if prize_data:
                prize_value = json.loads(prize_data)
            else:
                # Default prize values based on type
                if prize_type == "currency":
                    prize_value = {"currency": "configured currency", "amount": 0.001}
                elif prize_type == "role":
                    prize_value = {"role_id": 0}
                elif prize_type == "item":
                    prize_value = {"description": "Special item"}
                else:
                    prize_value = {}

        except json.JSONDecodeError:
            await interaction.response.send_message(
                "❌ Invalid prize data format! Use JSON format, e.g., `{\"currency\": \"primary_currency\", \"amount\": 0.001}`",
                ephemeral=True
            )
            return

        try:
            # Add the prize
            prize_id = await self.lootbox_system.add_prize(
                lootbox_config['id'],
                prize_name,
                f"A {rarity} prize from {lootbox_config['name']}",
                rarity,
                prize_type,
                prize_value
            )

            rarity_info = self.lootbox_system.rarities[rarity]

            embed = discord.Embed(
                title="Prize Added Successfully!",
                description=f"Added **{prize_name}** to **{lootbox_config['name']}**",
                color=rarity_info['color']
            )

            embed.add_field(
                name="Prize Details",
                value=f"Name: {prize_name}\n"
                      f"Rarity: {rarity_info['name']} ({rarity_info['chance']}%)\n"
                      f"Type: {prize_type}\n"
                      f"Value: {json.dumps(prize_value, indent=2)}",
                inline=False
            )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            await interaction.response.send_message(f"❌ Error adding prize: {str(e)}", ephemeral=True)

    async def handle_list_prizes(self, interaction: discord.Interaction, lootbox_config: dict):
        """Handle listing prizes in a lootbox"""
        prizes = await self.lootbox_system.get_lootbox_prizes(lootbox_config['id'])

        if not prizes:
            await interaction.response.send_message(
                f"❌ No prizes configured for **{lootbox_config['name']}**!\n"
                "Use `/lootbox-prizes add` to add some prizes.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"Prizes in {lootbox_config['name']}",
            description=f"All {len(prizes)} prizes:",
            color=0xFFD700
        )

        # Group prizes by rarity
        rarity_groups = {}
        for prize in prizes:
            rarity = prize['rarity']
            if rarity not in rarity_groups:
                rarity_groups[rarity] = []
            rarity_groups[rarity].append(prize)

        # Display prizes by rarity (highest to lowest)
        for rarity in ['mythic', 'legendary', 'epic', 'rare', 'uncommon', 'common']:
            if rarity in rarity_groups:
                rarity_info = self.lootbox_system.rarities[rarity]
                prize_list = []

                for prize in rarity_groups[rarity]:
                    prize_value = prize['prize_value']
                    if prize['prize_type'] == 'currency':
                        if isinstance(prize_value, dict):
                            amount = prize_value.get('amount', 0)
                            currency = prize_value.get('currency', 'currency')
                            value_text = f"{amount:.2f} {currency.upper()}"
                        else:
                            value_text = str(prize_value)
                    elif prize['prize_type'] == 'role':
                        if isinstance(prize_value, dict):
                            value_text = f"Role: {prize_value.get('role_name', 'Unknown Role')}"
                        else:
                            value_text = "Role Assignment"
                    elif prize['prize_type'] == 'item':
                        if isinstance(prize_value, dict):
                            value_text = prize_value.get('description', 'Special item')
                        else:
                            value_text = "Special Item"
                    else:
                        value_text = "Nothing"

                    prize_list.append(f"• **{prize['name']}** - {value_text}")

                embed.add_field(
                    name=f"{rarity_info['name']} ({rarity_info['chance']}% chance)",
                    value="\n".join(prize_list),
                    inline=False
                )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def handle_remove_prize(self, interaction: discord.Interaction, lootbox_config: dict, prize_name: str):
        """Handle removing a prize from a lootbox"""
        if not prize_name:
            await interaction.response.send_message(
                "❌ Prize name is required to remove a prize!",
                ephemeral=True
            )
            return

        # Find the prize by name
        prizes = await self.lootbox_system.get_lootbox_prizes(lootbox_config['id'])
        prize_to_remove = None

        for prize in prizes:
            if prize['name'].lower() == prize_name.lower():
                prize_to_remove = prize
                break

        if not prize_to_remove:
            await interaction.response.send_message(
                f"❌ Prize '{prize_name}' not found in {lootbox_config['name']}!",
                ephemeral=True
            )
            return

        try:
            # Remove the prize from database
            conn = sqlite3.connect(self.lootbox_system.db_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM lootbox_prizes WHERE id = ?', (prize_to_remove['id'],))
            conn.commit()
            conn.close()

            rarity_info = self.lootbox_system.rarities[prize_to_remove['rarity']]

            embed = discord.Embed(
                title="🗑️ Prize Removed Successfully!",
                description=f"Removed **{prize_to_remove['name']}** from **{lootbox_config['name']}**",
                color=discord.Color.red()
            )

            embed.add_field(
                name="Removed Prize Details",
                value=f"Name: {prize_to_remove['name']}\n"
                      f"Rarity: {rarity_info['name']} ({rarity_info['chance']}%)\n"
                      f"Type: {prize_to_remove['prize_type']}\n"
                      f"Value: {json.dumps(prize_to_remove['prize_value'], indent=2)}",
                inline=False
            )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            await interaction.response.send_message(f"❌ Error removing prize: {str(e)}", ephemeral=True)

    async def is_bot_manager(self, user_id: int, guild_id: int) -> bool:
        """Check if user is a bot manager"""
        # Use the main bot manager function for consistency
        # Assuming 'bot' here refers to the main bot instance accessible globally or passed in
        # If 'bot' is not accessible here, you might need to pass it to the class or use a different mechanism
        try:
            from bot import is_bot_manager as main_is_bot_manager
            if main_is_bot_manager(user_id):
                return True
        except ImportError:
            logger.warning("Could not import 'is_bot_manager' from 'bot'. Checking roles directly.")

        # Check for bot manager role
        guild = self.bot.get_guild(guild_id)
        if guild:
            member = guild.get_member(user_id)
            if member:
                # Check for admin permissions
                if member.guild_permissions.administrator:
                    return True
                # Check for specific bot manager role
                for role in member.roles:
                    if role.name.lower() in ['bot manager', 'bot-manager', 'manager']:
                        return True
        return False

    async def handle_prize_management(self, interaction: discord.Interaction):
        """Handle prize management for administrators"""
        try:
            # Check if we're in a guild
            if interaction.guild_id is None:
                await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
                return

            # Check if user is a bot manager
            if not await self.is_bot_manager(interaction.user.id, interaction.guild_id):
                await interaction.followup.send("❌ Only bot managers can manage prizes.", ephemeral=True)
                return

            # Get all lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)

            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found. Create a lootbox first.", ephemeral=True)
                return

            embed = discord.Embed(
                title="🎁 Prize Management",
                description="Manage prizes across all your lootboxes:",
                color=0x00ff00
            )

            total_prizes = 0
            for lootbox in lootboxes:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                total_prizes += len(prizes)

                embed.add_field(
                    name=f"📦 {lootbox['name']}",
                    value=f"Prizes: {len(prizes)}\nCost: {lootbox['cost_amount']:.8f} {lootbox['cost_currency'].upper()}",
                    inline=True
                )

            embed.add_field(
                name="📊 Summary",
                value=f"Total Lootboxes: {len(lootboxes)}\nTotal Prizes: {total_prizes}",
                inline=False
            )

            embed.set_footer(text="Use /lootbox manage to access the full management interface")
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            await interaction.followup.send(f"❌ Error managing prizes: {str(e)}", ephemeral=True)

    async def handle_prize_gallery(self, interaction: discord.Interaction):
        """Handle viewing prize gallery"""
        try:
            # Check if we're in a guild
            if interaction.guild_id is None:
                await interaction.followup.send("❌ This command can only be used in a server.", ephemeral=True)
                return

            # Get all lootboxes for this guild
            lootboxes = await self.lootbox_system.get_guild_lootboxes(interaction.guild_id)

            if not lootboxes:
                await interaction.followup.send("❌ No lootboxes found in this server.", ephemeral=True)
                return

            embed = discord.Embed(
                title="🎨 Prize Gallery",
                description="Browse all available prizes in this server:",
                color=0x7289da
            )

            all_prizes = []
            for lootbox in lootboxes:
                prizes = await self.lootbox_system.get_lootbox_prizes(lootbox['id'])
                for prize in prizes:
                    prize['lootbox_name'] = lootbox['name']
                    all_prizes.append(prize)

            # Group prizes by rarity
            rarity_groups = {}
            for prize in all_prizes:
                rarity = prize['rarity']
                if rarity not in rarity_groups:
                    rarity_groups[rarity] = []
                rarity_groups[rarity].append(prize)

            # Display prizes by rarity (highest to lowest)
            for rarity in ['mythic', 'legendary', 'epic', 'rare', 'uncommon', 'common']:
                if rarity in rarity_groups:
                    rarity_info = self.lootbox_system.rarities[rarity]
                    prizes_text = []
                    for prize in rarity_groups[rarity][:3]:  # Show max 3 per rarity
                        prizes_text.append(f"• {prize['name']} ({prize['lootbox_name']})")

                    if len(rarity_groups[rarity]) > 3:
                        prizes_text.append(f"• ... and {len(rarity_groups[rarity]) - 3} more")

                    embed.add_field(
                        name=f"{rarity_info['name']} ({rarity_info['chance']}%)",
                        value="\n".join(prizes_text) if prizes_text else "No prizes",
                        inline=False
                    )

            embed.set_footer(text=f"Total prizes available: {len(all_prizes)}")
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            await interaction.followup.send(f"❌ Error displaying gallery: {str(e)}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(LootboxCommands(bot))
async def setup_lootbox_commands(bot):
    """Register sophisticated lootbox commands with all subcategories"""
    from .lootbox_system import LootboxSystem

    lootbox_system = LootboxSystem(bot)

    @bot.tree.command(name="lootbox", description="🎁 Advanced lootbox system with AI artwork, 6 rarity tiers, and quantum probability")
    @app_commands.describe(
        action="Choose what to do with lootboxes",
        lootbox_name="Specific lootbox to open (optional)",
        amount="Number of boxes to open (1-10)"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="🎁 Open Lootbox", value="open"),
        app_commands.Choice(name="📋 List Available", value="list"),
        app_commands.Choice(name="📊 View History", value="history"),
        app_commands.Choice(name="⚙️ Admin Panel", value="admin"),
        app_commands.Choice(name="🎨 Prize Gallery", value="gallery"),
        app_commands.Choice(name="🎴 Prize Cards", value="cards"),
        app_commands.Choice(name="📬 Prize Delivery", value="delivery"),
        app_commands.Choice(name="🎯 Manage", value="manage"),
        app_commands.Choice(name="✨ View All Available", value="view_available") # Added choice for the new command
    ])
    async def lootbox_command(interaction: discord.Interaction, action: app_commands.Choice[str], lootbox_name: str = None, amount: int = 1):
        """Advanced lootbox system with sophisticated features"""
        commands = LootboxCommands(bot)
        await commands.lootbox(interaction, action.value, lootbox_name)

    return True