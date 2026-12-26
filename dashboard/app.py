from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats

# ============================================================
# ZIPPTO NIGHT OWL | Power BI-style Streamlit Dashboard
# Map-free, schema-tolerant, no hard-coded database connection.
# ============================================================

st.set_page_config(
    page_title="Zippto | Night Owl BI",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parents[1]
DATA_DIRS = [ROOT / "Dataset", ROOT / "dataset", ROOT / "data", ROOT / "data" / "raw", ROOT]
LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")
NIGHT_START, NIGHT_END = 0, 4

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family: Inter, sans-serif;}
.stApp {background:#f4f7fb;}
.block-container {max-width:1500px;padding-top:1.25rem;padding-bottom:2.5rem;}
[data-testid="stSidebar"] {background:#101c36;}
[data-testid="stSidebar"] * {color:#f4f7ff !important;}
[data-testid="stMetric"] {background:#fff;border:1px solid #e4eaf3;border-radius:13px;padding:15px 17px;box-shadow:0 2px 8px rgba(20,40,80,.04);}
[data-testid="stMetricLabel"] {color:#65748b;font-weight:600;}
[data-testid="stMetricValue"] {color:#14213d;font-weight:800;}
div[data-testid="stTabs"] button {font-weight:650;}
h1,h2,h3 {color:#14213d;letter-spacing:-.4px;}
.section-note {color:#68778d;font-size:13px;}
.kicker {color:#3567d6;font-size:12px;font-weight:800;letter-spacing:1.4px;text-transform:uppercase;}
.hero {background:linear-gradient(115deg,#10244a,#214d91);padding:24px 28px;border-radius:18px;color:white;margin-bottom:18px;}
.hero h1 {color:white;margin:0;font-size:31px;}
.hero p {color:#d8e5ff;margin:7px 0 0 0;}
</style>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def clean_name(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())

def find_col(frame, aliases=(), required=False, label="column", date_like=False):
    """Find aliases, then infer a timestamp from values if requested."""
    if frame is None or len(frame.columns) == 0:
        if required:
            raise ValueError(f"{label} not found: source file has no columns.")
        return None

    cols = list(frame.columns)
    lookup = {clean_name(c): c for c in cols}
    for alias in aliases:
        key = clean_name(alias)
        if key in lookup:
            return lookup[key]

    # Token-based alias match, but only for reasonably distinctive aliases.
    for alias in aliases:
        key = clean_name(alias)
        if len(key) >= 7:
            for normalized, original in lookup.items():
                if key in normalized or normalized in key:
                    return original

    # Robust date inference: test ALL non-numeric columns, not just known names.
    # This catches unusual fields such as order_placed_ist, created_utc, placed_ts.
    if date_like:
        candidates = []
        for col in cols:
            series = frame[col]
            if pd.api.types.is_numeric_dtype(series):
                continue
            name = clean_name(col)
            name_score = 1 if any(t in name for t in
                ("date", "time", "timestamp", "datetime", "created", "placed", "ordered", "purchase", "ts")) else 0
            sample = series.dropna().astype(str).head(500)
            if len(sample) < 3:
                continue
            try:
                parsed = pd.to_datetime(sample, errors="coerce", format="mixed", utc=True)
                parse_score = float(parsed.notna().mean())
            except Exception:
                parse_score = 0.0
            # Prefer date-named columns, but allow a strongly parseable text column.
            if parse_score >= 0.75:
                candidates.append((name_score, parse_score, col))
        if candidates:
            candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
            return candidates[0][2]

    if required:
        raise ValueError(
            f"Could not identify {label}. Available columns: {', '.join(map(str, cols))}. "
            "Check the CSV header row and confirm that the source file is the orders dataset."
        )
    return None

def locate_file(preferred_names=(), tokens=()):
    files = []
    for folder in DATA_DIRS:
        if folder.exists():
            try:
                files.extend(folder.rglob("*"))
            except Exception:
                pass
    files = [p for p in files if p.is_file()]
    for name in preferred_names:
        for p in files:
            if p.name.lower() == name.lower():
                return p
    for p in files:
        if p.suffix.lower() in (".csv", ".json") and any(clean_name(t) in clean_name(p.stem) for t in tokens):
            return p
    return None

@st.cache_data(show_spinner=False)
def load_csv(path):
    """
    Read Zippto CSVs with explicit delimiter detection.
    The provided orders file has a semicolon-delimited header such as:
    order_id;"customer_id";"store_id";...;"created_at";...
    pandas' automatic Sniffer can mis-detect this format, so inspect the
    first non-empty line and select the delimiter with the highest count.
    """
    encodings = ("utf-8-sig", "utf-8", "latin1")
    last_error = None

    for encoding in encodings:
        try:
            with open(path, "r", encoding=encoding, newline="") as handle:
                first_line = ""
                for line in handle:
                    if line.strip():
                        first_line = line
                        break

            if not first_line:
                return pd.DataFrame()

            # Count separators outside quoted text.
            counts = {",": 0, ";": 0, "\\t": 0, "|": 0}
            quote = None
            i = 0
            while i < len(first_line):
                ch = first_line[i]
                if ch == '"' and quote is None:
                    quote = '"'
                elif ch == '"' and quote == '"':
                    # CSV escaped quote ("") stays inside quoted field.
                    if i + 1 < len(first_line) and first_line[i + 1] == '"':
                        i += 1
                    else:
                        quote = None
                elif quote is None and ch in counts:
                    counts[ch] += 1
                i += 1

            delimiter = max(counts, key=counts.get)
            if counts[delimiter] == 0:
                delimiter = ","

            frame = pd.read_csv(
                path,
                sep=delimiter,
                engine="python",
                encoding=encoding,
                quotechar='"',
                on_bad_lines="warn",
            )

            # Normalize column names (BOM, spaces and wrapping quotes).
            frame.columns = [
                str(col).replace("\\ufeff", "").strip().strip('"').strip("'")
                for col in frame.columns
            ]

            # Defensive repair: if delimiter detection still produced one
            # wide header field, retry explicitly with semicolon.
            if len(frame.columns) == 1 and ";" in str(frame.columns[0]):
                frame = pd.read_csv(
                    path, sep=";", engine="python",
                    encoding=encoding, quotechar='"', on_bad_lines="warn"
                )
                frame.columns = [
                    str(col).replace("\\ufeff", "").strip().strip('"').strip("'")
                    for col in frame.columns
                ]
            return frame

        except Exception as exc:
            last_error = exc

    raise ValueError(f"Could not parse CSV file {path}: {last_error}")

def parse_ist(series):
    """Offset/Z timestamps are converted to IST; naive timestamps are assumed IST."""
    parsed = []
    for value in series:
        if pd.isna(value) or str(value).strip() == "":
            parsed.append(pd.NaT)
            continue
        try:
            ts = pd.Timestamp(str(value).strip())
            if ts.tzinfo is None:
                ts = ts.tz_localize("Asia/Kolkata", ambiguous="NaT", nonexistent="shift_forward")
            else:
                ts = ts.tz_convert("Asia/Kolkata")
            parsed.append(ts)
        except Exception:
            parsed.append(pd.NaT)
    return pd.Series(pd.to_datetime(parsed, errors="coerce", utc=True), index=series.index).dt.tz_convert("Asia/Kolkata")

def money(x):
    return f"₹{x:,.2f}" if pd.notna(x) else "—"

def pct(x):
    return f"{x:.2f}%" if pd.notna(x) else "—"

def standardize_city(series):
    mapping = {
        "blr":"Bengaluru", "bangalore":"Bengaluru", "bengaluru":"Bengaluru",
        "gurgaon":"Gurugram", "gurugram":"Gurugram",
        "bombay":"Mumbai", "mumbai":"Mumbai",
        "hydrabad":"Hyderabad", "hyderabad":"Hyderabad",
    }
    s = series.astype("string").str.strip()
    return s.str.lower().map(mapping).fillna(s.str.title()).fillna("Unknown")

def get_num(frame, col):
    if col is None or col not in frame.columns:
        return pd.Series(0.0, index=frame.index)
    return pd.to_numeric(frame[col], errors="coerce").fillna(0.0)

def parse_cost_json(path):
    if path is None:
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}

def find_cost_value(obj, patterns):
    """Find a scalar in nested JSON using normalized key matches."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            nk = clean_name(k)
            if any(p in nk for p in patterns) and isinstance(v, (int, float)):
                return float(v)
            found = find_cost_value(v, patterns)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = find_cost_value(v, patterns)
            if found is not None:
                return found
    return None

# ---------- Load files ----------
orders_path = locate_file(("orders.csv", "all data.csv"), ("orders", "all data"))
if orders_path is None:
    st.markdown('<div class="hero"><div class="kicker">Business intelligence</div><h1>🌙 Zippto Night Owl</h1><p>Late-night delivery profitability and customer behaviour</p></div>', unsafe_allow_html=True)
    st.error("Orders data not found. Add `orders.csv` or `all data.csv` to the repository's `Dataset/` folder.")
    st.code("Zippto-Night-Owl-Analysis/\n├── dashboard/app.py\n├── requirements.txt\n└── Dataset/\n    ├── orders.csv (or all data.csv)\n    ├── customers.csv\n    ├── stores.csv\n    ├── riders.csv\n    ├── experiment_assignment.csv\n    ├── cost_rider_by_hour.csv\n    └── cost_sheet.json")
    st.stop()

try:
    raw = load_csv(str(orders_path))
except Exception as exc:
    st.error(f"Could not read orders file: {exc}")
    st.stop()

if raw.empty:
    st.error("Orders file is empty.")
    st.stop()

# ---------- Detect source columns ----------
try:
    order_col = find_col(raw, ["order_id","orderid","order_number","id"], label="order ID")
    customer_col = find_col(raw, ["customer_id","customerid","user_id","userid","customer"], label="customer ID")
    city_col = find_col(raw, ["city","city_name","delivery_city"], label="city")
    date_col = find_col(
        raw,
        ["created_at","order_time","order_timestamp","ordered_at","timestamp","order_date",
         "order_datetime","order_date_time","created_on","order_created_at","datetime","date",
         "order_placed_at","order_placed_ist","placed_at","placed_time","placed_ts","created_time",
         "created_at_ist","created_at_utc","order_ts","order_ts_utc","purchase_datetime",
         "order_placed_at_utc","placed_at_utc","created_utc","order_created_utc","event_time",
         "order_time_ist","order_time_utc","timestamp_ist","timestamp_utc"],
        required=True, label="order timestamp", date_like=True
    )
    status_col = find_col(raw, ["status","order_status","delivery_status"], label="order status")
    gmv_col = find_col(raw, ["gmv","order_value","gross_merchandise_value","subtotal","order_amount","amount"], required=True, label="GMV")
    discount_col = find_col(raw, ["discount_amount","discount","promo_discount","coupon_discount","discount_value"])
    refund_col = find_col(raw, ["refund_amount","refunded_amount","refund_gmv","refund","refund_value"])
    promised_col = find_col(raw, ["promised_minutes","promised_delivery_minutes","sla_minutes","promised_time_minutes"])
    actual_min_col = find_col(raw, ["delivered_minutes","delivery_minutes","actual_delivery_minutes","actual_minutes","delivery_duration_minutes"])
    delivered_at_col = find_col(raw, ["delivered_at","delivery_timestamp","actual_delivery_time"])
    test_col = find_col(raw, ["is_test","test_order","is_dummy","test"])
except ValueError as exc:
    st.error(str(exc))
    st.write("Detected CSV columns:", list(raw.columns))
    st.info("If the timestamp is stored as a numeric Unix epoch, convert it to a date column or share the CSV header so the correct unit (seconds/milliseconds) can be applied.")
    st.stop()

# ---------- Data cleaning ----------
df = raw.copy()
raw_rows = len(df)
if order_col:
    duplicate_rows = int(df.duplicated(subset=[order_col], keep="first").sum())
    df = df.drop_duplicates(subset=[order_col], keep="first").copy()
else:
    duplicate_rows = int(df.duplicated(keep="first").sum())
    df = df.drop_duplicates(keep="first").copy()

df["_placed_ist"] = parse_ist(df[date_col])
invalid_timestamps = int(df["_placed_ist"].isna().sum())
df = df.dropna(subset=["_placed_ist"]).copy()
df["_hour"] = df["_placed_ist"].dt.hour
df["_period"] = np.where(df["_hour"].between(0, 3), "Night", "Day")
df["_week"] = df["_placed_ist"].dt.strftime("%G-W%V")
df["_week_start"] = df["_placed_ist"].dt.strftime("%Y-%m-%d")
df["_since_launch"] = df["_placed_ist"] >= LAUNCH_DATE

df["_gmv"] = get_num(df, gmv_col)
df["_discount"] = get_num(df, discount_col)
df["_refund"] = get_num(df, refund_col)
negative_gmv_rows = int((df["_gmv"] < 0).sum())
# Refunds may be stored as negative GMV rows. Keep them out of order count and add to refund amount.
df.loc[df["_gmv"] < 0, "_refund"] += df.loc[df["_gmv"] < 0, "_gmv"].abs()

if city_col:
    df["_city"] = standardize_city(df[city_col])
else:
    df["_city"] = "Unknown"

if test_col:
    test_mask = df[test_col].astype("string").str.strip().str.lower().isin(["1","true","yes","y","test"])
else:
    test_mask = pd.Series(False, index=df.index)

if status_col:
    delivered_mask = df[status_col].astype("string").str.lower().str.contains("deliver", na=False)
elif delivered_at_col:
    delivered_mask = df[delivered_at_col].notna()
else:
    delivered_mask = pd.Series(True, index=df.index)
    st.warning("No delivery-status field was detected. All non-test, non-negative-GMV rows are being treated as delivered. Confirm this before using the dashboard for final answers.")

base = df.loc[delivered_mask & ~test_mask & (df["_gmv"] >= 0)].copy()
base["_net_gmv"] = base["_gmv"] - base["_refund"]
base["_net_revenue"] = base["_gmv"] - base["_discount"] - base["_refund"]

if promised_col and actual_min_col:
    promised = pd.to_numeric(base[promised_col], errors="coerce")
    actual = pd.to_numeric(base[actual_min_col], errors="coerce")
    base["_on_time"] = actual.le(promised).where(promised.notna() & actual.notna())
elif promised_col and delivered_at_col:
    delivered_ist = parse_ist(base[delivered_at_col])
    actual = (delivered_ist - base["_placed_ist"]).dt.total_seconds() / 60
    promised = pd.to_numeric(base[promised_col], errors="coerce")
    base["_on_time"] = actual.le(promised).where(promised.notna() & actual.notna())
else:
    base["_on_time"] = np.nan

since = base.loc[base["_since_launch"]].copy()

# ---------- Optional cost / experiment files ----------
exp_path = locate_file(("experiment_assignment.csv",), ("experimentassignment", "assignment"))
rider_path = locate_file(("cost_rider_by_hour.csv",), ("costriderbyhour", "ridercost", "costbyhour"))
cost_path = locate_file(("cost_sheet.json",), ("costsheet",))
experiment = load_csv(str(exp_path)) if exp_path else None
rider_cost = load_csv(str(rider_path)) if rider_path else None
cost_json = parse_cost_json(cost_path)

# ---------- Hero ----------
st.markdown("""
<div class="hero">
  <div class="kicker">Business intelligence • 16-week dataset</div>
  <h1>🌙 Zippto Night Owl Analytics</h1>
  <p>Power BI-inspired executive dashboard | Night window: 00:00–04:00 IST | Launch: 28 Sep 2026</p>
</div>
""", unsafe_allow_html=True)

# ---------- Sidebar filters ----------
st.sidebar.markdown("## 🎛️ Report filters")
cities = sorted(since["_city"].dropna().unique().tolist())
weeks = sorted(since["_week"].dropna().unique().tolist())
city_filter = st.sidebar.multiselect("City", cities, default=cities)
period_filter = st.sidebar.multiselect("Order period", ["Night","Day"], default=["Night","Day"])
week_filter = st.sidebar.multiselect("Week", weeks, default=weeks)
st.sidebar.caption(f"Source: {orders_path.name}")
st.sidebar.markdown("---")
st.sidebar.caption("Filters apply to the post-launch delivered-order view.")

filtered = since[
    since["_city"].isin(city_filter)
    & since["_period"].isin(period_filter)
    & since["_week"].isin(week_filter)
].copy()

# ---------- Executive KPIs ----------
st.markdown('<div class="kicker">Executive summary</div>', unsafe_allow_html=True)
night_all = since[since["_period"] == "Night"]
day_all = since[since["_period"] == "Day"]
night_share = len(night_all) / len(since) * 100 if len(since) else np.nan
k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Delivered orders", f"{len(filtered):,}", help="Filtered post-launch delivered orders")
k2.metric("Gross GMV", money(filtered["_gmv"].sum()))
k3.metric("Net GMV", money(filtered["_net_gmv"].sum()))
k4.metric("AOV", money(filtered["_gmv"].mean()) if len(filtered) else "—")
k5.metric("Night order share", pct(night_share))
st.caption(f"Raw rows: {raw_rows:,} | Duplicate order rows removed: {duplicate_rows:,} | Clean delivered orders all dates: {len(base):,} | Since launch: {len(since):,}")

# ---------- Tabs ----------
tabs = st.tabs([
    "📊 Overview", "🏙️ City performance", "💰 Unit economics",
    "👥 Customer behaviour", "🧪 Experiment", "🧹 Data quality",
    "📝 CFO & AI", "🔎 Data explorer"
])

# 1 Overview
with tabs[0]:
    st.subheader("Night vs Day — operating performance")
    if filtered.empty:
        st.info("No data matches the selected filters. Widen the sidebar filters.")
    else:
        summary = filtered.groupby("_period", as_index=False).agg(
            orders=("_gmv","size"), gmv=("_gmv","sum"), net_gmv=("_net_gmv","sum"),
            aov=("_gmv","mean"), on_time=("_on_time","mean"), refunds=("_refund","sum")
        )
        summary["on_time_pct"] = summary["on_time"] * 100
        summary["refund_rate_pct"] = np.where(summary["gmv"] != 0, summary["refunds"] / summary["gmv"] * 100, np.nan)
        left,right = st.columns([1.2,1])
        with left:
            st.plotly_chart(px.bar(summary, x="_period", y="orders", color="_period", text_auto=",", title="Delivered orders", template="plotly_white", color_discrete_map={"Night":"#e7a23b","Day":"#3768c9"}), use_container_width=True)
        with right:
            st.plotly_chart(px.bar(summary, x="_period", y="aov", color="_period", text_auto=".2f", title="Average order value (₹)", template="plotly_white", color_discrete_map={"Night":"#e7a23b","Day":"#3768c9"}), use_container_width=True)
        weekly = filtered.groupby(["_week","_period"], as_index=False).size().rename(columns={"size":"orders"})
        st.plotly_chart(px.line(weekly, x="_week", y="orders", color="_period", markers=True, title="Weekly demand trend", template="plotly_white", color_discrete_map={"Night":"#e7a23b","Day":"#3768c9"}), use_container_width=True)
        st.dataframe(summary.drop(columns=["on_time"]).round(2), use_container_width=True, hide_index=True)

# 2 City performance
with tabs[1]:
    st.subheader("City performance scorecard")
    city = filtered.groupby("_city", as_index=False).agg(
        delivered_orders=("_gmv","size"), gmv=("_gmv","sum"),
        net_gmv=("_net_gmv","sum"), aov=("_gmv","mean")
    ).sort_values("net_gmv", ascending=False)
    if city.empty:
        st.info("No city data available for the current filters.")
    else:
        l,r = st.columns(2)
        l.plotly_chart(px.bar(city, x="_city", y="net_gmv", text_auto=".2s", title="Net GMV by city (₹)", template="plotly_white", color="net_gmv", color_continuous_scale="Blues"), use_container_width=True)
        r.plotly_chart(px.bar(city, x="_city", y="delivered_orders", text_auto=",", title="Delivered orders by city", template="plotly_white", color="delivered_orders", color_continuous_scale="Teal"), use_container_width=True)
        st.dataframe(city.round(2), use_container_width=True, hide_index=True)
    st.markdown("**Night-only city view**")
    ncity = filtered[filtered["_period"]=="Night"].groupby("_city", as_index=False).agg(night_orders=("_gmv","size"), night_gmv=("_gmv","sum"), night_aov=("_gmv","mean"))
    if not ncity.empty:
        st.plotly_chart(px.bar(ncity, x="_city", y="night_orders", title="Night orders by city", template="plotly_white", color="night_orders", color_continuous_scale="Oranges"), use_container_width=True)
        st.dataframe(ncity.round(2), use_container_width=True, hide_index=True)

# 3 Unit economics
with tabs[2]:
    st.subheader("Unit economics and contribution margin")
    st.caption("Contribution = GMV − discounts − refunds − rider cost − packaging cost − allocated night-store cost.")
    rider_hour_col = find_col(rider_cost, ["hour","order_hour","hour_of_day"], label="rider hour") if rider_cost is not None else None
    rider_amt_col = find_col(rider_cost, ["rider_cost","cost_per_order","cost","cost_inr","amount"], label="rider cost") if rider_cost is not None else None
    packaging_cost = find_cost_value(cost_json, ["packagingcost","packagingperorder","packaging"])
    store_night_cost = find_cost_value(cost_json, ["nightstorecost","store_night_cost","nightfixedcost","storecostpernight"])
    if rider_cost is not None and rider_hour_col and rider_amt_col:
        rc = rider_cost[[rider_hour_col,rider_amt_col]].copy()
        rc["_hour"] = pd.to_numeric(rc[rider_hour_col], errors="coerce")
        rc["_rider_cost"] = pd.to_numeric(rc[rider_amt_col], errors="coerce")
        rc = rc.dropna(subset=["_hour","_rider_cost"])
        hourly_cost = rc.groupby("_hour")["_rider_cost"].mean().to_dict()
        unit = filtered.copy()
        unit["_rider_cost"] = unit["_hour"].map(hourly_cost)
        if packaging_cost is not None:
            unit["_packaging_cost"] = packaging_cost
        else:
            unit["_packaging_cost"] = np.nan
        unit["_store_cost"] = 0.0
        if store_night_cost is not None:
            # Store-night allocation is not fabricated: fixed cost is divided by active store-nights
            # only if store_id and store/date keys are present in the order source.
            store_col = find_col(unit, ["store_id","storeid"], label="store ID")
            if store_col:
                active_store_nights = unit.loc[unit["_period"]=="Night", [store_col,"_placed_ist"]].copy()
                active_store_nights["_night_date"] = active_store_nights["_placed_ist"].dt.date
                active_store_nights = active_store_nights[[store_col,"_night_date"]].drop_duplicates()
                denom = max(len(active_store_nights), 1)
                unit.loc[unit["_period"]=="Night","_store_cost"] = store_night_cost / denom
        cost_ready = unit["_rider_cost"].notna().all() and unit["_packaging_cost"].notna().all()
        if cost_ready:
            unit["_contribution"] = unit["_gmv"] - unit["_discount"] - unit["_refund"] - unit["_rider_cost"] - unit["_packaging_cost"] - unit["_store_cost"]
            econ = unit.groupby("_period", as_index=False).agg(orders=("_gmv","size"), revenue=("_net_revenue","sum"), rider_cost=("_rider_cost","sum"), packaging_cost=("_packaging_cost","sum"), store_cost=("_store_cost","sum"), contribution=("_contribution","sum"), contribution_per_order=("_contribution","mean"))
            st.dataframe(econ.round(2), use_container_width=True, hide_index=True)
            st.plotly_chart(px.bar(econ, x="_period", y="contribution_per_order", color="_period", title="Contribution margin per order (₹)", template="plotly_white", color_discrete_map={"Night":"#e7a23b","Day":"#3768c9"}), use_container_width=True)
        else:
            st.warning("Rider-cost file was detected, but the cost columns or packaging cost could not be safely mapped. Contribution margin is withheld rather than guessed.")
    else:
        st.warning("A valid rider cost per hour file was not detected. Add `Dataset/cost_rider_by_hour.csv` with hour and cost-per-order columns.")
    if cost_path is None:
        st.info("Cost sheet JSON not found. Add `Dataset/cost_sheet.json` to calculate packaging and night-store cost.")
    st.markdown("**Available source fields**")
    st.dataframe(pd.DataFrame({"Metric":["GMV","Discount","Refund","Rider cost file","Packaging cost","Night store cost"],"Detected source":[gmv_col,discount_col or "Not detected",refund_col or "Not detected",rider_path.name if rider_path else "Not detected",str(packaging_cost) if packaging_cost is not None else "Not detected",str(store_night_cost) if store_night_cost is not None else "Not detected"]}), use_container_width=True, hide_index=True)

# 4 Customer behaviour
with tabs[3]:
    st.subheader("Customer repeat behaviour")
    if customer_col is None:
        st.warning("Customer ID was not detected in orders; repeat metrics are unavailable.")
    else:
        night = since[since["_period"]=="Night"]
        counts = night.groupby(customer_col).size()
        repeat = counts.ge(2).mean()*100 if len(counts) else np.nan
        a,b,c = st.columns(3)
        a.metric("Night customers", f"{len(counts):,}")
        b.metric("Night repeat rate", pct(repeat))
        c.metric("Repeat night customers", f"{int(counts.ge(2).sum()):,}")
        if len(counts):
            st.plotly_chart(px.histogram(counts.reset_index(name="night_orders"), x="night_orders", nbins=20, title="Night orders per customer", template="plotly_white", color_discrete_sequence=["#426fca"]), use_container_width=True)
        # Day activity of night users
        night_ids = set(night[customer_col].dropna().unique())
        all_user_orders = since[since[customer_col].isin(night_ids)]
        day_user_orders = all_user_orders[all_user_orders["_period"]=="Day"].groupby(customer_col).size()
        st.metric("Night customers who also ordered by day", f"{day_user_orders.index.nunique():,}")
        st.caption("This cross-period metric is descriptive and does not establish that night availability caused daytime ordering.")

# 5 Experiment
with tabs[4]:
    st.subheader("Free-delivery randomized experiment")
    if experiment is None or customer_col is None:
        st.warning("Experiment assignment file or order customer ID is missing.")
    else:
        exp_id = find_col(experiment, ["customer_id","customerid","user_id","userid"])
        group_col = find_col(experiment, ["experiment_group","group","variant","treatment_group","assignment","delivery_group"])
        if exp_id is None or group_col is None:
            st.error(f"Experiment columns not recognized. Available columns: {list(experiment.columns)}")
        else:
            night_orders = since[since["_period"]=="Night"].groupby(customer_col).size().rename("night_orders")
            day_orders = since[since["_period"]=="Day"].groupby(customer_col).size().rename("day_orders")
            user_orders = experiment[[exp_id,group_col]].drop_duplicates(subset=[exp_id]).set_index(exp_id)
            user_orders = user_orders.join(night_orders).join(day_orders).fillna(0).reset_index()
            user_orders["night_any"] = (user_orders["night_orders"]>0).astype(int)
            user_orders["total_orders"] = user_orders["night_orders"]+user_orders["day_orders"]
            exp_summary = user_orders.groupby(group_col, as_index=False).agg(
                assigned_users=(exp_id,"nunique"), night_orders=("night_orders","sum"),
                night_orders_per_user=("night_orders","mean"), night_conversion=("night_any","mean"),
                total_orders_per_user=("total_orders","mean")
            )
            exp_summary["night_conversion_pct"] = exp_summary["night_conversion"]*100
            st.dataframe(exp_summary.drop(columns=["night_conversion"]).round(4), use_container_width=True, hide_index=True)
            st.plotly_chart(px.bar(exp_summary, x=group_col, y="night_orders_per_user", title="Night orders per assigned user", template="plotly_white", color=group_col), use_container_width=True)
            groups = user_orders[group_col].dropna().unique().tolist()
            if len(groups)==2:
                g0,g1 = groups[0],groups[1]
                x0 = user_orders.loc[user_orders[group_col]==g0,"night_orders"].to_numpy()
                x1 = user_orders.loc[user_orders[group_col]==g1,"night_orders"].to_numpy()
                diff = x1.mean()-x0.mean()
                se = np.sqrt(x0.var(ddof=1)/len(x0)+x1.var(ddof=1)/len(x1)) if len(x0)>1 and len(x1)>1 else np.nan
                ci_low,ci_high = (diff-1.96*se,diff+1.96*se) if pd.notna(se) else (np.nan,np.nan)
                pvalue = stats.ttest_ind(x1,x0,equal_var=False,nan_policy="omit").pvalue if len(x0)>1 and len(x1)>1 else np.nan
                st.markdown(f"**Comparison:** `{g1}` minus `{g0}`")
                m1,m2,m3 = st.columns(3)
                m1.metric("Difference in night orders/user", f"{diff:+.4f}")
                m2.metric("Approx. 95% CI", f"[{ci_low:.4f}, {ci_high:.4f}]" if pd.notna(ci_low) else "—")
                m3.metric("Welch t-test p-value", f"{pvalue:.4g}" if pd.notna(pvalue) else "—")
                st.caption("Group ordering follows the labels in the assignment file. Confirm which label is treatment and which is control before interpreting the sign. This is a Welch test on user-level order counts; binary conversion and AOV/margin tests should be separately reported.")
            st.warning("Check randomisation balance and novelty by week before making a causal claim. This panel is an initial readout, not a complete experiment audit.")

# 6 Data quality
with tabs[5]:
    st.subheader("Data quality and cleaning audit")
    offset_rows = int(raw[date_col].astype("string").str.contains(r"(Z|[+-]\d{2}:?\d{2})$", case=False, regex=True, na=False).sum())
    tests_removed = int(test_mask.sum())
    dq = pd.DataFrame([
        ["Raw order rows",raw_rows],
        ["Duplicate order rows removed",duplicate_rows],
        ["Rows with invalid timestamps removed",invalid_timestamps],
        ["Rows with explicit UTC/offset timestamps",offset_rows],
        ["Negative GMV rows reviewed as refunds",negative_gmv_rows],
        ["Test rows excluded",tests_removed],
        ["Cleaned delivered orders — all dates",len(base)],
        ["Cleaned delivered orders — since launch",len(since)],
    ],columns=["Data quality check","Rows"])
    st.dataframe(dq,use_container_width=True,hide_index=True)
    st.markdown("**Timestamp and city handling**")
    st.write(f"- Timestamp field selected: `{date_col}`")
    st.write("- Timezone-marked values are converted to Asia/Kolkata; timezone-naive values are assumed to be IST.")
    st.write("- City spelling variants are standardized for Bengaluru, Gurugram, Mumbai and Hyderabad.")
    if city_col:
        st.dataframe(df["_city"].value_counts().rename_axis("City").reset_index(name="Rows"),use_container_width=True,hide_index=True)

# 7 CFO & AI
with tabs[6]:
    st.subheader("CFO decision memo")
    st.markdown("""
### Decision framework
Do not scale or shut down midnight-to-4 AM delivery using GMV growth alone. The decision must be based on fully loaded contribution margin, incremental customer behaviour and the randomized free-delivery experiment.

### Evidence required
1. **Unit economics:** night contribution per order after discounts, refunds, rider, packaging and fixed store-night cost, including nights with zero orders.
2. **Customer habit:** night repeat rate and whether night users also place daytime orders.
3. **Experiment:** treatment-control effect on night conversion, frequency, AOV and contribution, with confidence intervals and novelty-by-week checks.

### Key risks
- Mixed UTC/IST timestamps can move orders across the midnight boundary.
- Refunds may be explicit refund columns or negative GMV rows.
- Store-night fixed costs must include open store-nights with zero orders.
- Experiment estimates can be biased by imbalance, missing assignments or novelty effects.
""")
    docs = ROOT / "docs"
    for fname,title in [("CFO_memo.md","Existing CFO memo"),("AI_judgment.md","AI judgment"),("README_report.md","Full report")]:
        p=docs/fname
        if p.exists():
            with st.expander(title):
                st.markdown(p.read_text(encoding="utf-8"))
    st.markdown("### AI use and validation")
    st.write("AI assisted with schema discovery, code scaffolding, chart design and error diagnosis. Validate every displayed metric against the SQL queries/notebook; independently reconcile row counts, timestamp conversion, refund treatment and cost allocation. A generated dashboard is not proof that the underlying metric definition is correct.")

# 8 Data explorer
with tabs[7]:
    st.subheader("Filtered order-level data")
    preferred = [order_col,customer_col,city_col,date_col,status_col,gmv_col,discount_col,refund_col,promised_col,actual_min_col]
    visible = [c for c in preferred if c and c in filtered.columns]
    detail = filtered[visible].copy()
    detail["Period"] = filtered["_period"]
    detail["Week"] = filtered["_week"]
    detail["Net GMV"] = filtered["_net_gmv"]

    # Streamlit/PyArrow requires unique column names. The same source column
    # can be selected for multiple roles (for example, city and store fields),
    # so make display/export labels unique without changing the underlying data.
    def make_unique_column_names(columns):
        seen = {}
        unique = []
        for column in columns:
            name = str(column)
            count = seen.get(name, 0)
            if count:
                candidate = f"{name}_{count + 1}"
                while candidate in seen:
                    count += 1
                    candidate = f"{name}_{count + 1}"
                name = candidate
            seen[str(column)] = count + 1
            seen[name] = 1
            unique.append(name)
        return unique

    detail.columns = make_unique_column_names(detail.columns)
    st.dataframe(detail.head(2000),use_container_width=True,hide_index=True)
    st.download_button("⬇ Download filtered orders CSV",detail.to_csv(index=False).encode("utf-8"),"zippto_filtered_orders.csv","text/csv")

st.markdown("---")
st.caption("Zippto Night Owl Analytics • Power BI-inspired layout • Map intentionally omitted • Validate cost allocation and experiment inference before submission.")
