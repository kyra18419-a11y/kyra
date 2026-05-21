"""Client exceptions."""


class KyraError(Exception):
    """Base exception for Kyra client errors."""
    pass


class APIError(KyraError):
    """Error returned by the API."""
    
    def __init__(self, message: str, status_code: int = None, response: dict = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class ConnectionError(KyraError):
    """Error connecting to the API."""
    pass


class ValidationError(KyraError):
    """Validation error."""
    pass


class NotFoundError(APIError):
    """Resource not found."""
    
    def __init__(self, message: str = "Resource not found", **kwargs):
        super().__init__(message, status_code=404, **kwargs)


class TimeoutError(KyraError):
    """Request timeout."""
    pass




