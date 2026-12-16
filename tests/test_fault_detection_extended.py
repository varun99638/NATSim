from src.fault_detector import FaultDetector
from src.network_fault import NetworkFaultSimulator


DEVICES = {
    "PC-1": {"ip": "192.168.1.10", "port": 52341},
    "PC-2": {"ip": "192.168.1.11", "port": 52342},
}


def test_fault_detector_classifies_link_failure():
    detector = FaultDetector()
    result = detector.detect(
        "PC-1",
        DEVICES,
        network_condition="link",
    )
    assert result["fault_detected"] is True
    assert result["fault_type"] == detector.FAULT_LINK_FAILURE


def test_fault_detector_classifies_destination_unreachable():
    detector = FaultDetector()
    result = detector.detect(
        "PC-1",
        DEVICES,
        network_condition="destination",
    )
    assert result["fault_detected"] is True
    assert result["fault_type"] == detector.FAULT_DESTINATION_UNREACHABLE


def test_fault_detector_keeps_source_validation_priority():
    detector = FaultDetector()
    result = detector.detect(
        "PC-99",
        DEVICES,
        network_condition="link",
    )
    assert result["fault_detected"] is True
    assert result["fault_type"] == detector.FAULT_INVALID_SOURCE


def test_fault_detector_reports_no_fault_for_normal_network():
    detector = FaultDetector()
    result = detector.detect("PC-1", DEVICES)
    assert result["fault_detected"] is False
    assert result["fault_type"] == detector.FAULT_NONE


def test_network_fault_simulator_supports_link_failure():
    simulator = NetworkFaultSimulator()
    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_LINK_FAILURE
    )
    assert result["allowed"] is False
    assert result["fault_type"] == NetworkFaultSimulator.FAULT_LINK_FAILURE


def test_network_fault_simulator_supports_destination_unreachable():
    simulator = NetworkFaultSimulator()
    result = simulator.evaluate(
        NetworkFaultSimulator.FAULT_DESTINATION_UNREACHABLE
    )
    assert result["allowed"] is False
    assert result["fault_type"] == NetworkFaultSimulator.FAULT_DESTINATION_UNREACHABLE
