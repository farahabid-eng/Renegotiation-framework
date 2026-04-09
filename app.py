from initial_data import initial_sla, provider_constraints
from agent import SLANegotiationAgent
from models import SLA

def main():
    agent = SLANegotiationAgent(initial_sla, provider_constraints)
    
    print("\033[1;34m=== Intelligent SLA Negotiation Agent (LLM Powered) ===\033[0m")
    if not agent.mistral_key and not agent.google_key:
        print("\033[1;31mWARNING: No LLM API keys found in .env file (Mistral or Google).\033[0m")
        print("Please add MISTRAL_API_KEY or GOOGLE_API_KEY to the .env file.\n")
    
    print(f"Current Agreement status: \033[1;31mVIOLATION DETECTED\033[0m")
    print(f"Current SLA:\n{initial_sla}\n")
    
    print("Provider Constraints Summary:")
    print(f" - Min Latency: {provider_constraints.min_latency}ms")
    print(f" - Max Total Cost: ${provider_constraints.max_total_cost}")
    print("Type 'exit' to end the negotiation.\n")
    
    current_state = initial_sla
    
    while True:
        try:
            user_input = input("\033[1;32mClient:\033[0m ")
            if user_input.lower() in ["exit", "quit"]:
                break
            
            if not user_input.strip():
                continue

            # Update agent with current state in case it changed in previous turn
            agent.current_sla = current_state
            
            reasoning, message, new_sla = agent.generate_proposal(user_input)
            
            print("\n\033[1;33m[INTERNAL REASONING]\033[0m")
            print(reasoning)
            print("\033[1;33m--------------------\033[0m\n")
            
            print(f"\033[1;36mAgent:\033[0m {message}\n")
            
            # For testing purposes, we automatically accept the agent's proposal to update state
            current_state = new_sla
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
