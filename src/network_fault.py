"""
NATSim Network Fault Simulator

Provides controlled network fault conditions for simulated
packet traffic.
"""


class NetworkFaultSimulator:
    """Simulate and evaluate network fault conditions."""

    FAULT_NONE = "None"
    FAULT_PACKET_LOSS = "Packet Loss"
    FAULT_NAT_MAPPING = "NAT Mapping Failure"
    FAULT_INVALID_SOURCE = "Invalid Source"
    FAULT_PORT_EXHAUSTION = "Port Exhaustion"
    FAULT_LINK_FAILURE = "Link Failure"
    FAULT_DESTINATION_UNREACHABLE = "Destination Unreachable"

    VALID_FAULTS = {
        FAULT_NONE,
        FAULT_PACKET_LOSS,
        FAULT_NAT_MAPPING,
        FAULT_INVALID_SOURCE,
        FAULT_PORT_EXHAUSTION,
        FAULT_LINK_FAILURE,
        FAULT_DESTINATION_UNREACHABLE,
    }

    def __init__(self):
        self.evaluated_packets = 0
        self.dropped_packets = 0

    PRE_NAT_FAULTS = {
        FAULT_NAT_MAPPING,
        FAULT_INVALID_SOURCE,
        FAULT_PORT_EXHAUSTION,
    }
    POST_NAT_FAULTS = {
        FAULT_PACKET_LOSS,
        FAULT_LINK_FAILURE,
        FAULT_DESTINATION_UNREACHABLE,
    }

    def evaluate(self, fault_type, stage=None):
        """Evaluate an injected fault at its correct packet-processing stage.

        stage may be "pre_nat" or "post_nat". Omitting it preserves the
        original direct-evaluation behaviour for existing callers and tests.
        """
        self.evaluated_packets += 1

        if fault_type not in self.VALID_FAULTS:
            return self._drop_result(
                fault_type,
                "Unknown network fault condition.",
            )

        if stage not in {None, "pre_nat", "post_nat"}:
            return self._drop_result(
                fault_type,
                "Unknown packet-processing stage.",
            )

        if stage == "pre_nat" and fault_type in self.POST_NAT_FAULTS:
            return self._allow_result(fault_type, "Fault belongs after NAT translation.")
        if stage == "post_nat" and fault_type in self.PRE_NAT_FAULTS:
            return self._allow_result(fault_type, "Fault belongs during NAT processing.")

        if fault_type == self.FAULT_NONE:
            return {
                "allowed": True,
                "fault_type": self.FAULT_NONE,
                "reason": "No network fault simulated.",
            }

        reasons = {
            self.FAULT_PACKET_LOSS:
                "Packet dropped due to simulated packet loss.",
            self.FAULT_NAT_MAPPING:
                "Packet dropped because NAT mapping is unavailable.",
            self.FAULT_INVALID_SOURCE:
                "Packet dropped because the source is invalid.",
            self.FAULT_PORT_EXHAUSTION:
                "Packet dropped because NAT port resources are exhausted.",
            self.FAULT_LINK_FAILURE:
                "Packet dropped because the NAT-to-Internet link is down.",
            self.FAULT_DESTINATION_UNREACHABLE:
                "Packet dropped because the destination is unavailable.",
        }

        return self._drop_result(
            fault_type,
            reasons[fault_type],
        )

    @staticmethod
    def _allow_result(fault_type, reason):
        return {
            "allowed": True,
            "fault_type": fault_type,
            "reason": reason,
        }

    def _drop_result(self, fault_type, reason):
        self.dropped_packets += 1
        return {
            "allowed": False,
            "fault_type": fault_type,
            "reason": reason,
        }

    def get_summary(self):
        return {
            "evaluated_packets": self.evaluated_packets,
            "dropped_packets": self.dropped_packets,
        }

    def reset(self):
        self.evaluated_packets = 0
        self.dropped_packets = 0
