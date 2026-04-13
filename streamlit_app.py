import streamlit as st
from initial_data import initial_sla, provider_constraints
from agent import SLANegotiationAgent
from models import SLA
from evaluation import NegotiationEvaluation

# Page configuration
st.set_page_config(page_title="SLA Negotiation Agent", page_icon="🤝", layout="wide")

st.title("🤝 Intelligent SLA Negotiation Agent")
st.markdown("---")

# Initialize Session State
if "agent" not in st.session_state:
    st.session_state.agent = SLANegotiationAgent(initial_sla, provider_constraints)
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant", 
            "content": "Hello! I am your SLA Negotiation Agent. I noticed there is a service violation. Could you please specify your SLA preferences or constraints so we can negotiate a new agreement?",
            "reasoning": None
        }
    ]
if "current_sla" not in st.session_state:
    st.session_state.current_sla = initial_sla
if "negotiation_agreed" not in st.session_state:
    st.session_state.negotiation_agreed = False

# Sidebar for Metrics
with st.sidebar:
    st.header("📊 Service Metrics")
    
    # Check for violation
    latency_violation = st.session_state.current_sla.latency > 100.0
    
    if latency_violation:
        st.error(f"⚠️ SLO VIOLATION: Latency is {st.session_state.current_sla.latency}ms")
    else:
        st.success("✅ SLA Compliant")

    st.subheader("Current Agreement")
    st.metric("Latency", f"{st.session_state.current_sla.latency}ms", 
              delta=f"{st.session_state.current_sla.latency - 100:.1f}ms", delta_color="inverse")
    st.metric("Throughput", f"{st.session_state.current_sla.throughput} req/s")
    st.metric("Cost", f"${st.session_state.current_sla.cost}/mo")
    st.metric("Security", f"Level {st.session_state.current_sla.security_level}")
    st.metric("Availability", f"{st.session_state.current_sla.availability}%")

    st.markdown("---")
    st.subheader("Provider Constraints")
    st.info(f"""
    - **Min Latency**: {provider_constraints.min_latency}ms
    - **Max Cost**: ${provider_constraints.max_total_cost}
    - **Min Security**: Level {provider_constraints.min_security_level}
    """)

# Main Chat Interface
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("reasoning"):
            with st.expander("Show Internal Reasoning"):
                st.code(message["reasoning"])

# Chat Input
if not st.session_state.negotiation_agreed:
    if prompt := st.chat_input("Negotiate with the provider..."):
        # Add user message to state
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Agent is reasoning..."):
                # Update agent state
                st.session_state.agent.current_sla = st.session_state.current_sla
                
                reasoning, response, new_sla = st.session_state.agent.generate_proposal(prompt)
                
                st.markdown(response)
                with st.expander("Show Internal Reasoning"):
                    st.code(reasoning)
                
                # Update history and state
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": response, 
                    "reasoning": reasoning
                })
                st.session_state.current_sla = new_sla
            
# Negotiation agreement logic
if len(st.session_state.messages) > 1 and not st.session_state.negotiation_agreed:
    st.markdown("---")
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("✅ I Agree & Accept Custom SLA", type="primary"):
            st.session_state.negotiation_agreed = True
            st.session_state.messages.append({"role": "user", "content": "I agree to these terms."})
            st.session_state.messages.append({"role": "assistant", "content": "Excellent! I'm glad we could reach an agreement. Before we conclude, could you please rate your satisfaction with this negotiation using the slider below?"})
            st.rerun()

if st.session_state.negotiation_agreed:
    st.markdown("---")
    st.subheader("📝 Rate Your Satisfaction")
    
    client_satisfaction = st.slider("Please rate your experience (1 = Very Dissatisfied, 10 = Very Satisfied)", min_value=1, max_value=10, value=8)
    if st.button("Submit Rating & Generate Evaluation Report"):
        eval_module = NegotiationEvaluation(
            initial_sla=initial_sla,
            final_sla=st.session_state.current_sla,
            constraints=provider_constraints,
            messages=st.session_state.messages,
            client_satisfaction=client_satisfaction
        )
        report_json = eval_module.generate_report()
        st.session_state.evaluation_report = report_json

    if "evaluation_report" in st.session_state:
        st.success("✅ Evaluation Complete!")
        
        rep = st.session_state.evaluation_report
        
        st.subheader("📊 Final Evaluation Report")
        
        # Format general metrics as a table
        general_data = {
            "Metric": ["Convergence Time (Rounds)", "Constraints Satisfied", "Client Satisfaction Score", "Explanation Quality (Justified)"],
            "Value": [
                rep["convergence_time_iterations"],
                "Yes" if rep["constraint_satisfaction"] else "No",
                f"{rep['client_satisfaction_score']} / 10",
                "Yes" if rep["explanation_quality"] else "No"
            ]
        }
        st.table(general_data)
        
        st.subheader("📈 SLA Improvements")
        sla_imp = rep["sla_improvement"]
        improvement_data = {
            "SLO Metric": ["Latency Reduction", "Throughput Increase", "Availability Increase", "Security Level Increase", "Failure Rate Reduction"],
            "Improvement": [
                f"{sla_imp['latency_reduction_ms']} ms",
                f"{sla_imp['throughput_increase_req_s']} req/s",
                f"{sla_imp['availability_increase_pct']} %",
                f"+ {sla_imp['security_level_increase']} Levels",
                f"{sla_imp['failure_rate_reduction_pct']} %"
            ]
        }
        st.table(improvement_data)
