# Assignment 2 Reflection

**Name:** Nick Cherepanov
**Option:** A - Calendar
**Date:** 2026-07-05

---

## Tool Design Decisions

### Tools Implemented
1. **list_upcoming_events**: Lists upcoming events on the primary calendar, with optional start and end of the window.
2. **find_available_slots**: Finds free time on a given day that can fit a meeting of a given length, by walking the gaps between existing events during work hours.
3. **create_event**: Creates a new event with a title, start, end, and optional description and location.
4. **check_conflicts**: Checks whether a proposed time window overlaps any existing event.
5. **reschedule_event**: Moves an existing event to a new start and end time.

### Why These Tools?
I picked the five tools that cover the normal flow of managing a calendar: see what is on it, find a free slot, book something, make sure it does not clash, and move things when plans change. That way the agent can handle a real request like "find me an hour on Friday and book it" using more than one tool in sequence, instead of just reading data back.

### Description Strategy
The model never sees the function body, only the name, the type hints, and the docstring, so I treated those three as the real interface. I used action verb names (list, find, create, check, reschedule) so it is obvious what each tool does, and I wrote each docstring with an Args and Returns section so the model knows what to pass and what comes back. Every tool returns a dict with a "status" key so the results all look the same. In the system instruction I also told the agent to call check_conflicts before creating or moving an event, which is how the separate tools get chained together.

---

## Challenges Encountered

### Challenge 1: The default model had no free quota
- **Problem:** The starter .env used gemini-2.0-flash. Every call came back with a 429 error saying the free tier limit was 0 for that model, so the agent could not run at all.
- **Solution:** I tested a few model names directly against the API and found that gemini-2.5-flash worked on the free tier while gemini-2.0-flash returned 0 and gemini-1.5-flash was fully retired. I switched MODEL_NAME to gemini-2.5-flash and everything worked. The lesson was that model names go stale fast and the error message pointed right at the cause once I read it.

### Challenge 2: The provided main.py did not run on the pinned ADK
- **Problem:** The pinned google-adk 2.3.0 raises "Session not found" when you call runner.run without creating a session first, and the provided main.py does exactly that. So the given CLI entry point crashed before any query ran.
- **Solution:** Since main.py is a provided file I did not want to edit, I wrote a small separate runner that creates the session first with runner.session_service.create_session and then runs the query. For normal interactive use the adk web UI handles sessions on its own, so that is the path I use to actually talk to the agent.

Two smaller things also came up: the Google OAuth screen blocked me until I added my own email as a test user, and the create issue call first failed because a forked repo has Issues turned off by default. Both were config, not code, but the agent reported them clearly instead of crashing, which is exactly what I wanted.

---

## Error Handling Approach

Every tool wraps its API call in try/except and returns {"status": "error", "message": ...} instead of raising. The reason is that a raised exception ends the whole agent turn, but an error dict is just data the model can read and explain. I saw this pay off live: when Issues were disabled on the repo, the create issue tool returned the GitHub error and the agent told me issues were disabled and suggested enabling them, rather than dying. The system instruction also tells the agent that if status is "error" it should not pretend the action worked.

---

## Ideas for Improvement

1. Add a delete or cancel event tool so the agent can fully manage events, not just create and move them.
2. Have create_event call check_conflicts internally before it writes, so it does not depend on the model remembering to check first.
3. Handle timezones and all-day events more carefully, and let the tools accept more natural time inputs instead of relying on the model to convert everything to ISO strings first.

Note: I skipped the defer_loading bonus because that parameter does not exist in McpToolset on the pinned google-adk 2.3.0. The same idea (loading fewer tools to save context) is reachable through tool_filter, but I chose to keep the core solid rather than chase a partial version of the bonus.

---

## Key Learnings

The biggest thing I learned is that for an ADK tool, the docstring and type hints are the actual contract with the model. It reads those to decide when to call a tool and what to pass, so writing them clearly matters as much as the code inside. Injecting today's date into the system instruction was another small but important thing, because the model has no clock and cannot resolve "tomorrow" without it.

Part 2 made the idea of MCP click for me. The GitHub tools do not live in my project at all. McpToolset launches a separate server process and the agent borrows its tools over a standard protocol. Seeing search_repositories and create_issue fire from a process I did not write, next to my own calendar tools, made it obvious why MCP is useful: you can plug in capabilities without owning the code.

The last lesson was less about agents and more about real software. A pinned dependency version does not mean the code works. The dead model, the broken main.py, and the missing defer_loading were all things the starter kit assumed but the pinned version did not deliver. Reading the actual error messages, and testing small pieces in isolation, got me past each one faster than guessing would have.
