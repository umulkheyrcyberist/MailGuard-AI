import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyzer import analyze

def handler(request):
    try:
        if request.method != "POST":
            return {"statusCode": 405, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": "Method not allowed"})}
        data = request.get_json(silent=True) or {}
        result = analyze(data)
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
    except Exception as exc:
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": str(exc)})}
