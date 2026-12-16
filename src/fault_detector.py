"""
NATSim Automatic Fault Detector

Detects and classifies network problems that occur during
simulated packet processing.
"""


class FaultDetector:
    """Detect and classify packet/network faults."""

    FAULT_NONE = "None"
    FAULT_NAT_MAPPING = "NAT Mapping Failure"
    FAULT_INVALID_SOURCE = "Invalid Source"
    FAULT_PORT_EXHAUSTION = "Port Exhaustion"
    FAULT_DYNAMIC_POOL_EXHAUSTION = "Dynamic NAT Pool Exhaustion"
    FAULT_NAT_TRANSLATION = "NAT Translation Error"
    FAULT_LINK_FAILURE = "Link Failure"
    FAULT_DESTINATION_UNREACHABLE = "Destination Unreachable"

    def __init__(self):
        self.detected_faults = 0

    def validate_source(self, source_device, devices):
        if source_device not in devices:
            return {
                "fault_detected": True,
                "fault_type": self.FAULT_INVALID_SOURCE,
                "reason": (
                    f"Source device '{source_device}' "
                    "is not configured in the network."
                ),
            }
        return self._no_fault()

    def classify_translation_error(self, error):
        error_message = str(error).lower()

        if (
            "dynamic nat" in error_message
            and "pool" in error_message
            and ("exhaust" in error_message or "unavailable" in error_message)
        ):
            return {
                "fault_detected": True,
                "fault_type": self.FAULT_DYNAMIC_POOL_EXHAUSTION,
                "reason": (
                    "The Dynamic NAT public IP pool is exhausted; "
                    "no public IP address is available for allocation."
                ),
            }

        if (
            "port" in error_message
            and (
                "exhaust" in error_message
                or "available" in error_message
                or "pool" in error_message
            )
        ):
            return {
                "fault_detected": True,
                "fault_type": self.FAULT_PORT_EXHAUSTION,
                "reason": (
                    "NAT port resources are exhausted "
                    "or unavailable."
                ),
            }

        if (
            "mapping" in error_message
            or "map" in error_message
            or "translation" in error_message
        ):
            return {
                "fault_detected": True,
                "fault_type": self.FAULT_NAT_MAPPING,
                "reason": (
                    "A suitable NAT mapping could "
                    "not be created or found."
                ),
            }

        return {
            "fault_detected": True,
            "fault_type": self.FAULT_NAT_TRANSLATION,
            "reason": f"NAT translation failed: {error}",
        }

    def classify_network_condition(self, condition):
        condition = str(condition).strip().lower()

        if condition in {"link", "link failure", "link_down"}:
            return {
                "fault_detected": True,
                "fault_type": self.FAULT_LINK_FAILURE,
                "reason": (
                    "The simulated network link between the NAT "
                    "router and Internet is unavailable."
                ),
            }

        if condition in {
            "destination",
            "destination unreachable",
            "destination_unreachable",
        }:
            return {
                "fault_detected": True,
                "fault_type": self.FAULT_DESTINATION_UNREACHABLE,
                "reason": (
                    "The simulated Web Server is unavailable, "
                    "so the destination cannot be reached."
                ),
            }

        return self._no_fault()

    def detect(
        self,
        source_device,
        devices,
        translation_error=None,
        network_condition=None,
    ):
        source_result = self.validate_source(source_device, devices)

        if source_result["fault_detected"]:
            self.detected_faults += 1
            return source_result

        if network_condition is not None:
            network_result = self.classify_network_condition(
                network_condition
            )
            if network_result["fault_detected"]:
                self.detected_faults += 1
                return network_result

        if translation_error is not None:
            self.detected_faults += 1
            return self.classify_translation_error(translation_error)

        return self._no_fault()

    def _no_fault(self):
        return {
            "fault_detected": False,
            "fault_type": self.FAULT_NONE,
            "reason": "No network fault detected.",
        }

    def get_summary(self):
        return {
            "detected_faults": self.detected_faults,
        }

    def reset(self):
        self.detected_faults = 0
