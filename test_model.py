#!/usr/bin/env python3
"""Loads schema.sql into an in-memory database and checks its rules."""
import pathlib
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript(pathlib.Path(__file__).with_name("data-model.sql").read_text())
run = db.execute
T = "2026-12-13"

for s, lic in [("ncbi", "NCBI policies"), ("uniprot", "CC BY 4.0"),
               ("ensembl", "Ensembl data terms"), ("pubmed", "article copyright applies")]:
    run("INSERT INTO source VALUES (?,?,?)", (s, s, lic))
for e in [(1, "gene", "TCF7L2", 9606), (2, "protein", "TCF7L2 protein", 9606),
          (3, "disease", "type 2 diabetes", None), (4, "publication", "Grant et al. 2006", None)]:
    run("INSERT INTO entity VALUES (?,?,?,?)", e)
for i in [(1, "ncbigene", "6934", "ncbi", T), (1, "ensembl", "ENSG00000148737", "ensembl", T),
          (2, "uniprot", "Q9NQB0", "uniprot", T), (4, "pmid", "16415884", "pubmed", T),
          (3, "mondo", "MONDO_0005148", "ncbi", None)]:
    run("INSERT INTO identifier VALUES (?,?,?,?,?)", i)

ADD = ("INSERT INTO assertion (subject_id,predicate,object_id,evidence_class,source_id,"
       "source_record,retrieved_at) VALUES (?,?,?,?,?,?,?)")
run(ADD, (1, "encodes", 2, "curated", "uniprot", "Q9NQB0", T))
run(ADD, (1, "associated_with", 3, "published", "pubmed", "16415884", T))


def rejected(name, sql, args):
    try:
        run(sql, args)
    except sqlite3.IntegrityError:
        print("PASS  rejects", name)
    else:
        raise SystemExit("FAIL  accepted " + name)


rejected("unknown evidence class", ADD, (1, "causes", 3, "proven", "pubmed", "1", T))
rejected("missing source", ADD, (1, "x", 3, "published", None, "1", T))
rejected("unregistered source", ADD, (1, "x", 3, "published", "blog", "1", T))
rejected("gene without organism", "INSERT INTO entity VALUES (?,?,?,?)", (9, "gene", "X", None))
rejected("identifier reused for another entity",
         "INSERT INTO identifier VALUES (?,?,?,?,?)", (2, "ncbigene", "6934", "ncbi", T))

unverified = run("SELECT namespace, value FROM identifier WHERE retrieved_at IS NULL").fetchall()
print("Unverified identifiers:", unverified)
print("All checks passed.")
