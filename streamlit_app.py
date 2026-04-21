import streamlit as st
from initial_data import initial_sla, provider_constraints
from agent import SLANegotiationAgent
from models import SLA
from evaluation import NegotiationEvaluation
from decision_module import RenegotiationInitiator

# Page configuration
st.set_page_config(page_title="SLA Negotiation Agent", page_icon="🤝", layout="wide")

st.title("🤝 Intelligent SLA Negotiation Agent")
st.markdown("---")

# Initialize Session State
if "agent" not in st.session_state:
    st.session_state.agent = SLANegotiationAgent(initial_sla, provider_constraints)
if "current_sla" not in st.session_state:
    st.session_state.current_sla = initial_sla

if "messages" not in st.session_state:
    initiator_module = RenegotiationInitiator()
    target_latency = 100.0
    current_latency = st.session_state.current_sla.latency
    resolution_hours = 60.0
    normalized_time = min(resolution_hours / 100.0, 1.0)
    decision = initiator_module.determine_initiator(target_latency, current_latency, normalized_time)
    
    if decision["initiator"] == "Provider":
        init_msg = f"Hello! I am your SLA Negotiation Agent. I am proactively initiating this renegotiation due to a service violation (Trigger Score: {decision['trigger_score']:.2f}). Could you please specify your SLA preferences?"
        st.session_state.messages = [
            {
                "role": "assistant", 
                "content": init_msg,
                "reasoning": f"Computed Trigger Score is {decision['trigger_score']:.2f} \nInitiator determined as: {decision['initiator']}"
            }
        ]
    else:
        v, t, score = decision['violation_severity'], decision['normalized_repair_time'], decision['trigger_score']
        st.session_state.messages = [
            {
                "role": "assistant", 
                "content": None,
                "reasoning": f"Violation Severity (V) = {v:.2f}\nNormalized Repair Time (T) = {t:.2f}\nTrigger Score (0.6*V + 0.4*T) = {score:.2f}\n\nSince Trigger Score {score:.2f} >= {decision['threshold']}, the CUSTOMER must initiate the conversation.\nAwaiting client input..."
            }
        ]
if "negotiation_agreed" not in st.session_state:
    st.session_state.negotiation_agreed = False

# Sidebar for Metrics
with st.sidebar:
    st.header("📊 Service Metrics")
    
    # Check for violation
    latency_violation = st.session_state.current_sla.latency > 100.0
    
    if latency_violation:
        st.error(f"⚠️ SLO VIOLATION: Latency is {st.session_state.current_sla.latency}ms\n\n**Resolution Time**: 60h")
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
    
    st.markdown("---")
    st.subheader("⏱️ Repair Time Policy")
    st.warning("""
    - If resolution time **< 24h** → NO compensation
    - If resolution time **between 24h & 48h** → SMALL commercial gesture
    - If resolution time **> 48h** → Compensation is MANDATORY
    """)

# Main Chat Interface
for message in st.session_state.messages:
    if message["content"] is None:
        if message.get("reasoning"):
            with st.expander("🤖 System: Trigger Score Calculation (Awaiting Customer)"):
                st.code(message["reasoning"])
        continue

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
            "Metric": ["Convergence Time (Rounds)", "Constraints Satisfied", "Client Satisfaction Score", "Explanation Quality Score"],
            "Value": [
                rep["convergence_time_iterations"],
                "Yes" if rep["constraint_satisfaction"] else "No",
                f"{rep['client_satisfaction_score']} / 10",
                f"{rep['explanation_quality']} / 10"
            ]
        }
        st.table(general_data)
        
        st.subheader("📋 SLA Adjustments")
        sla_adj = rep["sla_adjustments"]
        adjustment_data = {
            "SLO Metric": ["Latency", "Throughput", "Availability", "Security Level", "Failure Rate"],
            "Adjustment": [
                f"{sla_adj['latency_adjustment_ms']:+.1f} ms",
                f"{sla_adj['throughput_adjustment_req_s']:+.1f} req/s",
                f"{sla_adj['availability_adjustment_pct']:+.4f} %",
                f"{sla_adj['security_level_adjustment']:+d} Levels",
                f"{sla_adj['failure_rate_adjustment_pct']:+.4f} %"
            ]
        }
        st.table(adjustment_data)
