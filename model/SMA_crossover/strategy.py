import numpy as np
import pandas as pd


FAST_SMA = 9
SLOW_SMA = 21


def indicators(df):
    df = df.copy()

    df["fast_sma"] = df["close"].rolling(FAST_SMA).mean()
    df["slow_sma"] = df["close"].rolling(SLOW_SMA).mean()

    print(df)
