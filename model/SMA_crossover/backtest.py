import pandas as pd
import numpy as np

from Core.Data import get_data
from Core.Validator import validate_data
from Core.Ticker import Ticker

from .strategy import indicators


ticker = Ticker["TATASTEEL"]

df = get_data(ticker, "2026-01-01", "2026-02-02", "5m")

df = validate_data(df)

indicators(df)
