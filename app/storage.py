import json
import os
import sqlite3
import threading

from app.domain.criteria import create_criterion
from app.domain.models import STATUS_NEW, Position

DATABASE_PATH = os.environ.get("DATABASE_PATH", "data.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS organizations (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    review_zone_min INTEGER NOT NULL DEFAULT 50,
    review_zone_max INTEGER NOT NULL DEFAULT 65
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations (id),
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tokens (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS positions (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations (id),
    title TEXT NOT NULL,
    required_skills TEXT NOT NULL,
    criteria TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS candidates (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations (id),
    position_id INTEGER NOT NULL REFERENCES positions (id),
    name TEXT NOT NULL,
    skills TEXT NOT NULL,
    experience_years REAL,
    salary_expectation REAL,
    education TEXT,
    score REAL,
    recommendation TEXT NOT NULL,
    explanation TEXT NOT NULL,
    note TEXT NOT NULL,
    weakest_criteria TEXT NOT NULL,
    status TEXT NOT NULL
);
"""

USER_QUERY = """
SELECT users.id, users.organization_id, organizations.name AS organization_name,
       users.username, users.password_hash, users.role
FROM users
JOIN organizations ON organizations.id = users.organization_id
"""


class Storage:
    def __init__(self, path):
        self.path = path
        self.local = threading.local()
        self.connection.executescript(SCHEMA)

    @property
    def connection(self):
        if not hasattr(self.local, "connection"):
            self.local.connection = sqlite3.connect(self.path)
            self.local.connection.row_factory = sqlite3.Row
        return self.local.connection

    def add_organization(self, name):
        cursor = self.connection.execute("INSERT INTO organizations (name) VALUES (?)", (name,))
        self.connection.commit()
        return cursor.lastrowid

    def get_organizations(self):
        return self.connection.execute("SELECT * FROM organizations").fetchall()

    def get_review_zone(self, organization_id):
        row = self.connection.execute(
            "SELECT review_zone_min, review_zone_max FROM organizations WHERE id = ?", (organization_id,)
        ).fetchone()
        return {"min_score": row["review_zone_min"], "max_score": row["review_zone_max"]}

    def set_review_zone(self, organization_id, min_score, max_score):
        self.connection.execute(
            "UPDATE organizations SET review_zone_min = ?, review_zone_max = ? WHERE id = ?",
            (min_score, max_score, organization_id),
        )
        self.connection.commit()

    def add_user(self, organization_id, username, password_hash, role):
        self.connection.execute(
            "INSERT INTO users (organization_id, username, password_hash, role) VALUES (?, ?, ?, ?)",
            (organization_id, username, password_hash, role),
        )
        self.connection.commit()

    def get_user_by_username(self, username):
        return self.connection.execute(USER_QUERY + " WHERE users.username = ?", (username,)).fetchone()

    def add_token(self, token, user_id):
        self.connection.execute("INSERT INTO tokens (token, user_id) VALUES (?, ?)", (token, user_id))
        self.connection.commit()

    def get_user_by_token(self, token):
        return self.connection.execute(
            USER_QUERY + " JOIN tokens ON tokens.user_id = users.id WHERE tokens.token = ?", (token,)
        ).fetchone()

    def add_position(self, organization_id, title, required_skills, criteria):
        cursor = self.connection.execute(
            "INSERT INTO positions (organization_id, title, required_skills, criteria) VALUES (?, ?, ?, ?)",
            (organization_id, title, json.dumps(required_skills), json.dumps(criteria)),
        )
        self.connection.commit()
        return cursor.lastrowid

    def get_positions(self, organization_id):
        rows = self.connection.execute(
            "SELECT * FROM positions WHERE organization_id = ? ORDER BY id", (organization_id,)
        ).fetchall()
        positions = []
        for row in rows:
            positions.append(make_position(row))
        return positions

    def get_position(self, organization_id, position_id):
        row = self.connection.execute(
            "SELECT * FROM positions WHERE organization_id = ? AND id = ?", (organization_id, position_id)
        ).fetchone()
        if row is None:
            return None
        return make_position(row)

    def update_position(self, organization_id, position_id, title, required_skills, criteria):
        self.connection.execute(
            "UPDATE positions SET title = ?, required_skills = ?, criteria = ? WHERE organization_id = ? AND id = ?",
            (title, json.dumps(required_skills), json.dumps(criteria), organization_id, position_id),
        )
        self.connection.commit()

    def delete_position(self, organization_id, position_id):
        self.connection.execute(
            "DELETE FROM candidates WHERE organization_id = ? AND position_id = ?", (organization_id, position_id)
        )
        self.connection.execute(
            "DELETE FROM positions WHERE organization_id = ? AND id = ?", (organization_id, position_id)
        )
        self.connection.commit()

    def add_candidate(self, organization_id, position_id, candidate, evaluation):
        self.connection.execute(
            """
            INSERT INTO candidates (organization_id, position_id, name, skills, experience_years,
                salary_expectation, education, score, recommendation, explanation, note,
                weakest_criteria, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                organization_id,
                position_id,
                candidate.name,
                json.dumps(candidate.skills),
                candidate.experience_years,
                candidate.salary_expectation,
                candidate.education,
                evaluation.score,
                evaluation.recommendation,
                json.dumps(evaluation.explanation),
                evaluation.note,
                json.dumps(evaluation.weakest_criteria),
                STATUS_NEW,
            ),
        )
        self.connection.commit()

    def get_candidates(self, organization_id, position_id):
        rows = self.connection.execute(
            "SELECT * FROM candidates WHERE organization_id = ? AND position_id = ? ORDER BY score DESC",
            (organization_id, position_id),
        ).fetchall()
        candidates = []
        for row in rows:
            candidate = dict(row)
            candidate["skills"] = json.loads(row["skills"])
            candidate["explanation"] = json.loads(row["explanation"])
            candidate["weakest_criteria"] = json.loads(row["weakest_criteria"])
            candidates.append(candidate)
        return candidates

    def update_evaluation(self, candidate_id, evaluation):
        self.connection.execute(
            "UPDATE candidates SET score = ?, recommendation = ?, explanation = ?, note = ?, weakest_criteria = ?"
            " WHERE id = ?",
            (
                evaluation.score,
                evaluation.recommendation,
                json.dumps(evaluation.explanation),
                evaluation.note,
                json.dumps(evaluation.weakest_criteria),
                candidate_id,
            ),
        )
        self.connection.commit()

    def set_candidate_status(self, organization_id, candidate_id, status):
        cursor = self.connection.execute(
            "UPDATE candidates SET status = ? WHERE organization_id = ? AND id = ?",
            (status, organization_id, candidate_id),
        )
        self.connection.commit()
        return cursor.rowcount == 1


def make_position(row):
    criteria = []
    for data in json.loads(row["criteria"]):
        criteria.append(create_criterion(data))
    return Position(row["id"], row["title"], json.loads(row["required_skills"]), criteria)
