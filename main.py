import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt

# CONFIG
ticker = "AAPL"
start = "2020-01-01"
end = "2024-01-01"
initial_cash = 10_000

# STEP 1: DOWNLOAD STOCK DATA
data = yf.download(ticker, start=start, end=end)

# yfinance returns MultiIndex columns; flatten to Close, High, Low, ...
if isinstance(data.columns, pd.MultiIndex):
    data.columns = data.columns.get_level_values(0)

# STEP 2: SAVE DATA
data.to_csv("data/aapl.csv")

# STEP 3: MOVING AVERAGES
data["MA_10"] = data["Close"].rolling(window=10).mean()
data["MA_50"] = data["Close"].rolling(window=50).mean()

# STEP 4: SIGNALS
data["Signal"] = 0
data.loc[data["MA_10"] > data["MA_50"], "Signal"] = 1
data.loc[data["MA_10"] < data["MA_50"], "Signal"] = -1

# STEP 5: BACKTEST (all-in / all-out)
cash = initial_cash
shares = 0.0
portfolio_values = []

for i in range(len(data)):
    signal = data["Signal"].iloc[i]
    price = data["Close"].iloc[i]

    if signal == 1 and cash > 0:
        shares = cash / price
        cash = 0
    elif signal == -1 and shares > 0:
        cash = shares * price
        shares = 0

    portfolio_values.append(cash + shares * price)

data["Portfolio_Value"] = portfolio_values

# STEP 6: RESULTS
final_value = data["Portfolio_Value"].iloc[-1]
total_return = ((final_value - initial_cash) / initial_cash) * 100

print(f"Final Portfolio Value: ${final_value:.2f}")
print(f"Total Return: {total_return:.2f}%")

# STEP 7: PLOTS
plt.figure(figsize=(14, 7))
plt.plot(data.index, data["Close"], label="AAPL Close")
plt.plot(data.index, data["MA_10"], label="10-Day MA")
plt.plot(data.index, data["MA_50"], label="50-Day MA")
plt.title("AAPL Moving Average Strategy")
plt.xlabel("Date")
plt.ylabel("Price")
plt.legend()
plt.show()

plt.figure(figsize=(14, 7))
plt.plot(data.index, data["Portfolio_Value"], label="Portfolio Value")
plt.title("Portfolio Performance")
plt.xlabel("Date")
plt.ylabel("Portfolio Value")
plt.legend()
plt.show()
