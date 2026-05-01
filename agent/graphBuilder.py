from functools import partial
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

# Import the State
from agent.state import JobState

# Import all the external worker nodes we built
from agent.nodes.ingest_node import ingest_cv_node
from agent.nodes.search_node import search_linkedin_node
from agent.nodes.select_node import select_job_node
from agent.nodes.tailor_node import tailor_resume_node
from agent.nodes.review import review_node

# --- 1. THE ROUTER FUNCTION ---
def route_after_review(state: JobState):
    """Decides where to go based on human feedback."""
    feedback = state.get("human_feedback", "").strip().upper()
    iterations = state.get("iterations", 0)
    
    if feedback == "APPROVED":
        print("🧭 ROUTER: Moving to END.")
        return "end"
    elif iterations >= 3:
        print("🧭 ROUTER: Max iterations (3) reached. Forcing END to save credits.")
        return "end"
    else:
        print(f"🧭 ROUTER: Looping back to tailor (Attempt {iterations + 1}/3).")
        return "rewrite"

# --- 2. THE AGENT CLASS ---
class JobHuntingAgent:
    def __init__(self, llm_model, apify_key):
        """Initialize the agent with credentials and build the graph."""
        self.llm = llm_model
        self.apify_key = apify_key
        
        # We compile the graph immediately when the class is instantiated
        self.graph = self._build_graph()

    def _build_graph(self):
        """This method constructs the nodes and edges."""
        builder = StateGraph(JobState)
        
        # --- ADD NODES ---
        builder.add_node("ingest_cv", ingest_cv_node)
        builder.add_node("search_linkedin", search_linkedin_node)
        builder.add_node("select_job", select_job_node)
        
        # Inject the LLM into the tailor node
        tailor_with_llm = partial(tailor_resume_node, llm=self.llm)
        builder.add_node("tailor_resume", tailor_with_llm)
        
        # Add the human review node
        builder.add_node("review", review_node)
        
        # --- ADD EDGES ---
        builder.add_edge(START, "ingest_cv")
        builder.add_edge("ingest_cv", "search_linkedin")
        builder.add_edge("search_linkedin", "select_job")
        builder.add_edge("select_job", "tailor_resume")
        builder.add_edge("tailor_resume", "review")
        
        # --- ADD CONDITIONAL LOOP ---
        builder.add_conditional_edges(
            "review",
            route_after_review,
            {
                "rewrite": "tailor_resume",
                "end": END
            }
        )
        
        # --- COMPILE WITH MEMORY ---
        memory = MemorySaver()
        return builder.compile(
            checkpointer=memory, 
            interrupt_before=["select_job", "review"]
        )
