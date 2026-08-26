# Design Notes

Why this server exposes **5 tools** rather than the 35 that a faithful port of the
[API Dash REST API](https://api.apidash.dev) produced — the principles behind the change,
the sources they come from, and measured before/after comparisons.

- [1. Why the redesign](#1-why-the-redesign)
- [2. Principles, and where they come from](#2-principles-and-where-they-come-from)
- [3. What happened to the 35 tools](#3-what-happened-to-the-35-tools)
- [4. Before and after](#4-before-and-after)
- [5. Scorecard](#5-scorecard)
- [6. Trade-offs accepted](#6-trade-offs-accepted)
- [7. Checklist for adding a tool](#7-checklist-for-adding-a-tool)

---

## 1. Why the redesign

The first version of this server was a mechanical port: every FastAPI route became one MCP
tool. That is the obvious way to port an API and it produces a server that is technically
correct and practically poor. An HTTP endpoint is a unit of *transport*. A tool is a unit of
*agent decision-making*. They are not the same shape, and pretending they are produced three
concrete defects.

### Defect 1 — silent wrong answers

Every country tool required an exact ISO 3166-1 alpha-2 code. Agents rarely have one; they
have a name. So the agent guesses, and the guesses are not safe:

| Agent means | Guesses | Old server returns |
| --- | --- | --- |
| Germany | `GE` | **Georgia** — population 3,708,610 |
| China | `CH` | **Switzerland** |
| United Kingdom | `UK` | Error: "No country found…" |
| Japan | `JA` | Error |
| Spain | `SP` | Error |

The errors cost a retry. The first two rows are worse: they are *valid codes for different
countries*, so nothing raises, and the agent reports Georgia's 3.7M as Germany's population —
off by a factor of 22, with total confidence.

The fix was already sitting in the data. foss42's country records carry search aliases —
`GB` lists `["UK", "Britain"]` — that the REST API never used.

### Defect 2 — tool-selection error

20 of the 35 tools were case converters with near-identical descriptions: `to_camel_case`,
`to_camel_snake_case`, `to_pascal_case`, `to_pascal_snake_case`, `to_capital_case`,
`to_title_case`, `to_sentence_case`… Picking between them means comparing tool descriptions
the model cannot see side by side. Consolidated into one `style` enum, the same choice is a
single decision with every option and its output visible in one table.

### Defect 3 — no tool annotations

Every tool here is a pure, read-only, offline lookup. None of them said so. The MCP
specification treats unannotated tools **pessimistically**: potentially destructive,
non-idempotent, and open-world. Clients that honour the spec may therefore gate a
string-case conversion behind a confirmation prompt. All five tools now declare
`readOnlyHint`, `idempotentHint`, `destructiveHint` and `openWorldHint` explicitly.

### And it under-exposed the data

While shipping 35 tools, the old surface left real capability unreachable: international
dialing codes, region and subregion groupings, alpha-3 codes, country aliases, and
`upper_flat_case` were all present in foss42 and absent from the API. The redesign exposes
all of them — **with fewer tools, not more**, as fields and filters rather than new entries
in the tool list.

---

## 2. Principles, and where they come from

### Build workflows, not endpoints

> "More tools don't always lead to better outcomes." Build "a few thoughtful tools targeting
> specific high-impact workflows."
> — [Writing effective tools for AI agents](https://www.anthropic.com/engineering/writing-tools-for-agents), Anthropic

The worked example in that post folds `list_users` + `list_events` + `create_event` into a
single `schedule_event`. Ours is the direct parallel: `list_country_codes` +
`get_country_data` + `get_country_flag` + `get_country_name` +
`get_official_country_name` + `get_country_subdivisions` → **`get_country_info`**.

### Let agents work the way a person would

> Tools should "enable agents to subdivide and solve tasks in much the same way that a human
> would, given access to the same underlying resources."

A person asks about "India", not `IN`. `get_country_info` accepts a name, an alias, an
alpha-2 or an alpha-3 code, case-insensitively, and resolves it internally.

### Replace bulk dumps with search

The same post recommends replacing `read_logs` with `search_logs`, returning only relevant
lines. `list_country_codes` dumped all 250 countries (**5,022 chars, ~1,255 tokens**) on
every call. It is now `search_countries`, which filters by substring and region and caps
results — `search_countries(query="guinea")` costs **358 chars (~89 tokens)**.

### Return high-signal information, and let the caller choose how much

> Return "only high signal information"; prioritise "contextual relevance over flexibility."

The post suggests a `response_format` enum to control verbosity. Ours is `include`: a list of
the fields you actually want. `get_country_info("UK", include=["flag","stats","phone"])`
returns **174 chars**, not everything the record holds.

### Constrain parameters; name them unambiguously

> "Input parameters should be unambiguously named: instead of a parameter named `user`, try a
> parameter named `user_id`."

Every closed set is an enum (`TextStyle`, `CountryField`, `HumanizeStyle`, `SystemEnum`), so
invalid values are impossible rather than merely discouraged. Every parameter carries an
`Annotated[..., Field(description=...)]` so constraints live in the published schema.
`humanize_bytes`'s `prefix` — which actually controlled `23 MB` vs `23 megabytes` — is now
`spell_out`.

### Write errors that tell the agent what to do next

> "Prompt-engineer your error responses to clearly communicate specific and actionable
> improvements."

| Situation | Message |
| --- | --- |
| Unresolvable country | `No country matches 'Germny'. Closest matches: Germany (DE), Guernsey (GG). Pass one of those, or use search_countries to browse.` |
| Subdivisions unavailable | `No subdivision data for Brazil. Available only for: AE, AU, CA, CH, CN, ES, IN, JP, KR, SG, US.` |
| Truncated search | `Showing 25 of 63. Narrow `query` or raise `limit` to see more.` |
| Unknown region | Lists all 30 valid region names |

### Watch the two context sinks

> Tool definitions and intermediate results both consume context; their case study goes from
> 150,000 tokens to 2,000.
> — [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp), Anthropic

Definitions: 35 tools → 5. Intermediate results: `include` and `search_countries` stop bulk
data flowing through the model just to be filtered on the other side.

### Annotate every tool

> Unannotated tools are "assumed to be potentially destructive, non-idempotent, and
> open-world." Annotations are hints, not enforcement — they cannot stop prompt injection or
> constrain an untrusted server.
> — [Tool Annotations as Risk Vocabulary](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/), MCP blog

All five tools declare all four hints. See [FastMCP — Tools](https://gofastmcp.com/servers/tools)
for the `ToolAnnotations` syntax, `Annotated` + `Field` schemas, and output-schema generation
from return annotations.

### Batch what agents do repeatedly

Not from the sources — from the traces. Converting a list of column names, comparing two
countries, or formatting a column of byte counts are one-shot intentions that became N tool
calls. `transform_text`, `get_country_info` and `humanize_number` all accept a list and
return one result per input.

### Test the tools on whole tasks, not one call at a time

Anthropic's guidance is to build evaluation tasks that "require multiple tool calls" and are
grounded in real use, then read the traces for "patterns in redundant calls". Writing
[section 4](#4-before-and-after) did exactly that, and it changed the code twice: the
multi-step pipeline in §4.8 exposed that `humanize_number` was the one tool that did not
accept a list, and the dirty-data task in §4.7 exposed that fuzzy matching was being reached
far too early — `Holland` suggested Poland when a normalization pass and an alias table
resolve it outright. Neither gap was visible from testing tools individually.

---

## 3. What happened to the 35 tools

| Old tools | New home |
| --- | --- |
| `to_lower_case` … `to_train_case` (17 case tools) | `transform_text(style=…)` |
| `camel_to_lower_case`, `snake_to_lower_case`, `kebab_to_lower_case` | `transform_text(style="camel_to_words" \| "snake_to_words" \| "kebab_to_words")` |
| `slugify_text` | `transform_text(style="slug", separator=…)` |
| `to_leet`, `to_upside_down`, `to_mirror`, `phone_to_numeric` | `transform_text(style=…)` |
| `get_country_name`, `get_official_country_name` | `get_country_info(include=["names"])` |
| `get_country_flag` | `get_country_info(include=["flag"])` |
| `get_country_data` | `get_country_info(include=["stats"])` |
| `get_country_subdivisions` | `get_country_info(include=["subdivisions"])` |
| `list_country_codes` | `search_countries` |
| `humanize_bytes`, `humanize_social`, `humanize_rank` | `humanize_number(style=…)` |
| `humanize_time` | unchanged |

Nothing was dropped. Three capabilities were **added**: `upper_flat` style, `phone` and
`region` fields, and region filtering.

---

## 4. Before and after

All numbers below are measured, not estimated. 4.1 and 4.2 are single-step lookups;
[4.3 onwards](#43-multi-step-agent-tasks) are multi-tool tasks, where the difference compounds.

### 4.1 "Give me a profile of the UK — flag, population, and dialing code."

**Before — 3 calls, ~1,255 wasted tokens, one field unanswerable**

```
1. list_country_codes()                    → 5,022 chars (~1,255 tokens), all 250 countries
                                             agent scans for "United Kingdom" → GB
2. get_country_flag(code="GB")             → 🇬🇧
3. get_country_data(code="GB")             → {area, population, population_female_percent}
4. dialing code                            → NO TOOL EXPOSES THIS
```

Skipping step 1 and guessing `UK` fails: `No country found for the given Alpha-2 country code.`

**After — 1 call, 174 chars, all three fields**

```
get_country_info(country="UK", include=["flag", "stats", "phone"])
→ {"country": "United Kingdom", "alpha2": "GB", "flag": "🇬🇧",
   "intl_phone_code": "+44",
   "stats": {"area": 243610.0, "population": 67326569, "population_female_percent": 50.58}}
```

### 4.2 "What's the population of Germany?" — the silent wrong answer

**Before — 1 call, no error, wrong by 22×**

```
get_country_data(code="GE")   ← agent's reasonable guess for Germany
→ {"area": 69700.0, "population": 3708610, ...}      ← this is GEORGIA
```

Nothing raises. The agent answers "Germany has a population of 3.7 million." The same trap
exists for `CH` (Switzerland, not China).

**After — the guess never happens**

```
get_country_info(country="Germany", include=["stats"])
→ {"country": "Germany", "alpha2": "DE", "stats": {"population": 83196078, ...}}
```

Covered by a regression test (`tests/test_countries.py::test_no_silent_wrong_answers`).

### 4.3 Multi-step agent tasks

Single lookups understate the difference. Real agent work chains discovery, retrieval and
transformation — and every extra hop is another chance to pick the wrong tool, guess a wrong
code, or run out of context. The four tasks below are the kind Anthropic's guidance calls
strong evaluation tasks: they "require multiple tool calls" and are grounded in real use.

### 4.4 "Build the country picker for our European checkout page — I need each country's name, dialing code and flag."

**Before — the task cannot be completed**

```
1. list_country_codes()          → 5,012 chars (~1,253 tokens), all 250 countries
                                   no region field exists anywhere in the API, so the agent
                                   must classify 250 rows as European from memory
2. get_country_name(code=…)      ┐ 2 calls per country
   get_country_flag(code=…)      ┘ × 52 European countries = 104 calls
3. dialing code                  → NO TOOL EXPOSES IT
```

The agent burns a 1,253-token dump, does 104 calls, hand-classifies 250 countries by recall —
and still cannot deliver the deliverable, because dialing codes were never exposed.

**After — 2 calls**

```
search_countries(region="Europe")
→ 52 countries

get_country_info(country=[…52 codes…], include=["names", "phone", "flag"])
→ 7,080 chars (~1,770 tokens)
  {"country": "Albania", "alpha2": "AL", "name": "Albania",
   "official_name": "Albania", "flag": "🇦🇱", "intl_phone_code": "+355"}
  …
```

Region membership comes from the data rather than the model's memory, and the dialing code
that made the task impossible is one entry in `include`.

### 4.5 "Migrate our legacy API schema — convert these 14 snake_case field names to camelCase."

Fields: `customer_id`, `first_name`, `last_name`, `email_address`, `phone_number`,
`billing_address_line_1`, `shipping_postal_code`, `order_total_cents`, `created_at`,
`updated_at`, `is_active`, `last_login_at`, `account_type`, `referral_source`.

**Before — 14 calls, 14 wrong answers**

The model first picks `to_camel_case` out of 20 sibling tools. Then:

```
to_camel_case(text="customer_id")     → "customer_id"     ← unchanged
to_camel_case(text="first_name")      → "first_name"      ← unchanged
to_camel_case(text="last_name")       → "last_name"       ← unchanged
…
14 of 14 returned the input untouched
```

Because foss42's case functions split on whitespace only, a snake_case migration — the single
most likely reason anyone calls a case converter — was a **complete silent no-op**. The agent
gets 14 plausible-looking results and ships an unchanged schema.

**After — 1 call, 14 correct, 220 chars**

```
transform_text(text=["customer_id", "first_name", …], style="camel")
→ ["customerId", "firstName", "lastName", "emailAddress", "phoneNumber",
   "billingAddressLine1", "shippingPostalCode", "orderTotalCents", "createdAt",
   "updatedAt", "isActive", "lastLoginAt", "accountType", "referralSource"]
```

### 4.6 "We're prioritising the five largest Asian markets — give me their populations and how many administrative divisions each has."

**Before — 56 calls, 3 unavoidable failures**

```
1. list_country_codes()                → 250-row dump; no region data, so "which are
                                         Asian?" is answered from memory
2. get_country_data(code=…) × 50       → 50 calls just to rank by population
3. get_country_subdivisions(code=…) × 5
   → CN ✓  IN ✓  ID ✗  PK ✗  BD ✗      3 of 5 fail
```

Nothing advertises that subdivision data exists for only 11 countries, so the agent discovers
the gap by failing three times, at the end of a 56-call chain.

**After — 3 calls, 0 failures**

```
search_countries(region="Asia")                                    → 50 countries
get_country_info(country=[…50 codes…], include=["stats"])          → rank in one response
    China        1,412,360,000
    India        1,407,563,842
    Indonesia      273,753,191
    Pakistan       231,402,117
    Bangladesh     169,356,251
get_country_info(country=["CN", "IN"], include=["subdivisions"])   → 34 and 36 divisions
```

The agent knows to ask only for `CN` and `IN` because the `include` parameter's description
names all 11 countries with subdivision coverage. The failures never happen.

### 4.7 "Enrich this signup CSV — resolve the country column."

Sixteen values as real users actually type them: `UK`, `Holland`, `Cote d'Ivoire`,
`Ivory Coast`, `USA`, `Korea`, `South Korea`, `Czechia`, `Czech Republic`, `Burma`,
`Myanmar`, `Swaziland`, `Eswatini`, `Turkey`, `Türkiye`, `Macedonia`.

**Before — 3 right, 5 silently wrong, 8 errors**

The old tools take only ISO codes, so the agent derives one. The obvious derivation is the
first two letters:

| Input | Guess | Old server returns | |
| --- | --- | --- | --- |
| `Cote d'Ivoire` | `CO` | **Colombia** | wrong, no error |
| `South Korea` | `SO` | **Somalia** | wrong, no error |
| `Myanmar` | `MY` | **Malaysia** | wrong, no error |
| `Eswatini` | `ES` | **Spain** | wrong, no error |
| `Macedonia` | `MA` | **Morocco** | wrong, no error |
| `UK`, `Holland`, `Ivory Coast`, `Korea`, `Burma`, `Swaziland`, `Turkey`, `Türkiye` | — | error | 8 retries |
| `USA`, `Czechia`, `Czech Republic` | `US`, `CZ` | correct | |

Five rows are enriched with the wrong country and nothing signals it. A downstream report
attributes Ivorian signups to Colombia.

**After — 15 resolved, 1 flagged ambiguous, 0 silently wrong**

```
UK             → United Kingdom (GB)      Myanmar        → Myanmar (MM)
Holland        → Netherlands (NL)         Swaziland      → Eswatini (SZ)
Cote d'Ivoire  → Ivory Coast (CI)         Eswatini       → Eswatini (SZ)
Ivory Coast    → Ivory Coast (CI)         Turkey         → Turkey (TR)
USA            → United States (US)       Türkiye        → Turkey (TR)
South Korea    → South Korea (KR)         Macedonia      → North Macedonia (MK)
Czechia        → Czech Republic (CZ)      Czech Republic → Czech Republic (CZ)
Burma          → Myanmar (MM)
```

Historical names (`Swaziland`, `Burma`), colloquial ones (`Holland`, `Macedonia`),
diacritics (`Türkiye` and `Turkiye`), and both spellings of Côte d'Ivoire all resolve.

The sixteenth is genuinely ambiguous, and says so rather than choosing:

```
Korea → "'Korea' matches more than one country: North Korea (KP), South Korea (KR).
         Pass the one you mean, or use search_countries to compare them."
```

That is the property the redesign is built around: **an unrecognised or ambiguous country is
never silently converted into a specific one.** The agent gets both candidates and can ask
the user or check another column, rather than filing Korean signups under whichever the
string-distance metric happened to rank first.

Three mechanisms get from 12/16 to 15/16 (see `src/countries.py`):

1. **Normalization** — diacritics stripped, punctuation folded, the definite article
   dropped, dotted acronyms collapsed. `Türkiye`, `Turkiye`, `The Netherlands`,
   `Netherlands (the)`, `U.S.A.` and `USA` all reduce to a key that matches.
2. **A curated alias table** for names foss42 does not ship: `Holland`, `Burma`,
   `Macedonia`, `Vatican City`, `America`, `Great Britain`, and the UK's constituent
   countries. A test asserts none of these ever shadows a spelling from the real dataset.
3. **Substring matching before fuzzy matching**, which resolves `Great Britain` out of the
   full official name and — importantly — surfaces `Korea` as ambiguous instead of guessing.

Fuzzy matching is now the last resort rather than the first, which is what removes the
`Holland → Poland` and `Burma → Brazil` suggestions the earlier version produced.

### 4.8 "Summarise the storage report" — a full pipeline

"Humanize four tenants' byte counts, rank them, and slug each tenant name for the report
URLs."

**Before — 12 calls**

```
humanize_bytes(num=…) × 4     +   humanize_rank(num=…) × 4   +   slugify(text=…) × 4
```

**After — 3 calls**

```
transform_text(text=[…4 names…], style="slug")
humanize_number(value=[…4 sizes…], style="bytes", digits=1)
humanize_number(value=[1, 2, 3, 4], style="rank")

→ 1st  Initech LLC          5 GB      initech-llc
  2nd  Globex Industries    1.8 GB    globex-industries
  3rd  Umbrella Group       100 MB    umbrella-group
  4th  Acme Corp            23 MB     acme-corp
```

One call per *kind* of transformation rather than one per value. Writing this example is
what surfaced the gap: `humanize_number` originally took a single number while
`transform_text` and `get_country_info` took lists, so this pipeline needed 9 calls. Working
the scenarios end to end is what exposed the inconsistency, which is exactly the argument for
building evaluation tasks that "require multiple tool calls" rather than testing tools one at
a time.

---

## 5. Scorecard

| Metric | Before | After |
| --- | --- | --- |
| Tools | 35 | **5** (−85.7%) |
| Tool-definition payload | 11,797 chars (~2,949 tokens) | **7,742 chars (~1,935 tokens)** (−34.4%) |
| Country lookup by name | 2–4 calls, ~1,255-token dump | **1 call, 174 chars** |
| 14-field schema migration | 14 calls, **14 silently wrong** | **1 call, 14 correct** |
| European checkout picker (§4.4) | 105 calls, **then impossible** | **2 calls** |
| Top-5 Asian markets (§4.6) | 56 calls, 3 avoidable failures | **3 calls, 0 failures** |
| 16 messy country names (§4.7) | 3 right, **5 silently wrong**, 8 errors | **15 resolved, 1 flagged ambiguous, 0 wrong** |
| Dialing codes / regions / aliases | not exposed | fields and filters on existing tools |
| Wrong-country-code trap | silent wrong answer | impossible — names resolve |
| Tools declaring annotations | 0 / 35 | **5 / 5** |
| Storage-report pipeline (§4.8) | 12 calls | **3 calls** |
| Tests | 42 | 110 |

The definition-token saving (34.4%) is smaller than the tool-count saving (85.7%), and that
is deliberate: the five surviving tools have much richer descriptions than the thin ones they
replaced. That is the trade the sources recommend — description quality drives selection
accuracy, and "even small refinements to tool descriptions can yield dramatic improvements."
The larger wins are in call counts, response sizes, and the failure modes that no longer
exist.

---

## 6. Trade-offs accepted

Honest costs of this design:

- **`transform_text` is the largest single definition** (~548 tokens) because its description
  carries a 20-row style table. That table is what makes style selection a single informed
  decision, so it earns its size — but it is a real cost, not a free win.
- **`include` makes the response shape variable.** A caller cannot assume `stats` is present.
  This is the standard cost of a verbosity control; the docstring lists every field.
- **`str | list[str]` unions** are less crisp in a JSON schema than a single type. Batching
  was worth it; a strict-schema client may find the union awkward.
- **Consolidation concentrates risk.** A bug in `transform_text` breaks 25 old tools' worth
  of functionality at once. Mitigated by asserting every enum value is reachable
  (`tests/test_text.py::test_every_style_is_reachable`).
- **Normalising identifiers diverges from foss42.** `transform_text(text="user_id",
  style="camel")` returns `userId`, where raw `foss42.text.convert.camel_case` returns
  `user_id`. This is a deliberate correctness fix, documented in the tool description, but it
  means the tool is not a pure passthrough.
- **Resolution can only suggest, not decide.** `"Germny"` yields Germany *and* Guernsey; the
  tool errors with both rather than picking, and `"Korea"` errors with North and South rather
  than choosing. Deliberate — a silent wrong pick is the defect this redesign exists to
  remove — but it means an agent handling dirty data must be prepared to handle an error and
  call `search_countries`, not just read a value.
- **The alias table is a curated list, so it is incomplete by construction.** It covers the
  common cases (`Holland`, `Burma`, `Macedonia`, `Vatican City`, `America`, `Great Britain`,
  the UK's constituent countries); the long tail of colloquial and historical names is not
  exhaustive, and extending it means editing `EXTRA_ALIASES` in `src/countries.py`. A test
  asserts no alias ever shadows a spelling foss42 itself ships.
- **Mapping England/Scotland/Wales to `GB` is a judgement call.** They are not ISO countries,
  but someone typing "Scotland" into a country field means `GB`, and erroring would be less
  useful than resolving.
- **Region membership follows the UN M49 scheme**, which puts some countries where a user
  might not expect — `search_countries(region="Americas")` includes Bouvet Island. The data
  is the authority here, not intuition, which is the point; but it can surprise.

---

## 7. Checklist for adding a tool

1. **Is it a workflow, or an endpoint?** If an agent would always call your tool alongside
   another, they are one tool. If it varies only by a parameter, it is a parameter.
2. **Annotate it.** All four hints. Unannotated means "assumed destructive".
3. **Constrain the inputs.** Enum for any closed set; `Field(ge=…, le=…, max_length=…)` for
   ranges. Constraints belong in the schema, not the prose.
4. **Describe every parameter**, and give the tool a docstring with concrete examples of
   input and output. `tests/test_server.py` enforces both.
5. **Annotate the return type** so FastMCP emits an output schema and validated
   `structuredContent`.
6. **Accept a list** if agents would plausibly call it in a loop.
7. **Make errors actionable** — name the valid values, the closest matches, or the next tool
   to call. Raise `ToolError`; anything else is masked from the client.
8. **Cap and signpost large responses** — return `total`/`shown` and a note saying how to
   narrow.
9. **Re-measure.** Update the scorecard from a real run, not an estimate.

---

## Sources

- [Writing effective tools for AI agents](https://www.anthropic.com/engineering/writing-tools-for-agents) — Anthropic Engineering
- [Code execution with MCP: building more efficient AI agents](https://www.anthropic.com/engineering/code-execution-with-mcp) — Anthropic Engineering
- [Tool Annotations as Risk Vocabulary: What Hints Can and Can't Do](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/) — Model Context Protocol blog
- [FastMCP — Tools](https://gofastmcp.com/servers/tools) — FastMCP documentation
