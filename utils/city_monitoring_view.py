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
                    title="👋 Thanks for Stopping By!",
                    description="No problem! Feel free to explore our city updates and come back anytime.",
                    color=0x808080
                )
                embed.add_field(
                    name="🌍 City Monitoring",
                    value="Enjoy our live city updates from around the world. "
                          "Data refreshes every 2 minutes with real-time information.",
                    inline=False
                )
                embed.add_field(
                    name="🔄 Future Interest",
                    value="If you change your mind, just interact with any city embed dropdown again!",
                    inline=False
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
    """View with community interest dropdown and link button for city monitoring embeds"""
    
    def __init__(self):
        super().__init__(timeout=None)
        
        # Add the community interest dropdown
        self.add_item(CommunityInterestSelect())
        
        # Add link button
        link_button = discord.ui.Button(
            label="🔗 Visit Website", 
            style=discord.ButtonStyle.link, 
            url="https://joincartel.org/"
        )
        self.add_item(link_button)
        
        # Open Ticket button is added via decorator below
    
    @discord.ui.button(label="🎫 Open Ticket", style=discord.ButtonStyle.secondary, custom_id="open_ticket_city_embed")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle open ticket button"""
        try:
            embed = discord.Embed(
                title="🎫 Support Ticket",
                description="To open a support ticket, please use one of these methods:",
                color=0x00d4ff
            )
            embed.add_field(
                name="📧 Direct Contact",
                value="Email: wealth@joincartel.org\n"
                      "For immediate assistance with CARTEL services",
                inline=False
            )
            embed.add_field(
                name="💬 Discord Support",
                value="Use the `/ticket` command in any channel or "
                      "contact a staff member directly for help.",
                inline=False
            )
            embed.set_footer(
                text=f"Ticket request from {interaction.user.display_name}",
                icon_url=interaction.user.display_avatar.url if interaction.user.display_avatar else None
            )
            
            # Check if interaction has already been responded to
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            logger.info(f"User {interaction.user.display_name} ({interaction.user.id}) requested ticket support")
            
        except Exception as e:
            logger.error(f"Error in open ticket callback: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ There was an error opening the ticket. Please try contacting us directly at wealth@joincartel.org",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        "❌ There was an error opening the ticket. Please try contacting us directly at wealth@joincartel.org",
                        ephemeral=True
                    )
            except:
                logger.error("Failed to send error message to user")