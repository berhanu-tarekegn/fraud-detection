"""Dynamic DDL service for per-rule match tables"""
import logging
from sqlalchemy import Engine, text
from typing import Dict, Any

from app.schemas.rule import RuleDSL
from app.core.errors import FraudEngineError

logger = logging.getLogger(__name__)

# SQL type mapping
TYPE_MAP = {
    "string": "TEXT",
    "int": "INTEGER",
    "float": "NUMERIC",
    "bool": "BOOLEAN",
    "datetime": "TIMESTAMPTZ"
}


def ensure_rule_table(engine: Engine, rule_id: str, dsl: RuleDSL) -> str:
    """
    Create or ensure per-rule match table exists.
    
    Args:
        engine: SQLAlchemy engine
        rule_id: Rule UUID
        dsl: Rule DSL
        
    Returns:
        Table name
        
    Raises:
        FraudEngineError: If table creation fails
    """
    # Generate table name
    table_name = f"rule_{rule_id.replace('-', '_')}_matches"
    
    # Build column definitions
    columns = []
    
    # Get column definitions from DSL
    column_map = {col.name: col.type for col in dsl.schema.columns}
    
    # Add columns from table.include
    for col_name in dsl.table.include:
        if col_name not in column_map:
            raise FraudEngineError(f"Column {col_name} not found in schema")
        
        col_type = column_map[col_name]
        sql_type = TYPE_MAP.get(col_type, "TEXT")
        
        # Check if it's a primary key
        if col_name in dsl.schema.primary_key:
            columns.append(f"{col_name} {sql_type} NOT NULL")
        else:
            columns.append(f"{col_name} {sql_type}")
    
    # Add metadata columns
    columns.extend([
        "is_current BOOLEAN DEFAULT FALSE",
        "rule_score NUMERIC",
        "reasons JSONB",
        "evidence JSONB",
        "first_matched_at TIMESTAMPTZ",
        "last_matched_at TIMESTAMPTZ",
        "source_version INTEGER NOT NULL"
    ])
    
    # Build primary key constraint
    pk_cols = ", ".join(dsl.schema.primary_key)
    columns.append(f"PRIMARY KEY ({pk_cols})")
    
    # Create table SQL
    create_sql = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        {", ".join(columns)}
    )
    """
    
    # Create indexes
    index_sqls = [
        f"CREATE INDEX IF NOT EXISTS {table_name}_is_current_idx ON {table_name} (is_current)",
        f"CREATE INDEX IF NOT EXISTS {table_name}_last_matched_idx ON {table_name} (last_matched_at DESC)"
    ]
    
    try:
        with engine.connect() as conn:
            # Create table
            conn.execute(text(create_sql))
            
            # Create indexes
            for index_sql in index_sqls:
                conn.execute(text(index_sql))
            
            conn.commit()
        
        logger.info(
            f"Created/verified table {table_name}",
            extra={"table_name": table_name, "rule_id": rule_id}
        )
        
        return table_name
    
    except Exception as e:
        logger.error(
            f"Failed to create table {table_name}: {e}",
            extra={"table_name": table_name, "error": str(e)}
        )
        raise FraudEngineError(f"Failed to create rule table: {e}")

