#!/usr/bin/env python3
"""
Comprehensive Database Migration Script
Migrates all SQLite databases to PostgreSQL with data preservation
"""

import sqlite3
import psycopg2
import psycopg2.extras
import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import glob

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('migration.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DatabaseMigration:
    """Comprehensive database migration handler"""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required")
        
        self.sqlite_databases = []
        self.migration_stats = {}
        self.errors = []
        
    def discover_sqlite_databases(self):
        """Discover all SQLite databases in the project"""
        logger.info("Discovering SQLite databases...")
        
        # Find all .db files
        db_files = glob.glob("**/*.db", recursive=True)
        
        for db_file in db_files:
            if os.path.exists(db_file) and os.path.getsize(db_file) > 0:
                try:
                    # Test if it's a valid SQLite database
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()
                    conn.close()
                    
                    if tables:
                        self.sqlite_databases.append({
                            'path': db_file,
                            'name': os.path.basename(db_file).replace('.db', ''),
                            'tables': [table[0] for table in tables]
                        })
                        logger.info(f"Found database: {db_file} with tables: {[table[0] for table in tables]}")
                except Exception as e:
                    logger.warning(f"Skipping {db_file}: {e}")
        
        logger.info(f"Discovered {len(self.sqlite_databases)} valid SQLite databases")
        return self.sqlite_databases
    
    def get_postgres_connection(self):
        """Get PostgreSQL connection"""
        try:
            return psycopg2.connect(self.database_url)
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            raise
    
    def analyze_table_structure(self, sqlite_path: str, table_name: str) -> Dict[str, Any]:
        """Analyze SQLite table structure and convert to PostgreSQL schema"""
        try:
            conn = sqlite3.connect(sqlite_path)
            cursor = conn.cursor()
            
            # Get table info
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            # Get indexes
            cursor.execute(f"PRAGMA index_list({table_name})")
            indexes = cursor.fetchall()
            
            # Get foreign keys
            cursor.execute(f"PRAGMA foreign_key_list({table_name})")
            foreign_keys = cursor.fetchall()
            
            conn.close()
            
            # Convert SQLite types to PostgreSQL types
            type_mapping = {
                'INTEGER': 'BIGINT',
                'TEXT': 'TEXT',
                'REAL': 'DOUBLE PRECISION',
                'BLOB': 'BYTEA',
                'BOOLEAN': 'BOOLEAN',
                'DATETIME': 'TIMESTAMP',
                'DATE': 'DATE',
                'TIME': 'TIME'
            }
            
            pg_columns = []
            for col in columns:
                cid, name, sql_type, not_null, default_value, pk = col
                
                # Convert type
                pg_type = 'TEXT'  # Default fallback
                for sqlite_type, postgres_type in type_mapping.items():
                    if sqlite_type.upper() in sql_type.upper():
                        pg_type = postgres_type
                        break
                
                # Handle primary key
                if pk:
                    if 'AUTOINCREMENT' in sql_type.upper() or name.lower() == 'id':
                        pg_type = 'SERIAL PRIMARY KEY' if pk == 1 else 'BIGSERIAL PRIMARY KEY'
                
                # Build column definition
                col_def = f"{name} {pg_type}"
                if not_null and not pk:
                    col_def += " NOT NULL"
                if default_value is not None:
                    if pg_type == 'TEXT':
                        col_def += f" DEFAULT '{default_value}'"
                    else:
                        col_def += f" DEFAULT {default_value}"
                
                pg_columns.append(col_def)
            
            return {
                'columns': pg_columns,
                'indexes': indexes,
                'foreign_keys': foreign_keys,
                'original_columns': columns
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze table {table_name} in {sqlite_path}: {e}")
            return {
                'columns': [],
                'indexes': [],
                'foreign_keys': [],
                'original_columns': []
            }
    
    def create_postgres_table(self, pg_conn, table_name: str, schema: Dict[str, Any], database_name: str):
        """Create PostgreSQL table with proper schema"""
        try:
            cursor = pg_conn.cursor()
            
            # Create table with database prefix to avoid conflicts
            full_table_name = f"{database_name}_{table_name}"
            
            # Drop table if exists
            cursor.execute(f"DROP TABLE IF EXISTS {full_table_name} CASCADE")
            
            # Create table
            columns_sql = ",\n    ".join(schema['columns'])
            create_sql = f"""
            CREATE TABLE {full_table_name} (
                {columns_sql}
            )
            """
            
            cursor.execute(create_sql)
            logger.info(f"Created PostgreSQL table: {full_table_name}")
            
            # Create indexes
            for idx in schema['indexes']:
                try:
                    idx_name = f"idx_{full_table_name}_{idx[1]}"
                    cursor.execute(f"CREATE INDEX {idx_name} ON {full_table_name} ({idx[2]})")
                except Exception as e:
                    logger.warning(f"Failed to create index for table {full_table_name}: {e}")
            
            pg_conn.commit()
            return full_table_name
            
        except Exception as e:
            logger.error(f"Failed to create PostgreSQL table {table_name}: {e}")
            pg_conn.rollback()
            raise
    
    def migrate_table_data(self, sqlite_path: str, table_name: str, pg_conn, pg_table_name: str):
        """Migrate data from SQLite table to PostgreSQL"""
        try:
            # Connect to SQLite
            sqlite_conn = sqlite3.connect(sqlite_path)
            sqlite_conn.row_factory = sqlite3.Row
            sqlite_cursor = sqlite_conn.cursor()
            
            # Get all data
            sqlite_cursor.execute(f"SELECT * FROM {table_name}")
            rows = sqlite_cursor.fetchall()
            
            if not rows:
                logger.info(f"No data to migrate from {table_name}")
                sqlite_conn.close()
                return 0
            
            # Get column names
            column_names = [description[0] for description in sqlite_cursor.description]
            
            # Prepare PostgreSQL insert
            pg_cursor = pg_conn.cursor()
            
            # Build insert statement
            placeholders = ','.join(['%s'] * len(column_names))
            columns_str = ','.join(column_names)
            insert_sql = f"INSERT INTO {pg_table_name} ({columns_str}) VALUES ({placeholders})"
            
            # Convert and insert data
            migrated_count = 0
            for row in rows:
                try:
                    # Convert row data
                    row_data = []
                    for value in row:
                        if value is None:
                            row_data.append(None)
                        elif isinstance(value, str):
                            # Handle JSON strings
                            if value.startswith('{') or value.startswith('['):
                                try:
                                    json.loads(value)  # Validate JSON
                                    row_data.append(value)
                                except:
                                    row_data.append(value)
                            else:
                                row_data.append(value)
                        else:
                            row_data.append(value)
                    
                    pg_cursor.execute(insert_sql, row_data)
                    migrated_count += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to insert row in {pg_table_name}: {e}")
                    continue
            
            pg_conn.commit()
            sqlite_conn.close()
            
            logger.info(f"Migrated {migrated_count} rows from {table_name} to {pg_table_name}")
            return migrated_count
            
        except Exception as e:
            logger.error(f"Failed to migrate data from {table_name}: {e}")
            pg_conn.rollback()
            return 0
    
    def migrate_database(self, db_info: Dict[str, Any]):
        """Migrate a complete SQLite database to PostgreSQL"""
        logger.info(f"Starting migration of {db_info['name']} from {db_info['path']}")
        
        try:
            pg_conn = self.get_postgres_connection()
            db_stats = {
                'tables': {},
                'total_rows': 0,
                'errors': []
            }
            
            for table_name in db_info['tables']:
                try:
                    logger.info(f"Migrating table: {table_name}")
                    
                    # Analyze table structure
                    schema = self.analyze_table_structure(db_info['path'], table_name)
                    if not schema:
                        continue
                    
                    # Create PostgreSQL table
                    pg_table_name = self.create_postgres_table(
                        pg_conn, table_name, schema, db_info['name']
                    )
                    
                    # Migrate data
                    row_count = self.migrate_table_data(
                        db_info['path'], table_name, pg_conn, pg_table_name
                    )
                    
                    db_stats['tables'][table_name] = {
                        'pg_table_name': pg_table_name,
                        'row_count': row_count
                    }
                    db_stats['total_rows'] += row_count
                    
                except Exception as e:
                    error_msg = f"Failed to migrate table {table_name}: {e}"
                    logger.error(error_msg)
                    db_stats['errors'].append(error_msg)
                    self.errors.append(error_msg)
            
            pg_conn.close()
            self.migration_stats[db_info['name']] = db_stats
            
            logger.info(f"Completed migration of {db_info['name']}: {db_stats['total_rows']} total rows")
            
        except Exception as e:
            error_msg = f"Failed to migrate database {db_info['name']}: {e}"
            logger.error(error_msg)
            self.errors.append(error_msg)
    
    def create_migration_summary_table(self):
        """Create a summary table of the migration"""
        try:
            pg_conn = self.get_postgres_connection()
            cursor = pg_conn.cursor()
            
            # Create migration summary table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS migration_summary (
                    id SERIAL PRIMARY KEY,
                    migration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    source_database TEXT NOT NULL,
                    source_table TEXT NOT NULL,
                    target_table TEXT NOT NULL,
                    rows_migrated INTEGER NOT NULL,
                    migration_status TEXT NOT NULL,
                    notes TEXT
                )
            """)
            
            # Insert migration summary
            for db_name, stats in self.migration_stats.items():
                for table_name, table_stats in stats['tables'].items():
                    cursor.execute("""
                        INSERT INTO migration_summary 
                        (source_database, source_table, target_table, rows_migrated, migration_status, notes)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        db_name,
                        table_name,
                        table_stats['pg_table_name'],
                        table_stats['row_count'],
                        'SUCCESS',
                        f"Migrated from {db_name}.db"
                    ))
            
            # Insert error records
            for error in self.errors:
                cursor.execute("""
                    INSERT INTO migration_summary 
                    (source_database, source_table, target_table, rows_migrated, migration_status, notes)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    'UNKNOWN',
                    'UNKNOWN',
                    'UNKNOWN',
                    0,
                    'ERROR',
                    error
                ))
            
            pg_conn.commit()
            pg_conn.close()
            
            logger.info("Created migration summary table")
            
        except Exception as e:
            logger.error(f"Failed to create migration summary: {e}")
    
    def run_full_migration(self):
        """Run complete migration process"""
        logger.info("Starting comprehensive database migration...")
        
        # Discover databases
        databases = self.discover_sqlite_databases()
        
        if not databases:
            logger.warning("No SQLite databases found to migrate")
            return
        
        # Migrate each database
        for db_info in databases:
            self.migrate_database(db_info)
        
        # Create migration summary
        self.create_migration_summary_table()
        
        # Print final summary
        self.print_migration_summary()
    
    def print_migration_summary(self):
        """Print comprehensive migration summary"""
        print("\n" + "="*80)
        print("DATABASE MIGRATION SUMMARY")
        print("="*80)
        
        total_rows = 0
        total_tables = 0
        
        for db_name, stats in self.migration_stats.items():
            print(f"\nDatabase: {db_name}")
            print(f"  Total rows migrated: {stats['total_rows']}")
            print(f"  Tables migrated: {len(stats['tables'])}")
            
            for table_name, table_stats in stats['tables'].items():
                print(f"    {table_name} -> {table_stats['pg_table_name']} ({table_stats['row_count']} rows)")
            
            if stats['errors']:
                print(f"  Errors: {len(stats['errors'])}")
                for error in stats['errors']:
                    print(f"    - {error}")
            
            total_rows += stats['total_rows']
            total_tables += len(stats['tables'])
        
        print(f"\nOVERALL SUMMARY:")
        print(f"  Databases processed: {len(self.migration_stats)}")
        print(f"  Tables migrated: {total_tables}")
        print(f"  Total rows migrated: {total_rows}")
        print(f"  Total errors: {len(self.errors)}")
        
        if self.errors:
            print(f"\nERRORS:")
            for error in self.errors:
                print(f"  - {error}")
        
        print("\nMigration completed!")
        print("="*80)

def main():
    """Main migration function"""
    try:
        migration = DatabaseMigration()
        migration.run_full_migration()
        
        if migration.errors:
            print(f"\nMigration completed with {len(migration.errors)} errors. Check migration.log for details.")
            return 1
        else:
            print("\nMigration completed successfully!")
            return 0
            
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        print(f"Migration failed: {e}")
        return 1

if __name__ == "__main__":
    exit(main())