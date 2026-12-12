IF SCHEMA_ID('src') IS NULL EXEC('CREATE SCHEMA src');
IF OBJECT_ID('src.load_batch') IS NULL
CREATE TABLE src.load_batch (
 load_batch_id varchar(64) NOT NULL PRIMARY KEY,
 received_at datetime2(7) NOT NULL,
 file_count int NOT NULL CHECK(file_count >= 0)
);
IF OBJECT_ID('src.match_document') IS NULL
CREATE TABLE src.match_document (
 match_id varchar(32) NOT NULL PRIMARY KEY,
 competition varchar(8) NOT NULL CHECK(competition IN ('ipl','t20i')),
 file_name nvarchar(255) NOT NULL,
 file_sha256 char(64) NOT NULL UNIQUE,
 received_at datetime2(7) NOT NULL,
 load_batch_id varchar(64) NOT NULL REFERENCES src.load_batch(load_batch_id),
 document json NOT NULL
);
