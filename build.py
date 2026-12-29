"""Writes the Make app's sections (one JSON file each) from one description."""
import json, pathlib
R = pathlib.Path(__file__).parent / "app"
def w(path, value):
    p = R / path; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, indent=4, ensure_ascii=False) + "\n")

SITE = "https://automatio.ai"
ERROR = {
    "message": "[{{statusCode}}] {{ifempty(body.error, 'Automatio could not complete the request.')}} {{body.remedy.action}}",
}
LOG = {"sanitize": ["request.headers.authorization"]}
w("base.json", {
    "baseUrl": SITE,
    "headers": {"authorization": "Bearer {{connection.apiKey}}"},
    "timeout": 120000,
    "response": {"error": ERROR},
    "log": LOG,
})
w("connection/parameters.json", [{
    "name": "apiKey", "type": "password", "label": "API key", "required": True, "editable": True,
    "help": "In Automatio, open [Integrations > API Keys](https://automatio.ai/integrations?tab=api-keys) and click **Generate Key**. The key starts with `aut_`. Tasks need **Agent runs** switched on for the key.",
}])
w("connection/communication.json", {
    "url": f"{SITE}/api/v1/me",
    "method": "GET",
    "headers": {"authorization": "Bearer {{parameters.apiKey}}"},
    "response": {"error": ERROR, "metadata": {"type": "text", "value": "{{body.key.name}}"}},
    "log": LOG,
})

def field(name, label, type="text", **more): return {"name": name, "label": label, "type": type, **more}
CREDITS = field("creditsCharged", "Credits charged", "number")
STATUS = "`completed`, `failed`, `cancelled`, `running` or `awaiting_input`"

def module(name, kind, label, description, communication, parameters, interface, samples, **more):
    d = f"modules/{name}"
    w(f"{d}/module.json", {"name": name, "type": kind, "label": label, "description": description})
    w(f"{d}/communication.json", communication)
    w(f"{d}/{'static' if kind == 'trigger' else 'mappable'}-parameters.json", parameters)
    if interface is not None: w(f"{d}/interface.json", interface)
    w(f"{d}/samples.json", samples)
    for k, v in more.items(): w(f"{d}/{k}.json", v)

TASK_ID = "7f0f7f9e-3c52-4a51-9d5c-0c9f4f2f8a11"
WHEN = "2026-12-29T09:00:00.000Z"

module("watchFinishedTasks", "trigger", "Watch finished tasks", "Triggers when a task is completed, fails or is cancelled.",
  {
    "url": "/api/v1/agent/jobs", "method": "GET", "qs": {"limit": 100},
    "response": {
      "limit": "{{parameters.limit}}",
      "iterate": {"container": "{{body.jobs}}", "condition": "{{item.status = 'completed' || item.status = 'failed' || item.status = 'cancelled'}}"},
      "trigger": {"type": "date", "order": "unordered", "id": "{{item.jobId}}", "date": "{{item.updatedAt}}"},
      "output": {"id": "{{item.jobId}}", "title": "{{item.title}}", "status": "{{item.status}}", "creditsSpent": "{{item.creditsSpent}}",
                 "createdAt": "{{parseDate(item.createdAt)}}", "updatedAt": "{{parseDate(item.updatedAt)}}"},
    },
  },
  [field("limit", "Limit", "uinteger", required=True, default=10, help="The maximum number of tasks to return in one execution cycle.")],
  [field("id", "Task ID"), field("title", "Title"), field("status", "Status"), field("creditsSpent", "Credits spent", "number"),
   field("createdAt", "Created at", "date"), field("updatedAt", "Updated at", "date")],
  {"id": TASK_ID, "title": "Find three articles about heat pumps", "status": "completed", "creditsSpent": 42, "createdAt": WHEN, "updatedAt": "2026-12-29T09:02:10.000Z"},
  epoch={"response": {"limit": 100, "output": {"label": "{{item.title}}", "date": "{{item.updatedAt}}"}}})

module("startTask", "action", "Start a task", "Starts a task that an AI agent carries out from a goal in plain words. Use Watch finished tasks or Get a task for the result.",
  {
    "url": "/api/v1/agent", "method": "POST",
    "body": {"goal": "{{parameters.goal}}", "idempotencyKey": "make-{{ifempty(parameters.uniqueKey, uuid)}}", "conversationId": "{{ifempty(parameters.continueTaskId, undefined)}}"},
    "response": {"output": {"id": "{{body.jobId}}", "status": "{{body.status}}"}},
  },
  [field("goal", "Goal", required=True, multiline=True, help="What you want done, in plain words. For example: `Find the three newest articles about heat pumps and summarize each.`"),
   field("continueTaskId", "Earlier task ID", help="Lets the agent use what was said and done in an earlier task."),
   field("uniqueKey", "Unique key", advanced=True, help="Starting with the same key twice returns the first task and does not start a second one.")],
  [field("id", "Task ID"), field("status", "Status")],
  {"id": TASK_ID, "status": "running"})

module("getTask", "action", "Get a task", "Returns the status and the result of a specific task by its ID.",
  {
    "url": "/api/v1/agent/{{encodeURL(parameters.id)}}", "method": "GET",
    "response": {"output": {"id": "{{body.jobId}}", "status": "{{body.status}}", "result": "{{body.result}}", "creditsSpent": "{{body.creditsSpent}}"}},
  },
  [field("id", "Task ID", required=True, help="The ID from **Start a task** or **Watch finished tasks**.")],
  [field("id", "Task ID"), field("status", "Status", help=STATUS), field("result", "Result"), field("creditsSpent", "Credits spent", "number")],
  {"id": TASK_ID, "status": "completed", "result": "Here are the three articles.", "creditsSpent": 42})

def tool(params):  # params: the body's `params`
    return lambda name, output: {
        "url": "/api/v1/query", "method": "POST", "body": {"tool": name, "params": params},
        "response": {"valid": {"condition": "{{body.success}}", "message": "{{ifempty(body.error, 'Automatio returned no data.')}}"}, **output},
    }

module("searchWeb", "search", "Search web pages", "Returns a list of web pages filtered by a search query.",
  tool({"query": "{{parameters.query}}", "country": "{{ifempty(parameters.country, undefined)}}", "language": "{{ifempty(parameters.language, undefined)}}"})(
    "web_search", {"iterate": "{{body.data.results}}", "limit": "{{parameters.limit}}",
                   "output": {"title": "{{item.title}}", "url": "{{item.url}}", "description": "{{item.description}}"}}),
  [field("query", "Query", required=True),
   field("country", "Country", advanced=True, help="A two-letter country code for local results. For example: `de`."),
   field("language", "Language", advanced=True, help="A two-letter language code. For example: `en`."),
   field("limit", "Limit", "uinteger", required=True, default=10, help="The maximum number of results to return.")],
  [field("title", "Title"), field("url", "URL", "url"), field("description", "Description")],
  {"title": "Heat pump", "url": "https://example.com/heat-pump", "description": "How a heat pump works."})

module("readPage", "action", "Get a web page", "Returns the title and the main content of a specific web page by its URL.",
  tool({"url": "{{parameters.url}}"})("web_read_url", {"output": {"url": "{{body.data.url}}", "title": "{{body.data.title}}", "content": "{{body.data.content}}", "creditsCharged": "{{body.automatio.credits_charged}}"}}),
  [field("url", "URL", "url", required=True, help="For example: `https://example.com`.")],
  [field("url", "URL", "url"), field("title", "Title"), field("content", "Content"), CREDITS],
  {"url": "https://example.com/", "title": "Example Domain", "content": "This domain is for use in documentation examples.", "creditsCharged": 1})

module("takeScreenshot", "action", "Create a screenshot", "Creates a picture of a web page and returns a link to it.",
  tool({"url": "{{parameters.url}}", "device": "{{ifempty(parameters.device, undefined)}}", "fullPage": "{{ifempty(parameters.fullPage, false)}}"})(
    "web_screenshot", {"output": {"url": "{{body.data.url}}", "title": "{{body.data.title}}", "screenshotUrl": "{{body.data.screenshotUrl}}", "expiresAt": "{{parseDate(body.data.expiresAt)}}", "creditsCharged": "{{body.automatio.credits_charged}}"}}),
  [field("url", "URL", "url", required=True, help="For example: `https://example.com`."),
   field("device", "Device", "select", default="desktop", options=[{"label": x.title(), "value": x} for x in ("desktop", "tablet", "mobile")]),
   field("fullPage", "Full page", "boolean", default=False, help="Captures the whole page and not only the first screen.")],
  [field("url", "URL", "url"), field("title", "Title"), field("screenshotUrl", "Screenshot URL", "url"), field("expiresAt", "Expires at", "date"), CREDITS],
  {"url": "https://example.com/", "title": "Example Domain", "screenshotUrl": "https://example.com/screenshot.png", "expiresAt": "2027-01-28T09:13:37.474Z", "creditsCharged": 2})

KV = [field("key", "Key"), field("value", "Value")]
module("makeApiCall", "universal", "Make an API call", "Performs an arbitrary authorized API call.",
  {
    # The address is ours and the path is the person's: a full address in `url`
    # cannot send the key to another host.
    "url": f"{SITE}/{{{{parameters.url}}}}", "method": "{{parameters.method}}", "type": "text", "body": "{{parameters.body}}",
    "qs": {"{{...}}": "{{toCollection(parameters.qs, 'key', 'value')}}"},
    "headers": {"{{...}}": "{{toCollection(parameters.headers, 'key', 'value')}}"},
    "response": {"output": {"body": "{{body}}", "headers": "{{headers}}", "statusCode": "{{statusCode}}"}},
  },
  [field("url", "URL", required=True, help="Enter a path relative to `https://automatio.ai`. For example: `/api/v1/me`. The paths are in the [API documentation](https://automatio.ai/api-docs)."),
   field("method", "Method", "select", required=True, default="GET", options=[{"label": m, "value": m} for m in ("GET", "POST", "PUT", "PATCH", "DELETE")]),
   field("headers", "Headers", "array", spec=KV, default=[{"key": "Content-Type", "value": "application/json"}], help="You don't have to add authorization headers; we already did that for you."),
   field("qs", "Query String", "array", spec=KV), field("body", "Body", "any")],
  [field("body", "Body", "any"), field("headers", "Headers", "collection"), field("statusCode", "Status code", "number")], {})

w("groups.json", [
  {"label": "Tasks", "modules": ["watchFinishedTasks", "startTask", "getTask"]},
  {"label": "Web", "modules": ["searchWeb", "readPage", "takeScreenshot"]},
  {"label": "Other", "modules": ["makeApiCall"]},
])
