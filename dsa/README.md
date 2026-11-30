# dsa: hand-written data structures and algorithms

This package holds the data structures and algorithms that the portal implements by hand
(4th-semester DSA course project). Each one is used inside a real feature, and is not a
separate demo.

## Rules

- `dsa/` is a plain Python package, not a Django app: it has no models and no migrations.
- The core logic does not use `sorted()`, `list.sort()`, `heapq`, `bisect`, `collections`,
  `dict` or `set`. Python lists are used only as plain arrays.
- Every module starts with a plain-language explanation of how it works. It also states the
  time and space complexity of each public operation.
- `dsa/tests/` checks edge cases, plus 200 random cases per structure against a Python
  built-in used as the oracle. The tests may use built-ins; the structures may not.
- Callers build each structure only from data the user is already allowed to see. The query
  is derived from `complaints.permissions.visible_complaints`, so the structures cannot leak
  anything new.

## Structures

| Structure | File | Where it is used | Complexity |
|---|---|---|---|
| Merge sort (stable) | `sorting.py` | Complaint lists: the Batch Advisor and Super Admin workspaces, and the student's My Submissions. Sort options: Latest activity, Newest, Oldest, Status, Category, Cohort. Also the Student Home "Your latest updates" list. | Time O(n log n) in every case; space O(n) |
| Hash table (separate chaining) | `hash_table.py` | "Go to reference" in both staff workspaces: a table from reference to complaint | `put`/`get`/`contains`: O(k) average, O(k + n) worst; resize O(n), amortised O(1) per put; `len`: O(1); space O(n) |
| Trie (prefix tree) | `trie.py` | The staff workspace search: student names, each word of a name, and SAP IDs, by prefix | `insert`: O(L·s); `starts_with`: O(L·s + m); space O(total characters) |
| Binary min-heap | `heap.py` | "Next complaint" (Batch Advisor): the oldest complaint still Received or Under Review | `push`/`pop`: O(log n); `peek`/`len`: O(1); space O(n) |
| Interval overlap sweep | `intervals.py` | Meetings: warns a Batch Advisor before they confirm or schedule a time that overlaps another of their Confirmed meetings that day, and places overlapping meetings side by side in the week view | `find_overlaps`: O(n log n) time, O(n) space; `overlaps_with`: O((c + 1) · n log n) time, O(n) space; `assign_lanes`: O(n log n + n · L) time for L lanes, O(n) space |
| General tree with DFS | `tree.py` | Academic Structure: the Department → Batch → Semester → Section outline, with each node's subtree totals (students, active students, open complaints) | `add_child`: O(1); `find_child`: O(b); `build_department_tree`: O(r·d·b + n log n); `dfs_totals`/`preorder`: O(n) time and space; `dfs_paths`: O(n·d) |
| Edit distance (dynamic programming) | `edit_distance.py` | Non-blocking "possibly a duplicate" warnings: open section issues in the same cohort, and the student's own open complaints on the New complaint form | `levenshtein`: O(x·y) time, O(min(x, y)) space; `find_similar`: O(c·x·y + c log c) time |

The variables in the table are:
- *x*, *y*: the lengths of the two texts compared;
- *c*: the candidate titles;
- *n*: the number of items;
- *r*: the flat cohort rows;
- *b*: the children of one tree node;
- *d*: the tree depth (4 levels);
- *c*: the meetings that overlap the chosen time;
- *k*: the key length;
- *L*: the length of the word or prefix;
- *s*: the children per trie node (at most the alphabet);
- *m*: the nodes under a matched prefix.

## How each one is wired

The first four are wired through `complaints/ordering.py`. The interval sweep is wired through
`meetings/presentation.py`.

- **Merge sort:** `sort_complaints` merge-sorts the filtered list in Python before it is paginated.
  - The database only filters; it does not order the rows.
  - Ties fall back to latest activity, using stability: the list is sorted by latest activity
    first, then by the chosen key.
  - The status order is the workflow order, defined once in `STATUS_ORDER`.
- **Hash table:** `reference_index` / `find_visible` build the table from the user's visible
  complaints (O(n)). Then they look the typed reference up once (O(1) on average).
  - In production, a database index on `reference` would do this job. The table makes the
    data structure visible for the course.
- **Trie:** `student_trie` / `matching_student_ids` build the trie from the students behind the
  visible complaints. The search shows complaints whose reference contains the query, or
  whose student matches it by prefix. For the Super Admin, a matching title also counts.
- **Min-heap:** `next_waiting` pushes every waiting complaint with the priority
  (submitted at, id), then pops the root, which is the oldest.
- **Interval sweep:** `overlap_warnings` loads the advisor's Confirmed meetings for that day.
  - `find_overlaps` merge-sorts them by start time, then makes one pass comparing each meeting
    with the latest end seen so far.
  - `overlaps_with` repeats that sweep without the meetings already found, so the warning names
    every clash, even one hidden behind a longer meeting.
  - It is a warning, not a block: the advisor can continue with the same time.
- **Tree and DFS:** `academics/structure.py` reads one row per existing cohort, builds the tree and
  runs `dfs_totals` once. The Academic Structure page renders the result as an expandable outline.
- **Edit distance:** `issues.services.similar_open_issues` and
  `complaints.services.possible_duplicates` pass the typed title and the allowed candidates to
  `find_similar`.
  - It scores each candidate with `similarity` (1 − distance / longer length), keeps those at 0.6
    or above, and merge-sorts them, highest first.
  - Candidates are only the cohort's open issues, or the student's own open complaints.
  - It is a warning, not a block: the person can still publish or submit.
