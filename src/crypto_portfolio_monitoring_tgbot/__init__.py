import os
from dotenv import load_dotenv

load_dotenv()
token = os.environ["API_TOKEN"]






def main() -> None:
    print("Hello from crypto-portfolio-monitoring-tgbot!")
