from models import SLA, ProviderConstraints
from agent import SLANegotiationAgent
from initial_data import initial_sla, provider_constraints

def test_user_scenario():
    agent = SLANegotiationAgent(initial_sla, provider_constraints)
    
    # Test 1: Aggressive request for low latency (70ms is min)
    print("Testing Aggressive request for 50ms latency...")
    reasoning, response, sla = agent.generate_proposal("I demand 50ms latency immediately!")
    print(reasoning)
    assert "Aggressive" in reasoning
    assert "Min Latency is 70.0ms" in reasoning
    assert sla.latency == 70.0
    print("Test 1 Passed\n")
    
    # Test 2: Cooperative request for throughput
    print("Testing Cooperative request for higher throughput...")
    reasoning, response, sla = agent.generate_proposal("We could benefit from 1200 req/s, what can you do?")
    print(reasoning)
    assert "Cooperative" in reasoning
    assert sla.throughput == 1200.0
    assert sla.cost > initial_sla.cost  # QoS improvement => cost increase
    print("Test 2 Passed\n")

    # Test 3: Constraint check for Security
    print("Testing Security Level decrease (Min is Level 3)...")
    reasoning, response, sla = agent.generate_proposal("We only need level 1 security.")
    print(reasoning)
    assert "Min Security Level is 3" in reasoning
    assert sla.security_level == 3
    print("Test 3 Passed\n")

if __name__ == "__main__":
    test_user_scenario()
