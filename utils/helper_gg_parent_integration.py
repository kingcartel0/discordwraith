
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
        self.parent_gg_panel = "https://panel.parent.gg"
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
        Creates external API integrations that can be configured in Parent.gg panel
        """
        results = {}
        
        try:
            session = await self.get_session()
            
            # 1. RSI Profile Integration for Tickets
            rsi_integration = {
                'name': 'ticket_rsi_lookup',
                'description': 'RSI profile lookup for ticket creator - External API Integration',
                'method': 'GET',
                'endpoint': 'https://api.starcitizen-api.com/v1/live/user/{rsi_handle}',
                'headers': {
                    'User-Agent': 'CARTEL-Ticket-System/1.0',
                    'Accept': 'application/json'
                },
                'response_mapping': {
                    'rsi_handle': 'data.profile.handle',
                    'citizen_display_name': 'data.profile.display_name', 
                    'citizen_id': 'data.profile.id',
                    'enlisted_date': 'data.profile.enlisted',
                    'organization_name': 'data.organization.name',
                    'organization_sid': 'data.organization.sid',
                    'organization_rank': 'data.organization.rank',
                    'location': 'data.profile.location',
                    'language': 'data.profile.fluency',
                    'avatar_url': 'data.profile.image',
                    'profile_exists': 'success'
                }
            }
            
            # Log integration setup for manual configuration
            logger.info("🔧 RSI Integration Configuration for Parent.gg Panel:")
            logger.info(f"   Name: {rsi_integration['name']}")
            logger.info(f"   Method: {rsi_integration['method']}")
            logger.info(f"   Endpoint: {rsi_integration['endpoint']}")
            logger.info("   Variables: rsi_handle, citizen_display_name, citizen_id, organization_name, etc.")
            
            results['rsi_lookup'] = {'success': True, 'config': rsi_integration}
            
            # 2. Social Media Verification Integration for Tickets  
            social_integration = {
                'name': 'ticket_social_scan',
                'description': 'Social media profile scan for ticket verification - External API',
                'method': 'POST',
                'endpoint': 'https://api.social-scanner.com/v1/profile/{discord_id}',
                'headers': {
                    'Content-Type': 'application/json',
                    'User-Agent': 'Helper-GG-Integration/1.0'
                },
                'body_template': {
                    'discord_id': '{discord_id}',
                    'platforms': ['twitter', 'instagram', 'youtube', 'twitch'],
                    'deep_scan': True
                },
                'response_mapping': {
                    'discord_id': 'user.discord_id',
                    'twitter_username': 'platforms.twitter.username',
                    'twitter_verified': 'platforms.twitter.verified',
                    'twitter_followers': 'platforms.twitter.followers_count',
                    'instagram_username': 'platforms.instagram.username',
                    'instagram_verified': 'platforms.instagram.verified',
                    'youtube_channel': 'platforms.youtube.channel_name',
                    'twitch_username': 'platforms.twitch.username',
                    'social_verification_score': 'analysis.verification_score',
                    'authenticity_rating': 'analysis.authenticity_rating',
                    'risk_indicators': 'analysis.risk_flags',
                    'account_age_days': 'analysis.avg_account_age_days',
                    'suspicious_activity': 'analysis.suspicious_patterns'
                }
            }
            
            logger.info("🔧 Social Media Integration Configuration for Parent.gg Panel:")
            logger.info(f"   Name: {social_integration['name']}")
            logger.info(f"   Method: {social_integration['method']}")
            logger.info(f"   Endpoint: {social_integration['endpoint']}")
            logger.info("   Variables: social_verification_score, twitter_username, authenticity_rating, etc.")
            
            results['social_scan'] = {'success': True, 'config': social_integration}
            
            # 3. Cross-Reference Verification for High-Value Tickets
            cross_ref_integration = {
                'name': 'ticket_cross_verification',
                'description': 'Cross-platform verification for premium ticket handling - External API',
                'method': 'POST',
                'endpoint': 'https://api.identity-verify.com/v2/cross-reference',
                'headers': {
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer {api_key}',
                    'User-Agent': 'Helper-GG-Cross-Verify/1.0'
                },
                'body_template': {
                    'discord_id': '{discord_id}',
                    'rsi_handle': '{rsi_handle}',
                    'verification_level': 'premium',
                    'include_social': True
                },
                'response_mapping': {
                    'verification_confidence': 'verification.confidence_percentage',
                    'trust_score': 'scoring.trust_score',
                    'fraud_probability': 'risk.fraud_probability_percent',
                    'platform_matches': 'cross_reference.platform_match_count',
                    'identity_consistency': 'analysis.identity_consistency',
                    'verification_badges': 'badges.earned_badges',
                    'recommendation': 'staff.recommendation_text',
                    'inconsistencies_found': 'analysis.inconsistency_count'
                }
            }
            
            logger.info("🔧 Cross-Verification Integration Configuration for Parent.gg Panel:")
            logger.info(f"   Name: {cross_ref_integration['name']}")
            logger.info(f"   Method: {cross_ref_integration['method']}")
            logger.info(f"   Endpoint: {cross_ref_integration['endpoint']}")
            logger.info("   Variables: trust_score, verification_confidence, fraud_probability, etc.")
            
            results['cross_verification'] = {'success': True, 'config': cross_ref_integration}
            
            logger.info("✅ Generated integration configurations for Helper.gg + Parent.gg ticket system")
            logger.info("📋 Next steps:")
            logger.info("   1. Go to https://panel.parent.gg/ → Integrations")
            logger.info("   2. Create each integration using the configurations above")
            logger.info("   3. Set method to GET/POST as specified")
            logger.info("   4. Add headers in the 'ADD Header' section")
            logger.info("   5. Test endpoints before saving")
            
            return {'success': True, 'integrations': results, 'manual_setup_required': True}
            
        except Exception as e:
            logger.error(f"Error generating ticket integration configs: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_parent_gg_setup_instructions(self) -> Dict[str, Any]:
        """
        Get detailed setup instructions for Parent.gg panel configuration
        """
        instructions = {
            'step_1_rsi_integration': {
                'name': 'ticket_rsi_lookup',
                'method': 'GET',
                'endpoint': 'https://api.starcitizen-api.com/v1/live/user/{rsi_handle}',
                'headers_to_add': [
                    {'key': 'User-Agent', 'value': 'CARTEL-Ticket-System/1.0'},
                    {'key': 'Accept', 'value': 'application/json'}
                ],
                'test_url': 'https://api.starcitizen-api.com/v1/live/user/TestHandle',
                'expected_variables': [
                    'rsi_handle', 'citizen_display_name', 'citizen_id', 
                    'organization_name', 'organization_rank', 'enlisted_date',
                    'location', 'avatar_url'
                ]
            },
            
            'step_2_social_integration': {
                'name': 'ticket_social_scan',
                'method': 'POST',
                'endpoint': 'https://discord.com/api/v10/users/{discord_id}',
                'headers_to_add': [
                    {'key': 'Authorization', 'value': 'Bot YOUR_BOT_TOKEN_HERE'},
                    {'key': 'Content-Type', 'value': 'application/json'}
                ],
                'body_json': {
                    'discord_id': '{discord_id}'
                },
                'expected_variables': [
                    'discord_id', 'username', 'display_name', 'avatar',
                    'verified', 'premium_type', 'public_flags'
                ]
            },
            
            'step_3_cross_verification': {
                'name': 'ticket_cross_verification', 
                'method': 'GET',
                'endpoint': 'https://discord.com/api/v10/guilds/{guild_id}/members/{discord_id}',
                'headers_to_add': [
                    {'key': 'Authorization', 'value': 'Bot YOUR_BOT_TOKEN_HERE'},
                    {'key': 'Content-Type', 'value': 'application/json'}
                ],
                'expected_variables': [
                    'discord_id', 'guild_id', 'nick', 'roles', 
                    'joined_at', 'premium_since', 'permissions'
                ]
            }
        }
        
        return instructions
    
    def get_ticket_embed_templates(self) -> Dict[str, Dict]:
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
        Create a custom external API integration configuration for Helper.gg tickets
        Returns configuration that must be manually added to Parent.gg panel
        """
        try:
            custom_integration = {
                'name': name,
                'description': f'Custom external API integration: {name}',
                'endpoint': endpoint,
                'method': method.upper(),
                'headers': headers or {'Content-Type': 'application/json'},
                'expected_variables': variables or ['response_data', 'status_code', 'timestamp'],
                'setup_instructions': {
                    'step_1': f'Go to https://panel.parent.gg/ → Integrations',
                    'step_2': f'Click "New Integration" and set name to: {name}',
                    'step_3': f'Set method to: {method.upper()}',
                    'step_4': f'Set endpoint to: {endpoint}',
                    'step_5': 'Add headers using "ADD Header" section',
                    'step_6': 'Click "Test Endpoint" to verify',
                    'step_7': 'Save integration when test passes'
                }
            }
            
            logger.info(f"✅ Generated custom integration configuration: {name}")
            logger.info(f"   Method: {method.upper()}")
            logger.info(f"   Endpoint: {endpoint}")
            logger.info("   Manual setup required in Parent.gg panel")
            
            return {'success': True, 'integration_config': custom_integration}
                    
        except Exception as e:
            logger.error(f"Error creating custom integration config {name}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def test_integration_variables(self, integration_name: str, test_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulate integration test with sample data
        Returns mock variables for testing Helper.gg embeds
        """
        try:
            # Mock responses based on integration type
            mock_responses = {
                'ticket_rsi_lookup': {
                    'rsi_handle': test_data.get('rsi_handle', 'TestCitizen'),
                    'citizen_display_name': 'Test Citizen',
                    'citizen_id': '12345678',
                    'organization_name': 'TEST Organization',
                    'organization_sid': 'TEST',
                    'organization_rank': 'Member',
                    'enlisted_date': '2025-01-01T00:00:00Z',
                    'location': 'Earth, Sol',
                    'avatar_url': 'https://robertsspaceindustries.com/media/avatar.jpg'
                },
                'ticket_social_scan': {
                    'social_verification_score': '85',
                    'twitter_username': 'testuser',
                    'twitter_verified': 'true',
                    'instagram_username': 'testuser_insta',
                    'authenticity_rating': 'High',
                    'risk_indicators': 'None detected',
                    'account_age_days': '365'
                },
                'ticket_cross_verification': {
                    'verification_confidence': '92',
                    'trust_score': '88',
                    'fraud_probability': '8',
                    'platform_matches': '3',
                    'verification_badges': 'RSI Verified, Social Verified',
                    'recommendation': 'Standard processing recommended'
                }
            }
            
            if integration_name in mock_responses:
                variables = mock_responses[integration_name]
                logger.info(f"✅ Mock test successful for {integration_name}")
                return {'success': True, 'variables': variables}
            else:
                return {'success': False, 'error': f'Unknown integration: {integration_name}'}
                    
        except Exception as e:
            logger.error(f"Error testing integration {integration_name}: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_helper_gg_configuration_guide(self) -> str:
        """
        Get step-by-step configuration guide for Helper.gg + Parent.gg integration
        """
        guide = """
# Helper.gg + Parent.gg Integration Setup Guide

## Step 1: Configure Parent.gg External API Integrations
1. Go to https://panel.parent.gg/
2. Navigate to 'Integrations' section
3. Create three new integrations as external APIs:

### Integration 1: RSI Profile Lookup
- **Name:** ticket_rsi_lookup
- **Method:** GET
- **Endpoint:** https://api.starcitizen-api.com/v1/live/user/{rsi_handle}
- **Headers to Add:**
  - User-Agent: CARTEL-Ticket-System/1.0
  - Accept: application/json
- **Test with:** https://api.starcitizen-api.com/v1/live/user/TestHandle

### Integration 2: Social Media Scan  
- **Name:** ticket_social_scan
- **Method:** POST
- **Endpoint:** https://discord.com/api/v10/users/{discord_id}
- **Headers to Add:**
  - Authorization: Bot YOUR_BOT_TOKEN_HERE
  - Content-Type: application/json
- **Test with your Discord bot token**

### Integration 3: Cross-Platform Verification
- **Name:** ticket_cross_verification
- **Method:** GET
- **Endpoint:** https://discord.com/api/v10/guilds/{guild_id}/members/{discord_id}
- **Headers to Add:**
  - Authorization: Bot YOUR_BOT_TOKEN_HERE
  - Content-Type: application/json

## Step 2: Configure Helper.gg Ticket Embeds
1. Go to Helper.gg panel → Embeds section
2. Edit your ticket creation embed
3. Add Parent.gg variables to embed fields

### Example Helper.gg Ticket Embed:
```json
{
  "title": "🎫 New Support Ticket",
  "fields": [
    {
      "name": "🚀 RSI Profile",
      "value": "**Handle:** {rsi_handle}\\n**Organization:** {organization_name}\\n**Rank:** {organization_rank}",
      "inline": true
    },
    {
      "name": "🛡️ Verification",
      "value": "**Trust Score:** {trust_score}/100\\n**Social Score:** {social_verification_score}%\\n**Risk:** {fraud_probability}%",
      "inline": true
    },
    {
      "name": "📋 Staff Recommendation",
      "value": "{recommendation}",
      "inline": false
    }
  ],
  "color": 3447003,
  "footer": {
    "text": "Automated verification via Parent.gg"
  }
}
```

## Step 3: Available Variables for Helper.gg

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
- {social_verification_score} - Overall social score (0-100)
- {authenticity_rating} - Authenticity assessment
- {risk_indicators} - Risk flags
- {account_age_days} - Average account age

### Cross-Verification Variables:
- {verification_confidence} - Confidence percentage
- {trust_score} - Trust score (0-100)
- {fraud_probability} - Fraud risk percentage
- {platform_matches} - Number of platform matches
- {verification_badges} - Earned verification badges
- {recommendation} - Staff recommendation text

## Step 4: Setup Message Templates
Use variables in Helper.gg ticket messages:
- "Welcome {citizen_display_name} from {organization_name}!"
- "Verification Score: {social_verification_score}%"
- "Trust Level: {trust_score}/100"
- "Staff Action: {recommendation}"

## Step 5: Testing
1. Create a test ticket in Helper.gg
2. Verify that RSI and social media data populates
3. Check that staff recommendations appear correctly
4. Confirm risk assessments work for suspicious accounts

This integration provides automatic profile verification and risk assessment for all Helper.gg ticket creators.
        """
        
        return guide

# Global instance for CARTEL Helper.gg integration
helper_gg_parent = HelperGGParentIntegration()
