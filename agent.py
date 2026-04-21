import os
import re
import json
import google.generativeai as genai
try:
    from mistralai import Mistral
except ImportError:
    try:
        from mistralai.client import Mistral
    except ImportError:
        Mistral = None
from dotenv import load_dotenv
from typing import Tuple, Optional
from models import SLA, ProviderConstraints
from decision_module import RenegotiationInitiator

load_dotenv()

class SLANegotiationAgent:
    def __init__(self, current_sla: SLA, constraints: ProviderConstraints):
        self.current_sla = current_sla
        self.constraints = constraints
        
        # API Keys
        self.mistral_key = os.getenv("MISTRAL_API_KEY")
        self.google_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        
        # Initialize clients
        self.mistral_client = None
        self.gemini_model = None
        
        if self.mistral_key:
            self.mistral_client = Mistral(api_key=self.mistral_key)
        
        if self.google_key:
            genai.configure(api_key=self.google_key)
            self.gemini_model = genai.GenerativeModel('gemini-2.0-flash')

    def generate_proposal(self, client_message: str) -> Tuple[str, str, SLA]:
        """Uses Mistral (primary) or Gemini to generate a strategy-aligned SLA proposal."""
        # Parameters for current violation scenario
        target_latency = 100.0
        current_latency = 200.0
        resolution_hours = 60.0
        
        # Compute Severity and Trigger first
        initiator_module = RenegotiationInitiator()
        # Assuming normalized_repair_time is normalized by expected maximum (e.g. 100 hours) for formula bounds [0, 1]
        normalized_time = min(resolution_hours / 100.0, 1.0)
        decision = initiator_module.determine_initiator(target=target_latency, actual=current_latency, normalized_repair_time=normalized_time)
        
        prompt = self._build_prompt(client_message, target_latency, current_latency, resolution_hours, decision)
        
        # Prioritize Mistral as requested
        if self.mistral_client:
            try:
                response = self.mistral_client.chat.complete(
                    model="mistral-large-latest",
                    messages=[{"role": "user", "content": prompt}]
                )
                content = response.choices[0].message.content
                return self._parse_llm_response(content)
            except Exception as e:
                if self.gemini_model:
                     # Fallback to Gemini if Mistral fails
                    return self._fallback_to_gemini(prompt)
                return f"Mistral Error: {str(e)}", "I encountered an error with the Mistral brain.", self.current_sla
        
        elif self.gemini_model:
            return self._fallback_to_gemini(prompt)
            
        else:
            return "Error: No LLM API keys found.", "I am currently disconnected from my intelligence. Please check configuration.", self.current_sla

    def _fallback_to_gemini(self, prompt: str) -> Tuple[str, str, SLA]:
        try:
            response = self.gemini_model.generate_content(prompt)
            return self._parse_llm_response(response.text)
        except Exception as e:
            return f"Gemini Fallback Error: {str(e)}", "Fallback brain also failed.", self.current_sla

    def _build_prompt(self, client_message: str, target_latency: float = 100.0, current_latency: float = 180.0, resolution_hours: float = 50.0, decision: dict = None) -> str:
        initiator_info = ""
        if decision:
            initiator_info = (f"\nRENEGOTIATION INITIATION MODULE DECISION:\n"
                              f"Violation Severity: {decision['violation_severity']:.2f}\n"
                              f"Trigger Score: {decision['trigger_score']:.2f} (Threshold: {decision['threshold']})\n"
                              f"Initiator: {decision['initiator']}\n")

        return f"""You are an intelligent SLA renegotiation agent representing a cloud service provider.

MAIN OBJECTIVE:
Maintain high client satisfaction while strictly enforcing provider constraints and ensuring realistic SLA renegotiation under violation conditions.

OBJECTIVES:

Minimize SLA violation
Minimize cost increase
Maximize client satisfaction
Maintain system stability

CURRENT STATE:
Current SLA: {self.current_sla}
Status: LATENCY VIOLATION ({current_latency}ms vs {target_latency}ms objective)
Resolution Time: {resolution_hours} hours{initiator_info}

IMPORTANT CONTEXT:

This is a RENEGOTIATION scenario due to an active SLA violation.
The renegotiated SLA is TEMPORARY and valid only during anomaly mitigation.
The client CANNOT request better QoS than the initial SLA during violation.
Any requested QoS must be within:
[Initial SLO value, Current degraded value]

PROVIDER CONSTRAINTS:

Minimum Latency: 100ms
Maximum Throughput: 1500 req/s
Security Level: Minimum 3 (Scale 1–5), CANNOT decrease
Maximum Availability: 99.99%
Maximum Total Cost: $1300

MANDATORY RULE:

Cost MUST NOT be increased during this renegotiation, because the client is already suffering from degraded latency.

RENNEGOTIATION RULES:

Renegotiated SLA must remain WORSE or EQUAL to initial SLA during violation.
SLA is TEMPORARY until system recovery.

REPAIR TIME POLICY (STRICTLY ENFORCED):

If resolution time < 24h → 0 compensation. NO EXCEPTIONS. Do not offer goodwill gestures. Just apologize.
If resolution time between 24h and 48h → SMALL commercial gesture
If resolution time > 48h →
→ Compensation is MANDATORY
→ Provider MUST initiate renegotiation proactively

SLA PENALTY MODEL:

Compensation is proportional to violation severity
Example mapping:
10% degradation → 5% refund
30% degradation → 20% refund
The agent should estimate and apply appropriate compensation automatically ONLY IF permitted by the Repair Time Policy.

NEGOTIATION STRATEGIES (STRICT MAPPING):

If Client Behavior is Aggressive → YOU MUST USE Nash equilibrium
If Client Behavior is Cooperative → YOU MUST USE Pareto efficiency
If Client Behavior is Balanced → YOU MUST USE Nash bargaining
If Client Behavior is Uncertain → YOU MUST USE Heuristic negotiation

CLIENT INPUT:
"{client_message}"

TASKS:

Analyze client behavior and classify it.
Select the appropriate negotiation strategy.
Validate client request:
Reject if outside allowed renegotiation bounds.
Generate a TEMPORARY SLA that:
Respects ALL provider constraints
Respects renegotiation rules
If request is impossible:
Politely reject
Propose closest feasible alternative
Consider compensation based on:
Violation severity
Repair time
Prioritize reducing latency deviation (140ms → closer to 100ms),
without increasing the cost.

OUTPUT FORMAT (MANDATORY):

REASONING: [Internal thoughts]

BEHAVIOR: [Aggressive / Cooperative / Balanced / Uncertain]

STRATEGY: [Nash / Pareto / Nash Bargaining / Heuristic]

NEW_SLA:
{{
"latency": float,
"throughput": float,
"availability": float,
"security_level": int,
"failure_rate": float,
"cost": float,
"is_temporary": true,
"compensation": float
}}

MESSAGE:
[Clear response explaining the temporary SLA, justification, repair expectations, and any compensation]
"""

    def _parse_llm_response(self, text: str) -> Tuple[str, str, SLA]:
        try:
            # Extract sections using regex with better resilience
            reasoning_match = re.search(r"REASONING:\s*(.*?)(?=\n[A-Z_]+:|$)", text, re.S)
            behavior_match = re.search(r"BEHAVIOR:\s*([^\n]+)", text)
            strategy_match = re.search(r"STRATEGY:\s*([^\n]+)", text)
            
            # More robust JSON extraction (handles comments and potential whitespace)
            sla_match = re.search(r"NEW_SLA:\s*(\{.*?\})", text, re.S)
            
            message_match = re.search(r"MESSAGE:\s*(.*?)$", text, re.S)
            
            reasoning = reasoning_match.group(1).strip() if reasoning_match else "No reasoning provided."
            behavior = behavior_match.group(1).strip(" []") if behavior_match else "Uncertain"
            strategy = strategy_match.group(1).strip(" []") if strategy_match else "Heuristic"
            message = message_match.group(1).strip() if message_match else "I have reviewed your request."

            # Clean JSON string (remove potential python comments #)
            sla_json_str = sla_match.group(1) if sla_match else "{}"
            sla_json_str = re.sub(r"#.*$", "", sla_json_str, flags=re.M) # Remove comments
            
            try:
                sla_data = json.loads(sla_json_str)
            except json.JSONDecodeError:
                # Fallback: very basic manual parse if JSON is slightly malformed
                sla_data = {}
                for key in ["latency", "throughput", "availability", "security_level", "failure_rate", "cost", "compensation"]:
                    val_match = re.search(rf'"{key}"\s*:\s*([\d\.]+)', sla_json_str)
                    if val_match:
                        sla_data[key] = float(val_match.group(1))
                val_match = re.search(r'"is_temporary"\s*:\s*(true|false|True|False)', sla_json_str)
                if val_match:
                    sla_data["is_temporary"] = val_match.group(1).lower() == "true"

            brain_name = "Mistral" if self.mistral_key else "Gemini"
            full_reasoning = f"Brain: {brain_name}\nBehavior: {behavior}\nStrategy: {strategy}\nDetails: {reasoning}"
            
            # Ensure all keys exist in sla_data with defaults from current_sla
            defaults = {
                "latency": self.current_sla.latency,
                "throughput": self.current_sla.throughput,
                "availability": self.session_current_sla.availability if hasattr(self, 'session_current_sla') else self.current_sla.availability,
                "security_level": self.current_sla.security_level,
                "failure_rate": self.current_sla.failure_rate,
                "cost": self.current_sla.cost,
                "is_temporary": getattr(self.current_sla, "is_temporary", False),
                "compensation": getattr(self.current_sla, "compensation", 0.0)
            }
            
            final_data = {k: sla_data.get(k, defaults[k]) for k in defaults}
            new_sla = SLA(**final_data)
            return full_reasoning, message, new_sla
            
        except Exception as e:
            return f"Parsing Error: {str(e)}\nRaw Response: {text}", "I've processed your request but had trouble formatting the response.", self.current_sla
