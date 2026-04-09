from dataclasses import dataclass

@dataclass(frozen=True)
class SLA:
    latency: float  # ms
    availability: float  # percentage
    throughput: float  # requests per second
    security_level: int  # 1-5 scale
    failure_rate: float  # percentage
    cost: float  # USD/month

    def __str__(self):
        return (f"Latency: {self.latency}ms, Availability: {self.availability}%, "
                f"Throughput: {self.throughput} req/s, Security: Level {self.security_level}, "
                f"Reliability (Failure Rate): {self.failure_rate}%, Cost: ${self.cost}")

@dataclass(frozen=True)
class ProviderConstraints:
    min_latency: float
    max_throughput: float
    min_security_level: int
    max_availability: float
    max_total_cost: float
    
    # Logic constraint: any QoS improvement must result in a cost increase.
    def check_qos_improvement(self, old_sla: SLA, new_sla: SLA) -> bool:
        # Check if any QoS metric improved
        improved = (new_sla.latency < old_sla.latency or 
                    new_sla.throughput > old_sla.throughput or 
                    new_sla.availability > old_sla.availability or
                    new_sla.security_level > old_sla.security_level or
                    new_sla.failure_rate < old_sla.failure_rate)
        
        if improved and new_sla.cost <= old_sla.cost:
            return False
        return True
