"""
Parent.gg Discord Commands - Standalone Social Media & RSI Data Collection
Completely separate from SCBot verification system
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional, Dict, Any
from .parent_gg_integration import parent_gg_service
import json

logger = logging.getLogger(__name__)

class ParentGGCommands:
    """Discord commands for Parent.gg integration - separate from SCBot"""
    
    def __init__(self, bot):
        self.bot = bot
        self.parent_gg = parent_gg_service
    
    @app_commands.command(name="parentgg_setup", description="Setup Parent.gg integrations for enhanced data collection")
    @app_commands.describe(api_key="Parent.gg API key from panel.parent.gg")
    async def setup_parent_gg(self, interaction: discord.Interaction, api_key: str = None):
        """Setup Parent.gg integrations"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            if api_key:
                # Store API key securely (in production, use proper secret management)
                self.parent_gg.api_key = api_key
                self.parent_gg.headers['Authorization'] = f'Bearer {api_key}'
            
            # Setup default integrations
            setup_result = await self.parent_gg.setup_default_integrations()
            
            if setup_result.get('success'):
                embed = discord.Embed(
                    title="🔧 Parent.gg Integration Setup Complete",
                    description="Successfully configured Parent.gg integrations for enhanced data collection",
                    color=0x00ff00
                )
                
                integrations = setup_result.get('integrations', {})
                for name, result in integrations.items():
                    status = "✅ Success" if result.get('success') else "❌ Failed"
                    embed.add_field(
                        name=f"Integration: {name.replace('_', ' ').title()}",
                        value=status,
                        inline=True
                    )
                
                embed.add_field(
                    name="Available Commands",
                    value="`/parentgg_profile` - Get enhanced RSI profile\n"
                          "`/parentgg_social` - Scan social media profiles\n"
                          "`/parentgg_verify` - Cross-platform verification\n"
                          "`/parentgg_reputation` - Get reputation score",
                    inline=False
                )
                
            else:
                embed = discord.Embed(
                    title="❌ Parent.gg Setup Failed",
                    description=f"Error: {setup_result.get('error', 'Unknown error')}",
                    color=0xff0000
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in Parent.gg setup: {e}")
            embed = discord.Embed(
                title="❌ Setup Error",
                description=f"Failed to setup Parent.gg integration: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="parentgg_profile", description="Get enhanced RSI profile data via Parent.gg")
    @app_commands.describe(
        rsi_handle="RSI handle to lookup",
        user="Discord user to analyze (optional)"
    )
    async def get_enhanced_profile(self, interaction: discord.Interaction, rsi_handle: str, user: discord.Member = None):
        """Get enhanced RSI profile data using Parent.gg integrations"""
        try:
            await interaction.response.defer()
            
            # Get enhanced profile data
            profile_data = await self.parent_gg.get_rsi_profile_via_integration(rsi_handle)
            
            if not profile_data:
                embed = discord.Embed(
                    title="❌ Profile Not Found",
                    description=f"Could not retrieve profile data for RSI handle: {rsi_handle}",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Create detailed profile embed
            embed = discord.Embed(
                title=f"🚀 Enhanced RSI Profile: {rsi_handle}",
                color=0x00bfff
            )
            
            if profile_data.get('exists'):
                # Basic profile info
                embed.add_field(
                    name="👤 Citizen Information",
                    value=f"**Handle:** {profile_data.get('handle', 'N/A')}\n"
                          f"**Display Name:** {profile_data.get('display_name', 'N/A')}\n"
                          f"**Citizen ID:** {profile_data.get('citizen_id', 'N/A')}\n"
                          f"**Location:** {profile_data.get('location', 'N/A')}",
                    inline=True
                )
                
                # Organization info
                org_data = profile_data.get('organization', {})
                if org_data and org_data.get('name'):
                    embed.add_field(
                        name="🏢 Organization",
                        value=f"**Name:** {org_data.get('name', 'N/A')}\n"
                              f"**SID:** {org_data.get('sid', 'N/A')}\n"
                              f"**Rank:** {org_data.get('rank', 'N/A')}\n"
                              f"**Role:** {org_data.get('role', 'N/A')}",
                        inline=True
                    )
                
                # Fleet and badges
                fleet = profile_data.get('fleet', [])
                badges = profile_data.get('badges', [])
                
                if fleet or badges:
                    fleet_text = f"**Ships:** {len(fleet)} ships" if fleet else "No ships listed"
                    badges_text = f"**Badges:** {len(badges)} badges" if badges else "No badges"
                    
                    embed.add_field(
                        name="🎖️ Achievements",
                        value=f"{fleet_text}\n{badges_text}",
                        inline=True
                    )
                
                # Social links
                social_links = profile_data.get('social_links', {})
                if social_links:
                    social_text = []
                    for platform, link in social_links.items():
                        if link:
                            social_text.append(f"**{platform.title()}:** [Profile]({link})")
                    
                    if social_text:
                        embed.add_field(
                            name="🔗 Social Links",
                            value="\n".join(social_text[:3]),  # Limit to 3
                            inline=False
                        )
                
                # Set avatar and banner
                if profile_data.get('avatar_url'):
                    embed.set_thumbnail(url=profile_data['avatar_url'])
                
                if org_data.get('banner_url'):
                    embed.set_image(url=org_data['banner_url'])
                
            else:
                embed.add_field(
                    name="❌ Profile Not Found",
                    value=f"RSI handle '{rsi_handle}' does not exist or is private",
                    inline=False
                )
            
            embed.set_footer(text=f"Data source: Parent.gg Integration • Requested by {interaction.user.display_name}")
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in enhanced profile lookup: {e}")
            embed = discord.Embed(
                title="❌ Profile Lookup Error",
                description=f"Failed to retrieve profile data: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="parentgg_social", description="Scan social media profiles via Parent.gg")
    @app_commands.describe(
        user="Discord user to scan",
        platforms="Comma-separated platforms (twitter,instagram,youtube,twitch)"
    )
    async def scan_social_media(self, interaction: discord.Interaction, user: discord.Member = None, platforms: str = None):
        """Scan social media profiles using Parent.gg integration"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            target_user = user or interaction.user
            platform_list = platforms.split(',') if platforms else None
            
            # Get social media data
            social_data = await self.parent_gg.get_social_media_profiles_via_integration(
                str(target_user.id), 
                platform_list
            )
            
            if not social_data or not social_data.get('platforms'):
                embed = discord.Embed(
                    title="❌ No Social Media Data",
                    description=f"Could not retrieve social media profiles for {target_user.display_name}",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create social media report embed
            embed = discord.Embed(
                title=f"📱 Social Media Analysis: {target_user.display_name}",
                color=0x1da1f2
            )
            
            platforms_data = social_data.get('platforms', {})
            
            for platform, data in platforms_data.items():
                if data.get('username'):
                    verified_icon = "✅" if data.get('verified') else "❌"
                    
                    platform_info = f"**Username:** {data.get('username')}\n"
                    
                    if data.get('followers') is not None:
                        platform_info += f"**Followers:** {data.get('followers'):,}\n"
                    
                    if data.get('authenticity_score') is not None:
                        platform_info += f"**Authenticity:** {data.get('authenticity_score')}%\n"
                    
                    if data.get('creation_date'):
                        platform_info += f"**Created:** {data.get('creation_date')}\n"
                    
                    embed.add_field(
                        name=f"{verified_icon} {platform.title()}",
                        value=platform_info,
                        inline=True
                    )
            
            # Overall verification score
            verification_score = social_data.get('verification_score', 0)
            authenticity_rating = social_data.get('authenticity_rating', 'unknown')
            
            embed.add_field(
                name="🛡️ Overall Assessment",
                value=f"**Verification Score:** {verification_score}%\n"
                      f"**Authenticity Rating:** {authenticity_rating.title()}",
                inline=False
            )
            
            # Risk indicators
            risk_indicators = social_data.get('risk_indicators', [])
            if risk_indicators:
                risk_text = "\n".join([f"⚠️ {risk}" for risk in risk_indicators[:3]])
                embed.add_field(
                    name="⚠️ Risk Indicators",
                    value=risk_text,
                    inline=False
                )
            
            embed.set_footer(text=f"Data source: Parent.gg Integration • Scan by {interaction.user.display_name}")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in social media scan: {e}")
            embed = discord.Embed(
                title="❌ Social Media Scan Error",
                description=f"Failed to scan social media profiles: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="parentgg_verify", description="Cross-platform verification via Parent.gg")
    @app_commands.describe(
        user="Discord user to verify",
        rsi_handle="RSI handle to cross-verify"
    )
    async def cross_platform_verify(self, interaction: discord.Interaction, user: discord.Member, rsi_handle: str):
        """Perform cross-platform verification using Parent.gg"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Perform comprehensive verification
            verification_result = await self.parent_gg.verify_social_connections(str(user.id), rsi_handle)
            
            if not verification_result:
                embed = discord.Embed(
                    title="❌ Verification Failed",
                    description="Could not perform cross-platform verification",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create verification result embed
            is_verified = verification_result.get('verified', False)
            color = 0x00ff00 if is_verified else 0xff0000
            
            embed = discord.Embed(
                title=f"🔍 Cross-Platform Verification: {user.display_name}",
                color=color
            )
            
            # Verification status
            status_icon = "✅" if is_verified else "❌"
            confidence = verification_result.get('confidence_score', 0)
            risk_level = verification_result.get('risk_level', 'unknown')
            
            embed.add_field(
                name="🛡️ Verification Result",
                value=f"{status_icon} **Verified:** {'Yes' if is_verified else 'No'}\n"
                      f"**Confidence:** {confidence}%\n"
                      f"**Risk Level:** {risk_level.title()}",
                inline=True
            )
            
            # RSI Profile match
            embed.add_field(
                name="🚀 RSI Profile",
                value=f"**Handle:** {rsi_handle}\n"
                      f"**Discord:** {user.mention}",
                inline=True
            )
            
            # Consistency checks
            consistency_checks = verification_result.get('consistency_checks', {})
            if consistency_checks:
                consistency_text = []
                for check, result in consistency_checks.items():
                    icon = "✅" if result else "❌"
                    consistency_text.append(f"{icon} {check.replace('_', ' ').title()}")
                
                embed.add_field(
                    name="🔍 Consistency Checks",
                    value="\n".join(consistency_text[:5]),
                    inline=False
                )
            
            # Fraud indicators
            fraud_indicators = verification_result.get('fraud_indicators', [])
            if fraud_indicators:
                fraud_text = "\n".join([f"🚨 {indicator}" for indicator in fraud_indicators[:3]])
                embed.add_field(
                    name="🚨 Fraud Indicators",
                    value=fraud_text,
                    inline=False
                )
            
            # Recommendations
            recommendations = verification_result.get('recommendations', [])
            if recommendations:
                rec_text = "\n".join([f"💡 {rec}" for rec in recommendations[:3]])
                embed.add_field(
                    name="💡 Recommendations",
                    value=rec_text,
                    inline=False
                )
            
            embed.set_footer(text=f"Verification by {interaction.user.display_name} • Parent.gg Integration")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in cross-platform verification: {e}")
            embed = discord.Embed(
                title="❌ Verification Error",
                description=f"Failed to perform verification: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="parentgg_reputation", description="Get user reputation score via Parent.gg")
    @app_commands.describe(
        user="Discord user to analyze",
        rsi_handle="RSI handle (optional)"
    )
    async def get_reputation(self, interaction: discord.Interaction, user: discord.Member = None, rsi_handle: str = None):
        """Get comprehensive reputation data using Parent.gg"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            target_user = user or interaction.user
            
            # Get reputation data
            reputation_data = await self.parent_gg.get_user_reputation(str(target_user.id), rsi_handle)
            
            if not reputation_data:
                embed = discord.Embed(
                    title="❌ No Reputation Data",
                    description=f"Could not retrieve reputation data for {target_user.display_name}",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Create reputation report embed
            overall_score = reputation_data.get('overall_score', 0)
            trust_level = reputation_data.get('trust_level', 'unknown')
            
            if overall_score >= 80:
                color = 0x00ff00  # Green
            elif overall_score >= 60:
                color = 0xffff00  # Yellow
            else:
                color = 0xff0000  # Red
            
            embed = discord.Embed(
                title=f"⭐ Reputation Analysis: {target_user.display_name}",
                color=color
            )
            
            # Overall score
            embed.add_field(
                name="📊 Overall Reputation",
                value=f"**Score:** {overall_score}/100\n"
                      f"**Trust Level:** {trust_level.title()}",
                inline=True
            )
            
            # Platform scores
            platform_scores = reputation_data.get('platform_scores', {})
            if platform_scores:
                platform_text = []
                for platform, score in platform_scores.items():
                    platform_text.append(f"**{platform.title()}:** {score}/100")
                
                embed.add_field(
                    name="🌐 Platform Scores",
                    value="\n".join(platform_text[:5]),
                    inline=True
                )
            
            # Community standing
            community_standing = reputation_data.get('community_standing', {})
            if community_standing:
                standing_text = []
                for metric, value in community_standing.items():
                    standing_text.append(f"**{metric.replace('_', ' ').title()}:** {value}")
                
                embed.add_field(
                    name="🏆 Community Standing",
                    value="\n".join(standing_text[:5]),
                    inline=False
                )
            
            # Positive indicators
            positive_indicators = reputation_data.get('positive_indicators', [])
            if positive_indicators:
                positive_text = "\n".join([f"✅ {indicator}" for indicator in positive_indicators[:3]])
                embed.add_field(
                    name="✅ Positive Indicators",
                    value=positive_text,
                    inline=True
                )
            
            # Warnings
            warnings = reputation_data.get('warnings', [])
            if warnings:
                warning_text = "\n".join([f"⚠️ {warning}" for warning in warnings[:3]])
                embed.add_field(
                    name="⚠️ Warnings",
                    value=warning_text,
                    inline=True
                )
            
            embed.set_footer(text=f"Reputation analysis by {interaction.user.display_name} • Parent.gg Integration")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in reputation analysis: {e}")
            embed = discord.Embed(
                title="❌ Reputation Analysis Error",
                description=f"Failed to analyze reputation: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="parentgg_variables", description="View available Parent.gg integration variables")
    @app_commands.describe(integration_name="Name of the integration to check")
    async def get_variables(self, interaction: discord.Interaction, integration_name: str = None):
        """Get available variables from Parent.gg integrations"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            if not integration_name:
                # List all integrations
                embed = discord.Embed(
                    title="🔧 Available Parent.gg Integrations",
                    description="Use this command with an integration name to see available variables",
                    color=0x00bfff
                )
                
                embed.add_field(
                    name="Default Integrations",
                    value="• `cartel_rsi_profile`\n"
                          "• `cartel_social_verify`\n"
                          "• `cartel_reputation_score`",
                    inline=False
                )
                
                embed.add_field(
                    name="Usage Example",
                    value="`/parentgg_variables integration_name:cartel_rsi_profile`",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Get variables for specific integration
            variables = await self.parent_gg.get_integration_variables(integration_name)
            
            if not variables:
                embed = discord.Embed(
                    title="❌ No Variables Found",
                    description=f"No variables found for integration: {integration_name}",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            embed = discord.Embed(
                title=f"🔧 Variables for {integration_name}",
                color=0x00bfff
            )
            
            # Split variables into chunks for multiple fields
            chunk_size = 10
            for i in range(0, len(variables), chunk_size):
                chunk = variables[i:i+chunk_size]
                field_name = f"Variables {i+1}-{min(i+chunk_size, len(variables))}"
                field_value = "\n".join([f"• `{var}`" for var in chunk])
                
                embed.add_field(
                    name=field_name,
                    value=field_value,
                    inline=True
                )
            
            embed.add_field(
                name="Usage in Messages",
                value="Use these variables in any Discord message sent via the bot.\n"
                      "Example: `User RSI handle: {rsi_handle}`",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error getting integration variables: {e}")
            embed = discord.Embed(
                title="❌ Variables Error",
                description=f"Failed to retrieve variables: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

# Function to add commands to bot
async def setup_parent_gg_commands(bot):
    """Setup Parent.gg commands"""
    commands_instance = ParentGGCommands(bot)
    
    # Add commands to bot
    bot.tree.add_command(commands_instance.setup_parent_gg)
    bot.tree.add_command(commands_instance.get_enhanced_profile)
    bot.tree.add_command(commands_instance.scan_social_media)
    bot.tree.add_command(commands_instance.cross_platform_verify)
    bot.tree.add_command(commands_instance.get_reputation)
    bot.tree.add_command(commands_instance.get_variables)
    
    logger.info("✅ Added Parent.gg commands to bot")