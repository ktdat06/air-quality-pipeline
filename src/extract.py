import requests

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
AIR_VARS = "pm2_5,pm10"
WEATHER_VARS = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
TIMEOUT_SECONDS = 30

def fetch(url, latitude, longitude, hourly):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": hourly,
        "timezone": "Asia/Ho_Chi_Minh",
        "past_days": 1,
    }
    response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
    if not response.ok:
        print(response.status_code, response.text)
    response.raise_for_status()
    return response.json()


def main():
    air = fetch(AIR_URL, 21.03, 105.85, AIR_VARS)
    weather = fetch(WEATHER_URL, 21.03, 105.85, WEATHER_VARS)
    print(air["hourly_units"])
    print(air["hourly"]["time"][:3])
    print(air["hourly"]["pm2_5"][:3])

    print(weather["hourly_units"])
    print(weather["hourly"]["time"][:3])
    print(weather["hourly"]["temperature_2m"][:3])


if __name__ == "__main__":
    main()
