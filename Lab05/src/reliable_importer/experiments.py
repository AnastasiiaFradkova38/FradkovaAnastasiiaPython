import csv
import time
import tracemalloc
from pathlib import Path
from reliable_importer.exceptions import DataExportError, RecordValidationError
from reliable_importer.exporters import export_accounts_json
from reliable_importer.readers import generate_csv_dataset
from reliable_importer.services import ImportStatistics, import_accounts


def run_strict_vs_tolerant_experiment(data_dir: Path, output_dir: Path) -> None:
    print("\n" + "=" * 20 + " EXPERIMENT 1: STRICT VS TOLERANT (1000 + 10) " + "=" * 20)
    file_path = data_dir / "bench_strict_tolerant.csv"
    generate_csv_dataset(file_path, valid_count=1000, invalid_count=10)

    # Strict mode
    strict_stats = ImportStatistics()
    strict_exported = 0
    strict_status = "OK"
    try:
        records = import_accounts(file_path, skip_invalid=False, statistics=strict_stats)
        strict_exported = export_accounts_json(records, output_dir / "strict_out.json")
    except RecordValidationError:
        strict_status = "Aborted (RecordValidationError)"

    # Tolerant mode
    tol_stats = ImportStatistics()
    records_tol = import_accounts(file_path, skip_invalid=True, statistics=tol_stats)
    tol_exported = export_accounts_json(records_tol, output_dir / "tolerant_out.json")

    print(f"{'Metric':<22} | {'Strict':<32} | {'Tolerant':<20}")
    print("-" * 80)
    print(f"{'Processed':<22} | {strict_stats.total:<32} | {tol_stats.total:<20}")
    print(f"{'Valid':<22} | {strict_stats.valid:<32} | {tol_stats.valid:<20}")
    print(f"{'Invalid':<22} | {strict_stats.invalid:<32} | {tol_stats.invalid:<20}")
    print(f"{'Exported':<22} | {strict_exported:<32} | {tol_exported:<20}")
    print(f"{'Status':<22} | {strict_status:<32} | {'Completed':<20}")


def run_streaming_vs_eager_experiment(data_dir: Path) -> None:
    print("\n" + "=" * 20 + " EXPERIMENT 2: STREAMING VS EAGER " + "=" * 20)
    print(f"{'Records':>10} | {'Eager time':>11} | {'Stream time':>11} | {'Eager RAM':>11} | {'Stream RAM':>11}")
    print("-" * 66)

    for size in (10_000, 100_000, 500_000):
        file_path = data_dir / f"bench_{size}.csv"
        if not file_path.exists():
            generate_csv_dataset(file_path, valid_count=size)

        # Eager
        tracemalloc.start()
        start = time.perf_counter()
        with file_path.open("r", encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
            _ = len(rows)
        eager_time = time.perf_counter() - start
        _, eager_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # Streaming
        tracemalloc.start()
        start = time.perf_counter()
        with file_path.open("r", encoding="utf-8", newline="") as file:
            count = sum(1 for _ in csv.DictReader(file))
        stream_time = time.perf_counter() - start
        _, stream_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        print(
            f"{size:>10} | {eager_time:>9.4f} s | {stream_time:>9.4f} s | "
            f"{eager_peak / (1024 * 1024):>8.2f} MB | {stream_peak / (1024 * 1024):>8.2f} MB"
        )


def run_atomic_output_experiment(output_dir: Path) -> None:
    print("\n" + "=" * 20 + " EXPERIMENT 4: ATOMIC OUTPUT " + "=" * 20)
    target = output_dir / "atomic_test.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('[{"status": "previous_valid_data"}]\n', encoding="utf-8")

    def failing_generator():
        raise ValueError("Simulated crash during export")
        yield  # pragma: no cover

    try:
        export_accounts_json(failing_generator(), target)
    except DataExportError as exc:
        print(f"Caught expected error: {exc} (cause: {exc.__cause__})")
        print(f"Previous output intact: {target.read_text(encoding='utf-8').strip()}")
        tmp_exists = target.with_suffix(".json.tmp").exists()
        print(f"Temporary .tmp file exists: {tmp_exists}")