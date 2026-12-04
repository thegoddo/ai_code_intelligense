class AppError(Exception):
    """A problem we can explain to the user, with the HTTP status to return."""

    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.message = message
        self.status = status
