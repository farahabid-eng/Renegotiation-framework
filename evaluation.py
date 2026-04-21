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

    def compute_sla_adjustments(self) -> Dict[str, float]:
        """
        Computes SLA adjustments by comparing initial violated SLA with the final agreed SLA.
        Returns detailed per-SLO adjustments (final minus initial).
        """
        return {
            "latency_adjustment_ms": round(self.final_sla.latency - self.initial_sla.latency, 2),
            "throughput_adjustment_req_s": round(self.final_sla.throughput - self.initial_sla.throughput, 2),
            "availability_adjustment_pct": round(self.final_sla.availability - self.initial_sla.availability, 4),
            "security_level_adjustment": self.final_sla.security_level - self.initial_sla.security_level,
            "failure_rate_adjustment_pct": round(self.final_sla.failure_rate - self.initial_sla.failure_rate, 4),
        }

    def evaluate_explanation_quality(self) -> int:
        """
        Evaluates explanation quality out of 10 across 3 dimensions: Syntactic, Structural, and Semantic.
        """
        assistant_messages = [m.get("content", "").lower() for m in self.messages if m.get("role") == "assistant"]
        
        if not assistant_messages:
            return 0
            
        score = 0
        combined_text = " ".join(assistant_messages)
        word_count = len(combined_text.split())
        
        # 1. Syntactic (Syntaxique) - up to 3 points
        # Evaluates logical flow and conjunctions used for reasoning.
        syntactic_keywords = ["because", "due to", "since", "therefore", "as a result", "so that", "thus"]
        if sum(1 for kw in syntactic_keywords if kw in combined_text) >= 2:
            score += 3
        elif any(kw in combined_text for kw in syntactic_keywords):
            score += 2
            
        # 2. Structural (Structurelle) - up to 3 points
        # Evaluates format such as bullet points and adequate explanation length.
        if "\n-" in combined_text or "\n*" in combined_text or word_count > 60:
            score += 3
        elif word_count > 30:
            score += 2
        else:
            score += 1
            
        # 3. Semantic (Sémantique) - up to 4 points
        # Evaluates presence of problem-domain context and negotiation metrics.
        semantic_keywords = ["latency", "throughput", "cost", "security", "availability", "temporary", "compensation", "resolution"]
        mentioned_semantics = [kw for kw in semantic_keywords if kw in combined_text]
        if len(mentioned_semantics) >= 4:
            score += 4
        elif len(mentioned_semantics) >= 2:
            score += 2
        else:
            score += 1
            
        return min(10, score)

    def generate_report(self) -> Dict[str, Any]:
        """
        Returns all evaluation metrics in a structured dictionary format.
        """
        return {
            "convergence_time_iterations": self.compute_convergence_time(),
            "constraint_satisfaction": self.evaluate_constraint_satisfaction(),
            "sla_adjustments": self.compute_sla_adjustments(),
            "client_satisfaction_score": self.client_satisfaction,
            "explanation_quality": self.evaluate_explanation_quality()
        }

    def generate_json_report(self) -> str:
        """
        Returns all evaluation metrics in a structured JSON formatted string.
        """
        return json.dumps(self.generate_report(), indent=4)
