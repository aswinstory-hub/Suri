import logging
import multiprocessing
from time import perf_counter


from Core.Chart import Chart
from Core.Data import get_data
from Core.Validator import validate_data
from Core.Ticker import Ticker


logger = logging.getLogger("chart.perf")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    ticker = Ticker["DIXON"]

    started = perf_counter()
    df = get_data(
        ticker=ticker,
        start_date="2026-01-01",
        end_date="2026-11-12",
        timeframe="5m",
    )
    fetched = perf_counter()

    df = validate_data(df)
    validated = perf_counter()

    chart = Chart(df, title="Dixon", width=1400, height=900)
    prepared = perf_counter()
    chart.show()
    rendered = perf_counter()
    logger.info("DIXON rows: %s", f"{len(df):,}")
    logger.info("Fetch: %.3fs", fetched - started)
    logger.info("Validation: %.3fs", validated - fetched)
    logger.info("Chart preparation: %.3fs", prepared - validated)
    logger.info("Startup through first painted frame: %.3fs", rendered - prepared)
    logger.info("Total to first painted frame: %.3fs", rendered - started)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
