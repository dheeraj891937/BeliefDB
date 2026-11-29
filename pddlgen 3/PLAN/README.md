# PLAN folder

This folder is optional for generation. Each completed round creates a
`RoundN.json` file that can be used to record manual planner results, validity,
notes, and ranking for every candidate and testcase.

For the next generation round, `main.py` does not read candidate labels from this
folder. Instead, you directly paste the two complete PDDL domains you want to use
as parents.
