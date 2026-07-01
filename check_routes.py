# Check that the WebSocket routes are defined in the API
import sys
sys.path.insert(0, 'C:\\Users\\izzo\\Documents\\nexus')

from app.api.v1 import router

# Get all routes
routes = []
for route in router.routes:
    if hasattr(route, 'path'):
        routes.append(route.path)
    elif hasattr(route, 'path_regex'):
        routes.append(route.path_regex.pattern)

print("Defined routes:")
for route in sorted(routes):
    print(f"  {route}")

# Check for WebSocket routes
ws_routes = [r for r in routes if 'ws' in r.lower()]
print(f"\nWebSocket routes: {ws_routes}")