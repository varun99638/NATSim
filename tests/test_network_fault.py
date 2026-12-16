from src.network_fault import NetworkFaultSimulator


def test_no_fault_allows_packet():

    simulator = NetworkFaultSimulator()

    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_NONE
    )

    assert result["allowed"] is True
    assert result["fault_type"] == "None"
    assert result["reason"] == (
        "No network fault simulated."
    )


def test_packet_loss_drops_packet():

    simulator = NetworkFaultSimulator()

    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_PACKET_LOSS
    )

    assert result["allowed"] is False
    assert result["fault_type"] == "Packet Loss"
    assert result["reason"] == (
        "Packet dropped due to simulated packet loss."
    )


def test_nat_mapping_failure():

    simulator = NetworkFaultSimulator()

    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_NAT_MAPPING
    )

    assert result["allowed"] is False
    assert result["fault_type"] == (
        "NAT Mapping Failure"
    )


def test_invalid_source():

    simulator = NetworkFaultSimulator()

    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_INVALID_SOURCE
    )

    assert result["allowed"] is False
    assert result["fault_type"] == "Invalid Source"


def test_port_exhaustion():

    simulator = NetworkFaultSimulator()

    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_PORT_EXHAUSTION
    )

    assert result["allowed"] is False
    assert result["fault_type"] == "Port Exhaustion"


def test_unknown_fault():

    simulator = NetworkFaultSimulator()

    result = simulator.evaluate(
        "Unknown Fault"
    )

    assert result["allowed"] is False
    assert result["reason"] == (
        "Unknown network fault condition."
    )


def test_fault_summary():

    simulator = NetworkFaultSimulator()

    simulator.evaluate(
        NetworkFaultSimulator.FAULT_NONE
    )

    simulator.evaluate(
        NetworkFaultSimulator.FAULT_PACKET_LOSS
    )

    simulator.evaluate(
        NetworkFaultSimulator.FAULT_INVALID_SOURCE
    )

    summary = simulator.get_summary()

    assert summary["evaluated_packets"] == 3
    assert summary["dropped_packets"] == 2


def test_fault_reset():

    simulator = NetworkFaultSimulator()

    simulator.evaluate(
        NetworkFaultSimulator.FAULT_PACKET_LOSS
    )

    simulator.reset()

    summary = simulator.get_summary()

    assert summary["evaluated_packets"] == 0
    assert summary["dropped_packets"] == 0

def test_pre_nat_stage_does_not_inject_post_nat_fault_early():
    simulator = NetworkFaultSimulator()
    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_PACKET_LOSS,
        stage="pre_nat",
    )
    assert result["allowed"] is True
    assert simulator.get_summary()["dropped_packets"] == 0


def test_post_nat_stage_does_not_inject_pre_nat_fault_late():
    simulator = NetworkFaultSimulator()
    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_NAT_MAPPING,
        stage="post_nat",
    )
    assert result["allowed"] is True
    assert simulator.get_summary()["dropped_packets"] == 0
