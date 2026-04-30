# agent/graph_builder.py
from langgraph.graph import StateGraph, START, END
from agent.state import JobState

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
        
        # --- ADD NODES (We will create these files next) ---
        # builder.add_node("ingest_cv", self.ingest_cv_node)
        # builder.add_node("search_linkedin", self.search_linkedin_node)
        # builder.add_node("tailor_resume", self.tailor_resume_node)
        
        # --- ADD EDGES ---
        # builder.add_edge(START, "ingest_cv")
        # builder.add_edge("ingest_cv", "search_linkedin")
        # builder.add_edge("search_linkedin", "tailor_resume")
        # builder.add_edge("tailor_resume", END)
        
        # Return the compiled, runnable graph
        return builder.compile()

    def run(self, inputs: dict):
        """The public method to start the job hunt."""
        print(f"Starting Job Hunt for: {inputs.get('job_title')}")
        
        # stream() lets us see the output of each node as it finishes
        for step in self.graph.stream(inputs):
            for node_name, state_update in step.items():
                print(f"Finished Node: {node_name}")

                print(state_update)
                
        return "Workflow Complete!"