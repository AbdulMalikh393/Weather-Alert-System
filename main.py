from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
import requests
import schedule
import time
import threading
from plyer import notification
import os

app = FastAPI()

current_city = "Tamale" #default city

# convert city to coodinates

def get_coordinates(city):

    try:
        url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}"
        response = requests.get(url).json()

        if "results" in response:
            data = response["results"][0]
            return data["latitude"], data["longitude"]
    except Exception as e:
        print("Error fetching coordinate:", e)

    return None, None

# Get weather data

def get_weather(city): 
    lat, lon =get_coordinates(city)

    if lat is None:
        return {"error": "City not found"}

    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        response= requests.get(url).json()

        weather =response.get("current_weather",{})

        return{
            "city": city,
            "temperature": weather.get("temperature"),
            "windspeed": weather.get("windspeed"),
            "condition_code": weather.get("weathercode")

        }
    except Exception as e:
        return{"error":str(e)}


    
# notification

def send_alert(message):
    print("Alert:",message)

    notification.notify(title="Weather Alert",message=message,timeout=5)

#Alert Logic
def check_weather_condition():
    global current_city
    city= current_city

    weather = get_weather(city)

    if "error" in weather:
        print(weather["error"])
        return

    temp = weather.get("temperature")

    if temp is None:
        print("Weather data unavailable")
        return 
    if temp > 35:
        send_alert(f"High Temperature in {city}: {temp}C")
    else:
        print(f"Normal Weather in {city}: {temp}C")

# Scheduler

def run_scheduler():
    schedule.every(1).minute.do(check_weather_condition)

    while True:
        schedule.run_pending()
        time.sleep(1)
#Page

@app.on_event("startup")
def start_scheduler():
    threading.Thread(target=run_scheduler, daemon=True).start()

@app.get("/", response_class=HTMLResponse)
def city_page():
    return f"""
    <html>
    <body>
        <h1> Weather App </h1>
        <p><b>Current Alert City:</b> {current_city}</p>

        <form action="/result" method="post">
            <input type="text" name = "city" placeholder="Enter city name" required>
            <button type="submit">Get Weather</button>
        </form>

    </body>
    </html>

"""
@app.post("/result", response_class= HTMLResponse)
def result_page(city: str = Form(...)):
    global current_city
    current_city = city

    data = get_weather(city)

    if "error" in data:
        return f"""
        <html>
        <body>
        <h1>Error</h1>
        <p>{data['error']}</p>
        <a href="/">Back</a>
        </body>
        </html>
                    
"""
    return f"""
    <html>
    <body>
        <h1>Weather Result</h1>
        <p><strong>City:</strong> {data['city']}</p>

        <p><strong>Temperature:</strong> {data['temperature']} C</p>

        <p><strong>Wind Speed:</strong> {data['windspeed']}</p>

        <p><b>Alert is now set for: </b>{current_city}</p>

        <a href ="/">Back</a>
    </html>
    </body>


"""

#api routes
@app.get("/weather/{city}")
def weather_api(city:str):
    return get_weather(city)

@app.get("/alert")
def alert():
    return {"current_alert_city":current_city}


    






