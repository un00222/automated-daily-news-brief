import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv

def main():

    print("Starting news extraction...")

    project_root = Path(__file__).resolve().parents[1]

    # Load API key
    load_dotenv(project_root / ".env")

    api_key = os.getenv("GUARDIAN_API_KEY")

    if not api_key:
        raise ValueError("API key not found. Please set GUARDIAN_API_KEY in your .env file.")


    url = "https://content.guardianapis.com/search"

    # Define parameters
    params = {
        "api-key": api_key,
        "section": "technology",
        "order-by": "newest",
        "page-size": 100
    }

    # Request news and check response status
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    # convert the response into Python data
    news_data = response.json()
        
    # Save news
    raw_folder = project_root / "data" / "raw"
    raw_folder.mkdir(parents=True, exist_ok=True)   

    output_file = raw_folder / "raw_api.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(news_data, file, ensure_ascii=False, indent=4)



    # Print results
    articles = news_data["response"]["results"]

    #Print all articles headlines
    for article in articles:
        print(article["webTitle"])
        
    print("News extraction completed. Number of articles extracted:", len(articles))
    print("Saved to:", output_file)

if __name__ == "__main__":
    main()