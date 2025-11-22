DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS movies;

CREATE TABLE movies (
    movie_id   INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    year       INTEGER,
    genres     TEXT
);

CREATE TABLE ratings (
    user_id          INTEGER NOT NULL,
    movie_id         INTEGER NOT NULL REFERENCES movies(movie_id),
    rating           NUMERIC(2,1) NOT NULL,
    rating_timestamp BIGINT,
    PRIMARY KEY (user_id, movie_id)
);
