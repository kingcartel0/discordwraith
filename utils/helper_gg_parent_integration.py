"""
Helper.gg + Parent.gg Integration for Ticket System
Social Media & RSI Profile Information Collection in Tickets
Uses Parent.gg API integrations within Helper.gg ticket embeds and messages
"""

import aiohttp
import asyncio
import logging
import json
from typing import Optional, Dict, Any, List
from datetime import datetime
import os

logger = logging.getLogger(__name__)

class HelperGGParentIntegration:
    """Integration between Helper.gg ticket system and Parent.gg data collection"""
    
    def __init__(self, parent_gg_api_key: Optional[str] = None):
        self.parent_gg_key = parent_gg_api_key or os.getenv('PARENT_GG_API_KEY')
        self.helper_gg_panel = "https://panel.parent.gg"
        self.session = None
        self.headers = {
            'User-Agent': 'CARTEL-HelperGG-Integration/1.0',
            'Content-Type': 'application/json'
        }
        
        if self.parent_gg_key:
            self.headers['Authorization'] = f'Bearer {self.parent_gg_key}'
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(headers=self.headers, timeout=timeout)
        return self.session
    
    async def close_session(self):
        """Close the aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def setup_ticket_integrations(self) -> Dict[str, Any]:
        """
        Setup Parent.gg integrations specifically for Helper.gg ticket system
        Creates custom API endpoints for RSI and social media data collection
        """
        results = {}
        
        try:
            session = await self.get_session()
            
            # 1. RSI Profile Integration for Tickets
            rsi_integration = {
                'name': 'ticket_rsi_lookup',
                'description': 'RSI profile lookup for ticket creator',
                'endpoint': 'https://api.starcitizen-api.com/{version}/live/user/{rsi_handle}',
                'method': 'GET',
                'headers': {
                    'User-Agent': 'CARTEL-Ticket-System/1.0'
                },
                'variables': [
                    'rsi_handle',
                    'citizen_display_name', 
                    'citizen_id',
                    'enlisted_date',
                    'organization_name',
                    'organization_sid',
                    'organization_rank',
                    'location',
                    'language',
                    'avatar_url',
                    'profile_exists'
                ]
            }
            
            # Create RSI integration
            url = f"{self.helper_gg_panel}/api/integrations"
            async with session.post(url, json=rsi_integration) as response:
                if response.status == 200:
                    results['rsi_lookup'] = {'success': True, 'data': await response.json()}
                    logger.info("✅ Created RSI lookup integration for tickets")
                else:
                    results['rsi_lookup'] = {'success': False, 'error': f'HTTP {response.status}'}
            
            # 2. Social Media Verification Integration for Tickets
            social_integration = {
                'name': 'ticket_social_scan',
                'description': 'Social media profile scan for ticket verification',
                'endpoint': 'https://discord.com/api/v10/users/{discord_id}',
                'method': 'GET',
                'headers': {
                    'Authorization': 'Bot {discord_bot_token}',
                    'Content-Type': 'application/json'
                },
                'variables': [
                    'discord_id',
                    'username',
                    'display_name',
                    'avatar',
                    'banner',
                    'accent_color',
                    'bot',
                    'system',
                    'mfa_enabled',
                    'verified',
                    'email',
                    'flags',
                    'premium_type',
                    'public_flags'
                ]
            }
            
            # Create social media integration
            async with session.post(url, json=social_integration) as response:
                if response.status == 200:
                    results['social_scan'] = {'success': True, 'data': await response.json()}
                    logger.info("✅ Created social media scan integration for tickets")
                else:
                    results['social_scan'] = {'success': False, 'error': f'HTTP {response.status}'}
            
            # 3. Cross-Reference Verification for High-Value Tickets
            cross_ref_integration = {
                'name': 'ticket_cross_verification',
                'description': 'Cross-platform verification for premium ticket handling',
                'endpoint': 'https://discord.com/api/v10/guilds/{guild_id}/members/{discord_id}',
                'method': 'GET',
                'headers': {
                    'Authorization': 'Bot {discord_bot_token}',
                    'Content-Type': 'application/json'
                },
                'variables': [
                    'discord_id',
                    'guild_id',
                    'nick',
                    'avatar',
                    'roles',
                    'joined_at',
                    'premium_since',
                    'deaf',
                    'mute',
                    'flags',
                    'pending',
                    'permissions',
                    'communication_disabled_until'
                ]
            }
            
            # Create cross-reference integration
            async with session.post(url, json=cross_ref_integration) as response:
                if response.status == 200:
                    results['cross_verification'] = {'success': True, 'data': await response.json()}
                    logger.info("✅ Created cross-verification integration for tickets")
                else:
                    results['cross_verification'] = {'success': False, 'error': f'HTTP {response.status}'}
            
            logger.info("✅ Setup complete for Helper.gg + Parent.gg ticket integrations")
            return {'success': True, 'integrations': results}
            
        except Exception as e:
            logger.error(f"Error setting up ticket integrations: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_ticket_embed_templates(self) -> Dict[str, str]:
        """
        Get ticket embed templates with Parent.gg variables for Helper.gg
        These templates can be used in ticket creation embeds
        """
        templates = {
            'rsi_verification_embed': {
                'title': '🚀 RSI Profile Verification',
                'description': 'Automatic RSI profile lookup for ticket creator',
                'fields': [
                    {
                        'name': '👤 Citizen Information',
                        'value': '**Handle:** {rsi_handle}\n'
                                '**Display Name:** {citizen_display_name}\n'
                                '**Citizen ID:** {citizen_id}\n'
                                '**Enlisted:** {enlisted_date}',
                        'inline': True
                    },
                    {
                        'name': '🏢 Organization',
                        'value': '**Name:** {organization_name}\n'
                                '**SID:** {organization_sid}\n'
                                '**Rank:** {organization_rank}',
                        'inline': True
                    },
                    {
                        'name': '🌍 Profile Details',
                        'value': '**Location:** {location}\n'
                                '**Language:** {language}\n'
                                '**Profile Status:** {profile_exists}',
                        'inline': False
                    }
                ],
                'thumbnail': {'url': '{avatar_url}'},
                'color': 0x00bfff,
                'footer': {'text': 'RSI Data via Parent.gg Integration'}
            },
            
            'social_verification_embed': {
                'title': '📱 Social Media Verification',
                'description': 'Automatic social media profile analysis',
                'fields': [
                    {
                        'name': '🐦 Twitter',
                        'value': '**Username:** {twitter_username}\n'
                                '**Verified:** {twitter_verified}\n'
                                '**Followers:** {twitter_followers}',
                        'inline': True
                    },
                    {
                        'name': '📸 Instagram',
                        'value': '**Username:** {instagram_username}\n'
                                '**Verified:** {instagram_verified}',
                        'inline': True
                    },
                    {
                        'name': '🎥 Content Platforms',
                        'value': '**YouTube:** {youtube_channel}\n'
                                '**Twitch:** {twitch_username}',
                        'inline': True
                    },
                    {
                        'name': '🛡️ Verification Analysis',
                        'value': '**Score:** {social_verification_score}%\n'
                                '**Authenticity:** {authenticity_rating}\n'
                                '**Account Age:** {account_age_days} days',
                        'inline': False
                    },
                    {
                        'name': '⚠️ Risk Assessment',
                        'value': '**Risk Indicators:** {risk_indicators}\n'
                                '**Suspicious Activity:** {suspicious_activity}',
                        'inline': False
                    }
                ],
                'color': 0x1da1f2,
                'footer': {'text': 'Social Media Data via Parent.gg Integration'}
            },
            
            'cross_verification_embed': {
                'title': '🔍 Cross-Platform Verification',
                'description': 'Comprehensive identity verification results',
                'fields': [
                    {
                        'name': '🎯 Verification Summary',
                        'value': '**Confidence:** {verification_confidence}%\n'
                                '**Trust Score:** {trust_score}/100\n'
                                '**Identity Consistency:** {identity_consistency}',
                        'inline': True
                    },
                    {
                        'name': '🚨 Risk Analysis',
                        'value': '**Fraud Probability:** {fraud_probability}%\n'
                                '**Platform Matches:** {platform_matches}\n'
                                '**Inconsistencies:** {inconsistencies_found}',
                        'inline': True
                    },
                    {
                        'name': '🏆 Verification Badges',
                        'value': '{verification_badges}',
                        'inline': False
                    },
                    {
                        'name': '💡 Staff Recommendation',
                        'value': '{recommendation}',
                        'inline': False
                    }
                ],
                'color': 0x00ff00,
                'footer': {'text': 'Cross-Platform Verification via Parent.gg'}
            },
            
            'ticket_summary_embed': {
                'title': '🎫 Ticket Creator Analysis',
                'description': 'Complete profile analysis for support staff',
                'fields': [
                    {
                        'name': '🚀 RSI Profile',
                        'value': '**Handle:** {rsi_handle}\n'
                                '**Organization:** {organization_name} ({organization_sid})\n'
                                '**Rank:** {organization_rank}',
                        'inline': True
                    },
                    {
                        'name': '📱 Social Presence',
                        'value': '**Verification Score:** {social_verification_score}%\n'
                                '**Primary Platform:** {twitter_username}\n'
                                '**Authenticity:** {authenticity_rating}',
                        'inline': True
                    },
                    {
                        'name': '🛡️ Trust Assessment',
                        'value': '**Overall Trust:** {trust_score}/100\n'
                                '**Verification Confidence:** {verification_confidence}%\n'
                                '**Risk Level:** {fraud_probability}% fraud probability',
                        'inline': False
                    },
                    {
                        'name': '📋 Staff Notes',
                        'value': '{recommendation}\n\n'
                                '**Account Age:** {account_age_days} days\n'
                                '**Platform Matches:** {platform_matches}',
                        'inline': False
                    }
                ],
                'color': 0x9b59b6,
                'footer': {'text': 'Complete Analysis via Parent.gg Integration • Handle with appropriate trust level'}
            }
        }
        
        return templates
    
    def get_ticket_message_templates(self) -> Dict[str, str]:
        """
        Get ticket message templates with Parent.gg variables
        For use in automatic ticket messages and staff notifications
        """
        templates = {
            'auto_verification_message': """
🔍 **Automatic Verification Complete**

**RSI Profile:** {rsi_handle} ({citizen_display_name})
**Organization:** {organization_name} - {organization_rank}
**Social Verification:** {social_verification_score}% confidence
**Trust Score:** {trust_score}/100

**Staff Recommendation:** {recommendation}

*This information was automatically collected via Parent.gg integration.*
            """,
            
            'high_risk_alert': """
🚨 **HIGH RISK TICKET ALERT**

**Ticket Creator:** {rsi_handle}
**Fraud Probability:** {fraud_probability}%
**Risk Indicators:** {risk_indicators}
**Suspicious Activity:** {suspicious_activity}

**STAFF ACTION REQUIRED:** Please review this ticket carefully.
**Recommendation:** {recommendation}

*Automated risk assessment via Parent.gg integration.*
            """,
            
            'verification_success': """
✅ **Verification Successful**

**RSI Citizen:** {citizen_display_name} ({citizen_id})
**Organization:** {organization_name} ({organization_sid})
**Social Media:** Verified across {platform_matches} platforms
**Trust Level:** {authenticity_rating}

This user has been successfully verified. Standard support procedures apply.
            """,
            
            'premium_user_notification': """
⭐ **Premium User Detected**

**High-Value Citizen:** {rsi_handle}
**Organization Rank:** {organization_rank}
**Verification Badges:** {verification_badges}
**Trust Score:** {trust_score}/100

This user qualifies for premium support. Please prioritize this ticket.
            """,
            
            'staff_verification_summary': """
📊 **Staff Verification Summary**

**User:** {rsi_handle} / {citizen_display_name}
**Discord ID:** {discord_id}

**RSI Profile:**
• Citizen ID: {citizen_id}
• Organization: {organization_name} ({organization_sid})
• Rank: {organization_rank}
• Enlisted: {enlisted_date}

**Social Media:**
• Twitter: {twitter_username} (Verified: {twitter_verified})
• Instagram: {instagram_username}
• YouTube: {youtube_channel}
• Verification Score: {social_verification_score}%

**Cross-Platform Analysis:**
• Identity Consistency: {identity_consistency}
• Trust Score: {trust_score}/100
• Fraud Probability: {fraud_probability}%
• Platform Matches: {platform_matches}

**Recommendation:** {recommendation}

*Complete profile analysis via Parent.gg integration system.*
            """
        }
        
        return templates
    
    async def create_custom_external_integration(self, name: str, endpoint: str, method: str = "GET", 
                                                  headers: Dict[str, str] = None, variables: List[str] = None) -> Dict[str, Any]:
        """
        Create a custom external API integration for Helper.gg tickets
        This allows you to integrate any external API endpoint
        """
        try:
            session = await self.get_session()
            
            custom_integration = {
                'name': name,
                'description': f'Custom external API integration: {name}',
                'endpoint': endpoint,
                'method': method.upper(),
                'headers': headers or {'Content-Type': 'application/json'},
                'variables': variables or ['response_data', 'status_code', 'timestamp']
            }
            
            url = f"{self.helper_gg_panel}/api/integrations"
            async with session.post(url, json=custom_integration) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Created custom external integration: {name}")
                    return {'success': True, 'integration': result}
                else:
                    logger.error(f"Failed to create integration {name}: HTTP {response.status}")
                    return {'success': False, 'error': f'HTTP {response.status}'}
                    
        except Exception as e:
            logger.error(f"Error creating custom integration {name}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def test_integration_variables(self, integration_name: str, test_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Test Parent.gg integration with sample data
        Useful for verifying variables work correctly in Helper.gg
        """
        try:
            session = await self.get_session()
            url = f"{self.helper_gg_panel}/api/integrations/{integration_name}/test"
            
            payload = {
                'test_data': test_data,
                'return_variables': True
            }
            
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Integration test successful for {integration_name}")
                    return {'success': True, 'variables': result.get('variables', {})}
                else:
                    logger.error(f"Integration test failed for {integration_name}: {response.status}")
                    return {'success': False, 'error': f'HTTP {response.status}'}
                    
        except Exception as e:
            logger.error(f"Error testing integration {integration_name}: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_helper_gg_configuration_guide(self) -> str:
        """
        Get step-by-step configuration guide for Helper.gg + Parent.gg integration
        """
        guide = """
# Helper.gg + Parent.gg Integration Setup Guide

## Step 1: Configure Parent.gg Integrations
1. Go to https://panel.parent.gg/
2. Navigate to 'Integrations' section
3. Click 'New Integration' for each integration:
   - `ticket_rsi_lookup` (RSI profile data)
   - `ticket_social_scan` (Social media verification)
   - `ticket_cross_verification` (Cross-platform verification)

## Step 2: Setup Integration Endpoints
### RSI Profile Integration:
- **Name:** ticket_rsi_lookup
- **Method:** GET
- **Endpoint:** https://robertsspaceindustries.com/citizens/{rsi_handle}
- **Variables:** rsi_handle, citizen_display_name, citizen_id, organization_name, etc.

### Social Media Integration:
- **Name:** ticket_social_scan
- **Method:** POST
- **Endpoint:** https://api.social-scanner.com/v1/profile/{discord_id}
- **Variables:** discord_id, twitter_username, social_verification_score, etc.

## Step 3: Configure Helper.gg Ticket Embeds
1. Go to Helper.gg panel
2. Navigate to ticket creation embeds
3. Add Parent.gg variables to embed fields:

### Example Ticket Creation Embed:
```json
{
  "title": "🎫 New Ticket Created",
  "fields": [
    {
      "name": "🚀 RSI Profile",
      "value": "**Handle:** {rsi_handle}\\n**Organization:** {organization_name}",
      "inline": true
    },
    {
      "name": "📱 Verification",
      "value": "**Social Score:** {social_verification_score}%\\n**Trust Level:** {trust_score}/100",
      "inline": true
    }
  ]
}
```

## Step 4: Setup Automatic Data Collection
- Configure ticket categories to automatically trigger data collection
- Set up staff notification rules based on verification scores
- Configure high-risk alerts for suspicious accounts

## Step 5: Test Integration
1. Create a test ticket
2. Verify that RSI and social media data appears in embeds
3. Check that variables are populated correctly
4. Test staff notification systems

## Available Variables for Helper.gg Embeds:

### RSI Profile Variables:
- {rsi_handle} - RSI citizen handle
- {citizen_display_name} - Display name
- {citizen_id} - UEE citizen number
- {organization_name} - Organization name
- {organization_sid} - Organization SID
- {organization_rank} - Member rank
- {enlisted_date} - Account creation date
- {location} - User location
- {avatar_url} - Profile avatar

### Social Media Variables:
- {twitter_username} - Twitter handle
- {twitter_verified} - Twitter verification status
- {instagram_username} - Instagram handle
- {youtube_channel} - YouTube channel
- {social_verification_score} - Overall social score (0-100)
- {authenticity_rating} - Authenticity assessment
- {risk_indicators} - Risk flags

### Cross-Verification Variables:
- {verification_confidence} - Confidence percentage
- {trust_score} - Trust score (0-100)
- {fraud_probability} - Fraud risk percentage
- {platform_matches} - Number of platform matches
- {verification_badges} - Earned verification badges
- {recommendation} - Staff recommendation text

## Usage in Ticket Messages:
Use variables in any Helper.gg message or embed:
- "Welcome {citizen_display_name} from {organization_name}!"
- "Verification Score: {social_verification_score}%"
- "Trust Level: {trust_score}/100"

This integration provides automatic profile verification and risk assessment for all ticket creators.
        """
        
        return guide

# Global instance for CARTEL Helper.gg integration
helper_gg_parent = HelperGGParentIntegration()