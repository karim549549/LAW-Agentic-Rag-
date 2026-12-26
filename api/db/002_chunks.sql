CREATE TABLE IF NOT EXISTS chunks (
    law         text     NOT NULL,
    series      text     NOT NULL,
    number      integer  NOT NULL,
    position    integer  NOT NULL,
    text        text     NOT NULL,
    keywords    tsvector NOT NULL,
    embedding   vector(1024) NOT NULL,
    PRIMARY KEY (law, series, number, position),
    FOREIGN KEY (law, series, number) REFERENCES articles ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS chunks_keywords ON chunks USING gin (keywords);
-- About 350 rows: an exact vector scan is fast enough, so there is no vector index.
