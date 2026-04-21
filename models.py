from dataclasses import dataclass

@dataclass(frozen=True)
class SLA:
    latency: float  # ms
    availability: float  # percentage
    throughput: float  # requests per second
    security_level: int  # 1-5 scale
    failure_rate: float  # percentage
    cost: float  # USD/month
    is_temporary: bool = False
    compensation: float = 0.0

    def __str__(self):
        base = (f"Latency: {self.latency}ms, Availability: {self.availability}%, "
                f"Throughput: {self.throughput} req/s, Security: Level {self.security_level}, "
                f"Reliability (Failure Rate): {self.failure_rate}%, Cost: ${self.cost}")
        if self.is_temporary or self.compensation > 0:
            base += f", Temporary: {self.is_temporary}, Compensation: ${self.compensation}"
        return base

@dataclass(frozen=True)
class ProviderConstraints:
    min_latency: float
    max_throughput: float
    min_security_level: int
    max_availability: float
    max_total_cost: float
    
    # Logic constraint: during violation renegotiation, cost MUST NOT increase
    def check_qos_improvement(self, old_sla: SLA, new_sla: SLA) -> bool:
        if new_sla.cost > old_sla.cost:
            return False
        return True
