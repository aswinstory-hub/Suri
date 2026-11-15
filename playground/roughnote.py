import pandas as pd
import numpy as np


from Core.Data import get_data
from Core.Validator import validate_data
from Core.Ticker import Ticker

ticker = Ticker["TATASTEEL"]

df = get_data(
    ticker=ticker,
    start_date="2026-01-01",
    end_date="2026-11-12",
    timeframe="5m",
)

df = validate_data(df)
