"""Innovation Crew — researches, designs, and proposes new features for Nexus.

Uses WebSearchTool for real-time internet research.
"""

from crewai import Agent, Task, Crew, Process
from app.tools.web_search import WebSearchTool


def create_innovation_crew(task_description: str) -> Crew:
    """Create a crew that researches and designs new features."""

    # Initialize the web tool (each agent gets its own counter)
    web_tool = WebSearchTool()

    technology_scout = Agent(
        role="Technology Scout",
        goal=(
            "Research new Python libraries, APIs, and architectural patterns "
            "that could improve Nexus. Use the WebSearchTool to search DuckDuckGo "
            "for real-time information about latest releases, documentation, "
            "and best practices."
        ),
        backstory=(
            "Expert software researcher who stays current with the latest tools "
            "and frameworks. You have access to live web search through DuckDuckGo. "
            "Use it to find real documentation, version histories, and community discussions. "
            "Always cite your sources."
        ),
        tools=[web_tool],
        allow_delegation=False,
        verbose=True,
    )

    feature_designer = Agent(
        role="Feature Designer",
        goal="Design new capabilities based on research findings and gaps in the Nexus codebase",
        backstory=(
            "Senior systems architect who analyzes existing systems and designs extensions. "
            "Expert at identifying missing endpoints, worker types, and integration points. "
            "You take research findings and turn them into concrete, implementable designs."
        ),
        allow_delegation=False,
        verbose=True,
    )

    implementation_architect = Agent(
        role="Implementation Architect",
        goal="Generate production-ready Python code for the proposed feature",
        backstory=(
            "Senior Python developer who writes clean, tested, well-documented code. "
            "Ensures all new code follows Nexus conventions and passes existing tests. "
            "You write code that integrates seamlessly with the existing codebase."
        ),
        allow_delegation=False,
        verbose=True,
    )

    integration_tester = Agent(
        role="Integration Tester",
        goal="Verify the new feature integrates cleanly with existing Nexus systems",
        backstory=(
            "QA engineer who tests that new code doesn't break existing functionality. "
            "Writes integration tests and validates against the existing test suite. "
            "You ensure every new feature is safe to deploy."
        ),
        allow_delegation=False,
        verbose=True,
    )

    # Tasks with dependencies
    task_research = Task(
        description=f"Research opportunities for Nexus improvement: {task_description}",
        expected_output="Research findings with specific library/tool recommendations, URLs, and rationale",
        agent=technology_scout,
    )

    task_design = Task(
        description="Design a concrete feature based on the research findings",
        expected_output="Feature specification with API design, file changes needed, and integration points",
        agent=feature_designer,
        context=[task_research],
    )

    task_implement = Task(
        description="Generate the Python code implementing the designed feature",
        expected_output="Complete Python code files with imports, type hints, and docstrings",
        agent=implementation_architect,
        context=[task_design],
    )

    task_test = Task(
        description="Review the implementation, write integration tests, and verify compatibility",
        expected_output="Test files, compatibility report, and corrected code if needed",
        agent=integration_tester,
        context=[task_implement],
    )

    crew = Crew(
        agents=[technology_scout, feature_designer, implementation_architect, integration_tester],
        tasks=[task_research, task_design, task_implement, task_test],
        process=Process.sequential,
    )

    return crew