"""
NATSim Packet Statistics

Separates NAT translation success from end-to-end packet delivery.
"""


class PacketStatistics:
    """Calculate statistics from simulated packet history."""

    def __init__(self):
        self.analysis_count = 0

    def analyze(self, packets):
        """Analyze packets using status and the recorded public endpoint."""
        self.analysis_count += 1
        packets = packets or []
        total_packets = len(packets)

        delivered_packets = sum(
            1 for packet in packets
            if str(packet.get("status", "")).upper() == "TRANSLATED"
        )
        dropped_packets = sum(
            1 for packet in packets
            if str(packet.get("status", "")).upper() == "DROPPED"
        )
        nat_translated_packets = sum(
            1 for packet in packets
            if (
                str(packet.get("status", "")).upper() == "TRANSLATED"
                or (
                    str(packet.get("status", "")).upper() == "DROPPED"
                    and bool(str(packet.get("public", "")).strip())
                )
            )
        )

        delivery_success_rate = self._calculate_percentage(
            delivered_packets, total_packets
        )

        return {
            "total_packets": total_packets,
            # Compatibility key: now correctly counts every successful NAT translation,
            # including packets subsequently dropped by a network fault.
            "translated_packets": nat_translated_packets,
            "nat_translated_packets": nat_translated_packets,
            "delivered_packets": delivered_packets,
            "dropped_packets": dropped_packets,
            # Compatibility key: success means end-to-end delivery.
            "success_rate": delivery_success_rate,
            "delivery_success_rate": delivery_success_rate,
            "protocol_distribution": self._count_by_field(packets, "protocol"),
            "device_distribution": self._count_by_field(packets, "source"),
            "nat_distribution": self._count_by_field(packets, "nat_type"),
        }

    @staticmethod
    def _calculate_percentage(value, total):
        if total == 0:
            return 0.0
        return round((value / total) * 100, 2)

    @staticmethod
    def _count_by_field(packets, field):
        counts = {}
        for packet in packets:
            value = str(packet.get(field, "Unknown"))
            counts[value] = counts.get(value, 0) + 1
        return counts

    def get_empty_summary(self):
        return {
            "total_packets": 0,
            "translated_packets": 0,
            "nat_translated_packets": 0,
            "delivered_packets": 0,
            "dropped_packets": 0,
            "success_rate": 0.0,
            "delivery_success_rate": 0.0,
            "protocol_distribution": {},
            "device_distribution": {},
            "nat_distribution": {},
        }

    def get_analysis_count(self):
        return self.analysis_count
