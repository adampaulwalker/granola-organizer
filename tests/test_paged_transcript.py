"""Granola returns HTTP 413 TRANSCRIPT_TOO_LARGE for long meetings and wants the
transcript read in pages (incident 2026-12-09: three meetings never filed)."""
import io
import json
import urllib.error

import pytest

from granola_organizer.api import GranolaAPI, GranolaAPIError

NOTE = {"id": "not_x", "title": "Long call", "attendees": []}
PAGES = {
    None: {"transcript": [{"text": "a"}], "hasMore": True, "cursor": "c1"},
    "c1": {"transcript": [{"text": "b"}], "hasMore": False},
}


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def make_opener(pages, too_large_body=b'{"code":"TRANSCRIPT_TOO_LARGE"}'):
    calls = []

    def opener(req, timeout=60):
        url = req.full_url
        calls.append(url)
        if url.endswith("?include=transcript"):
            raise urllib.error.HTTPError(url, 413, "too large", {}, io.BytesIO(too_large_body))
        if "/transcript" in url:
            cursor = url.split("cursor=")[1] if "cursor=" in url else None
            return Resp(json.dumps(pages[cursor]).encode())
        return Resp(json.dumps(NOTE).encode())

    return opener, calls


def client(opener):
    return GranolaAPI(api_key="k", min_interval=0, max_retries=1, opener=opener)


def test_too_large_transcript_is_read_in_pages():
    opener, calls = make_opener(PAGES)
    note = client(opener).get_note("not_x")
    assert [e["text"] for e in note["transcript"]] == ["a", "b"]
    assert any("cursor=c1" in c for c in calls)


def test_stalled_paging_raises_instead_of_writing_partial():
    stalled = {None: {"transcript": [{"text": "a"}], "hasMore": True, "cursor": "c1"},
               "c1": {"transcript": [{"text": "b"}], "hasMore": True, "cursor": "c1"}}
    opener, _ = make_opener(stalled)
    with pytest.raises(GranolaAPIError):
        client(opener).get_note("not_x")


def test_other_413_is_still_an_error():
    opener, _ = make_opener(PAGES, too_large_body=b'{"code":"SOMETHING_ELSE"}')
    with pytest.raises(GranolaAPIError):
        client(opener).get_note("not_x")
