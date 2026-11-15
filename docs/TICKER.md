# Ticker Lookup

`core/Ticker.py` provides the 218 NSE F&O stock tickers from the supplied list. Use `Ticker[...]` to get the metadata dictionary accepted by `core.Data.get_data()`.

## Usage

```python
from core.Data import get_data
from core.Ticker import Ticker

# The lookup is case-insensitive and ignores punctuation in the key.
ticker = Ticker["TATA_STEEL"]
print(ticker)
# {'name': 'TATASTEEL', 'security_id': '3499', 'exchange_segment': 'NSE_EQ', 'instrument': 'EQUITY'}

df = get_data(
    ticker=ticker,
    start_date="2026-01-01",
    end_date="2026-11-12",
    timeframe="5m",
)
```

The Data engine reads `Suri/.env` automatically; no credential path argument is needed.

The returned dictionary contains the fields required by the Data engine:

| Field | Value | Meaning |
|---|---|---|
| `name` | Official NSE trading symbol | Used in logs and DataFrame metadata |
| `security_id` | Dhan security ID as a string | Identifies the instrument to Dhan |
| `exchange_segment` | `NSE_EQ` | NSE equity segment |
| `instrument` | `EQUITY` | Dhan instrument type |

Ticker keys can use underscores or punctuation for readability. For example, `Ticker["TATA_STEEL"]` and `Ticker["TATASTEEL"]` resolve to the same entry. The value returned uses the official trading symbol.

## Errors

- A non-string key raises `TypeError`.
- A symbol outside the supplied list raises `KeyError`.

## Security ID source

Security IDs were matched to NSE equity (`NSE_EQ`, `EQUITY`, series `EQ`) records in Dhan’s official [instrument list](https://dhanhq.co/docs/v2/instruments/). If Dhan changes its security master or the supported list changes, update the mapping in `core/Ticker.py`.

## Supported stocks

The following company names and NSE trading symbols are available through `Ticker[...]`.

| # | Company | Ticker name |
|---:|---|---|
| 1 | 360 ONE WAM LIMITED | `360ONE` |
| 2 | ABB India Limited | `ABB` |
| 3 | APL Apollo Tubes Limited | `APLAPOLLO` |
| 4 | AU Small Finance Bank Limited | `AUBANK` |
| 5 | Adani Energy Solutions Limited | `ADANIENSOL` |
| 6 | Adani Enterprises Limited | `ADANIENT` |
| 7 | Adani Green Energy Limited | `ADANIGREEN` |
| 8 | Adani Ports and Special Economic Zone Limited | `ADANIPORTS` |
| 9 | Adani Power Limited | `ADANIPOWER` |
| 10 | Aditya Birla Capital Limited | `ABCAPITAL` |
| 11 | Alkem Laboratories Limited | `ALKEM` |
| 12 | Amber Enterprises India Limited | `AMBER` |
| 13 | Ambuja Cements Limited | `AMBUJACEM` |
| 14 | Anand Rathi Wealth Limited | `ANANDRATHI` |
| 15 | Angel One Limited | `ANGELONE` |
| 16 | Apollo Hospitals Enterprise Limited | `APOLLOHOSP` |
| 17 | Ashok Leyland Limited | `ASHOKLEY` |
| 18 | Asian Paints Limited | `ASIANPAINT` |
| 19 | Astral Limited | `ASTRAL` |
| 20 | Ather Energy Limited | `ATHERENERG` |
| 21 | Aurobindo Pharma Limited | `AUROPHARMA` |
| 22 | Avenue Supermarts Limited | `DMART` |
| 23 | Axis Bank Limited | `AXISBANK` |
| 24 | BSE Limited | `BSE` |
| 25 | Bajaj Auto Limited | `BAJAJ-AUTO` |
| 26 | Bajaj Finance Limited | `BAJFINANCE` |
| 27 | Bajaj Finserv Limited | `BAJAJFINSV` |
| 28 | Bandhan Bank Limited | `BANDHANBNK` |
| 29 | Bank of Baroda | `BANKBARODA` |
| 30 | Bank of India | `BANKINDIA` |
| 31 | Bank of Maharashtra | `MAHABANK` |
| 32 | Bharat Dynamics Limited | `BDL` |
| 33 | Bharat Electronics Limited | `BEL` |
| 34 | Bharat Forge Limited | `BHARATFORG` |
| 35 | Bharat Heavy Electricals Limited | `BHEL` |
| 36 | Bharat Petroleum Corporation Limited | `BPCL` |
| 37 | Bharti Airtel Limited | `BHARTIARTL` |
| 38 | Biocon Limited | `BIOCON` |
| 39 | Blue Star Limited | `BLUESTARCO` |
| 40 | Bosch Limited | `BOSCHLTD` |
| 41 | Britannia Industries Limited | `BRITANNIA` |
| 42 | CG Power and Industrial Solutions Limited | `CGPOWER` |
| 43 | Canara Bank | `CANBK` |
| 44 | Central Depository Services (India) Limited | `CDSL` |
| 45 | Cholamandalam Investment and Finance Company Limited | `CHOLAFIN` |
| 46 | Cipla Limited | `CIPLA` |
| 47 | City Union Bank Limited | `CUB` |
| 48 | Coal India Limited | `COALINDIA` |
| 49 | Cochin Shipyard Limited | `COCHINSHIP` |
| 50 | Coforge Limited | `COFORGE` |
| 51 | Colgate Palmolive (India) Limited | `COLPAL` |
| 52 | Computer Age Management Services Limited | `CAMS` |
| 53 | Container Corporation of India Limited | `CONCOR` |
| 54 | Coromandel International Limited | `COROMANDEL` |
| 55 | Crompton Greaves Consumer Electricals Limited | `CROMPTON` |
| 56 | Cummins India Limited | `CUMMINSIND` |
| 57 | DLF Limited | `DLF` |
| 58 | Dabur India Limited | `DABUR` |
| 59 | Data Patterns (India) Limited | `DATAPATTNS` |
| 60 | Delhivery Limited | `DELHIVERY` |
| 61 | Divi's Laboratories Limited | `DIVISLAB` |
| 62 | Dixon Technologies (India) Limited | `DIXON` |
| 63 | Dr. Reddy's Laboratories Limited | `DRREDDY` |
| 64 | ETERNAL LIMITED | `ETERNAL` |
| 65 | Eicher Motors Limited | `EICHERMOT` |
| 66 | FORCE MOTORS LTD | `FORCEMOT` |
| 67 | FSN E-Commerce Ventures Limited | `NYKAA` |
| 68 | Fortis Healthcare Limited | `FORTIS` |
| 69 | GAIL (India) Limited | `GAIL` |
| 70 | GE Vernova T&D India Limited | `GVT&D` |
| 71 | GMR AIRPORTS LIMITED | `GMRAIRPORT` |
| 72 | Glenmark Pharmaceuticals Limited | `GLENMARK` |
| 73 | Godfrey Phillips India Limited | `GODFRYPHLP` |
| 74 | Godrej Consumer Products Limited | `GODREJCP` |
| 75 | Godrej Properties Limited | `GODREJPROP` |
| 76 | Grasim Industries Limited | `GRASIM` |
| 77 | HCL Technologies Limited | `HCLTECH` |
| 78 | HDFC Asset Management Company Limited | `HDFCAMC` |
| 79 | HDFC Bank Limited | `HDFCBANK` |
| 80 | HDFC Life Insurance Company Limited | `HDFCLIFE` |
| 81 | Havells India Limited | `HAVELLS` |
| 82 | Hero MotoCorp Limited | `HEROMOTOCO` |
| 83 | Hindalco Industries Limited | `HINDALCO` |
| 84 | Hindustan Aeronautics Limited | `HAL` |
| 85 | Hindustan Petroleum Corporation Limited | `HINDPETRO` |
| 86 | Hindustan Unilever Limited | `HINDUNILVR` |
| 87 | Hindustan Zinc Limited | `HINDZINC` |
| 88 | Hitachi Energy India Limited | `POWERINDIA` |
| 89 | Hyundai Motor India Limited | `HYUNDAI` |
| 90 | ICICI Bank Limited | `ICICIBANK` |
| 91 | ICICI Life Insurance Limited | `ICICILIFE` |
| 92 | ICICI Lombard General Insurance Company Limited | `ICICIGI` |
| 93 | IDFC First Bank Limited | `IDFCFIRSTB` |
| 94 | ITC Limited | `ITC` |
| 95 | Indian Bank | `INDIANB` |
| 96 | Indian Energy Exchange Limited | `IEX` |
| 97 | Indian Oil Corporation Limited | `IOC` |
| 98 | Indian Railway Finance Corporation Limited | `IRFC` |
| 99 | Indian Renewable Energy Development Agency Limited | `IREDA` |
| 100 | Indus Towers Limited | `INDUSTOWER` |
| 101 | IndusInd Bank Limited | `INDUSINDBK` |
| 102 | Info Edge (India) Limited | `NAUKRI` |
| 103 | Infosys Limited | `INFY` |
| 104 | Inox Wind Limited | `INOXWIND` |
| 105 | InterGlobe Aviation Limited | `INDIGO` |
| 106 | JINDAL STEEL LIMITED | `JINDALSTEL` |
| 107 | JSW Energy Limited | `JSWENERGY` |
| 108 | JSW Steel Limited | `JSWSTEEL` |
| 109 | Jio Financial Services Limited | `JIOFIN` |
| 110 | Jubilant Foodworks Limited | `JUBLFOOD` |
| 111 | KEI Industries Limited | `KEI` |
| 112 | KPIT Technologies Limited | `KPITTECH` |
| 113 | Kalyan Jewellers India Limited | `KALYANKJIL` |
| 114 | Karur Vysya Bank Limited | `KARURVYSYA` |
| 115 | Kaynes Technology India Limited | `KAYNES` |
| 116 | Kfin Technologies Limited | `KFINTECH` |
| 117 | Kotak Mahindra Bank Limited | `KOTAKBANK` |
| 118 | L&T Finance Limited | `LTF` |
| 119 | LIC Housing Finance Limited | `LICHSGFIN` |
| 120 | LTM Limited | `LTM` |
| 121 | Larsen & Toubro Limited | `LT` |
| 122 | Laurus Labs Limited | `LAURUSLABS` |
| 123 | Life Insurance Corporation Of India | `LICI` |
| 124 | Lodha Developers Limited | `LODHA` |
| 125 | Lupin Limited | `LUPIN` |
| 126 | Mahindra & Mahindra Limited | `M&M` |
| 127 | Manappuram Finance Limited | `MANAPPURAM` |
| 128 | Mankind Pharma Limited | `MANKIND` |
| 129 | Marico Limited | `MARICO` |
| 130 | Maruti Suzuki India Limited | `MARUTI` |
| 131 | Max Financial Services Limited | `MFSL` |
| 132 | Max Healthcare Institute Limited | `MAXHEALTH` |
| 133 | Mazagon Dock Shipbuilders Limited | `MAZDOCK` |
| 134 | Motilal Oswal Financial Services Limited | `MOTILALOFS` |
| 135 | MphasiS Limited | `MPHASIS` |
| 136 | Multi Commodity Exchange of India Limited | `MCX` |
| 137 | Muthoot Finance Limited | `MUTHOOTFIN` |
| 138 | NBCC (India) Limited | `NBCC` |
| 139 | NHPC Limited | `NHPC` |
| 140 | NMDC Limited | `NMDC` |
| 141 | NTPC Limited | `NTPC` |
| 142 | National Aluminium Company Limited | `NATIONALUM` |
| 143 | Navin Fluorine International Limited | `NAVINFLUOR` |
| 144 | Nestle India Limited | `NESTLEIND` |
| 145 | Nippon Life India Asset Management Limited | `NAM-INDIA` |
| 146 | Oberoi Realty Limited | `OBEROIRLTY` |
| 147 | Oil & Natural Gas Corporation Limited | `ONGC` |
| 148 | Oil India Limited | `OIL` |
| 149 | One 97 Communications Limited | `PAYTM` |
| 150 | Oracle Financial Services Software Limited | `OFSS` |
| 151 | PB Fintech Limited | `POLICYBZR` |
| 152 | PG Electroplast Limited | `PGEL` |
| 153 | PI Industries Limited | `PIIND` |
| 154 | PNB Housing Finance Limited | `PNBHOUSING` |
| 155 | Page Industries Limited | `PAGEIND` |
| 156 | Patanjali Foods Limited | `PATANJALI` |
| 157 | Persistent Systems Limited | `PERSISTENT` |
| 158 | Petronet LNG Limited | `PETRONET` |
| 159 | Pidilite Industries Limited | `PIDILITIND` |
| 160 | Polycab India Limited | `POLYCAB` |
| 161 | Power Finance Corporation Limited | `PFC` |
| 162 | Power Grid Corporation of India Limited | `POWERGRID` |
| 163 | Premier Energies Limited | `PREMIERENE` |
| 164 | Prestige Estates Projects Limited | `PRESTIGE` |
| 165 | Punjab National Bank | `PNB` |
| 166 | RBL Bank Limited | `RBLBANK` |
| 167 | REC Limited | `RECLTD` |
| 168 | Radico Khaitan Limited | `RADICO` |
| 169 | Rail Vikas Nigam Limited | `RVNL` |
| 170 | Reliance Industries Limited | `RELIANCE` |
| 171 | SAGILITY LIMITED | `SAGILITY` |
| 172 | SBI Cards and Payment Services Limited | `SBICARD` |
| 173 | SBI Life Insurance Company Limited | `SBILIFE` |
| 174 | SHREE CEMENT LIMITED | `SHREECEM` |
| 175 | SRF Limited | `SRF` |
| 176 | Samvardhana Motherson International Limited | `MOTHERSON` |
| 177 | Shriram Finance Limited | `SHRIRAMFIN` |
| 178 | Siemens Energy India Limited | `ENRIN` |
| 179 | Siemens Limited | `SIEMENS` |
| 180 | Solar Industries India Limited | `SOLARINDS` |
| 181 | Sona BLW Precision Forgings Limited | `SONACOMS` |
| 182 | State Bank of India | `SBIN` |
| 183 | Steel Authority of India Limited | `SAIL` |
| 184 | Sun Pharmaceutical Industries Limited | `SUNPHARMA` |
| 185 | Supreme Industries Limited | `SUPREMEIND` |
| 186 | Suzlon Energy Limited | `SUZLON` |
| 187 | Swiggy Limited | `SWIGGY` |
| 188 | Syrma SGS Technology Limited | `SYRMA` |
| 189 | TATA CONSUMER PRODUCTS LIMITED | `TATACONSUM` |
| 190 | TVS Motor Company Limited | `TVSMOTOR` |
| 191 | Tata Consultancy Services Limited | `TCS` |
| 192 | Tata Elxsi Limited | `TATAELXSI` |
| 193 | Tata Motors Passenger Vehicles Limited | `TMPV` |
| 194 | Tata Power Company Limited | `TATAPOWER` |
| 195 | Tata Steel Limited | `TATASTEEL` |
| 196 | Tech Mahindra Limited | `TECHM` |
| 197 | The Federal Bank Limited | `FEDERALBNK` |
| 198 | The Indian Hotels Company Limited | `INDHOTEL` |
| 199 | The Phoenix Mills Limited | `PHOENIXLTD` |
| 200 | Titan Company Limited | `TITAN` |
| 201 | Torrent Pharmaceuticals Limited | `TORNTPHARM` |
| 202 | Trent Limited | `TRENT` |
| 203 | Tube Investments of India Limited | `TIINDIA` |
| 204 | UNO Minda Limited | `UNOMINDA` |
| 205 | UPL Limited | `UPL` |
| 206 | Ujjivan Small Finance Bank Limited | `UJJIVANSFB` |
| 207 | UltraTech Cement Limited | `ULTRACEMCO` |
| 208 | Union Bank of India | `UNIONBANK` |
| 209 | United Spirits Limited | `UNITDSPR` |
| 210 | Varun Beverages Limited | `VBL` |
| 211 | Vedanta Limited | `VEDL` |
| 212 | Vishal Mega Mart Limited | `VMM` |
| 213 | Vodafone Idea Limited | `IDEA` |
| 214 | Voltas Limited | `VOLTAS` |
| 215 | Waaree Energies Limited | `WAAREEENER` |
| 216 | Wipro Limited | `WIPRO` |
| 217 | Yes Bank Limited | `YESBANK` |
| 218 | Zydus Lifesciences Limited | `ZYDUSLIFE` |
