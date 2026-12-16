from src.packet_analyzer import PacketAnalyzer


def test_packet_translation_analysis():

    analyzer = PacketAnalyzer()

    packet = {
        "id": 1,
        "source": "PC-1",
        "protocol": "TCP",
        "nat_type": "PAT",
        "private": "192.168.1.10:52341",
        "public": "203.0.113.5:40000",
        "status": "TRANSLATED",
    }

    result = analyzer.analyze(packet)

    assert result["packet_id"] == 1
    assert result["source"] == "PC-1"
    assert result["protocol"] == "TCP"
    assert result["nat_type"] == "PAT"

    assert result["private_ip"] == "192.168.1.10"
    assert result["private_port"] == "52341"

    assert result["public_ip"] == "203.0.113.5"
    assert result["public_port"] == "40000"

    assert result["translation"] == "NAT translation successful"


def test_failed_packet_analysis():

    analyzer = PacketAnalyzer()

    packet = {
        "id": 2,
        "source": "PC-2",
        "protocol": "UDP",
        "nat_type": "PAT",
        "private": "192.168.1.11:52342",
        "public": "",
        "status": "DROPPED",
    }

    result = analyzer.analyze(packet)

    assert result["status"] == "DROPPED"
    assert result["translation"] == "NAT translation failed"


def test_analyzer_summary():

    analyzer = PacketAnalyzer()

    packet = {
        "id": 3,
        "source": "PC-3",
        "protocol": "ICMP",
        "nat_type": "PAT",
        "private": "192.168.1.12:52343",
        "public": "203.0.113.5:40002",
        "status": "TRANSLATED",
    }

    analyzer.analyze(packet)

    summary = analyzer.get_summary()

    assert summary["analyzed_packets"] == 1

def test_post_nat_dropped_packet_is_still_reported_as_translated():
    analyzer = PacketAnalyzer()
    packet = {
        "id": 4,
        "source": "PC-1",
        "protocol": "TCP",
        "nat_type": "PAT",
        "private": "192.168.1.10:52341",
        "public": "203.0.113.5:40000",
        "status": "DROPPED",
        "fault_type": "Packet Loss",
        "drop_reason": "Simulated packet loss.",
    }

    result = analyzer.analyze(packet)

    assert result["translation"] == (
        "NAT translation successful; packet dropped after translation"
    )
    assert "successfully translated" in result["diagnostic"]
    assert "Packet Loss" in result["diagnostic"]
    assert "Simulated packet loss" in result["diagnostic"]


def test_pre_nat_dropped_packet_is_reported_as_translation_failure():
    analyzer = PacketAnalyzer()
    packet = {
        "id": 5,
        "source": "PC-99",
        "protocol": "TCP",
        "nat_type": "PAT",
        "private": "",
        "public": "",
        "status": "DROPPED",
        "fault_type": "Invalid Source",
        "drop_reason": "Source device is not configured.",
    }

    result = analyzer.analyze(packet)

    assert result["translation"] == "NAT translation failed"
    assert "Invalid Source" in result["diagnostic"]
