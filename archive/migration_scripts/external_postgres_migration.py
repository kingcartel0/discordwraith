#!/usr/bin/env python3
"""
Migrate data from external PostgreSQL database to local PostgreSQL
Handles schema migration and data transfer
"""

import psycopg2
import psycopg2.extras
import os
import logging
from datetime import datetime
from typing import Dict, List, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ExternalPostgresMigration:
    """Handle migration from external PostgreSQL to local PostgreSQL"""
    
    def __init__(self):
        self.external_db_url = "postgresql://neondb_owner:npg_mHCJN5PjT6UY@ep-damp-butterfly-adg4893u.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require"
        self.local_db_url = os.getenv('DATABASE_URL')
        
        if not self.local_db_url:
            raise ValueError("Local DATABASE_URL environment variable is required")
        
        self.migration_stats = {}
        self.errors = []
    
    def get_external_connection(self):
        """Connect to external PostgreSQL database"""
        try:
            return psycopg2.connect(self.external_db_url)
        except Exception as e:
            logger.error(f"Failed to connect to external database: {e}")
            raise
    
    def get_local_connection(self):
        """Connect to local PostgreSQL database"""
        try:
            return psycopg2.connect(self.local_db_url)
        except Exception as e:
            logger.error(f"Failed to connect to local database: {e}")
            raise
    
    def discover_external_tables(self) -> List[str]:
        """Discover all tables in external database"""
        try:
            conn = self.get_external_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            logger.info(f"Found {len(tables)} tables in external database: {tables}")
            return tables
            
        except Exception as e:
            logger.error(f"Failed to discover external tables: {e}")
            return []
    
    def get_table_schema(self, table_name: str, conn) -> Dict[str, Any]:
        """Get table schema from PostgreSQL"""
        try:
            cursor = conn.cursor()
            
            # Get column information
            cursor.execute("""
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length,
                    numeric_precision,
                    numeric_scale
                FROM information_schema.columns
                WHERE table_name = %s AND table_schema = 'public'
                ORDER BY ordinal_position
            """, (table_name,))
            
            columns = cursor.fetchall()
            
            # Get primary key information
            cursor.execute("""
                SELECT column_name
                FROM information_schema.key_column_usage
                WHERE table_name = %s 
                AND constraint_name IN (
                    SELECT constraint_name
                    FROM information_schema.table_constraints
                    WHERE table_name = %s 
                    AND constraint_type = 'PRIMARY KEY'
                )
            """, (table_name, table_name))
            
            primary_keys = [row[0] for row in cursor.fetchall()]
            
            # Get indexes
            cursor.execute("""
                SELECT indexname, indexdef
                FROM pg_indexes
                WHERE tablename = %s AND schemaname = 'public'
            """, (table_name,))
            
            indexes = cursor.fetchall()
            
            return {
                'columns': columns,
                'primary_keys': primary_keys,
                'indexes': indexes
            }
            
        except Exception as e:
            logger.error(f"Failed to get schema for table {table_name}: {e}")
            return {'columns': [], 'primary_keys': [], 'indexes': []}
    
    def create_local_table(self, table_name: str, schema: Dict[str, Any], local_conn):
        """Create table in local database with external_ prefix"""
        try:
            cursor = local_conn.cursor()
            
            # Use external_ prefix to avoid conflicts
            local_table_name = f"external_{table_name}"
            
            # Drop table if exists
            cursor.execute(f"DROP TABLE IF EXISTS {local_table_name} CASCADE")
            
            # Build CREATE TABLE statement
            column_defs = []
            for col in schema['columns']:
                col_name, data_type, is_nullable, default, max_length, precision, scale = col
                
                # Build column definition
                col_def = f"{col_name} {data_type.upper()}"
                
                # Add length/precision
                if data_type == 'character varying' and max_length:
                    col_def = f"{col_name} VARCHAR({max_length})"
                elif data_type == 'numeric' and precision:
                    if scale:
                        col_def = f"{col_name} NUMERIC({precision},{scale})"
                    else:
                        col_def = f"{col_name} NUMERIC({precision})"
                
                # Add NOT NULL
                if is_nullable == 'NO':
                    col_def += " NOT NULL"
                
                # Add DEFAULT
                if default and not default.startswith('nextval('):
                    col_def += f" DEFAULT {default}"
                
                column_defs.append(col_def)
            
            # Add primary key constraint
            if schema['primary_keys']:
                pk_cols = ', '.join(schema['primary_keys'])
                column_defs.append(f"PRIMARY KEY ({pk_cols})")
            
            # Create table
            create_sql = f"""
                CREATE TABLE {local_table_name} (
                    {', '.join(column_defs)}
                )
            """
            
            cursor.execute(create_sql)
            logger.info(f"Created local table: {local_table_name}")
            
            local_conn.commit()
            return local_table_name
            
        except Exception as e:
            logger.error(f"Failed to create local table {table_name}: {e}")
            local_conn.rollback()
            raise
    
    def migrate_table_data(self, external_table: str, local_table: str):
        """Migrate data from external table to local table"""
        try:
            # Connect to both databases
            external_conn = self.get_external_connection()
            local_conn = self.get_local_connection()
            
            # Get data from external database
            external_cursor = external_conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            external_cursor.execute(f"SELECT * FROM {external_table}")
            
            rows = external_cursor.fetchall()
            
            if not rows:
                logger.info(f"No data to migrate from {external_table}")
                external_conn.close()
                local_conn.close()
                return 0
            
            # Get column names
            column_names = list(rows[0].keys())
            
            # Prepare insert statement for local database
            local_cursor = local_conn.cursor()
            placeholders = ','.join(['%s'] * len(column_names))
            columns_str = ','.join(column_names)
            insert_sql = f"INSERT INTO {local_table} ({columns_str}) VALUES ({placeholders})"
            
            # Insert data in batches
            batch_size = 1000
            migrated_count = 0
            
            for i in range(0, len(rows), batch_size):
                batch = rows[i:i + batch_size]
                batch_data = []
                
                for row in batch:
                    row_data = [row[col] for col in column_names]
                    batch_data.append(row_data)
                
                try:
                    local_cursor.executemany(insert_sql, batch_data)
                    local_conn.commit()
                    migrated_count += len(batch_data)
                    
                    if migrated_count % 5000 == 0:
                        logger.info(f"Migrated {migrated_count} rows from {external_table}")
                        
                except Exception as e:
                    logger.error(f"Failed to insert batch in {local_table}: {e}")
                    local_conn.rollback()
                    continue
            
            external_conn.close()
            local_conn.close()
            
            logger.info(f"Successfully migrated {migrated_count} rows from {external_table} to {local_table}")
            return migrated_count
            
        except Exception as e:
            logger.error(f"Failed to migrate data from {external_table}: {e}")
            return 0
    
    def run_migration(self):
        """Run complete migration from external to local PostgreSQL"""
        logger.info("Starting migration from external PostgreSQL database...")
        
        try:
            # Test connections
            external_conn = self.get_external_connection()
            local_conn = self.get_local_connection()
            
            logger.info("Database connections established successfully")
            
            # Discover tables
            tables = self.discover_external_tables()
            
            if not tables:
                logger.warning("No tables found in external database")
                return
            
            # Migrate each table
            total_rows = 0
            
            for table_name in tables:
                try:
                    logger.info(f"Migrating table: {table_name}")
                    
                    # Get table schema
                    schema = self.get_table_schema(table_name, external_conn)
                    
                    if not schema['columns']:
                        logger.warning(f"No columns found for table {table_name}, skipping")
                        continue
                    
                    # Create local table
                    local_table_name = self.create_local_table(table_name, schema, local_conn)
                    
                    # Migrate data
                    row_count = self.migrate_table_data(table_name, local_table_name)
                    
                    self.migration_stats[table_name] = {
                        'local_table': local_table_name,
                        'rows_migrated': row_count,
                        'status': 'SUCCESS'
                    }
                    
                    total_rows += row_count
                    
                except Exception as e:
                    error_msg = f"Failed to migrate table {table_name}: {e}"
                    logger.error(error_msg)
                    self.errors.append(error_msg)
                    
                    self.migration_stats[table_name] = {
                        'local_table': f"external_{table_name}",
                        'rows_migrated': 0,
                        'status': 'FAILED',
                        'error': str(e)
                    }
            
            external_conn.close()
            local_conn.close()
            
            # Print summary
            self.print_migration_summary()
            
            logger.info(f"Migration completed. Total rows migrated: {total_rows}")
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            raise
    
    def print_migration_summary(self):
        """Print migration summary"""
        print("\n" + "="*80)
        print("EXTERNAL POSTGRESQL MIGRATION SUMMARY")
        print("="*80)
        
        total_rows = 0
        successful_tables = 0
        failed_tables = 0
        
        for table_name, stats in self.migration_stats.items():
            status = stats['status']
            rows = stats['rows_migrated']
            local_table = stats['local_table']
            
            if status == 'SUCCESS':
                print(f"✓ {table_name} -> {local_table} ({rows} rows)")
                successful_tables += 1
                total_rows += rows
            else:
                print(f"✗ {table_name} -> {local_table} (FAILED: {stats.get('error', 'Unknown error')})")
                failed_tables += 1
        
        print(f"\nSUMMARY:")
        print(f"  Tables processed: {len(self.migration_stats)}")
        print(f"  Successful: {successful_tables}")
        print(f"  Failed: {failed_tables}")
        print(f"  Total rows migrated: {total_rows}")
        
        if self.errors:
            print(f"\nERRORS:")
            for error in self.errors:
                print(f"  - {error}")
        
        print("="*80)

def main():
    """Main migration function"""
    try:
        migration = ExternalPostgresMigration()
        migration.run_migration()
        return 0
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return 1

if __name__ == "__main__":
    exit(main())