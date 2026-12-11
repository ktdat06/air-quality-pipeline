from datetime import timedelta

import pandas as pd
import plotly.express as px
import psycopg
import streamlit as st

from src.dashboard import data

WHO_PM25_24H = 15    # µg/m³, hướng dẫn chất lượng không khí WHO 2021 (trung bình 24 giờ)
STALE_HOURS = 6      # quá ngưỡng này coi như pipeline ngừng cập nhật; chỉnh theo lịch chạy
CACHE_TTL = 900      # giây

st.set_page_config(page_title="Không khí & thời tiết", page_icon="🌫️", layout="wide")


# ---------- Cache: bọc các hàm của data.py ----------
@st.cache_data(ttl=CACHE_TTL)
def get_locations():
    return data.load_locations()

@st.cache_data(ttl=CACHE_TTL)
def get_bounds():
    return data.load_date_bounds()

@st.cache_data(ttl=CACHE_TTL)
def get_freshness():
    return data.load_freshness()

@st.cache_data(ttl=CACHE_TTL)
def get_daily(ids, start, end):
    return data.load_daily(list(ids), start, end)

@st.cache_data(ttl=CACHE_TTL)
def get_hourly(ids, start, end):
    return data.load_hourly(list(ids), start, end)


# ---------- Tiêu đề ----------
st.title("Chất lượng không khí & thời tiết các tỉnh thành")
st.caption(
    "Nguồn: Open-Meteo. Số liệu không khí là **ước tính mô hình CAMS**, "
    "không phải đo tại trạm. Thời gian theo giờ Việt Nam."
)

# ---------- Kết nối lần đầu: lỗi thì báo rõ và dừng ----------
try:
    locs = get_locations()
    d_min, d_max = get_bounds()
except (psycopg.OperationalError, RuntimeError) as e:
    st.error(f"Không kết nối được cơ sở dữ liệu: {e}")
    st.stop()

name_of = dict(zip(locs["location_id"], locs["name"]))

# ---------- Sidebar: bộ lọc ----------
with st.sidebar:
    st.header("Bộ lọc")
    selected = st.multiselect(
        "Địa điểm",
        options=list(locs["location_id"]),
        default=list(locs["location_id"]),
        format_func=lambda x: name_of.get(x, str(x)),
    )
    default_start = max(d_min, d_max - timedelta(days=30))
    picked = st.date_input(
        "Khoảng ngày", value=(default_start, d_max),
        min_value=d_min, max_value=d_max,
    )

if not selected:
    st.info("Chọn ít nhất một địa điểm.")
    st.stop()
if not isinstance(picked, tuple) or len(picked) != 2:
    st.info("Chọn cả ngày bắt đầu và ngày kết thúc.")
    st.stop()
start, end = picked
ids = tuple(selected)   # tuple để cache băm được và ổn định

# ---------- 1. Độ tươi dữ liệu ----------
st.subheader("Cập nhật dữ liệu")
fresh = get_freshness()
now_vn = pd.Timestamp.now(tz="Asia/Ho_Chi_Minh").tz_localize(None)
cols = st.columns(len(fresh))
for col, row in zip(cols, fresh.itertuples()):
    last = pd.Timestamp(row.last_observed_vn)
    age_h = (now_vn - last).total_seconds() / 3600
    col.metric(name_of.get(row.location_id, row.location_id),
               last.strftime("%d/%m %H:%M"),
               delta=f"{age_h:.0f} giờ trước", delta_color="off")
    if age_h > STALE_HOURS:
        col.warning("Dữ liệu cũ, pipeline có thể đã ngừng")

# ---------- 2. PM2.5 trung bình ngày ----------
st.subheader("PM2.5 trung bình ngày")
daily = get_daily(ids, start, end)
if daily.empty:
    st.info("Không có ngày nào đủ ≥18 giờ dữ liệu trong khoảng đã chọn.")
else:
    daily["Địa điểm"] = daily["location_id"].map(name_of)
    fig = px.line(daily, x="day_vn", y="pm25_avg", color="Địa điểm", markers=True,
                  labels={"day_vn": "Ngày", "pm25_avg": "PM2.5 (µg/m³)"})
    fig.add_hline(y=WHO_PM25_24H, line_dash="dot",
                  annotation_text=f"WHO 24h: {WHO_PM25_24H} µg/m³")
    st.plotly_chart(fig, width="stretch")
    st.caption("Chỉ tính ngày có ≥18 giờ dữ liệu, không gồm dự báo.")

# ---------- 3. PM2.5 theo giờ (đã qua + dự báo) ----------
st.subheader("PM2.5 theo giờ")
hourly = get_hourly(ids, start, end)
if hourly.empty:
    st.info("Không có dữ liệu theo giờ trong khoảng đã chọn.")
else:
    hourly["Địa điểm"] = hourly["location_id"].map(name_of)
    hourly["Loại"] = hourly["is_forecast"].map({False: "Đã qua", True: "Dự báo"})
    fig = px.line(hourly, x="valid_at_vn", y="pm2_5", color="Địa điểm", line_dash="Loại",
                  labels={"valid_at_vn": "Thời gian", "pm2_5": "PM2.5 (µg/m³)"})
    st.plotly_chart(fig, width="stretch")

    # ---------- 4. Giờ cao điểm ----------
    st.subheader("PM2.5 trung bình theo giờ trong ngày")
    past = hourly[~hourly["is_forecast"]].copy()
    past["Giờ"] = pd.to_datetime(past["valid_at_vn"]).dt.hour
    peak = past.groupby(["Địa điểm", "Giờ"], as_index=False)["pm2_5"].mean()
    fig = px.line(peak, x="Giờ", y="pm2_5", color="Địa điểm", markers=True,
                  labels={"pm2_5": "PM2.5 TB (µg/m³)"})
    fig.update_xaxes(dtick=2)
    st.plotly_chart(fig, width="stretch")