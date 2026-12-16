import pytest

from src.nat_engine import NATEngine


# ---------------------------------------------------------
# PAT TEST
# ---------------------------------------------------------

def test_pat_translation():

    nat = NATEngine()

    mapping = nat.pat_translate(
        private_ip="192.168.1.10",
        private_port=52341,
        protocol="TCP",
    )

    assert mapping.private_ip == "192.168.1.10"
    assert mapping.private_port == 52341

    assert mapping.public_ip == "203.0.113.5"
    assert mapping.public_port == 40000

    assert mapping.nat_type == "PAT"


# ---------------------------------------------------------
# PAT REUSE TEST
# ---------------------------------------------------------

def test_existing_pat_mapping_is_reused():

    nat = NATEngine()

    first = nat.pat_translate(
        "192.168.1.10",
        52341,
        "TCP",
    )

    second = nat.pat_translate(
        "192.168.1.10",
        52341,
        "TCP",
    )

    assert first.public_port == second.public_port

    assert len(nat.mappings) == 1


# ---------------------------------------------------------
# DIFFERENT CLIENT TEST
# ---------------------------------------------------------

def test_multiple_clients_get_different_ports():

    nat = NATEngine()

    first = nat.pat_translate(
        "192.168.1.10",
        52341,
        "TCP",
    )

    second = nat.pat_translate(
        "192.168.1.11",
        52341,
        "TCP",
    )

    assert first.public_ip == second.public_ip

    assert first.public_port != second.public_port


# ---------------------------------------------------------
# INBOUND LOOKUP TEST
# ---------------------------------------------------------

def test_inbound_lookup():

    nat = NATEngine()

    mapping = nat.pat_translate(
        "192.168.1.10",
        52341,
        "TCP",
    )

    result = nat.inbound_lookup(
        mapping.public_port,
        "TCP",
    )

    assert result.private_ip == "192.168.1.10"
    assert result.private_port == 52341


# ---------------------------------------------------------
# STATIC NAT TEST
# ---------------------------------------------------------

def test_static_nat():

    nat = NATEngine()

    nat.add_static_mapping(
        "192.168.1.20",
        "203.0.113.20",
    )

    mapping = nat.static_translate(
        "192.168.1.20"
    )

    assert mapping.private_ip == "192.168.1.20"
    assert mapping.public_ip == "203.0.113.20"
    assert mapping.nat_type == "Static NAT"


# ---------------------------------------------------------
# DYNAMIC NAT TEST
# ---------------------------------------------------------

def test_dynamic_nat():

    nat = NATEngine(
        dynamic_pool=[
            "203.0.113.10",
            "203.0.113.11",
        ]
    )

    first = nat.dynamic_translate(
        "192.168.1.10"
    )

    second = nat.dynamic_translate(
        "192.168.1.11"
    )

    assert first.public_ip == "203.0.113.10"
    assert second.public_ip == "203.0.113.11"

    assert first.public_ip != second.public_ip


# ---------------------------------------------------------
# PAT RESOURCE LIMIT TEST
# ---------------------------------------------------------

def test_pat_port_pool_exhaustion():

    nat = NATEngine(
        port_start=40000,
        port_end=40002,
        pat_port_limit=3,
    )

    nat.pat_translate(
        "192.168.1.10",
        50001,
        "TCP",
    )

    nat.pat_translate(
        "192.168.1.10",
        50002,
        "TCP",
    )

    nat.pat_translate(
        "192.168.1.10",
        50003,
        "TCP",
    )

    with pytest.raises(
        RuntimeError,
        match="PAT port pool exhausted",
    ):

        nat.pat_translate(
            "192.168.1.10",
            50004,
            "TCP",
        )


# ---------------------------------------------------------
# PAT REUSE DOES NOT CONSUME ANOTHER PORT
# ---------------------------------------------------------

def test_pat_mapping_reuse_does_not_exhaust_pool():

    nat = NATEngine(
        port_start=40000,
        port_end=40001,
        pat_port_limit=2,
    )

    first = nat.pat_translate(
        "192.168.1.10",
        50001,
        "TCP",
    )

    second = nat.pat_translate(
        "192.168.1.10",
        50001,
        "TCP",
    )

    assert first.public_port == second.public_port

    usage = nat.get_pat_usage()

    assert usage["active_mappings"] == 1
    assert usage["capacity"] == 2
    assert usage["available"] == 1


# ---------------------------------------------------------
# PAT MAPPING REMOVAL RELEASES CAPACITY
# ---------------------------------------------------------

def test_removing_pat_mapping_releases_capacity():

    nat = NATEngine(
        port_start=40000,
        port_end=40001,
        pat_port_limit=2,
    )

    nat.pat_translate(
        "192.168.1.10",
        50001,
        "TCP",
    )

    nat.pat_translate(
        "192.168.1.10",
        50002,
        "TCP",
    )

    usage = nat.get_pat_usage()

    assert usage["active_mappings"] == 2
    assert usage["available"] == 0

    removed = nat.remove_pat_mapping(
        "192.168.1.10",
        50001,
        "TCP",
    )

    assert removed is True

    usage = nat.get_pat_usage()

    assert usage["active_mappings"] == 1
    assert usage["available"] == 1

# ---------------------------------------------------------
# PAT PORT RANGE VALIDATION TESTS
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "port_start, port_end",
    [
        (0, 40000),
        (-1, 40000),
        (40000, 65536),
        (40000, 70000),
    ],
)
def test_invalid_pat_port_range_values(port_start, port_end):

    with pytest.raises(ValueError):
        NATEngine(
            port_start=port_start,
            port_end=port_end,
        )


@pytest.mark.parametrize(
    "port_start, port_end",
    [
        (40000.5, 40001),
        (40000, 40001.5),
        ("40000", 40001),
        (40000, "40001"),
        (True, 40001),
        (40000, False),
    ],
)
def test_pat_port_range_requires_integers(port_start, port_end):

    with pytest.raises(ValueError):
        NATEngine(
            port_start=port_start,
            port_end=port_end,
        )


def test_pat_port_range_accepts_valid_boundaries():

    nat = NATEngine(
        port_start=1,
        port_end=65535,
    )

    first = nat.pat_translate(
        "192.168.1.10",
        52341,
        "TCP",
    )

    assert first.public_port == 1