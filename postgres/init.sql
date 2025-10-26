-- PostgreSQL Initialization Script
-- Creates required databases for FraudGuard application

-- Create fraud_db database for backend
SELECT 'CREATE DATABASE fraud_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'fraud_db')\gexec

-- Create keycloak database for Keycloak
SELECT 'CREATE DATABASE keycloak'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'keycloak')\gexec

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE fraud_db TO postgres;
GRANT ALL PRIVILEGES ON DATABASE keycloak TO postgres;

-- Log completion
DO $$
BEGIN
  RAISE NOTICE 'Database initialization completed successfully';
  RAISE NOTICE 'Created databases: fraud_db, keycloak';
END $$;
