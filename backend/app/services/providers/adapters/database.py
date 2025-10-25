"""Database provider adapter for querying internal databases"""
from typing import Dict, Any, Optional, List
import logging
import asyncpg
import json
import re
from datetime import datetime, date
from decimal import Decimal

from app.services.providers.base import BaseProvider

logger = logging.getLogger(__name__)


class DatabaseProvider(BaseProvider):
    """
    Provider for querying internal/external databases
    Supports PostgreSQL databases with SQL query execution
    
    Features:
    - Connection pooling for performance
    - Multiple row result support
    - Aggregation query handling
    - Type conversion (timestamp, decimal, boolean)
    - Query safety checks (SELECT only)
    - NULL value handling
    - Feature mapping with expressions
    
    Usage:
    - Table names MUST be quoted for PascalCase names: "Customer" not Customer
    - Only SELECT queries are allowed
    - Query templates use :parameter syntax (converted to $1, $2, etc.)
    """
    
    def __init__(self, provider_config: Dict[str, Any]):
        super().__init__(provider_config)
        self.db_pool = None
        self.query_template = provider_config.get("credentials", {}).get("query_template", "")
        self.connection_string = provider_config.get("base_url", "")  # Database connection string
        self.feature_mapping = provider_config.get("credentials", {}).get("feature_mapping", {})
        
        # Validate connection string
        self._validate_connection_string()
    
    def _validate_connection_string(self):
        """Validate PostgreSQL connection string format"""
        if not self.connection_string:
            raise ValueError(
                f"Connection string is required for database provider {self.name}"
            )
        
        if not self.connection_string.startswith('postgresql://'):
            raise ValueError(
                f"Invalid PostgreSQL connection string for {self.name}. "
                "Must start with 'postgresql://'"
            )
        
        logger.info(f"Connection string validated for provider {self.name}")
    
    def make_cache_key(self, **kwargs) -> str:
        """
        Generate cache key for this database query
        """
        # Create a cache key from the provider name and parameters
        params_str = "_".join(f"{k}={v}" for k, v in sorted(kwargs.items()) if k != "db")
        return f"db_provider:{self.name}:{params_str}"
    
    def normalize(self, raw_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize database response using feature mapping
        
        The feature_mapping in credentials defines how to map
        database columns to feature names:
        {
          "id_duplicate_count": "customer_count",
          "has_duplicates": "customer_count > 1"
        }
        """
        if not raw_response:
            return {}
        
        # First, convert all types to JSON-serializable format
        converted_response = self._convert_types(raw_response)
        
        normalized = {}
        
        # If feature mapping is provided, use it
        if self.feature_mapping:
            for feature_name, mapping in self.feature_mapping.items():
                if isinstance(mapping, str):
                    # Direct column mapping
                    if mapping in converted_response:
                        normalized[feature_name] = converted_response[mapping]
                    # Expression evaluation (simple)
                    elif ">" in mapping or "<" in mapping or "=" in mapping:
                        # Simple expression evaluation
                        try:
                            # Extract column and value
                            for op in [">", "<", ">=", "<=", "==", "!="]:
                                if op in mapping:
                                    col, val = mapping.split(op)
                                    col = col.strip()
                                    val = val.strip()
                                    
                                    if col in converted_response:
                                        col_val = converted_response[col]
                                        val = int(val) if val.isdigit() else val
                                        
                                        if op == ">":
                                            normalized[feature_name] = col_val > val
                                        elif op == "<":
                                            normalized[feature_name] = col_val < val
                                        elif op == ">=":
                                            normalized[feature_name] = col_val >= val
                                        elif op == "<=":
                                            normalized[feature_name] = col_val <= val
                                        elif op == "==":
                                            normalized[feature_name] = col_val == val
                                        elif op == "!=":
                                            normalized[feature_name] = col_val != val
                                    break
                        except Exception as e:
                            logger.warning(f"Failed to evaluate expression {mapping}: {e}")
                            normalized[feature_name] = None
                else:
                    # Complex mapping
                    normalized[feature_name] = mapping
        else:
            # No mapping - return converted response
            normalized = converted_response
        
        return normalized
    
    def _convert_types(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert database types to JSON-serializable types
        Handles: datetime, Decimal, NULL, lists, tuples
        """
        converted = {}
        for key, value in data.items():
            # Handle NULL values explicitly
            if value is None:
                converted[key] = None
            elif isinstance(value, (datetime, date)):
                converted[key] = value.isoformat()
            elif isinstance(value, Decimal):
                converted[key] = float(value)
            elif isinstance(value, (list, tuple)):
                converted[key] = [
                    None if v is None
                    else v.isoformat() if isinstance(v, (datetime, date))
                    else float(v) if isinstance(v, Decimal)
                    else v
                    for v in value
                ]
            else:
                converted[key] = value
        return converted
    
    def _validate_query_safety(self, query: str) -> tuple[bool, Optional[str]]:
        """
        Validate query safety - only allow SELECT queries
        
        Returns:
            Tuple of (is_safe, error_message)
        """
        query_upper = query.strip().upper()
        
        # Must be a SELECT query or WITH (CTE) that contains SELECT
        if not (query_upper.startswith('SELECT') or query_upper.startswith('WITH')):
            return False, "Only SELECT queries and CTEs (WITH) are allowed"
        
        # Check for dangerous keywords
        dangerous_keywords = [
            'DROP', 'DELETE', 'INSERT', 'UPDATE', 'TRUNCATE', 
            'ALTER', 'CREATE', 'GRANT', 'REVOKE'
        ]
        
        for keyword in dangerous_keywords:
            # Use word boundary to avoid false positives (e.g., "DROP" in "DROPDOWN")
            if re.search(r'\b' + keyword + r'\b', query_upper):
                return False, f"Query contains forbidden keyword: {keyword}"
        
        return True, None
    
    async def _get_connection_pool(self):
        """Get or create database connection pool"""
        if self.db_pool is None:
            try:
                self.db_pool = await asyncpg.create_pool(
                    self.connection_string,
                    min_size=1,
                    max_size=10,
                    timeout=self.timeout_ms / 1000
                )
                logger.info(f"Database connection pool created for {self.name}")
            except Exception as e:
                logger.error(f"Failed to create database pool for {self.name}: {e}")
                raise
        
        return self.db_pool
    
    async def call(self, **kwargs) -> Dict[str, Any]:
        """
        Execute SQL query against the database
        
        Args:
            **kwargs: Parameters to substitute in query template
            
        Returns:
            Query result as dictionary
            For single row: returns the row data
            For multiple rows: returns first row + metadata (_row_count, _all_rows)
        """
        try:
            # Get connection pool
            pool = await self._get_connection_pool()
            
            # Prepare query by substituting parameters
            query = self.query_template
            params = []
            
            # Replace named parameters with $1, $2, etc.
            param_map = {}
            param_index = 1
            for key, value in kwargs.items():
                if key in query:
                    placeholder = f":{key}"
                    if placeholder in query:
                        query = query.replace(placeholder, f"${param_index}")
                        params.append(value)
                        param_map[key] = param_index
                        param_index += 1
            
            # Validate query safety
            is_safe, error_msg = self._validate_query_safety(query)
            if not is_safe:
                logger.error(f"Unsafe query rejected for provider {self.name}: {error_msg}")
                return {"error": error_msg}
            
            logger.info(f"Executing query for provider {self.name}")
            logger.debug(f"Query: {query}")
            logger.debug(f"Params: {params}")
            
            # Execute query
            async with pool.acquire() as conn:
                # Fetch all rows (changed from fetchrow to fetch)
                rows = await conn.fetch(query, *params)
                
                if rows:
                    # Convert all rows to dictionaries
                    all_results = [dict(row) for row in rows]
                    
                    if len(all_results) == 1:
                        # Single row - return as-is
                        result = all_results[0]
                        logger.debug(f"Query result (single row): {result}")
                        return result
                    else:
                        # Multiple rows - return first row with metadata
                        result = all_results[0].copy()
                        result['_row_count'] = len(all_results)
                        result['_all_rows'] = all_results
                        logger.debug(f"Query result ({len(all_results)} rows): {result}")
                        return result
                else:
                    logger.warning(f"No results for query")
                    logger.debug(f"Query: {query}, Params: {params}")
                    return {}
        
        except asyncpg.PostgresError as e:
            error_msg = str(e)
            
            # Provide helpful Qena-specific error messages
            if 'relation' in error_msg and 'does not exist' in error_msg:
                logger.error(f"Table not found - remember to quote PascalCase table names: {e}")
                return {
                    "error": "Table not found. For Qena database, use quoted names like \"Customer\" not Customer",
                    "details": error_msg
                }
            elif 'column' in error_msg and 'does not exist' in error_msg:
                logger.error(f"Column not found: {e}")
                return {
                    "error": f"Column not found in Qena database",
                    "details": error_msg
                }
            elif 'syntax error' in error_msg:
                logger.error(f"SQL syntax error: {e}")
                return {
                    "error": "SQL syntax error - check query template",
                    "details": error_msg
                }
            else:
                logger.error(f"Database error in provider {self.name}: {e}")
                return {"error": error_msg}
        
        except Exception as e:
            logger.error(f"Error executing query in provider {self.name}: {e}")
            return {"error": str(e)}
    
    async def test_connection(self) -> Dict[str, Any]:
        """
        Test database connection
        
        Returns:
            Connection status
        """
        try:
            pool = await self._get_connection_pool()
            async with pool.acquire() as conn:
                result = await conn.fetchval("SELECT 1")
                return {
                    "success": True,
                    "message": "Database connection successful",
                    "test_query_result": result
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"Database connection failed: {str(e)}",
                "error": str(e)
            }
    
    async def close(self):
        """Close database connection pool"""
        if self.db_pool:
            await self.db_pool.close()
            self.db_pool = None
            logger.info(f"Database connection pool closed for {self.name}")

