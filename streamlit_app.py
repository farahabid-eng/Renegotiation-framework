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
    st.session_state.messages = []
if "current_sla" not in st.session_state:
    st.session_state.current_sla = initial_sla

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
        if "reasoning" in message:
            with st.expander("Show Internal Reasoning"):
                st.code(message["reasoning"])

# Chat Input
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
            
            # Rerun to update sidebar metrics
            st.rerun()

st.markdown("---")
st.header("📝 Evaluation & Completion")
st.write("When the negotiation is concluded, please rate your satisfaction to generate the evaluation report.")

client_satisfaction = st.slider("Client Satisfaction Score", min_value=1, max_value=10, value=8)
if st.button("Generate Evaluation Report"):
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
    st.json(st.session_state.evaluation_report)
