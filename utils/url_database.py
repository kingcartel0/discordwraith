#!/usr/bin/env python3
"""
URL Database System for CARTEL Bot
Handles storage, retrieval, and management of URLs with metadata
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import urllib.parse
import hashlib
import re

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class URLDatabase:
    """Handles database operations for URL storage and management"""
    
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required")
        self._init_database()
    
    def _init_database(self):
        """Initialize the database and create tables if they don't exist"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Create urls table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS urls (
                            id SERIAL PRIMARY KEY,
                            url TEXT NOT NULL,
                            url_hash TEXT UNIQUE NOT NULL,
                            title TEXT,
                            description TEXT,
                            domain TEXT,
                            protocol TEXT,
                            path TEXT,
                            query_params TEXT,
                            fragment TEXT,
                            is_valid BOOLEAN DEFAULT true,
                            is_active BOOLEAN DEFAULT true,
                            added_by BIGINT,
                            guild_id BIGINT,
                            channel_id BIGINT,
                            message_id BIGINT,
                            tags TEXT[],
                            category TEXT,
                            click_count INTEGER DEFAULT 0,
                            last_accessed TIMESTAMP,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    ''')
                    
                    # Create url_categories table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS url_categories (
                            id SERIAL PRIMARY KEY,
                            name TEXT UNIQUE NOT NULL,
                            description TEXT,
                            color TEXT DEFAULT '#007bff',
                            icon TEXT DEFAULT '🔗',
                            guild_id BIGINT,
                            created_by BIGINT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    ''')
                    
                    # Create url_access_logs table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS url_access_logs (
                            id SERIAL PRIMARY KEY,
                            url_id INTEGER REFERENCES urls(id) ON DELETE CASCADE,
                            accessed_by BIGINT,
                            guild_id BIGINT,
                            access_type TEXT DEFAULT 'click',
                            user_agent TEXT,
                            ip_address TEXT,
                            referrer TEXT,
                            accessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    ''')
                    
                    # Create url_bookmarks table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS url_bookmarks (
                            id SERIAL PRIMARY KEY,
                            url_id INTEGER REFERENCES urls(id) ON DELETE CASCADE,
                            user_id BIGINT NOT NULL,
                            guild_id BIGINT,
                            bookmark_name TEXT,
                            is_private BOOLEAN DEFAULT false,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            UNIQUE(url_id, user_id, guild_id)
                        )
                    ''')
                    
                    # Create indexes for better performance
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_urls_hash ON urls(url_hash)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_urls_guild_id ON urls(guild_id)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_urls_domain ON urls(domain)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_urls_category ON urls(category)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_urls_created_at ON urls(created_at)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_url_access_logs_url_id ON url_access_logs(url_id)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_url_bookmarks_user_id ON url_bookmarks(user_id)
                    ''')
                    
                    conn.commit()
                    logger.info("URL database initialized successfully")
                    
        except psycopg2.Error as e:
            logger.error(f"Error initializing URL database: {e}")
            raise
    
    def _generate_url_hash(self, url: str) -> str:
        """Generate a unique hash for the URL"""
        return hashlib.sha256(url.encode('utf-8')).hexdigest()[:16]
    
    def _parse_url(self, url: str) -> Dict[str, str]:
        """Parse URL into components"""
        try:
            parsed = urllib.parse.urlparse(url)
            return {
                'protocol': parsed.scheme,
                'domain': parsed.netloc,
                'path': parsed.path,
                'query_params': parsed.query,
                'fragment': parsed.fragment
            }
        except Exception as e:
            logger.error(f"Error parsing URL {url}: {e}")
            return {}
    
    def _validate_url(self, url: str) -> bool:
        """Validate if URL is properly formatted"""
        try:
            result = urllib.parse.urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def add_url(self, url: str, title: str = None, description: str = None, 
                added_by: int = None, guild_id: int = None, channel_id: int = None,
                message_id: int = None, tags: List[str] = None, category: str = None) -> Optional[int]:
        """Add a new URL to the database"""
        try:
            # Validate URL
            if not self._validate_url(url):
                logger.error(f"Invalid URL format: {url}")
                return None
            
            url_hash = self._generate_url_hash(url)
            url_components = self._parse_url(url)
            
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Check if URL already exists
                    cursor.execute("SELECT id FROM urls WHERE url_hash = %s", (url_hash,))
                    existing = cursor.fetchone()
                    
                    if existing:
                        # Update existing URL
                        cursor.execute("""
                            UPDATE urls SET 
                                title = COALESCE(%s, title),
                                description = COALESCE(%s, description),
                                tags = COALESCE(%s, tags),
                                category = COALESCE(%s, category),
                                updated_at = CURRENT_TIMESTAMP
                            WHERE url_hash = %s
                            RETURNING id
                        """, (title, description, tags, category, url_hash))
                        return cursor.fetchone()[0]
                    else:
                        # Insert new URL
                        cursor.execute("""
                            INSERT INTO urls (
                                url, url_hash, title, description, domain, protocol, 
                                path, query_params, fragment, added_by, guild_id, 
                                channel_id, message_id, tags, category
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            RETURNING id
                        """, (
                            url, url_hash, title, description, url_components.get('domain'),
                            url_components.get('protocol'), url_components.get('path'),
                            url_components.get('query_params'), url_components.get('fragment'),
                            added_by, guild_id, channel_id, message_id, tags, category
                        ))
                        
                        url_id = cursor.fetchone()[0]
                        conn.commit()
                        logger.info(f"Added new URL with ID: {url_id}")
                        return url_id
                        
        except psycopg2.Error as e:
            logger.error(f"Database error when adding URL: {e}")
            return None
        except Exception as e:
            logger.error(f"Error adding URL: {e}")
            return None
    
    def get_url(self, url_id: int) -> Optional[Dict[str, Any]]:
        """Get URL by ID"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM urls WHERE id = %s", (url_id,))
                    result = cursor.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            logger.error(f"Error getting URL {url_id}: {e}")
            return None
    
    def get_url_by_hash(self, url_hash: str) -> Optional[Dict[str, Any]]:
        """Get URL by hash"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM urls WHERE url_hash = %s", (url_hash,))
                    result = cursor.fetchone()
                    return dict(result) if result else None
        except Exception as e:
            logger.error(f"Error getting URL by hash {url_hash}: {e}")
            return None
    
    def search_urls(self, query: str = None, guild_id: int = None, category: str = None,
                   tags: List[str] = None, domain: str = None, limit: int = 50,
                   offset: int = 0) -> List[Dict[str, Any]]:
        """Search URLs with various filters"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Build dynamic query
                    where_conditions = ["is_active = true"]
                    params = []
                    
                    if query:
                        where_conditions.append("(title ILIKE %s OR description ILIKE %s OR url ILIKE %s)")
                        query_param = f"%{query}%"
                        params.extend([query_param, query_param, query_param])
                    
                    if guild_id:
                        where_conditions.append("guild_id = %s")
                        params.append(guild_id)
                    
                    if category:
                        where_conditions.append("category = %s")
                        params.append(category)
                    
                    if domain:
                        where_conditions.append("domain = %s")
                        params.append(domain)
                    
                    if tags:
                        where_conditions.append("tags && %s")
                        params.append(tags)
                    
                    query_sql = f"""
                        SELECT * FROM urls 
                        WHERE {' AND '.join(where_conditions)}
                        ORDER BY created_at DESC
                        LIMIT %s OFFSET %s
                    """
                    params.extend([limit, offset])
                    
                    cursor.execute(query_sql, params)
                    results = cursor.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Error searching URLs: {e}")
            return []
    
    def increment_click_count(self, url_id: int, accessed_by: int = None, 
                             guild_id: int = None, user_agent: str = None,
                             ip_address: str = None, referrer: str = None) -> bool:
        """Increment click count and log access"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Update click count
                    cursor.execute("""
                        UPDATE urls SET 
                            click_count = click_count + 1,
                            last_accessed = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (url_id,))
                    
                    # Log access
                    cursor.execute("""
                        INSERT INTO url_access_logs 
                        (url_id, accessed_by, guild_id, user_agent, ip_address, referrer)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (url_id, accessed_by, guild_id, user_agent, ip_address, referrer))
                    
                    conn.commit()
                    return True
                    
        except Exception as e:
            logger.error(f"Error incrementing click count: {e}")
            return False
    
    def add_bookmark(self, url_id: int, user_id: int, guild_id: int = None,
                    bookmark_name: str = None, is_private: bool = False) -> bool:
        """Add URL to user's bookmarks"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO url_bookmarks (url_id, user_id, guild_id, bookmark_name, is_private)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (url_id, user_id, guild_id) DO NOTHING
                    """, (url_id, user_id, guild_id, bookmark_name, is_private))
                    
                    conn.commit()
                    return cursor.rowcount > 0
                    
        except Exception as e:
            logger.error(f"Error adding bookmark: {e}")
            return False
    
    def remove_bookmark(self, url_id: int, user_id: int, guild_id: int = None) -> bool:
        """Remove URL from user's bookmarks"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM url_bookmarks 
                        WHERE url_id = %s AND user_id = %s AND guild_id = %s
                    """, (url_id, user_id, guild_id))
                    
                    conn.commit()
                    return cursor.rowcount > 0
                    
        except Exception as e:
            logger.error(f"Error removing bookmark: {e}")
            return False
    
    def get_user_bookmarks(self, user_id: int, guild_id: int = None) -> List[Dict[str, Any]]:
        """Get user's bookmarked URLs"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT u.*, b.bookmark_name, b.is_private, b.created_at as bookmarked_at
                        FROM urls u
                        JOIN url_bookmarks b ON u.id = b.url_id
                        WHERE b.user_id = %s AND (b.guild_id = %s OR b.guild_id IS NULL)
                        ORDER BY b.created_at DESC
                    """, (user_id, guild_id))
                    
                    results = cursor.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Error getting user bookmarks: {e}")
            return []
    
    def add_category(self, name: str, description: str = None, color: str = '#007bff',
                    icon: str = '🔗', guild_id: int = None, created_by: int = None) -> Optional[int]:
        """Add a new URL category"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO url_categories (name, description, color, icon, guild_id, created_by)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (name) DO NOTHING
                        RETURNING id
                    """, (name, description, color, icon, guild_id, created_by))
                    
                    result = cursor.fetchone()
                    if result:
                        conn.commit()
                        return result[0]
                    return None
                    
        except Exception as e:
            logger.error(f"Error adding category: {e}")
            return None
    
    def get_categories(self, guild_id: int = None) -> List[Dict[str, Any]]:
        """Get all URL categories"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    if guild_id:
                        cursor.execute("""
                            SELECT * FROM url_categories 
                            WHERE guild_id = %s OR guild_id IS NULL
                            ORDER BY name
                        """, (guild_id,))
                    else:
                        cursor.execute("SELECT * FROM url_categories ORDER BY name")
                    
                    results = cursor.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []
    
    def get_url_stats(self, guild_id: int = None) -> Dict[str, Any]:
        """Get URL statistics"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    stats = {}
                    
                    # Basic counts
                    where_clause = "WHERE guild_id = %s" if guild_id else ""
                    params = [guild_id] if guild_id else []
                    
                    cursor.execute(f"SELECT COUNT(*) as total_urls FROM urls {where_clause}", params)
                    stats['total_urls'] = cursor.fetchone()['total_urls']
                    
                    cursor.execute(f"SELECT COUNT(*) as active_urls FROM urls {where_clause} AND is_active = true", params)
                    stats['active_urls'] = cursor.fetchone()['active_urls']
                    
                    cursor.execute(f"SELECT SUM(click_count) as total_clicks FROM urls {where_clause}", params)
                    stats['total_clicks'] = cursor.fetchone()['total_clicks'] or 0
                    
                    # Top domains
                    cursor.execute(f"""
                        SELECT domain, COUNT(*) as count 
                        FROM urls {where_clause}
                        GROUP BY domain 
                        ORDER BY count DESC 
                        LIMIT 10
                    """, params)
                    stats['top_domains'] = [dict(row) for row in cursor.fetchall()]
                    
                    # Top categories
                    cursor.execute(f"""
                        SELECT category, COUNT(*) as count 
                        FROM urls {where_clause} AND category IS NOT NULL
                        GROUP BY category 
                        ORDER BY count DESC 
                        LIMIT 10
                    """, params)
                    stats['top_categories'] = [dict(row) for row in cursor.fetchall()]
                    
                    return stats
                    
        except Exception as e:
            logger.error(f"Error getting URL stats: {e}")
            return {}
    
    def cleanup_old_urls(self, days: int = 365) -> int:
        """Clean up old inactive URLs"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM urls 
                        WHERE created_at < NOW() - INTERVAL '%s days'
                        AND is_active = false
                        AND click_count = 0
                    """, (days,))
                    
                    removed_count = cursor.rowcount
                    conn.commit()
                    
                    logger.info(f"Cleaned up {removed_count} old URLs")
                    return removed_count
                    
        except Exception as e:
            logger.error(f"Error cleaning up old URLs: {e}")
            return 0

# Initialize global URL database instance
try:
    url_db = URLDatabase()
    logger.info("URL database system initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize URL database: {e}")
    url_db = None