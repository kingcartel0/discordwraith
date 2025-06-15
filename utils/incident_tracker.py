#!/usr/bin/env python3
"""
Incident Tracker for Status Page
Automatically tracks and manages incidents for the web status page
"""

import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging

class IncidentTracker:
    """Tracks system incidents for the status page"""
    
    def __init__(self, db_path: str = "incidents.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the incidents database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS incidents (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        description TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'investigating',
                        service TEXT NOT NULL,
                        severity TEXT NOT NULL DEFAULT 'minor',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        resolved_at TIMESTAMP NULL,
                        impact TEXT DEFAULT 'Some users may experience issues'
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS incident_updates (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        incident_id INTEGER NOT NULL,
                        message TEXT NOT NULL,
                        status TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (incident_id) REFERENCES incidents (id)
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS system_metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        service TEXT NOT NULL,
                        metric_name TEXT NOT NULL,
                        metric_value REAL NOT NULL,
                        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                conn.commit()
                logging.info("Incident tracker database initialized successfully")
        except Exception as e:
            logging.error(f"Failed to initialize incident database: {e}")
    
    def create_incident(self, title: str, description: str, service: str, 
                       severity: str = "minor", impact: str = None) -> int:
        """Create a new incident"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    INSERT INTO incidents (title, description, service, severity, impact)
                    VALUES (?, ?, ?, ?, ?)
                """, (title, description, service, severity, impact or "Some users may experience issues"))
                
                incident_id = cursor.lastrowid
                
                # Add initial update
                conn.execute("""
                    INSERT INTO incident_updates (incident_id, message, status)
                    VALUES (?, ?, ?)
                """, (incident_id, f"Incident detected: {description}", "investigating"))
                
                conn.commit()
                logging.info(f"Created incident {incident_id}: {title}")
                return incident_id
        except Exception as e:
            logging.error(f"Failed to create incident: {e}")
            return None
    
    def update_incident(self, incident_id: int, status: str, message: str = None):
        """Update an incident with new status"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Update incident status
                resolved_at = datetime.utcnow().isoformat() if status == "resolved" else None
                conn.execute("""
                    UPDATE incidents 
                    SET status = ?, updated_at = CURRENT_TIMESTAMP, resolved_at = ?
                    WHERE id = ?
                """, (status, resolved_at, incident_id))
                
                # Add status update
                if message:
                    conn.execute("""
                        INSERT INTO incident_updates (incident_id, message, status)
                        VALUES (?, ?, ?)
                    """, (incident_id, message, status))
                
                conn.commit()
                logging.info(f"Updated incident {incident_id} to {status}")
        except Exception as e:
            logging.error(f"Failed to update incident {incident_id}: {e}")
    
    def resolve_incident(self, incident_id: int, message: str = "Issue has been resolved"):
        """Mark an incident as resolved"""
        self.update_incident(incident_id, "resolved", message)
    
    def get_recent_incidents(self, hours: int = 168) -> List[Dict[str, Any]]:
        """Get incidents from the last N hours (default 7 days)"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM incidents 
                    WHERE created_at >= ?
                    ORDER BY created_at DESC
                    LIMIT 10
                """, (cutoff_time.isoformat(),))
                
                incidents = []
                for row in cursor.fetchall():
                    incident = dict(row)
                    
                    # Get incident updates
                    updates_cursor = conn.execute("""
                        SELECT * FROM incident_updates 
                        WHERE incident_id = ?
                        ORDER BY created_at DESC
                    """, (incident['id'],))
                    
                    incident['updates'] = [dict(update) for update in updates_cursor.fetchall()]
                    incidents.append(incident)
                
                return incidents
        except Exception as e:
            logging.error(f"Failed to get recent incidents: {e}")
            return []
    
    def get_active_incidents(self) -> List[Dict[str, Any]]:
        """Get all active incidents"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM incidents 
                    WHERE status != 'resolved'
                    ORDER BY created_at DESC
                """)
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logging.error(f"Failed to get active incidents: {e}")
            return []
    
    def log_metric(self, service: str, metric_name: str, value: float):
        """Log a system metric for tracking"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO system_metrics (service, metric_name, metric_value)
                    VALUES (?, ?, ?)
                """, (service, metric_name, value))
                conn.commit()
        except Exception as e:
            logging.error(f"Failed to log metric {metric_name} for {service}: {e}")
    
    def check_for_api_incidents(self, status_data: Dict[str, Any]) -> List[int]:
        """Check status data for potential incidents and create them automatically"""
        created_incidents = []
        
        try:
            # Check if any service is degraded or down
            services_to_check = {
                'bot': status_data.get('bot', {}),
                'star_citizen': status_data.get('star_citizen', {}),
                'database': status_data.get('database', {}),
                'discord_api': status_data.get('discord_api', {})
            }
            
            for service_name, service_data in services_to_check.items():
                status = service_data.get('status', 'operational')
                
                if status in ['degraded', 'outage', 'maintenance']:
                    # Check if there's already an active incident for this service
                    existing = self.get_active_incidents()
                    has_existing = any(inc['service'] == service_name for inc in existing)
                    
                    if not has_existing:
                        title = f"{service_name.replace('_', ' ').title()} Service Issues"
                        description = f"Monitoring detected {status} status for {service_name}"
                        severity = "major" if status == "outage" else "minor"
                        
                        incident_id = self.create_incident(
                            title, description, service_name, severity
                        )
                        if incident_id:
                            created_incidents.append(incident_id)
            
            return created_incidents
        except Exception as e:
            logging.error(f"Failed to check for API incidents: {e}")
            return []
    
    def auto_resolve_incidents(self, status_data: Dict[str, Any]):
        """Auto-resolve incidents when services come back online"""
        try:
            active_incidents = self.get_active_incidents()
            
            for incident in active_incidents:
                service = incident['service']
                service_data = status_data.get(service, {})
                current_status = service_data.get('status', 'operational')
                
                if current_status == 'operational':
                    self.resolve_incident(
                        incident['id'], 
                        f"{service.replace('_', ' ').title()} service has returned to operational status"
                    )
        except Exception as e:
            logging.error(f"Failed to auto-resolve incidents: {e}")

# Global incident tracker instance
incident_tracker = IncidentTracker()

def get_incident_tracker():
    """Get the global incident tracker instance"""
    return incident_tracker