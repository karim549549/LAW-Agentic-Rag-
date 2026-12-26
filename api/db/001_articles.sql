CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS articles (
    law            text     NOT NULL,
    series         text     NOT NULL CHECK (series IN ('promulgation', 'law')),
    number         integer  NOT NULL CHECK (number > 0),
    book           text,
    part           text,
    chapter        text,
    branch         text,
    page_start     integer  NOT NULL,
    page_end       integer  NOT NULL CHECK (page_end >= page_start),
    effective_date date     NOT NULL,
    text           text     NOT NULL,
    search_text    text     NOT NULL,
    PRIMARY KEY (law, series, number)
);
