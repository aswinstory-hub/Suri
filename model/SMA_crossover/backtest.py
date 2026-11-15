import pandas as pd
import numpy as np

from Core.Data import get_data
from Core.Validator import validate_data
from Core.Ticker import Ticker

# Settings
FAST_SMA = 9
SLOW_SMA = 21

ticker = Ticker["TATASTEEL"]
