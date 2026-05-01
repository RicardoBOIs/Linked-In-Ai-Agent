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

    def run(self, inputs: dict):
        """The public method to start the job hunt with Human-in-the-Loop."""
        print(f"🚀 Starting Job Hunt for: {inputs.get('job_title')}")
        
        config = {"configurable": {"thread_id": "job_hunt_001"}}
        
        # Run until the first interrupt (select_job)
        for step in self.graph.stream(inputs, config=config):
            pass
        
        # ── Handle select_job interrupt ──────────────────────────────────
        snapshot = self.graph.get_state(config)
        if snapshot.next and snapshot.next[0] == "select_job":
            # The select_job node will run and prompt the user interactively
            # Just resume the graph to let the node execute
            for step in self.graph.stream(None, config=config):
                pass
            snapshot = self.graph.get_state(config)
                
        # ── Handle review interrupt (HITL loop) ─────────────────────────
        while snapshot.next and snapshot.next[0] == "review":
            print("\n" + "="*50)
            print("GRAPH PAUSED: HUMAN REVIEW REQUIRED")
            print("="*50)
            
            tailored_cvs = snapshot.values.get("tailored_cvs", [])
            if tailored_cvs:
                latest_cv = tailored_cvs[-1]
                print(f"🎯 Target Company: {latest_cv['company']}")
                print(f"💼 Target Title: {latest_cv['job_title']}")
                print("-" * 20)
                print(f"{latest_cv['tailored_content']}\n")
                
            print("-" * 50)
            user_input = input("Type 'APPROVED' if good, OR type your feedback to rewrite: ")
            
            self.graph.update_state(config, {"human_feedback": user_input})
            
            print("\n Resuming graph...")
            for step in self.graph.stream(None, config=config):
                pass
            
            snapshot = self.graph.get_state(config)

        print("\n🎉 Workflow Complete!")
        return snapshot.values