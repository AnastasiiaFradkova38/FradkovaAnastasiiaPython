import logging
from pathlib import Path
from reliable_importer.config import load_config
from reliable_importer.exceptions import ApplicationError
from reliable_importer.experiments import (
    run_atomic_output_experiment,
    run_streaming_vs_eager_experiment,
    run_strict_vs_tolerant_experiment,
)
from reliable_importer.exporters import export_accounts_json
from reliable_importer.logging_config import configure_logging
from reliable_importer.readers import create_sample_csv
from reliable_importer.services import (
    ImportStatistics,
    filter_by_min_balance,
    import_accounts,
)
from reliable_importer.utils import logged_operation

logger = logging.getLogger(__name__)


def main() -> None:
    sample_csv = Path("data/accounts.csv")
    if not sample_csv.exists():
        create_sample_csv(sample_csv)

    try:
        config = load_config(Path("config.yaml"))
        configure_logging(config.logging.level, config.logging.path)

        statistics = ImportStatistics()
        with logged_operation("Bank accounts import/export"):
            accounts = import_accounts(
                config.input_path,
                skip_invalid=config.processing.skip_invalid,
                statistics=statistics,
            )
            selected = filter_by_min_balance(accounts, config.processing.minimum_balance)
            exported = export_accounts_json(selected, config.output_path)

        logger.info(
            "Summary: total=%s, valid=%s, invalid=%s, exported=%s",
            statistics.total,
            statistics.valid,
            statistics.invalid,
            exported,
        )

        # Експерименти для звіту (відключаємо спам WARNING у консоль під час бенчмарків)
        logging.getLogger("reliable_importer.services").setLevel(logging.ERROR)
        run_strict_vs_tolerant_experiment(Path("data"), Path("output"))
        run_streaming_vs_eager_experiment(Path("data"))
        run_atomic_output_experiment(Path("output"))

    except ApplicationError as error:
        logger.error("Application error: %s", error)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()