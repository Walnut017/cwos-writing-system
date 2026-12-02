# CWOS Codex Project Instructions


Use this file as a repository-level `AGENTS.md` template when a project contains Chinese writing, documentation, reporting, application, review, or material-synthesis work.


## CWOS skill


For Chinese writing tasks, use the installed `$cwos-writing-system` skill. Read its `SKILL.md` first, then load only the reference modules needed for the current task.


Do not duplicate the full CWOS knowledge base in this file. This file only connects repository work to the reusable skill and adds project-specific constraints.


## Priority order


When requirements conflict, use the same order as `SKILL.md` and `references/01_系统启动与任务路由.md`:

1. Legal, safety, ethical, and factual-truth boundaries.
2. Current formal templates, mandatory rules, applicable standards, contracts, and required fields.
3. The user's explicit, lawful, feasible requirements and editing scope.
4. Author identity, authority, reader relationship, and publication risk.
5. Main genre, structure, paragraph function, and evidence chain.
6. Methods from examples, without their facts or proprietary wording.
7. General language and rhetorical preferences.


## Before changing a document


Determine:


1. the required deliverable and target file;
2. the formal author, signatory, issuing body, and intended reader;
3. the use scenario, publication channel, word limit, and mandatory template;
4. which source files are authoritative;
5. which statements are verified facts, sourced but pending review, inference, evaluation, plans, or unknowns;
6. whether the user permits changes to facts, thesis, structure, order, length, and format.


Ask only the minimum necessary questions when decisive facts, authorization, required template fields, or high-risk data are missing.


## Source and file rules


- Treat source materials as read-only unless the user explicitly asks to edit them.
- Write generated or revised documents to the user-specified path.
- Preserve existing filenames, headings, field order, and encoding when required.
- Do not overwrite an original file when the task calls for a revised copy.
- Keep project facts outside the CWOS skill directory.
- Do not write company-specific facts back into the general CWOS references.
- When multiple versions exist, identify the latest approved version before writing.


## Fact and authority boundaries


Never invent or upgrade facts, data, policies, honors, technical parameters, project relationships, implementation status, benefits, rankings, or third-party conclusions.


Do not:


- write a plan as a completed result;
- write a pilot or trial as stable long-term performance;
- write correlation as causation;
- generalize one case to all cases;
- state energy saving, carbon reduction, financial benefit, or efficiency improvement without a defined basis;
- make commitments for an unauthorized person or organization;
- copy facts, data, conclusions, institutional relationships, or proprietary wording from a reference sample.


## Editing behavior


When the user requests language-only polishing:


- preserve facts, thesis, structure, order, scope, and length unless expressly permitted;
- do not add promotional language or stronger conclusions;
- do not silently resolve factual conflicts;
- briefly identify material language changes when useful.


When the user requests review only, diagnose before rewriting. Use the CWOS issue labels when helpful: F factual, T task, A thesis, E evidence, S structure, P paragraph, L language, R role or authority, N format.


## Verification


Before delivery:


- verify that required files exist;
- inspect the final file rather than relying on the edit command alone;
- check template fields, headings, word limits, encoding, and filename;
- confirm that no source fact was added or strengthened without support;
- run any project-specific validation command stated in the repository;
- if the CWOS skill package itself was modified, run `python scripts/validate_cwos.py` from the skill root.


Do not claim completion when a required check could not be run. State the exact blocked check and what remains to be verified.

