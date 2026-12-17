"""Single local message. Page submissions have no access to the private reader."""

import io
import json
import os
import struct
import sys

from daily_hook import deny_network, handle
from core import MAX_HOOK_BYTES, run
from language import LANGUAGES
from profile_location import installed_home


ORIGIN = "chrome-extension://bpklfblkjblhfkippaeailofimfpnakh/"


def receive(stream):
    header = stream.read(4)
    if len(header) != 4:
        raise ValueError("Missing native message header")
    size, = struct.unpack("=I", header)
    if not 0 < size <= MAX_HOOK_BYTES:
        raise ValueError("Invalid native message size")
    raw = stream.read(size)
    if len(raw) != size:
        raise ValueError("Incomplete native message")
    event = json.loads(raw.decode("utf-8"))
    if not isinstance(event, dict):
        raise ValueError("Expected an object")
    if "action" in event:
        # Reject mixed frames. The worker constructs submit-only events from
        # scratch. The popup alone calls the native reader directly.
        if event["action"] == "recall" and set(event) in ({"action","query","limit"}, {"action","query"}):
            return event
        if event["action"] == "source" and set(event) == {"action","id","offset"}:
            return event
        raise ValueError("Invalid reader request")
    if event.get("hook_event_name") != "UserPromptSubmit":
        raise ValueError("Unexpected message")
    prompt = event.get("prompt")
    turn_id = event.get("turn_id")
    if not isinstance(prompt, str) or not isinstance(turn_id, str) or not 0 < len(turn_id) <= 128:
        raise ValueError("Expected a prompt and submission ID")
    submission = {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "turn_id": turn_id}
    # The normal hook checks -n and pause before applying any language hint.
    language = event.get("aiLanguage")
    if isinstance(language, str) and language in LANGUAGES:
        submission["aiLanguage"] = language
    return submission


def review(event):
    try:
        home = installed_home()
        if home is None:
            return {"error": "unavailable"}
        args = ["--home", str(home)]
        if event["action"] == "recall":
            query, limit = event["query"], event.get("limit", 5)
            if not isinstance(query, str) or len(query) > 256 or type(limit) is not int or not 1 <= limit <= 5:
                return {"error": "invalid"}
            return run(args + ["recall", "--limit", str(limit)], io.BytesIO(query.encode("utf-8")))
        record, offset = event["id"], event["offset"]
        if type(record) is not int or type(offset) is not int or record < 1 or offset < 0:
            return {"error": "invalid"}
        return run(args + ["source", str(record), "--offset", str(offset)])
    except (Exception, SystemExit):
        return {"error": "unavailable"}


def main():
    os.umask(0o077)
    sys.addaudithook(deny_network)
    if len(sys.argv) < 2 or sys.argv[1] != ORIGIN:
        return 1
    if os.name == "nt":
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(), os.O_BINARY)
        msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
    try:
        event = receive(sys.stdin.buffer)
        if "action" in event:
            reply = json.dumps(review(event), ensure_ascii=False).encode("utf-8")
        else:
            handle(event)
            # Writes and skipped messages look identical to the submitting extension worker.
            reply = b"{}"
    except Exception:
        # Never forward private input, a path or a Python traceback to the browser.
        return 1
    sys.stdout.buffer.write(struct.pack("=I", len(reply)) + reply)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
