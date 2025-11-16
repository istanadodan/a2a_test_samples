from dotenv import load_dotenv
from config.logging import setup_logger
from agents.weather_agent.agent import WeatherAgent

load_dotenv()
logger = setup_logger()

weather_agent = WeatherAgent()

if __name__ == "__main__":
    weather_agent.run()
