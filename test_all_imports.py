# Test importing key modules
import sys
sys.path.insert(0, 'C:\\Users\\izzo\\Documents\\nexus')

modules_to_test = [
    'app.core.memory',
    'app.core.llm',
    'app.core.router',
    'app.core.__init__',
    'app.events.bus',
    'app.workers.coding_worker',
    'app.workers.research_worker',
    'app.workers.automation_worker',
    'app.workers.memory_worker',
    'app.workers.voice_worker',
    'app.workers.chat_worker',
    'app.utils.queue',
    'app.api.v1.router',
    'app.main'
]

for module_name in modules_to_test:
    try:
        __import__(module_name)
        print(f"✓ {module_name} imported successfully")
    except Exception as e:
        print(f"✗ {module_name} import failed: {e}")