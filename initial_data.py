from models import SLA, ProviderConstraints

# Initial SLA as provided by the user
initial_sla = SLA(
    latency=140.0,
    availability=99.9,
    throughput=1000.0,
    security_level=3,
    failure_rate=0.5,
    cost=1000.0
)

# Provider Constraints as provided by the user
provider_constraints = ProviderConstraints(
    min_latency=70.0,
    max_throughput=1500.0,
    min_security_level=3,
    max_availability=99.99,
    max_total_cost=1300.0
)
