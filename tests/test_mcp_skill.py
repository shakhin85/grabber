import hashlib
import json
import subprocess
import sys
from importlib.resources import files

import pytest

SKILL_URI = "skill://grabber/SKILL.md"
SKILL_BYTES = files("grabber").joinpath("mcp_skills", "grabber", "SKILL.md").read_bytes()
CLIENT_META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "0"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


@pytest.fixture
def exchange():
    server = subprocess.Popen(
        [sys.executable, "-m", "grabber.mcp_server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
    )

    def send(method, params):
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        server.stdin.write(json.dumps(request) + "\n")
        server.stdin.flush()
        return json.loads(server.stdout.readline())

    yield send
    server.kill()
    server.communicate()


@pytest.fixture
def request_modern(exchange):
    return lambda method, **params: exchange(method, {**params, "_meta": CLIENT_META})


def test_server_declares_skills_and_keeps_tools(request_modern):
    capabilities = request_modern("server/discover")["result"]["capabilities"]
    assert capabilities["extensions"]["io.modelcontextprotocol/skills"] == {}
    assert "resources" in capabilities

    tools = request_modern("tools/list")["result"]["tools"]
    assert {tool["name"] for tool in tools} == {
        "grabber_fetch",
        "grabber_convert",
        "grabber_doctor",
    }


def test_skill_is_listed_and_read_byte_for_byte(request_modern):
    [skill] = request_modern("skills/list")["result"]["skills"]
    assert skill["uri"] == SKILL_URI
    assert skill["frontmatter"].keys() == {"name", "description"}
    assert skill["frontmatter"]["name"] == "grabber"
    assert skill["resources"] == [
        {
            "uri": SKILL_URI,
            "digest": f"sha256:{hashlib.sha256(SKILL_BYTES).hexdigest()}",
            "size": len(SKILL_BYTES),
        }
    ]
    assert request_modern("skills/get", uri=SKILL_URI)["result"]["skill"] == skill

    [content] = request_modern("resources/read", uri=SKILL_URI)["result"]["contents"]
    assert content["text"].encode() == SKILL_BYTES


def test_unknown_skill_is_an_error(request_modern):
    assert "error" in request_modern("skills/get", uri="skill://other/SKILL.md")


def test_client_of_the_previous_protocol_still_initializes(exchange):
    answer = exchange(
        "initialize",
        {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0"},
        },
    )
    assert answer["result"]["protocolVersion"] == "2025-11-25"
    assert "tools" in answer["result"]["capabilities"]


def test_skill_header_has_only_name_and_description():
    header = SKILL_BYTES.decode().split("---\n", 2)[1]
    assert [line.split(": ", 1)[0] for line in header.splitlines()] == ["name", "description"]
