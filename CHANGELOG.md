# Changelog

## 1.0.0

- Create a handoff file stamped with the current time and the looked-up session id, in English or Korean.
- Require a reason, a goal, done criteria and a session id, plus a start prompt for the next session.
- Reject done criteria that use vague words or name no command, file or value.
- List every open handoff, take one, and close it only when each criterion has a result.
- Append state changes to the handoff file. Never replace or delete a file.
