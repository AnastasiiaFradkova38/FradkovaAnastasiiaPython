import logging
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from reliable_importer.exceptions import RecordValidationError
from reliable_importer.models import AccountRecord
from reliable_importer.readers import read_csv_rows
from reliable_importer.validators import parse_account_record

logger = logging.getLogger(__name__)


@dataclass
class ImportStatistics:
    total: int = 0
    valid: int = 0
    invalid: int = 0


def import_accounts(
    path: Path,
    *,
    skip_invalid: bool,
    statistics: ImportStatistics,
) -> Iterator[AccountRecord]:
    for line_number, row in read_csv_rows(path):
        statistics.total += 1
        try:
            record = parse_account_record(row, line_number=line_number)
        except RecordValidationError as error:
            statistics.invalid += 1
            logger.warning(
                "Invalid record at line %s (field=%s): %s",
                error.line_number,
                error.field,
                error,
            )
            if skip_invalid:
                continue
            raise
        statistics.valid += 1
        yield record


def filter_by_min_balance(
    records: Iterable[AccountRecord],
    minimum_balance: float,
) -> Iterator[AccountRecord]:
    for record in records:
        if record.final_balance >= minimum_balance:
            yield record