"""CrewAI crew for research tasks."""

from crewai import Agent, Task, Crew, Process


def create_research_crew(task_description: str) -> Crew:
    """Create a CrewAI crew for a research task with Documentation agent."""

    researcher = Agent(
        role="Researcher",
        goal="Find and gather relevant information on the given topic",
        backstory="Expert researcher with strong analytical skills and access to various data sources.",
        allow_delegation=False,
        verbose=True
    )

    analyst = Agent(
        role="Analyst",
        goal="Analyze the gathered information and extract key insights",
        backstory="Skilled at interpreting data, identifying patterns, and drawing meaningful conclusions.",
        allow_delegation=False,
        verbose=True
    )

    writer = Agent(
        role="Writer",
        goal="Create a comprehensive report based on the research and analysis",
        backstory="Experienced technical writer capable of producing clear, well-structured documents.",
        allow_delegation=False,
        verbose=True
    )

    doc_writer = Agent(
        role="Documentation Writer",
        goal="Format the report with proper citations, executive summary, and visual structure",
        backstory="Technical writer who ensures reports are publication-ready with proper formatting.",
        allow_delegation=False,
        verbose=True
    )

    task_research = Task(
        description=f"Conduct thorough research on: {task_description}",
        expected_output="Research notes and gathered data with sources",
        agent=researcher
    )

    task_analysis = Task(
        description="Analyze the research findings and extract key insights, patterns, and recommendations",
        expected_output="Analysis report with key insights and actionable recommendations",
        agent=analyst,
        context=[task_research]
    )

    task_writing = Task(
        description="Write a comprehensive research report based on the analysis",
        expected_output="Well-formatted research report with executive summary, methodology, findings, and conclusions",
        agent=writer,
        context=[task_analysis]
    )

    task_docs = Task(
        description="Format the final report with proper citations, table of contents, and appendices",
        expected_output="Publication-ready report with all formatting and citations",
        agent=doc_writer,
        context=[task_writing]
    )

    crew = Crew(
        agents=[researcher, analyst, writer, doc_writer],
        tasks=[task_research, task_analysis, task_writing, task_docs],
        process=Process.sequential
    )

    return crew
