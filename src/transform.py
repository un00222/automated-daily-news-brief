
import duckdb
import json

from pathlib import Path


def main():

    print("Starting data transformation...")

    # Find the project root directory
    project_root = Path(__file__).resolve().parents[1]

    # Define file paths
    db_file = project_root / "data" / "news.duckdb"
    combined_file = project_root / "data" / "combined" / "combined_data.json"
    parquet_file = project_root / "data" / "processed" / "news_articles.parquet"

    # Connect to DuckDB
    connection = duckdb.connect(str(db_file))

    try:

        # Load combined JSON data
        with open(combined_file, "r", encoding="utf-8") as file:
            articles_data = json.load(file)

        print("Articles loaded:", len(articles_data))

        # Validate required fields
        required_fields = [
            "article_id",
            "title",
            "source_name",
            "topic",
            "url",
            "published_at"
        ]

        valid_articles = []

        for article in articles_data:

            if all(article.get(field) for field in required_fields):
                valid_articles.append(article)

        invalid_count = len(articles_data) - len(valid_articles)

        print("Valid articles:", len(valid_articles))
        print("Invalid articles:", invalid_count)

        # Recreate the news articles table
        connection.execute("DROP TABLE IF EXISTS news_articles")

        connection.execute("""
            CREATE TABLE news_articles (
                article_id VARCHAR,
                title VARCHAR,
                source_name VARCHAR,
                topic VARCHAR,
                url VARCHAR,
                published_at VARCHAR
            )
        """)

        # Insert valid articles into DuckDB
        connection.executemany(
            """
            INSERT INTO news_articles
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    article["article_id"],
                    article["title"],
                    article["source_name"],
                    article["topic"],
                    article["url"],
                    article["published_at"]
                )
                for article in valid_articles
            ]
        )

        print("Articles inserted:", len(valid_articles))

        # Check total number of database records
        result = connection.execute("""
            SELECT COUNT(*)
            FROM news_articles
        """).fetchone()

        print("Total rows in database:", result[0])

        # Select the 5 newest articles for each topic
        latest_articles = connection.execute("""
            WITH articles_with_dates AS (
                SELECT
                    *,
                    CASE
                        WHEN source_name = 'NPR' THEN
                            TRY_CAST(
                                TRY_STRPTIME(
                                    published_at,
                                    '%a, %d %b %Y %H:%M:%S %z'
                                ) AS TIMESTAMPTZ
                            )
                        ELSE
                            TRY_CAST(published_at AS TIMESTAMPTZ)
                    END AS published_timestamp
                FROM news_articles
            ),

            ranked_articles AS (
                SELECT
                    *,
                    ROW_NUMBER() OVER (
                        PARTITION BY topic
                        ORDER BY published_timestamp DESC
                    ) AS article_rank
                FROM articles_with_dates
            )

            SELECT *
            FROM ranked_articles
            WHERE article_rank <= 5
            ORDER BY topic, article_rank
        """).fetchall()

        print("\nLatest 5 articles by topic:")

        for article in latest_articles:
            print(article)

        # Export articles to Parquet format
        connection.execute("""
            COPY news_articles
            TO ?
            (FORMAT PARQUET)
        """, [str(parquet_file)])

        print("\nParquet file created:", parquet_file)

    finally:

        # Close database connection
        connection.close()

    print("\nData transformation completed successfully.")


if __name__ == "__main__":
    main()
