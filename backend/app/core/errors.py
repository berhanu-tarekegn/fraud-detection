"""Custom error classes"""


class FraudEngineError(Exception):
    """Base exception for fraud engine"""
    pass


class RuleNotFoundError(FraudEngineError):
    """Rule not found"""
    pass


class RuleValidationError(FraudEngineError):
    """Rule DSL validation failed"""
    pass


class RuleNotPublishedError(FraudEngineError):
    """Rule is not published"""
    pass


class ProviderError(FraudEngineError):
    """Provider call failed"""
    pass


class ProviderNotFoundError(FraudEngineError):
    """Provider not found"""
    pass


class RateLimitError(FraudEngineError):
    """Rate limit exceeded"""
    pass


class EvaluationError(FraudEngineError):
    """Rule evaluation failed"""
    pass


class KeycloakIntegrationError(FraudEngineError):
    """Raised when Keycloak admin operations fail."""

    def __init__(self, message: str, status_code: int = 500, detail: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.detail = detail or message
