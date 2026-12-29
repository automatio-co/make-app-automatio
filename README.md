# Automatio app for Make

The source of the [Automatio](https://automatio.ai) app for [Make](https://www.make.com): hand a task to an AI agent, search the web, read a page or take a screenshot, from any scenario.

| Module | What it does |
| --- | --- |
| Watch finished tasks | Triggers when a task is completed, fails or is cancelled |
| Start a task | Starts a task that an AI agent carries out from a goal in plain words |
| Get a task | Returns the status and the result of a task |
| Search web pages | Returns web pages for a search query |
| Get a web page | Returns the title and the main content of a page |
| Create a screenshot | Takes a picture of a page and returns a link to it |
| Make an API call | Calls any path of the [Automatio API](https://automatio.ai/api-docs) |

`app/` holds one JSON file for each section of the app in Make's editor. `python3 build.py` writes them, so change `build.py` and run it again.

## The connection

The connection takes an API key from [Integrations > API Keys](https://automatio.ai/integrations?tab=api-keys) in Automatio. The task modules need **Agent runs** switched on for the key, the web modules need the data tools.

## Questions

support@automatio.ai
