import logging
import uuid
from pprint import pprint
from graph.graph import configure_graph

logging = logging.getLogger(__name__)

def main():
    #pull and configure graph

    try:
        graph = configure_graph()
        run_id = str(uuid.uuid4())
        g = graph.invoke(
            {
                "id": run_id,
                "messages": []
            }
        )
        print("\n\n new stuff: \n\n")
        pprint(g)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logging.error(f"Error: {str(e)}")

main()


    
    
