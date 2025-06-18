"""
AI-Powered Error Detection and Fixing System
Automatically detects and fixes common Discord bot errors using OpenAI GPT-4o
"""

import os
import re
import json
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)

class AIErrorFixer:
    def __init__(self):
        self.openai_client = None
        self.error_patterns = {
            'interaction_timeout': [
                r'Interaction has already been acknowledged',
                r'This interaction has already been responded to',
                r'Cannot acknowledge an interaction that has already been acknowledged'
            ],
            'database_connection': [
                r'database is locked',
                r'OperationalError.*database',
                r'sqlite3\.OperationalError',
                r'Connection.*failed'
            ],
            'missing_await': [
                r'coroutine.*was never awaited',
                r'RuntimeWarning.*coroutine'
            ],
            'discord_api_errors': [
                r'HTTPException.*4\d\d',
                r'Forbidden.*403',
                r'Bad Request.*400'
            ],
            'attribute_errors': [
                r'AttributeError.*has no attribute',
                r'NoneType.*object has no attribute'
            ]
        }
        
        if OPENAI_AVAILABLE and os.getenv('OPENAI_API_KEY'):
            self.openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
            logger.info("AI Error Fixer initialized with OpenAI integration")
        else:
            logger.warning("AI Error Fixer running without OpenAI integration")

    def detect_error_type(self, error_message: str) -> Optional[str]:
        """Detect the type of error based on patterns"""
        for error_type, patterns in self.error_patterns.items():
            for pattern in patterns:
                if re.search(pattern, error_message, re.IGNORECASE):
                    return error_type
        return None

    def get_fix_suggestion(self, error_type: str, error_message: str, code_context: str = "") -> Dict:
        """Get fix suggestion for detected error"""
        if not self.openai_client:
            return self._get_fallback_fix(error_type, error_message)
        
        try:
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
            # do not change this unless explicitly requested by the user
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": """You are an expert Discord bot developer specializing in fixing Python discord.py errors. 
                        Analyze the error and provide a specific fix with code examples.
                        Focus on practical solutions that maintain existing functionality.
                        Respond with JSON in this format:
                        {
                            "error_type": "string",
                            "description": "string",
                            "fix_strategy": "string",
                            "code_example": "string",
                            "prevention_tip": "string"
                        }"""
                    },
                    {
                        "role": "user",
                        "content": f"""
                        Error Type: {error_type}
                        Error Message: {error_message}
                        Code Context: {code_context}
                        
                        Provide a specific fix for this Discord bot error.
                        """
                    }
                ],
                response_format={"type": "json_object"},
                max_tokens=1000
            )
            
            result = json.loads(response.choices[0].message.content)
            result['ai_generated'] = True
            return result
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return self._get_fallback_fix(error_type, error_message)

    def _get_fallback_fix(self, error_type: str, error_message: str) -> Dict:
        """Provide fallback fixes when AI is unavailable"""
        fixes = {
            'interaction_timeout': {
                "error_type": "Discord Interaction Timeout",
                "description": "Interaction was acknowledged multiple times or took too long",
                "fix_strategy": "Add interaction state checking before deferring",
                "code_example": """
if not interaction.response.is_done():
    await interaction.response.defer()
# Then use followup instead of response
await interaction.followup.send("Message")
                """,
                "prevention_tip": "Always check interaction.response.is_done() before acknowledgment"
            },
            'database_connection': {
                "error_type": "Database Connection Error",
                "description": "Database is locked or connection failed",
                "fix_strategy": "Implement proper connection management with timeouts",
                "code_example": """
import sqlite3
conn = sqlite3.connect('database.db', timeout=30.0)
conn.execute('PRAGMA journal_mode=WAL')
conn.execute('PRAGMA busy_timeout=30000')
                """,
                "prevention_tip": "Use WAL mode and connection timeouts for SQLite"
            },
            'missing_await': {
                "error_type": "Missing Await Keyword",
                "description": "Coroutine was not properly awaited",
                "fix_strategy": "Add await keyword before async function calls",
                "code_example": """
# Wrong: interaction.response.defer()
# Correct: await interaction.response.defer()
                """,
                "prevention_tip": "Always await async function calls in Discord.py"
            },
            'discord_api_errors': {
                "error_type": "Discord API Error",
                "description": "HTTP error from Discord API",
                "fix_strategy": "Add proper error handling and retry logic",
                "code_example": """
try:
    await interaction.response.send_message("Test")
except discord.HTTPException as e:
    logger.error(f"Discord API error: {e}")
    if not interaction.response.is_done():
        await interaction.response.send_message("Error occurred")
                """,
                "prevention_tip": "Wrap Discord API calls in try-catch blocks"
            },
            'attribute_errors': {
                "error_type": "Attribute Error",
                "description": "Accessing attribute on None or non-existent attribute",
                "fix_strategy": "Add None checking and proper object validation",
                "code_example": """
if obj is not None and hasattr(obj, 'attribute'):
    value = obj.attribute
else:
    value = default_value
                """,
                "prevention_tip": "Always validate objects before accessing attributes"
            }
        }
        
        fix = fixes.get(error_type, {
            "error_type": "Unknown Error",
            "description": "Unrecognized error pattern",
            "fix_strategy": "Review error message and add proper error handling",
            "code_example": "# Add try-catch blocks and logging",
            "prevention_tip": "Implement comprehensive error handling"
        })
        
        fix['ai_generated'] = False
        return fix

    def analyze_log_file(self, log_file_path: str) -> List[Dict]:
        """Analyze log file for errors and provide fixes"""
        if not os.path.exists(log_file_path):
            return []
        
        errors_found = []
        
        try:
            with open(log_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Extract error lines
            error_lines = []
            for line in content.split('\n'):
                if any(keyword in line.lower() for keyword in ['error', 'exception', 'traceback', 'failed']):
                    error_lines.append(line)
            
            # Group similar errors
            unique_errors = {}
            for line in error_lines:
                error_type = self.detect_error_type(line)
                if error_type:
                    if error_type not in unique_errors:
                        unique_errors[error_type] = {
                            'first_occurrence': line,
                            'count': 1,
                            'type': error_type
                        }
                    else:
                        unique_errors[error_type]['count'] += 1
            
            # Generate fixes for unique errors
            for error_info in unique_errors.values():
                fix = self.get_fix_suggestion(
                    error_info['type'],
                    error_info['first_occurrence']
                )
                fix['occurrence_count'] = error_info['count']
                errors_found.append(fix)
                
        except Exception as e:
            logger.error(f"Error analyzing log file: {e}")
            
        return errors_found

    def generate_health_report(self) -> Dict:
        """Generate comprehensive bot health report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'ai_integration': OPENAI_AVAILABLE and bool(os.getenv('OPENAI_API_KEY')),
            'error_patterns_monitored': len(self.error_patterns),
            'status': 'healthy'
        }
        
        # Check for common error indicators
        log_files = ['bot.log', 'discord.log', 'error.log']
        total_errors = 0
        
        for log_file in log_files:
            if os.path.exists(log_file):
                errors = self.analyze_log_file(log_file)
                total_errors += len(errors)
                report[f'{log_file}_errors'] = len(errors)
        
        if total_errors > 10:
            report['status'] = 'needs_attention'
        elif total_errors > 0:
            report['status'] = 'minor_issues'
            
        report['total_errors_detected'] = total_errors
        return report

    def auto_fix_file(self, file_path: str, error_type: str) -> bool:
        """Attempt to automatically fix common errors in files"""
        if not os.path.exists(file_path):
            return False
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            
            # Apply fixes based on error type
            if error_type == 'interaction_timeout':
                # Fix interaction timeout issues
                content = re.sub(
                    r'await interaction\.response\.defer\(\)',
                    '''if not interaction.response.is_done():
        await interaction.response.defer()''',
                    content
                )
                
                content = re.sub(
                    r'await interaction\.response\.edit_message\(',
                    'await interaction.followup.edit_message(interaction.message.id, ',
                    content
                )
            
            elif error_type == 'missing_await':
                # Add missing await keywords
                patterns = [
                    r'(\s+)(interaction\.response\.defer\(\))',
                    r'(\s+)(interaction\.response\.send_message\()',
                    r'(\s+)(channel\.send\()'
                ]
                
                for pattern in patterns:
                    content = re.sub(pattern, r'\1await \2', content)
            
            # Save if changes were made
            if content != original_content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                logger.info(f"Auto-fixed {error_type} errors in {file_path}")
                return True
                
        except Exception as e:
            logger.error(f"Error auto-fixing file {file_path}: {e}")
            
        return False

# Global instance for easy access
ai_error_fixer = AIErrorFixer()

def analyze_error(error_message: str, code_context: str = "") -> Dict:
    """Quick function to analyze an error"""
    error_type = ai_error_fixer.detect_error_type(error_message)
    if error_type:
        return ai_error_fixer.get_fix_suggestion(error_type, error_message, code_context)
    return {"error": "No known error pattern detected"}

def get_health_report() -> Dict:
    """Quick function to get health report"""
    return ai_error_fixer.generate_health_report()