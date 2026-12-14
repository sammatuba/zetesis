# One front door for research: OpenPaper as the hub, research repositories as the bench

Strategy of 2026-12-04. Status: **approved by the owner and carried out the same day** ("proceed and cnosolidate and organize everything"). [What was done](#carried-out-on-2026-12-04) is recorded below. No application code, live project or cloud setting was changed.

Owner request, 2026-12-04: "how do we organize moving forward since i also have ai-safety project dir here. there's also TARA. I think it's best if we could facilitate all research through openpaper but we have to ensure the architecture is best".

Owner statement with the approval: the TARA capstone idea is not final, and the two Apart Research sprint entries are the completed and submitted projects.

## Recommendation

Every research effort gets one OpenPaper project and one folder in a research repository, tied together by a binding file. OpenPaper holds the chain from question to manuscript. The research repository holds whatever runs or must be frozen: code, cases, preregistrations, run outputs and the program's shared vocabulary. The OpenPaper repository holds the application and nothing else.

"All research through OpenPaper" then means every project starts there, is read, argued and written there, and every other record is reachable from it. It does not mean code and data move into the application.

This replaces the boundary set on 2026-11-04 in [STRATEGY-project-workspaces-and-research.md](STRATEGY-project-workspaces-and-research.md) ("OpenPaper for reading state; local directories for hypotheses, decisions, experiments and results"). OpenPaper has since gained the question, reading records, findings, claims, position, manuscript and peer review, so that line no longer describes the product.

## What exists today

This section describes the state before the reorganization. Inspected on 2026-12-04 from the three repositories and their work records. The project list comes from those records. The live service was not queried.

| Place | What it holds |
| --- | --- |
| OpenPaper, live | Five research projects: Did They Collude or Just Agree (`a5cf0e26`), TARA capstone on shared briefs (`52bd2d45`), landscape walk group 3 (`297d4b9c`), Plato's Key (`e6391ec7`), The One-Step Horizon (`d09022ca`). |
| `ai-safety` | The research program: glossary, nine foundations, hypothesis registry, literature index and dossiers, landscape database, `lab/` code, four dated project folders, study material and a 119 KB status log. |
| `critical-infrastructure-research` | A separate repository behind The One-Step Horizon. |
| `openpaper` repository | Research content alongside the application: the frozen [provenance pilot protocol](PROTOCOL-provenance-pilot.md), its case generator, `collusion_cases.py` and a hackathon resource list under `scripts/research/`. |
| TARA | Three places: application notes and the thesis at `ps/other/tara/` (one Markdown file, outside git and outside the estate registry), the capstone folder `ai-safety/projects/2026-11-tara-project/`, and one or two of the OpenPaper projects above. |

Three facts shape the recommendation.

- **No binding exists.** `scripts/research/workspace.py` was built on 2026-11-04 to tie a project UUID to a research folder. No `openpaper-project.json` is present in `ai-safety`. Five projects were created since, each linked to its folder only by prose in a status log.
- **`ai-safety` has uncommitted work.** 16 modified files and at least 14 untracked ones, including new `lab/` modules and their tests. The disk holds the only copy.
- **The TARA topic is open and the dates are near.** `ai-safety/STATUS.md` of 2026-12-03 says the topic is open. The capstone README gives milestones on 2026-12-05 and 2026-12-11 and a presentation on or about 2026-12-12.

## Assumptions challenged

**"Through OpenPaper" means "inside OpenPaper".** An experiment needs what git already gives: a preregistration frozen at a commit, a run that names the code version it used, a diff when the scorer changes. OpenPaper has no execution and no code versioning, the local lab package (P08) is not started, and the cloud service cannot read a local directory. Building those in would repeat git inside a web application.

**TARA needs its own home.** TARA is a course with one deliverable. The capstone is one project in the `ai-safety` program and already has a folder there. The stray application file belongs in that folder as history.

**OpenPaper can already carry your own results.** It cannot. A finding's source is `anchored` to lines of a project paper, `unbound`, or `redacted`, and explicit review refuses a paragraph whose evidence is not current and accessible ([investigation.py](../../server/app/services/investigation.py#L258)). A number from your own run has no source to anchor to. The TARA end-to-end run reported this on 2026-11-19 as problem 3. This is the one gap that stops "all research" from being literally true.

**The repository and OpenPaper record different things.** Some of them now record the same thing twice. A dossier and a reading record both say what a paper says. A paper draft in `projects/*/paper/` and the Write page both hold the manuscript. Without a rule, each session picks one and the two drift.

**No backups is still the right setting.** It was right while the service held test data ([INTENT-single-release-line.md](INTENT-single-release-line.md)). A hub holds the only copy of reading records, claims and manuscripts.

**Reorganize first.** With the presentation eight days away, the capstone is the test of this arrangement. Nothing below that the capstone does not use should be built before 2026-12-12.

## Who holds which record

One home per record. The other side holds a pointer or a dated copy, never a second editable version.

| Record | Home | What the other side holds |
| --- | --- | --- |
| Paper file, extracted text, metadata | OpenPaper library | The literature index row keeps its id (`[T127]`) and gains the OpenPaper paper id. |
| Highlights, notes, reading record | OpenPaper | Nothing. For a new paper the reading record takes the place of a dossier. Existing dossiers stay as written. |
| Question, findings, claims, position | OpenPaper investigation | An exported bundle committed at each milestone. |
| Manuscript, reviewer requests and responses | OpenPaper Write | Exported Markdown at each milestone, which the submission build tools (`md2apart.py`, `md2tex.py`) take as input. |
| Hypothesis with prediction and falsifier | Research repository registry | The project's experiment and update fields name the hypothesis id. |
| Preregistration, protocol, cases, scorer, run outputs, analysis | Research repository (`projects/<deliverable>/`, `lab/`) | A result report, imported into the project as a source so findings can anchor to it. |
| Glossary, foundations, study plan, landscape database | Research repository | Nothing. |
| Research decisions and session log | Research repository (`DECISIONS.md`, `STATUS.md`) | Nothing. |
| Application code, releases, product decisions | `openpaper` repository | Nothing. |

A hypothesis and a claim stay separate on purpose. A hypothesis is a commitment made before data and is frozen with the preregistration. A claim is what the evidence supports afterwards.

## Layout

```text
ps/
  openpaper/                             the instrument; no research content
    scripts/research/                    integration tools: workspace, corpus, operator pilot
  ai-safety/                             program: oversight, evidence, collusion
    literature/  hypotheses/  lab/  foundations/  study/
    projects/
      README.md                          portfolio: status and OpenPaper project of each
      2026-10-apart-collusion-sprint/    openpaper-project.json -> a5cf0e26   submitted
        followup-2026-11-04/             work after the submission
      2026-11-tara-project/              no binding until the idea is final
      2026-10-ai-safety-landscape/       openpaper-project.json -> 297d4b9c
      2026-12-provenance-pilot/          openpaper-project.json -> e6391ec7
  critical-infrastructure-research/
    hackathon/                           openpaper-project.json -> d09022ca   submitted
```

Several projects share one repository and its literature. A new program gets a new repository. A new deliverable in an existing program gets a new folder. The repositories stay separate from `openpaper`, which is a fork of a public application with its own release line and review rules.

## Changes, in order

Housekeeping that needs no product change. Items 1 to 3 edit the sibling repository and need the owner's go under its own rules.

1. **Commit the `ai-safety` working tree.**
2. **Bind the projects in use** with the existing `workspace.py bind`. A local-only binding needs no session.
3. **Move research content out of `openpaper`** before the first model call of the provenance pilot. Copy the protocol and generator byte for byte, record the source commit `8e70bd81` and a hash beside them so the freeze survives the move, and leave a pointer here. Move `collusion_cases.py` and its test the same way.
4. **Make the hub durable.** Confirm the scheduled backup still runs, restore one backup into a disposable database once, and commit an exported bundle to the bound folder at each milestone. The bundle route exists ([export](../../server/app/api/projects/project_investigation_api.py#L101)). The snapshots also keep the research repository usable if the service is down or abandoned.

Product work after the capstone, each with its own intent, ordered by what the hub lacks.

| Order | Change | Why it comes here |
| --- | --- | --- |
| A | **Your own results as citable sources.** A project can hold a result report with its repository, commit, path and content hash, and a finding can anchor to its lines as it does to a paper. | Closes the gap named above. Until then, build the report to PDF and import it as a paper. The Apart submission already works this way. |
| B | **Agents work through the connector in both directions.** Finish the investigation read (in the working tree under `server/app/mcp/`). Then let a connected agent propose findings and claims, marked as written by an outside assistant, for the owner to accept. Connect Claude Code and Codex to the same endpoint as ChatGPT. | Repository sessions and ChatGPT then read one state. Routine owner-session minting ends; one run on 2026-11-19 minted 19. |
| C | **One resume packet.** `workspace.py brief` adds the saved question, claims and reviewer requests to the local records it already bundles. | Depends on B's read. |
| D | **Settle the research core.** Finish the cutover to versioned entities or shelve it. | Two storage generations is a standing cost ([audit](AUDIT-openpaper-research-workflow.md)). It can wait while there is one author. |

Deferred: notebooks or experiment execution inside OpenPaper, automatic two-way synchronization, a program-level registry in OpenPaper, vector search, and merging the repositories.

## Alternatives

- **Everything inside OpenPaper.** One interface. It needs code versioning, execution and frozen protocols rebuilt in the product. Reconsider if change A proves awkward after one real experiment.
- **Merge `ai-safety` into the `openpaper` repository.** One checkout. It ties unpublished research to a public fork's history and release line and mixes two rule sets.
- **One repository per OpenPaper project.** Clean isolation. It copies the shared glossary and literature into every project.
- **Leave it as it is.** No work now. The duplicates grow with every session, and research content keeps landing in whichever repository the session happens to be in.

## Material unknowns

- Which OpenPaper project is the capstone. The topic is the owner's to choose (D-026 in `ai-safety/DECISIONS.md`).
- Resolved the same day: the scheduled backup runs. The first check was refused because the WSL `personal` gcloud configuration is on the work account again; the second used the personal account for that process only.
- Whether extracted text for two-column papers has improved since 2026-11-19, when one paper had 523 run-together tokens per 1,000. That text is the unit of evidence.
- The current list and contents of live projects, beyond what the records say.
- Who is working on the uncommitted connector change in `server/app/mcp/`. It was left untouched.

## What would change this

- A collaborator joins. Private reading records and single-account bindings would need a second look.
- The owner stops working in repository sessions and works only in the browser and ChatGPT. The repositories could then shrink to code and frozen protocols.
- OpenPaper does not reach the usability the owner wants. The milestone snapshots keep the research repository complete enough to continue without it.

## Owner decisions

| Decision | Outcome on 2026-12-04 |
| --- | --- |
| Hub and bench as described, or everything inside OpenPaper | Hub and bench. |
| Which OpenPaper project is the TARA capstone | Open. The owner has not finalized the idea, so the capstone folder is not bound. |
| For new papers, the reading record takes the place of the dossier | Adopted with the general approval. The owner did not discuss it separately. |
| Move the provenance pilot protocol and generator to `ai-safety` | Done. |
| Turn backups back on | Already on. One restore was tested; see "Carried out". |

## Carried out on 2026-12-04

In `ai-safety` (two local commits; the record there is decision D-027 and the status entry of the same date):

- The existing working tree was committed as it stood: 111 files. Its hygiene check and 139 `lab/` tests passed first.
- `projects/README.md` is the portfolio. It lists the two submitted Apart entries, the open capstone, the landscape walk and the provenance pilot, each with its folder, submission repository and OpenPaper project.
- The provenance pilot protocol and generator are in `projects/2026-12-provenance-pilot/design/`, copied byte for byte from `8e70bd81`. The copy prints the same scoring key and the same packets for trials 1, 24, 25 and 72.
- The collusion evidence packet and its harness are in `projects/2026-10-apart-collusion-sprint/followup-2026-11-04/`. Its verifier passes there against the seven source snapshots, now in `sources/collusion-r1-2026-11-04/`, and its six tests pass.
- Three folders are bound: the collusion sprint, the landscape walk and the provenance pilot.

In `critical-infrastructure-research` (one local commit): `hackathon/` is bound to The One-Step Horizon and its README states that the entry is submitted.

In this repository: the moved files are removed, with pointers at [PROTOCOL-provenance-pilot.md](PROTOCOL-provenance-pilot.md) and [docs/research/README.md](../research/README.md). The 33 remaining research-script tests pass.

Backups needed no change. The nightly job `openpaper-backup-nightly` is enabled and last succeeded on 2026-12-03 at 18:30 UTC, with 14 dumps kept. The newest dump (17.9 MB) was restored into a disposable local PostgreSQL 18 cluster with zero errors, 152 seconds including the download. It held 66 tables at migration head `project_reading_02`: 85 papers, 50,391 passages, 126 project-paper links, 2 saved investigations, 0 reading records and 1 user. The dump and the cluster were removed afterwards. The drill covered the database only. Paper files were not tested, and the dumps still sit in the same bucket as those files.

Closed later the same day, on the owner's instruction "move ai safety to private then resolve loose ends":

- **`ai-safety` is private on GitHub.** It was public with no forks or stars. A request without a login now returns 404. Its three commits of the day are pushed, and so is the one in `critical-infrastructure-research`.
- **The TARA application notes are in the capstone folder**, at `projects/2026-11-tara-project/history/`, body unchanged. `ps/other/tara/` no longer exists.
- **`ai-safety/ROADMAP.md` carries a dated status section** that says which phases of the October plan changed.
- **A stale link in `critical-infrastructure-research`** left over from its promotion to a top-level repository is fixed.

- **All four bindings are checked against the live account**, and each bound folder holds a dated copy of its project under `openpaper-snapshots/2026-12-04/`: the brief and the list of papers. The owner approved a temporary owner session for this. It took two, because the first request of the first one failed while the service started. The tool reported each session deleted; no separate query confirmed it.
- **Only one project has a saved investigation**: the shared-brief capstone candidate, at revision 7 with 5 claims and 16 findings. A copy is in the capstone folder. The other four keep their question and review lists in the project brief.

## What was inspected

`.meos/lifecycle.md`, `docs/work/current.json`, the strategy, audit, protocol and verification records linked above, [REPORT-tara-e2e.md](REPORT-tara-e2e.md), `scripts/research/` and its `WORKSPACES.md`, the investigation service and export route, and the working-tree diff. In `ai-safety`: `AGENTS.md`, `INDEX.md`, `ROADMAP.md`, `DECISIONS.md` D-026, the newest `STATUS.md` entries, the TARA project README, `.gitignore` and git status. Also `ps/other/tara/TARA-THESIS-AND-APPLICATION.md`, `ps/ASSESSMENT.md` and `ps/estate.json`. No test, build, model call or live request ran, apart from the refused backup check.

## Follow-up, 14 December 2026: after the capstone

Status: **approved in part by the owner on 2026-12-14** ("approve the guide arrangement and do the housekeeping"). The approval covers the job of each place, where research CLI sessions start, the owner-writes rule, the capstone done by hand as the first pass, and the housekeeping. It does not cover the nine steps of the hand path, which mechanical steps an assistant may do, or which in-app model features the owner uses; those stay proposals. [What was done](#carried-out-on-2026-12-14) is recorded below. When this section was written, nothing outside it was changed.

Owner request, 2026-12-14: "i completed my tara capstone in ../monitor-justification-audit, i also have a lot of work and scratchwork done in ../ai-safety. and in this repo, i believe i did some research sessions. how can we organize this such that moving forward I do research within openpaper-- the thing is, i also need some cli sessions. and btw how can I replicate the work done in monitor-justification-audit into openpaper--i cant have it done by AI as doing it by myself reinforces my understanding".

### What the capstone showed

The strategy above named the capstone as the test of the hub. The capstone did not go through the hub.

| Found | Where it was read |
| --- | --- |
| The capstone folder is bound to `c609d5ed`, "Team organization and the worth of a verdict". That direction was dropped. The binding is `local_only`. | `ai-safety/projects/2026-11-tara-project/openpaper-project.json` |
| No record names an OpenPaper project for the final topic, the justification audit. From 2026-12-08 to 2026-12-12 the status log of `ai-safety` names OpenPaper once: "Nothing added to OpenPaper" (entry of 2026-12-08). Its decisions from D-031 on do not name it. The live service was not asked, so the library may still hold some of the papers. | `ai-safety/STATUS.md`, `DECISIONS.md`, the portfolio, the capstone README |
| The paper, the report, the method and every number were written in the repositories. | `ai-safety/projects/2026-11-tara-project/`, `monitor-justification-audit/` |
| Own results still cannot be cited. A finding's source is `anchored`, `unbound` or `redacted`, as on 2026-12-04. Change A is not built. | `server/app/schemas/investigation.py` lines 45 to 81 |
| The connector can read a saved investigation and cannot write one. No record shows Claude Code or Codex connected to it. | `server/app/mcp/server.py`; no `.mcp.json` in either repository |
| Research sessions since 2026-12-11 started in this repository and wrote into `../ai-safety`. Six transcripts are filed under this repository. One is this session and two open with the same messages. The others cover the slides, the rehearsal, one paid run and a ranking of the Manila presentations. Only their first owner messages were read. | `~/.claude/projects/-home-sammatuba-projects-ps-openpaper/` |
| The Windows account holds six transcripts filed under `ai-safety`, the newest dated 2026-12-10, with 13 memory notes. Only the file names and one note were read. A folder for this repository exists there too, dated 2026-12-04; it was not opened. | `/mnt/c/Users/sammatuba/.claude/projects/…ps-ai-safety/` |
| The memory of this repository now holds at least ten notes that are rules for research, not for the application. | `memory/MEMORY.md` |
| `current.json` carries the research status in `next_action`, and it is out of date: it says one commit, release v1.0 and +0.1. The public repository has release v1.1 and −0.8. | `docs/work/current.json`, `monitor-justification-audit/README.md` |
| The portfolio and the capstone README stop at 2026-12-07 and still show the dropped direction. | `ai-safety/projects/README.md`, `…/2026-11-tara-project/README.md` |
| `ai-safety` has uncommitted work again: `STATUS.md` and the files of slide revision 17. | `git status` there |

Why the capstone skipped OpenPaper is in no record. Why research sessions moved to this repository on 2026-12-11 is in no record either. Both are questions for the owner, below.

### Recommendation

Keep hub and bench. Add two rules that the capstone showed were missing, and a third for the hand work the owner asked for.

"Research within openpaper" is read here as research in the OpenPaper service, not as CLI sessions that start in this repository's folder. If the owner meant the folder, rule 2 turns round; see the alternatives.

**1. One job for each place.**

| Place | Job | Who writes |
| --- | --- | --- |
| OpenPaper, the live service | The question, the reading records, findings, claims and the manuscript. | The owner, by hand. |
| `ai-safety` | The bench: rules of a run, code, run outputs, recounts, decisions and the status log. Every research CLI session starts here. | The owner and CLI sessions. |
| `monitor-justification-audit` | The published copy of the capstone. Closed, apart from a new release. It gets no binding file, so it stays a clean reference. | Releases only. |
| `openpaper` repository | The application. A CLI session starts here only to change the application. | Product sessions. |

**2. A research CLI session starts in `ai-safety`.** This is a choice between two working arrangements, and practice since 2026-12-11 is the other one. The rules that load at the start decide how a session behaves. `ai-safety/AGENTS.md` holds the research rules, the glossary rule and the status log. This repository's rules are about the application. What must move for that to work:

- the research notes in this repository's memory go to the memory of `ai-safety` for the WSL account;
- the research status leaves `current.json`, which keeps one line that points to `ai-safety/STATUS.md`;
- the portfolio and the capstone README in `ai-safety` get the final topic and the public repository.

**3. A split of the work between the owner and a CLI session.** The owner writes everything that states what the research says, and a CLI session does what needs a machine or a second reader. The owner confirmed on 2026-12-14 that this holds for new research too ("moving forward").

| The owner, in OpenPaper | A CLI session, in `ai-safety` |
| --- | --- |
| The question and the provisional answer | Run code and paid runs under frozen rules |
| Reading records and the passage each finding carries | Recount a number and report a difference |
| Findings, claims and their relations | Build a PDF, a figure or a submission file |
| The manuscript and the answers to a reviewer | Review the owner's text and ask questions about it |
| | Search the record for the nearest prior work |

A session reads the owner's saved question, claims and findings before it starts, so the two sides do not drift. Today that works through an exported bundle committed to the bound folder. Whether Claude Code can sign in to the connector at `https://papers.sammatuba.workers.dev/api/mcp` is untested. One owner-run test settles it: `claude mcp add --transport http openpaper https://papers.sammatuba.workers.dev/api/mcp`, then `/mcp` to sign in with Google, then a call of `get_project_investigation`.

### Redoing the capstone by hand

The reading used here: the owner enters the capstone into a new OpenPaper project by hand, from the question to the manuscript, without AI drafting. A hand recount of one number is an optional step at the bench. No assistant creates the project, writes a reading record, or drafts the question, a finding, a claim or a paragraph. Inputs are in `monitor-justification-audit/`. The local clone is on the branch `paper-draft`, which holds `paper/`.

| Step | The owner does | Input to open, and when |
| --- | --- | --- |
| 1 | Write the question, the design and the main result from memory, on paper. | Nothing. This shows what is already understood. |
| 2 | Create a new OpenPaper project and enter the question and the provisional answer. | Check afterwards against `docs/METHOD.md` section 1. |
| 3 | Import the papers of the reference list, or add the ones the library already holds, and read each one with a reading record. Choose the passage of each finding. | `paper/PAPER.md`, References: 10 entries, of which 8 are PDFs, one is a web post and one is a code repository. The `ai-safety` status entry of 2026-12-12 says the owner had read none of three of them (Arnav et al., Za et al., Shiromani and Richter). |
| 4 | Import the method and the results as sources, so that a finding can anchor to a line of the owner's own numbers. | PDFs of `docs/METHOD.md` and `results/RESULTS.md`; `report/report.pdf` is already a PDF. |
| 5 | Capture one finding for each number the argument needs. | `results/RESULTS.md`. |
| 6 | Write the claims and relate each finding as support, challenge or qualification. Write the limits as challenges. | Check afterwards against the README sections "Result" and "Limits". |
| 7 | Write the manuscript in Write, with the drafting assistant unused. | Open `paper/PAPER.md` only after a section is written, and note each difference. |
| 8 | Optional: recount one row by hand at the bench, from the saved scores: the cutoff of each monitor, the change in hacks flagged, the median. | `docs/METHOD.md` section 6 and `data/scores.csv`. Check against `results/results.json`. Read `analysis.py` only afterwards. |
| 9 | Export the bundle into the bound folder. | A new folder in `ai-safety/projects/`. |

Three constraints follow from what was read.

- **A new folder is needed for the binding.** `workspace.py bind` refuses a second project for a folder that is already bound ("Conflicting binding"). The capstone folder is bound to the dropped direction. The replication gets its own folder, for example `projects/2026-12-justification-audit-by-hand/`, bound to the new project. The old binding stays as history.
- **Two of the ten references are not PDFs.** The Terminal Wrench repository and the OpenAI post have no route into a draft; the report of 2026-11-19 names this as problem 3. A saved PDF of each page is the workaround, as in step 4.
- **Step 4 is the workaround for change A.** A result imported as a PDF is a copy. Its line numbers are those of the extracted text, and the report of 2026-11-19 found that text poor for two-column pages. A single-column PDF avoids that.

**Where the application itself calls a model.** Hand work also means leaving these unused or unread.

| Where | What a model writes | When |
| --- | --- | --- |
| Import of a paper | An overview of the paper. The run of 2026-11-03 showed one after upload. | Automatic. In step 4 it will summarize the owner's own method and results. |
| Read page, the six questions | Nothing. The page shows the authors' abstract. The generated summary and starter questions are not shown there. | No model call on page load. |
| Read page, "Guide me through this paper" | Each question rewritten for the paper, with the place to read. | On a press only. |
| Read page, "Check against the paper" | A check of an answer the owner wrote, with quotations from the paper. | On a press only. Its text enters the record only through "Use this wording" or "Attach as passage". |
| Write | A drafted paragraph. | On a draft request. |
| Paper chat and the tutor | Answers about the paper. | When the owner asks. |

The first four rows were read in `INTENT-reading-record.md`, `INTENT-reading-companion.md` and `current.json`. The Write and chat rows rest on `REPORT-tara-e2e.md` (problem 6) and the run of 2026-11-03; their pages were not read again. A reader who never presses for a guide or a check gets the page with no model text. The check comes after the owner's answer and does not supply one. The guide points to a place and asks; it does not answer either. After the owner's answers of the same day, both are in keeping with hand work; see the next section.

What a CLI assistant may do in this work: build the PDFs of steps 3 and 4, run the bind command, check a number the owner wrote against `results.json`, and ask questions about a claim the owner wrote. The owner decides which of these to allow.

### Alternatives

- **Start research CLI sessions in this repository.** One window for the application and the research. The research rules of `ai-safety` do not load, research memory mixes with product memory, and `current.json` carries two statuses. This is the state since 2026-12-11.
- **Start them in the parent folder `ps/`.** Every repository is in reach. No rules file loads there.
- **Bind the public repository to the new project.** One step fewer. It puts a process file into a repository kept as a clean reference.
- **Reuse the dropped project `c609d5ed` for the replication.** No conflict with the existing binding. The project's title and papers belong to another question.
- **Build change A before the replication.** Findings would anchor to the repository file at a commit. It delays the hand work for product work, and the PDF route is enough for one project.

### Material unknowns

- **Why the capstone skipped OpenPaper.** A deadline, a habit of CLI sessions, or a gap in the product give three different next steps.
- **Why research sessions moved to this repository on 2026-12-11.** If it was chosen, rule 2 is the wrong default.
- Whether an OpenPaper project for the justification audit already exists on the live account.
- Whether Claude Code can sign in to the connector.
- Whether the extracted text of the eight PDFs is clean enough to anchor findings.
- Whether the owner wants the replication to include a rerun of the experiment. This record assumes it does not: a rerun costs money and the saved scores are enough to recount.

### What would change this

- The owner says the product stopped them: the missing piece then comes before the replication.
- The connector test fails: the exported bundle stays the only bridge, and change B gains weight.
- The hand recount of step 8 becomes the main goal: the bench folder then matters more than the OpenPaper project, and the order of the steps turns round.
- The owner wants one window for everything: the first alternative, with a rule that research memory and status stay out of this repository.

### Owner decisions asked

| Decision | Recommended |
| --- | --- |
| Why the capstone skipped OpenPaper | The owner's answer; no recommendation. |
| Why research sessions started in this repository from 2026-12-11 | The owner's answer; no recommendation. |
| Where research CLI sessions start | `ai-safety`, unless the answer above gives a reason for this repository. |
| Whether the owner-writes rule holds for new research, or for the replication only | The owner's choice; this record applies it to the replication only. |
| Move the research notes out of this repository's memory, and cut the research status from `current.json` | Yes, after the answer above. |
| Commit the open work in `ai-safety` and bring its portfolio and capstone README up to date | Yes; it edits the sibling repository and needs the owner's go. |
| The replication: a new OpenPaper project and a new bench folder | Yes. The owner creates the project. |
| Which mechanical steps an assistant may do in the replication | The PDFs and the bind command. |
| Which in-app model features the owner uses in the replication | Revised after the owner's answers: the guide and the check are used, because they point and ask and do not answer. The overview stays unread until the owner's own answer is written, and drafting stays unused. |

### What was inspected on 2026-12-14

This record, `current.json`, the audit follow-up of 2026-12-04, `REPORT-tara-e2e.md`, `scripts/research/WORKSPACES.md` and the bind code of `workspace.py`, `docs/research/README.md`, the connector's tool list and sign-in setup, `server/app/mcp/PROJECTS.md`, `CHATGPT-research-workflow.md`, the finding schema, and the lines of `INTENT-reading-record.md` and `INTENT-reading-companion.md` that name a model. In `ai-safety`: `README.md`, `AGENTS.md`, `CLAUDE.md`, `projects/README.md`, the capstone README and binding, the newest two `STATUS.md` entries, a search of `STATUS.md` (entries from 2026-12-08) and `DECISIONS.md` (from D-031) for OpenPaper, the decision headings D-070 to D-077 and `git status`. In `monitor-justification-audit`: the README, the file list, the tags and the headings of `docs/METHOD.md` and `paper/PAPER.md`. The first owner messages of the six transcripts filed under this repository, the file names of the Windows-account records and its note `openpaper-import-from-this-repo.md`. No test, build, model call or live request ran.

## The owner's answers, 14 December 2026: the CLI session becomes the guide

Status: **approved by the owner on 2026-12-14** ("approve the guide arrangement and do the housekeeping"). The approval covers the arrangement and the first guided pass. The twelve steps stay a draft. [What was done](#carried-out-on-2026-12-14) is recorded below.

### The answers

| Asked | The owner's words | Outcome |
| --- | --- | --- |
| Why the capstone skipped OpenPaper | "it lacked effort and time on my end. and beyond just the UX, i think i have to be handholded in how to actually do research and how to start, and treat me as a beginner. it has to be in a scientific method and has proper epistemology. it really has to be guided ui.uix-wise since i keep finding myself not just knowing what to do but what also to ask" | Two causes: time, and no guide for the method. The last clause is read here as "not knowing what to do, and not knowing what to ask". |
| Why research sessions started in this repository | "it's not neccessarily intentional" | No reason for this folder. Research CLI sessions start in `ai-safety`. |
| Whether the owner-writes rule holds for new research | "moving forward- but what is still unclear to me is i am comfprtable in cli sessions" | It holds for new research. The open point is how CLI sessions fit a rule that the owner writes. This section answers it. |

### What the records add

- **Guidance for reading is built and was not used.** The guided project pages date from 2026-11-18 and the Read page with its six questions from 2026-11-29. The backup restored on 2026-12-04 held 0 reading records. The audit of the same day lists the owner's walk through a real paper as not checked.
- **The app guides reading and holds a position. It does not guide the steps around an experiment.** The Overview lists six next steps: state the question, add a paper, read a paper, capture a finding, link it to a claim, draft a paragraph. It has fields for a provisional answer, an unresolved tension, a discriminating experiment and update criteria. No project page names a hypothesis, a falsifier or a frozen plan (searched in `client/src/components/project`). The strategy of 2026-12-04 puts the hypothesis and the frozen plan in the research repository.
- **Questioning without grounding failed for this owner.** A note of 2026-11-28 in the Windows account records that the owner could not answer open questions on topic choice and said "it's difficult to do this since I'm not grounded yet". The reading-first strategy records the same about the tutor that places and grades.
- **The capstone was written in CLI sessions.** That is where the owner works with ease.

### Recommendation

**The CLI session stays. Its role changes from author to guide.** The owner writes in OpenPaper. The session says which step comes next, what to do in it, which question to ask, and where to write. It reads what the owner saved and says what is missing. It does not supply wording.

This meets the four constraints together: the owner writes; the owner works where they are at ease; someone says what to ask; and no fourth guided page is built before the first three are used once.

Rules for a guiding session:

1. One step at a time. It names the step, the thing to write, the place to write it and the question of that step.
2. One question at a time, from the fixed list below. It adds no question that holds a fact of the work under study.
3. When the owner asks for material, it gives the material plainly: a definition, the place of a file, how a count is made. It does not give the sentence the owner is about to write.
4. No placement, no levels, no grades.
5. Before the next step it reads what the owner saved and compares it with the "done when" of the step. It says what is missing.
6. Each time the owner does not know what to ask, the session writes that point down. The list is the input for the guided pages of the app.
7. Work that needs a machine stays with the session as before: runs under frozen rules, builds, recounts, searches of the record.

### The path

One path for a project with an experiment. The steps and their questions are a **draft**. They are built from the epistemic rules of `ai-safety/AGENTS.md` section 3 and from the fields the app already has. They were not checked against a source on research method, and they should be before they are adopted.

| Step | The owner writes | The question to ask | Done when | Where it is saved |
| --- | --- | --- | --- | --- |
| 1. Read | A reading record for each paper | The six questions of the Read page | Each answer carries a passage | OpenPaper, Read |
| 2. Notice | One sentence on what two readings disagree about, or what one reading assumes without a test | "What did I expect to find in these papers that is not there?" | The sentence names the papers | OpenPaper, unresolved tension |
| 3. Question | One question | "What would I observe if the answer is yes, and what if it is no?" | The two answers can be told apart by something that can be counted or seen | OpenPaper, the question |
| 4. Nearest work | The closest work and where it stops | "Who came nearest, and what did they not do?" | One named work and one stated difference | OpenPaper, landscape |
| 5. Hypothesis | A hypothesis, its prediction and its falsifier, before any data | "Which result would make me say I was wrong?" and "What is the smallest effect that matters?" | The falsifier is a number or an event that can be observed | `ai-safety`, the hypothesis registry; the project names its id |
| 6. Design | What stays fixed, what changes, what is counted, and one control for each other cause | "What else could give the same result?" | Each other cause has a test or is listed as a limit | `ai-safety`, the project folder |
| 7. Freeze | The rules of the run: the count, the margin, the budget | "Could I still change the count after I see the data?" | The rules are committed before the first model call | `ai-safety`, the project folder |
| 8. Run | Nothing. A CLI session runs under the frozen rules. | | The outputs name the code version | `ai-safety`, the project folder |
| 9. Result | What was observed, then what it means, as two separate statements | "Is this sentence a finding, an interpretation, a hypothesis or a speculation?" | Each sentence has one kind. The result is set beside the prediction. | OpenPaper, findings on the imported result |
| 10. Claims and limits | Each claim with the findings for and against it | "Which finding would a critic use against this claim?" | Each claim has a challenge or a stated limit | OpenPaper, claims |
| 11. Write and review | The manuscript, and an answer to each request of a reviewer | "Does this paragraph rest on a finding I can point to?" | No paragraph needs review | OpenPaper, Write |
| 12. Update | What changed in the owner's belief, and the next question | "What do I believe now, how firmly, and what would change it?" | The provisional answer is rewritten | OpenPaper, provisional answer; `ai-safety`, status log |

The app guides step 1 today, and steps 9 to 11 in part. The session guides steps 2 to 7 and step 12, where the app has a field and no guide, or no field.

### The replication is the first guided pass

The earlier section said a product gap would come before the replication. The owner's answer names a gap in guidance. A guide in the CLI needs no product work, so the two are merged: the replication of the capstone is the first pass along the path, with a guiding session.

It suits a first pass for three reasons. The owner knows the work. The public repository is the answer key for each step. And steps 5 to 8 have a record to check against: the rules of each run in the capstone folder.

A guard for this pass: the assistant knows the capstone's results, so a question made for this work would carry its answers. The session uses the fixed questions only. The owner opens the answer key after a step is written, as the hand path above says.

### How the session reads what the owner wrote

The session needs to read, never to write, which is what the connection for outside assistants allows for a saved question, claims and findings. Whether Claude Code can sign in to it is untested; the earlier section gives the one-command test. That test is now the first step. If it fails, the owner pastes the text or exports the project file. Reading records are not available through the connection either way; the owner pastes those.

### Alternatives

- **Build the guide into the app first.** It is what the owner named ("guided ui.uix-wise"). Three rounds of guided pages are built (the project pages, the Read page, the guide and check on it), and the backup of 2026-12-04 held no reading record. A fourth before one full pass would be designed without knowing where the owner gets stuck. The list of rule 6 is how the app gets its guide.
- **The owner types in the CLI and the session saves the words to OpenPaper.** One window. The connection cannot write a question, a finding or a claim today, so this needs product work first. It is the first candidate for that work if two windows prove to be what stops the owner.
- **The owner types in the CLI and the words stay in `ai-safety`.** No product work. It makes a second copy of the question and the claims, against the rule of one home for each record.
- **Use the `socratic-tutor` skill of `ai-safety` as the guide.** It exists. It places and grades, which the records above say did not work for this owner.

### Material unknowns

- Whether two windows, a terminal and the app, is workable for the owner. The first pass shows it.
- Whether the path matches a recognized account of research method. It is a draft.
- Whether time, the first cause the owner named, is solved by any of this. A guide lowers the effort of a step. It does not add hours.
- Whether Claude Code can sign in to the connection.

### What would change this

- The owner stops after a few steps because of the second window: build the write route for the owner's own words, and keep the path.
- The list of rule 6 clusters on one step: that step gets the first guided page in the app.
- A source on method contradicts the path: the path changes before the app copies it.
- The owner finds the fixed questions too general to act on: questions made for the paper are allowed for reading, where the app already makes them, and stay out of steps where they would carry an answer.

### Owner decisions asked

| Decision | Recommended |
| --- | --- |
| The CLI session as guide, with the owner writing in OpenPaper | Yes. |
| The replication of the capstone as the first guided pass | Yes. |
| The path as a draft to try, checked against a source on method before the app copies it | Yes. The owner may name the source. |
| The housekeeping asked on the same day (research notes out of this repository's memory, research status out of `current.json`, the open work in `ai-safety` committed and its portfolio brought up to date) | Still open. The owner's answers did not cover it. |

### What was inspected for this section

`STRATEGY-reading-first.md`, the head of `INTENT-guided-shell-slice-1.md`, the next steps and fields of `OverviewView.tsx`, the case fields of the investigation schema, a search of the strategy records and of `client/src/components/project` for a hypothesis, a falsifier or a frozen plan, the skills `socratic-tutor` and `research-depth` of `ai-safety`, and three notes of the Windows account. No test, build, model call or live request ran.

## Lucilio, considered on 14 December 2026

Status: **a note; no work is proposed.** Owner question: "can we somehow also align ../lucilio here in terms of philosophy (we dont have to necessarily do it)". "Philosophy" is read two ways below: the principles of the product, and the subject it teaches. Nothing in `lucilio` was changed.

Read in `lucilio`: the first 120 lines of `README.md`, `PHILOSOPHY-INTENT.md`, the head of `docs-local/EXPERIENCE-STRATEGY.md`, the titles in the content pack and the last eight commit subjects. Its live state was not checked.

### The principles already agree

| Principle | Lucilio | OpenPaper and the guide proposed above |
| --- | --- | --- |
| Reading comes before writing | "Reading gives you something to think with before asking you to write." Home is a reading invitation, not a blank composer. | Question, read, findings, claims (reading-first, 2026-11-29). |
| The question belongs to the reader | "Every inquiry has a reader-owned question." | The owner writes the question; the guide asks and does not answer. |
| The reader writes | "No automated grade, diagnosis, ghostwriting, or compelled closure." | The owner writes; no placement, levels or grades. |
| A model acts only when invited | Reading, starting, branching and saving call no model. Reflection is off by default for new users. | The guide and the check run on a press. |
| Earlier writing is kept | A revision points to the earlier record, and the original stays visible. | Saved revisions of a project. |
| Limits are stated | "an introductory collection, not a complete history or expert-reviewed curriculum" | Coverage limits; a claim shows how much reading stands behind it. |
| Growth follows use | "Expand content and depth from actual use, not node/click counts." | The list of points where the owner did not know what to ask. |

### Where they differ, and should

- **Closure.** Lucilio structures "the practice, not the destination" and compels no conclusion. A research step has a "done when", and a hypothesis has a result that would refute it. A personal inquiry may stay open. A research claim may not.
- **A model's text before the reader's.** Lucilio sends no inquiry writing to a model unless the reader copies it across. OpenPaper writes an overview of every imported paper. The reading-first strategy already says the overview should appear only after the reader's own first answer. Lucilio's default is the stricter one and matches what the owner asked for on this date.

### Three ways to align, from least work to most

1. **One page of shared principles**, written once from the table above and named in both repositories. No code.
2. **Lucilio as the reading ground for method.** The owner asked for "proper epistemology". Lucilio has entries on ancient skepticism ("inquiry and suspension") and pragmatism ("inquiry as a revisable practice"). The content pack has no entry on how a claim is tested in science (searched for "falsif", "Popper" and "scientific method"). One such reading there would also be the source the draft path lacks. It is new editorial content with sources to verify.
3. **A link between the two services** (one account, or a Lucilio question that opens an OpenPaper project). Not recommended. Lucilio holds private writing, and its contract keeps it apart from "sibling research data".

Recommendation: none of the three now. The owner named time as the first cause, and the first guided pass has not started. The first option is cheap and can wait for that pass. The second is worth a decision only after the pass shows whether the method questions are where the owner gets stuck.

## Carried out on 2026-12-14

Owner instruction: "approve the guide arrangement and do the housekeeping".

In `ai-safety` (three commits on `main`, as that repository does):

- `a413741`: the open work of 2026-12-12 as it stood: the status entries, slide revision 17 with its build scripts and pictures, the narration, the related-work slide and the owner's scratch notes.
- `eb60702`: decision D-078 with the owner's words, a status entry of 2026-12-14 that holds the seven guide rules and the next steps, a status of the same date in the project list and in the capstone README, and a sixth step in "How to add a project".
- `01cb9fa`, on the owner's later word "proceed": two lines in section 9 of `AGENTS.md` (a research session starts there; the owner writes and an assistant guides).
- Pushed to `origin/main` after `gh repo view` reported the remote private.
- Left out of the commits and still untracked: `slides/R2 2026 Manila Presentations.pdf` (13 MB, the work of other presenters) and two reply archives under `stage-p/group-3-2026-12-12/public-update/` (no reply archive is tracked there).
- `tools/check.py` before and after: 0 broken links, 2 synonym warnings in older files, 1 frontmatter failure on `scratch.md`, which was left as the owner wrote it.

In the Claude memory of the Linux account:

- Twelve research notes moved from this repository's memory to a new memory folder for `ai-safety`. Two notes that hold for the whole account (slides stay local; Exa access) stay here with a copy there.
- One new note here says that research sessions start in `ai-safety`.

In this repository (this record and `current.json` committed on `master` on the owner's word "proceed"; not pushed):

- `current.json`: the research status is cut from `next_action`, which now points to `ai-safety/STATUS.md` and to this record. The binding note that called the capstone folder unbound is corrected. A field `followup_2026_12_14` records the approval.
- The MEOS checkpoint of 2026-12-11, which described a slides session, is replaced by one for this session. The checkpoint of `ai-safety`, dated 2026-12-09 and about stage P, is replaced too. Both are local files outside git.

Not done, by design:

- No OpenPaper project, no folder and no binding for the hand pass. The owner creates the project first.
- No guide skill. A session in `ai-safety` learns the arrangement from `AGENTS.md` section 9, D-078 and the status entry. The moved notes load only for Claude Code in the Linux account, and whether it loads a memory folder made by hand is untested. The Windows account has its own memory and was not changed.
- No change to `monitor-justification-audit` or `lucilio`.
- No push of this repository. The `.meos` and `meos` changes that were open before this session stay uncommitted.
