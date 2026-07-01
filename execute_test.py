# Run the test
import subprocess
import sys

result = subprocess.run([sys.executable, "test_imports.py"], 
                       capture_output=True, text=True, cwd="C:\\Users\\izzo\\Documents\\nexus")
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
print(f"Return code: {result.returncode}")