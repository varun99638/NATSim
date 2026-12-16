from src.fault_detector import FaultDetector


DEVICES = {
    "PC-1": {
        "ip": "192.168.1.10",
        "port": 52341,
    },
    "PC-2": {
        "ip": "192.168.1.11",
        "port": 52342,
    },
}


def test_valid_source_has_no_fault():

    detector = FaultDetector()

    result = detector.validate_source(
        "PC-1",
        DEVICES,
    )

    assert result["fault_detected"] is False
    assert result["fault_type"] == "None"


def test_invalid_source_is_detected():

    detector = FaultDetector()

    result = detector.validate_source(
        "PC-99",
        DEVICES,
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == "Invalid Source"
    assert "PC-99" in result["reason"]


def test_mapping_error_is_detected():

    detector = FaultDetector()

    result = detector.classify_translation_error(
        "NAT mapping unavailable"
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        "NAT Mapping Failure"
    )


def test_port_exhaustion_is_detected():

    detector = FaultDetector()

    result = detector.classify_translation_error(
        "NAT port pool exhausted"
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        "Port Exhaustion"
    )


def test_port_unavailable_is_detected():

    detector = FaultDetector()

    result = detector.classify_translation_error(
        "No available NAT port"
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        "Port Exhaustion"
    )


def test_unknown_translation_error():

    detector = FaultDetector()

    result = detector.classify_translation_error(
        "Unexpected router failure"
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        "NAT Translation Error"
    )


def test_automatic_detection_without_error():

    detector = FaultDetector()

    result = detector.detect(
        "PC-1",
        DEVICES,
    )

    assert result["fault_detected"] is False
    assert result["fault_type"] == "None"


def test_automatic_detection_with_mapping_error():

    detector = FaultDetector()

    result = detector.detect(
        "PC-1",
        DEVICES,
        "NAT mapping unavailable",
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        "NAT Mapping Failure"
    )


def test_automatic_detection_invalid_source():

    detector = FaultDetector()

    result = detector.detect(
        "PC-99",
        DEVICES,
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == "Invalid Source"


def test_detector_summary():

    detector = FaultDetector()

    detector.detect(
        "PC-99",
        DEVICES,
    )

    detector.detect(
        "PC-1",
        DEVICES,
        "NAT mapping unavailable",
    )

    summary = detector.get_summary()

    assert summary["detected_faults"] == 2


def test_detector_reset():

    detector = FaultDetector()

    detector.detect(
        "PC-99",
        DEVICES,
    )

    detector.reset()

    assert detector.get_summary()[
        "detected_faults"
    ] == 0


def test_dynamic_nat_pool_exhaustion_is_detected():

    detector = FaultDetector()

    result = detector.classify_translation_error(
        "Dynamic NAT public IP pool exhausted"
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        FaultDetector.FAULT_DYNAMIC_POOL_EXHAUSTION
    )
    assert "public IP" in result["reason"]


def test_automatic_detection_classifies_dynamic_nat_pool_exhaustion():

    detector = FaultDetector()

    result = detector.detect(
        "PC-1",
        DEVICES,
        translation_error="Dynamic NAT public IP pool exhausted",
    )

    assert result["fault_detected"] is True
    assert result["fault_type"] == (
        FaultDetector.FAULT_DYNAMIC_POOL_EXHAUSTION
    )
    assert detector.get_summary()["detected_faults"] == 1
