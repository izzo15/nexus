# Test if we can import the main app without errors
import sys
sys.path.insert(0, 'C:\\Users\\izzo\\Documents\\nexus')

try:
    from app.main import app
    print("✓ Main app imported successfully")
except Exception as e:
    print(f"✗ Main app import failed: {e}")
    import traceback
    traceback.print_exc()