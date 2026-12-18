
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go

# ==========================================
# GOLDEN v3.1 - CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="GOLDEN v3.1",
    page_icon="🥇",
    layout="wide"
)

# ==========================================
# DESIGN
# ==========================================

st.markdown("""
<style>
.stApp {
    background: #090b10;
    color: white;
}

h1, h2, h3 {
    color: #d6ad55 !important;
}

[data-testid="stMetric"] {
    background: #171b24;
    padding: 14px;
    border-radius: 12px;
    border: 1px solid #343434;
}

.stButton button {
    background: #a8323e;
    color: white;
    border-radius: 10px;
    border: none;
    font-weight: bold;
}

.stButton button:hover {
    background: #d6ad55;
    color: black;
}

</style>
""", unsafe_allow_html=True)

st.title("🥇 GOLDEN v3.1")
st.caption("SMART MONEY • STRUCTURE • PRECISION ENTRIES")

st.divider()

# ==========================================
# MARKET SYMBOLS
# ==========================================

MARKETS = {
    "GOLD": ["GC=F", "XAUUSD=X"],
    "NASDAQ": ["NQ=F", "^NDX"],
    "US30": ["YM=F", "^DJI"],
    "BITCOIN": ["BTC-USD"],
    "EURUSD": ["EURUSD=X"],
    "GBPUSD": ["GBPUSD=X"]
}

TIMEFRAMES = {
    "5m": "5m",
    "15m": "15m",
    "30m": "30m",
    "1h": "60m",
    "1d": "1d"
}

PERIODS = {
    "5m": "5d",
    "15m": "1mo",
    "30m": "1mo",
    "1h": "3mo",
    "1d": "1y"
}

# ==========================================
# MARKET DATA ENGINE
# ==========================================

@st.cache_data(ttl=60)
def get_data(symbols, period, interval):

    for symbol in symbols:

        try:

            df = yf.download(
                symbol,
                period=period,
                interval=interval,
                progress=False,
                auto_adjust=False,
                threads=False
            )

            if df is None or df.empty:
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            required = [
                "Open",
                "High",
                "Low",
                "Close"
            ]

            if not all(
                column in df.columns
                for column in required
            ):
                continue

            df = df.dropna(subset=required)

            if len(df) > 0:
                return df, symbol

        except Exception:
            continue

    return pd.DataFrame(), None


# ==========================================
# SWING HIGH AND LOW DETECTION
# ==========================================

def find_swings(df, left=3, right=3):

    highs = []
    lows = []

    for i in range(left, len(df) - right):

        high = float(df["High"].iloc[i])
        low = float(df["Low"].iloc[i])

        window_high = df["High"].iloc[
            i-left:i+right+1
        ].max()

        window_low = df["Low"].iloc[
            i-left:i+right+1
        ].min()

        if high == window_high:
            highs.append((i, high))

        if low == window_low:
            lows.append((i, low))

    return highs, lows


# ==========================================
# MARKET TREND
# ==========================================

def trend_direction(highs, lows):

    if len(highs) < 2 or len(lows) < 2:
        return "UNKNOWN"

    rising_highs = (
        highs[-1][1] > highs[-2][1]
    )

    falling_highs = (
        highs[-1][1] < highs[-2][1]
    )

    rising_lows = (
        lows[-1][1] > lows[-2][1]
    )

    falling_lows = (
        lows[-1][1] < lows[-2][1]
    )

    if rising_highs and rising_lows:
        return "UPTREND"

    if falling_highs and falling_lows:
        return "DOWNTREND"

    return "RANGE"


# ==========================================
# FAIR VALUE GAP DETECTION
# ==========================================

def find_fvg(df):

    gaps = []

    for i in range(2, len(df)):

        old_high = float(df["High"].iloc[i-2])
        old_low = float(df["Low"].iloc[i-2])

        current_high = float(df["High"].iloc[i])
        current_low = float(df["Low"].iloc[i])

        # Bullish FVG

        if current_low > old_high:

            gaps.append({
                "type": "BULLISH",
                "low": old_high,
                "high": current_low,
                "index": i
            })

        # Bearish FVG

        if current_high < old_low:

            gaps.append({
                "type": "BEARISH",
                "low": current_high,
                "high": old_low,
                "index": i
            })

    return gaps


# ==========================================
# SUPPORT AND RESISTANCE
# ==========================================

def get_zones(highs, lows):

    resistance = highs[-5:]
    support = lows[-5:]

    return support, resistance


# ==========================================
# GOLDEN MAIN ANALYSIS ENGINE
# ==========================================

def golden_analysis(df):

    result = {
        "signal": "NO TRADE",
        "reason": "Waiting for market confirmation.",
        "trend": "UNKNOWN",
        "entry": None,
        "sl": None,
        "tp": [],
        "support": [],
        "resistance": [],
        "demand": None,
        "supply": None,
        "fvgs": [],
        "bos": "NONE"
    }

    if len(df) < 60:

        result["reason"] = "Not enough candles."
        return result

    highs, lows = find_swings(df)

    if len(highs) < 2 or len(lows) < 2:

        result["reason"] = "Insufficient swing structure."
        return result

    trend = trend_direction(highs, lows)

    close = float(df["Close"].iloc[-1])
    previous_close = float(df["Close"].iloc[-2])

    high = float(df["High"].iloc[-1])
    low = float(df["Low"].iloc[-1])

    last_high = float(highs[-1][1])
    last_low = float(lows[-1][1])

    # ======================================
    # BREAK OF STRUCTURE
    # ======================================

    bullish_bos = (
        close > last_high
        and previous_close <= last_high
    )

    bearish_bos = (
        close < last_low
        and previous_close >= last_low
    )

    bos = "NONE"

    if bullish_bos:
        bos = "BULLISH BOS"

    elif bearish_bos:
        bos = "BEARISH BOS"

    # ======================================
    # FAIR VALUE GAPS
    # ======================================

    fvgs = find_fvg(df)

    recent_fvgs = [
        gap for gap in fvgs
        if gap["index"] >= len(df) - 15
    ]

    bullish_fvg = next(
        (
            gap for gap in reversed(recent_fvgs)
            if gap["type"] == "BULLISH"
        ),
        None
    )

    bearish_fvg = next(
        (
            gap for gap in reversed(recent_fvgs)
            if gap["type"] == "BEARISH"
        ),
        None
    )

    # ======================================
    # SUPPORT AND RESISTANCE
    # ======================================

    support, resistance = get_zones(highs, lows)

    demand_low = float(lows[-1][1])

    demand_high = float(
        df["High"].iloc[lows[-1][0]]
    )

    supply_low = float(
        df["Low"].iloc[highs[-1][0]]
    )

    supply_high = float(highs[-1][1])

    # ======================================
    # SIGNAL VARIABLES
    # ======================================

    signal = "NO TRADE"

    reason = (
        "Waiting for confirmed BOS and retest."
    )

    entry = close
    sl = None
    tp = []

    candle_range = max(high - low, 0.00000001)

    # ======================================
    # BUY SETUP
    # ======================================

    if trend == "UPTREND" and bullish_bos:

        broken_level = last_high

        pullback = (
            low <= broken_level
            and close >= broken_level
        )

        fvg_entry = (
            bullish_fvg is not None
            and low <= bullish_fvg["high"]
            and close >= bullish_fvg["low"]
        )

        if pullback or fvg_entry:

            signal = "BUY"

            reason = (
                "Bullish BOS with pullback/FVG confirmation."
            )

            entry = close

            sl = min(
                demand_low,
                low
            ) - 0.1 * candle_range

            risk = entry - sl

            if risk > 0:

                tp = [
                    entry + risk,
                    entry + 2 * risk,
                    entry + 3 * risk
                ]

            else:

                signal = "NO TRADE"
                reason = "Invalid risk calculation."

    # ======================================
    # SELL SETUP
    # ======================================

    elif trend == "DOWNTREND" and bearish_bos:

        broken_level = last_low

        pullback = (
            high >= broken_level
            and close <= broken_level
        )

        fvg_entry = (
            bearish_fvg is not None
            and high >= bearish_fvg["low"]
            and close <= bearish_fvg["high"]
        )

        if pullback or fvg_entry:

            signal = "SELL"

            reason = (
                "Bearish BOS with pullback/FVG confirmation."
            )

            entry = close

            sl = max(
                supply_high,
                high
            ) + 0.1 * candle_range

            risk = sl - entry

            if risk > 0:

                tp = [
                    entry - risk,
                    entry - 2 * risk,
                    entry - 3 * risk
                ]

            else:

                signal = "NO TRADE"
                reason = "Invalid risk calculation."

    # ======================================
    # RETURN RESULTS
    # ======================================

    result.update({

        "signal": signal,
        "reason": reason,
        "trend": trend,
        "entry": entry if signal != "NO TRADE" else None,
        "sl": sl if signal != "NO TRADE" else None,
        "tp": tp,
        "support": [
            float(x[1]) for x in support
        ],
        "resistance": [
            float(x[1]) for x in resistance
        ],
        "demand": [demand_low, demand_high],
        "supply": [supply_low, supply_high],
        "fvgs": fvgs[-5:],
        "bos": bos

    })

    return result


# ==========================================
# SIDEBAR CONTROLS
# ==========================================

st.sidebar.title("🥇 GOLDEN SETTINGS")

market = st.sidebar.selectbox(
    "Select market",
    list(MARKETS.keys())
)

timeframe = st.sidebar.selectbox(
    "Select timeframe",
    list(TIMEFRAMES.keys())
)

st.sidebar.divider()

st.sidebar.caption(
    "GOLDEN v3.1 | Market Analysis Engine"
)

# ==========================================
# MARKET SCANNER
# ==========================================

if st.button("SCAN MARKET", type="primary"):

    with st.spinner(
        "GOLDEN is analysing the market..."
    ):

        df, used_symbol = get_data(
            MARKETS[market],
            PERIODS[timeframe],
            TIMEFRAMES[timeframe]
        )

        if df.empty:

            st.error(
                "Market data unavailable. "
                "Yahoo Finance did not return usable data "
                "for the selected market and timeframe."
            )

            st.info(
                "Try another timeframe or scan again later."
            )

        else:

            result = golden_analysis(df)

            st.divider()

            st.subheader(
                f"📊 {market} MARKET ANALYSIS"
            )

            st.caption(
                f"Data symbol: {used_symbol} | "
                f"Timeframe: {timeframe}"
            )

            # MARKET METRICS

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "CURRENT PRICE",
                f"{float(df['Close'].iloc[-1]):.5f}"
            )

            col2.metric(
                "MARKET TREND",
                result["trend"]
            )

            col3.metric(
                "STRUCTURE",
                result["bos"]
            )

            st.divider()

            # SIGNAL DISPLAY

            signal = result["signal"]

            st.subheader("🎯 GOLDEN TRADE SIGNAL")

            if signal == "BUY":

                st.success("🟢 BUY SIGNAL")

            elif signal == "SELL":

                st.error("🔴 SELL SIGNAL")

            else:

                st.warning("🟡 NO TRADE")

            st.write(
                "**Analysis:**",
                result["reason"]
            )

            # ENTRY AND TARGETS

            if signal != "NO TRADE":

                st.divider()

                st.subheader("TRADE LEVELS")

                a, b = st.columns(2)

                a.metric(
                    "ENTRY",
                    f"{result['entry']:.5f}"
                )

                b.metric(
                    "STOP LOSS",
                    f"{result['sl']:.5f}"
                )

                tp1, tp2, tp3 = st.columns(3)

                tp1.metric(
                    "TAKE PROFIT 1",
                    f"{result['tp'][0]:.5f}"
                )

                tp2.metric(
                    "TAKE PROFIT 2",
                    f"{result['tp'][1]:.5f}"
                )

                tp3.metric(
                    "TAKE PROFIT 3",
                    f"{result['tp'][2]:.5f}"
                )

            # SUPPORT AND RESISTANCE

            st.divider()

            st.subheader(
                "SUPPORT AND RESISTANCE"
            )

            a, b = st.columns(2)

            a.write("**Support levels**")
            a.write(result["support"])

            b.write("**Resistance levels**")
            b.write(result["resistance"])

            # SUPPLY AND DEMAND

            st.divider()

            st.subheader(
                "SUPPLY AND DEMAND ZONES"
            )

            a, b = st.columns(2)

            a.write("**Demand zone**")
            a.write(result["demand"])

            b.write("**Supply zone**")
            b.write(result["supply"])

            # FVG

            st.divider()

            st.subheader(
                "FAIR VALUE GAPS"
            )

            if result["fvgs"]:

                st.dataframe(
                    pd.DataFrame(result["fvgs"]),
                    use_container_width=True
                )

            else:

                st.info("No recent FVG detected.")

            # CANDLESTICK CHART

            st.divider()

            st.subheader(
                "LIVE MARKET CHART DATA"
            )

            chart = go.Figure(
                data=[
                    go.Candlestick(
                        x=df.index,
                        open=df["Open"],
                        high=df["High"],
                        low=df["Low"],
                        close=df["Close"],
                        name=market
                    )
                ]
            )

            chart.update_layout(
                template="plotly_dark",
                height=550,
                xaxis_rangeslider_visible=False,
                paper_bgcolor="#090b10",
                plot_bgcolor="#090b10",
                font_color="white"
            )

            st.plotly_chart(
                chart,
                use_container_width=True
            )

# ==========================================
# SCREENSHOT ANALYSIS WORKSPACE
# ==========================================

st.divider()

st.subheader(
    "📸 Screenshot Analysis Workspace"
)

st.write(
    "Upload your TradingView or MT5 chart."
)

uploaded = st.file_uploader(
    "Upload chart screenshot",
    type=["png", "jpg", "jpeg"]
)

if uploaded:

    st.image(
        uploaded,
        caption="Uploaded Trading Chart",
        use_container_width=True
    )

    st.info(
        "Screenshot recognition is not yet connected. "
        "This version displays your uploaded chart only."
    )

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "GOLDEN v3.1 | SMART MONEY • STRUCTURE • PRECISION"
)

st.caption(
    "Educational analysis prototype. "
    "Signals are not guaranteed profitable. "
    "Verify prices and trade levels against your broker."
)
