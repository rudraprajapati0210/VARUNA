import base64
import hashlib
import io
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import date
from html.parser import HTMLParser
from typing import Literal

import faiss
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator
from pypdf import PdfReader


class Document(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=150)
    source: HttpUrl
    published: date
    format: Literal["pdf", "txt", "md", "html", "json"]
    content: str = Field(min_length=1, max_length=1500000)

    @field_validator("source")
    @classmethod
    def safe(cls, v):
        if v.scheme != "https" or v.username or v.password or v.query:
            raise ValueError("unsafe citation")
        return v


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.block = 0
        self.parts = []

    def handle_starttag(self, t, a):
        if t in ("script", "style", "iframe"):
            self.block += 1

    def handle_endtag(self, t):
        if t in ("script", "style", "iframe"):
            self.block = max(0, self.block - 1)

    def handle_data(self, data):
        if not self.block:
            self.parts.append(data)


def connection():
    c = sqlite3.connect(os.getenv("KNOWLEDGE_DB", "knowledge.sqlite"))
    c.execute(
        "CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY,title TEXT,source TEXT,published TEXT,body TEXT,vec BLOB)"
    )
    return c


def embed(text):
    # Fixed local feature hashing with a normalized cosine index.
    vec = np.zeros(2048, dtype="float32")
    for word in re.findall(r"[\w\u0900-\u0aff]+", text.casefold()):
        for token in [word] * 3 + [word[i : i + 3] for i in range(len(word) - 2)]:
            h = int.from_bytes(
                hashlib.blake2s(token.encode(), digest_size=4).digest(), "little"
            )
            vec[h % len(vec)] += 1 if h & 2048 else -1
    return vec / max(np.linalg.norm(vec), 1)


def ingest(doc):
    text = doc.content
    if doc.format == "pdf":
        pdf = PdfReader(io.BytesIO(base64.b64decode(text, validate=True)))
        if len(pdf.pages) > 60:
            raise ValueError("pages")
        text = " ".join(p.extract_text() or "" for p in pdf.pages)
    elif doc.format == "html":
        parser = Text()
        parser.feed(text)
        text = " ".join(parser.parts)
    elif doc.format == "json":
        text = json.dumps(json.loads(text), ensure_ascii=False)
    text = " ".join(text.split())
    if not text or len(text) > 200000:
        raise ValueError("size")
    source = str(doc.source)
    records = []
    for i in range(0, len(text), 650):
        body = text[i : i + 800]
        key = hashlib.sha256(
            f"{source}/{doc.published}/{i}/{body}".encode()
        ).hexdigest()[:24]
        records.append(
            (
                key,
                doc.title,
                source,
                str(doc.published),
                body,
                embed(doc.title + " " + body).tobytes(),
            )
        )
    with closing(connection()) as c, c:
        c.execute(
            "DELETE FROM chunks WHERE source=? AND published=?",
            (source, str(doc.published)),
        )
        c.executemany("INSERT INTO chunks VALUES(?,?,?,?,?,?)", records)
    return len(records)


def search(q, source=None, since=None):
    with closing(connection()) as c:
        rows = c.execute(
            "SELECT * FROM chunks WHERE (? IS NULL OR source=?) AND published>=? ORDER BY published DESC LIMIT 3000",
            (source, source, str(since or "")),
        ).fetchall()
    if not rows:
        return []
    idx = faiss.IndexFlatIP(2048)
    idx.add(np.stack([np.frombuffer(r[-1], dtype="float32") for r in rows]))
    scores, ids = idx.search(embed(q)[None, :], 4)
    return [
        dict(zip(["chunk_id", "title", "url", "published", "excerpt"], rows[i][:5]))
        for i, s in zip(ids[0], scores[0])
        if i >= 0 and s > 0.12
    ]
