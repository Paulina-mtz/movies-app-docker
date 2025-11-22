import csv
import psycopg2

DB_NAME = "moviesdb"
DB_USER = "postgres"
DB_PASS = "postgres"
DB_HOST = "db"
DB_PORT = 5432

def load_movies():
    conn = psycopg2.connect(
        dbname=DB_NAME, user=DB_USER,
        password=DB_PASS, host=DB_HOST, port=DB_PORT
    )
    cur = conn.cursor()

    with open("/data/movies.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            movie_id = int(row["movieId"])
            title = row["title"]
            genres = row["genres"]

            year = None
            if title.endswith(")") and "(" in title[-6:]:
                try:
                    year = int(title[-5:-1])
                except:
                    pass

            cur.execute("""
                INSERT INTO movies (movie_id, title, year, genres)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (movie_id) DO NOTHING
            """, (movie_id, title, year, genres))

    conn.commit()
    cur.close()
    conn.close()
    print("Movies loaded.")

def load_ratings():
    conn = psycopg2.connect(
        dbname=DB_NAME, user=DB_USER,
        password=DB_PASS, host=DB_HOST, port=DB_PORT
    )
    cur = conn.cursor()

    with open("/data/ratings.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_id = int(row["userId"])
            movie_id = int(row["movieId"])
            rating = float(row["rating"])
            ts = int(row["timestamp"])

            cur.execute("""
                INSERT INTO ratings (user_id, movie_id, rating, rating_timestamp)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            """, (user_id, movie_id, rating, ts))

    conn.commit()
    cur.close()
    conn.close()
    print("Ratings loaded.")

if __name__ == "__main__":
    print("Starting load...")
    load_movies()
    load_ratings()
    print("Done.")
