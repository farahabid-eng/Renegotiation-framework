import json
from typing import List, Dict, Any
from models import SLA, ProviderConstraints

class NegotiationEvaluation:
    def __init__(self, initial_sla: SLA, final_sla: SLA, constraints: ProviderConstraints, messages: List[Dict[str, Any]], client_satisfaction: int):
        """
        Initializes the evaluation module.
        :param initial_sla: The initial SLA before negotiation.
        :param final_sla: The final agreed upon SLA.
        :param constraints: The provider constraints.
        :param messages: The conversation history (list of dictionaries with at least 'role' and 'content', plus optionally 'reasoning').
        :param client_satisfaction: Numerical rating from the client (e.g., 1-10).
        """
        self.initial_sla = initial_sla
        self.final_sla = final_sla
        self.constraints = constraints
        self.messages = messages
        self.client_satisfaction = client_satisfaction

    def compute_convergence_time(self) -> int:
        """
        Computes the convergence time.
        Defined as the total number of iterations (assistant messages or rounds) required to reach a final agreement.
        """
        return sum(1 for m in self.messages if m.get("role") == "assistant")

    def evaluate_constraint_satisfaction(self) -> bool:
        """
        Evaluates constraint satisfaction by checking if the final SLA respects predefined provider constraints.
        """
        # Check absolute constraints
        if self.final_sla.latency < self.constraints.min_latency:
            return False
        if self.final_sla.throughput > self.constraints.max_throughput:
            return False
        if self.final_sla.security_level < self.constraints.min_security_level:
            return False
        if self.final_sla.availability > self.constraints.max_availability:
            return False
        if self.final_sla.cost > self.constraints.max_total_cost:
            return False

        # Check logic constraint (QoS improvement requires cost increase)
        if not self.constraints.check_qos_improvement(self.initial_sla, self.final_sla):
            return False

        return True

    def compute_sla_improvement(self) -> Dict[str, float]:
        """
        Computes SLA improvement by comparing initial violated SLA with the final agreed SLA.
        Returns detailed per-SLO improvements. Positive means improvement.
        """
        return {
            "latency_reduction_ms": round(self.initial_sla.latency - self.final_sla.latency, 2),
            "throughput_increase_req_s": round(self.final_sla.throughput - self.initial_sla.throughput, 2),
            "availability_increase_pct": round(self.final_sla.availability - self.initial_sla.availability, 4),
            "security_level_increase": self.final_sla.security_level - self.initial_sla.security_level,
            "failure_rate_reduction_pct": round(self.initial_sla.failure_rate - self.final_sla.failure_rate, 4),
        }

    def evaluate_explanation_quality(self) -> bool:
        """
        Evaluates explanation quality by checking if the chatbot provides justifications in its responses.
        Uses a simple heuristic based on the presence of explanation keywords.
        """
        explanation_keywords = ["because", "due to", "since", "therefore", "as a result", "reason", "so that"]
        assistant_messages = [m.get("content", "").lower() for m in self.messages if m.get("role") == "assistant"]
        
        # If there are no assistant messages, it defaults to False
        if not assistant_messages:
            return False
            
        return any(
            any(keyword in msg for keyword in explanation_keywords) 
            for msg in assistant_messages
        )

    def generate_report(self) -> Dict[str, Any]:
        """
        Returns all evaluation metrics in a structured dictionary format.
        """
        return {
            "convergence_time_iterations": self.compute_convergence_time(),
            "constraint_satisfaction": self.evaluate_constraint_satisfaction(),
            "sla_improvement": self.compute_sla_improvement(),
            "client_satisfaction_score": self.client_satisfaction,
            "explanation_quality": self.evaluate_explanation_quality()
        }

    def generate_json_report(self) -> str:
        """
        Returns all evaluation metrics in a structured JSON formatted string.
        """
        return json.dumps(self.generate_report(), indent=4)
