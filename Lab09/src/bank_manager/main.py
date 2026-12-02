"""Run banking statistics profiling and identify the bottleneck."""

from bank_manager.profiling import run_cprofile, run_tracemalloc


def main() -> None:
    """Profile execution time (cumtime) and peak memory usage."""
    run_cprofile()
    run_tracemalloc()


if __name__ == "__main__":
    main()