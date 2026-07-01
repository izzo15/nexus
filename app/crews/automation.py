"""CrewAI crew for automation tasks."""

from crewai import Agent, Task, Crew, Process


def create_automation_crew(task_description: str) -> Crew:
    """Create a CrewAI crew for an automation task with Documentation agent."""

    planner = Agent(
        role="Automation Planner",
        goal="Design an efficient automation workflow for the given task",
        backstory="Expert in process automation and workflow design with experience in various automation tools.",
        allow_delegation=False,
        verbose=True
    )

    builder = Agent(
        role="Automation Builder",
        goal="Implement the automation workflow using appropriate tools and technologies",
        backstory="Skilled at building automation scripts, configuring triggers, and integrating systems.",
        allow_delegation=False,
        verbose=True
    )

    tester = Agent(
        role="Automation Tester",
        goal="Test the automation workflow to ensure reliability and correctness",
        backstory="Experienced in testing automation systems, identifying edge cases, and ensuring robustness.",
        allow_delegation=False,
        verbose=True
    )

    doc_writer = Agent(
        role="Documentation Writer",
        goal="Create setup guides, runbooks, and troubleshooting documentation for the automation",
        backstory="Technical writer who ensures automations are well-documented for maintenance and handoff.",
        allow_delegation=False,
        verbose=True
    )

    task_planning = Task(
        description=f"Plan an automation workflow for: {task_description}",
        expected_output="Detailed automation plan with steps, tools, and expected outcomes",
        agent=planner
    )

    task_building = Task(
        description="Build the automation workflow based on the plan",
        expected_output="Working automation script or configuration",
        agent=builder,
        context=[task_planning]
    )

    task_testing = Task(
        description="Test the automation workflow and report any issues or improvements needed",
        expected_output="Test report with results, identified issues, and suggested improvements",
        agent=tester,
        context=[task_building]
    )

    task_docs = Task(
        description="Create setup guide, runbook, and troubleshooting documentation",
        expected_output="Setup guide, runbook, and troubleshooting documentation",
        agent=doc_writer,
        context=[task_planning, task_building]
    )

    crew = Crew(
        agents=[planner, builder, tester, doc_writer],
        tasks=[task_planning, task_building, task_testing, task_docs],
        process=Process.sequential
    )

    return crew


def create_automation_lite_crew(task_description: str) -> Crew:
    """High-velocity crew for simple automation tasks — Builder only."""

    builder = Agent(
        role="Automation Builder",
        goal="Implement the automation workflow directly",
        backstory="Skilled at building automation scripts, shell commands, and file operations.",
        allow_delegation=False,
        verbose=True
    )

    task_build = Task(
        description=f"Build and execute the automation: {task_description}",
        expected_output="Working automation script or shell commands",
        agent=builder
    )

    crew = Crew(
        agents=[builder],
        tasks=[task_build],
        process=Process.sequential
    )

    return crew
