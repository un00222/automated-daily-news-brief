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
        "order-by": "newest",
        "page-size": 100
    }

    # Request news and check response status
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    # convert the response into Python data
    news_data = response.json()
        
    # Save news
    # Create raw folder 
    raw_folder = project_root / "data" / "raw"
    raw_folder.mkdir(parents=True, exist_ok=True)   

    output_file = raw_folder / "raw_api.json"
    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(news_data, file, ensure_ascii=False, indent=4)


    # Print results
    articles = news_data["response"]["results"]

    # Store standardized articles
    clean_articles = []

    # Print all articles headlines
    for article in articles:
        clean_article = {
            "article_id": article.get("id"),
            "title": article.get("webTitle"),
            "source_name": "The Guardian",
            "topic": article.get("sectionName"),
            "url": article.get("webUrl"),    
            "published_at": article.get("webPublicationDate")
        }

        clean_articles.append(clean_article)

    # Validate clean articles
    required_fields = [
        "article_id", 
        "title", 
        "source_name", 
        "topic",
        "url",
        "published_at"]

    valid_articles = []
    invalid_articles = []

    for article in clean_articles:

        is_valid = True

        for field in required_fields:
            if not article.get(field):
                is_valid = False
                print(f"Missing field '{field}' in article: {article.get('article_id')}")

        if is_valid:
            valid_articles.append(article)
        else:
            invalid_articles.append(article)

    print(f"Total articles: {len(clean_articles)}")
    print(f"Valid articles: {len(valid_articles)}")
    print(f"Invalid articles: {len(invalid_articles)}")

    
    #Create processed folder
    processed_folder = project_root / "data" / "processed"
    processed_folder.mkdir(parents=True, exist_ok=True)

    # Define output file
    processed_file = processed_folder / "clean_api.json"

    # Save clean articles
    with open(processed_file, "w", encoding="utf-8") as file:
        json.dump(valid_articles, file, ensure_ascii=False, indent=4)

    # Print results
    print("Raw articles:", len(articles))
    print("Clean articles:", len(valid_articles))
    
    if valid_articles:
        print("First clean article:")
        print(valid_articles[0])
    else:
        print("No valid articles found.")


if __name__ == "__main__":
    main()