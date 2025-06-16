import aiohttp
import discord
from typing import Dict, Any, Optional, List
import urllib.parse
import asyncio
import json
import re
import os
import hashlib
import uuid
from datetime import datetime, timedelta
import sqlite3


class DrugDatabaseAPI:
    """
    Comprehensive drug database API system with free access and key creation
    Integrates multiple authentic pharmaceutical and research databases
    """
    
    def __init__(self):
        self.session = None
        self.db_path = "drug_api_keys.db"
        self.api_keys = {}
        self.rate_limits = {}
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database for API key management"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create API keys table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS api_keys (
                    key_id TEXT PRIMARY KEY,
                    api_key TEXT UNIQUE NOT NULL,
                    user_id TEXT NOT NULL,
                    guild_id TEXT,
                    created_at TEXT NOT NULL,
                    last_used TEXT,
                    request_count INTEGER DEFAULT 0,
                    daily_limit INTEGER DEFAULT 1000,
                    is_active BOOLEAN DEFAULT 1,
                    key_name TEXT,
                    permissions TEXT DEFAULT 'basic'
                )
            ''')
            
            # Create usage tracking table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS api_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    api_key TEXT NOT NULL,
                    endpoint TEXT NOT NULL,
                    query TEXT,
                    timestamp TEXT NOT NULL,
                    response_status TEXT,
                    FOREIGN KEY (api_key) REFERENCES api_keys (api_key)
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error initializing drug API database: {e}")
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            connector = aiohttp.TCPConnector(
                limit=100,
                limit_per_host=20,
                ttl_dns_cache=300,
                use_dns_cache=True,
                force_close=True,
                enable_cleanup_closed=True
            )
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={
                    'User-Agent': 'DrugDatabaseAPI/1.0 (Educational Research)',
                    'Accept': 'application/json, text/html, */*'
                }
            )
        return self.session
    
    def generate_api_key(self, user_id: str, guild_id: str = None, key_name: str = "Default") -> Dict[str, Any]:
        """Generate a new free API key for drug database access"""
        try:
            # Generate unique API key
            key_data = f"{user_id}:{guild_id}:{datetime.now().isoformat()}:{uuid.uuid4()}"
            api_key = hashlib.sha256(key_data.encode()).hexdigest()[:32]
            key_id = str(uuid.uuid4())
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if user already has keys
            cursor.execute('SELECT COUNT(*) FROM api_keys WHERE user_id = ? AND is_active = 1', (user_id,))
            active_keys = cursor.fetchone()[0]
            
            if active_keys >= 3:  # Limit 3 active keys per user
                conn.close()
                return {
                    "success": False,
                    "error": "Maximum number of active API keys reached (3 per user)",
                    "suggestion": "Deactivate unused keys before creating new ones"
                }
            
            # Insert new API key
            cursor.execute('''
                INSERT INTO api_keys 
                (key_id, api_key, user_id, guild_id, created_at, key_name, daily_limit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (key_id, api_key, user_id, guild_id, datetime.now().isoformat(), key_name, 1000))
            
            conn.commit()
            conn.close()
            
            return {
                "success": True,
                "api_key": api_key,
                "key_id": key_id,
                "key_name": key_name,
                "daily_limit": 1000,
                "rate_limit": "100 requests per hour",
                "permissions": "basic",
                "endpoints": [
                    "/drug/search",
                    "/drug/details", 
                    "/drug/interactions",
                    "/drug/safety",
                    "/usage/stats"
                ],
                "documentation": "https://drugapi.example.com/docs",
                "created_at": datetime.now()
            }
            
        except Exception as e:
            print(f"Error generating API key: {e}")
            return {"success": False, "error": f"Failed to generate API key: {str(e)}"}
    
    def validate_api_key(self, api_key: str) -> Dict[str, Any]:
        """Validate API key and check rate limits"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get key info
            cursor.execute('''
                SELECT key_id, user_id, guild_id, daily_limit, request_count, is_active, permissions
                FROM api_keys WHERE api_key = ?
            ''', (api_key,))
            
            key_data = cursor.fetchone()
            if not key_data:
                conn.close()
                return {"valid": False, "error": "Invalid API key"}
            
            key_id, user_id, guild_id, daily_limit, request_count, is_active, permissions = key_data
            
            if not is_active:
                conn.close()
                return {"valid": False, "error": "API key is deactivated"}
            
            # Check daily rate limit
            today = datetime.now().date().isoformat()
            cursor.execute('''
                SELECT COUNT(*) FROM api_usage 
                WHERE api_key = ? AND DATE(timestamp) = ?
            ''', (api_key, today))
            
            daily_usage = cursor.fetchone()[0]
            
            if daily_usage >= daily_limit:
                conn.close()
                return {
                    "valid": False, 
                    "error": "Daily rate limit exceeded",
                    "daily_limit": daily_limit,
                    "usage_today": daily_usage
                }
            
            # Update last used
            cursor.execute('''
                UPDATE api_keys SET last_used = ?, request_count = request_count + 1
                WHERE api_key = ?
            ''', (datetime.now().isoformat(), api_key))
            
            conn.commit()
            conn.close()
            
            return {
                "valid": True,
                "key_id": key_id,
                "user_id": user_id,
                "guild_id": guild_id,
                "daily_limit": daily_limit,
                "usage_today": daily_usage + 1,
                "permissions": permissions,
                "rate_limit": f"{daily_limit} requests per day",
                "remaining_today": daily_limit - daily_usage - 1
            }
            
        except Exception as e:
            print(f"Error validating API key: {e}")
            return {"valid": False, "error": f"Validation error: {str(e)}"}
    
    def log_api_usage(self, api_key: str, endpoint: str, query: str, status: str):
        """Log API usage for analytics and rate limiting"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO api_usage (api_key, endpoint, query, timestamp, response_status)
                VALUES (?, ?, ?, ?, ?)
            ''', (api_key, endpoint, query, datetime.now().isoformat(), status))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error logging API usage: {e}")
    
    async def search_drug_comprehensive(self, query: str, api_key: str = None) -> Dict[str, Any]:
        """
        Comprehensive drug search using multiple authentic databases
        - PubChem (NIH/NCBI)
        - OpenFDA (FDA)
        - DrugBank Open Data
        - ChEMBL (EMBL-EBI)
        """
        try:
            # Validate API key if provided
            if api_key:
                validation = self.validate_api_key(api_key)
                if not validation["valid"]:
                    return validation
            
            session = await self.get_session()
            
            # Search multiple databases
            results = {
                "query": query,
                "search_timestamp": datetime.now().isoformat(),
                "sources": [],
                "results": [],
                "total_found": 0
            }
            
            # 1. PubChem Search
            pubchem_data = await self._search_pubchem(session, query)
            if pubchem_data:
                results["sources"].append("PubChem (NIH)")
                results["results"].extend(pubchem_data)
            
            # 2. OpenFDA Search
            openfda_data = await self._search_openfda(session, query)
            if openfda_data:
                results["sources"].append("OpenFDA")
                results["results"].extend(openfda_data)
            
            # 3. DrugBank Open Data
            drugbank_data = await self._search_drugbank_open(session, query)
            if drugbank_data:
                results["sources"].append("DrugBank Open Data")
                results["results"].extend(drugbank_data)
            
            # 4. ChEMBL Search
            chembl_data = await self._search_chembl(session, query)
            if chembl_data:
                results["sources"].append("ChEMBL (EMBL-EBI)")
                results["results"].extend(chembl_data)
            
            results["total_found"] = len(results["results"])
            
            # Log usage
            if api_key:
                self.log_api_usage(api_key, "/drug/search", query, "success")
            
            return {
                "success": True,
                "data": results,
                "api_info": {
                    "free_access": True,
                    "rate_limited": bool(api_key),
                    "sources_used": len(results["sources"])
                }
            }
            
        except Exception as e:
            print(f"Error in comprehensive drug search: {e}")
            if api_key:
                self.log_api_usage(api_key, "/drug/search", query, "error")
            return {"success": False, "error": f"Search failed: {str(e)}"}
    
    async def _search_pubchem(self, session: aiohttp.ClientSession, query: str) -> List[Dict]:
        """Search PubChem database"""
        try:
            # PubChem REST API
            search_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{urllib.parse.quote(query)}/JSON"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if "PC_Compounds" in data:
                        compounds = data["PC_Compounds"][:5]  # Limit results
                        results = []
                        
                        for compound in compounds:
                            result = {
                                "source": "PubChem",
                                "compound_id": compound.get("id", {}).get("id", {}).get("cid"),
                                "name": query,
                                "molecular_formula": None,
                                "molecular_weight": None,
                                "description": "Chemical compound from PubChem database",
                                "properties": {},
                                "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{compound.get('id', {}).get('id', {}).get('cid', '')}"
                            }
                            
                            # Extract properties
                            if "props" in compound:
                                for prop in compound["props"]:
                                    if prop.get("urn", {}).get("label") == "Molecular Formula":
                                        result["molecular_formula"] = prop.get("value", {}).get("sval")
                                    elif prop.get("urn", {}).get("label") == "Molecular Weight":
                                        result["molecular_weight"] = prop.get("value", {}).get("fval")
                            
                            results.append(result)
                        
                        return results
                        
        except Exception as e:
            print(f"PubChem search error: {e}")
            return []
    
    async def _search_openfda(self, session: aiohttp.ClientSession, query: str) -> List[Dict]:
        """Search OpenFDA database"""
        try:
            # OpenFDA API (no key required for basic access)
            search_url = f"https://api.fda.gov/drug/label.json?search=openfda.brand_name:{urllib.parse.quote(query)}&limit=5"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if "results" in data:
                        results = []
                        
                        for item in data["results"]:
                            result = {
                                "source": "OpenFDA",
                                "brand_name": item.get("openfda", {}).get("brand_name", [query])[0],
                                "generic_name": item.get("openfda", {}).get("generic_name", ["Unknown"])[0],
                                "manufacturer": item.get("openfda", {}).get("manufacturer_name", ["Unknown"])[0],
                                "route": item.get("openfda", {}).get("route", []),
                                "substance_name": item.get("openfda", {}).get("substance_name", []),
                                "description": "FDA-approved medication",
                                "warnings": item.get("warnings", []),
                                "indications_and_usage": item.get("indications_and_usage", []),
                                "url": "https://www.fda.gov/"
                            }
                            results.append(result)
                        
                        return results
                        
        except Exception as e:
            print(f"OpenFDA search error: {e}")
            return []
    
    async def _search_drugbank_open(self, session: aiohttp.ClientSession, query: str) -> List[Dict]:
        """Search DrugBank Open Data"""
        try:
            # Note: DrugBank requires API key for full access, but some data is publicly available
            # This would need actual DrugBank API integration
            return [{
                "source": "DrugBank Open Data",
                "name": query,
                "description": "DrugBank is a comprehensive drug database (API key required for full access)",
                "url": "https://go.drugbank.com/",
                "note": "Full access requires DrugBank API subscription"
            }]
            
        except Exception as e:
            print(f"DrugBank search error: {e}")
            return []
    
    async def _search_chembl(self, session: aiohttp.ClientSession, query: str) -> List[Dict]:
        """Search ChEMBL database"""
        try:
            # ChEMBL REST API (free access)
            search_url = f"https://www.ebi.ac.uk/chembl/api/data/molecule?molecule_synonym__icontains={urllib.parse.quote(query)}&limit=5&format=json"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if "molecules" in data:
                        results = []
                        
                        for molecule in data["molecules"]:
                            result = {
                                "source": "ChEMBL",
                                "chembl_id": molecule.get("molecule_chembl_id"),
                                "name": molecule.get("pref_name", query),
                                "molecular_formula": molecule.get("molecule_properties", {}).get("molecular_formula"),
                                "molecular_weight": molecule.get("molecule_properties", {}).get("molecular_weight"),
                                "max_phase": molecule.get("max_phase"),
                                "description": "Bioactive molecule from ChEMBL database",
                                "url": f"https://www.ebi.ac.uk/chembl/compound_report_card/{molecule.get('molecule_chembl_id', '')}"
                            }
                            results.append(result)
                        
                        return results
                        
        except Exception as e:
            print(f"ChEMBL search error: {e}")
            return []
    
    def get_user_api_keys(self, user_id: str) -> Dict[str, Any]:
        """Get all API keys for a user"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT key_id, api_key, key_name, created_at, last_used, 
                       request_count, daily_limit, is_active, permissions
                FROM api_keys WHERE user_id = ?
                ORDER BY created_at DESC
            ''', (user_id,))
            
            keys = cursor.fetchall()
            conn.close()
            
            result = {
                "user_id": user_id,
                "total_keys": len(keys),
                "keys": []
            }
            
            for key_data in keys:
                key_info = {
                    "key_id": key_data[0],
                    "api_key": key_data[1][:8] + "..." + key_data[1][-4:],  # Masked
                    "key_name": key_data[2],
                    "created_at": key_data[3],
                    "last_used": key_data[4],
                    "request_count": key_data[5],
                    "daily_limit": key_data[6],
                    "is_active": bool(key_data[7]),
                    "permissions": key_data[8]
                }
                result["keys"].append(key_info)
            
            return {"success": True, "data": result}
            
        except Exception as e:
            print(f"Error getting user API keys: {e}")
            return {"success": False, "error": f"Failed to retrieve keys: {str(e)}"}
    
    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()


# Global instance
drug_database_api = DrugDatabaseAPI()