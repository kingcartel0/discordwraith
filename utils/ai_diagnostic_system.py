#!/usr/bin/env python3
"""
AI-Powered Diagnostic System for Bot Health Monitoring
Supports: OpenAI GPT-4o, Google Gemini Pro, Anthropic Claude, Groq, Together AI
"""

import asyncio
import aiohttp
import logging
import os
import json
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import psycopg2
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)

class AIProvidersManager:
    """Manages multiple AI providers for redundancy and load balancing"""
    
    def __init__(self):
        # Initialize all available AI providers
        self.providers = {
            'openai': {
                'api_key': os.environ.get('OPENAI_API_KEY'),
                'base_url': 'https://api.openai.com/v1',
                'model': 'gpt-4o',
                'available': bool(os.environ.get('OPENAI_API_KEY'))
            },
            'gemini': {
                'api_key': os.environ.get('GEMINI_API_KEY'),
                'base_url': 'https://generativelanguage.googleapis.com/v1beta',
                'model': 'gemini-2.5-pro',
                'available': bool(os.environ.get('GEMINI_API_KEY'))
            },
            'anthropic': {
                'api_key': os.environ.get('ANTHROPIC_API_KEY'),
                'base_url': 'https://api.anthropic.com/v1',
                'model': 'claude-sonnet-4-20250514',
                'available': bool(os.environ.get('ANTHROPIC_API_KEY'))
            },
            'groq': {
                'api_key': os.environ.get('GROQ_API_KEY'),
                'base_url': 'https://api.groq.com/openai/v1',
                'model': 'llama-3.3-70b-versatile',
                'available': bool(os.environ.get('GROQ_API_KEY'))
            },
            'together': {
                'api_key': os.environ.get('TOGETHER_API_KEY'),
                'base_url': 'https://api.together.xyz/v1',
                'model': 'meta-llama/Llama-3.3-70B-Instruct-Turbo',
                'available': bool(os.environ.get('TOGETHER_API_KEY'))
            }
        }
        
        self.session = None
        self.database_url = os.environ.get('DATABASE_URL')
        
    async def initialize(self):
        """Initialize the AI providers manager"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=60),
            headers={'User-Agent': 'CARTEL-Bot-Diagnostic-System/1.0'}
        )
        
        # Test all available providers
        available_count = 0
        for provider_name, config in self.providers.items():
            if config['available']:
                try:
                    test_result = await self.test_provider(provider_name)
                    if test_result:
                        available_count += 1
                        logger.info(f"✅ {provider_name.upper()} AI provider ready: {config['model']}")
                    else:
                        config['available'] = False
                        logger.warning(f"❌ {provider_name.upper()} AI provider failed test")
                except Exception as e:
                    config['available'] = False
                    logger.error(f"❌ {provider_name.upper()} AI provider error: {e}")
        
        logger.info(f"🤖 AI Diagnostic System initialized with {available_count}/{len(self.providers)} providers")
        return available_count > 0
    
    async def test_provider(self, provider_name: str) -> bool:
        """Test if an AI provider is working"""
        try:
            config = self.providers[provider_name]
            if not config['available']:
                return False
            
            test_prompt = "Respond with 'OK' if you can process this diagnostic test."
            
            if provider_name == 'openai':
                return await self._test_openai(config, test_prompt)
            elif provider_name == 'gemini':
                return await self._test_gemini(config, test_prompt)
            elif provider_name == 'anthropic':
                return await self._test_anthropic(config, test_prompt)
            elif provider_name == 'groq':
                return await self._test_groq(config, test_prompt)
            elif provider_name == 'together':
                return await self._test_together(config, test_prompt)
            
        except Exception as e:
            logger.error(f"Error testing {provider_name}: {e}")
            return False
    
    async def _test_openai(self, config: Dict, prompt: str) -> bool:
        """Test OpenAI provider"""
        headers = {
            'Authorization': f'Bearer {config["api_key"]}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': config['model'],
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 10
        }
        
        async with self.session.post(f"{config['base_url']}/chat/completions", headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return 'OK' in result.get('choices', [{}])[0].get('message', {}).get('content', '')
        return False
    
    async def _test_gemini(self, config: Dict, prompt: str) -> bool:
        """Test Google Gemini provider"""
        headers = {'Content-Type': 'application/json'}
        
        data = {
            'contents': [{'parts': [{'text': prompt}]}],
            'generationConfig': {'maxOutputTokens': 10}
        }
        
        url = f"{config['base_url']}/models/{config['model']}:generateContent?key={config['api_key']}"
        
        async with self.session.post(url, headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                content = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                return 'OK' in content
        return False
    
    async def _test_anthropic(self, config: Dict, prompt: str) -> bool:
        """Test Anthropic Claude provider"""
        headers = {
            'x-api-key': config['api_key'],
            'Content-Type': 'application/json',
            'anthropic-version': '2023-06-01'
        }
        
        data = {
            'model': config['model'],
            'max_tokens': 10,
            'messages': [{'role': 'user', 'content': prompt}]
        }
        
        async with self.session.post(f"{config['base_url']}/messages", headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                content = result.get('content', [{}])[0].get('text', '')
                return 'OK' in content
        return False
    
    async def _test_groq(self, config: Dict, prompt: str) -> bool:
        """Test Groq provider"""
        headers = {
            'Authorization': f'Bearer {config["api_key"]}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': config['model'],
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 10
        }
        
        async with self.session.post(f"{config['base_url']}/chat/completions", headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return 'OK' in result.get('choices', [{}])[0].get('message', {}).get('content', '')
        return False
    
    async def _test_together(self, config: Dict, prompt: str) -> bool:
        """Test Together AI provider"""
        headers = {
            'Authorization': f'Bearer {config["api_key"]}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': config['model'],
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 10
        }
        
        async with self.session.post(f"{config['base_url']}/chat/completions", headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return 'OK' in result.get('choices', [{}])[0].get('message', {}).get('content', '')
        return False

class BotDiagnosticSystem:
    """Comprehensive diagnostic system for Discord bot health monitoring"""
    
    def __init__(self, bot):
        self.bot = bot
        self.ai_manager = AIProvidersManager()
        self.database_url = os.environ.get('DATABASE_URL')
        self.diagnostics_running = False
        
        # Diagnostic categories
        self.diagnostic_modules = [
            'database_health',
            'discord_connection',
            'api_endpoints',
            'memory_usage',
            'error_patterns',
            'performance_metrics',
            'system_resources'
        ]
        
    async def initialize(self):
        """Initialize the diagnostic system"""
        try:
            await self.ai_manager.initialize()
            await self.create_diagnostic_tables()
            self.diagnostics_running = True
            logger.info("🔍 Bot Diagnostic System initialized successfully")
            
            # Start continuous monitoring
            asyncio.create_task(self.continuous_diagnostics())
            
        except Exception as e:
            logger.error(f"Failed to initialize diagnostic system: {e}")
    
    async def create_diagnostic_tables(self):
        """Create PostgreSQL tables for diagnostics storage"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Diagnostic reports table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS diagnostic_reports (
                    id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT NOW(),
                    module_name VARCHAR(100),
                    severity VARCHAR(20),
                    status VARCHAR(20),
                    details JSONB,
                    ai_analysis TEXT,
                    resolution_steps TEXT[],
                    resolved BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # System metrics table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT NOW(),
                    cpu_usage DECIMAL(5,2),
                    memory_usage DECIMAL(5,2),
                    disk_usage DECIMAL(5,2),
                    active_connections INTEGER,
                    response_time_avg INTEGER,
                    error_count INTEGER,
                    uptime_seconds BIGINT
                )
            """)
            
            # AI diagnostic history
            cur.execute("""
                CREATE TABLE IF NOT EXISTS ai_diagnostic_history (
                    id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT NOW(),
                    provider_name VARCHAR(50),
                    prompt_type VARCHAR(100),
                    response_time INTEGER,
                    success BOOLEAN,
                    error_message TEXT,
                    analysis_quality_score INTEGER
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("✅ Diagnostic database tables created successfully")
            
        except Exception as e:
            logger.error(f"Error creating diagnostic tables: {e}")
    
    async def continuous_diagnostics(self):
        """Run continuous diagnostic monitoring"""
        while self.diagnostics_running:
            try:
                # Run full diagnostic sweep every 5 minutes
                await self.run_full_diagnostic_sweep()
                await asyncio.sleep(300)  # 5 minutes
                
            except Exception as e:
                logger.error(f"Error in continuous diagnostics: {e}")
                await asyncio.sleep(60)  # Fallback to 1 minute on error
    
    async def run_full_diagnostic_sweep(self):
        """Run comprehensive diagnostic checks across all modules"""
        logger.info("🔍 Starting full diagnostic sweep...")
        
        diagnostic_results = {}
        
        for module in self.diagnostic_modules:
            try:
                result = await self.run_module_diagnostic(module)
                diagnostic_results[module] = result
                
                # If critical issues found, get AI analysis immediately
                if result.get('severity') in ['critical', 'high']:
                    ai_analysis = await self.get_ai_analysis(module, result)
                    result['ai_analysis'] = ai_analysis
                    
                    # Store in database for tracking
                    await self.store_diagnostic_result(module, result)
                    
                    # Send to lifecycle channels if severe
                    if result.get('severity') == 'critical':
                        await self.send_critical_alert(module, result)
                
            except Exception as e:
                logger.error(f"Error running diagnostic for {module}: {e}")
                diagnostic_results[module] = {
                    'status': 'error',
                    'severity': 'high',
                    'message': str(e),
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
        
        # Generate comprehensive health report
        health_score = await self.calculate_health_score(diagnostic_results)
        logger.info(f"🏥 Bot Health Score: {health_score}% ({self.get_health_status(health_score)})")
        
        return diagnostic_results
    
    async def run_module_diagnostic(self, module_name: str) -> Dict[str, Any]:
        """Run diagnostic for a specific module"""
        try:
            if module_name == 'database_health':
                return await self.check_database_health()
            elif module_name == 'discord_connection':
                return await self.check_discord_connection()
            elif module_name == 'api_endpoints':
                return await self.check_api_endpoints()
            elif module_name == 'memory_usage':
                return await self.check_memory_usage()
            elif module_name == 'error_patterns':
                return await self.analyze_error_patterns()
            elif module_name == 'performance_metrics':
                return await self.check_performance_metrics()
            elif module_name == 'system_resources':
                return await self.check_system_resources()
            else:
                return {
                    'status': 'unknown',
                    'severity': 'low',
                    'message': f'Unknown module: {module_name}'
                }
                
        except Exception as e:
            return {
                'status': 'error',
                'severity': 'high',
                'message': f'Diagnostic failed: {str(e)}',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
    
    async def check_database_health(self) -> Dict[str, Any]:
        """Check PostgreSQL database health"""
        try:
            start_time = time.time()
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Test basic connectivity
            cur.execute("SELECT 1")
            basic_test = cur.fetchone()[0] == 1
            
            # Check active connections
            cur.execute("SELECT count(*) FROM pg_stat_activity")
            active_connections = cur.fetchone()[0]
            
            # Check database size
            cur.execute("SELECT pg_size_pretty(pg_database_size(current_database()))")
            db_size = cur.fetchone()[0]
            
            # Check for locks
            cur.execute("SELECT count(*) FROM pg_locks WHERE granted = false")
            blocked_queries = cur.fetchone()[0]
            
            response_time = int((time.time() - start_time) * 1000)
            
            cur.close()
            conn.close()
            
            # Determine severity
            severity = 'low'
            if response_time > 1000 or active_connections > 100 or blocked_queries > 0:
                severity = 'medium'
            if response_time > 5000 or active_connections > 200 or blocked_queries > 5:
                severity = 'high'
            
            return {
                'status': 'healthy' if basic_test else 'unhealthy',
                'severity': severity,
                'metrics': {
                    'response_time_ms': response_time,
                    'active_connections': active_connections,
                    'database_size': db_size,
                    'blocked_queries': blocked_queries
                },
                'message': f'Database responding in {response_time}ms with {active_connections} connections',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'severity': 'critical',
                'message': f'Database connection failed: {str(e)}',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
    
    async def check_discord_connection(self) -> Dict[str, Any]:
        """Check Discord bot connection health"""
        try:
            if not self.bot.is_ready():
                return {
                    'status': 'critical',
                    'severity': 'critical',
                    'message': 'Bot is not ready/connected to Discord',
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
            
            # Check latency
            latency_ms = round(self.bot.latency * 1000, 2)
            
            # Check guild count
            guild_count = len(self.bot.guilds)
            
            # Check if we can access basic Discord API
            try:
                user = self.bot.user
                user_accessible = user is not None
            except:
                user_accessible = False
            
            # Determine severity based on latency
            severity = 'low'
            if latency_ms > 500:
                severity = 'medium'
            if latency_ms > 1000:
                severity = 'high'
            if latency_ms > 5000:
                severity = 'critical'
            
            return {
                'status': 'healthy' if user_accessible else 'degraded',
                'severity': severity,
                'metrics': {
                    'latency_ms': latency_ms,
                    'guild_count': guild_count,
                    'user_accessible': user_accessible
                },
                'message': f'Discord latency: {latency_ms}ms, Connected to {guild_count} guilds',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            return {
                'status': 'critical',
                'severity': 'critical',
                'message': f'Discord connection check failed: {str(e)}',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
    
    async def get_ai_analysis(self, module_name: str, diagnostic_result: Dict[str, Any]) -> str:
        """Get AI analysis of diagnostic results"""
        try:
            # Find best available AI provider
            best_provider = self.get_best_available_provider()
            if not best_provider:
                return "No AI providers available for analysis"
            
            # Construct analysis prompt
            prompt = f"""
            Analyze this Discord bot diagnostic result and provide actionable solutions:
            
            Module: {module_name}
            Status: {diagnostic_result.get('status', 'unknown')}
            Severity: {diagnostic_result.get('severity', 'unknown')}
            Message: {diagnostic_result.get('message', 'No message')}
            Metrics: {json.dumps(diagnostic_result.get('metrics', {}), indent=2)}
            
            Please provide:
            1. Root cause analysis
            2. Immediate actions to take
            3. Long-term prevention strategies
            4. Priority level (1-5, where 5 is most critical)
            
            Be specific and actionable. Focus on Discord bot reliability and performance.
            """
            
            # Get AI analysis
            analysis = await self.query_ai_provider(best_provider, prompt)
            return analysis
            
        except Exception as e:
            logger.error(f"Error getting AI analysis: {e}")
            return f"AI analysis failed: {str(e)}"
    
    def get_best_available_provider(self) -> Optional[str]:
        """Get the best available AI provider based on availability and performance"""
        # Priority order: Claude > GPT-4o > Gemini > Groq > Together
        priority_order = ['anthropic', 'openai', 'gemini', 'groq', 'together']
        
        for provider in priority_order:
            if self.ai_manager.providers[provider]['available']:
                return provider
        
        return None
    
    async def query_ai_provider(self, provider_name: str, prompt: str) -> str:
        """Query a specific AI provider"""
        try:
            config = self.ai_manager.providers[provider_name]
            
            if provider_name == 'anthropic':
                return await self._query_anthropic(config, prompt)
            elif provider_name == 'openai':
                return await self._query_openai(config, prompt)
            elif provider_name == 'gemini':
                return await self._query_gemini(config, prompt)
            elif provider_name == 'groq':
                return await self._query_groq(config, prompt)
            elif provider_name == 'together':
                return await self._query_together(config, prompt)
            
        except Exception as e:
            logger.error(f"Error querying {provider_name}: {e}")
            return f"Query failed: {str(e)}"
    
    async def _query_anthropic(self, config: Dict, prompt: str) -> str:
        """Query Anthropic Claude"""
        headers = {
            'x-api-key': config['api_key'],
            'Content-Type': 'application/json',
            'anthropic-version': '2023-06-01'
        }
        
        data = {
            'model': config['model'],
            'max_tokens': 2000,
            'messages': [{'role': 'user', 'content': prompt}]
        }
        
        async with self.ai_manager.session.post(f"{config['base_url']}/messages", headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return result.get('content', [{}])[0].get('text', 'No response')
            else:
                return f"API Error: {response.status}"
    
    async def _query_openai(self, config: Dict, prompt: str) -> str:
        """Query OpenAI GPT-4o"""
        headers = {
            'Authorization': f'Bearer {config["api_key"]}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': config['model'],
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 2000
        }
        
        async with self.ai_manager.session.post(f"{config['base_url']}/chat/completions", headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return result.get('choices', [{}])[0].get('message', {}).get('content', 'No response')
            else:
                return f"API Error: {response.status}"
    
    async def _query_gemini(self, config: Dict, prompt: str) -> str:
        """Query Google Gemini"""
        headers = {'Content-Type': 'application/json'}
        
        data = {
            'contents': [{'parts': [{'text': prompt}]}],
            'generationConfig': {'maxOutputTokens': 2000}
        }
        
        url = f"{config['base_url']}/models/{config['model']}:generateContent?key={config['api_key']}"
        
        async with self.ai_manager.session.post(url, headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', 'No response')
            else:
                return f"API Error: {response.status}"
    
    async def store_diagnostic_result(self, module_name: str, result: Dict[str, Any]):
        """Store diagnostic result in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO diagnostic_reports (module_name, severity, status, details, ai_analysis)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                module_name,
                result.get('severity', 'unknown'),
                result.get('status', 'unknown'),
                json.dumps(result),
                result.get('ai_analysis', '')
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error storing diagnostic result: {e}")
    
    async def send_critical_alert(self, module_name: str, result: Dict[str, Any]):
        """Send critical alerts to lifecycle channels"""
        try:
            # Import here to avoid circular imports
            import sys
            sys.path.append('..')
            from bot import send_error_to_lifecycle_channels
            
            error_message = f"🚨 CRITICAL: {module_name} diagnostic failed\n"
            error_message += f"Status: {result.get('status', 'unknown')}\n"
            error_message += f"Message: {result.get('message', 'No details')}\n"
            
            if result.get('ai_analysis'):
                error_message += f"AI Analysis: {result['ai_analysis'][:500]}..."
            
            await send_error_to_lifecycle_channels(
                f"Critical Diagnostic Alert",
                error_message,
                f"AI Diagnostic System - {module_name}",
                {
                    "module": module_name,
                    "severity": result.get('severity', 'critical'),
                    "auto_analysis": "enabled",
                    "metrics": result.get('metrics', {})
                }
            )
            
        except Exception as e:
            logger.error(f"Error sending critical alert: {e}")
    
    def calculate_health_score(self, diagnostic_results: Dict[str, Dict]) -> int:
        """Calculate overall bot health score (0-100)"""
        if not diagnostic_results:
            return 0
        
        total_score = 0
        module_count = len(diagnostic_results)
        
        severity_weights = {
            'low': 100,
            'medium': 75,
            'high': 40,
            'critical': 0
        }
        
        for module, result in diagnostic_results.items():
            severity = result.get('severity', 'high')
            score = severity_weights.get(severity, 50)
            
            # Bonus for healthy status
            if result.get('status') == 'healthy':
                score = min(100, score + 10)
            
            total_score += score
        
        return int(total_score / module_count) if module_count > 0 else 0
    
    def get_health_status(self, score: int) -> str:
        """Get health status description from score"""
        if score >= 90:
            return "EXCELLENT"
        elif score >= 75:
            return "GOOD"
        elif score >= 60:
            return "FAIR"
        elif score >= 40:
            return "POOR"
        else:
            return "CRITICAL"

# Global diagnostic system instance
diagnostic_system = None

async def initialize_ai_diagnostics(bot):
    """Initialize the AI diagnostic system"""
    global diagnostic_system
    
    try:
        diagnostic_system = BotDiagnosticSystem(bot)
        await diagnostic_system.initialize()
        logger.info("🤖 AI Diagnostic System fully operational")
        return diagnostic_system
        
    except Exception as e:
        logger.error(f"Failed to initialize AI diagnostics: {e}")
        return None

async def run_diagnostic_check(module_name: str = None) -> Dict[str, Any]:
    """Run a diagnostic check on demand"""
    global diagnostic_system
    
    if not diagnostic_system:
        return {"error": "Diagnostic system not initialized"}
    
    if module_name:
        return await diagnostic_system.run_module_diagnostic(module_name)
    else:
        return await diagnostic_system.run_full_diagnostic_sweep()

async def get_health_report() -> Dict[str, Any]:
    """Get current bot health report"""
    global diagnostic_system
    
    if not diagnostic_system:
        return {"error": "Diagnostic system not initialized"}
    
    # Run quick diagnostic and return health score
    results = await diagnostic_system.run_full_diagnostic_sweep()
    score = await diagnostic_system.calculate_health_score(results)
    
    return {
        "health_score": score,
        "health_status": diagnostic_system.get_health_status(score),
        "detailed_results": results,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }