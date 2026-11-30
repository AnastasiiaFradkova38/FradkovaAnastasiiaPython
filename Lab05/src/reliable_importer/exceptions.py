class ApplicationError(Exception):
    """Base application exception."""


class ConfigurationError(ApplicationError):
    """Raised when configuration is missing or invalid."""


class DataError(ApplicationError):
    """Base data processing exception."""


class DataImportError(DataError):
    """Raised when input file cannot be read."""


class RecordValidationError(DataError):
    """Raised when a single record fails validation."""

    def __init__(
        self,
        message: str,
        *,
        line_number: int | None = None,
        field: str | None = None,
    ) -> None:
        super().__init__(message)
        self.line_number = line_number
        self.field = field


class DataExportError(DataError):
    """Raised when output file cannot be written."""