from flask import Flask, render_template, request, abort
import psycopg2
import psycopg2.extras
import requests

DB_NAME = "moviesdb"
DB_USER = "postgres"
DB_PASS = "postgres"
DB_HOST = "db"
DB_PORT = 5432

RECOMMENDER_URL = "http://recommender:5001"

app = Flask(__name__, template_folder="templates", static_folder="static")


def get_connection():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        host=DB_HOST,
        port=DB_PORT
    )


@app.route("/")
def index():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM movies;")
    total_movies = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM ratings;")
    total_ratings = cur.fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        total_movies=total_movies,
        total_ratings=total_ratings
    )


@app.route("/movies")
def movies_list():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    cur.execute("""
        SELECT m.movie_id,
               m.title,
               m.year,
               m.genres,
               COALESCE(AVG(r.rating), 0) AS avg_rating,
               COUNT(r.rating) AS num_ratings
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        GROUP BY m.movie_id
        ORDER BY num_ratings DESC
        LIMIT 100;
    """)

    movies = cur.fetchall()
    conn.close()

    return render_template("movies.html", movies=movies)


@app.route("/top")
def top_movies():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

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
        LIMIT 50;
    """)

    movies = cur.fetchall()
    conn.close()

    return render_template("top.html", movies=movies)


@app.route("/movies/<int:movie_id>")
def movie_detail(movie_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    cur.execute("""
        SELECT m.movie_id,
               m.title,
               m.year,
               m.genres,
               COALESCE(AVG(r.rating), 0) AS avg_rating,
               COUNT(r.rating) AS num_ratings
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        WHERE m.movie_id = %s
        GROUP BY m.movie_id;
    """, (movie_id,))

    movie = cur.fetchone()
    conn.close()

    if movie is None:
        abort(404)

    # Llamada al servicio de recomendaciones
    recommendations = []
    try:
        resp = requests.get(f"{RECOMMENDER_URL}/recommendations/movie/{movie_id}", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            recommendations = data.get("recommendations", [])
    except Exception:
        # Si falla el servicio, simplemente no mostramos recomendaciones
        recommendations = []

    return render_template(
        "movie_detail.html",
        movie=movie,
        recommendations=recommendations
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
