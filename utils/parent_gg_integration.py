"""
Parent.gg Integration Service - Standalone Social Media & RSI Data Collection
Completely separate from SCBot verification system
Provides enhanced user verification and social media information gathering via Parent.gg API
"""

import aiohttp
import asyncio
import logging
import json
from typing import Optional, Dict, Any, List
from datetime import datetime
import os
import requests

logger = logging.getLogger(__name__)

class ParentGGService:
    """Standalone Parent.gg integration service - separate from SCBot verification"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('PARENT_GG_API_KEY')
        # Using Parent.gg panel integration endpoint for custom API calls
        self.panel_url = "https://panel.parent.gg"
        self.session = None
        self.headers = {
            'User-Agent': 'CARTEL-Discord-Bot-ParentGG/1.0',
            'Content-Type': 'application/json'
        }
        
        if self.api_key:
            self.headers['Authorization'] = f'Bearer {self.api_key}'
    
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
    
    async def create_custom_integration(self, integration_name: str, endpoint_url: str, method: str = "GET", headers: Dict[str, str] = None) -> Dict[str, Any]:
        """
        Create a custom integration in Parent.gg panel for data collection
        This uses the Parent.gg integrations system to set up custom API endpoints
        """
        try:
            if not self.api_key:
                logger.warning("Parent.gg API key not configured")
                return {'success': False, 'error': 'No API key configured'}
                
            # Create integration via Parent.gg panel API
            integration_data = {
                'name': integration_name,
                'endpoint': endpoint_url,
                'method': method.upper(),
                'headers': headers or {},
                'variables': [],
                'enabled': True
            }
            
            session = await self.get_session()
            url = f"{self.panel_url}/api/integrations"
            
            async with session.post(url, json=integration_data) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Created Parent.gg integration: {integration_name}")
                    return {'success': True, 'integration': result}
                else:
                    logger.error(f"Failed to create Parent.gg integration: {response.status}")
                    return {'success': False, 'error': f'HTTP {response.status}'}
                    
        except Exception as e:
            logger.error(f"Error creating Parent.gg integration: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_rsi_profile_via_integration(self, rsi_handle: str) -> Optional[Dict[str, Any]]:
        """
        Get RSI profile data using Parent.gg custom integration variables
        Uses the Parent.gg variable system for data collection
        """
        try:
            if not self.api_key:
                logger.warning("Parent.gg API key not configured")
                return None
                
            # Use Parent.gg integration variables to fetch RSI data
            session = await self.get_session()
            url = f"{self.panel_url}/api/integrations/execute/rsi-profile"
            
            payload = {
                'variables': {
                    'rsi_handle': rsi_handle,
                    'include_org': True,
                    'include_ships': True,
                    'include_badges': True
                }
            }
            
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Parse Parent.gg integration response
                    profile_data = {
                        'handle': rsi_handle,
                        'exists': data.get('profile_exists', False),
                        'verified': True,
                        'source': 'parent_gg_integration',
                        'enlisted_date': data.get('enlisted_date'),
                        'citizen_id': data.get('citizen_id'),
                        'display_name': data.get('display_name'),
                        'avatar_url': data.get('avatar_url'),
                        'location': data.get('location'),
                        'language': data.get('language'),
                        'bio': data.get('bio'),
                        'organization': self._parse_organization_data(data.get('organization', {})),
                        'fleet': data.get('fleet', []),
                        'badges': data.get('badges', []),
                        'social_links': data.get('social_links', {}),
                        'reputation': data.get('reputation', {}),
                        'activity_stats': data.get('activity_stats', {}),
                        'last_updated': datetime.now().isoformat()
                    }
                    
                    logger.info(f"✅ Retrieved RSI profile for {rsi_handle} via Parent.gg integration")
                    return profile_data
                    
                elif response.status == 404:
                    logger.info(f"❌ RSI handle {rsi_handle} not found via Parent.gg integration")
                    return {'handle': rsi_handle, 'exists': False, 'source': 'parent_gg_integration'}
                    
                else:
                    logger.error(f"Parent.gg integration error for {rsi_handle}: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching RSI profile from Parent.gg integration for {rsi_handle}: {e}")
            return None
    
    def _parse_organization_data(self, org_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse organization data from Parent.gg response"""
        if not org_data:
            return {}
            
        return {
            'name': org_data.get('name'),
            'sid': org_data.get('sid'),
            'rank': org_data.get('rank'),
            'role': org_data.get('role'),
            'banner_url': org_data.get('banner_url'),
            'logo_url': org_data.get('logo_url'),
            'member_count': org_data.get('member_count'),
            'focus': org_data.get('focus', []),
            'archetype': org_data.get('archetype'),
            'commitment': org_data.get('commitment'),
            'recruiting': org_data.get('recruiting', False),
            'join_date': org_data.get('join_date')
        }
    
    async def get_social_media_profiles_via_integration(self, discord_id: str, platforms: List[str] = None) -> Dict[str, Any]:
        """
        Get social media profiles using Parent.gg integration variables
        platforms: List of platforms to check ['twitter', 'instagram', 'youtube', 'twitch', etc.]
        """
        try:
            if not self.api_key:
                logger.warning("Parent.gg API key not configured")
                return {}
                
            if platforms is None:
                platforms = ['twitter', 'instagram', 'youtube', 'twitch', 'tiktok', 'linkedin']
                
            session = await self.get_session()
            url = f"{self.panel_url}/api/integrations/execute/social-media-scan"
            
            payload = {
                'variables': {
                    'discord_id': discord_id,
                    'platforms': platforms,
                    'include_metrics': True,
                    'include_verification': True,
                    'deep_scan': True
                }
            }
            
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    social_data = {
                        'discord_id': discord_id,
                        'platforms': {},
                        'verification_score': data.get('verification_score', 0),
                        'risk_indicators': data.get('risk_indicators', []),
                        'authenticity_rating': data.get('authenticity_rating', 'unknown'),
                        'last_updated': datetime.now().isoformat(),
                        'source': 'parent_gg_integration'
                    }
                    
                    # Parse platform-specific data from Parent.gg integration response
                    for platform, profile in data.get('platforms', {}).items():
                        social_data['platforms'][platform] = {
                            'username': profile.get('username'),
                            'display_name': profile.get('display_name'),
                            'verified': profile.get('verified', False),
                            'followers': profile.get('followers', 0),
                            'following': profile.get('following', 0),
                            'posts': profile.get('posts', 0),
                            'profile_url': profile.get('profile_url'),
                            'avatar_url': profile.get('avatar_url'),
                            'bio': profile.get('bio'),
                            'creation_date': profile.get('creation_date'),
                            'last_activity': profile.get('last_activity'),
                            'engagement_rate': profile.get('engagement_rate', 0),
                            'authenticity_score': profile.get('authenticity_score', 0),
                            'bot_probability': profile.get('bot_probability', 0),
                            'suspicious_activity': profile.get('suspicious_activity', [])
                        }
                    
                    logger.info(f"✅ Retrieved social media profiles for {discord_id} via Parent.gg integration")
                    return social_data
                    
                else:
                    logger.error(f"Parent.gg social integration error for {discord_id}: {response.status}")
                    return {}
                    
        except Exception as e:
            logger.error(f"Error fetching social media profiles from Parent.gg integration for {discord_id}: {e}")
            return {}
    
    async def verify_social_connections(self, discord_id: str, rsi_handle: str) -> Dict[str, Any]:
        """
        Cross-verify social media connections with RSI profile
        Checks for consistency and potential fraud indicators
        """
        try:
            if not self.api_key:
                return {'verified': False, 'reason': 'API key not configured'}
                
            session = await self.get_session()
            url = f"{self.base_url}/verification/cross-platform"
            
            payload = {
                'discord_id': discord_id,
                'rsi_handle': rsi_handle,
                'check_consistency': True,
                'fraud_detection': True,
                'deep_analysis': True
            }
            
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    verification_result = {
                        'verified': data.get('verified', False),
                        'confidence_score': data.get('confidence_score', 0),
                        'risk_level': data.get('risk_level', 'unknown'),
                        'consistency_checks': data.get('consistency_checks', {}),
                        'fraud_indicators': data.get('fraud_indicators', []),
                        'recommendations': data.get('recommendations', []),
                        'verification_badges': data.get('verification_badges', []),
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    logger.info(f"✅ Cross-platform verification completed for {discord_id}/{rsi_handle}")
                    return verification_result
                    
                else:
                    logger.error(f"Parent.gg verification API error: {response.status}")
                    return {'verified': False, 'reason': f'API error: {response.status}'}
                    
        except Exception as e:
            logger.error(f"Error in cross-platform verification: {e}")
            return {'verified': False, 'reason': f'Exception: {str(e)}'}
    
    async def get_user_reputation(self, discord_id: str, rsi_handle: str = None) -> Dict[str, Any]:
        """
        Get comprehensive user reputation data across platforms
        """
        try:
            if not self.api_key:
                return {}
                
            session = await self.get_session()
            url = f"{self.base_url}/reputation/profile"
            
            payload = {
                'discord_id': discord_id,
                'include_history': True,
                'include_predictions': True
            }
            
            if rsi_handle:
                payload['rsi_handle'] = rsi_handle
            
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    reputation_data = {
                        'overall_score': data.get('overall_score', 0),
                        'trust_level': data.get('trust_level', 'unknown'),
                        'platform_scores': data.get('platform_scores', {}),
                        'behavior_analysis': data.get('behavior_analysis', {}),
                        'risk_assessment': data.get('risk_assessment', {}),
                        'community_standing': data.get('community_standing', {}),
                        'moderation_history': data.get('moderation_history', []),
                        'positive_indicators': data.get('positive_indicators', []),
                        'warnings': data.get('warnings', []),
                        'last_updated': datetime.now().isoformat()
                    }
                    
                    logger.info(f"✅ Retrieved reputation data for {discord_id}")
                    return reputation_data
                    
                else:
                    logger.error(f"Parent.gg reputation API error: {response.status}")
                    return {}
                    
        except Exception as e:
            logger.error(f"Error fetching reputation data: {e}")
            return {}
    
    async def store_verification_data(self, discord_id: str, verification_data: Dict[str, Any]) -> bool:
        """
        Store comprehensive verification data in the database
        """
        try:
            import psycopg2
            
            conn = psycopg2.connect(os.environ['DATABASE_URL'])
            cursor = conn.cursor()
            
            # Create enhanced verification table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS enhanced_verifications (
                    id SERIAL PRIMARY KEY,
                    discord_id BIGINT NOT NULL,
                    rsi_handle TEXT,
                    profile_data JSONB,
                    social_data JSONB,
                    reputation_data JSONB,
                    verification_result JSONB,
                    parent_gg_data JSONB,
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW(),
                    UNIQUE(discord_id)
                )
            """)
            
            # Insert or update verification data
            cursor.execute("""
                INSERT INTO enhanced_verifications 
                (discord_id, rsi_handle, profile_data, social_data, reputation_data, verification_result, parent_gg_data, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                ON CONFLICT (discord_id) 
                DO UPDATE SET 
                    rsi_handle = EXCLUDED.rsi_handle,
                    profile_data = EXCLUDED.profile_data,
                    social_data = EXCLUDED.social_data,
                    reputation_data = EXCLUDED.reputation_data,
                    verification_result = EXCLUDED.verification_result,
                    parent_gg_data = EXCLUDED.parent_gg_data,
                    updated_at = NOW()
            """, (
                discord_id,
                verification_data.get('rsi_handle'),
                json.dumps(verification_data.get('profile_data', {})),
                json.dumps(verification_data.get('social_data', {})),
                json.dumps(verification_data.get('reputation_data', {})),
                json.dumps(verification_data.get('verification_result', {})),
                json.dumps(verification_data.get('parent_gg_data', {}))
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Stored enhanced verification data for {discord_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing verification data: {e}")
            return False
    
    async def get_stored_verification_data(self, discord_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve stored verification data from the database
        """
        try:
            import psycopg2
            
            conn = psycopg2.connect(os.environ['DATABASE_URL'])
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT rsi_handle, profile_data, social_data, reputation_data, 
                       verification_result, parent_gg_data, created_at, updated_at
                FROM enhanced_verifications 
                WHERE discord_id = %s
            """, (discord_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    'discord_id': discord_id,
                    'rsi_handle': result[0],
                    'profile_data': result[1],
                    'social_data': result[2],
                    'reputation_data': result[3],
                    'verification_result': result[4],
                    'parent_gg_data': result[5],
                    'created_at': result[6],
                    'updated_at': result[7]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving verification data: {e}")
            return None
    
    async def comprehensive_verification(self, discord_id: str, rsi_handle: str) -> Dict[str, Any]:
        """
        Perform comprehensive verification using all Parent.gg capabilities
        """
        logger.info(f"🔍 Starting comprehensive verification for {discord_id}/{rsi_handle}")
        
        verification_results = {
            'discord_id': discord_id,
            'rsi_handle': rsi_handle,
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'data_sources': []
        }
        
        try:
            # 1. Get enhanced RSI profile
            rsi_data = await self.get_rsi_profile_enhanced(rsi_handle)
            if rsi_data:
                verification_results['profile_data'] = rsi_data
                verification_results['data_sources'].append('parent_gg_rsi')
                logger.info(f"✅ RSI profile data collected")
            
            # 2. Get social media profiles
            social_data = await self.get_social_media_profiles(discord_id)
            if social_data:
                verification_results['social_data'] = social_data
                verification_results['data_sources'].append('parent_gg_social')
                logger.info(f"✅ Social media data collected")
            
            # 3. Cross-verify connections
            cross_verification = await self.verify_social_connections(discord_id, rsi_handle)
            if cross_verification:
                verification_results['verification_result'] = cross_verification
                verification_results['data_sources'].append('parent_gg_verification')
                logger.info(f"✅ Cross-platform verification completed")
            
            # 4. Get reputation data
            reputation_data = await self.get_user_reputation(discord_id, rsi_handle)
            if reputation_data:
                verification_results['reputation_data'] = reputation_data
                verification_results['data_sources'].append('parent_gg_reputation')
                logger.info(f"✅ Reputation data collected")
            
            # 5. Store comprehensive data
            verification_results['success'] = len(verification_results['data_sources']) > 0
            await self.store_verification_data(discord_id, verification_results)
            
            logger.info(f"🎉 Comprehensive verification completed for {discord_id}/{rsi_handle}")
            return verification_results
            
        except Exception as e:
            logger.error(f"Error in comprehensive verification: {e}")
            verification_results['error'] = str(e)
            return verification_results
    
    def format_verification_embed(self, verification_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format verification data for Discord embed display
        """
        embed_data = {
            'title': '🔍 Enhanced Verification Results',
            'color': 0x00ff00 if verification_data.get('success') else 0xff0000,
            'fields': []
        }
        
        # RSI Profile Information
        profile_data = verification_data.get('profile_data', {})
        if profile_data:
            embed_data['fields'].append({
                'name': '👤 RSI Profile',
                'value': f"**Handle:** {profile_data.get('handle', 'N/A')}\n"
                        f"**Citizen ID:** {profile_data.get('citizen_id', 'N/A')}\n"
                        f"**Organization:** {profile_data.get('organization', {}).get('name', 'None')}\n"
                        f"**Rank:** {profile_data.get('organization', {}).get('rank', 'N/A')}",
                'inline': True
            })
        
        # Social Media Summary
        social_data = verification_data.get('social_data', {})
        if social_data and social_data.get('platforms'):
            platforms_text = []
            for platform, data in social_data['platforms'].items():
                if data.get('username'):
                    verified_icon = '✅' if data.get('verified') else '❌'
                    platforms_text.append(f"{verified_icon} **{platform.title()}:** {data['username']}")
            
            if platforms_text:
                embed_data['fields'].append({
                    'name': '📱 Social Media',
                    'value': '\n'.join(platforms_text[:5]),  # Limit to 5 platforms
                    'inline': True
                })
        
        # Verification Status
        verification_result = verification_data.get('verification_result', {})
        if verification_result:
            confidence = verification_result.get('confidence_score', 0)
            risk_level = verification_result.get('risk_level', 'unknown')
            
            embed_data['fields'].append({
                'name': '🛡️ Verification Status',
                'value': f"**Verified:** {'✅' if verification_result.get('verified') else '❌'}\n"
                        f"**Confidence:** {confidence}%\n"
                        f"**Risk Level:** {risk_level.title()}",
                'inline': True
            })
        
        # Reputation Score
        reputation_data = verification_data.get('reputation_data', {})
        if reputation_data:
            overall_score = reputation_data.get('overall_score', 0)
            trust_level = reputation_data.get('trust_level', 'unknown')
            
            embed_data['fields'].append({
                'name': '⭐ Reputation',
                'value': f"**Score:** {overall_score}/100\n"
                        f"**Trust Level:** {trust_level.title()}",
                'inline': True
            })
        
        # Data Sources
        data_sources = verification_data.get('data_sources', [])
        if data_sources:
            embed_data['fields'].append({
                'name': '📊 Data Sources',
                'value': ', '.join([source.replace('parent_gg_', '').title() for source in data_sources]),
                'inline': False
            })
        
        return embed_data

    async def setup_default_integrations(self) -> Dict[str, Any]:
        """
        Setup default Parent.gg integrations for CARTEL Discord bot
        Creates RSI profile, social media, and reputation integrations
        """
        results = {}
        
        try:
            # 1. RSI Profile Integration
            rsi_integration = await self.create_custom_integration(
                integration_name="cartel_rsi_profile",
                endpoint_url="https://robertsspaceindustries.com/citizens/{rsi_handle}",
                method="GET",
                headers={'User-Agent': 'CARTEL-Bot/1.0'}
            )
            results['rsi_profile'] = rsi_integration
            
            # 2. Social Media Verification Integration
            social_integration = await self.create_custom_integration(
                integration_name="cartel_social_verify",
                endpoint_url="https://api.socialmedia-aggregator.com/v1/profile/{discord_id}",
                method="POST",
                headers={'Content-Type': 'application/json'}
            )
            results['social_verify'] = social_integration
            
            # 3. Reputation Scoring Integration
            reputation_integration = await self.create_custom_integration(
                integration_name="cartel_reputation_score",
                endpoint_url="https://api.reputation-service.com/v1/score",
                method="POST",
                headers={'Content-Type': 'application/json'}
            )
            results['reputation_score'] = reputation_integration
            
            logger.info("✅ Setup default Parent.gg integrations for CARTEL bot")
            return {'success': True, 'integrations': results}
            
        except Exception as e:
            logger.error(f"Error setting up default integrations: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_integration_variables(self, integration_name: str) -> List[str]:
        """
        Get available variables from a Parent.gg integration
        Returns list of variables that can be used in Discord messages
        """
        try:
            if not self.api_key:
                return []
                
            session = await self.get_session()
            url = f"{self.panel_url}/api/integrations/{integration_name}/variables"
            
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    variables = data.get('variables', [])
                    logger.info(f"✅ Retrieved {len(variables)} variables for integration {integration_name}")
                    return variables
                else:
                    logger.error(f"Error getting variables for {integration_name}: {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error getting integration variables: {e}")
            return []

# Global instance for CARTEL Discord bot
parent_gg_service = ParentGGService()