#!/usr/bin/env python3
"""Lint SQL migrations against Expand-Migrate-Contract and lock-safety rules (PostgreSQL default, basic MySQL)."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import walk, read, finding, report, rel  # noqa: E402

VOLATILE = r"(RANDOM\s*\(|GEN_RANDOM_UUID\s*\(|UUID_GENERATE_V\d\s*\(|CLOCK_TIMESTAMP\s*\(|NEXTVAL\s*\(|TIMEOFDAY\s*\()"
WAIVER = re.compile(r"--\s*pipeline-lint:\s*ignore\s+(M\d{3})\s+(\S.*)", re.I)


def split_statements(sql):
    """Return (statement_text, start_line) tuples; comments stripped, strings and $$ blocks respected."""
    out, buf, line, start = [], [], 1, 1
    i, n = 0, len(sql)
    state = None
    tag = ""
    while i < n:
        c = sql[i]
        nxt = sql[i:i + 2]
        if state is None:
            if nxt == "--":
                j = sql.find("\n", i)
                j = n if j < 0 else j
                i = j
                continue
            if nxt == "/*":
                j = sql.find("*/", i + 2)
                j = n if j < 0 else j + 2
                line += sql.count("\n", i, j)
                i = j
                continue
            if c == "'":
                state = "'"
            elif c == '"':
                state = '"'
            elif c == "$":
                m = re.match(r"\$[A-Za-z_]*\$", sql[i:])
                if m:
                    state, tag = "$", m.group(0)
                    buf.append(tag)
                    i += len(tag)
                    continue
            elif c == ";":
                text = "".join(buf).strip()
                if text:
                    out.append((text, start))
                buf, start = [], line
                i += 1
                continue
        elif state in ("'", '"'):
            if c == state:
                state = None
        elif state == "$" and sql.startswith(tag, i):
            buf.append(tag)
            i += len(tag)
            state = None
            continue
        if c == "\n":
            line += 1
            if not "".join(buf).strip():
                start = line
        buf.append(c)
        i += 1
    text = "".join(buf).strip()
    if text:
        out.append((text, start))
    return out


def waivers(sql):
    w = {}
    for idx, ln in enumerate(sql.splitlines(), 1):
        m = WAIVER.search(ln)
        if m:
            w.setdefault(m.group(1).upper(), set()).update({idx, idx + 1})
    return w


def lint_postgres(path, root):
    sql = read(path)
    name = rel(path, root)
    stmts = split_statements(sql)
    wv = waivers(sql)
    found = []
    in_txn = False
    saw_lock_timeout = False
    new_tables = set()

    def add(rule, sev, line, msg, fix):
        if any(l in wv.get(rule, ()) for l in range(line - 1, line + 1)):
            return
        found.append(finding(rule, sev, name, line, msg, fix))

    for text, line in stmts:
        s = re.sub(r"\s+", " ", text).strip().upper()
        if re.match(r"(BEGIN|START TRANSACTION)\b", s):
            in_txn = True
            continue
        if re.match(r"(COMMIT|END|ROLLBACK)\b", s):
            in_txn = False
            continue
        if re.match(r"SET (LOCAL |SESSION )?LOCK_TIMEOUT\b", s):
            saw_lock_timeout = True
            continue
        m = re.match(r"CREATE TABLE (IF NOT EXISTS )?([\w\".]+)", s)
        if m:
            new_tables.add(m.group(2).strip('"'))
        ddl = re.match(r"(ALTER|CREATE|DROP|TRUNCATE|LOCK|REINDEX|CLUSTER|VACUUM)\b", s)
        if ddl and not saw_lock_timeout and not s.startswith("CREATE TABLE") and not s.startswith("VACUUM"):
            add("M001", "high", line, "DDL before any SET lock_timeout; a blocked lock queues all traffic behind it",
                "SET lock_timeout = '2s'; SET statement_timeout = '15min'; at the top of the migration, and retry on timeout")
            saw_lock_timeout = True
        concurrently = " CONCURRENTLY" in s
        if concurrently and in_txn:
            add("M003", "critical", line, "CONCURRENTLY cannot run inside a transaction block",
                "Run this statement outside BEGIN/COMMIT (one statement per migration file or no-transaction flag)")
        m = re.match(r"CREATE (UNIQUE )?INDEX (CONCURRENTLY )?(IF NOT EXISTS )?([\w\".]+)? ?ON (ONLY )?([\w\".]+)", s)
        if m and not m.group(2) and m.group(6).strip('"') not in new_tables:
            add("M002", "high", line, "CREATE INDEX without CONCURRENTLY blocks writes on an existing table",
                "CREATE INDEX CONCURRENTLY ...; then check pg_index.indisvalid and drop any INVALID leftover")
        if re.match(r"DROP INDEX\b", s) and not concurrently:
            add("M018", "medium", line, "DROP INDEX without CONCURRENTLY takes an ACCESS EXCLUSIVE lock", "DROP INDEX CONCURRENTLY ...")
        if re.match(r"(REINDEX|CLUSTER)\b", s) and not concurrently:
            add("M015", "high", line, "REINDEX/CLUSTER locks the table", "REINDEX ... CONCURRENTLY (PG12+) or pg_repack")
        if re.match(r"VACUUM (\(.*\)|.*)FULL\b", s):
            add("M015", "high", line, "VACUUM FULL rewrites the table under ACCESS EXCLUSIVE", "Use pg_repack or plain VACUUM")
        if s.startswith("ALTER TABLE"):
            if re.search(r"ADD (COLUMN )?(IF NOT EXISTS )?[\w\"]+ [\w\" (),\[\]]+ ?.*NOT NULL", s) and "DEFAULT" not in s and " ADD CONSTRAINT" not in s:
                add("M004", "high", line, "ADD COLUMN ... NOT NULL without DEFAULT fails on populated tables",
                    "Expand: add nullable, backfill in batches, then add a validated CHECK and SET NOT NULL")
            if re.search(r"ADD (COLUMN )?.*DEFAULT .*" + VOLATILE, s):
                add("M005", "high", line, "Volatile DEFAULT forces a full table rewrite", "Add the column without default, backfill in batches, set default after")
            if re.search(r"ALTER (COLUMN )?[\w\"]+ (SET DATA )?TYPE\b", s):
                add("M006", "high", line, "Column type change rewrites the table (except binary-coercible cases)",
                    "Add a new column, dual-write, backfill, switch reads, drop old column")
            if re.search(r"RENAME (COLUMN )?[\w\"]+ TO\b|RENAME TO\b", s):
                add("M007", "medium", line, "Rename breaks running application versions", "Expand/contract: add new name, dual-write, migrate readers, drop old")
            if re.search(r"DROP (COLUMN|CONSTRAINT)\b", s):
                add("M008", "high", line, "Destructive change; allowed only in the Contract phase", "Verify zero read/write traffic first; ship in a later release than the code change")
            if re.search(r"ADD (CONSTRAINT [\w\"]+ )?FOREIGN KEY|REFERENCES\b", s) and "NOT VALID" not in s:
                add("M009", "high", line, "Foreign key validated inline blocks writes on both tables",
                    "ADD CONSTRAINT ... NOT VALID; then ALTER TABLE ... VALIDATE CONSTRAINT in a separate step")
            if re.search(r"ADD (CONSTRAINT [\w\"]+ )?CHECK\b", s) and "NOT VALID" not in s:
                add("M010", "medium", line, "CHECK validated inline scans the table under lock", "ADD CONSTRAINT ... CHECK (...) NOT VALID; then VALIDATE CONSTRAINT")
            if re.search(r"ALTER (COLUMN )?[\w\"]+ SET NOT NULL\b", s):
                add("M011", "medium", line, "SET NOT NULL scans the table unless a validated CHECK (col IS NOT NULL) exists (PG12+)",
                    "Add CHECK (col IS NOT NULL) NOT VALID, VALIDATE it, then SET NOT NULL, then drop the CHECK")
            if re.search(r"ADD (CONSTRAINT [\w\"]+ )?UNIQUE\b", s) and "USING INDEX" not in s:
                add("M017", "high", line, "UNIQUE constraint builds its index under lock",
                    "CREATE UNIQUE INDEX CONCURRENTLY, then ADD CONSTRAINT ... UNIQUE USING INDEX")
        if re.match(r"ALTER TYPE [\w\".]+ ADD VALUE\b", s) and in_txn:
            add("M012", "high", line, "ALTER TYPE ... ADD VALUE inside a transaction cannot be used until commit", "Run outside a transaction block")
        if re.match(r"DROP (TABLE|SCHEMA|DATABASE)\b", s):
            add("M008", "high", line, "Destructive change; allowed only in the Contract phase", "Verify zero traffic; rename-to-deprecated first, drop in a later release")
        if re.match(r"TRUNCATE\b", s):
            add("M014", "high", line, "TRUNCATE takes ACCESS EXCLUSIVE and is irreversible", "Batch DELETE or detach a partition")
        if re.match(r"LOCK TABLE\b", s):
            add("M016", "high", line, "Explicit table lock", "Remove; use the narrowest lock mode the change needs")
        if re.match(r"(UPDATE|DELETE FROM)\b", s) and " WHERE " not in s:
            add("M013", "critical", line, "UPDATE/DELETE without WHERE", "Batch: WHERE id > :last ORDER BY id LIMIT 1000, in a loop outside the DDL transaction")
    return found


def lint_mysql(path, root):
    name = rel(path, root)
    found = []
    for text, line in split_statements(read(path)):
        s = re.sub(r"\s+", " ", text).strip().upper()
        if s.startswith("ALTER TABLE") and "ALGORITHM" not in s:
            found.append(finding("M101", "medium", name, line, "ALTER TABLE without explicit ALGORITHM may copy the table",
                                 "ALGORITHM=INSTANT or INPLACE, LOCK=NONE; for big tables use gh-ost or pt-online-schema-change"))
        if re.match(r"(UPDATE|DELETE FROM)\b", s) and " WHERE " not in s:
            found.append(finding("M013", "critical", name, line, "UPDATE/DELETE without WHERE", "Add WHERE and batch with LIMIT"))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("--dialect", choices=("postgres", "mysql"), default="postgres")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--fail-on", default="high", choices=("low", "medium", "high", "critical"))
    a = ap.parse_args()
    found = []
    files = list(walk(a.path, exts={".sql"}))
    for f in files:
        found += (lint_postgres if a.dialect == "postgres" else lint_mysql)(f, a.path)
    return report(found, a.format, f"migration lint ({len(files)} file(s), {a.dialect})", a.fail_on)


if __name__ == "__main__":
    sys.exit(main())
