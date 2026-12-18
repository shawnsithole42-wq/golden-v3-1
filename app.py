
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go

st.set_page_config(
    page_title="Golden v3.1",
    page_icon="🥇",
    layout="wide"
)

st.markdown("""
<style>
.stApp {background:#090b10;color:white}
h1,h2,h3 {color:#d6ad55}
[data-testid="stMetric"] {
background:#171b24;
padding:14px;
border-radius:12px;
}
</style>
""", unsafe_allow_html=True)

st.title("🥇 GOLDEN v3.1")
st.caption("SMART MONEY • STRUCTURE • PRECISION ENTRIES")

# MARKET DATA
MARKETS = {
    "GOLD": "XAUUSD=X",
    "NASDAQ": "^NDX",
    "US30": "^DJI",
    "BITCOIN": "BTC-USD",
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X"
}

def get_data(symbol, period, interval):
    df = yf.download(
        symbol,
        period=period,
        interval=interval,
        progress=False
    )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df.dropna()

# SWING DETECTION
def find_swings(df, left=3, right=3):
    highs = []
    lows = []

    for i in range(left, len(df)-right):
        high = df.High.iloc[i]
        low = df.Low.iloc[i]

        if high == df.High.iloc[i-left:i+right+1].max():
            highs.append((i, high))

        if low == df.Low.iloc[i-left:i+right+1].min():
            lows.append((i, low))

    return highs, lows

# TRENDLINE
def trend_direction(highs, lows):
    if len(highs) < 2 or len(lows) < 2:
        return "UNKNOWN"

    falling_highs = highs[-1][1] < highs[-2][1]
    rising_highs = highs[-1][1] > highs[-2][1]

    rising_lows = lows[-1][1] > lows[-2][1]
    falling_lows = lows[-1][1] < lows[-2][1]

    if rising_highs and rising_lows:
        return "UPTREND"

    if falling_highs and falling_lows:
        return "DOWNTREND"

    return "RANGE"

# FAIR VALUE GAP
def find_fvg(df):
    gaps = []

    for i in range(2, len(df)):
        old_high = df.High.iloc[i-2]
        old_low = df.Low.iloc[i-2]

        current_high = df.High.iloc[i]
        current_low = df.Low.iloc[i]

        if current_low > old_high:
            gaps.append({
                "type": "BULLISH",
                "low": old_high,
                "high": current_low,
                "index": i
            })

        if current_high < old_low:
            gaps.append({
                "type": "BEARISH",
                "low": current_high,
                "high": old_low,
                "index": i
            })

    return gaps

# SUPPORT AND RESISTANCE
def get_zones(highs, lows):
    resistance = highs[-5:]
    support = lows[-5:]

    return support, resistance

# MAIN STRATEGY
def golden_analysis(df):

    if len(df) < 60:
        return {"signal": "NO TRADE",
                "reason": "Not enough candles"}

    highs, lows = find_swings(df)

    if len(highs) < 2 or len(lows) < 2:
        return {"signal": "NO TRADE",
                "reason": "Insufficient swing structure"}

    trend = trend_direction(highs, lows)

    close = float(df.Close.iloc[-1])
    high = float(df.High.iloc[-1])
    low = float(df.Low.iloc[-1])

    last_high = float(highs[-1][1])
    last_low = float(lows[-1][1])

    # BOS must be a candle CLOSE beyond
    # a previously confirmed swing.
    previous_close = float(df.Close.iloc[-2])

    bullish_bos = close > last_high and previous_close <= last_high
    bearish_bos = close < last_low and previous_close >= last_low

    fvgs = find_fvg(df)

    # Check recent FVGs only
    recent_fvgs = [
        gap for gap in fvgs
        if gap["index"] >= len(df)-15
    ]

    bullish_fvg = next(
        (g for g in reversed(recent_fvgs)
         if g["type"] == "BULLISH"), None
    )

    bearish_fvg = next(
        (g for g in reversed(recent_fvgs)
         if g["type"] == "BEARISH"), None
    )

    support, resistance = get_zones(highs, lows)

    # Demand zone approximation
    demand_low = float(lows[-1][1])
    demand_high = float(df.High.iloc[lows[-1][0]])

    # Supply zone approximation
    supply_low = float(df.Low.iloc[highs[-1][0]])
    supply_high = float(highs[-1][1])

    signal = "NO TRADE"
    reason = "Waiting for confirmed BOS and valid retest."
    entry = close
    sl = None
    tp = []

    # Bullish BOS followed by pullback
    if trend == "UPTREND" and bullish_bos:

        broken_level = last_high

        pullback = low <= broken_level and close >= broken_level

        fvg_entry = (
            bullish_fvg is not None
            and low <= bullish_fvg["high"]
            and close >= bullish_fvg["low"]
        )

        if pullback or fvg_entry:
            signal = "BUY"
            reason = "Bullish BOS followed by pullback/FVG retest."
            entry = close
            sl = min(demand_low, low) - 0.1 * (high-low)
            risk = entry - sl

            if risk > 0:
                tp = [
                    entry + risk,
                    entry + 2*risk,
                    entry + 3*risk
                ]
            else:
                signal = "NO TRADE"

    # Bearish BOS followed by pullback
    elif trend == "DOWNTREND" and bearish_bos:

        broken_level = last_low

        pullback = high >= broken_level and close <= broken_level

        fvg_entry = (
            bearish_fvg is not None
            and high >= bearish_fvg["low"]
            and close <= bearish_fvg["high"]
        )

        if pullback or fvg_entry:
            signal = "SELL"
            reason = "Bearish BOS followed by pullback/FVG retest."
            entry = close
            sl = max(supply_high, high) + 0.1 * (high-low)
            risk = sl - entry

            if risk > 0:
                tp = [
                    entry - risk,
                    entry - 2*risk,
                    entry - 3*risk
                ]
            else:
                signal = "NO TRADE"

    return {
        "signal": signal,
        "reason": reason,
        "trend": trend,
        "entry": entry,
        "sl": sl,
        "tp": tp,
        "support": [float(x[1]) for x in support],
        "resistance": [float(x[1]) for x in resistance],
        "demand": [demand_low, demand_high],
        "supply": [supply_low, supply_high],
        "fvgs": fvgs[-5:]
    }


# DASHBOARD
market = st.sidebar.selectbox(
    "Select market", list(MARKETS.keys())
)

timeframe = st.sidebar.selectbox(
    "Timeframe", ["5m", "15m", "30m", "1h", "1d"]
)

period = "5d" if timeframe in ["5m", "15m"] else "1mo"

if timeframe == "1d":
    period = "1y"

if st.button("SCAN MARKET", type="primary"):

    with st.spinner("Golden is analysing the market..."):

        df = get_data(
            MARKETS[market], period, timeframe
        )

        if df.empty:
            st.error("Market data unavailable. Try again.")
        else:
            result = golden_analysis(df)

            st.subheader(market)

            st.metric("Market trend", result["trend"])

            signal = result["signal"]

            if signal == "BUY":
                st.success("🟢 BUY SIGNAL")

            elif signal == "SELL":
                st.error("🔴 SELL SIGNAL")

            else:
                st.warning("🟡 NO TRADE")

            st.write("**Analysis:**", result["reason"])

            if signal != "NO TRADE":

                a, b = st.columns(2)
                a.metric("ENTRY", round(result["entry"], 5))
                b.metric("STOP LOSS", round(result["sl"], 5))

                for i, target in enumerate(result["tp"]):
                    st.metric(f"TAKE PROFIT {i+1}", round(target, 5))

            st.subheader("Support and resistance")
            st.write("Support:", result["support"])
            st.write("Resistance:", result["resistance"])

            st.subheader("Supply and demand")
            st.write("Demand:", result["demand"])
            st.write("Supply:", result["supply"])

            st.subheader("Recent FVG zones")
            st.write(result["fvgs"])

            chart = go.Figure(
                data=[go.Candlestick(
                    x=df.index,
                    open=df.Open,
                    high=df.High,
                    low=df.Low,
                    close=df.Close
                )]
            )

            chart.update_layout(
                template="plotly_dark",
                height=500,
                xaxis_rangeslider_visible=False
            )

            st.plotly_chart(
                chart, use_container_width=True
            )

st.divider()

st.subheader("Screenshot analysis workspace")

uploaded = st.file_uploader(
    "Upload TradingView or MT5 chart",
    type=["png", "jpg", "jpeg"]
)

if uploaded:
    st.image(uploaded, use_container_width=True)
    st.info(
        "Screenshot recognition will be added in a later version. "
        "This upload currently displays your chart for reference."
    )

st.caption(
    "Golden v3.1 | Signals only | Educational prototype. "
    "Signals are not guaranteed profitable. Verify all levels "
    "against your broker before trading."
)
