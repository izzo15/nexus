import sys, subprocess, time

# Which component to keep alive
component = sys.argv[1] if len(sys.argv) > 1 else "scheduler"

commands = {
    "task_runner": ["C:\\Users\\izzo\\Documents\\nexus\\venv\\Scripts\\python.exe", "-m", "app.workers.task_runner"],
    "scheduler": ["C:\\Users\\izzo\\Documents\\nexus\\venv\\Scripts\\python.exe", "-m", "app.self_improvement.scheduler"],
}

cmd = commands.get(component, commands["scheduler"])
print(f"Keeping '{component}' alive. Auto-restart enabled.")

while True:
    proc = subprocess.Popen(cmd, cwd=r"C:\Users\izzo\Documents\nexus")
    proc.wait()
    print(f"[{time.strftime('%H:%M:%S')}] {component} stopped. Restarting in 10s...")
    time.sleep(10)
