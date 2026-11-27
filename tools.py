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