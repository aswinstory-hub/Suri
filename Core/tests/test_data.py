from datetime import date, datetime

import pandas as pd
import pytest

from core import Data


TICKER = {
    "name": "RELIANCE",
    "security_id": 2885,
    "exchange_segment": "NSE_EQ",
    "instrument": "EQUITY",
}


class FakeResponse:
    ok = True

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


class FakeSession:
    def __init__(self, body=None):
        self.headers = {}
        self.body = body or {
            "timestamp": [],
            "open": [],
            "high": [],
            "low": [],
            "close": [],
            "volume": [],
        }
        self.calls = []
        self.closed = False

    def post(self, url, json, timeout):
        self.calls.append((url, json, timeout))
        return FakeResponse(self.body)

    def close(self):
        self.closed = True


def install_fake_session(monkeypatch, session):
    monkeypatch.setattr(Data, "_load_token", lambda: "test-token")
    monkeypatch.setattr(Data, "_make_session", lambda _token: session)


@pytest.mark.parametrize("ticker", [None, "RELIANCE", {}])
def test_get_data_rejects_invalid_ticker_before_loading_token(monkeypatch, ticker):
    def unexpected_token_load():
        pytest.fail("token loading should not happen for an invalid ticker")

    monkeypatch.setattr(Data, "_load_token", unexpected_token_load)

    with pytest.raises((TypeError, ValueError)):
        Data.get_data(ticker, start_date="2025-01-01", end_date="2025-01-02")


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"timeframe": "2m"}, "Unsupported timeframe"),
        ({"default_limit": 0}, "positive integer"),
        ({"default_limit": True}, "positive integer"),
        ({"start_date": "2025-02-02", "end_date": "2025-02-01"}, "after"),
        ({"start_date": "bad-date"}, "YYYY-MM-DD"),
    ],
)
def test_get_data_rejects_invalid_arguments_before_loading_token(
    monkeypatch, kwargs, message
):
    monkeypatch.setattr(
        Data,
        "_load_token",
        lambda: pytest.fail("token loading should not happen"),
    )

    with pytest.raises(ValueError, match=message):
        Data.get_data(TICKER, **kwargs)


def test_load_token_reads_expected_env_variable(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("DHAN_ACCESS_TOKEN=sample-token\n", encoding="utf-8")

    assert Data._load_token(env_file) == "sample-token"


def test_load_token_reports_missing_file_and_token(tmp_path):
    with pytest.raises(FileNotFoundError):
        Data._load_token(tmp_path / "missing.env")

    env_file = tmp_path / ".env"
    env_file.write_text("OTHER=value\n", encoding="utf-8")
    with pytest.raises(ValueError, match="DHAN_ACCESS_TOKEN"):
        Data._load_token(env_file)


def test_make_session_sets_authentication_headers():
    session = Data._make_session("sample-token")
    try:
        assert session.headers["access-token"] == "sample-token"
        assert session.headers["Content-Type"] == "application/json"
        assert session.headers["Accept"] == "application/json"
    finally:
        session.close()


def test_request_data_validates_http_and_json_errors():
    class HttpErrorResponse:
        ok = False
        status_code = 401
        text = "unauthorized"

    class BadJsonResponse:
        ok = True

        def json(self):
            raise ValueError("bad json")

    class Session:
        def __init__(self, response):
            self.response = response

        def post(self, *_args, **_kwargs):
            return self.response

    with pytest.raises(RuntimeError, match="401"):
        Data._request_data(Session(HttpErrorResponse()), "charts/historical", {})

    with pytest.raises(RuntimeError, match="invalid JSON"):
        Data._request_data(Session(BadJsonResponse()), "charts/historical", {})


def test_request_data_unwraps_data_and_reports_api_failure():
    class Session:
        def __init__(self, body):
            self.body = body

        def post(self, *_args, **_kwargs):
            return FakeResponse(self.body)

    wrapped = {"data": {"timestamp": [1]}}
    assert Data._request_data(Session(wrapped), "charts/historical", {}) == {
        "timestamp": [1]
    }

    with pytest.raises(RuntimeError, match="bad request"):
        Data._request_data(
            Session({"status": "failure", "remarks": "bad request"}),
            "charts/historical",
            {},
        )


def test_format_data_converts_timezone_sorts_deduplicates_and_coerces_values():
    first = int(datetime(2025, 1, 2, 9, 15, tzinfo=Data.IST).timestamp())
    second = first + 60
    frame = Data._format_data(
        {
            "timestamp": [second, first, first],
            "open": ["12", "10", "11"],
            "high": [13, 11, 12],
            "low": [11, 9, 10],
            "close": [12, 10, 11],
            "volume": [100, 80, 90],
        }
    )

    assert list(frame.columns) == Data.COLUMNS
    assert frame["timestamp"].is_monotonic_increasing
    assert frame["timestamp"].dt.tz is not None
    assert str(frame["timestamp"].dt.tz) == "Asia/Kolkata"
    assert len(frame) == 2
    assert frame.iloc[0]["open"] == 11  # Last duplicate is retained.
    assert pd.api.types.is_numeric_dtype(frame["open"])


def test_format_data_rejects_missing_columns_and_mismatched_lengths():
    with pytest.raises(RuntimeError, match="Missing"):
        Data._format_data({"timestamp": []})

    with pytest.raises(RuntimeError, match="mismatched lengths"):
        Data._format_data(
            {
                "timestamp": [1],
                "open": [],
                "high": [1],
                "low": [1],
                "close": [1],
                "volume": [1],
            }
        )


def test_format_data_returns_empty_frame_for_empty_responses():
    frame = Data._format_data([{}, None])

    assert list(frame.columns) == Data.COLUMNS
    assert frame.empty


def test_get_data_fetches_daily_data_and_attaches_metadata(monkeypatch):
    session = FakeSession(
        {
            "timestamp": [int(datetime(2025, 1, 2, tzinfo=Data.IST).timestamp())],
            "open": [10],
            "high": [12],
            "low": [9],
            "close": [11],
            "volume": [100],
        }
    )
    install_fake_session(monkeypatch, session)

    frame = Data.get_data(
        TICKER,
        start_date="2025-01-01",
        end_date="2025-01-02",
        timeframe="1d",
    )

    assert len(session.calls) == 1
    url, payload, timeout = session.calls[0]
    assert url == f"{Data.BASE_URL}/charts/historical"
    assert payload["securityId"] == "2885"
    assert payload["fromDate"] == "2025-01-01"
    assert payload["toDate"] == "2025-01-03"
    assert payload["expiryCode"] == 0
    assert timeout == Data.REQUEST_TIMEOUT
    assert session.closed
    assert frame.attrs["ticker"] == "RELIANCE"
    assert frame.attrs["timeframe"] == "1d"
    assert frame.attrs["records_received"] == 1


def test_get_data_splits_intraday_requests_into_90_day_chunks(monkeypatch):
    session = FakeSession()
    install_fake_session(monkeypatch, session)

    Data.get_data(
        TICKER,
        start_date="2025-01-01",
        end_date="2025-04-01",
        timeframe="5m",
    )

    assert len(session.calls) == 2
    first_payload = session.calls[0][1]
    second_payload = session.calls[1][1]
    assert first_payload["interval"] == "5"
    assert first_payload["fromDate"] == "2025-01-01 00:00:00"
    assert first_payload["toDate"] == "2025-03-31 23:59:59"
    assert second_payload["fromDate"] == "2025-04-01 00:00:00"
    assert second_payload["toDate"] == "2025-04-01 23:59:59"
    assert session.closed


def test_get_data_closes_session_when_fetch_fails(monkeypatch):
    class FailingSession(FakeSession):
        def post(self, *_args, **_kwargs):
            raise RuntimeError("network failure")

    session = FailingSession()
    install_fake_session(monkeypatch, session)

    with pytest.raises(RuntimeError, match="network failure"):
        Data.get_data(
            TICKER,
            start_date="2025-01-01",
            end_date="2025-01-02",
            timeframe="1d",
        )

    assert session.closed


def test_date_parser_accepts_date_datetime_and_iso_string():
    parsed_date = date(2025, 1, 2)
    parsed_datetime = datetime(2025, 1, 2, 12, 30)

    assert Data._parse_date(parsed_date, "date") == parsed_date
    assert Data._parse_date(parsed_datetime, "datetime") == parsed_date
    assert Data._parse_date("2025-01-02", "string") == parsed_date
