"""Shared by the tests."""

import json

import anthropic
import httpx2


def fake_client(*replies):
    """A real SDK client whose network is replaced by a list of replies.

    Each reply is (text, stop_reason), or an HTTP error status code.
    """
    sent = []

    def handle(request):
        reply = replies[len(sent)]
        sent.append(json.loads(request.content))
        if isinstance(reply, int):
            error = {"type": "authentication_error", "message": "fake error"}
            return httpx2.Response(reply, json={"type": "error", "error": error})
        text, stop_reason = reply
        return httpx2.Response(
            200,
            json={
                "id": "msg_fake",
                "type": "message",
                "role": "assistant",
                "model": "fake",
                "content": [{"type": "text", "text": text}] if text else [],
                "stop_reason": stop_reason,
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    client = anthropic.Anthropic(
        api_key="fake",
        base_url="http://fake",
        http_client=anthropic.DefaultHttpxClient(
            transport=httpx2.MockTransport(handle)
        ),
    )
    return client, sent
