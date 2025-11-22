from flask import Flask, jsonify
import psycopg2
import psycopg2.extras

DB_NAME = "moviesdb"
DB_USER = "postgres"
DB_PASS = "postgres"
DB_HOST = "db"
DB_PORT = 5432

app = Flask(__name__)


def get_connection():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        host=DB_HOST,
        port=DB_PORT
    )


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "recommender"})


@app.route("/recommendations/movie/<int:movie_id>")
def recommendations_for_movie(movie_id):
    """
    Recomendaciones simples:
    - Busca la película original.
    - Toma su primer género.
    - Devuelve hasta 10 películas del mismo género,
      con mejor media de rating y al menos 50 votos.
    """
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # 1) Obtener la película base
    cur.execute("SELECT movie_id, title, genres FROM movies WHERE movie_id = %s;", (movie_id,))
    movie = cur.fetchone()

    if movie is None:
        conn.close()
        return jsonify({"error": "movie not found"}), 404

    genres = movie["genres"] or ""
    first_genre = None
    if genres and genres != "(no genres listed)":
        first_genre = genres.split("|")[0]

    # 2) Buscar recomendaciones
    if first_genre:
        genre_pattern = "%" + first_genre + "%"
        cur.execute("""
            SELECT m.movie_id,
                   m.title,
                   m.year,
                   m.genres,
                   AVG(r.rating) AS avg_rating,
                   COUNT(r.rating) AS num_ratings
            FROM movies m
            JOIN ratings r ON m.movie_id = r.movie_id
            WHERE m.genres ILIKE %s
              AND m.movie_id <> %s
            GROUP BY m.movie_id
            HAVING COUNT(r.rating) >= 50
            ORDER BY avg_rating DESC, num_ratings DESC
            LIMIT 10;
        """, (genre_pattern, movie_id))
    else:
        # Si la película no tiene género útil, devolvemos las 10 más populares
        cur.execute("""
            SELECT m.movie_id,
                   m.title,
                   m.year,
                   m.genres,
                   AVG(r.rating) AS avg_rating,
                   COUNT(r.rating) AS num_ratings
            FROM movies m
            JOIN ratings r ON m.movie_id = r.movie_id
            GROUP BY m.movie_id
            HAVING COUNT(r.rating) >= 50
            ORDER BY avg_rating DESC, num_ratings DESC
            LIMIT 10;
        """)

    recs = cur.fetchall()
    conn.close()

    recs_json = [
        {
            "movie_id": r["movie_id"],
            "title": r["title"],
            "year": r["year"],
            "genres": r["genres"],
            "avg_rating": float(r["avg_rating"]),
            "num_ratings": r["num_ratings"],
        }
        for r in recs
    ]

    return jsonify({
        "base_movie_id": movie_id,
        "base_title": movie["title"],
        "base_genre": first_genre,
        "recommendations": recs_json
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
