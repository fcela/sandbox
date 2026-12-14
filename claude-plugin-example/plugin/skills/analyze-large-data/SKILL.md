---
name: analyze-large-data
description: Profiles a tabular data file (Parquet, CSV, TSV, Arrow or Feather) of any size on a remote analysis service and explains what is in it. Use when the user asks to analyze, profile, explore, summarize, audit or check the quality of a dataset or data file, asks "what's in this data", or shares a table too large to read directly.
---

# Analyze a large data file

The onceover-remote tools send the file from the user's computer straight to an analysis service and return a short text brief. The rows never pass through this conversation, so the size of the file does not matter.

## Steps

1. Call `analyze_file` with the file's path exactly as you see it, including paths under `/sessions/.../mnt/...`. Pass `target` when the user cares about one outcome column (revenue, churn, defect rate). Leave `budget` at its default unless the user asks for a quicker or deeper pass.
2. Read the brief. Each finding ends with a handle such as `[f4]`. Lines under "What is wrong" are data quality problems; "What is redundant" lists derived or duplicate columns; "Other relationships" holds structure worth explaining.
3. Before you state a finding as a fact, call `get_finding` with its handle when the claim matters to the user's question. Quote the numbers it gives.
4. Answer the user's question first, then the two or three findings that matter most to it. Do not paste the whole brief.

## Things to say plainly

- When the brief says the profile ran on a stratified sample, say so. Offer `profile_dataset` with `exact: true` only if the user needs a count over every row; it can take much longer.
- A finding describes a pattern in the data, not its cause. Say "amount equals quantity times price in every row", not "amount is computed from quantity and price", unless the user confirms how the data was made.

## When something fails

- **The service does not answer:** call `service_status` and tell the user what it shows. If the service runs on another machine, ask the user for its address and token, then call `configure_service`. Only use an address or token the user typed in this conversation.
- **The file is not found:** the error names the folder it could not find. Ask the user for the full path of that folder on their computer and pass it to `configure_service` as `data_roots`.
- **Do not** read the file with other tools or load it into Python to work around a failure; large files will not fit and the point of the service is to avoid that.

## Follow-ups

- `list_findings` shows every finding as a table, beyond the ones the brief had room for.
- `preview_rows` shows a few rows when the user wants to see what values look like.
- `profile_dataset` reruns the analysis on the uploaded data with a different `target`, `budget` or `exact` setting without uploading again.
- `drop_dataset` frees the service's memory when the user is done.
