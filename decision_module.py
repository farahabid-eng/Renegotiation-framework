class RenegotiationInitiator:
    """
    Automated Renegotiation Initiation Decision module to determine whether 
    the Provider or the Customer initiates SLA renegotiation.
    """
    def __init__(self, alpha: float = 0.6, beta: float = 0.4, threshold: float = 0.50):
        self.alpha = alpha
        self.beta = beta
        self.threshold = threshold
        
        # Ensure constraint: α + β = 1
        if abs(self.alpha + self.beta - 1.0) > 1e-6:
            raise ValueError("alpha and beta must sum to 1")

    def compute_violation_severity(self, target: float, actual: float) -> float:
        """
        Computes the normalized deviation from the SLA target.
        Example: latency of 140ms versus a 100ms target gives a severity of 0.40.
        """
        if target == 0:
            return 0.0
        return abs(actual - target) / target

    def compute_trigger_score(self, violation_severity: float, normalized_repair_time: float) -> float:
        """
        Computes the Trigger Score using the formula:
        TriggerScore = αV + βT
        where V is the normalized violation severity and T is the normalized repair time.
        """
        return (self.alpha * violation_severity) + (self.beta * normalized_repair_time)

    def determine_initiator(self, target: float, actual: float, normalized_repair_time: float) -> dict:
        """
        Determines the initiator based on the computed Trigger Score.
        Returns a dictionary containing the initiator, trigger score, and severity.
        """
        v = self.compute_violation_severity(target, actual)
        trigger_score = self.compute_trigger_score(v, normalized_repair_time)

        if trigger_score < self.threshold:
            initiator = "Provider"
        else:
            initiator = "Customer"

        return {
            "initiator": initiator,
            "trigger_score": trigger_score,
            "violation_severity": v,
            "normalized_repair_time": normalized_repair_time,
            "threshold": self.threshold
        }
