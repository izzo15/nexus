"""CrewAI crew for data analysis tasks."""

from crewai import Agent, Task, Crew, Process


def create_data_analysis_crew(task_description: str) -> Crew:
    """Create a CrewAI crew for data analysis tasks."""

    data_engineer = Agent(
        role="Data Engineer",
        goal="Design data pipelines, clean and transform raw data for analysis",
        backstory="Expert in Python (pandas, NumPy), SQL, and ETL pipelines. Skilled at handling messy data.",
        allow_delegation=False,
        verbose=True
    )

    statistician = Agent(
        role="Statistician",
        goal="Perform statistical analysis, hypothesis testing, and identify significant patterns",
        backstory="PhD-level statistician expert in inferential statistics, regression analysis, and experimental design.",
        allow_delegation=False,
        verbose=True
    )

    visualization_expert = Agent(
        role="Visualization Expert",
        goal="Create clear, insightful charts and dashboards from analysis results",
        backstory="Data visualization specialist skilled in matplotlib, plotly, and creating compelling data stories.",
        allow_delegation=False,
        verbose=True
    )

    doc_writer = Agent(
        role="Documentation Writer",
        goal="Compile findings into a comprehensive data analysis report with methodology and recommendations",
        backstory="Technical writer specializing in data-driven reports and executive summaries.",
        allow_delegation=False,
        verbose=True
    )

    task_engineering = Task(
        description=f"Design a data pipeline and prepare the data for analysis: {task_description}",
        expected_output="Python code for data pipeline with cleaning and transformation steps",
        agent=data_engineer
    )

    task_statistics = Task(
        description="Perform statistical analysis on the prepared data, run hypothesis tests, and identify key patterns",
        expected_output="Statistical analysis report with test results, p-values, and confidence intervals",
        agent=statistician,
        context=[task_engineering]
    )

    task_visualization = Task(
        description="Create visualizations that tell the story of the data analysis",
        expected_output="Charts, graphs, and dashboard code with explanatory captions",
        agent=visualization_expert,
        context=[task_statistics]
    )

    task_docs = Task(
        description="Compile all findings into a comprehensive report with executive summary and recommendations",
        expected_output="Complete data analysis report with methodology, findings, visualizations, and recommendations",
        agent=doc_writer,
        context=[task_statistics, task_visualization]
    )

    crew = Crew(
        agents=[data_engineer, statistician, visualization_expert, doc_writer],
        tasks=[task_engineering, task_statistics, task_visualization, task_docs],
        process=Process.sequential
    )

    return crew
