"""Beginner LangChain agent with a deterministic IT policy tool."""
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from policy import lookup_policy

load_dotenv()

@tool
def get_company_policy(topic: str) -> str:
    """Look up a fictional company policy by topic: password_reset, vpn, or equipment."""
    return lookup_policy(topic)

def build_agent():
    model = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), temperature=0)
    return create_agent(
        model=model,
        tools=[get_company_policy],
        system_prompt=(
            "You are an internal IT support assistant. For questions about company "
            "policies, call get_company_policy before answering. Never invent company "
            "policies. If no policy is found, direct the user to the IT service desk."
        ),
    )

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY in a local .env file.")
    agent = build_agent()
    result = agent.invoke({"messages": [{"role": "user", "content": "How do I reset my password?"}]})
    print(result["messages"][-1].content)
