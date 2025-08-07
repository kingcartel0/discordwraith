import discord
import logging

logger = logging.getLogger(__name__)

class CommunityInterestSelect(discord.ui.Select):
    """Dropdown for community interest on city embeds"""

    def __init__(self):
        # Define the options for the select menu
        options = [
            discord.SelectOption(
                label="🌟 Yes, I'm interested!",
                description="Join our exclusive Star Citizen community",
                value="interested",
                emoji="🌟"
            ),
            discord.SelectOption(
                label="📧 Send me more info",
                description="Get information about our organization",
                value="more_info",
                emoji="📧"
            ),
            discord.SelectOption(
                label="💼 Business partnerships",
                description="Explore business opportunities with CARTEL",
                value="business",
                emoji="💼"
            ),
            discord.SelectOption(
                label="❓ Just browsing",
                description="No immediate interest",
                value="browsing",
                emoji="❓"
            )
        ]

        super().__init__(
            placeholder="Are you interested in joining our community?",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="community_interest_select"
        )

    async def callback(self, interaction: discord.Interaction):
        """Handle dropdown selection"""
        try:
            # Ensure we have a valid interaction
            if not interaction or not hasattr(interaction, 'response'):
                logger.error("Invalid interaction object")
                return

            selected_value = self.values[0] if self.values else None
            if not selected_value:
                logger.error("No value selected in dropdown")
                return

            user = interaction.user

            # Create response embed based on selection
            if selected_value == "interested":
                embed = discord.Embed(
                    title="🌟 Welcome to CARTEL!",
                    description="Thank you for your interest in joining our Star Citizen organization!",
                    color=0x00ff41
                )
                embed.add_field(
                    name="📋 Next Steps",
                    value="• Visit our website: https://joincartel.org/\n"
                          "• Check our recruitment requirements\n"
                          "• Apply through our official channels",
                    inline=False
                )
                embed.add_field(
                    name="📞 Contact Information",
                    value="Email: wealth@joincartel.org\n"
                          "Discord: Use the ticket system for direct contact",
                    inline=False
                )

            elif selected_value == "more_info":
                embed = discord.Embed(
                    title="📧 CARTEL Information Package",
                    description="Here's what you need to know about our organization:",
                    color=0x0099ff
                )
                embed.add_field(
                    name="🏢 About CARTEL",
                    value="Elite Star Citizen organization focused on high-end operations, "
                          "premium experiences, and exclusive community benefits.",
                    inline=False
                )
                embed.add_field(
                    name="🎯 What We Offer",
                    value="• Exclusive access to premium content\n"
                          "• Professional organization structure\n"
                          "• Advanced ship operations and training\n"
                          "• High-value trading and business opportunities",
                    inline=False
                )

            elif selected_value == "business":
                embed = discord.Embed(
                    title="💼 Business Partnership Opportunities",
                    description="Interested in partnering with CARTEL for business ventures?",
                    color=0xff9900
                )
                embed.add_field(
                    name="🤝 Partnership Types",
                    value="• Trading partnerships\n"
                          "• Organization alliances\n"
                          "• Resource sharing agreements\n"
                          "• Joint operations and missions",
                    inline=False
                )
                embed.add_field(
                    name="📨 Business Contact",
                    value="For serious business inquiries, please contact:\n"
                          "**Email:** wealth@joincartel.org\n"
                          "**Subject:** Business Partnership Inquiry",
                    inline=False
                )

            else:  # browsing
                embed = discord.Embed(
                    title="👋 Thanks for Visiting!",
                    description="Feel free to explore our community anytime",
                    color=0x95a5a6
                )
                embed.add_field(
                    name="<:justice:1396447278419542036> You are required to continue following our Rules & Guidelines",
                    value="ɪ · Confidentiality of Conversations\n"
                          "ɪɪ · Prohibition of Screenshots & Recordings\n"
                          "ɪɪɪ · Privacy of Members\n"
                          "ɪᴠ · Media Sharing Restrictions\n"
                          "ᴠ · Screenshare & Voice Confidentiality",
                    inline=True
                )
                embed.add_field(
                    name="🔍 Explore More",
                    value="• Check out our other channels\n"
                          "• Read about our achievements\n"
                          "• See our member roster\n"
                          "• Visit again anytime!",
                    inline=True
                )

            # Add footer with user info
            embed.set_footer(
                text=f"Response from {user.display_name}",
                icon_url=user.display_avatar.url if user.display_avatar else None
            )

            # Check if interaction has already been responded to
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)

            logger.info(f"User {user.display_name} ({user.id}) selected: {selected_value}")

        except Exception as e:
            logger.error(f"Error in community interest callback: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ There was an error processing your selection. Please try again later.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        "❌ There was an error processing your selection. Please try again later.",
                        ephemeral=True
                    )
            except:
                logger.error("Failed to send error message to user")

class CityMonitoringView(discord.ui.View):
    """View with only community interest dropdown for city monitoring embeds"""

    def __init__(self):
        super().__init__(timeout=None)

        # Add only the community interest dropdown
        self.add_item(CommunityInterestSelect())