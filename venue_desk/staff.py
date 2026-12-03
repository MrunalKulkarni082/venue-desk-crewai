"""Staff assistant: one agent that answers internal questions by calling the venue tools.
This shows CrewAI tool use. The agent chooses which tool to call; the numbers still come from code."""
from crewai import Agent, Task, Crew

from .crew import get_llm
from .venue_tools import check_availability_tool, quote_tool, faq_tool


def ask_staff_assistant(question: str, today: str) -> str:
    agent = Agent(
        role="Venue operations assistant",
        goal="Answer staff questions about availability, prices and policies using the tools",
        backstory="You help the venue team. You always call a tool for availability, prices or "
                  "policies and never answer those from memory.",
        tools=[check_availability_tool, quote_tool, faq_tool],
        llm=get_llm(), allow_delegation=False, verbose=False, max_iter=6)
    task = Task(
        description=f"Today is {today}. Staff question: {question}\n"
                    "Space ids: main_hall, garden_terrace, board_room. Dates as YYYY-MM-DD.",
        expected_output="A short factual answer quoting the tool results", agent=agent)
    return str(Crew(agents=[agent], tasks=[task]).kickoff())
