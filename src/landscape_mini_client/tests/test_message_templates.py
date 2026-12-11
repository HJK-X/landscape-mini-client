import json
from pathlib import Path

from ..commands.send_message import decode_json_value
from ..util import bpickle


TEMPLATE_DIR = Path(__file__).parents[3] / "message_templates"
MESSAGE_TYPES = {
    "active-process-info",
    "add-packages",
    "apt-preferences",
    "ceph-usage",
    "change-packages-result",
    "cloud-init",
    "cloud-instance-metadata",
    "computer-info",
    "computer-tags",
    "cpu-usage",
    "custom-graph",
    "distribution-info",
    "fde-recovery-key",
    "free-space",
    "hardware-info",
    "juju-units-info",
    "keystone-token",
    "livepatch",
    "load-average",
    "memory-info",
    "mount-activity",
    "mount-info",
    "network-activity",
    "network-device",
    "operation-result",
    "package-locks",
    "package-reporter-result",
    "packages",
    "processor-info",
    "reboot-required",
    "reboot-required-info",
    "register",
    "resynchronize",
    "snap-info",
    "snap-services",
    "snaps",
    "swift-device-info",
    "swift-usage",
    "temperature",
    "test",
    "text-message",
    "ubuntu-pro-info",
    "ubuntu-pro-reboot-required",
    "unknown-package-hashes",
    "update-manager-info",
    "users",
    "usg-audit",
}


def test_templates_cover_every_client_message_type():
    assert {path.stem for path in TEMPLATE_DIR.glob("*.json")} == MESSAGE_TYPES


def test_templates_are_serializable_messages():
    for message_type in sorted(MESSAGE_TYPES):
        with (TEMPLATE_DIR / f"{message_type}.json").open() as template_file:
            message = decode_json_value(json.load(template_file))

        assert message["type"] == message_type
        assert message["api"] == "3.3"
        assert isinstance(message["timestamp"], int)
        assert bpickle.loads(bpickle.dumps(message))[0] == message
