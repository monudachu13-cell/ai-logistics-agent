import os
import time
from google import genai
from google.genai import errors, types
from tools import calculate_shipment_estimate, describe_weather_code, get_city_coordinates

MODELS = ["gemini-3.8-flash-lite", "gemini-3.8-flash"]


def create_client() -> genai.Client:
    if not os.environ.get("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client()


def get_weather_advisory(weathercode: int | None, condition: str) -> str:
    text = condition.lower()
    if weathercode in {51, 53, 55, 61, 63, 65, 80, 81, 82, 95} or any(
        word in text for word in ("rain", "drizzle", "shower", "thunder", "storm")
    ):
        return (
            "Weather advisory: Wet/stormy conditions at destination — "
            "possible minor transit delay; use waterproof packing."
        )
    if weathercode in {45, 48} or "fog" in text:
        return (
            "Weather advisory: Fog/low visibility at destination — "
            "cautious highway transit advised."
        )
    return "Weather advisory: Favorable weather conditions for delivery."


def get_fragile_advisory(is_fragile: bool) -> str:
    if is_fragile:
        return (
            "Fragile handling: Item is fragile (breakable) — use multi-layer bubble wrap, "
            "shock-absorbent cushioning, and clear 'FRAGILE' labels."
        )
    return "Fragile handling: Item is non-fragile — standard secure packaging is sufficient."


def format_fallback_summary(
    origin: str,
    destination: str,
    weight_kg: float,
    is_fragile: bool = False,
) -> str:
    data = calculate_shipment_estimate(origin, destination, weight_kg, is_fragile=is_fragile)
    weather = data.get("destination_weather", {})
    code = weather.get("weathercode")
    condition = weather.get("condition") or describe_weather_code(code)
    weather_note = get_weather_advisory(code, condition)
    fragile_note = get_fragile_advisory(is_fragile)

    return (
        f"[Fallback Summary - Gemini API unavailable or timed out]\n"
        f"- Route: {data.get('origin')} to {data.get('destination')} "
        f"({data.get('distance_km')} km, ~{data.get('duration_hours')} hrs driving)\n"
        f"- Weight & Type: {data.get('weight_kg')} kg ({data.get('item_type')})\n"
        f"- Estimated Cost: ₹{data.get('estimated_cost_inr')} "
        f"(incl. ₹{data.get('fragile_fee_inr')} fragile fee)\n"
        f"- Destination Weather: {weather.get('temperature_c')}°C, "
        f"Wind {weather.get('windspeed_kmh')} km/h ({condition})\n"
        f"- {weather_note}\n"
        f"- {fragile_note}"
    )


def ask_logistics_agent(
    client: genai.Client,
    origin: str,
    destination: str,
    weight_kg: float,
    is_fragile: bool = False,
    retries: int = 2,
) -> str:
    item_label = "fragile (breakable)" if is_fragile else "non-fragile"
    user_prompt = (
        f"I need to send a {weight_kg} kg {item_label} package from {origin} to {destination}. "
        f"Tell me the driving distance and estimated hours, estimated cost in INR, "
        f"destination weather, and specific packaging/transit advice for a {item_label} item."
    )
    config = types.GenerateContentConfig(
        system_instruction=(
            "You are RouteCast AI, a helpful AI Logistics Assistant. Always call the provided "
            "tools for distance, travel time, cost, and weather checks before answering. "
            "Clearly state whether the item is fragile or non-fragile, mention estimated driving hours, "
            "and give practical handling and weather advice."
        ),
        tools=[calculate_shipment_estimate, get_city_coordinates],
        http_options=types.HttpOptions(timeout=20.0),
    )

    for model_name in MODELS:
        chat = client.chats.create(model=model_name, config=config)
        for attempt in range(1, retries + 1):
            try:
                response = chat.send_message(user_prompt)
                if response.text:
                    return response.text
            except errors.ServerError:
                print(f"[{model_name}] Server busy (attempt {attempt}/{retries})")
                time.sleep(1.5 * attempt)
            except Exception as exc:
                print(f"[{model_name}] Request issue ({type(exc).__name__}): {exc}")
                time.sleep(1.5 * attempt)

    return format_fallback_summary(origin, destination, weight_kg, is_fragile=is_fragile)


def prompt_positive_weight(default: float = 8.5) -> float:
    while True:
        raw = input(f"Package weight in kg (default {default}): ").strip()
        if not raw:
            return default
        try:
            weight = float(raw)
            if weight <= 0:
                print("Weight must be greater than 0 kg. Try again.")
                continue
            return weight
        except ValueError:
            print("Please enter a valid number (for example: 8.5).")


if __name__ == "__main__":
    gemini_client = create_client()
    origin_city = input("Origin city (default Chennai): ").strip() or "Chennai"
    dest_city = input("Destination city (default Coimbatore): ").strip() or "Coimbatore"
    package_weight = prompt_positive_weight(8.5)
    fragile_input = input("Is the item fragile? (y/n, default n): ").strip().lower()
    fragile_flag = fragile_input in {"y", "yes", "true", "1"}

    print("\nChecking route, travel time, cost, and weather...\n")
    print(
        f"Agent:\n{ask_logistics_agent(gemini_client, origin_city, dest_city, package_weight, is_fragile=fragile_flag)}"
    )