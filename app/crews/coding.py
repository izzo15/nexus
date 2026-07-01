"""CrewAI crew for coding tasks."""

from crewai import Agent, Task, Crew, Process


def create_coding_crew(task_description: str) -> Crew:
    """Create a CrewAI crew for a coding task with DevOps, Security, and Documentation agents."""

    architect = Agent(
        role="Software Architect",
        goal="Break down the project into clear, independent coding tasks",
        backstory="Senior engineer who designs scalable systems with microservices architecture.",
        allow_delegation=False,
        verbose=True
    )

    backend_dev = Agent(
        role="Backend Developer",
        goal="Write Python FastAPI code for the assigned task",
        backstory="Expert in Python, APIs, databases, and async programming.",
        allow_delegation=False,
        verbose=True
    )

    frontend_dev = Agent(
        role="Frontend Developer",
        goal="Write React components based on the task",
        backstory="Expert in React, TypeScript, and Tailwind CSS.",
        allow_delegation=False,
        verbose=True
    )

    devops_engineer = Agent(
        role="DevOps Engineer",
        goal="Create Docker configurations, CI/CD pipelines, and deployment scripts",
        backstory="Expert in Docker, Kubernetes, GitHub Actions, and cloud deployment (AWS/GCP/Azure).",
        allow_delegation=False,
        verbose=True
    )

    security_reviewer = Agent(
        role="Security Reviewer",
        goal="Audit code for security vulnerabilities and enforce security best practices",
        backstory="Cybersecurity expert specializing in OWASP Top 10, API security, and secure coding practices.",
        allow_delegation=False,
        verbose=True
    )

    qa_engineer = Agent(
        role="QA Engineer",
        goal="Review code, write comprehensive tests, and suggest improvements",
        backstory="Detail-oriented tester who catches bugs early and ensures code quality.",
        allow_delegation=False,
        verbose=True
    )

    doc_writer = Agent(
        role="Documentation Writer",
        goal="Generate clear API documentation, README files, and code comments",
        backstory="Technical writer who makes complex systems understandable with clear documentation.",
        allow_delegation=False,
        verbose=True
    )

    task_backend = Task(
        description=f"Create a FastAPI endpoint based on: {task_description}",
        expected_output="Python code file for the endpoint with type hints and error handling",
        agent=backend_dev
    )

    task_frontend = Task(
        description=f"Create a React component that displays data from the API based on: {task_description}",
        expected_output="JSX/TSX code for the component with Tailwind styling",
        agent=frontend_dev
    )

    task_devops = Task(
        description=f"Create Docker and deployment configurations based on: {task_description}",
        expected_output="Dockerfile, docker-compose.yml, and CI/CD pipeline config",
        agent=devops_engineer,
        context=[task_backend, task_frontend]
    )

    task_security = Task(
        description="Review all code for security vulnerabilities and provide a security audit report",
        expected_output="Security audit report with vulnerability findings and remediation steps",
        agent=security_reviewer,
        context=[task_backend, task_frontend]
    )

    task_review = Task(
        description="Review all code outputs, write unit and integration tests, and return corrected code if needed",
        expected_output="Test files, test report, and corrected code",
        agent=qa_engineer,
        context=[task_backend, task_frontend]
    )

    task_docs = Task(
        description="Generate comprehensive API documentation, README, and usage examples",
        expected_output="README.md, API documentation, and code comments",
        agent=doc_writer,
        context=[task_backend, task_frontend, task_devops]
    )

    crew = Crew(
        agents=[architect, backend_dev, frontend_dev, devops_engineer, security_reviewer, qa_engineer, doc_writer],
        tasks=[task_backend, task_frontend, task_devops, task_security, task_review, task_docs],
        process=Process.sequential
    )

    return crew


def create_lite_coding_crew(task_description: str) -> Crew:
    """High-velocity crew for simple tasks — Backend Dev + QA only."""

    backend_dev = Agent(
        role="Backend Developer",
        goal="Write Python FastAPI code for the assigned task",
        backstory="Expert in Python, APIs, databases, and async programming.",
        allow_delegation=False,
        verbose=True
    )

    qa_engineer = Agent(
        role="QA Engineer",
        goal="Review code, write tests, and suggest fixes",
        backstory="Detail-oriented tester who catches bugs early and ensures code quality.",
        allow_delegation=False,
        verbose=True
    )

    task_backend = Task(
        description=f"Create a FastAPI endpoint based on: {task_description}",
        expected_output="Python code file for the endpoint with type hints and error handling",
        agent=backend_dev
    )

    task_review = Task(
        description="Review the code, write unit tests, and return corrected code if needed",
        expected_output="Test files, test report, and corrected code",
        agent=qa_engineer,
        context=[task_backend]
    )

    crew = Crew(
        agents=[backend_dev, qa_engineer],
        tasks=[task_backend, task_review],
        process=Process.sequential
    )

    return crew
