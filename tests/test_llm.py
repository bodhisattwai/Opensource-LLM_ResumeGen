import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.llm_service import call_llm, is_ollama_running

if __name__ == "__main__":
    if not is_ollama_running():
        print("Ollama is not running. Start it with: ollama serve")
        sys.exit(1)

    prompt = "Explain Python in 2 lines"
    print(f"Prompt: {prompt}\n")

    response = call_llm(prompt)
    print(f"Response:\n{response}")
