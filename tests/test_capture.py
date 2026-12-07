from __future__ import annotations

import unittest
from datetime import timezone

from workos.capture import CaptureError, Operation, make_event, resolve_operation


class ResolveOperationTests(unittest.TestCase):
    def test_aliases_and_canonical_names(self) -> None:
        self.assertEqual(resolve_operation("note"), Operation.CAPTURE_NOTE)
        self.assertEqual(resolve_operation("Q"), Operation.CAPTURE_QUESTION)
        self.assertEqual(resolve_operation("done"), Operation.REPORT_COMPLETED)
        self.assertEqual(resolve_operation("daily_close"), Operation.REQUEST_DAILY_CLOSE)
        self.assertEqual(resolve_operation("capture-task"), Operation.CAPTURE_TASK)

    def test_unknown_operation(self) -> None:
        with self.assertRaises(CaptureError):
            resolve_operation("deploy")


class MakeEventTests(unittest.TestCase):
    def test_collapses_whitespace_and_stores_channel_as_metadata(self) -> None:
        event = make_event(
            "note",
            "  line one\n\nline two  ",
            event_id="event-0001",
            channel="CLI",
            received_at="2026-12-05T10:15:00+02:00",
        )
        self.assertEqual(event.content, "line one line two")
        self.assertEqual(event.channel, "cli")
        self.assertEqual(event.received_at.tzinfo, timezone.utc)
        self.assertEqual(event.received_at.hour, 8)

    def test_content_operation_rejects_blank_text(self) -> None:
        with self.assertRaises(CaptureError):
            make_event("task", "   ")

    def test_close_request_allows_empty_text(self) -> None:
        event = make_event("weekly-close", "")
        self.assertEqual(event.operation, Operation.REQUEST_WEEKLY_CLOSE)
        self.assertEqual(event.content, "")
        self.assertIsNone(event.channel)

    def test_rejects_naive_timestamp_and_bad_channel(self) -> None:
        with self.assertRaises(CaptureError):
            make_event("note", "text", received_at="2026-12-05T10:15:00")
        with self.assertRaises(CaptureError):
            make_event("note", "text", channel="Not A Channel")

    def test_rejects_oversized_content(self) -> None:
        with self.assertRaises(CaptureError):
            make_event("note", "x" * 16_385)
