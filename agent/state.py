from typing import TypedDict, Optional

class AgentState(TypedDict):
    # input
    topic:              Optional[str]
    schedule_run:       bool

    # scraping
    scraped_articles:   list[dict]
    ranked_articles:    list[dict]

    # generation
    draft_post:         Optional[str]
    retry_count:        int

    # verification
    verify_passed:      bool
    verify_feedback:    Optional[str]

    # human approval
    session_id:         Optional[str]
    approval_status:    Optional[str]
    edit_instruction:   Optional[str]

    # output
    posted_url:         Optional[str]
    token_cost:         float
    error:              Optional[str]