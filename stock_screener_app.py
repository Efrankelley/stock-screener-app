import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objs as go

st.set_page_config(page_title="Deep Stock Screener", layout="wide")

st.title("📈 Deep-Level Stock Screener with Interactive Charts")
st.markdown("""
This screener ranks stocks based on:
- **6-Month Momentum**
- **Free Cash Flow Yield**
- **EPS Revisions**
- **Accruals (Earnings Quality)**
Select a stock to view interactive **price charts** below.
""")

# 📥 Input tickers
tickers_input = st.text_area(
    "Enter Tickers (comma separated)", 
    value="AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA,JPM,UNH,HD"
)
tickers = [x.strip().upper() for x in tickers_input.split(",") if x.strip()]

def calculate_signals(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="6mo")
        if len(hist) < 120:
            return None

        momentum = (hist['Close'][-1] - hist['Close'][0]) / hist['Close'][0]

        info = stock.info
        fcf = info.get("freeCashflow", np.nan)
        market_cap = info.get("marketCap", np.nan)
        fcf_yield = fcf / market_cap if fcf and market_cap else np.nan

        net_income = info.get("netIncome", np.nan)
        cfo = info.get("operatingCashflow", np.nan)
        total_assets = info.get("totalAssets", np.nan)
        accruals = (net_income - cfo) / total_assets if net_income and cfo and total_assets else np.nan

        eps_ttm = info.get("trailingEps", np.nan)
        eps_fwd = info.get("forwardEps", np.nan)
        eps_revision = (eps_fwd - eps_ttm) / abs(eps_ttm) if eps_ttm and eps_fwd else np.nan

        return {
            "Ticker": ticker,
            "Momentum_6mo": momentum,
            "FCF_Yield": fcf_yield,
            "Accruals": accruals,
            "EPS_Revision": eps_revision
        }
    except:
        return None

# 🚀 Run Screener
if st.button("Run Screener"):
    with st.spinner("Analyzing stocks..."):
        results = [calculate_signals(tk) for tk in tickers]
        df = pd.DataFrame([res for res in results if res])

        if not df.empty:
            for col in ['Momentum_6mo', 'FCF_Yield', 'EPS_Revision']:
                df[f'{col}_z'] = (df[col] - df[col].mean()) / df[col].std()
            df['Accruals_z'] = -(df['Accruals'] - df['Accruals'].mean()) / df['Accruals'].std()

            df['Score'] = df[['Momentum_6mo_z', 'FCF_Yield_z', 'EPS_Revision_z', 'Accruals_z']].mean(axis=1)
            df = df.sort_values('Score', ascending=False).reset_index(drop=True)

            st.success("Screener results:")
            st.dataframe(df[['Ticker', 'Score', 'Momentum_6mo', 'FCF_Yield', 'EPS_Revision', 'Accruals']])

            # 🎯 Let user choose a stock to view chart
            selected = st.selectbox("Select a stock to view price chart", df['Ticker'])

            show_candle = st.toggle("Show candlestick chart instead of line chart", value=False)

            if selected:
                chart_data = yf.Ticker(selected).history(period="6mo")

                if show_candle:
                    fig = go.Figure(data=[
                        go.Candlestick(
                            x=chart_data.index,
                            open=chart_data['Open'],
                            high=chart_data['High'],
                            low=chart_data['Low'],
                            close=chart_data['Close'],
                            name="Candlestick"
                        )
                    ])
                    fig.update_layout(title=f"{selected} - 6 Month Candlestick Chart", xaxis_title="Date", yaxis_title="Price")
                else:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=chart_data.index,
                        y=chart_data['Close'],
                        mode='lines',
                        name='Close Price'
                    ))
                    fig.update_layout(title=f"{selected} - 6 Month Line Chart", xaxis_title="Date", yaxis_title="Price")

                st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No valid data returned. Try different tickers.")
