-- Enable pgvector as an admin before running this file as the database owner.
CREATE TABLE IF NOT EXISTS face_gallery (
    id uuid PRIMARY KEY,
    name text NOT NULL,
    preview text NOT NULL,
    embedding vector(512) NOT NULL
);
