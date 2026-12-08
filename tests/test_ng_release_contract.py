"""Release contract checks without a running Home Assistant instance."""
import ast
import inspect
import json
from pathlib import Path

from pylacrosse_ng import LaCrosseReceiver, SerialConnection

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "lacrosse_jeelink"


def test_pinned_receiver_api():
    parameters = inspect.signature(LaCrosseReceiver).parameters
    assert {"callback", "sensor_registry", "auto_reconnect", "retry_initial", "retry_max"} <= set(parameters)
    receiver = LaCrosseReceiver(SerialConnection("/dev/null"), callback=lambda reading: None)
    assert receiver.health.status == "stopped"
    assert receiver.reception_statistics.valid_packets == 0


def test_diagnostic_translations():
    keys = {"status", "last_packet_at", "last_connected_at", "connection_attempts",
            "successful_connections", "last_error", "valid_packets", "invalid_packets"}
    for path in ("strings.json", "translations/en.json", "translations/de.json"):
        data = json.loads((ROOT / path).read_text(encoding="utf-8"))
        sensors = data["entity"]["sensor"]
        assert all(sensors["receiver_" + key]["name"] for key in keys)
        assert set(sensors["receiver_status"]["state"]) == {
            "connected", "connecting", "reconnecting", "stopped"
        }
        assert "recovery_settings" in data["options"]["step"]


def test_python_sources_parse():
    for path in ROOT.glob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_no_legacy_runtime_dependency():
    import importlib.util
    component = Path(__file__).resolve().parents[1] / "custom_components" / "lacrosse_jeelink"
    manifest = json.loads((component / "manifest.json").read_text())
    assert manifest["requirements"] == ["pylacrosse-ng==0.1.0b2"]
    from importlib.metadata import version
    assert version("pylacrosse-ng") == manifest["requirements"][0].split("==")[1]
    assert importlib.util.find_spec("pylacrosse") is None
    for path in component.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                assert all(alias.name.split(".")[0] != "pylacrosse" for alias in node.names), path
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] != "pylacrosse", path
