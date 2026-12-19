-- BioResearch Intelligence, Phase 2 core schema (SQLite dialect; port to PostgreSQL in Phase 4)
PRAGMA foreign_keys = ON;

CREATE TABLE source (
  id      TEXT PRIMARY KEY,
  name    TEXT NOT NULL,
  licence TEXT NOT NULL            -- 'to confirm' is allowed, empty is not
);

CREATE TABLE entity (
  id       INTEGER PRIMARY KEY,
  type     TEXT NOT NULL CHECK (type IN ('organism','gene','protein','sequence','variant',
             'pathway','disease','publication','dataset','study','indicator')),
  label    TEXT NOT NULL,
  organism INTEGER                 -- NCBI taxonomy ID
           CHECK (type NOT IN ('gene','protein','sequence','variant') OR organism IS NOT NULL)
);

CREATE TABLE identifier (
  entity_id    INTEGER NOT NULL REFERENCES entity(id),
  namespace    TEXT NOT NULL,      -- ncbigene, ensembl, uniprot, pmid, doi, mondo, geo ...
  value        TEXT NOT NULL,
  source_id    TEXT NOT NULL REFERENCES source(id),
  retrieved_at TEXT,               -- NULL means not yet verified against the source
  PRIMARY KEY (namespace, value)
);

CREATE TABLE assertion (
  id             INTEGER PRIMARY KEY,
  subject_id     INTEGER NOT NULL REFERENCES entity(id),
  predicate      TEXT NOT NULL,    -- encodes, associated_with, reports ...
  object_id      INTEGER NOT NULL REFERENCES entity(id),
  evidence_class TEXT NOT NULL CHECK (evidence_class IN ('observational','experimental',
                   'curated','published','calculated','ai_generated','hypothesis')),
  source_id      TEXT NOT NULL REFERENCES source(id),
  source_record  TEXT NOT NULL,    -- the source's own record ID
  source_release TEXT,
  retrieved_at   TEXT NOT NULL,
  context        TEXT              -- JSON: tissue, population, method, original score
);

CREATE TABLE observation (
  id           INTEGER PRIMARY KEY,
  indicator_id INTEGER NOT NULL REFERENCES entity(id),
  geography    TEXT NOT NULL,      -- ISO 3166 code
  period       TEXT NOT NULL,
  value        REAL,               -- NULL means missing, never zero
  unit         TEXT NOT NULL,
  source_id    TEXT NOT NULL REFERENCES source(id),
  retrieved_at TEXT NOT NULL,
  UNIQUE (indicator_id, geography, period, source_id)
);

CREATE INDEX assertion_subject ON assertion(subject_id);
CREATE INDEX assertion_object ON assertion(object_id);
