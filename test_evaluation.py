from evaluation import NegotiationEvaluation
from models import SLA, ProviderConstraints

def test_evaluation():
    initial_sla = SLA(latency=140.0, availability=99.9, throughput=1000.0, security_level=3, failure_rate=0.5, cost=1000.0)
    final_sla = SLA(latency=90.0, availability=99.9, throughput=1000.0, security_level=3, failure_rate=0.5, cost=1100.0)
    constraints = ProviderConstraints(
        min_latency=70.0, max_throughput=1500.0, min_security_level=3, max_availability=99.99, max_total_cost=1300.0
    )
    
    messages = [
        {"role": "user", "content": "I need lower latency."},
        {"role": "assistant", "content": "I can lower latency to 90ms because it is possible, but cost increases."},
        {"role": "user", "content": "I agree."}
    ]
    
    eval_module = NegotiationEvaluation(
        initial_sla=initial_sla,
        final_sla=final_sla,
        constraints=constraints,
        messages=messages,
        client_satisfaction=8
    )
    
    report = eval_module.generate_report()
    
    print("Testing Convergence Time...")
    assert report["convergence_time_iterations"] == 1, f"Expected 1, got {report['convergence_time_iterations']}"
    
    print("Testing Constraint Satisfaction...")
    assert report["constraint_satisfaction"] == True
    
    print("Testing SLA Improvement...")
    assert report["sla_improvement"]["latency_reduction_ms"] == 50.0
    
    print("Testing Explanation Quality...")
    assert report["explanation_quality"] == True
    
    print("All Evaluation Module Tests Passed!")
    print(eval_module.generate_json_report())

if __name__ == "__main__":
    test_evaluation()
