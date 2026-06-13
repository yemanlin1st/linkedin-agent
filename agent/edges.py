from agent.state import AgentState
def after_verify(state: AgentState) -> str:
    if state.get("verify_passed"):
        return "human_approval"
    elif state.get("retry_count", 0) < 1:
        return "generate"
    else:
        return "end"

def after_approval(state: AgentState) -> str:
    status = state.get("approval_status", "")
    if status == "approved":
        return "post"
    elif status == "edit":
        return "generate"
    else:
        return "end"  # pending and skip both end