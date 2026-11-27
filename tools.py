import requests

WMO_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


def describe_weather_code(code: int | None) -> str:
    if code is None:
        return "Unknown conditions"
    return WMO_WEATHER_CODES.get(code, f"Weather code {code}")


def get_city_coordinates(city_name: str) -> dict:
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city_name, "count": 1, "language": "en", "format": "json"}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    results = data.get("results") or []
    if not results:
        raise ValueError(f"Could not find coordinates for city: {city_name}")
    top = results[0]
    return {
        "city": top.get("name", city_name),
        "latitude": top["latitude"],
        "longitude": top["longitude"],
    }


def get_route_details(orig_lat: float, orig_lon: float, dest_lat: float, dest_lon: float) -> dict:
    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{orig_lon},{orig_lat};{dest_lon},{dest_lat}"
    )
    resp = requests.get(url, params={"overview": "false"}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    routes = data.get("routes") or []
    if not routes:
        raise ValueError("Could not calculate driving route.")

    distance_km = round(routes[0]["distance"] / 1000.0, 2)
    duration_seconds = routes[0].get("duration", 0.0)
    duration_hours = round(duration_seconds / 3600.0, 1)

    return {
        "distance_km": distance_km,
        "duration_hours": duration_hours,
    }


def get_route_distance_km(orig_lat: float, orig_lon: float, dest_lat: float, dest_lon: float) -> float:
    return get_route_details(orig_lat, orig_lon, dest_lat, dest_lon)["distance_km"]


def get_current_weather(lat: float, lon: float) -> dict:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    current = resp.json().get("current_weather") or {}
    code = current.get("weathercode")
    return {
        "temperature_c": current.get("temperature"),
        "windspeed_kmh": current.get("windspeed"),
        "weathercode": code,
        "condition": describe_weather_code(code),
    }


def calculate_shipment_estimate(
    origin: str,
    destination: str,
    weight_kg: float,
    is_fragile: bool = False,
) -> dict:
    orig_coords = get_city_coordinates(origin)
    dest_coords = get_city_coordinates(destination)

    route = get_route_details(
        orig_coords["latitude"],
        orig_coords["longitude"],
        dest_coords["latitude"],
        dest_coords["longitude"],
    )
    distance_km = route["distance_km"]
    duration_hours = route["duration_hours"]

    base_fee_inr = 150.0
    per_km_rate = 1.85
    per_kg_rate = 22.0
    subtotal_inr = base_fee_inr + (distance_km * per_km_rate) + (weight_kg * per_kg_rate)

    fragile_fee_inr = round(subtotal_inr * 0.15, 2) if is_fragile else 0.0
    estimated_cost = round(subtotal_inr + fragile_fee_inr, 2)

    dest_weather = get_current_weather(dest_coords["latitude"], dest_coords["longitude"])

    return {
        "origin": orig_coords["city"],
        "destination": dest_coords["city"],
        "weight_kg": weight_kg,
        "is_fragile": is_fragile,
        "item_type": "Fragile" if is_fragile else "Non-Fragile",
        "distance_km": distance_km,
        "duration_hours": duration_hours,
        "fragile_fee_inr": fragile_fee_inr,
        "estimated_cost_inr": estimated_cost,
        "destination_weather": dest_weather,
    }