import time

def log_hindsight(action, details):
    # Cyan color for Hindsight
    print(f"\033[96m[{time.strftime('%H:%M:%S')}] [HINDSIGHT]\033[0m Action: {action} | {details}")

def log_cascadeflow(model_used, reason, cost=None, saved=None):
    # Yellow color for Cascadeflow
    base_log = f"\033[93m[{time.strftime('%H:%M:%S')}] [CASCADEFLOW]\033[0m Routing to: {model_used} | Reason: {reason}"
    if cost is not None:
        base_log += f" | Cost: ${cost:.4f}"
    if saved is not None:
        base_log += f" | Saved: ${saved:.4f}"
    print(base_log)