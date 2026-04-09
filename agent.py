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
        prompt = self._build_prompt(client_message)
        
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

    def _build_prompt(self, client_message: str) -> str:
        return f"""
You are an intelligent SLA negotiation agent representing a cloud service provider.
Main Objective: Maximize client satisfaction while strictly enforcing provider constraints.

CURRENT STATE:
Current SLA: {self.current_sla}
Status: LATENCY VIOLATION (140ms vs 100ms objective).

PROVIDER CONSTRAINTS:
- Minimum Latency: 70ms
- Maximum Throughput: 1500 req/s
- Security Level: Minimum 3 (Scale 1-5), CANNOT decrease.
- Maximum Availability: 99.99%
- Maximum Total Cost: $1300
- Mandatory Rule: ANY improvement in QoS (lower latency, higher throughput, better security) MUST imply an increase in cost.

NEGOTIATION STRATEGIES:
- If behavior is Aggressive -> use Nash equilibrium strategy.
- If behavior is Cooperative -> use Pareto efficiency strategy.
- If behavior is Balanced -> use Nash bargaining strategy.
- If behavior is Uncertain -> use Heuristic negotiation strategy.

CLIENT INPUT: "{client_message}"

TASKS:
1. Analyze behavior and select strategy.
2. Generate a new SLA offer that respects ALL constraints.
3. If they demand something impossible, politely reject and offer the closest valid alternative.
4. IMPORTANT: Resolving the latency violation (moving from 140ms back towards 100ms or lower) is a priority, but REQUIRES a cost increase.

OUTPUT FORMAT (MANDATORY):
REASONING: [Internal thoughts]
BEHAVIOR: [Aggressive/Cooperative/Balanced/Uncertain]
STRATEGY: [Nash/Pareto/Nash Bargaining/Heuristic]
NEW_SLA: {{"latency": float, "throughput": float, "availability": float, "security_level": int, "failure_rate": float, "cost": float}}
MESSAGE: [Response to client]
"""

    def _parse_llm_response(self, text: str) -> Tuple[str, str, SLA]:
        try:
            # Extract sections using regex with better resilience
            reasoning_match = re.search(r"REASONING:\s*(.*?)(?=\n[A-Z_]+:|$)", text, re.S)
            behavior_match = re.search(r"BEHAVIOR:\s*(.*?)(?=\n[A-Z_]+:|$)", text)
            strategy_match = re.search(r"STRATEGY:\s*(.*?)(?=\n[A-Z_]+:|$)", text)
            
            # More robust JSON extraction (handles comments and potential whitespace)
            sla_match = re.search(r"NEW_SLA:\s*(\{.*?\})", text, re.S)
            
            message_match = re.search(r"MESSAGE:\s*(.*?)$", text, re.S)
            
            reasoning = reasoning_match.group(1).strip() if reasoning_match else "No reasoning provided."
            behavior = behavior_match.group(1).strip() if behavior_match else "Uncertain"
            strategy = strategy_match.group(1).strip() if strategy_match else "Heuristic"
            message = message_match.group(1).strip() if message_match else "I have reviewed your request."

            # Clean JSON string (remove potential python comments #)
            sla_json_str = sla_match.group(1) if sla_match else "{}"
            sla_json_str = re.sub(r"#.*$", "", sla_json_str, flags=re.M) # Remove comments
            
            try:
                sla_data = json.loads(sla_json_str)
            except json.JSONDecodeError:
                # Fallback: very basic manual parse if JSON is slightly malformed
                sla_data = {}
                for key in ["latency", "throughput", "availability", "security_level", "failure_rate", "cost"]:
                    val_match = re.search(rf'"{key}"\s*:\s*([\d\.]+)', sla_json_str)
                    if val_match:
                        sla_data[key] = float(val_match.group(1))

            brain_name = "Mistral" if self.mistral_key else "Gemini"
            full_reasoning = f"Brain: {brain_name}\nBehavior: {behavior}\nStrategy: {strategy}\nDetails: {reasoning}"
            
            # Ensure all keys exist in sla_data with defaults from current_sla
            defaults = {
                "latency": self.current_sla.latency,
                "throughput": self.current_sla.throughput,
                "availability": self.session_current_sla.availability if hasattr(self, 'session_current_sla') else self.current_sla.availability,
                "security_level": self.current_sla.security_level,
                "failure_rate": self.current_sla.failure_rate,
                "cost": self.current_sla.cost
            }
            
            final_data = {k: sla_data.get(k, defaults[k]) for k in defaults}
            new_sla = SLA(**final_data)
            return full_reasoning, message, new_sla
            
        except Exception as e:
            return f"Parsing Error: {str(e)}\nRaw Response: {text}", "I've processed your request but had trouble formatting the response.", self.current_sla
