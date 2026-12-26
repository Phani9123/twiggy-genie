
from math import radians, sin, cos, asin, sqrt, ceil


CITY_CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}


def distance_km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(
        radians, [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(min(1.0, a)))


def delivery_eta(user, restaurant, dish):
    if user.lat is not None and user.lng is not None:
        lat, lng = user.lat, user.lng
    else:
        lat, lng = CITY_CENTERS[user.city]

    distance = distance_km(
        lat, lng, restaurant.lat, restaurant.lng
    )

    road_distance = distance * 1.3
    average_speed_kmph = 25

    travel_minutes = ceil(
        road_distance / average_speed_kmph * 60
    )

    return dish.prep_minutes + travel_minutes
