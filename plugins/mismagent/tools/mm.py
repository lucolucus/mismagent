#!/usr/bin/env python3
"""mm — the deterministic tool of mismAgent 0.7 (Python 3 stdlib only).

Owns ALL the git and all the counting of the slice lifecycle; no prompt carries it. Works on the
git repository containing the cwd. One lifecycle per checkout: one slice at a time in doing (code
built in another worktree is integrated here before `mm built`, the human's commits kept as they
are; two slices in doing -> `stuck`); `start` records Base, the reviewer reviews Base..HEAD, a REWORK
adds commits, nothing reaches done/ without a PASS at HEAD and a green gate. Exit: 0 ok · 1 check/gate failure or refused precondition (one
line on stderr) · 2 usage. Files, parsed line by line (forgiving about whitespace and **bold**):
  CLAUDE.md `## mismagent`: `- key: value` — test, lint, smoke, max_file_lines (400), suppressions (0),
    max_map_chars (20000: the characters of ARCHITECTURE.md past which check warns),
    acceptance (tests/acceptance; comma-separated folders, for a build that wants tests elsewhere),
    suppress (the stack's own suppression markers, comma-separated plain text, counted beside the
    built-in ones; `none`: it has no other), tests (comma-separated folders of tests, beside tests/: no size limit there),
    shot (renders the app's screens: one $MM_SHOTS/<name>.png per name in $MM_DESIGN),
    timeout (1800: the seconds a test, lint or shot command may take; past it the command and its
    children are ended and the gate is red)
  .mismagent/examples/<capability>.md: | id | given | when | then | rule | req | release |, ids EX-<n>
    unique across the files; a `then` containing `(superseded by EX-<n>)` retires the row (no
    acceptance marker required). The old single .mismagent/examples.md is still read, with a warning
  .mismagent/brief.md: one page: decisions go to decisions/, a
    release's scope and open questions to releases/<release>.md
  .mismagent/releases/<release>.md: the release's goal and scope; its `## Open questions` empty
    (or `none`) once specified
  .mismagent/design/**: the human's approved artboards, as images (png, jpg, webp) beside any source
  .mismagent/slices/{todo,doing,done}/NN-name.md: Kind: (model|feature|fix|refactor — a refactor
    changes no behavior: one not done that declares `Behavior change:` is refused) Release: Examples: Design: Base: After: Built:,
    ## Question/Answer, ## Progress (the builder's notes) — After: lists slices (NN or stem) that
    must be done before it starts; Built: <round> is written by `mm built`, never by hand; Design:
    lists the artboards the slice's screens must look like (images under .mismagent/design/);
    Friction: <round>: <category>: <note> — one line per round, written by `mm built`; Gate:
    <round>: <seconds> — the gate's seconds that round (a command not run again counts the seconds of
    its run), written by `mm built`
  .mismagent/shots/<slice-stem|release>/<artboard name>.png: the app's screens, written by `mm shot`;
    a slice's stay on disk for its reviewer, never committed (shots/.gitignore ignores them all, its
    own line included); a release's are committed by `tag`, past it
  ARCHITECTURE.md: the map, the present only — check warns on a path it cites that no file or folder
    has (matched by whole segments: `Formato/` is any folder so named), a `file:line` reference
    (lines rot: name the symbol), a `slice NN` (history is git's) and more than max_map_chars
  .mismagent/reviews/{<slice-stem>,<release>}-<k>.md: VERDICT:, SHA:, LOOK: (a release: the
    artboard pairs that differ), FRICTION: — written by `mm review`
    (it refuses when HEAD moved since the reviewer read it); "at HEAD" = SHA (>= 7 hex) is a prefix of HEAD;
    a slice's PASS or REWORK has `## Conventions`: `- <kind>: <a file of the diff> — nothing | the finding`
    per kind of the skill the diff touches, or `- none: <why>`
  .mismagent/design-notes.md: one note per `- ` line (a numbered or paragraph line is warned: it
    escapes the count), `- RISK` a wrong result outside a diff; over NOTES_LIMIT with no refactor
    ready -> `design-pass`, and after a pass that left them -> `idle` (the human decides); a pass is the
    commit `mm designed` makes (`design pass …`; typed by hand, `Design pass`/`design-pass` too) ·
    <acceptance>/**: markers EX-<n> (not E501)
  .mismagent/conventions-proposals.md: one proposal per `- ` line (create or update a topic or a
    recipe): a plain one is the curator's to write from the code (`curate`); `- ask ` = the curator
    left it to the human (it rides on `start`, decided before the release review); `- now ` = the
    human decides it before the next slice starts
  .mismagent/stack-reviews/N-status.md: `state:` open|decided|done — any not done holds `next`
    (`idle`): the stack is in question until specify's review and its handoff are finished
  .claude/skills/conventions/**.md: the project's conventions skill, written by the curator from the
    landed code and by the human in /mismagent:conventions; every `path` it cites must exist (a topic's
    and a recipe's: those under ## Example); a references/ topic is one kind of code, with ## Where, Uses,
    Shape, Must, Never, Example; a references/practices/ topic is how the work is done, with ## Must,
    Never; a references/recipes/ topic is a gesture slices repeat across kinds, with ## When, Steps,
    Example, linked from SKILL.md (an unlisted one no builder finds). SKILL.md lists each
    kind under one of `## Kinds — local`, `## Kinds — cross-cutting`, `## Kinds — tests` (what the
    release review checks: hotspots, one traced path per topic, the gate running the tests); a
    plain `## Kinds` is warned, not refused
Design choices:
- Dirty tree = `git status` (which honours .gitignore) minus .mismagent/reviews/,
  .mismagent/design-notes.md and .mismagent/conventions-proposals.md (the reviewer writes them after
  the HEAD it reviewed; `mm land` commits them) and minus untracked run debris (__pycache__/, *.pyc,
  .pytest_cache/, *.db, *.sqlite*, *.log).
- Base = the HEAD `start` began from (a commit cannot carry its own SHA). A doing slice has work when
  Base..HEAD changes something outside .mismagent/; no work -> `build`. With work, a clean tree and
  no review at HEAD: `review` only if the slice's `Built:` is this round (reviews so far + 1),
  else `resume` — a builder cut before `mm built` has not finished. `mm built` runs the gate first,
  so no builder returns over a red gate.
- The verdict is the reviewer's, made by its blocking findings: no scores. The architect answers an
  escalation with VERDICT: DIRECT (-> `rework` following it) or PASS; a REWORK after a DIRECT ->
  `stuck` (human).
- A release with an open `- RISK` note is not reviewed: `design-pass` first (a risk leaves only as a
  slice). One still open after the last design pass touched the notes -> `idle`: the human decides.
- A DESIGN-PASS release review at HEAD asks for a pass unless a DESIGN-PASS review of that release
  came before it (one pass ran): then `confirm` — the human tags with `--why`, recorded as a
  decision, or asks for another pass. `tag` needs a review at HEAD.
- check --base guards REQUISITI*, requirements*.md (not requirements.txt, a dependency list), the
  examples and the conventions skill — a change made only by `specify`/`conventions` commits
  (`mm spec`, `mm conventions`; typed by hand, capitalised too; touching no code) since Base, an
  ancestor of HEAD, with nothing uncommitted, is the human's; an edit undone later (a revert, by
  hand) cancels out. A gate setting of CLAUDE.md that differs from Base's (test, lint, smoke,
  max_file_lines, suppressions, suppress, tests, acceptance, timeout, max_map_chars — not shot, the
  builder's to write) is a warning a key, never an error: a migration changes them, a builder must
  not loosen its own gate. A doing slice's `Base:` is mm's: check fails when it is no longer the
  one its file had in the last commit that moved it from todo/ to doing/ (`mm start`'s). A modified, renamed-and-edited or deleted acceptance file naming none of
  the doing feature/fix slice's examples (nor a superseded one) is a warning for the reviewer, who
  judges it against Base. `mm built` runs the gate with the slice's Base, so the builder sees what
  the reviewer will check.
- Sensors: suppressions over tracked code files outside .mismagent/; size also skips tests/, the
  acceptance folders and the `tests:` folders. The built-in markers are Python's, JavaScript's, Go's
  and Java's and stay as they are (no project turns red on an upgrade); the stack's own are the
  project's `suppress:` markers, each counted on a line that contains it as written (never a pattern;
  one under four characters: an error) — absent while a tracked source is in another language: one
  warning.
- No word cap on .mismagent/ as a whole: each thing has its file (a capability's examples, a
  decision, a release, a slice and its progress), so agents read the files they need, never the
  history whole; what lasts is kept current in the skill and ARCHITECTURE.md, not compacted.
- A release's spec holds together: each live example is named by a slice, each feature or fix slice
  names an example, its release file exists with no open question. `check` warns, one line a
  release; `check --release` refuses (specify closes on it); with all its slices done an example
  still in no slice holds the release (`idle`) and `tag` refuses it: promised, never built. So does
  an open question in its release file (a section opening with `none…` asks nothing; a question
  that waits for a later release is written in that release's file), and so does a missing `smoke:`
  (`skeleton` adds it: the release review runs the app). One predicate, `release_ready`, holds
  `next`, `review` and `tag` alike.
- A fix slice proves a bug with an example, like a feature; it starts before refactor slices, and
  both before the others.
- `park` puts a doing slice back in todo only while it has no work since Base (a stack change
  that must come first): half-done work never leaves doing unreviewed. A todo slice whose After:
  slices are not all done is skipped by `next`; when every todo slice waits -> `idle`.
- Look is proven like behavior: a slice with Design: is built only with a screen per artboard,
  rendered by the project's `shot` command at that commit (`mm built` runs it and leaves them on disk:
  a set per round in git grew a repository by hundreds of MB), so the reviewer judges the pair, never
  the diff alone; a release's pairs are rendered by `mm shot` and the set the human confirmed is
  committed by `tag`, force-added past a .gitignore. Shots of slices still tracked are warned.
- The conventions skill is a catalog of kinds of code, practices and recipes. A topic that is none (its
  sections missing), or a done model slice with no skill and no proposal -> `catalog` (the architect
  proposes the whole catalog as `- now ` lines) before anything else, even a slice in doing: the gate
  stays red until it lands; once proposed -> `conventions`.
- The suite runs once per code tree. `test` and `lint` read the code, and between `built`, the review and
  `land` only .mismagent/ moves (the card's headers, the review, the move to done). A command green on
  HEAD's tree without .mismagent/ is on record in .git/mismagent.gate/ (its seconds, when, the whole
  output of that run, and what the tracked files were on disk: each name as written, its type, mode,
  size, links and times of last write and last change, its directories' modes) and the next gate names the run instead of repeating it — only while
  repeating it would read the same files: the same commit's code, nothing uncommitted outside
  .mismagent/ (untracked debris too: the line says which file), and every tracked file on disk as
  that run left it. `check` always runs again. So the record promises what the run it stands for
  promised — this checkout, not a clone — and mm does not reason about what git fails to see (a
  name's case, a mode, a sparse checkout, a filter's bytes): it looks at the disk. Nothing is on
  record from a tree with a submodule, a red run, or a command that touched a tracked file (the
  command after it runs too); a run that starts drops what was on record for it, and one gate's
  commands run at a time in a checkout (a second gate waits, as long as two commands may take), so
  a red `--fresh` is never followed by a green, the old one or one still running; a changed `test:`
  or `lint:` runs again; `mm gate --fresh` runs whatever is on record (the release review does: one
  real run of the app's suite per release, by fresh eyes). The record is local and not signed: an
  agent that wrote there by hand would forge a green, as one that typed `Built:` would — the release
  review's fresh run is what bounds it. Not seen: a test that reads .mismagent/; what no commit holds
  (an ignored file, a simulator, the network); a tracked file rewritten with its size and both its
  times kept (two writes in one tick of a filesystem that keeps whole seconds); a directory's ACL:
  `--fresh`.
- Friction is the method's, never the code's: `mm built` requires `--friction "<category>: <note>"`
  or `none` (validated before the gate), `mm review` takes it optionally; `mm log` counts them and
  reads rounds, doubts and wall-clock of the landed slices and the gate's seconds of each built round
  (the measure a faster gate would be decided on) from the files and git: no state file.
- Look is accepted on the record: a release review names the artboard pairs that differ (`--look`,
  required when a slice of the release has Design:); `tag` needs `--why` for those as for a
  DESIGN-PASS — a look difference alone is no DESIGN-PASS.
- Builders, reviewers and the architect only propose conventions; the curator writes them. A plain
  proposal and no slice doing -> `curate` (before `start`, before a release review): the curator
  writes or fixes the skill from the landed code — a topic, a recipe, or nothing — and `mm curated`
  commits it (subject `curated …`; never with a slice doing: that slice's gate would read it as a
  change to the human's file), refusing a skill that does not hold together or missing, and
  marking `- ask ` every plain proposal still there, so the same curation is never asked twice.
  The human reads it after, and corrects it in /mismagent:conventions: the flow does not wait.
  `- ask ` (a rule only the human changes) rides on `start` (`proposals`: the human is told) and
  -> `conventions` only when no slice can start or before a release is reviewed; `- now ` (a
  catalog, a stack migration's transition, adopted code) -> `conventions` before the next slice
  and before the curator. A done model slice, no skill and no plain proposal -> `conventions` or
  `catalog` as before.
- A slice review shows the conventions it checked: `gate --base` names the kinds of the skill and
  the review table, and `review` refuses a PASS or a REWORK of a slice whose `## Conventions` names
  no kind with a file of the diff (or `- none: <why>`), or a kind the skill does not have. It
  proves a line was written, not a topic read: the release review's fresh eyes bound it, as for
  `Built:`. No well-formed kind in the skill, or no file changed outside .mismagent/: nothing asked.
- `spec` is the human's commit beside a build (specify in another session, this checkout): the spec
  paths only (brief, event storm, releases, examples, slices/todo, decisions, design, stack reviews),
  with the subject check --base reads as the human's. It refuses a spec that does not hold together
  (check's errors under .mismagent/, whichever file), a rename across the spec paths, a path staged
  with other content than the tree's; paths as committed already: no commit, the index reconciled.
  Its siblings, same rules: `conventions` for the conventions session (the skill, proposals and
  design notes whole; a decision or the map only as a file it names; with --slice the slice it
  answered; held by check's errors naming the skill or a file it commits) and `designed` for the
  architect's design pass (design notes and proposals whole; the map, decisions, slices/todo and
  release files only as files it names) — always a commit, empty when the pass changed nothing: the
  subject is what `next` reads, so no agent types one by hand. Named, never a folder: specify, a
  builder and the architect write in the same folders, and a folder says nothing of whose a file is;
  what stays uncommitted there is listed, not taken.
- Every commit mm makes goes through `publish`: the tree's state of the named paths, built in an
  index of its own and set on HEAD only if HEAD is still the commit the preconditions were checked
  on (a commit beside us meanwhile -> refused, the files put back, run again; `spec`, `conventions`
  and `designed` select, check and build again, three times). The shared index is never staged, so a
  builder's commit beside us carries nothing of ours; afterwards the shared index follows HEAD on
  those paths alone. A tag names the commit it was checked on. One HEAD is read under the lock,
  checked and published: never one for the check and another for the parent. Published but the
  shared index could not follow (an index.lock beside us past ten tries): the commit stands, said as
  such, nothing put back. Every publish goes on record before the ref moves (.git/mismagent.cut: its
  commit, the index entries it found, stage by stage) and off it once the index has followed — on
  the entries still as found, there too; cut in between, the next move under the lock resets the
  entries still as that publish found them, and no other. A record that cannot be read or written
  refuses the move, with nothing committed. mm's state moves, `spec`, `conventions` and `designed` take one lock
  (.git/mismagent.lock, an OS lock held for the process's life: a crash releases it; waited for up
  to LOCK_WAIT s; without flock, Windows, the file itself, never taken over: the human removes a
  dead one), taken before the state is read; `land` and `tag` check their preconditions again after
  the gate, which takes a while and holds no lock. A refused publish puts the slice file back byte
  for byte; review drafts are never in a commit (the review files are named one by one) and go only
  once the commit stands.
- A specify commit of spec paths changes no code, nor does the `review: <release>` commit `tag` makes
  of the review's own files: a review at the commit below either is still at HEAD (`code_heads`:
  single-parent commits whose diff from the parent touches those paths alone, renames undone, a
  merge never), so `land`, `tag`, `built`, `review` and `next` read through them — and a `tag` cut
  after its review commit finishes at the next run. Every move starts by healing mm's own leftover:
  a path mm publishes whose index entry differs from HEAD while the tree agrees with HEAD (a
  reconciliation cut after the ref moved) follows HEAD again; nothing else of the index is touched.
- The tree dirty with spec paths alone -> `next` says `wait` (specify is writing: nothing starts,
  builds or lands; `minutes` since its last write, for the conductor to tell the human past a
  while); `start`, `built`, `land`, `review`, `tag` and the gate's base check name specify's files
  when they refuse: nobody commits them but `spec`. What stays open: a builder's own `git commit -a`
  or `git add -A` of the human's file (the prompt forbids it; check --base then refuses the slice
  until the human puts the file back as at Base in a commit of its own and `spec`s it again), a raw
  commit between HEAD's move and the index's reconciliation (the builder's commit then reverts the
  spec file; the next `spec` commits it again, the excursion cancels in check --base), and two
  sessions writing one file in the same minute.
"""
import argparse
import fnmatch
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
try:
    import fcntl
except ImportError:  # Windows: the lock is the file, created exclusively
    fcntl = None

KINDS = ("model", "feature", "fix", "refactor")
PROVING = ("feature", "fix")  # a slice of these kinds proves examples: it names at least one
STATES = ("todo", "doing", "done")
M = ".mismagent"
EXAMPLES, OLD_EXAMPLES, BRIEF = M + "/examples", M + "/examples.md", M + "/brief.md"
RELEASES = M + "/releases"
DESIGN, SHOTS = M + "/design", M + "/shots"
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")
NOTES, REVIEWS = M + "/design-notes.md", M + "/reviews"
TOPIC_SECTIONS = ("Where", "Uses", "Shape", "Must", "Never", "Example")  # a topic is one kind of code
PRACTICE_SECTIONS = ("Must", "Never")  # references/practices/: how the work is done here
RECIPE_SECTIONS = ("When", "Steps", "Example")  # references/recipes/: a gesture slices repeat across kinds
SKILL, PROPOSALS = ".claude/skills/conventions", M + "/conventions-proposals.md"
STACK_REVIEWS = M + "/stack-reviews"
SPEC = (BRIEF, M + "/event-storm.md", RELEASES, EXAMPLES, OLD_EXAMPLES, M + "/slices/todo", M + "/decisions",
        DESIGN, STACK_REVIEWS)  # what specify writes: the human's spec, committed by `mm spec` beside a build
KIND_SECTION = re.compile(r"kinds\s*[—–-]+\s*(local|cross-cutting|tests)", re.I)
TOPIC_LINK = re.compile(r"references/[\w./-]+\.md")
FRICTION = ("spec", "tool", "conventions", "env", "context", "review")  # the method's, never the code's
FRICTION_WORDS = 15
CITED = re.compile(r"`([\w.\-/]+)`")
MAP = "ARCHITECTURE.md"
# `mm conventions` and `mm designed` commit their own paths whole, and of the paths they share with specify, a
# builder or each other only the files the caller names: a folder says nothing of whose its files are
DECIDED, DECIDED_NAMED = (SKILL, PROPOSALS, NOTES), (M + "/decisions", MAP)  # the conventions session's
CURATED = (SKILL, PROPOSALS)  # the curator's: the skill it wrote from the code, the proposals it handled
PASSED, PASSED_NAMED = (NOTES, PROPOSALS), (MAP, M + "/decisions", M + "/slices/todo", RELEASES)  # a design pass's

IGNORED_DIRTY = (REVIEWS + "/", NOTES, PROPOSALS, SHOTS + "/")
DEBRIS = re.compile(r"(^|/)(__pycache__|\.pytest_cache)/|\.pyc$|\.db$|\.sqlite[^/]*$|\.log$")
EX_ID = re.compile(r"^EX-\d+$")
EX_MARK = re.compile(r"(?<![\w-])EX-\d+(?!\d)")
SUPERSEDED = re.compile(r"\(\s*superseded\s+by\s+EX-\d+\s*\)", re.I)
BEHAVIOR_CHANGE = re.compile(r"^[-*\s]*(?:\*\*)?behaviou?r change(?:\*\*)?\s*:", re.M | re.I)
SUPPRESS = re.compile(r"noqa|pylint:\s*disable|eslint-disable|@SuppressWarnings|type:\s*ignore|nolint")
SUPPRESS_COVERS = {".py", ".js", ".mjs", ".cjs", ".jsx", ".go", ".java"}  # the languages SUPPRESS speaks; a source
# in any other (a shell script's `shellcheck disable` too) is warned until `suppress:` names the stack's markers
MARKER_MIN = 4  # a marker of `suppress:` shorter than this (`#`, `//`) would count ordinary lines
GATE_KEYS = ("test", "lint", "smoke", "max_file_lines", "suppressions", "suppress", "tests", "acceptance", "timeout",
             "max_map_chars")  # the gate's own settings: changed since Base, the reviewer judges it (`shot` is the builder's)
SOURCE_EXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt",
              ".kts", ".rb", ".cs", ".c", ".h", ".cc", ".cpp", ".hpp", ".swift", ".php", ".scala",
              ".vue", ".svelte", ".dart", ".ex", ".exs", ".lua", ".sh", ".m", ".fs", ".clj"}
FILE_EXT = SOURCE_EXT | {".yml", ".yaml", ".json", ".toml", ".xml", ".plist", ".md", ".gradle", ".xcconfig",
                        ".entitlements", ".storyboard", ".cfg", ".ini", ".txt", ".lock", ".html", ".css", ".sql"}
SLICE_REF = re.compile(r"\bslices?\s+\d+", re.I)
LINE_REF = re.compile(r"[\w-]+(?:%s):\d+" % "|".join(re.escape(e) for e in sorted(SOURCE_EXT, key=len, reverse=True)))
MAX_REWORK, MAX_DESIGN_PASSES, NOTES_LIMIT = 2, 1, 5
LOCK_WAIT, LOCK_STALE = 30, 600  # seconds: how long mm waits for another mm here; past which a lock is a crash's
ROOT = "."

class Refused(Exception):
    """A refused precondition or a failure: one line on stderr, exit 1."""

class Unreconciled(Exception):
    """Published, but the shared index could not follow HEAD on the paths: the commit stands, nothing is
    put back; the index is reconciled by hand (`git reset -- <paths>`). One line on stderr, exit 1."""

def need(ok, msg):
    if not ok:
        raise Refused(msg)

def plain_env():
    """The environment for git: an index of the caller's own (GIT_INDEX_FILE) is never mm's."""
    return {k: v for k, v in os.environ.items() if k != "GIT_INDEX_FILE"}

def git(*args, check=True, env=None):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, env=env or plain_env())
    if check and p.returncode:
        msg = (p.stderr or p.stdout).strip().splitlines()
        raise Refused("git %s: %s" % (args[0], msg[-1] if msg else "failed"))
    return p.stdout

def head():
    return git("rev-parse", "HEAD").strip()

def git_dir():
    return os.path.join(ROOT, git("rev-parse", "--git-dir").strip())

class locked:
    """mm's state moves and `spec` one at a time in a checkout: an OS lock on .git/mismagent.lock, held
    for the process's life (a crash releases it; a pid reused means nothing), waited for up to LOCK_WAIT
    seconds ($MM_LOCK_WAIT). Without flock (Windows): the file itself, created exclusively, released by
    its owner, taken past LOCK_STALE."""
    def __enter__(self):
        self.path = os.path.join(git_dir(), "mismagent.lock")
        deadline = time.time() + float(os.environ.get("MM_LOCK_WAIT", LOCK_WAIT))
        while True:
            try:
                if fcntl:
                    fd = os.open(self.path, os.O_CREAT | os.O_RDWR)
                    try:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        os.close(fd)
                        raise FileExistsError(self.path)
                else:  # the file itself: never taken over (age proves nothing), the human removes a dead one's
                    fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
            except FileExistsError:
                need(time.time() < deadline, "another mm (pid %s) holds %s: run it again in a moment%s"
                     % (read(os.path.relpath(self.path, ROOT)).strip() or "?", os.path.relpath(self.path, ROOT),
                        "" if fcntl else "; no mm running, remove the file"))
                time.sleep(0.05)
                continue
            os.ftruncate(fd, 0)
            os.write(fd, ("%d" % os.getpid()).encode())
            self.fd = fd
            heal()
            return self

    def __exit__(self, *exc):
        if fcntl:
            fcntl.flock(self.fd, fcntl.LOCK_UN)
        os.close(self.fd)
        if not fcntl:
            try:
                os.remove(self.path)
            except FileNotFoundError:
                pass

GATED = "mismagent.gate"  # in .git, a folder: per code tree, the green run of each gate command — its seconds, when — and its output
GATED_KEEP = 5  # code trees remembered: a round's (built, reviewed, landed) and a release's are the newest
CUT = "mismagent.cut"  # in .git: a JSON line per publish under way — its commit, and each path's entry in the shared index before it

def index_entries(paths):
    """{path: its entries in the shared index under these paths, `<mode> <blob> <stage>` each, `;` between
    the stages of a conflict}."""
    out = {}
    for rec in git("--literal-pathspecs", "ls-files", "-s", "-z", "--", *paths, check=False).split("\0") if paths else []:
        if rec:
            meta, path = rec.split("\t", 1)
            out[path] = (out[path] + ";" if path in out else "") + meta
    return out

def cuts(keep=None):
    """The publishes on record; with keep, the record replaced by those in one move (none: removed). A
    record mm cannot read or write refuses the move: it is the only trace of what an interrupted
    publish left in the index."""
    path = os.path.join(git_dir(), CUT)
    rel = os.path.relpath(path, ROOT)
    try:
        if keep is None:
            recs = []
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    recs = [json.loads(line) for line in f if line.strip()]
            if all(isinstance(r, dict) and isinstance(r.get("commit"), str) and isinstance(r.get("entries"), dict)
                   for r in recs):
                return recs
            raise ValueError("not a publish record")
        if keep:
            with open(path + ".new", "w", encoding="utf-8") as f:
                f.write("".join(json.dumps(rec) + "\n" for rec in keep))
                f.flush()
                os.fsync(f.fileno())
            os.replace(path + ".new", path)
        elif os.path.exists(path):
            os.remove(path)
        return keep
    except (OSError, ValueError) as e:
        raise Refused("%s: %s (%s) — it records what an interrupted mm commit left in the index: `git status` "
                      "shows it (`git reset -- <path>` puts a path of mm's back on HEAD), then remove the file"
                      % (rel, "cannot be read" if keep is None else "cannot be written", e))

def follow(entries):
    """The shared index follows HEAD on each of these paths still holding the entries on record — what a
    publish found there. Entries changed since (a version someone staged, a merge's conflict stages) are
    theirs. -> git's last error line, or "" once it has."""
    now = index_entries(list(entries))
    stale = [x for x, was in entries.items() if now.get(x, "") == was]
    p = subprocess.run(["git", "--literal-pathspecs", "reset", "-q", "--", *stale], cwd=ROOT, capture_output=True,
                       text=True, env=plain_env()) if stale else None
    return (p.stderr.strip().splitlines() or ["git reset failed"])[-1] if p and p.returncode else ""

def heal():
    """mm's own leftover, under the lock: a publish on record (cut after the ref moved — a crash, an
    index.lock beside it) whose commit is in HEAD's history has the shared index follow HEAD on each of
    its paths still holding the entries that publish found there. A publish whose commit never landed
    left nothing; one git cannot place (an error, not an answer) and a path that cannot be reset yet stay
    on record."""
    recs, keep = cuts(), []
    for rec in recs:
        landed = subprocess.run(["git", "merge-base", "--is-ancestor", rec["commit"], "HEAD"], cwd=ROOT,
                                capture_output=True, env=plain_env()).returncode
        if landed not in (0, 1) or (not landed and follow(rec["entries"])):  # 1 alone says "never landed"
            keep.append(rec)
    if keep != recs:
        cuts(keep)

def publish(paths, message, expect, force=False, allow_empty=False):
    """Commits the tree's state of these paths on top of expect, in an index of its own: the shared index
    is never staged, and whatever else is staged or dirty stays as it is. HEAD must still be expect when
    the ref moves (a commit beside us meanwhile -> Refused: the caller puts its files back and is run
    again). Paths as committed already: no commit — unless allow_empty (the subject is the record: no path
    is fine then). -> (HEAD, committed); then the shared index follows HEAD on these paths alone (an
    index.lock beside us: ten tries, then Unreconciled: the commit stands). Before the ref moves, the
    commit and the shared index's entries under the paths go on record (`cuts`), off it once the index has
    followed: cut in between, the next move under the lock heals exactly those."""
    for leftover in glob.glob(os.path.join(git_dir(), "mismagent-*.index*")):  # a crashed mm's
        if time.time() - os.path.getmtime(leftover) > LOCK_STALE:
            os.remove(leftover)
    index = os.path.join(git_dir(), "mismagent-%d.index" % os.getpid())
    env = dict(plain_env(), GIT_INDEX_FILE=index)
    try:
        git("read-tree", expect, env=env)
        if paths:  # none: `git add -A --` would take the whole tree
            git("--literal-pathspecs", "add", "-A", *(["-f"] if force else []), "--", *paths, env=env)
        tree = git("write-tree", env=env).strip()
        if tree == git("rev-parse", expect + "^{tree}").strip() and not allow_empty:
            new, committed = expect, False
        else:
            new, committed = git("commit-tree", tree, "-p", expect, "-m", message, env=env).strip(), True
            if paths:  # on record before the ref moves; a record that cannot be written: Refused, nothing moved
                was = index_entries(paths)
                entries = {x: was.get(x, "") for x in set(was) | set(
                    git("--literal-pathspecs", "ls-files", "-z", "--", *paths, env=env).split("\0")) if x}
                cuts(cuts() + [{"commit": new, "entries": entries}])
            moved = subprocess.run(["git", "update-ref", "-m", message, "HEAD", new, expect], cwd=ROOT,
                                   capture_output=True, env=plain_env()).returncode
            if moved:
                off_record(new)
            need(not moved, "HEAD moved while committing (%s): run it again" % message)
    finally:
        for leftover in (index, index + ".lock"):
            if os.path.exists(leftover):
                os.remove(leftover)
    if not paths:  # nothing of the shared index is ours (`git reset --` would take it whole)
        return new, committed
    for _ in range(10):  # the shared index follows HEAD on these paths; the rest of it is not ours
        if committed:  # the entries on record, those still as found: one staged since is its stager's
            failed = follow(entries)
        else:
            p = subprocess.run(["git", "--literal-pathspecs", "reset", "-q", "--", *paths], cwd=ROOT,
                               capture_output=True, text=True, env=plain_env())
            failed = (p.stderr.strip().splitlines() or ["?"])[-1] if p.returncode else ""
        if not failed:
            off_record(new)
            return new, committed
        time.sleep(0.2)
    raise Unreconciled("%s published as %s, but the index could not follow (%s): `%s`, or the next mm move heals it"
                       % (message, new[:12], failed, shlex.join(["git", "reset", "--", *paths])))

def off_record(commit):
    """A publish done with, off the record. The commit stands or never landed either way: a record that
    cannot be rewritten now is the next move's to deal with, never a reason to put files back."""
    try:
        recs = cuts()
        if any(rec["commit"] == commit for rec in recs):
            cuts([rec for rec in recs if rec["commit"] != commit])
    except Refused:
        pass

def snapshot(rel):
    """A file as it is, byte for byte, with its mode: what a refused publish puts back."""
    with open(os.path.join(ROOT, rel), "rb") as f:
        return f.read(), os.stat(os.path.join(ROOT, rel)).st_mode

def restore(rel, snap, dest=None):
    """Puts a slice file back as snapshot took it (dest: the moved copy, removed)."""
    if dest and os.path.exists(os.path.join(ROOT, dest)):
        os.remove(os.path.join(ROOT, dest))
    with open(os.path.join(ROOT, rel), "wb") as f:
        f.write(snap[0])
    os.chmod(os.path.join(ROOT, rel), snap[1])

def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""

def config(text=None):
    """CLAUDE.md `## mismagent` as {key: value}; text: the file as it was at another commit."""
    cfg, inside = {}, False
    for line in (read("CLAUDE.md") if text is None else text).splitlines():
        s = line.strip()
        if s.startswith("#"):
            inside = re.fullmatch(r"##\s+mismagent\s*", s, re.I) is not None
            continue
        m = re.match(r"^[-*]\s*([\w-]+)\s*:\s*(.*)$", s)
        if inside and m:
            v = m.group(2).strip()
            cfg[m.group(1).lower()] = v[1:-1] if len(v) > 1 and v[0] == v[-1] == "`" else v
    return cfg

def cfg_int(cfg, key, default):
    return int(cfg[key]) if cfg.get(key, "").isdigit() else default

def example_files():
    old = [OLD_EXAMPLES] if os.path.isfile(os.path.join(ROOT, OLD_EXAMPLES)) else []
    return old + sorted(r for r in walk(EXAMPLES) if r.endswith(".md"))

def examples(sources=None):
    """-> (rows [{id, release, superseded, file}], errors); sources: [(file, its text)] in place of the
    example files on disk (those of a commit)."""
    rows, errors = [], []
    for rel, n, line in ((rel, n, line) for rel, text in (sources if sources is not None else
                                                           [(rel, read(rel)) for rel in example_files()])
                         for n, line in enumerate(text.splitlines(), 1)):
        s = line.strip()
        if not s.startswith("|") or ("-" in s and re.fullmatch(r"[|:\-\s]+", s)):
            continue
        cells = [c.strip() for c in (s[1:-1] if s.endswith("|") and len(s) > 1 else s[1:]).split("|")]
        if cells[0].lower() == "id":
            continue
        where = "%s:%d" % (rel, n)
        if len(cells) != 7:
            errors.append("%s: %d columns, expected 7 (id given when then rule req release)"
                          % (where, len(cells)))
        elif not EX_ID.match(cells[0]):
            errors.append("%s: id %r is not EX-<n>" % (where, cells[0]))
        elif not cells[6]:
            errors.append("%s: %s has no release" % (where, cells[0]))
        else:
            rows.append({"id": cells[0], "release": cells[6], "file": rel,
                         "superseded": bool(SUPERSEDED.search(cells[3]))})
    ids = [r["id"] for r in rows]
    errors += ["duplicate example id %s (%s)" % (i, ", ".join(r["file"] for r in rows if r["id"] == i))
               for i in sorted(set(ids)) if ids.count(i) > 1]
    return rows, errors

def parse_slice(state, name):
    rel = "%s/slices/%s/%s" % (M, state, name)
    s = {"state": state, "stem": name[:-3], "path": rel, "kind": "", "release": "",
         "examples": [], "bad_examples": [], "design": [], "base": "", "after": [], "built": 0,
         "friction": [], "gate": [], "answers": 0}
    num = re.match(r"(\d+)", name)
    s["num"] = int(num.group(1)) if num else 10 ** 9
    sections = []  # [heading, non-empty lines], in order
    for line in read(rel).splitlines():
        st = line.strip()
        h = re.match(r"^##\s+(.*)$", st)
        if h:
            sections.append([h.group(1).strip().lower(), []])
            continue
        fm = re.match(r"^friction\s*:\s*(\d+)\s*:\s*(.+)$", st.lstrip("-* ").replace("**", ""), re.I)
        if fm and not sections:
            s["friction"].append((int(fm.group(1)), fm.group(2).strip()))
            continue
        gm = re.match(r"^gate\s*:\s*(\d+)\s*:\s*(\d+)", st.lstrip("-* ").replace("**", ""), re.I)
        if gm and not sections:
            s["gate"].append((int(gm.group(1)), int(gm.group(2))))
            continue
        if sections:
            if st:
                sections[-1][1].append(st)
            continue
        hm = re.match(r"^(kind|release|examples|design|base|after|built)\s*:\s*(.*)$", st.lstrip("-* ").replace("**", ""), re.I)
        if hm:
            key, val = hm.group(1).lower(), hm.group(2).strip()
            if key == "examples":
                toks = [t for t in re.split(r"[,\s]+", val) if t and t not in ("-", "—", "none")]
                s["examples"] = [t for t in toks if EX_ID.match(t)]
                s["bad_examples"] = [t for t in toks if not EX_ID.match(t)]
            elif key == "design":
                s["design"] = [t for t in re.split(r"[,\s]+", val) if t and t not in ("-", "—", "none")]
            elif key == "after":
                s["after"] = [t for t in re.split(r"[,\s]+", val) if t and t not in ("-", "—", "none")]
            elif key == "built":
                s["built"] = int(val) if val.isdigit() else 0
            else:
                s[key] = val.split()[0] if val else ""
    s["kind"] = s["kind"].lower()
    q = max((i for i, (name, _) in enumerate(sections) if name == "question"), default=-1)
    answered = max((i for i, (name, body) in enumerate(sections) if name == "answer" and body), default=-1)
    s["blocked"] = q > answered and bool(sections[q][1])  # an empty ## Answer answers nothing
    s["answers"] = sum(1 for name, body in sections if name == "answer" and body)
    return s

def ls(rel):
    d = os.path.join(ROOT, rel)
    return sorted(os.listdir(d)) if os.path.isdir(d) else []

def slices():
    return [parse_slice(st, n) for st in STATES for n in ls("%s/slices/%s" % (M, st)) if n.endswith(".md")]

def find_slice(arg, sls):
    stem = os.path.basename(arg)
    stem = stem[:-3] if stem.endswith(".md") else stem
    hits = [s for s in sls if s["stem"] == stem] or [s for s in sls if s["stem"].startswith(stem + "-")]
    need(len(hits) == 1, "slice %r: %s" % (arg, "not found" if not hits else "ambiguous"))
    return hits[0]

def dep(ref, sls):
    """The slice an After: reference names (its number or its stem), or None."""
    hits = [s for s in sls if s["stem"] == ref or (ref.isdigit() and s["num"] == int(ref))]
    return hits[0] if len(hits) == 1 else None

def waits_for(s, sls):
    """The After: references of s not yet done."""
    return [r for r in s["after"] if not (dep(r, sls) and dep(r, sls)["state"] == "done")]

def open_stack_reviews():
    """Stack reviews whose N-status.md does not say `state: done` (specify's review, then handoff)."""
    rels = [r for r in ls(STACK_REVIEWS) if r.endswith("-status.md")]
    return [r[:-len("-status.md")] for r in rels if not re.search(
        r"^[-*\s]*state\s*:\s*(?:\*\*\s*)?done\b", read("%s/%s" % (STACK_REVIEWS, r)).replace("**", ""),
        re.M | re.I)]

def reviews(prefix):
    """-> [{k, verdict, sha, path}] of <prefix>-<k>.md sorted by k."""
    out = []
    for name in ls(REVIEWS):
        m = re.fullmatch(re.escape(prefix) + r"-(\d+)\.md", name)
        if not m:
            continue
        path = "%s/%s" % (REVIEWS, name)
        text = read(path)
        v = re.search(r"^[\s*_>-]*VERDICT[\s*_]*:[\s*_]*([A-Za-z-]+)", text, re.M | re.I)
        sha = re.search(r"^[\s*_>-]*SHA[\s*_]*:[\s*_`]*([0-9a-fA-F]+)", text, re.M | re.I)
        look = re.search(r"^LOOK:\s*(\d+)", text, re.M)
        fr = re.search(r"^FRICTION:\s*(.+)$", text, re.M)
        out.append({"k": int(m.group(1)), "verdict": v.group(1).upper() if v else "", "path": path,
                    "sha": sha.group(1).lower() if sha else "", "look": int(look.group(1)) if look else 0,
                    "friction": fr.group(1).strip() if fr else ""})
    return sorted(out, key=lambda r: r["k"])

def transparent(sha):
    """The parent of a commit a review reads through — `specify …` touching spec paths alone, or the
    `review: <release>` commit `tag` makes of the review's own files (reviews, shots, a decision): no code
    in either; a rename as its two paths; none is fine; a single parent — else None."""
    parents = git("rev-list", "--parents", "-n", "1", sha, check=False).split()[1:]
    subject = git("log", "-1", "--format=%s", sha, check=False).strip()
    if subject.startswith("specify") and HUMAN_COMMIT.match(subject):
        ok = in_spec
    elif subject.startswith("review: "):
        ok = lambda f: any(f == p or f.startswith(p + "/") for p in (REVIEWS, SHOTS, M + "/decisions"))  # noqa: E731
    else:
        return None
    if len(parents) != 1:
        return None
    files = git("diff-tree", "-r", "--no-renames", "--name-only", "-z", parents[0], sha, check=False).split("\0")
    return parents[0] if all(ok(f) for f in files if f) else None

def code_heads(sha):
    """sha and, below it, the commits reached only through transparent ones (specify's of spec paths, a
    review's own): a review at any of them is at HEAD. The last is the code's HEAD."""
    out = [sha]
    for _ in range(200):
        parent = transparent(out[-1])
        if not parent:
            break
        out.append(parent)
    return out

def at_head(revs, sha):
    heads = code_heads(sha)
    hits = [r for r in revs if len(r["sha"]) >= 7 and any(h.startswith(r["sha"]) for h in heads)]
    return hits[-1] if hits else None

def said(r, text):
    return "review %d %s" % (r["k"], text)

def status():
    """-> [(xy, path, old)] of `git status`, NUL-delimited (a quoted name is read as it is); old is a
    rename's or copy's source."""
    out, toks, i = [], git("status", "--porcelain", "-z", "--untracked-files=all").split("\0"), 0
    while i < len(toks) and toks[i]:
        xy, path, old = toks[i][:2], toks[i][3:], None
        if xy[0] in "RC":
            i += 1
            old = toks[i]
        out.append((xy, path, old))
        i += 1
    return out

def dirty_files():
    """What makes the tree dirty: `git status` minus what the reviewer writes and run debris."""
    return [p for xy, p, _ in status()
            if not (any(p == i or p.startswith(i) for i in IGNORED_DIRTY) or (xy == "??" and DEBRIS.search(p)))]

def dirty():
    return bool(dirty_files())

def under(p, paths):
    return any(p == s or p.startswith(s + "/") for s in paths)

def in_spec(p):
    return under(p, SPEC)

def spec_dirt():
    """The dirty files when they are spec paths and nothing else: specify is writing beside the build."""
    files = dirty_files()
    return files if files and all(in_spec(f) for f in files) else []

def clean(why):
    """Refuses a dirty tree, naming specify's files in it: those are a wait, never a commit."""
    files = dirty_files()
    spec = [f for f in files if in_spec(f)]
    how = (" — specify is writing beside you (%s): wait a minute and run it again; never commit them" % ", ".join(spec)
           if spec and len(spec) == len(files) else
           " — among them specify's (%s): never commit those" % ", ".join(spec) if spec else "")
    need(not files, "the tree is dirty%s%s" % (": " + why if why else "", how))

def walk(top):
    for dirpath, _, names in os.walk(os.path.join(ROOT, top)):
        for name in names:
            yield os.path.relpath(os.path.join(dirpath, name), ROOT)

def folders(key):
    """The folders a key of CLAUDE.md ## mismagent lists, comma-separated."""
    return [d for d in (d.strip().strip("`").strip().strip("/") for d in config().get(key, "").split(",")) if d]

def acceptance():
    """The acceptance folders: CLAUDE.md `acceptance:` (comma-separated), else tests/acceptance."""
    return folders("acceptance") or ["tests/acceptance"]

def stack_markers(cfg):
    """`suppress:` — the stack's own suppression markers, comma-separated, each counted on a line that
    contains it as written (plain text, never a pattern: nothing to hang on, nothing to match by accident),
    beside SUPPRESS; `none` or `-`: it has no other. -> (the markers, errors)."""
    v = cfg.get("suppress", "")
    own = [] if v.lower() in ("none", "-", "—") else [m for m in (m.strip().strip("`").strip() for m in v.split(",")) if m]
    short = [m for m in own if len(m) < MARKER_MIN]
    return ([m for m in own if m not in short],
            ["CLAUDE.md ## mismagent: suppress: %r is too short for a marker (%d characters at least): it would "
             "count ordinary lines" % (m, MARKER_MIN) for m in short])

def markers():
    """-> {EX-id: [files]} from the acceptance folders."""
    found = {}
    for rel in (r for d in acceptance() for r in walk(d)):
        for ex in set(EX_MARK.findall(read(rel))):
            found.setdefault(ex, []).append(rel)
    return found

def unmarked(s, marks, retired):
    """The slice's examples with no acceptance marker (a superseded one needs none)."""
    return [ex for ex in s["examples"] if ex not in marks and ex not in retired]

def artboard(ref):
    """The repo path of a Design: reference (from the root, or from .mismagent/design/)."""
    ref = ref.strip("`")
    return ref if ref.startswith(DESIGN + "/") else "%s/%s" % (DESIGN, ref)

def design_errors(s):
    """Each Design: reference must be an image under .mismagent/design/, there to be read."""
    out = []
    for ref in s["design"]:
        rel = artboard(ref)
        if "://" in ref:
            out.append("%s: Design: %s is a link: the artboard is read from the repository — export it "
                       "as an image into %s/ (specify)" % (s["path"], ref, DESIGN))
        elif not rel.lower().endswith(IMAGE_EXT):
            out.append("%s: Design: %s is not an image (%s): export the artboard as one" % (
                s["path"], ref, " ".join(IMAGE_EXT)))
        elif ".." in rel.split("/") or not os.path.isfile(os.path.join(ROOT, rel)):
            out.append("%s: Design: %s does not exist under %s/" % (s["path"], ref, DESIGN))
    return out

def seconds(cfg):
    """`timeout:` of CLAUDE.md ## mismagent: the most a test, lint or shot command may take."""
    v = cfg.get("timeout", "")
    return int(v) if v.isdigit() and int(v) > 0 else 1800

def run(cmd, env=None):
    """Runs a project command in a process group of its own; -> (returncode, output, timed out).
    Past the timeout the whole group is ended (TERM, then KILL): a hung child never holds the flow."""
    p = subprocess.Popen(cmd, shell=True, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=seconds(config()))
        return p.returncode, out, False
    except subprocess.TimeoutExpired:
        out = ""
    except KeyboardInterrupt:  # the human cut mm: its group goes with it
        end(p, signal.SIGKILL)
        raise
    for sig in (signal.SIGTERM, signal.SIGKILL):  # KILL after TERM whatever happened: a child ignoring TERM dies too
        end(p, sig)
        try:
            out, _ = p.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            pass
    return 1, out, True

def end(p, sig):
    try:
        os.killpg(p.pid, sig)
    except (ProcessLookupError, PermissionError):  # the group is gone (macOS: EPERM once its leader is reaped)
        pass

def timed_out(key):
    return "%s: red (timed out after %d s: `timeout:` in CLAUDE.md ## mismagent)" % (key, seconds(config()))

def shoot(stem, refs):
    """Runs the project's `shot` into .mismagent/shots/<stem>/ for these artboards; -> the dir.
    Rendered apart and promoted whole: a red or cut run leaves no partial set looking current."""
    cmd = config().get("shot")
    need(cmd, "no `shot` in CLAUDE.md ## mismagent: a screen per artboard is how the look is proven "
         "(a command that writes $MM_SHOTS/<name>.png for each name in $MM_DESIGN)")
    names = [os.path.splitext(os.path.basename(artboard(r)))[0] for r in refs]
    out = "%s/%s" % (SHOTS, stem)
    tmp = os.path.join(ROOT, out + ".rendering")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    with open(os.path.join(ROOT, SHOTS, ".gitignore"), "w") as f:
        f.write("*\n")  # a `git add -A` takes no screen: only `mm tag` commits a release's, with -f
    env = dict(os.environ, MM_SHOTS=tmp, MM_DESIGN=" ".join(names))
    code, output, late = run(cmd, env)
    try:
        need(not late, timed_out("shot"))
        need(code == 0, "shot: red (%s)\n%s" % (cmd, "\n".join(output.strip().splitlines()[-10:])))
        missing = [n for n in names if not os.path.isfile(os.path.join(tmp, n + ".png"))]
        need(not missing, "shot wrote no %s in %s/" % (", ".join(n + ".png" for n in missing), out))
    except Refused:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    shutil.rmtree(os.path.join(ROOT, out), ignore_errors=True)
    os.rename(tmp, os.path.join(ROOT, out))
    for ref, n in zip(refs, names):
        print("%s  <->  %s/%s.png" % (artboard(ref), out, n))
    return out

def count_items(rel):
    return sum(1 for line in read(rel).splitlines() if line.lstrip().startswith("- "))

HUMANS = re.compile(r"^\s*- (now|ask) ")  # a proposal the human decides; any other is the curator's

UNFINISHED = "- curate: unfinished — `mm curated` refused the skill as it is on disk: make it hold, then `mm curated` again"

def unfinished():
    """A curation `mm curated` refused: its work is on disk, uncommitted, and the line it left asks for it again."""
    return any(l.startswith("- curate:") for l in read(PROPOSALS).splitlines())

def plain_proposals():
    """The proposals the curator has not seen: neither `- now ` nor `- ask `."""
    return sum(1 for line in read(PROPOSALS).splitlines() if line.lstrip().startswith("- ") and not HUMANS.match(line))

def release_order(exs, sls):
    tokens = [e["release"] for e in exs] + [s["release"] for s in sorted(sls, key=lambda s: s["num"])]
    return [r for r in dict.fromkeys(tokens) if r]

def spec_problems(rel, exs, sls):
    """What does not hold together in a release's spec: its examples, its slices, its release file."""
    mine = [s for s in sls if s["release"] == rel]
    out = ["%s is in no slice" % ex for ex in uncovered(rel, exs, sls)]
    out += ["%s: a %s slice names no example" % (s["path"], s["kind"]) for s in mine
            if s["kind"] in PROVING and not s["examples"]]
    path = "%s/%s.md" % (RELEASES, rel)
    if not os.path.isfile(os.path.join(ROOT, path)):
        out.append("no %s (the release's goal, scope and open questions)" % path)
    elif open_questions(rel):
        out.append("%s: %d open question line(s) under ## Open questions" % (path, len(open_questions(rel))))
    return out

def open_questions(rel):
    """The lines under ## Open questions of releases/<rel>.md that still ask something: none when the
    section is empty or opens with `none` (`None. Answered 2026-10-29: …` asks nothing)."""
    body = next((v for k, v in sections(read("%s/%s.md" % (RELEASES, rel))).items()
                 if k.strip().lower() == "open questions"), "")
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    if lines and lines[0].strip("-*_ ").lower().startswith("none"):  # its paragraph asks nothing; a list after it does
        while lines and not re.match(r"([-*]|\d+\.)\s", lines[0]):
            lines.pop(0)
    lines = [l.strip("-*_ ") for l in lines]
    return [l for l in lines if l and l.lower() not in ("none", "(none)", "—")]

def release_ready(rel, exs, sls, cfg):
    """What still holds release rel before its review and its tag, in order: [(what, why)] — `slices`
    not done, `examples` in no slice, `questions` open in its file, `proposals` pending, `smoke`
    missing, `risk` noted. Empty: ready for its review. One predicate for `next`, `review` and `tag`."""
    out = []
    open_ = [s["stem"] for s in sls if s["release"] == rel and s["state"] != "done"]
    if open_:
        out.append(("slices", "slices not done: %s" % ", ".join(open_)))
    missing = uncovered(rel, exs, sls)
    if missing:
        out.append(("examples", "%s in no slice: specify gives them a slice, or supersedes them" % ", ".join(missing)))
    asked = open_questions(rel)
    if asked:
        out.append(("questions", "%d open question(s) in %s/%s.md: /mismagent:specify %s answers them, or writes "
                    "one in the release it waits for" % (len(asked), RELEASES, rel, rel)))
    n = count_items(PROPOSALS)
    if n:
        out.append(("proposals", "%d proposal(s) in %s: the human decides them" % (n, PROPOSALS)))
    if not cfg.get("smoke"):
        out.append(("smoke", "no smoke: in CLAUDE.md ## mismagent: the release review runs the app through it"))
    risks = [line for line in read(NOTES).splitlines() if line.lstrip().startswith("- RISK")]
    if risks:
        out.append(("risk", "%d RISK note(s) in %s" % (len(risks), NOTES)))
    return out

def uncovered(rel, exs, sls):
    """The release's live examples that no slice names: behavior promised and never built."""
    named = {ex for s in sls for ex in s["examples"]}
    return [e["id"] for e in exs if e["release"] == rel and not e["superseded"] and e["id"] not in named]

DESIGN_PASS = re.compile(r"design[ -]pass\b", re.I)  # `mm designed` writes it; typed by hand, in either case

def passed_since_notes():
    """True when a design pass committed since the design notes last changed (or was that change)."""
    last = git("log", "-1", "--format=%H", "--", NOTES, check=False).strip()
    if not last:
        return False
    subjects = git("log", "--format=%s", "%s..HEAD" % last, check=False).splitlines()
    subjects.append(git("log", "-1", "--format=%s", last, check=False).strip())
    return any(DESIGN_PASS.match(x) for x in subjects)

def tags():
    return set(git("tag", "-l").split())

def decide():
    exs, _ = examples()
    sls, sha, cfg = slices(), head(), config()

    def act(action, reason, **kw):
        return dict(action=action, **kw, reason=reason)

    if not sls:
        return act("idle", "no slices yet: run /mismagent:specify first")
    held = open_stack_reviews()
    if held:
        return act("idle", "stack review %s is open (%s/%s-status.md): /mismagent:specify finishes it"
                   % (", ".join(held), STACK_REVIEWS, held[0]))
    missing = [k for k in ("test", "lint") if not cfg.get(k)]
    if not os.path.isfile(os.path.join(ROOT, "ARCHITECTURE.md")) or missing:
        return act("skeleton", "CLAUDE.md ## mismagent lacks " + " and ".join(missing) if missing
                   else "no ARCHITECTURE.md at the root")
    proposals = count_items(PROPOSALS)
    urgent = sum(1 for line in read(PROPOSALS).splitlines() if line.lstrip().startswith("- now "))

    def decide_them():
        return act("conventions", "%d proposal(s) in %s: the human decides them" % (proposals, PROPOSALS),
                   proposals=proposals)
    has_skill = os.path.isfile(os.path.join(ROOT, SKILL, "SKILL.md"))
    model_done = any(s["kind"] == "model" and s["state"] == "done" for s in sls)
    old = old_topics()
    if old or (model_done and not has_skill and not proposals):  # the gate is red until the catalog lands
        if urgent:
            return decide_them()
        return act("catalog", "%d convention topic(s) are not a kind of code or a practice (%s) — `MM next --json` "
                   "lists them all as `topics`; the others stay"
                   % (len(old), ", ".join(os.path.basename(r) for r in old[:5]) + (", …" if len(old) > 5 else ""))
                   if old else "the model slice is done, no conventions skill and no proposal for it", topics=old)
    doing = [s for s in sls if s["state"] == "doing"]
    if len(doing) > 1:
        return act("stuck", two_doing(doing))
    for s in doing:
        one = dict(slice=s["stem"], path=s["path"])
        if s["blocked"]:
            return act("blocked", "%s: the last ## Question has no ## Answer after it" % s["path"], **one)
        if spec_dirt():
            return act("wait", writing(), minutes=spec_age(), **one)
        revs = reviews(s["stem"])
        r = at_head(revs, sha)
        directs = [x for x in revs if x["verdict"] == "DIRECT"]
        k = sum(1 for x in revs if x["verdict"] == "REWORK")
        if r:
            one["review"] = r["path"]
        if r and r["verdict"] == "PASS":
            return act("land", said(r, "is PASS at HEAD"), **one)
        if r and r["verdict"] == "DIRECT":
            return act("rework", "review %d at HEAD is the architect's DIRECT: follow it" % r["k"], k=k, **one)
        if r and r["verdict"] == "REWORK":
            if directs and r["k"] > directs[0]["k"]:
                return act("stuck", "%s after the architect's DIRECT (%s): the human decides"
                           % (said(r, "is REWORK"), ", ".join(x["path"] for x in directs)), k=k, **one)
            if k > MAX_REWORK and not directs:
                return act("escalate", "REWORK number %d (%s): the architect decides"
                           % (k, said(r, "at HEAD")), k=k, **one)
            return act("rework", "%s (round %d of %d)" % (said(r, "is REWORK at HEAD"), k, MAX_REWORK),
                       k=k, **one)
        if dirty():
            return act("resume", "uncommitted changes and no review at HEAD", **one)
        work = git("diff", "--name-only", "%s..HEAD" % s["base"], "--", ".", ":(exclude).mismagent",
                   check=False).split() if s["base"] else []
        if not work:
            return act("build", "no change outside .mismagent/ since mm start", **one)
        if s["built"] != len(revs) + 1:
            return act("resume", "%d file(s) changed but no `Built: %d` in %s: the builder was cut before "
                       "mm built" % (len(work), len(revs) + 1, s["path"]), **one)
        return act("review", "%d file(s) changed since mm start, built (round %d), no review at HEAD"
                   % (len(work), s["built"]), **one)

    if spec_dirt():
        return act("wait", writing(), minutes=spec_age())
    if urgent:  # what the human decides first may change what the curator writes
        return decide_them()
    plain = plain_proposals()
    if plain:  # the skill follows the code without waiting for the human: they read it after
        theirs = [p for p in dirty_files() if p.startswith(SKILL + "/")]
        if theirs and not unfinished():  # the curator would commit their half-written change with its own
            stamps = [os.path.getmtime(os.path.join(ROOT, f)) for f in theirs if os.path.exists(os.path.join(ROOT, f))]
            return act("wait", "someone is writing the conventions skill (%s uncommitted; `mm conventions` commits a "
                       "session's): the curator starts from a committed skill" % ", ".join(theirs),
                       minutes=int((time.time() - max(stamps)) // 60) if stamps else 0)
        return act("curate", "%d proposal(s) in %s the curator has not seen: it writes or fixes the skill from "
                   "the landed code" % (plain, PROPOSALS), proposals=plain)
    if model_done and not has_skill:
        return act("conventions", "the model slice is done and there is no conventions skill yet")
    tagged = tags()
    order = release_order(exs, sls)
    for rel in order:
        mine = [s for s in sls if s["release"] == rel]
        if rel in tagged or not mine or any(s["state"] != "done" for s in mine):
            continue
        for what, why in release_ready(rel, exs, sls, cfg)[:1]:
            if what == "proposals":  # a release is reviewed against the conventions as decided
                return decide_them()
            if what == "smoke":
                return act("skeleton", "release %s: %s" % (rel, why), release=rel)
            if what == "risk":  # a known wrong result is fixed or ruled out before the release is judged
                if passed_since_notes():
                    return act("idle", "release %s: %s still after the design pass: the human decides — a slice "
                               "for it, or the note removed with why in .mismagent/decisions/" % (rel, why), release=rel)
                return act("design-pass", "release %s: %s: a risk leaves only as a slice" % (rel, why), release=rel)
            return act("idle", "release %s: %s" % (rel, why), release=rel)
        revs = reviews(rel)
        r = at_head(revs, sha)
        if not r:
            return act("release-review", "all %d slices done, no review at HEAD" % len(mine), release=rel)
        if r["verdict"] == "HEALTHY":
            return act("confirm", "release review %d is HEALTHY: the human confirms" % r["k"], release=rel)
        if r["verdict"] == "DESIGN-PASS":
            before = sum(1 for x in revs if x["verdict"] == "DESIGN-PASS" and x["k"] < r["k"])
            if before >= MAX_DESIGN_PASSES:
                return act("confirm", "DESIGN-PASS again after %d design pass%s: the human confirms with "
                           "`--why`, or asks for another pass" % (before, "" if before == 1 else "es"), release=rel)
            return act("design-pass", "release " + said(r, "asks for a design pass"), release=rel)
        return act("release-review", "review %d at HEAD: no HEALTHY/DESIGN-PASS" % r["k"], release=rel)

    todo = sorted((s for s in sls if s["state"] == "todo"),
                  key=lambda s: (("fix", "refactor").index(s["kind"]) if s["kind"] in ("fix", "refactor") else 2,
                                 s["num"], s["stem"]))
    notes = count_items(NOTES)
    waiting = {s["stem"]: waits_for(s, sls) for s in todo}
    ready = [s for s in todo if not waiting[s["stem"]]]
    # only a refactor slice that can start now pays the notes down; one waiting (After:) holds nothing
    if notes > NOTES_LIMIT and not any(s["kind"] == "refactor" for s in ready):
        rel = next((r for r in order if r not in tagged), order[-1] if order else "")
        if passed_since_notes():  # a pass left them where they were: another would too
            return act("idle", "%d design notes after the design pass (limit %d): the human decides — slices, "
                       "a question in a release file, or notes dropped" % (notes, NOTES_LIMIT), notes=notes, release=rel)
        return act("design-pass", "%d design notes, no refactor slice ready in todo" % notes,
                   notes=notes, release=rel)
    if proposals and not ready:
        return decide_them()
    if todo and not ready:
        return act("idle", "every todo slice waits (After:): " + "; ".join(
            "%s for %s" % (st, ", ".join(w)) for st, w in waiting.items()))
    todo = ready
    if todo:
        return act("start", "%s slice first in todo" % (todo[0]["kind"] or "?"),
                   slice=todo[0]["stem"], path=todo[0]["path"], **({"proposals": proposals} if proposals else {}))
    why = "every release is tagged" if order and set(order) <= tagged else "no slice in todo"
    return act("idle", why + ": the next release needs specify")

def spec_age():
    """Minutes since specify last wrote one of its uncommitted files."""
    stamps = [os.path.getmtime(os.path.join(ROOT, f)) for f in spec_dirt() if os.path.exists(os.path.join(ROOT, f))]
    return int((time.time() - max(stamps)) // 60) if stamps else 0

def writing():
    return ("specify is writing beside the build (%s; %d min since its last write): nothing starts, builds or "
            "lands until it commits them" % (", ".join(spec_dirt()), spec_age()))

def two_doing(doing):
    return ("two slices in doing: %s — one checkout holds one slice: land or park the other in its own checkout "
            "(park refuses one with work)" % ", ".join(s["stem"] for s in doing))

def cmd_next(a):
    d = decide()
    if a.json:
        print(json.dumps(d))
    else:
        arg = "notes" if "notes" in d else d.get("slice") or d.get("release") or ""
        parts = [d["action"], arg, str(d["k"]) if d["action"] == "rework" else ""]
        print("%s — %s" % (" ".join(p for p in parts if p), d["reason"]))
    return 0

def cmd_status(a):
    exs, errs = examples()
    sls, marks = slices(), markers()
    known = {e["id"] for e in exs}
    per_state = {st: [s["stem"] for s in sls if s["state"] == st] for st in STATES}
    tagged = tags()
    per_release = {rel: dict({st: sum(1 for s in sls if (s["release"], s["state"]) == (rel, st))
                              for st in STATES}, tagged=rel in tagged) for rel in release_order(exs, sls)}
    data = {"slices": per_state, "releases": per_release,
            "missing_acceptance": [e["id"] for e in exs if not e["superseded"] and e["id"] not in marks],
            "superseded": [e["id"] for e in exs if e["superseded"]],
            "unknown_markers": {ex: files for ex, files in sorted(marks.items()) if ex not in known},
            "notes": count_items(NOTES), "proposals": count_items(PROPOSALS), "example_errors": errs}
    if a.json:
        print(json.dumps(data, indent=2))
        return 0
    print("slices: " + " · ".join("%s %d%s" % (st, len(v), " (%s)" % ", ".join(v) if v and st != "done"
                                                    else "") for st, v in per_state.items()))
    for rel, c in per_release.items():
        print("%s: done %d/%d%s" % (rel, c["done"], sum(c[st] for st in STATES),
                                    " (tagged)" if c["tagged"] else ""))
    print("examples without acceptance test: %s" % (", ".join(data["missing_acceptance"]) or "none"))
    print("superseded examples: %s" % (", ".join(data["superseded"]) or "none"))
    for ex, files in data["unknown_markers"].items():
        print("marker naming an unknown example: %s (%s)" % (ex, ", ".join(sorted(files))))
    print("design notes: %d · convention proposals: %d" % (data["notes"], data["proposals"]))
    report(errs, [])
    return 0

def sources():
    for rel in git("ls-files").splitlines():
        rel = rel.strip('"')
        if (os.path.splitext(rel)[1].lower() in SOURCE_EXT and not rel.startswith(M + "/")
                and os.path.isfile(os.path.join(ROOT, rel))):
            yield rel

def guarded(path):
    base = os.path.basename(path)
    return (path == OLD_EXAMPLES or path.startswith(EXAMPLES + "/") or path.startswith(DESIGN + "/")
            or path.startswith(SKILL + "/") or fnmatch.fnmatch(base, "REQUISITI*")
            or (fnmatch.fnmatch(base.lower(), "requirements*") and base.lower().endswith(".md")))

# the subjects specify and conventions commit with (a real revert of one too; typed by hand, in either
# case); never a lookalike
HUMAN_COMMIT = re.compile(r'^(Revert "(?=.*"$))?(?i:specify|conventions)([ :(]|$)')

def human_commit(sha):
    """A specify/conventions commit that touches only the human's files, .mismagent/ and ARCHITECTURE.md."""
    subject, *files = git("-c", "core.quotePath=false", "show", "--name-only", "--format=%s", sha).strip().splitlines()
    return bool(HUMAN_COMMIT.match(subject)) and all(
        guarded(f) or f.startswith(M + "/") or f == "ARCHITECTURE.md" for f in files if f)

def ancestor(base):
    return not subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=ROOT,
                              capture_output=True).returncode

def blob(sha, names):
    """The mode and blob id (`100644 <id>`) of the file at sha under the first of these names it has
    there, or None when absent under all of them."""
    for name in names:
        line = git("ls-tree", sha, "--", name, check=False).split()
        if line:
            return "%s %s" % (line[0], line[2])
    return None

def not_the_humans(paths, base):
    """-> the commits since base (an ancestor of HEAD) that changed this human's file and are not the
    human's, as `<sha7> <subject>`; the file is followed under every name it had on the way. An edit
    undone later (git revert, or by hand) cancels out: back at a state it already had, the excursion
    drops. Anything staged, unstaged or untracked is `uncommitted`; a base that is no ancestor
    exempts nothing; a merge that changed it is a commit like any other, named if not the human's."""
    if not ancestor(base):
        return ["%s is not an ancestor of HEAD" % base[:12]]
    if git("status", "--porcelain", "--untracked-files=all", "--", *paths, check=False).strip():
        return ["uncommitted changes" + (" (specify is writing beside you: wait a minute and run it again)"
                                        if any(in_spec(p) for p in paths) else "")]
    names = list(paths)
    for p in paths:  # the names in between, so an edit under one of them hides nothing
        names += [l.strip() for l in git("log", "--follow", "--format=", "--name-only", "%s..HEAD" % base, "--", p,
                                        check=False).splitlines() if l.strip() and l.strip() not in names]
    shas = git("log", "--full-history", "--reverse", "--format=%H", "%s..HEAD" % base, "--", *names,
               check=False).split()
    stack = [(blob(base, names), None)]  # (state, the commit that set it); None = base
    for sha in shas:
        b = blob(sha, names)
        if b == stack[-1][0]:
            continue
        if b in (x[0] for x in stack):  # back to an earlier state: the excursion cancels
            while stack[-1][0] != b:
                stack.pop()
        else:
            stack.append((b, sha))
    carriers = {sha for _, sha in stack if sha}  # the commits that still account for the state at HEAD
    return ["%s %s" % (x[:7], git("log", "-1", "--format=%s", x).strip()) for x in shas
            if x in carriers and not human_commit(x)]

def base_in(text):
    """The `Base:` of a slice file's header, as parse_slice reads it (the last one, before any section)."""
    found = ""
    for line in text.splitlines():
        st = line.strip()
        if st.startswith("## "):
            break
        m = re.match(r"^base\s*:\s*(\S*)", st.lstrip("-* ").replace("**", ""), re.I)
        found = m.group(1) if m else found
    return found

def base_moved(s):
    """A doing slice whose `Base:` is no longer the one its file had when it was started — in the last
    commit that moved it from todo/ to doing/, `mm start`'s (a file never in todo: the first commit that
    added it): everything the gate compares starts at Base, so it is mm's alone. The header is compared,
    not the history around it: a start commit cherry-picked or rebased keeps its Base; the file deleted
    and added again in doing/ is no new start. A file never committed in doing/ is not judged. -> errors."""
    adds = git("log", "--no-renames", "--diff-filter=A", "--format=%H", "--", s["path"], check=False).split()
    todo = "%s/slices/todo/%s.md" % (M, s["stem"])
    start = next((a for a in adds if git("show", "--no-renames", "--diff-filter=D", "--name-only", "--format=", a,
                                         "--", todo, check=False).strip()), adds[-1] if adds else "")
    was = base_in(git("show", "%s:%s" % (start, s["path"]), check=False)) if start else ""
    same = was == s["base"] or (was and git("rev-parse", "-q", "--verify", was + "^{commit}", check=False).strip()
                                == git("rev-parse", "-q", "--verify", s["base"] + "^{commit}", check=False).strip())
    return [] if not was or same else [
        "%s: Base: %s is not the one it was started with (%s, in %s): the Base is mm's — put it back"
        % (s["path"], s["base"][:12], was[:12], start[:7])]

def run_check(base=None, release=None):
    """-> (errors, warnings); with a release, what does not hold together in its spec is an error."""
    (exs, errors), warnings, marks = examples(), [], markers()
    known, retired = {e["id"] for e in exs}, {e["id"] for e in exs if e["superseded"]}
    sls = slices()
    if OLD_EXAMPLES in example_files():
        warnings.append("%s is one table for the whole product: split it by capability into %s/<capability>.md "
                        "(specify, with the human)" % (OLD_EXAMPLES, EXAMPLES))
    bare = sorted(os.path.basename(r) for r in walk(".mismagent/decisions")
                  if r.endswith(".md") and not re.search(r"^(#+\s*)?Evidence\b", read(r), re.M | re.I))
    if bare:  # one line, however many: a flood of these pushes the verdict out of a reader's tail
        warnings.append("%d decision(s) in .mismagent/decisions/ with no Evidence: section (every fact "
                        "carries its source): %s" % (len(bare), ", ".join(bare)))
    for s in sls:
        where = s["path"]
        if not re.fullmatch(r"\d+-.+", s["stem"]):
            errors.append("%s: name is not NN-name.md" % where)
        if s["kind"] not in KINDS:
            errors.append("%s: Kind %r is not %s" % (where, s["kind"], "|".join(KINDS)))
        if not s["release"]:
            errors.append("%s: no Release:" % where)
        errors += ["%s: Examples: %r is not EX-<n>" % (where, t) for t in s["bad_examples"]]
        errors += ["%s: After: %r names no single slice" % (where, r) for r in s["after"]
                   if not dep(r, sls) or dep(r, sls)["stem"] == s["stem"]]
        errors += ["%s: example %s is not in %s/" % (where, ex, EXAMPLES) for ex in s["examples"] if ex not in known]
        errors += design_errors(s)
        if s["kind"] == "refactor" and s["state"] != "done" and BEHAVIOR_CHANGE.search(read(s["path"])):
            errors.append("%s: a refactor changes no behavior: the change is a fix or a feature with an example "
                          "(a ## Question for specify), or is reverted" % where)
        if s["state"] == "done" or (base and s["state"] == "doing"):  # in review, the tests exist
            errors += ["%s: %s, but %s has no acceptance marker under %s/" % (where, s["state"], ex, ", ".join(acceptance()))
                       for ex in unmarked(s, marks, retired) if ex in known]
        if s["state"] != "todo" and not s["base"]:
            errors.append("%s: in %s without Base:" % (where, s["state"]))
        elif s["state"] == "doing":
            errors += base_moved(s)
    tagged = tags()
    for rel in release_order(exs, sls):
        problems = spec_problems(rel, exs, sls)
        if rel == release:
            errors += ["%s: %s" % (rel, p) for p in problems]
        elif problems and rel not in tagged:  # one line a release: the gate's verdict stays in view
            warnings.append("%s: %s (mm check --release %s)" % (rel, "; ".join(problems), rel))
    if release and release not in release_order(exs, sls):
        errors.append("%s: no example and no slice names this release" % release)
    cfg = config()
    if "timeout" in cfg and not (cfg["timeout"].isdigit() and int(cfg["timeout"]) > 0):
        errors.append("CLAUDE.md ## mismagent: timeout: %r is not a positive number of seconds" % cfg["timeout"])
    if not cfg.get("smoke"):
        warnings.append("CLAUDE.md ## mismagent: no smoke: — the release review runs the app through it; mm asks "
                        "for the skeleton before the review")
    prose = [l for l in read(NOTES).splitlines() if l.strip() and not l.startswith(("- ", "#", " ", "\t"))]
    if prose:  # numbered or paragraph notes escape the count that calls the design pass
        warnings.append("%s: %d line(s) that are not notes (a note is one `- ` line; headings, blank and indented "
                        "lines are fine), from %r" % (NOTES, len(prose), prose[0][:40]))
    limit, allowed = cfg_int(cfg, "max_file_lines", 400), cfg_int(cfg, "suppressions", 0)
    own, bad = stack_markers(cfg)
    errors += bad
    tests = tuple(d + "/" for d in ["tests", *acceptance(), *folders("tests")])  # no size limit on a test file
    count, foreign = 0, []
    for rel in sources():
        lines = read(rel).splitlines()
        count, n = count + sum(1 for line in lines if SUPPRESS.search(line) or any(m in line for m in own)), len(lines)
        if n > limit and not rel.startswith(tests):
            errors.append("%s: %d lines > max_file_lines %d" % (rel, n, limit))
        if os.path.splitext(rel)[1].lower() not in SUPPRESS_COVERS:
            foreign.append(rel)
    if count > allowed:
        errors.append("suppression markers: %d > suppressions %d" % (count, allowed))
    if foreign and not cfg.get("suppress"):  # the sensor is blind there until the project names its markers
        warnings.append("CLAUDE.md ## mismagent: no suppress: — the built-in suppression markers are those of Python, "
                        "JavaScript, Go and Java, and %d tracked source file(s) are in other languages (%s): "
                        "`suppress: <markers>` names this stack's own, comma-separated (e.g. `swiftlint:disable, "
                        "@ts-ignore`), `suppress: none` says it has none"
                        % (len(foreign), ", ".join(sorted({os.path.splitext(r)[1].lower() for r in foreign}))))
    if base:
        git("rev-parse", "--verify", "--quiet", base + "^{commit}")
        was = config(git("show", "%s:CLAUDE.md" % base, check=False))  # no CLAUDE.md there: nothing was set
        for key in (k for k in GATE_KEYS if (was.get(k) or "") != (cfg.get(k) or "")):  # a migration changes them too
            warnings.append("CLAUDE.md ## mismagent: `%s:` changed since %s (was %s, now %s) — the gate's own "
                            "setting: the reviewer judges it against `git show %s:CLAUDE.md`"
                            % (key, base, was.get(key) or "unset", cfg.get(key) or "unset", base[:12]))
        doing = [s for s in sls if s["state"] == "doing"][:1]
        if doing and doing[0]["kind"] in PROVING:  # another example's test touched: the reviewer judges it
            allowed_ex = set(doing[0]["examples"]) | retired
            changed = git("diff", "--name-status", "-M", "--diff-filter=MRD", base, "--", *acceptance())
            for line in changed.splitlines():
                st, *paths = line.split("\t")
                if st != "R100" and not set(EX_MARK.findall(read(paths[-1]))) & allowed_ex:
                    warnings.append("%s: acceptance file %s since %s, naming no example of %s: the reviewer "
                                    "judges it against `git show %s:%s`"
                                    % (paths[-1], {"M": "modified", "D": "deleted"}.get(st[0], "renamed and edited"),
                                       base, doing[0]["stem"], base[:12], paths[0]))
        for line in git("diff", "--name-status", "-M", base).splitlines():
            paths = line.split("\t")[1:]
            if any(guarded(x) for x in paths):
                others = not_the_humans(paths, base)
                if others:
                    errors.append("%s: changed since %s by %s (the human's file: specify or conventions "
                                  "changes it)" % (paths[-1], base, "; ".join(others)))
    errors_cat, warning_cat = categories()
    errors += errors_cat
    warnings += warning_cat + map_warnings(cfg) + tracked_shots(sls)
    index = read(SKILL + "/SKILL.md")
    for rel in (r for r in walk(SKILL) if r.endswith(".md")):
        text = read(rel)
        if "/references/" in "/" + rel:
            (what, need), missing = topic_form(rel), topic_missing(rel)
            if missing:
                errors.append("%s: no ## %s (a %s has ## %s)" % (rel, ", ## ".join(missing), what, ", ## ".join(need)))
            if what == "recipe" and os.path.relpath(rel, SKILL).replace(os.sep, "/") not in TOPIC_LINK.findall(
                    sections(index).get("Recipes", "")):
                errors.append("%s: not linked from %s/SKILL.md (## Recipes, one line: when → the file): no builder "
                              "finds it" % (rel, SKILL))
            if what != "practice":  # Where and Steps name folders to come: only Example cites files that must exist
                text = sections(text).get("Example", "")
        for cited in set(CITED.findall(text)):
            if ("/" in cited or os.path.splitext(cited)[1] in SOURCE_EXT) and not any(
                    os.path.exists(os.path.join(ROOT, d, cited)) for d in ("", SKILL)):
                errors.append("%s: cites %s, which does not exist (a backticked path is one from the root: update "
                              "it, or write a name that is no path without backticks)" % (rel, cited))
    return errors, warnings

def map_warnings(cfg):
    """ARCHITECTURE.md is the map of the code as it is: a cited path no file or folder has, a
    `file:line` (stale at the next edit), a slice named or a map grown past max_map_chars (a
    chronicle) is warned."""
    text = read(MAP)
    if not text:
        return []
    tracked = ["/%s/" % t for t in git("ls-files", check=False).splitlines()]
    out = []
    gone = sorted(c for c in set(CITED.findall(text))
                  if ("/" in c or os.path.splitext(c)[1] in FILE_EXT) and not c.startswith("/")
                  and not os.path.exists(os.path.join(ROOT, c))
                  and not any("/%s/" % c.strip("/") in t for t in tracked))
    if gone:
        out.append("%s cites %s, which no file has: the map tells the code as it is (a path to come is "
                   "a slice's, not the map's)" % (MAP, ", ".join(gone)))
    refs = sorted(set(LINE_REF.findall(text)))
    if refs:
        out.append("%s cites line numbers (%s): name the symbol — a line is stale at the next edit"
                   % (MAP, ", ".join(refs[:5]) + (", …" if len(refs) > 5 else "")))
    slices_named = sorted(set(m.group(0) for m in SLICE_REF.finditer(text)), key=str.lower)
    if slices_named:
        out.append("%s names slices (%s): the map says what the code is; how it got there is the "
                   "decisions' and git's" % (MAP, ", ".join(slices_named[:5]) + (", …" if len(slices_named) > 5 else "")))
    limit, n = cfg_int(cfg, "max_map_chars", 20000), len(text)
    if n > limit:
        out.append("%s: %d characters > max_map_chars %d: a map, not a chronicle" % (MAP, n, limit))
    return out

def tracked_shots(sls):
    """Shots of slices still in git (committed by mm before 0.7.26): one warning with the command."""
    rels = {s["release"] for s in sls}
    old = sorted({p.split("/")[2] for p in git("ls-files", "--", SHOTS, check=False).splitlines()
                  if p.count("/") >= 3 and p.split("/")[2] not in rels})
    if not old:
        return []
    return ["%d slice shot set(s) tracked in git (%s): mm keeps a slice's shots on disk only — "
            "`git rm -r --cached %s` (the history keeps them until it is rewritten)"
            % (len(old), ", ".join(old[:3]) + (", …" if len(old) > 3 else ""),
               " ".join("%s/%s" % (SHOTS, o) for o in old))]

def kind_files():
    """The topics of the skill that are kinds of code (references/, practices and recipes excluded), well formed or not."""
    return sorted(r for r in walk(SKILL) if r.endswith(".md") and "/references/" in "/" + r
                  and "/references/practices/" not in "/" + r and "/references/recipes/" not in "/" + r)

def kinds():
    """{name: path} of the well-formed kinds: what a slice review names (a malformed one is the catalog's)."""
    return {os.path.splitext(os.path.basename(r))[0]: r for r in kind_files() if not topic_missing(r)}

def categories():
    """-> (errors, warnings): every kind topic of the skill listed under exactly one `## Kinds — <category>`
    of SKILL.md; a skill with no category yet is one warning (the human splits it in /mismagent:conventions)."""
    secs = sections(read(SKILL + "/SKILL.md"))
    kinds = kind_files()
    listed = {}
    for title, body in secs.items():
        m = KIND_SECTION.fullmatch(title.strip())
        for link in TOPIC_LINK.findall(body) if m else ():
            listed.setdefault(os.path.normpath(os.path.join(SKILL, link)), set()).add(m.group(1).lower())
    if not listed:
        return [], (["%s/SKILL.md: kinds not categorized (local, cross-cutting, tests): /mismagent:conventions "
                     "splits ## Kinds — the release review checks by category" % SKILL] if kinds else [])
    errors = ["%s/SKILL.md: a plain ## Kinds beside the categorized ones: each kind goes under one category"
              % SKILL] if any(t.strip().lower() == "kinds" for t in secs) else []
    for rel in kinds:
        cats = listed.get(os.path.normpath(rel), set())
        if len(cats) != 1:
            errors.append("%s: listed under %s in SKILL.md (a kind is under exactly one of ## Kinds — local, "
                          "cross-cutting, tests)" % (rel, " and ".join(sorted(cats)) or "no category"))
    return errors, []

def topic_missing(rel):
    """The sections a topic of the conventions skill lacks: a kind of code, a practice or a recipe."""
    secs = sections(read(rel))
    return [s for s in topic_form(rel)[1] if s not in secs]

def topic_form(rel):
    """-> (what a topic is, the sections it has), by its folder under references/."""
    if "/references/practices/" in "/" + rel:
        return "practice", PRACTICE_SECTIONS
    if "/references/recipes/" in "/" + rel:
        return "recipe", RECIPE_SECTIONS
    return "kind of code", TOPIC_SECTIONS

def old_topics():
    return [r for r in walk(SKILL) if r.endswith(".md") and "/references/" in "/" + r and topic_missing(r)]

def sections(text):
    """{title: body} of the `## ` headings of a Markdown text, outside fenced code."""
    secs, title, fence = {}, None, None
    for line in text.splitlines():
        m = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if m:
            fence = None if fence and m.group(1)[0] == fence else (fence or m.group(1)[0])
        h = None if fence else re.match(r" {0,3}##[ \t]+(.+?)[ \t]*#*[ \t]*$", line)
        if h:
            title = h.group(1)
            secs.setdefault(title, "")
        elif title:
            secs[title] += line + "\n"
    return secs

def report(errors, warnings):
    for line in ["error: " + e for e in errors] + ["warning: " + w for w in warnings]:
        print(line)

def code_tree():
    """What `test` and `lint` read, in two hashes: the commit's — HEAD's tree without .mismagent/ (a card
    moved, a review, an example added change no code), read as bytes: two names a carriage return apart
    are two trees — and the disk's (`on_disk`); -> ((tree, disk), None), or (None, why) when a run stands
    for no commit: something else is uncommitted (untracked run debris too: what a suite may read is
    ignored or committed; a file moved into .mismagent/ is gone from where it was), or the tree holds a
    submodule, whose files are no part of this commit."""
    if not fcntl:
        return None, "no file lock on this system"
    dirt = [p for _, new, old in status() for p in (new, old) if p and not p.startswith(M + "/")]
    if dirt:
        return None, "uncommitted: %s%s" % (", ".join(dirt[:3]), " and %d more" % (len(dirt) - 3) if len(dirt) > 3 else "")
    p = subprocess.run(["git", "ls-tree", "-r", "-z", "--full-tree", "HEAD"], cwd=ROOT, capture_output=True, env=plain_env())
    entries = [e for e in p.stdout.split(b"\0") if e and not e.split(b"\t", 1)[-1].startswith(M.encode() + b"/")]
    if p.returncode or not entries:
        return None, "no commit to name it by"
    if any(e.startswith(b"160000 ") for e in entries):
        return None, "a submodule's files are no part of this commit"
    return (hashlib.sha256(b"\0".join(entries)).hexdigest()[:16], on_disk(entries)), None

def on_disk(entries):
    """The tracked files as they are on disk, in one hash: each name as its directory spells it, each
    directory's mode and flags on the way, the file's type and mode, its size, its links, and the times of its
    last write and of its last change of any kind (a mode, an ACL, a link: ctime) — read with lstat: a
    link is itself, not its target. A run is not repeated only while this is what the run on record left: `status` is no witness of the disk (a name's case on a filesystem that
    folds it, a mode under core.filemode=false, a file a sparse checkout took away, bytes a checkout
    filter writes differently), and mm does not list what git cannot see — it looks."""
    h, listed, modes = hashlib.sha256(), {}, {}

    def fold(name):
        return unicodedata.normalize("NFC", name).casefold()

    def spelt(d, name):  # the names in d that a folding filesystem takes for this one, as they are written
        if d not in listed:
            try:
                names = os.listdir(os.path.join(ROOT, d))
            except OSError:
                names = []
            listed[d] = {}
            for n in names:
                listed[d].setdefault(fold(n), []).append(n)
        return sorted(listed[d].get(fold(name), []))

    for e in entries:
        rel = os.fsdecode(e.split(b"\t", 1)[-1])
        parts = rel.split("/")
        seen = [spelt("/".join(parts[:i]), name) for i, name in enumerate(parts)]
        for d in ("/".join(parts[:i]) for i in range(len(parts))):  # a directory's mode and flags, never its times: a suite's
            if d not in modes:                                      # temporary file beside the source moves those
                try:
                    st = os.lstat(os.path.join(ROOT, d))
                    modes[d] = (st.st_mode, getattr(st, "st_flags", 0))  # flags: BSD's and macOS's (an immutable folder)
                except OSError:
                    modes[d] = "missing"
            seen.append(modes[d])
        try:
            st = os.lstat(os.path.join(ROOT, rel))
            what = (st.st_mode, st.st_size, st.st_nlink, st.st_mtime_ns, st.st_ctime_ns)
        except OSError:
            what = "missing"
        h.update(repr((rel, seen, what)).encode("utf-8", "surrogateescape") + b"\0")
    return h.hexdigest()[:16]

class gating:
    """One gate's commands at a time in a checkout (an OS lock on .git/mismagent.gate.lock, released when
    the process ends): the record is read, dropped, run for and written by one gate, so a green never
    lands after a later red, and two suites never share a simulator or a database. A second gate waits
    for the first — as long as two commands may take ($MM_GATE_WAIT seconds) — and then finds its run on
    record."""
    def __enter__(self):
        self.fd = None
        if fcntl:
            self.fd = os.open(os.path.join(git_dir(), GATED + ".lock"), os.O_CREAT | os.O_RDWR)
            deadline, told = time.time() + float(os.environ.get("MM_GATE_WAIT", 2 * seconds(config()) + 60)), False
            while True:
                try:
                    fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.time() >= deadline:
                        os.close(self.fd)
                        raise Refused("another gate still runs in this checkout: run it again when it ends")
                    if not told:
                        print("gate: another gate is running in this checkout: waiting for it")
                        sys.stdout.flush()
                        told = True
                    time.sleep(0.2)
        return self

    def __exit__(self, *exc):
        if self.fd is not None:
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)

def gate_file(tree, key, ext):
    return os.path.join(git_dir(), GATED, "%s.%s.%s" % (tree, key, ext))

def gated(tree, key):
    """-> the green run of this command on record for this code tree, {cmd, seconds, at, disk}, its output
    still there — or None: a record that is not one (cut, of another shape) is no record."""
    try:
        with open(gate_file(tree, key, "json"), encoding="utf-8") as f:
            was = json.load(f)
    except (OSError, ValueError):
        return None
    ok = (isinstance(was, dict) and isinstance(was.get("cmd"), str) and isinstance(was.get("disk"), str)
          and type(was.get("seconds")) is int
          and type(was.get("at")) is int and 0 <= was["at"] < 2 ** 33 and os.path.exists(gate_file(tree, key, "log")))
    return was if ok else None

def drop(path):
    try:
        os.remove(path)
    except OSError:
        pass

def keep_output(tree, key, said, out):
    """The command's whole output, where its reader finds it (the gate prints the tail of a red one only),
    under a first line that says which run it is — a later run on this tree writes the same file; -> its
    path from the root."""
    path = gate_file(tree or "uncommitted", key, "log")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", errors="replace") as f:
        f.write("# %s, %s\n%s" % (said, time.strftime("%Y-%m-%d %H:%M:%S"), out or ""))
    os.replace(path + ".tmp", path)  # in one move: a reader that has the old file open keeps it whole
    return os.path.relpath(path, ROOT)

def record_gate(tree, disk, key, cmd, took):
    """A green run of `cmd` on this code tree, the tracked files on disk as `disk` says, goes on record, in
    one move."""
    tmp = gate_file(tree, key, "tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"cmd": cmd, "seconds": took, "at": int(time.time()), "disk": disk}, f)
    os.replace(tmp, gate_file(tree, key, "json"))

def prune_gate():
    """The trees past the GATED_KEEP newest leave, records and output — a red tree's output too; a dirty
    tree's is one file a command."""
    d, newest = os.path.join(git_dir(), GATED), {}
    names = os.listdir(d) if os.path.isdir(d) else []
    for n in names:
        if not n.startswith("uncommitted."):
            newest[n.split(".")[0]] = max(newest.get(n.split(".")[0], 0), os.path.getmtime(os.path.join(d, n)))
    gone = sorted(newest, key=newest.get, reverse=True)[GATED_KEEP:]
    for n in names:
        if n.split(".")[0] in gone:
            drop(os.path.join(d, n))

def cmd_check(a):
    errors, warnings = run_check(a.base, a.release)
    report(errors, warnings)
    need(not errors, "check: %d error(s)" % len(errors))
    print("check: ok")
    return 0

def gate(base=None, fresh=False):
    """Runs check (with base: the slice's files too), then test and lint, one line each with its
    seconds and where its output is; refuses when any is red; -> the gate's seconds. Check first: it is
    cheap, and a red one is not worth a suite run. A command already green on this code tree (`code_tree`:
    the same commit's code, whatever moved under .mismagent/ since) is not run again unless `fresh`: the
    line names that run, its seconds count as this gate's, its output is the one on record."""
    cfg, red, detail, started, reused = config(), [], [], time.time(), 0
    errors, warnings = run_check(base)
    report(errors, warnings)
    print("check: %s" % ("red" if errors else "green"))
    if errors:
        red.append("check")
        detail += ["  check: " + e for e in errors]
    with gating():
        for key in ("test", "lint"):
            cmd = cfg.get(key)
            if not cmd:
                print("%s: red (not configured in CLAUDE.md ## mismagent)" % key)
                red.append(key)
                continue
            if errors:
                print("%s: not run (check red)" % key)
                continue
            code_is, why = code_tree()  # each command's own: the one before it may have changed the code
            tree, disk = code_is or (None, None)
            was = gated(tree, key) if tree and not fresh else None
            if was and was["cmd"] == cmd and was["disk"] == disk:
                print("%s: green (%s) %d s — run %s on this code tree, not run again (`mm gate --fresh` does) · output: %s"
                      % (key, cmd, was["seconds"], time.strftime("%Y-%m-%d %H:%M", time.localtime(was["at"])),
                         os.path.relpath(gate_file(tree, key, "log"), ROOT)))
                reused += was["seconds"]
                continue
            if tree:  # a run starts: what was on record stands no more — red, cut or timed out, the next gate runs it
                drop(gate_file(tree, key, "json"))
            t = time.time()
            code, out, late = run(cmd)
            took = int(time.time() - t)
            same = tree if code_is and code_tree()[0] == code_is else None  # a command that changed a tracked file ran on other code
            said = timed_out(key) if late else "%s: %s (%s) %d s" % (key, "green" if code == 0 else "red", cmd, took)
            print("%s · output: %s" % (said, keep_output(same, key, said, out)))
            if code:
                red.append(key)
                tail = ["  %s: %s" % (key, x) for x in out.strip().splitlines()[-15:]]
                detail += tail
                for line in tail:
                    print(line)
            elif same:
                record_gate(tree, disk, key, cmd, took)
            else:
                print("%s: not on record (%s): the next gate runs it again"
                      % (key, why or "the command changed a tracked file on disk"))
        prune_gate()
    if not red:  # the commands ran: the tree they left is the one check certifies
        errors, _ = run_check(base)
        if errors:
            report(errors, [])
            print("check: red (after the commands)")
            red.append("check")
            detail += ["  check: " + e for e in errors]
    if red:  # the verdict is the last line of stdout and of stderr, whatever a `| tail` keeps
        verdict = "gate: red (%s)" % ", ".join(red)
        print(verdict)
        need(False, "\n".join(["gate red: " + ", ".join(red)] + detail + [verdict]))
    took = int(time.time() - started)
    print("gate: green (%d s)" % took)
    return took + reused

REVIEW_TABLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "skills", "craft", "references", "review-table.md")
CONVENTIONS_LINE = "`- <kind>: <a file of the diff>:<line> — nothing | the finding` (none applies: `- none: <why>`)"
TOPIC_LINE = re.compile(r"^(\s*)[-*]\s+[`*_]*([\w.-]+)[`*_]*\s*:[`*_]*\s*(.*)$")

def names_one(rest, changed):
    """True when the text names a file of the diff: its whole path, or the end of it (the name alone too)
    when no other file of the diff ends so — a path of its own, never one that only shares the name
    (`other/lib.rs`, `mylib.rs` beside a changed `core/lib.rs`)."""
    for token in re.findall(r"[\w./-]+", rest):
        t = (token[2:] if token.startswith("./") else token).rstrip(".")
        if t and (t in changed or len([f for f in changed if f.endswith("/" + t)]) == 1):
            return True
    return any(re.search(r"(?<![\w./-])%s(?![\w/-])" % re.escape(f), rest)  # a path the tokens cut: a space in it
               for f in changed if re.search(r"[^\w./-]", f))

def cmd_gate(a):
    gate(a.base, a.fresh)
    if a.base:  # the slice review's gate: what it reads next, said where every reviewer looks
        print("review table: %s" % REVIEW_TABLE)
        names = sorted(kinds())
        if names:
            print("conventions: %d kind(s) in %s/references/ (%s) — read the topic of each kind this diff touches; "
                  "the review names them under `## Conventions`, %s" % (len(names), SKILL, ", ".join(names), CONVENTIONS_LINE))
    return 0

def conventions_checked(body, base):
    """What a slice review's `## Conventions` lacks, or None: a line per kind of the skill the diff touches,
    each naming a file of the diff, or `- none: <why>`; never a kind the skill does not have."""
    known = kinds()
    if not known:
        return None
    if not (base and ancestor(base)):  # a diff it cannot read is not an empty one
        return "Base %s is not an ancestor of HEAD: the review's diff cannot be told" % (base[:12] or "(none)")
    changed = [f for f in git("diff", "--name-only", "-z", "%s..HEAD" % base, "--", ".", ":(exclude)" + M).split("\0") if f]
    if not changed:
        return None
    how = "one line per kind of the skill this diff touches, %s; kinds: %s (%s/references/<kind>.md)" % (
        CONVENTIONS_LINE, ", ".join(sorted(known)), SKILL)
    found = [m.groups() for m in map(TOPIC_LINE.match, sections(body).get("Conventions", "").splitlines()) if m]
    top = min((len(indent.expandtabs(4)) for indent, _, _ in found), default=0)  # a nested line is a detail of the one above
    lines = [(name, rest) for indent, name, rest in found if len(indent.expandtabs(4)) == top]
    if not lines:
        return "the review has no line under `## Conventions`: " + how
    unknown = sorted({name for name, _ in lines if name.lower() != "none" and name not in known})
    if unknown:
        return "`## Conventions` names %s, no kind of the skill: %s" % (", ".join(unknown), how)
    for name, rest in lines:
        if name.lower() == "none":
            if not rest.strip(" \t`*_.—–-"):
                return "`- none:` says why no kind of the skill applies to this diff"
        elif not names_one(rest, changed):
            return ("`- %s:` names no file of the diff (%s..HEAD): the file you checked against that topic — its path as "
                    "`git diff --name-only` gives it — with its line" % (name, base[:9]))
    return None

def move(s, state):
    """Moves the slice's file on disk; the commit (`publish`) records the move and reconciles the index."""
    dest = "%s/slices/%s/%s.md" % (M, state, s["stem"])
    os.makedirs(os.path.join(ROOT, os.path.dirname(dest)), exist_ok=True)
    os.replace(os.path.join(ROOT, s["path"]), os.path.join(ROOT, dest))
    return dest

def review_files():
    """The review files land and tag commit, one by one — on disk or tracked (a deletion is recorded too):
    a draft is never among them."""
    tracked = [r for r in git("ls-files", "-z", "--", REVIEWS, check=False).split("\0") if r]
    return sorted({r for r in list(walk(REVIEWS)) + tracked if r.endswith(".md") and not r.endswith(".draft.md")})

def drop_drafts():
    """Review drafts are working files: removed once land or tag has committed reviews/."""
    for rel in [r for r in walk(REVIEWS) if r.endswith(".draft.md")]:
        os.remove(os.path.join(ROOT, rel))

def write_header(rel, key, value, append=False):
    """Sets the header line `<Key>: <value>` of a slice file, after the other header lines; append adds
    one more line of that key (Friction, Gate: one per round)."""
    lines = read(rel).splitlines()
    top = next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))
    hdr = {i: m.group(1).lower() for i, m in ((i, re.match(r"^[-*\s]*(?:\*\*)?(kind|release|examples|base|after|built|friction|gate)(?:\*\*)?\s*:",
                                                          lines[i], re.I)) for i in range(top)) if m}
    mine = [i for i, k in hdr.items() if k == key.lower()]
    if mine and not append:
        lines[mine[0]] = "%s: %s" % (key, value)
    else:  # after its own key's lines: a round's Friction and Gate stay in two runs
        lines.insert(max(mine or hdr) + 1 if hdr else 0, "%s: %s" % (key, value))
    with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

def friction(value):
    """-> the friction as written: `none`, or `<category>: <note>` of at most FRICTION_WORDS words."""
    v = " ".join((value or "").split())
    if v.lower() == "none":
        return "none"
    m = re.fullmatch(r"([\w-]+)\s*:\s*(.+)", v)
    need(m and m.group(1).lower() in FRICTION, "--friction %r: `none` or `<category>: <note>`, category one of %s"
         % (value, ", ".join(FRICTION)))
    words = len(m.group(2).split())
    need(words <= FRICTION_WORDS, "--friction: %d words, at most %d" % (words, FRICTION_WORDS))
    return "%s: %s" % (m.group(1).lower(), m.group(2))

def cmd_start(a):
    with locked():  # the state read under the lock: what was checked is what moves
        sls = slices()
        s = find_slice(a.slice, sls)
        need(s["state"] == "todo", "%s is in %s, not todo" % (s["stem"], s["state"]))
        doing = [x["stem"] for x in sls if x["state"] == "doing"]
        need(not doing, "a slice is already in doing: %s" % ", ".join(doing))
        held = open_stack_reviews()
        need(not held, "stack review %s is open: nothing starts until it is done" % ", ".join(held))
        waits = waits_for(s, sls)
        need(not waits, "%s waits for %s (After:)" % (s["stem"], ", ".join(waits)))
        clean("commit or discard first")
        sha, snap = head(), snapshot(s["path"])
        dest = move(s, "doing")
        write_header(dest, "Base", sha)
        try:
            publish([s["path"], dest], "mm start %s" % s["stem"], sha)
        except Refused:
            restore(s["path"], snap, dest)
            raise
    print("started %s: %s (Base %s)" % (s["stem"], dest, sha[:12]))
    return 0

def cmd_park(a):
    with locked():
        s = find_slice(a.slice, slices())
        need(s["state"] == "doing", "%s is in %s, not doing" % (s["stem"], s["state"]))
        clean("commit or discard first")
        need(s["base"] and subprocess.run(["git", "rev-parse", "-q", "--verify", s["base"] + "^{commit}"],
                                          cwd=ROOT, capture_output=True).returncode == 0,
             "%s has no valid Base: (%r): its work cannot be checked" % (s["stem"], s["base"]))
        work = git("diff", "--name-only", "%s..HEAD" % s["base"], "--", ".", ":(exclude).mismagent").split()
        need(not work, "%s has work since Base (%d file(s)): finish it, or revert it first"
             % (s["stem"], len(work)))
        sha, snap, text = head(), snapshot(s["path"]), read(s["path"])
        dest = move(s, "todo")
        with open(os.path.join(ROOT, dest), "w", encoding="utf-8") as f:
            f.write("\n".join(l for l in text.splitlines()
                               if not re.match(r"^[-*\s]*(?:\*\*)?base(?:\*\*)?\s*:", l, re.I)) + "\n")
        try:
            publish([s["path"], dest], "mm park %s" % s["stem"], sha)
        except Refused:
            restore(s["path"], snap, dest)
            raise
    print("parked %s: %s" % (s["stem"], dest))
    return 0

def changes_under(paths, named=()):
    """The status entries under these paths (run debris left out) and of the files named, exactly:
    [(xy, path, old)]."""
    return [(xy, p, old) for xy, p, old in status()
            if (any(under(x, paths) for x in (p, old) if x) and not DEBRIS.search(p)) or p in named or old in named]

def named_files(paths, own, shared, cmd):
    """The files a caller names, from the repository's root and as named (a link stays the link, never its
    target): each under `shared` — or under `own`, taken anyway — none a folder, on disk or tracked (a
    folder would take another session's files beside the caller's), none run debris."""
    out = []
    for p in paths:
        full = os.path.abspath(p)
        rel = os.path.relpath(os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full)),
                              os.path.realpath(ROOT)).replace(os.sep, "/")
        need(under(rel, tuple(shared) + tuple(own)), "%s: not a file `mm %s` commits by name (those under %s)"
             % (p, cmd, ", ".join(shared)))
        at = os.path.join(ROOT, rel)
        tracked = [x for x in git("--literal-pathspecs", "ls-files", "-z", "--", rel, check=False).split("\0") if x]
        need(not (os.path.isdir(at) and not os.path.islink(at)) and all(x == rel for x in tracked),
             "%s is a folder: name the files you wrote or deleted in it (another session's may sit beside them)" % p)
        need(not DEBRIS.search(rel), "%s: run debris by its name: mm never commits it (rename it, or leave it out)" % p)
        if not under(rel, own):
            out.append(rel)
    return tuple(out)

REFERENCE = re.compile(r".*?: (After: .* names no single slice|example EX-\d+ is not in )")  # run_check's, on the tree

def committed_under(sha, *paths):
    return [f for f in git("ls-tree", "-r", "-z", "--name-only", sha, "--", *paths, check=False).split("\0") if f]

def dangling(sl, sha, files):
    """What this slice names that the commit of `files` on sha will not hold, read as the gate reads
    the tree (`examples`, `slices`, `dep`): an example with no row in the example files committed at sha,
    an `After:` that is not exactly one slice, and another one, among those committed at sha and those of
    `files`. Another session's uncommitted draft — a row added or deleted, a slice written or removed —
    changes nothing here. -> errors."""
    rows = {r["id"] for r in examples([(f, git("show", "%s:%s" % (sha, f), check=False))
                                       for f in committed_under(sha, EXAMPLES, OLD_EXAMPLES)
                                       if f == OLD_EXAMPLES or (f.startswith(EXAMPLES + "/") and f.endswith(".md"))])[0]}
    a_slice = re.compile(r"%s/slices/(%s)/[^/]+\.md" % (re.escape(M), "|".join(STATES)))
    mine = {f for f in files if a_slice.fullmatch(f)}
    held = ({f for f in committed_under(sha, M + "/slices") if a_slice.fullmatch(f)} - mine) | {
        f for f in mine if os.path.isfile(os.path.join(ROOT, f))}
    stems = sorted({os.path.basename(f)[:-3] for f in held})
    def one(ref):  # exactly one slice by that stem or number, itself included in the count, and not itself
        hits = [st for st in stems if st == ref or (ref.isdigit() and re.match(r"\d+", st)
                                                     and int(re.match(r"\d+", st).group()) == int(ref))]
        return len(hits) == 1 and hits[0] != sl["stem"]
    return (["%s: example %s has no row in a committed example file (specify is writing it: run this again after "
             "its `mm spec`)" % (sl["path"], ex) for ex in sl["examples"] if ex not in rows]
            + ["%s: After: %r names no single committed slice (another session's draft, or two slices: run this "
               "again once it is committed, or name it too if it is yours)" % (sl["path"], r)
               for r in sl["after"] if not one(r)])

def commit_beside(own, subject, what, broken, named=(), shared=(), holds=(), allow_empty=False):
    """Under the lock: what changed under `own` and in the `named` files — those exactly, by name — as one
    commit with this subject beside whatever else is dirty or staged. Refuses a rename across those paths,
    a path staged with other content than the tree's, a check error naming one of them or of `holds`, and
    a slice among the named that names an example or a slice (After:) not committed and not in this
    commit; HEAD is read first, so what
    is selected and checked is committed on that HEAD or selected, checked and built again (a commit
    beside ours moved it), three times. -> (changes, HEAD, committed, left): left, what is still
    uncommitted under `shared` — nobody named it. Nothing changed and not allow_empty: no commit."""
    def chosen(x):
        return under(x, own) or x in named
    for _ in range(3):
        sha, changes = head(), changes_under(own, named)
        if not changes and not allow_empty:
            return [], None, False, [p for _, p, _ in changes_under(shared)]
        for xy, p, old in changes:
            need(not old or chosen(p) == chosen(old), "%s -> %s: a rename across the %s paths is "
                 "nobody's: undo it, or finish it by hand" % (old, p, what))
            need(xy[0] in " ?" or xy[1] == " ", "%s: staged with other content than the tree's (%s): `git restore "
                 "--staged -- %s` first" % (p, xy.strip(), p))
        files = [x for _, p, old in changes for x in (p, old) if x]
        bad = [e for e in run_check()[0] if any(h in e for h in [x + "/" for x in own] + files + list(holds))]
        if named:  # the check reads the tree, this commit takes a part of it: the named slices' references
            bad = [e for e in bad if not REFERENCE.match(e) or e.split(": ", 1)[0] not in named] + [
                e for sl in slices() if sl["path"] in named for e in dangling(sl, sha, files)]  # by the commit
        need(not bad, "%s (a builder's gate reads the same tree):\n%s" % (broken, "\n".join(bad)))
        try:
            return (changes, *publish(files, subject, sha, allow_empty=allow_empty),
                    [p for _, p, _ in changes_under(shared)])
        except Refused as e:
            if "HEAD moved" not in str(e):
                raise
    raise Refused("HEAD kept moving while committing: run it again")

def committed_as(subject, what, changes, new, committed, left):
    """The lines a commit beside a build ends on."""
    line = ("nothing to commit: the %s paths are as committed" % what if not changes and not committed else
            "%s: nothing changed, recorded as %s (an empty commit: the pass ran)" % (subject, new[:12]) if not changes else
            "%s: %d file(s), %s" % (subject, len(changes), new[:12]) if committed else
            "%s: the %s paths were as committed; the index follows HEAD" % (subject, what))
    return line + ("\nleft as they are, not named: %s — another session's; if yours, run it again naming them"
                   % ", ".join(left) if left else "")

def cmd_spec(a):
    note = " ".join(a.note.split())
    need(note, "spec: say what this commit specifies (`R1: EX-9 refund, slice 09`)")
    with locked():  # selected and checked under the lock: what was checked is what is committed
        done = commit_beside(SPEC, "specify %s" % note, "spec", "the spec does not hold together", holds=(M + "/",))
    print(committed_as("specify %s" % note, "spec", *done))
    return 0

def cmd_conventions(a):
    note = " ".join(a.note.split())
    need(note, "conventions: say what was decided (`errors: topic updated; logging: rejected`)")
    with locked():
        named = named_files(a.paths, DECIDED, DECIDED_NAMED, "conventions") + (
            (find_slice(a.slice, slices())["path"],) if a.slice else ())  # its ## Answer
        done = commit_beside(DECIDED, "conventions %s" % note, "conventions", "the conventions do not hold together",
                             named, DECIDED_NAMED)
    print(committed_as("conventions %s" % note, "conventions", *done))
    return 0

def hand_over():
    """Marks `- ask ` the plain proposals still in the file: the curator left them to the human.
    -> (how many, the file as it was — what a refused commit puts back — or None when none changed)."""
    try:
        with open(os.path.join(ROOT, PROPOSALS), encoding="utf-8", newline="") as f:  # the line ends as they are
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return 0, None
    lines = [l for l in text.splitlines(keepends=True) if not l.startswith("- curate:")]  # mm's own line, of a refusal
    out = [re.sub(r"^(\s*)- ", r"\1- ask ", l) if l.lstrip().startswith("- ") and not HUMANS.match(l) else l
           for l in lines]
    left = sum(1 for a, b in zip(out, lines) if a != b)
    if "".join(out) == text:
        return 0, None
    snap = snapshot(PROPOSALS)
    with open(os.path.join(ROOT, PROPOSALS), "w", encoding="utf-8", newline="") as f:
        f.write("".join(out))
    return left, snap

def cmd_curated(a):
    note = " ".join(a.note.split())
    need(note, "curated: say what you wrote, fixed or left (`commands: Shape as the code has it; recipe "
               "add-a-tool written; 1 left to the human`)")
    with locked():
        # between slices only: a slice's gate reads a change to the skill since its Base as someone's who is
        # not the human (`not_the_humans`), and its review reads the skill its builder read
        doing = [x["stem"] for x in slices() if x["state"] == "doing"]
        need(not doing, "%s is in doing: the skill changes between slices, never under one" % ", ".join(doing))
        need(os.path.isfile(os.path.join(ROOT, SKILL, "SKILL.md")), "no %s/SKILL.md: the first curation writes the "
             "skill (its frontmatter, the kinds by category) before it is committed" % SKILL)
        left, snap = hand_over()
        try:  # checked whether or not anything changed: a skill that cites a file since moved is the curator's to fix
            bad = [e for e in run_check()[0] if SKILL + "/" in e]
            need(not bad, "the skill does not hold together (a builder's gate reads the same tree):\n%s" % "\n".join(bad))
            done = commit_beside(CURATED, "curated %s" % note, "skill", "the skill does not hold together")
        except Refused:
            if snap:
                restore(PROPOSALS, snap)
            if not plain_proposals():  # the curator took its lines out and its work is on disk, uncommitted:
                with open(os.path.join(ROOT, PROPOSALS), "a", encoding="utf-8") as f:  # `next` asks for it again
                    f.write(("" if read(PROPOSALS).endswith("\n") or not read(PROPOSALS) else "\n") + UNFINISHED + "\n")
            raise
    print(committed_as("curated %s" % note, "skill", *done))
    if left:
        print("%d proposal(s) left to the human, marked `- ask `: they ride on `start`" % left)
    return 0

def cmd_designed(a):
    note = " ".join(a.note.split())
    need(note, "designed: say what the pass did (`R1: 2 refactor slices, 3 notes dropped`, `R1: nothing to pay down`)")
    with locked():  # always a commit: a pass that changed nothing is recorded too, or `next` asks for it again
        done = commit_beside(PASSED, "design pass %s" % note, "design pass",
                             "what the design pass wrote does not hold together",
                             named_files(a.paths, PASSED, PASSED_NAMED, "designed"), PASSED_NAMED, allow_empty=True)
    print(committed_as("design pass %s" % note, "design pass", *done))
    return 0

def cmd_built(a):
    fr = friction(a.friction)  # cheap first: a refused note is not worth a gate run
    sls = slices()
    s = find_slice(a.slice, sls)
    need(s["state"] == "doing", "%s is in %s, not doing" % (s["stem"], s["state"]))
    doing = [x for x in sls if x["state"] == "doing"]
    need(len(doing) == 1, two_doing(doing))
    clean("commit your work first")
    staged = git("diff", "--cached", "--name-only", "--", SHOTS, check=False).split()
    need(not staged, "%d shot(s) staged (%s): a slice's screens are never committed — `git restore --staged %s`"
         % (len(staged), staged[0] if staged else "", SHOTS))
    work = git("diff", "--name-only", "%s..HEAD" % s["base"], "--", ".", ":(exclude).mismagent",
               check=False).split() if s["base"] else []
    need(work, "nothing built since mm start (no change outside .mismagent/ since Base)")
    need(ancestor(s["base"]), "%s: Base %s is not an ancestor of HEAD: its work cannot be checked"
         % (s["stem"], s["base"][:12]))
    revs = reviews(s["stem"])
    r = at_head(revs, head())
    need(not r, "review %d is at HEAD: nothing changed since it" % (r or {"k": 0})["k"])
    took = gate(s["base"])  # what the reviewer will check: the builder sees it first
    errs = design_errors(s)
    need(not errs, "; ".join(errs))
    if s["design"]:  # on disk for the reviewer, never committed: a set per round bloats the history
        shoot(s["stem"], s["design"])
    with locked():
        sha, snap = head(), snapshot(s["path"])
        revs = reviews(s["stem"])  # again: a review may have come during the gate
        need(not at_head(revs, sha), "a review arrived at HEAD during the gate: nothing to build on")
        rnd = len(revs) + 1
        write_header(s["path"], "Built", rnd)
        write_header(s["path"], "Friction", "%d: %s" % (rnd, fr), append=True)
        write_header(s["path"], "Gate", "%d: %d" % (rnd, took), append=True)
        try:
            publish([s["path"]], "%s: built (round %d)" % (s["stem"], rnd), sha)  # again in a round: same header
        except Refused:
            restore(s["path"], snap)
            raise
    print("built %s, round %d: ready for review" % (s["stem"], rnd))
    return 0

def cmd_shot(a):
    sls = slices()
    try:
        mine = [find_slice(a.target, sls)]
        target = mine[0]["stem"]
    except Refused:
        mine, target = [s for s in sls if s["release"] == a.target], a.target
        need(mine, "%s is neither a slice nor a release" % a.target)
    errs = [e for s in mine for e in design_errors(s)]
    need(not errs, "; ".join(errs))
    refs = list(dict.fromkeys(r for s in mine for r in s["design"]))
    need(refs, "%s names no artboard (Design:)" % target)
    shoot(target, refs)
    return 0

def cmd_review(a):
    v, sls = a.verdict.upper(), slices()
    fr = friction(a.friction) if a.friction else ""
    need(a.look is None or a.look >= 0, "--look: the number of artboard pairs that differ (0 or more)")
    try:
        mine = find_slice(a.target, sls)
    except Refused:
        mine = None
    if mine:
        need(a.look is None, "--look is a release review's: a slice's look difference is a REWORK")
        need(mine["state"] == "doing", "%s is in %s, not doing" % (mine["stem"], mine["state"]))
        target, allowed = mine["stem"], ("PASS", "REWORK", "DIRECT")
    else:
        need(any(x["release"] == a.target for x in sls), "%s is neither a slice nor a release" % a.target)
        # a risk or a proposal this review wrote is its output, never what refuses it
        holds = [h for h in release_ready(a.target, examples()[0], sls, config()) if h[0] not in ("risk", "proposals")]
        need(not holds, "%s: not ready for a release review: %s" % (a.target, holds[0][1] if holds else ""))
        target, allowed = a.target, ("HEALTHY", "DESIGN-PASS")
        need(a.look is not None or not any(x["design"] for x in sls if x["release"] == a.target),
             "%s: a slice has Design: — --look <n> names how many artboard pairs differ (0 when all match)" % a.target)
    need(v in allowed, "verdict %s: %s takes %s" % (v, target, " | ".join(allowed)))
    sha = head()
    heads = code_heads(sha)  # specify's commits beside the build change no code: the review still holds
    need(len(a.sha) >= 7 and any(h.startswith(a.sha.lower()) for h in heads),
         "HEAD moved since you read it (%s, now %s): review again what is there now" % (a.sha, sha[:12]))
    clean("a review covers committed code only")
    draft = os.path.join(ROOT, REVIEWS, "%s.draft.md" % target)  # under reviews/: it leaves the tree clean
    src = a.body or draft  # --body is the caller's path, relative to where mm runs
    try:
        with open(src, encoding="utf-8") as f:
            body = f.read()
    except (OSError, UnicodeDecodeError):
        body = ""
    need(body.strip(), "%s is missing or empty: the checklist and the findings go there"
         % (a.body or os.path.relpath(draft, ROOT)))
    if not a.body:  # a draft left by an earlier, refused attempt is not this review
        need(os.path.getmtime(draft) >= int(git("log", "-1", "--format=%ct", heads[-1]).strip()),
             "%s was written before HEAD: write the review of the code at HEAD" % os.path.relpath(draft, ROOT))
    if mine and v in ("PASS", "REWORK"):  # DIRECT is the architect's order, not a review of the diff
        lacks = conventions_checked(body, mine["base"])
        need(not lacks, lacks)
    k = max((r["k"] for r in reviews(target)), default=0) + 1
    rel = "%s/%s-%d.md" % (REVIEWS, target, k)
    os.makedirs(os.path.join(ROOT, REVIEWS), exist_ok=True)
    with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
        f.write("VERDICT: %s\nSHA: %s\n%s%s\n%s\n" % (v, sha, "LOOK: %d\n" % a.look if a.look is not None else "",
                                                      "FRICTION: %s\n" % fr if fr else "", body.strip()))
    if not a.body:
        os.remove(draft)
    print(rel)
    return 0

def landable(s, sha, tree=True):
    """What land needs at sha, checked before the gate (the tree too) and again after it: a PASS there."""
    r = at_head(reviews(s["stem"]), sha)
    need(r and r["verdict"] == "PASS", "no PASS review of %s at HEAD" % s["stem"])
    if tree:
        clean("the PASS does not cover uncommitted changes")

def cmd_land(a):
    sls = slices()
    s = find_slice(a.slice, sls)
    need(s["state"] == "doing", "%s is in %s, not doing" % (s["stem"], s["state"]))
    doing = [x for x in sls if x["state"] == "doing"]
    need(len(doing) == 1, two_doing(doing))
    landable(s, head())
    exs, _ = examples()
    missing = unmarked(s, markers(), {e["id"] for e in exs if e["superseded"]})
    need(not missing, "%s has no acceptance marker under %s/: a done slice proves its examples"
         % (", ".join(missing), ", ".join(acceptance())))
    gate()
    with locked():
        sha = head()  # the one HEAD: checked, then the parent of the commit
        landable(s, sha, tree=False)  # again: the gate took a while, and a commit beside it voids the PASS
        snap = snapshot(s["path"])
        dest = move(s, "done")
        extra = review_files() + [p for p in (NOTES, PROPOSALS) if os.path.exists(os.path.join(ROOT, p))]
        try:
            publish([s["path"], dest, *extra], "mm land %s" % s["stem"], sha)
        except Refused:
            restore(s["path"], snap, dest)
            raise
        drop_drafts()
    print("landed %s" % s["stem"])
    return 0

def taggable(rel, why, sha, tree=True):
    """What tag needs at sha, checked before the gate (the tree too) and again after it: ready, a review
    there, --why where the review asks it; -> the review."""
    exs, sls = examples()[0], slices()
    need(any(s["release"] == rel for s in sls), "no slice has Release: %s" % rel)
    holds = release_ready(rel, exs, sls, config())
    need(not holds, "%s: %s" % (rel, "; ".join(w for _, w in holds)))
    if tree:
        clean("")
    r = at_head(reviews(rel), sha)
    need(r, "%s: no release review at HEAD %s: the conductor runs one" % (rel, sha[:12]))
    need(r["verdict"] == "HEALTHY" or why, "%s: review %d is DESIGN-PASS: `tag %s --why '…'` records why its "
         "findings are accepted" % (rel, r["k"], rel))
    need(not r["look"] or why, "%s: review %d names %d artboard pair(s) that differ: `tag %s --why '…'` records "
         "why the look is accepted" % (rel, r["k"], r["look"], rel))
    return r

def cmd_tag(a):
    rel = a.release
    need(rel not in tags(), "%s is already tagged" % rel)
    taggable(rel, a.why, head())
    gate()
    with locked():
        sha = head()  # the one HEAD: checked, then the parent of the review's commit, then tagged
        r = taggable(rel, a.why, sha, tree=False)  # again: a slice or an example may have joined the release
        kept = review_files() + [p for p in ("%s/%s" % (SHOTS, rel),) if os.path.isdir(os.path.join(ROOT, p))]
        decision = accepted(rel, r, a.why) if r["verdict"] != "HEALTHY" or r["look"] else None
        try:
            if kept or decision:  # the release's shots, past a .gitignore of the slices'
                sha, _ = publish(kept + ([decision] if decision else []), "review: %s" % rel, sha, force=True)
        except Refused:
            if decision:
                os.remove(os.path.join(ROOT, decision))
            raise
        git("tag", "-a", rel, "-m", "mismagent release %s — review %d %s" % (rel, r["k"], r["verdict"]), sha)
        drop_drafts()
    print("tagged %s at %s" % (rel, sha[:12]))
    return 0

def accepted(rel, r, why):
    """Writes the decision that tags rel over review r's open findings, in the human's words; -> its path."""
    os.makedirs(os.path.join(ROOT, M, "decisions"), exist_ok=True)
    path = "%s/decisions/%04d-confirm-%s.md" % (M, next_number(), rel)
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        f.write("# %s tagged over review %d (%s%s)\n\nThe human, %s: \"%s\"\n\n## Evidence\n- %s at %s\n"
                % (rel, r["k"], r["verdict"], ", %d look pair(s) differ" % r["look"] if r["look"] else "",
                   time.strftime("%Y-%m-%d"), why, r["path"], r["sha"]))
    return path

def ctime(*args):
    out = git("log", "-1", "--format=%ct", *args, check=False).strip()
    return int(out) if out.isdigit() else None

def pct(values, q):
    """Nearest-rank percentile of a non-empty list."""
    v = sorted(values)
    return v[max(0, -(-len(v) * q // 100) - 1)]

def cmd_log(a):
    sls = [s for s in slices() if not a.release or s["release"] == a.release]
    need(sls or not a.release, "no slice has Release: %s" % a.release)
    entries, built = [], 0  # (category, who, where, note)
    for s in sls:
        for rnd, text in s["friction"]:
            built += 1
            if text != "none":
                cat, note = text.split(":", 1)
                entries.append((cat, "builder", "%s r%d" % (s["stem"], rnd), note.strip()))
    for prefix in [s["stem"] for s in sls] + sorted({s["release"] for s in sls}):
        for r in reviews(prefix):
            if r["friction"] and r["friction"] != "none":
                cat, note = r["friction"].split(":", 1)
                entries.append((cat, "reviewer", "%s-%d" % (prefix, r["k"]), note.strip()))
    landed, lands = [], {}
    for line in git("log", "--format=%ct %s", check=False).splitlines():
        when, _, subject = line.partition(" ")
        if subject.startswith("mm land ") and when.isdigit():
            lands.setdefault(subject[len("mm land "):], int(when))  # newest first: the last land
    for s in (s for s in sls if s["state"] == "done"):
        start, end = ctime(s["base"]) if s["base"] else None, lands.get(s["stem"])
        landed.append({"slice": s["stem"], "rounds": len(reviews(s["stem"])),
                       "doubts": s["answers"],
                       "minutes": (end - start) // 60 if start and end and end >= start else None})
    counts = {c: sum(1 for e in entries if e[0] == c) for c in FRICTION}
    secs = [t for s in sls for _, t in s["gate"]]
    data = {"built_rounds": built, "friction": counts, "gate_seconds": secs,
            "entries": [dict(zip(("category", "who", "where", "note"), e)) for e in entries], "landed": landed}
    if a.json:
        print(json.dumps(data, indent=2))
        return 0
    named = sum(1 for e in entries if e[1] == "builder")
    print("friction: %d of %d built rounds (%d%%) · %s" % (
        named, built, 100 * named // built if built else 0,
        " · ".join("%s %d" % (c, n) for c, n in counts.items() if n) or "none"))
    if landed:
        rounds, mins = [x["rounds"] for x in landed], [x["minutes"] for x in landed if x["minutes"] is not None]
        print("landed %d: rounds median %d p75 %d · doubts %d · wall-clock median %s p75 %s min" % (
            len(landed), pct(rounds, 50), pct(rounds, 75), sum(x["doubts"] for x in landed),
            pct(mins, 50) if mins else "-", pct(mins, 75) if mins else "-"))
    if secs:
        print("gate: %d run(s) by mm built · median %d s p75 %d s max %d s" % (
            len(secs), pct(secs, 50), pct(secs, 75), max(secs)))
    for c in FRICTION:
        for _, who, where, note in (e for e in entries if e[0] == c):
            print("%s: %s (%s): %s" % (c, where, who, note))
    return 0

def next_number():
    """The next four-digit number unused in decisions/ and stack-reviews/ (specify reserves them in both)."""
    used = [int(n[:4]) for d in (M + "/decisions", STACK_REVIEWS) for n in ls(d) if re.match(r"\d{4}", n)]
    return max(used, default=0) + 1

SUBCOMMANDS = (  # name, help, positional argument (name, help) or a --json flag
    ("status", "slices per state and release, examples vs acceptance tests, notes", "--json"),
    ("next", "exactly one next action: <action> <arg...> — <reason>", "--json"),
    ("start", "todo -> doing, write Base:, commit (clean tree, nothing in doing)",
     ("slice", "slice stem (NN-name), its number, or its path")),
    ("park", "doing -> todo, drop Base:, commit (clean tree, no work since Base)",
     ("slice", "slice stem (NN-name), its number, or its path")),
    ("spec", "commit the human's spec files beside a build — brief, event storm, releases, examples, slices in "
     "todo, decisions, artboards, stack reviews — in an index of its own, subject `specify <note>`; the rest of "
     "the tree stays; nothing to commit is fine",
     ("note", "what this commit specifies, e.g. `R1: EX-9 refund, slice 09`")),
    ("conventions", "commit what the conventions session decided — the conventions skill, the proposals and the "
     "design notes whole; a decision or ARCHITECTURE.md only when named; with --slice that slice's file — in an "
     "index of its own, subject `conventions <note>`; the rest of the tree stays; nothing to commit is fine",
     ("note", "what was decided, e.g. `errors: topic updated; logging: rejected`")),
    ("curated", "the curator's work is done: commit the conventions skill and the proposals, in an index of its "
     "own, subject `curated <note>`; refuses a skill that does not hold together (check's errors on it) and "
     "a slice in doing; a plain proposal still in the file is marked `- ask `: the human's, and `next` does "
     "not ask for the same curation again",
     ("note", "what was written, fixed or left, e.g. `commands: Shape as the code; recipe add-a-tool`")),
    ("designed", "the architect's design pass is done: commit the design notes and the proposals, and the files "
     "it names of what it wrote (ARCHITECTURE.md, decisions, slices in todo, release files), in an index of its "
     "own, subject `design pass <note>` — an empty commit when the pass changed nothing, so `next` does not ask "
     "for it again",
     ("note", "what the pass did, e.g. `R1: 2 refactor slices, 3 notes dropped`")),
    ("built", "the builder is done: gate green, screens on disk (Design:), write Built:, Friction:, Gate: <round>, commit",
     ("slice", "slice stem (NN-name), its number, or its path")),
    ("review", "write the next review file from its draft (HEAD unchanged since --sha)",
     ("target", "slice stem or number, or release token")),
    ("land", "doing -> done, commit (PASS at HEAD, clean tree, gate green)",
     ("slice", "slice stem (NN-name), its number, or its path")),
    ("gate", "run check, then test and lint from CLAUDE.md ## mismagent (--base: the slice's files too); a "
     "command already green on this code tree is not run again: its run and its output are named; with --base it "
     "ends with what the slice review reads: the review table and the kinds of the conventions skill", None),
    ("shot", "render the screens of a slice's or a release's artboards (Design:) with the project's "
     "shot command, into .mismagent/shots/<target>/; prints each pair",
     ("target", "slice stem or number, or release token")),
    ("tag", "git tag -a <release> (ready, clean tree, a review at HEAD — DESIGN-PASS with --why, gate green); commits the release's review and shots",
     ("release", "release token, e.g. R0")),
    ("check", "files well formed, acceptance markers, sensors, guarded files, the releases' specs, the map", None),
    ("log", "the method's friction per category (built rounds, reviews), and rounds, doubts and wall-clock "
     "of the landed slices, the gate's seconds per built round — read-only", "--json"))

def parser():
    p = argparse.ArgumentParser(prog="mm", description="mismAgent 0.7: slice lifecycle, git, counting.")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="command")
    for name, help_, arg in SUBCOMMANDS:
        s = sub.add_parser(name, help=help_, description=help_)
        s.set_defaults(fn=globals()["cmd_" + name])
        if arg == "--json":
            s.add_argument("--json", action="store_true", help="machine-readable output")
        elif arg:
            s.add_argument(arg[0], help=arg[1])
    rv = sub.choices["review"]
    rv.add_argument("verdict", help="PASS | REWORK | DIRECT (a slice), HEALTHY | DESIGN-PASS (a release)")
    rv.add_argument("--sha", required=True, help="the HEAD you read when the review began")
    rv.add_argument("--look", type=int, help="a release review: the artboard pairs that differ (required when "
                    "a slice of the release has Design:; tag then needs --why)")
    rv.add_argument("--friction", help="what in the method (never the code) got in the way: "
                    "`<category>: <note>` (%s; at most %d words) or none" % (", ".join(FRICTION), FRICTION_WORDS))
    sub.choices["built"].add_argument("--friction", required=True, help="what in the method (never the code) "
                                      "slowed this round: `<category>: <note>` (%s; at most %d words) or none"
                                      % (", ".join(FRICTION), FRICTION_WORDS))
    sub.choices["log"].add_argument("--release", help="only this release's slices and reviews")
    sub.choices["conventions"].add_argument("paths", nargs="*", help="the decisions the session wrote, and "
                                            "ARCHITECTURE.md if it changed it: files, never a folder (specify, the "
                                            "architect or a builder may have theirs beside them)")
    sub.choices["designed"].add_argument("paths", nargs="*", help="the files the pass wrote or deleted: "
                                         "ARCHITECTURE.md, decisions, slices in todo, release files — files, never "
                                         "a folder (specify may have its own beside them)")
    sub.choices["conventions"].add_argument("--slice", help="also commit this slice's file (the ## Answer the "
                                            "session wrote): its stem (NN-name), its number, or its path")
    rv.add_argument("--body", help="file with the checklist and the findings "
                    "(default: .mismagent/reviews/<target>.draft.md, removed once used)")
    sub.choices["tag"].add_argument("--why", help="the human's words accepting a DESIGN-PASS review's findings, "
                                    "written as .mismagent/decisions/NNNN-confirm-<release>.md")
    for name in ("check", "gate"):
        sub.choices[name].add_argument("--base", help="also refuse the human's files changed since this ref, "
                                       "and list the other examples' acceptance files the slice touched")
    sub.choices["gate"].add_argument("--fresh", action="store_true", help="run test and lint even when they are "
                                     "already green on this code tree (a release review; a suite you doubt)")
    sub.choices["check"].add_argument("--release", help="also refuse what does not hold together in this "
                                      "release's spec: an example in no slice, a feature or fix slice with no "
                                      "example, no release file or open questions in it (specify, before closing)")
    return p

def main(argv=None):
    global ROOT
    a = parser().parse_args(argv)
    try:
        p = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if p.returncode:
            raise Refused("not inside a git repository")
        ROOT = p.stdout.strip()
        return a.fn(a)
    except (Refused, Unreconciled) as e:
        sys.stdout.flush()  # stdout first: piped, it is buffered and would land after stderr
        print("mm: %s" % e, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
