"""
Member Audit System
Scans existing server members for mutual server compliance
"""

import discord
import logging
import asyncio
from typing import List, Dict, Optional
from .database_connection import db_manager
from .membership_screening import get_membership_screening

logger = logging.getLogger(__name__)

class MemberAuditSystem:
    """System for auditing existing members against screening criteria"""
    
    def __init__(self, bot):
        self.bot = bot
        self.screening_system = get_membership_screening(bot)
        self.init_database()
    
    def init_database(self):
        """Initialize member audit database tables"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available for member audit")
                return
                
            # Create member audit results table
            create_audit_table = '''
                CREATE TABLE IF NOT EXISTS member_audit_results (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    user_id BIGINT NOT NULL,
                    username TEXT NOT NULL,
                    join_date TIMESTAMP,
                    mutual_servers INTEGER DEFAULT 0,
                    mutual_friends INTEGER DEFAULT 0,
                    meets_requirements BOOLEAN DEFAULT FALSE,
                    risk_level VARCHAR(20) DEFAULT 'LOW',
                    audit_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT,
                    UNIQUE(guild_id, user_id, audit_date::date)
                )
            '''
            db_manager.execute_query(create_audit_table)
            
            # Create audit summary table
            create_summary_table = '''
                CREATE TABLE IF NOT EXISTS member_audit_summary (
                    guild_id BIGINT PRIMARY KEY,
                    total_members INTEGER DEFAULT 0,
                    compliant_members INTEGER DEFAULT 0,
                    non_compliant_members INTEGER DEFAULT 0,
                    high_risk_members INTEGER DEFAULT 0,
                    last_audit TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    audit_duration_seconds INTEGER DEFAULT 0
                )
            '''
            db_manager.execute_query(create_summary_table)
            
            logger.info("Member audit database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing member audit database: {e}")
    
    async def audit_all_members(self, guild: discord.Guild, exclude_bots: bool = True) -> Dict:
        """Audit all members in a guild for mutual server compliance"""
        try:
            start_time = asyncio.get_event_loop().time()
            
            # Get screening config
            config = await self.screening_system.get_screening_config(guild.id)
            if not config or not config.get('enabled'):
                logger.warning(f"Screening not enabled for guild {guild.id}")
                return {"error": "Screening not enabled"}
            
            # Clear previous audit results for today
            await self.clear_todays_audit(guild.id)
            
            total_members = 0
            compliant_members = 0
            non_compliant_members = 0
            high_risk_members = 0
            audit_results = []
            
            logger.info(f"Starting member audit for guild {guild.name} ({guild.id})")
            
            # Process members in batches to avoid rate limits
            batch_size = 10
            members = [member for member in guild.members if not (exclude_bots and member.bot)]
            
            for i in range(0, len(members), batch_size):
                batch = members[i:i + batch_size]
                
                # Process batch
                batch_tasks = []
                for member in batch:
                    batch_tasks.append(self.audit_single_member(guild, member, config))
                
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                for result in batch_results:
                    if isinstance(result, Exception):
                        logger.error(f"Error auditing member: {result}")
                        continue
                    
                    if result:
                        audit_results.append(result)
                        total_members += 1
                        
                        if result['meets_requirements']:
                            compliant_members += 1
                        else:
                            non_compliant_members += 1
                            
                        if result['risk_level'] == 'HIGH':
                            high_risk_members += 1
                
                # Add small delay between batches
                await asyncio.sleep(1)
                
                # Log progress
                if i % 50 == 0:
                    logger.info(f"Audited {min(i + batch_size, len(members))}/{len(members)} members")
            
            end_time = asyncio.get_event_loop().time()
            duration = int(end_time - start_time)
            
            # Save audit summary
            await self.save_audit_summary(
                guild.id, total_members, compliant_members, 
                non_compliant_members, high_risk_members, duration
            )
            
            summary = {
                "guild_id": guild.id,
                "guild_name": guild.name,
                "total_members": total_members,
                "compliant_members": compliant_members,
                "non_compliant_members": non_compliant_members,
                "high_risk_members": high_risk_members,
                "compliance_rate": round((compliant_members / total_members * 100), 2) if total_members > 0 else 0,
                "duration_seconds": duration,
                "audit_results": audit_results
            }
            
            logger.info(f"Member audit completed for {guild.name}: {compliant_members}/{total_members} compliant ({summary['compliance_rate']}%)")
            
            return summary
            
        except Exception as e:
            logger.error(f"Error during member audit: {e}")
            import traceback
            traceback.print_exc()
            return {"error": str(e)}
    
    async def audit_single_member(self, guild: discord.Guild, member: discord.Member, config: dict) -> Optional[Dict]:
        """Audit a single member against screening criteria"""
        try:
            # Get mutual servers and friends
            mutual_servers = await self.screening_system.get_mutual_servers(member)
            mutual_friends = await self.screening_system.get_mutual_friends(member)
            
            # Check if meets requirements
            meets_requirements = True
            risk_level = "LOW"
            notes = []
            
            # Check mutual servers requirement
            if config.get('require_mutual_servers'):
                min_servers = config.get('minimum_mutual_servers', 1)
                if len(mutual_servers) < min_servers:
                    meets_requirements = False
                    notes.append(f"Insufficient mutual servers ({len(mutual_servers)} < {min_servers})")
                    risk_level = "HIGH" if len(mutual_servers) == 0 else "MEDIUM"
            
            # Check mutual friends requirement
            if config.get('require_mutual_friends'):
                min_friends = config.get('minimum_mutual_friends', 1)
                if len(mutual_friends) < min_friends:
                    meets_requirements = False
                    notes.append(f"Insufficient mutual friends ({len(mutual_friends)} < {min_friends})")
                    if risk_level != "HIGH":
                        risk_level = "MEDIUM"
            
            # Check account age (additional risk factor)
            account_age_days = (discord.utils.utcnow() - member.created_at).days
            if account_age_days < 30:
                notes.append(f"New account ({account_age_days} days old)")
                if not meets_requirements:
                    risk_level = "HIGH"
            
            # Check whitelist/blacklist
            if member.id in config.get('whitelist_user_ids', []):
                meets_requirements = True
                risk_level = "LOW"
                notes.append("User whitelisted")
            elif member.id in config.get('blacklist_user_ids', []):
                meets_requirements = False
                risk_level = "HIGH"
                notes.append("User blacklisted")
            
            result = {
                "user_id": member.id,
                "username": str(member),
                "display_name": member.display_name,
                "join_date": member.joined_at,
                "mutual_servers": len(mutual_servers),
                "mutual_friends": len(mutual_friends),
                "meets_requirements": meets_requirements,
                "risk_level": risk_level,
                "notes": "; ".join(notes),
                "account_age_days": account_age_days,
                "mutual_server_names": [guild.name for guild in mutual_servers[:5]]  # Limit for readability
            }
            
            # Save to database
            await self.save_audit_result(guild.id, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error auditing member {member}: {e}")
            return None
    
    async def save_audit_result(self, guild_id: int, result: dict):
        """Save individual audit result to database"""
        try:
            query = '''
                INSERT INTO member_audit_results 
                (guild_id, user_id, username, join_date, mutual_servers, 
                 mutual_friends, meets_requirements, risk_level, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id, user_id, audit_date::date) DO UPDATE SET
                    username = EXCLUDED.username,
                    mutual_servers = EXCLUDED.mutual_servers,
                    mutual_friends = EXCLUDED.mutual_friends,
                    meets_requirements = EXCLUDED.meets_requirements,
                    risk_level = EXCLUDED.risk_level,
                    notes = EXCLUDED.notes,
                    audit_date = CURRENT_TIMESTAMP
            '''
            
            db_manager.execute_query(query, (
                guild_id,
                result['user_id'],
                result['username'],
                result['join_date'],
                result['mutual_servers'],
                result['mutual_friends'],
                result['meets_requirements'],
                result['risk_level'],
                result['notes']
            ))
            
        except Exception as e:
            logger.error(f"Error saving audit result: {e}")
    
    async def save_audit_summary(self, guild_id: int, total: int, compliant: int, 
                                non_compliant: int, high_risk: int, duration: int):
        """Save audit summary to database"""
        try:
            query = '''
                INSERT INTO member_audit_summary 
                (guild_id, total_members, compliant_members, non_compliant_members, 
                 high_risk_members, audit_duration_seconds)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id) DO UPDATE SET
                    total_members = EXCLUDED.total_members,
                    compliant_members = EXCLUDED.compliant_members,
                    non_compliant_members = EXCLUDED.non_compliant_members,
                    high_risk_members = EXCLUDED.high_risk_members,
                    last_audit = CURRENT_TIMESTAMP,
                    audit_duration_seconds = EXCLUDED.audit_duration_seconds
            '''
            
            db_manager.execute_query(query, (
                guild_id, total, compliant, non_compliant, high_risk, duration
            ))
            
        except Exception as e:
            logger.error(f"Error saving audit summary: {e}")
    
    async def clear_todays_audit(self, guild_id: int):
        """Clear today's audit results before starting new audit"""
        try:
            query = '''
                DELETE FROM member_audit_results 
                WHERE guild_id = %s AND audit_date::date = CURRENT_DATE
            '''
            db_manager.execute_query(query, (guild_id,))
            
        except Exception as e:
            logger.error(f"Error clearing today's audit: {e}")
    
    async def get_non_compliant_members(self, guild_id: int, risk_level: str = None) -> List[Dict]:
        """Get list of non-compliant members from latest audit"""
        try:
            base_query = '''
                SELECT user_id, username, mutual_servers, mutual_friends, 
                       risk_level, notes, audit_date
                FROM member_audit_results 
                WHERE guild_id = %s AND meets_requirements = FALSE
                  AND audit_date::date = CURRENT_DATE
            '''
            
            params = [guild_id]
            
            if risk_level:
                base_query += ' AND risk_level = %s'
                params.append(risk_level)
            
            base_query += ' ORDER BY risk_level DESC, mutual_servers ASC'
            
            results = db_manager.execute_query(base_query, tuple(params), fetch_all=True)
            return results or []
            
        except Exception as e:
            logger.error(f"Error getting non-compliant members: {e}")
            return []
    
    async def get_audit_summary(self, guild_id: int) -> Optional[Dict]:
        """Get latest audit summary for guild"""
        try:
            query = '''
                SELECT * FROM member_audit_summary 
                WHERE guild_id = %s
            '''
            result = db_manager.execute_query(query, (guild_id,), fetch_one=True)
            return result
            
        except Exception as e:
            logger.error(f"Error getting audit summary: {e}")
            return None

# Global instance
member_audit_system = None

def get_member_audit_system(bot):
    """Get or create member audit system instance"""
    global member_audit_system
    if member_audit_system is None:
        member_audit_system = MemberAuditSystem(bot)
    return member_audit_system