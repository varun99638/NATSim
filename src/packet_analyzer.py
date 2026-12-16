"""
NATSim Packet Analyzer

Provides packet inspection and diagnostic information
for simulated network packets.
"""


class PacketAnalyzer:
    """Analyze and summarize simulated NAT packets."""

    def __init__(self):
        self.analyzed_packets = 0

    def analyze(self, packet):
        """Analyze a simulated packet and return inspection details."""
        self.analyzed_packets += 1

        private_ip, private_port = self._split_endpoint(
            packet.get("private", "")
        )
        public_ip, public_port = self._split_endpoint(
            packet.get("public", "")
        )

        return {
            "packet_id": packet.get("id"),
            "source": packet.get("source", "Unknown"),
            "protocol": packet.get("protocol", "Unknown"),
            "nat_type": packet.get("nat_type", "Unknown"),
            "status": packet.get("status", "Unknown"),
            "private_ip": private_ip,
            "private_port": private_port,
            "public_ip": public_ip,
            "public_port": public_port,
            "translation": self._get_translation_status(packet),
            "diagnostic": self._generate_diagnostic(packet),
        }

    @staticmethod
    def _split_endpoint(endpoint):
        """Split an IP:port endpoint safely."""
        if not endpoint:
            return "", ""

        endpoint = str(endpoint).strip()
        if ":" not in endpoint:
            return endpoint, ""

        return tuple(endpoint.rsplit(":", 1))

    @staticmethod
    def _was_translated(packet):
        """A public endpoint is recorded only after NAT translation."""
        return bool(str(packet.get("public", "")).strip())

    def _get_translation_status(self, packet):
        """Distinguish translation outcome from final delivery outcome."""
        status = str(packet.get("status", "")).upper()

        if status == "TRANSLATED":
            return "NAT translation successful"

        if status in {"DROPPED", "FAILED"}:
            if self._was_translated(packet):
                return (
                    "NAT translation successful; "
                    "packet dropped after translation"
                )
            return "NAT translation failed"

        return "No translation information"

    def _generate_diagnostic(self, packet):
        """Generate a human-readable packet diagnostic."""
        status = str(packet.get("status", "")).upper()
        protocol = str(packet.get("protocol", "")).upper()
        nat_type = str(packet.get("nat_type", "NAT"))

        if status == "TRANSLATED":
            if nat_type.upper() == "PAT":
                return (
                    f"{protocol} packet successfully translated "
                    "using Port Address Translation and delivered."
                )
            return (
                f"{protocol} packet successfully translated "
                f"using {nat_type} and delivered."
            )

        if status in {"DROPPED", "FAILED"}:
            if self._was_translated(packet):
                fault = packet.get("fault_type", "Network Failure")
                reason = packet.get("drop_reason", "")
                message = (
                    f"{protocol} packet was successfully translated "
                    f"using {nat_type}, but was dropped afterward due to {fault}."
                )
                if reason:
                    message += f" Reason: {reason}"
                return message

            fault = packet.get("fault_type")
            reason = packet.get("drop_reason", "")
            message = f"{protocol} packet was not successfully translated."
            if fault:
                message += f" Fault: {fault}."
            if reason:
                message += f" Reason: {reason}"
            return message

        return "Packet requires further inspection."

    def get_summary(self):
        """Return analyzer statistics."""
        return {"analyzed_packets": self.analyzed_packets}
