"""Generators producing random but realistic client-to-server messages.

Value shapes and ranges are modeled on messages captured from a real
landscape-client message store, so generated messages look like actual
client data rather than arbitrary noise.
"""

import random
import string
import time
from typing import Any, Callable, Dict, Optional

from .package_names import PACKAGE_NAMES

API_VERSION = "3.3"

# Real client messages accumulate one data point per exchange interval.
STEP_SECONDS = 300

PROCESS_NAMES = [
    "systemd",
    "bash",
    "python3",
    "sshd",
    "cron",
    "dbus-daemon",
    "rsyslogd",
    "networkd-dispatcher",
    "snapd",
    "packagekitd",
    "landscape-client",
    "landscape-manager",
    "landscape-monitor",
    "landscape-broker",
    "apache2",
    "nginx",
    "postgres",
    "rabbitmq-server",
    "memcached",
    "apt",
    "dpkg",
    "unattended-upgr",
    "polkitd",
    "udisksd",
    "containerd",
    "dockerd",
]

SNAP_NAMES = [
    "core20",
    "core22",
    "core24",
    "snapd",
    "lxd",
    "microk8s",
    "docker",
    "certbot",
    "nextcloud",
    "vault",
    "etcd",
    "prometheus",
    "grafana",
    "code",
    "chromium",
    "firefox",
    "gimp",
    "vlc",
    "slack",
    "juju",
]

MOUNT_POINTS = ["/", "/boot", "/home", "/var", "/var/lib/docker", "/snap"]

SUMMARY_WORDS = [
    "utilities",
    "libraries",
    "tools",
    "helpers",
    "modules",
    "plugins",
    "documentation",
    "data files",
    "headers",
    "runtime",
    "bindings",
]

SUMMARY_TARGETS = [
    "file handling",
    "network configuration",
    "image processing",
    "text manipulation",
    "system monitoring",
    "database access",
    "archive management",
    "user authentication",
    "hardware detection",
    "media playback",
    "font rendering",
    "terminal emulation",
]

DESCRIPTION_SENTENCES = [
    "This package provides {target} for the {name} suite.",
    "It includes {words} used by other components of {name}.",
    "The {name} tools support scripting and interactive use.",
    "Install this package if you need {target} on your system.",
    "This is part of the standard {name} installation.",
]


def _version(rng: random.Random) -> str:
    upstream = f"{rng.randint(0, 9)}.{rng.randint(0, 20)}"
    if rng.random() < 0.5:
        upstream += f".{rng.randint(0, 9)}"
    revision = f"{rng.randint(0, 4)}ubuntu{rng.randint(1, 3)}"
    epoch = f"{rng.randint(1, 2)}:" if rng.random() < 0.1 else ""
    return f"{epoch}{upstream}-{revision}"


def _timestamps(rng: random.Random, count: int, now: int) -> range:
    return range(now - (count - 1) * STEP_SECONDS, now + 1, STEP_SECONDS)


def gen_packages(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    """Package hash-id lists, as sent by the package monitor.

    Ids are large ints; consecutive runs are occasionally collapsed into
    (start, end) ranges, matching the real client's output.
    """

    def make_ids(n: int) -> list:
        ids = set()
        while len(ids) < n:
            start = rng.randint(100_000, 20_000_000 - 5)
            run = rng.randint(2, 4) if rng.random() < 0.08 else 1
            ids.update(range(start, start + run))
        return sorted(ids)[:n]

    def collapse_ranges(ids: list) -> list:
        result = []
        i = 0
        while i < len(ids):
            j = i
            while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
                j += 1
            if j > i:
                result.append((ids[i], ids[j]))
            else:
                result.append(ids[i])
            i = j + 1
        return result

    return {
        "installed": collapse_ranges(make_ids(count)),
        "not-installed": collapse_ranges(make_ids(max(1, int(count * 0.9)))),
    }


def gen_add_packages(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    """Full package records, as sent when the server requests unknown hashes."""
    packages = []
    for i in range(count):
        if i < len(PACKAGE_NAMES):
            name, section = PACKAGE_NAMES[i]
        else:
            name = f"lib{rng.choice(string.ascii_lowercase)}data{i}"
            section = rng.choice(["libs", "misc", "utils"])
        target = rng.choice(SUMMARY_TARGETS)
        words = rng.choice(SUMMARY_WORDS)
        summary = f"{words} for {target}"
        description = "\n".join(
            sentence.format(name=name, target=target, words=words)
            for sentence in rng.sample(
                DESCRIPTION_SENTENCES,
                rng.randint(1, 3),
            )
        )
        packages.append(
            {
                "name": name,
                "version": _version(rng),
                "section": section,
                "summary": summary,
                "description": description,
                "relations": [],
                "size": rng.randint(1_024, 50_000_000),
                "installed-size": rng.randint(4_096, 200_000_000),
                "type": 1,
            }
        )
    return {"packages": packages, "request-id": rng.randint(1, 100_000)}


def gen_load_average(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {
        "load-averages": [
            (t, round(rng.uniform(0.0, 8.0), 2)) for t in _timestamps(rng, count, now)
        ],
    }


def gen_memory_info(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    total = rng.choice([2048, 4096, 8192, 16384, 32768, 65536])
    return {
        "memory-info": [
            (t, total, rng.randint(int(total * 0.05), int(total * 0.95)))
            for t in _timestamps(rng, count, now)
        ],
    }


def gen_cpu_usage(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {
        "cpu-usages": [
            (t, round(rng.uniform(0.0, 1.0), 4)) for t in _timestamps(rng, count, now)
        ],
    }


def gen_free_space(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    mount_point = rng.choice(MOUNT_POINTS)
    capacity = rng.choice([10_000, 50_000, 100_000, 500_000])
    return {
        "free-space": [
            (t, mount_point, rng.randint(int(capacity * 0.1), capacity))
            for t in _timestamps(rng, count, now)
        ],
    }


def gen_temperature(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {
        "thermal-zone": f"hwmon{rng.randint(0, 12)}",
        "temperatures": [
            (t, round(rng.uniform(30.0, 85.0), 2)) for t in _timestamps(rng, count, now)
        ],
    }


def gen_network_activity(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    def points(lo: int, hi: int) -> list:
        return [
            (t, rng.randint(lo, hi), rng.randint(lo, hi))
            for t in _timestamps(rng, count, now)
        ]

    return {
        "activities": {
            "eth0": points(1_000, 5_000_000),
            "lo": points(500, 50_000),
        },
    }


def _mac(rng: random.Random) -> str:
    return ":".join(f"{rng.randint(0, 255):02x}" for _ in range(6))


def gen_network_device(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    names = ["eth0", "eth1", "docker0", "lo", "wlan0"][: max(1, min(count, 5))]
    devices = []
    speeds = []
    for i, name in enumerate(names):
        subnet = f"10.{rng.randint(0, 255)}.{rng.randint(0, 255)}"
        devices.append(
            {
                "interface": name,
                "ip_address": f"{subnet}.{rng.randint(1, 254)}",
                "mac_address": _mac(rng),
                "broadcast_address": f"{subnet}.255",
                "netmask": "255.255.255.0",
                "flags": rng.choice([4099, 4163, 73]),
            }
        )
        speeds.append(
            {
                "interface": name,
                "speed": rng.choice([0, 100, 1000, 10_000]),
                "duplex": rng.random() < 0.8,
            }
        )
    return {"devices": devices, "device-speeds": speeds}


def gen_active_process_info(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {
        "add-processes": [
            {
                "pid": rng.randint(1, 4_000_000),
                "name": rng.choice(PROCESS_NAMES),
                "state": rng.choice(["R", "S", "S", "S", "D", "Z"]),
                "sleep-average": rng.randint(0, 100),
                "uid": rng.choice([0, 0, 100, 101, 102, 1000]),
                "gid": rng.choice([0, 0, 100, 106, 112, 1000]),
                "vm-size": rng.randint(2_000, 900_000),
                "start-time": rng.randint(now - 86_400 * 30, now),
                "percent-cpu": round(rng.uniform(0.0, 25.0), 2),
            }
            for _ in range(count)
        ],
    }


def gen_hardware_info(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    vendor = rng.choice(["QEMU", "LENOVO", "Dell Inc.", "HP", "innotek GmbH"])
    product = rng.choice(
        [
            "Standard PC (Q35 + ICH9, 2009)",
            "ThinkPad X1 Carbon Gen 11",
            "PowerEdge R750",
            "ProLiant DL380 Gen10",
            "VirtualBox",
        ],
    )
    cpu = rng.choice(
        ["Intel(R) Core(TM) i7-13800H", "AMD EPYC 7543P", "Intel(R) Xeon(R) Gold 6338"],
    )
    data = (
        '<?xml version="1.0" standalone="yes" ?>\n'
        "<!-- generated by lshw- -->\n"
        f'<node id="computer" claimed="true" class="system">\n'
        f" <vendor>{vendor}</vendor>\n"
        f" <product>{product}</product>\n"
        ' <node id="core" class="bus">\n'
        '  <node id="cpu:0" class="processor">\n'
        f"   <product>{cpu}</product>\n"
        f"   <size>{rng.randint(1_800_000_000, 5_000_000_000)}</size>\n"
        "  </node>\n"
        '  <node id="memory:0" class="memory">\n'
        f"   <size>{rng.choice([4, 8, 16, 32, 64]) * 1024 * 1024 * 1024}</size>\n"
        "  </node>\n"
        " </node>\n"
        "</node>\n"
    )
    return {"data": data}


def gen_snaps(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    installed = []
    for i in range(count):
        name = SNAP_NAMES[i % len(SNAP_NAMES)]
        if i >= len(SNAP_NAMES):
            name = f"{name}-{i // len(SNAP_NAMES)}"
        installed.append(
            {
                "id": "".join(rng.choices(string.ascii_letters + string.digits, k=32)),
                "name": name,
                "version": f"{rng.randint(1, 10)}.{rng.randint(0, 30)}"
                f".{rng.randint(0, 9)}",
                "revision": str(rng.randint(1_000, 32_000)),
                "tracking-channel": rng.choice(
                    ["latest/stable", "latest/stable", "latest/candidate"],
                ),
                "publisher": {
                    "username": rng.choice(["canonical", "snapcrafters", name]),
                    "validation": rng.choice(["verified", "starred", "unproven"]),
                },
                "confinement": rng.choice(["strict", "strict", "classic"]),
                "summary": f"{name} snap",
                "config": "{}",
            }
        )
    return {"snaps": {"installed": installed}}


def gen_users(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    first = ["alice", "bob", "carol", "dave", "erin", "frank", "grace", "heidi"]
    users = []
    for i in range(count):
        username = f"{rng.choice(first)}{i}" if i else rng.choice(first)
        users.append(
            {
                "uid": 1000 + i,
                "username": username,
                "name": username.title(),
                "enabled": rng.random() < 0.9,
                "location": None,
                "home-phone": None,
                "work-phone": None,
                "primary-gid": 1000 + i,
                "primary-groupname": username,
            }
        )
    return {"create-users": users}


def gen_unknown_package_hashes(
    rng: random.Random, count: int, now: int
) -> Dict[str, Any]:
    # Real hashes are binary; hex-looking ascii keeps templates JSON-safe and
    # is coerced to bytes by the server's Bytes schema type.
    return {
        "hashes": [
            "".join(rng.choices("0123456789abcdef", k=40)) for _ in range(count)
        ],
        "request-id": rng.randint(1, 100_000),
    }


def gen_package_reporter_result(
    rng: random.Random, count: int, now: int
) -> Dict[str, Any]:
    failed = rng.random() < 0.1
    return {
        "report-timestamp": float(now),
        "code": 1 if failed else 100,
        "err": "Some apt sources failed to load." if failed else "",
    }


def gen_change_packages_result(
    rng: random.Random, count: int, now: int
) -> Dict[str, Any]:
    failed = rng.random() < 0.1
    return {
        "operation-id": rng.randint(1, 100_000),
        "must-install": [rng.randint(100_000, 20_000_000) for _ in range(count)],
        "must-remove": [],
        "result-code": 1 if failed else 100,
        "result-text": "Partially failed." if failed else "",
    }


def gen_operation_result(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {
        "operation-id": rng.randint(1, 100_000),
        "status": rng.choice([1, 2, 3]),
        "result-code": 100,
        "result-text": rng.choice(["", "Done.", "Activity succeeded."]),
    }


def gen_computer_info(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    total = rng.choice([2048, 4096, 8192, 16384])
    return {
        "hostname": f"{rng.choice(['web', 'db', 'app', 'cache'])}"
        f"-{rng.randint(1, 99):02d}",
        "total-memory": total,
        "total-swap": rng.choice([0, 1024, 2048, 4096]),
        "annotations": {},
    }


def gen_computer_tags(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    tags = rng.sample(
        [
            "server",
            "desktop",
            "laptop",
            "vm",
            "container",
            "prod",
            "staging",
            "gpu",
            "arm64",
            "us-east",
            "eu-west",
        ],
        max(1, min(count, 4)),
    )
    return {"tags": ",".join(tags)}


def gen_distribution_info(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    release, codename = rng.choice(
        [("22.04", "jammy"), ("24.04", "noble"), ("26.04", "resolute")],
    )
    return {
        "distributor-id": "Ubuntu",
        "description": f"Ubuntu {release} LTS",
        "release": release,
        "code-name": codename,
    }


def gen_text_message(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {
        "message": rng.choice(
            [
                "Random test message from landscape-mini-client.",
                "Simulated client message for testing.",
                "Generated text-message payload.",
            ]
        )
    }


def gen_resynchronize(rng: random.Random, count: int, now: int) -> Dict[str, Any]:
    return {}


GENERATORS: Dict[str, Callable[[random.Random, int, int], Dict[str, Any]]] = {
    "active-process-info": gen_active_process_info,
    "add-packages": gen_add_packages,
    "change-packages-result": gen_change_packages_result,
    "computer-info": gen_computer_info,
    "computer-tags": gen_computer_tags,
    "cpu-usage": gen_cpu_usage,
    "distribution-info": gen_distribution_info,
    "free-space": gen_free_space,
    "hardware-info": gen_hardware_info,
    "load-average": gen_load_average,
    "memory-info": gen_memory_info,
    "network-activity": gen_network_activity,
    "network-device": gen_network_device,
    "operation-result": gen_operation_result,
    "package-reporter-result": gen_package_reporter_result,
    "packages": gen_packages,
    "resynchronize": gen_resynchronize,
    "snaps": gen_snaps,
    "temperature": gen_temperature,
    "text-message": gen_text_message,
    "unknown-package-hashes": gen_unknown_package_hashes,
    "users": gen_users,
}

#: Sensible default counts for generators that take --count.
DEFAULT_COUNTS = {
    "packages": 1000,
    "add-packages": 100,
    "active-process-info": 20,
    "snaps": 10,
    "users": 5,
    "unknown-package-hashes": 10,
    "network-device": 2,
}


def generate_message(
    message_type: str,
    count: Optional[int] = None,
    now: Optional[int] = None,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """Build one random message of the given type.

    `count` controls the number of items or data points where the message
    type has a natural cardinality; `now` is the base timestamp (data point
    series extend backwards from it in STEP_SECONDS intervals); `seed` makes
    generation reproducible.
    """
    if message_type not in GENERATORS:
        supported = ", ".join(sorted(GENERATORS))
        raise ValueError(
            f"No random generator for message type {message_type!r}. "
            f"Supported types: {supported}"
        )

    if count is None:
        count = DEFAULT_COUNTS.get(message_type, 1)
    if now is None:
        now = int(time.time())

    rng = random.Random(seed)
    message = GENERATORS[message_type](rng, count, now)
    message["type"] = message_type
    message["api"] = API_VERSION
    message["timestamp"] = now
    return message


def encode_json_value(value: Any) -> Any:
    """Encode tuples as {"$tuple": [...]} for JSON template output."""
    if isinstance(value, tuple):
        return {"$tuple": [encode_json_value(item) for item in value]}

    if isinstance(value, list):
        return [encode_json_value(item) for item in value]

    if isinstance(value, dict):
        return {key: encode_json_value(item) for key, item in value.items()}

    return value
