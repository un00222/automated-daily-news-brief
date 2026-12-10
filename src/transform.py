
import json
import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import duckdb


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

COMBINED_FILE = (
    PROJECT_ROOT / "data" / "combined" / "combined_data.json"
)

DB_FILE = PROJECT_ROOT / "data" / "news.duckdb"

PARQUET_FILE = (
    PROJECT_ROOT / "data" / "processed" / "news_articles.parquet"
)

# Required article fields
REQUIRED_FIELDS = [
    "article_id",
    "title",
    "source_name",
    "topic",
    "url",
    "published_at",
]

logger = logging.getLogger(__name__)


def load_articles(file_path):
    """Load combined articles from JSON."""

    logger.info("Loading combined articles...")

    with open(file_path, "r", encoding="utf-8") as file:
        articles = json.load(file)

    if not isinstance(articles, list):
        raise ValueError("Combined JSON must contain a list of articles.")

    logger.info("Articles loaded: %s", len(articles))

    return articles


def normalize_date(date_string):
    """Convert article dates to UTC datetime objects."""

    if not isinstance(date_string, str) or not date_string.strip():
        return None

    try:
        parsed_date = datetime.fromisoformat(
            date_string.replace("Z", "+00:00")
        )

    except ValueError:
        try:
            parsed_date = parsedate_to_datetime(date_string)

        except (ValueError, TypeError, OverflowError):
            return None

    if parsed_date.tzinfo is None:
        parsed_date = parsed_date.replace(tzinfo=timezone.utc)

    return parsed_date.astimezone(timezone.utc)


def validate_articles(articles):
    """Validate articles and reject invalid or duplicate records."""

    valid_articles = []
    rejected_count = 0
    seen_ids = set()

    for article in articles:

        if not isinstance(article, dict):
            rejected_count += 1
            continue

        # Support integer article IDs
        article_id = article.get("article_id")

        if isinstance(article_id, int) and not isinstance(article_id, bool):
            article_id = str(article_id)

        # Validate article ID
        if not isinstance(article_id, str) or not article_id.strip():
            rejected_count += 1
            continue

        # Validate remaining required fields
        if any(
            not isinstance(article.get(field), str)
            or not article[field].strip()
            for field in REQUIRED_FIELDS
            if field != "article_id"
        ):
            rejected_count += 1
            continue

        # Reject duplicate article IDs
        if article_id in seen_ids:
            rejected_count += 1
            continue

        # Normalize publication date
        published_at = normalize_date(article["published_at"])

        if published_at is None:
            rejected_count += 1
            continue

        # Create validated article
        valid_article = article.copy()
        valid_article["article_id"] = article_id
        valid_article["published_at"] = published_at

        seen_ids.add(article_id)
        valid_articles.append(valid_article)

    logger.info("Valid articles: %s", len(valid_articles))
    logger.info("Rejected articles: %s", rejected_count)

    return valid_articles


def create_table(connection):
    """Create the DuckDB articles table."""

    connection.execute("DROP TABLE IF EXISTS news_articles")

    connection.execute("""
        CREATE TABLE news_articles (
            article_id VARCHAR PRIMARY KEY,
            title VARCHAR NOT NULL,
            source_name VARCHAR NOT NULL,
            topic VARCHAR NOT NULL,
            url VARCHAR NOT NULL,
            published_at TIMESTAMPTZ NOT NULL
        )
    """)


def insert_articles(connection, articles):
    """Insert validated articles into DuckDB."""

    if not articles:
        raise ValueError("No valid articles available for insertion.")

    connection.executemany(
        """
        INSERT INTO news_articles (
            article_id,
            title,
            source_name,
            topic,
            url,
            published_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (
                article["article_id"],
                article["title"],
                article["source_name"],
                article["topic"],
                article["url"],
                article["published_at"],
            )
            for article in articles
        ],
    )

    logger.info("Articles inserted: %s", len(articles))


def get_latest_by_topic(connection):
    """Get the five most recent articles for each topic."""

    cursor = connection.execute("""
        WITH ranked_articles AS (
            SELECT
                article_id,
                title,
                source_name,
                topic,
                url,
                published_at,
                ROW_NUMBER() OVER (
                    PARTITION BY topic
                    ORDER BY published_at DESC, article_id ASC
                ) AS article_rank
            FROM news_articles
        )

        SELECT *
        FROM ranked_articles
        WHERE article_rank <= 5
        ORDER BY topic, article_rank
    """)

    columns = [description[0] for description in cursor.description]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


def export_parquet(connection, file_path):
    """Export the DuckDB table to a Parquet file."""

    file_path.parent.mkdir(parents=True, exist_ok=True)

    safe_path = str(file_path).replace("'", "''")

    connection.execute(f"""
        COPY news_articles
        TO '{safe_path}'
        (FORMAT PARQUET)
    """)

    logger.info("Parquet file exported: %s", file_path)


def main():
    """Run the data transformation pipeline."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    logger.info("Starting data transformation...")

    # Load and validate articles
    articles = load_articles(COMBINED_FILE)
    valid_articles = validate_articles(articles)

    if not valid_articles:
        raise ValueError(
            "No valid articles found. Transformation stopped."
        )

    # Create database directory
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Connect to DuckDB
    with duckdb.connect(str(DB_FILE)) as connection:

        connection.execute("BEGIN TRANSACTION")

        try:
            # Create table and insert articles
            create_table(connection)
            insert_articles(connection, valid_articles)

            # Count database records
            total_articles = connection.execute(
                "SELECT COUNT(*) FROM news_articles"
            ).fetchone()[0]

            logger.info("Total database records: %s", total_articles)

            # Display latest articles by topic
            latest_articles = get_latest_by_topic(connection)

            logger.info("Latest articles by topic:")

            for article in latest_articles:
                logger.info(
                    "Topic: %s | Rank: %s | Publisher: %s | Title: %s",
                    article["topic"],
                    article["article_rank"],
                    article["source_name"],
                    article["title"],
                )

            connection.execute("COMMIT")

        except Exception:
            try:
                connection.execute("ROLLBACK")
            except duckdb.Error:
                logger.exception("Database rollback failed.")

            raise

        # Export data to Parquet
        export_parquet(connection, PARQUET_FILE)

    logger.info("Data transformation completed successfully.")


if __name__ == "__main__":
    main()
