import streamlit as st
from main import ask_logistics_agent, create_client, format_fallback_summary
from tools import calculate_shipment_estimate

st.set_page_config(page_title="RouteCast AI", page_icon="🚚", layout="centered")

st.title("🚚 RouteCast AI")
st.caption("Intelligent Logistics Cost & Weather Advisory Dashboard")

with st.form("shipment_form"):
    col1, col2 = st.columns(2)
    with col1:
        origin = st.text_input("Origin City", value="Chennai")
    with col2:
        destination = st.text_input("Destination City", value="Coimbatore")

    c_weight, c_fragile = st.columns([2, 1])
    with c_weight:
        weight = st.number_input("Package Weight (kg)", min_value=0.1, value=8.5, step=0.5)
    with c_fragile:
        st.write("")
        st.write("")
        is_fragile = st.checkbox("Fragile Item (Breakable)", value=False)

    submitted = st.form_submit_button("Calculate Route & Advisory", use_container_width=True)

if submitted:
    if not origin.strip() or not destination.strip():
        st.error("Please enter both Origin and Destination cities.")
    else:
        with st.spinner("Fetching route, travel time, live weather, and AI advisory..."):
            try:
                estimate = calculate_shipment_estimate(
                    origin.strip(),
                    destination.strip(),
                    float(weight),
                    is_fragile=bool(is_fragile),
                )
                weather = estimate.get("destination_weather", {})

                st.subheader("📦 Shipment Metrics")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Distance", f"{estimate['distance_km']} km")
                m2.metric("Est. Time", f"{estimate['duration_hours']} hrs")
                m3.metric("Estimated Cost", f"₹{estimate['estimated_cost_inr']}")
                temp_val = weather.get("temperature_c")
                m4.metric(
                    f"{estimate['destination']} Temp",
                    f"{temp_val}°C" if temp_val is not None else "N/A",
                )

                st.caption(
                    f"Item Category: **{estimate['item_type']}** | "
                    f"Fragile Handling Fee: **₹{estimate['fragile_fee_inr']}**"
                )

                st.info(
                    f"**Weather ({estimate['destination']}):** {weather.get('condition', 'N/A')} | "
                    f"Wind: {weather.get('windspeed_kmh', 'N/A')} km/h"
                )

                st.subheader("🤖 AI Logistics Advisory")
                try:
                    client = create_client()
                    advisory = ask_logistics_agent(
                        client,
                        origin.strip(),
                        destination.strip(),
                        float(weight),
                        is_fragile=bool(is_fragile),
                    )
                except Exception:
                    advisory = format_fallback_summary(
                        origin.strip(),
                        destination.strip(),
                        float(weight),
                        is_fragile=bool(is_fragile),
                    )
                st.success(advisory)

            except Exception as exc:
                st.error(f"Could not fetch shipment details: {exc}")