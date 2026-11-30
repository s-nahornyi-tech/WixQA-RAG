# Research: Experiment 2, the article title at the start of each passage

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section gives a decision, its reasons and the alternatives considered. Facts about the provider and the repository are listed at the end with their source and the day of the check. Numbers about the baseline are read from `evals/runs/20261129T223523Z-baseline/`, numbers about `wixqa-001` from `evals/indexes/wixqa-001/`; every estimate is called one. The numbers about the whole corpus were obtained as section 3 says, at no cost, before the paid build, and are written in section 10 with the workflow run as their source.

## 1. The rule `title-line-pack-v1` and where it lives

**Decision**: A second function in `src/wixqa_rag/splitting.py`, `split_with_title(contents, max_chars)`, which calls `split(contents, max_chars)` of `line-pack-v1` and returns its passages with the first unchanged and the title, `"\n"` and the passage for every later one. The title is the first line or piece that `line-pack-v1` packs into passage 0, which is the first line of passage 0: `passages[0].split("\n", 1)[0]`. A table `RULES` maps each rule name to its function: `{"line-pack-v1": split, "title-line-pack-v1": split_with_title}`. `RULE` and `MAX_CHARS` stay, as the default rule and its parameter.

**Rationale**:

- Built on `split`, the new rule cuts at exactly the places of `line-pack-v1` by construction, so `wixqa-002` has the passages of `wixqa-001` with the same keys `(article_id, passage_no)` (spec, FR-001, FR-007).
- The first line of passage 0 is the first unit of `_lines_and_pieces`, because a unit never contains a line feed and passage 0 starts with the first unit; so the title is the first non-empty stripped line, or its first piece when that line is longer than `max_chars`, as FR-001 says, with no second reading of the text.
- Spec 1 (research.md, section 12) gives a rule a new name whenever its output could change; a flag on `line-pack-v1` would give one name two outputs.

**Alternatives considered**: packing the title into `max_chars` (each later passage at most 2,000 characters with its title): the cuts would move and the number of passages would change, so two things would change at once. The words of the url as the title: set aside by the owner's answer of 2026-11-30 (spec, "Clarifications"). Repeating the title in passage 0 too: passage 0 would hold it twice and 6,221 more texts would change.

## 2. The option `--splitting RULE` of `index build`

**Decision**: `index build` and its stand-in form take `--splitting RULE`, with the choices of `splitting.RULES` and the default `line-pack-v1`. The rule is passed to `index.build` and `index.build_with_stand_ins` as the keyword `rule`; the record's `splitting` is `{"rule": rule, "max_chars": splitting.MAX_CHARS}`; the line `splitting rule:` prints the rule that was used. A name that is not a choice is a wrong argument of spec 1's [contracts/cli.md](../001-corpus-and-audit/contracts/cli.md), rule 7: a `reason:` line that names it, `index build: not carried out`, exit code 2, before the data directory, the store or a provider is touched.

**Rationale**: A wrong argument is the case that spec 1 already defines, so no new kind of refusal is needed, and nothing can be embedded before it. The comparison of settings of spec 1 (research.md, section 15) already compares the whole `splitting` object, so a build of an existing identifier with the other rule is refused as "exists with other settings" with no new code (spec, AC-002).

**Alternatives considered**: the rule in the index identifier (`wixqa-002` implies the rule): an identifier would carry a meaning that no record states. A config file for builds: more than one value does not need it.

## 3. Getting the facts about the whole corpus before money is spent (FR-008, FR-009, FR-010)

The dataset is fetched only on GitHub Actions (owner's decision of 2026-11-24); the agents' workspaces cannot reach the dataset host (`huggingface.co` refused by the proxy on 2026-11-29 UTC). So the plan cannot count the corpus in a workspace.

**Decision**: A test marked `real_data` and not `provider`, `tests/acceptance/test_s5_corpus_titles.py`, written by the testing agent. It reads the corpus of the data directory that the test of spec 1's AC-001 fetched in the scope `full`, calls no provider and spends nothing. It computes the rule by itself from `splitting.split`, which exists today, so that it can run before the code of this feature exists and serves as an independent check of it later:

| Number | Definition |
|---|---|
| Articles; passages under `line-pack-v1`; later passages | Rows of the corpus; passages of `split`; passages with `passage_no` ≥ 1 |
| Longest title | In characters and in UTF-8 bytes, with its article id |
| Longest passage under `title-line-pack-v1` | In characters and in UTF-8 bytes, with its article id and number |
| *S* | The sum, over the later passages, of the UTF-8 bytes of the title plus 1 |
| Titles equal to the url | First lines whose *slug* equals the last path segment of the article's url |
| Titles close to the url | First lines whose words share at least half with that segment |
| The other articles | Each with its id, its first line and the segment |

The *slug* of a text: lower case; `'` and `’` removed; every run of characters other than `a` to `z` and `0` to `9` replaced by one `-`; `-` removed at both ends. The *words* of a text are the parts of its slug between hyphens, as a set; "share at least half" is |*A* ∩ *B*| ÷ |*A* ∪ *B*| ≥ 0.5. On the 509 articles seen in the baseline's lists these definitions give 412 equal and 496 close (counted on 2026-11-29 UTC from `results.jsonl`).

The test **asserts** one thing: the longest passage under `title-line-pack-v1` has at most 8,192 UTF-8 bytes. It **prints** every number of the table inside `with capsys.disabled():`, the pytest means of writing past the capture, so the lines reach the log of the job, which the agents can read (the artifact of a run cannot be downloaded in their workspaces; spec 004, tasks.md, "Rules learned from spec 3").

**When it runs.** In the first run of `acceptance`, scope `full`, after the tests of this feature are on the branch and before the code of the rule exists (tasks.md, T016). In that run the test of AC-006 fails at the unknown option `--splitting`, a wrong argument, so no passage of the pinned corpus is embedded; the run is red by design. The corpus check itself calls no provider; the tests marked `provider` of specs 1 to 3 make the calls on the example data that they make in every run of the scope, as in spec 004's runs of the scope `full`. The spec agent copies the printed numbers into section 10 of this file, with the workflow run as source, and the list of the other articles goes to the owner before the paid build (FR-009). The paid build is a later run of the same scope, after the review (plan.md, "How the work is delivered").

**Why bytes are enough for FR-008.** The provider counts at most 8,192 tokens per input ("Facts checked"), and every token of a byte-level tokenizer covers at least one byte, so a text of at most 8,192 UTF-8 bytes is at most 8,192 tokens. This is the argument of spec 1, research.md, section 12, without its step from characters to bytes. No tokenizer is needed.

**If the assertion fails**, the paid build is not started: the owner is told the longest passage and its article, and the spec is amended before anything else (the rule as approved could exceed the provider's limit).

**Alternatives considered**: reading the numbers from the paid build itself: they would come after the money is spent, which FR-008 to FR-010 exclude. A step of its own in the workflow: a change of `.github/` for a count that a test can make. A tokenizer package to count tokens exactly: a new dependency and a vocabulary file for a bound that bytes already give. A file with the numbers: the workflow fails a run that leaves a file other than the records it knows ("No file added or changed by the tests").

## 4. The build of `wixqa-002` on GitHub Actions

**Decision**: The test of AC-006, `tests/acceptance/test_s5_ac_006_index_build_real.py`, marked `real_data`, `store` and `provider` like spec 1's AC-004, types `python -m wixqa_rag index build --index wixqa-002 --splitting title-line-pack-v1`. It runs in the scope `full`, which restores every recorded snapshot first. The first run after the review finds `wixqa-002` absent and builds it; that is the paid step. The workflow then does what it did for `wixqa-001`, with no change: it finds the one new `evals/indexes/<index>/build.json`, audits the index against every question of the question parts, dumps it, creates the release `index-wixqa-002` with the dump, writes `snapshot.json`, and adds the three files in one commit.

**Rationale**: This is the only way the repository builds and keeps an index of the pinned dataset, and every guarantee of it (the clean checkout, the record only for a branch other than `main`, the dump and its SHA-256, the release tag `index-<index>`, the audit right after the build) already holds. The build of `wixqa-001` took less than 3 minutes from its start to the snapshot (07:11:51 to 07:14:36 on 2026-11-26, from its two records), far below the job's limit of 60 minutes.

**Later runs of the scope `full`.** The index is then restored from its snapshot and found complete; the command prints `index: wixqa-002 (already complete)` and embeds nothing (spec 1, research.md, section 15). The lines `splitting rule:`, `articles without passages:` and `cost_usd:` are then not printed, so the test checks them in `evals/indexes/wixqa-002/build.json` instead. This is how the plan reads "made once, not repeated by a test suite" in AC-006: embedded once, and checked again at no cost (plan.md, "Points the spec leaves open", 1).

**Alternatives considered**: a label `build:<index>` for a one-time build: a change of the workflow for one build, with a second place to keep its guarantees. Building in the job of the experiment run: the run job does not record an index, and the run would use an index that no review saw.

## 5. The experiment run on GitHub Actions

**Decision**: The workflow of spec 004, unchanged: the file `specs/005-exp-title-in-passage/runs.json` lists one run, `{"name": "exp-title", "config": "exp-title", "baseline": true}`, and the label `run:exp-title` makes it with `--baseline` and the run that `PROJECT.md` names. The job restores every index that has a snapshot record in the checkout, so `wixqa-002` is in the store once its records are on the branch (FR-012, FR-013).

**Rationale**: Spec 004 built the general job for exactly this (its research.md, section 5). The job's restore step already reads every `evals/indexes/<index>/snapshot.json` ("Facts checked"), so "the index that the config names" is restored with no change.

**Alternatives considered**: restoring only the index that the config names: faster by one dump of about 84 MB, but a change of the workflow for no requirement.

## 6. The bound of a question and the largest request

**Decision**: No change in `bounds.py`; the bound already uses the longest passage of the index from the store (`store.longest_passage_bytes`).

With *L* the bytes of the longest title, the longest passage of `wixqa-002` has at most *L* + 1 bytes more than that of `wixqa-001`. From spec 004's research.md, section 3 (the same formula, in 10⁻⁸ US dollar, three generation bounds of five passages each at 0.10 per million):

| | `wixqa-001` (recorded) | `wixqa-002` (at most) |
|---|---|---|
| Input limit of a generation request, tokens counted as bytes | 12,581 | 12,581 + 5 × (*L* + 1) |
| Bound of a question, US dollars | 0.00527526 | 0.00527526 + 0.0000015 × (*L* + 1) |

For *L* = 120, the longest of the 509 titles seen: 13,186 and 0.00545676. The value for the corpus's own *L* is written in section 10 after the run of section 3, and the command prints the exact bound before the first question (AC-007). The provider lists 922,000 input tokens at most for `gpt-6-luna`; 13,186 is far below it, and so is any *L* up to 2,000.

## 7. The estimate of the cost

This section is an estimate, not a measurement.

**The build.** `wixqa-001` embedded 2,946,269 tokens for 0.05892538 US dollar. `wixqa-002` embeds the same texts plus a title and a line feed before each of its 5,435 later passages (11,656 passages less 6,221 opening ones; `articles_without_passages` is empty). With *T* tokens per title and line feed, 8 to 20, about 13 from the 49 characters of the average title seen:

| | *T* = 8 | *T* = 13 | *T* = 20 |
|---|---|---|---|
| Added tokens, 5,435 × *T* | 43,480 | 70,655 | 108,700 |
| Tokens of the build | 2,989,749 | 3,016,924 | 3,054,969 |
| Cost at 0.02 per million | 0.05979498 | 0.06033848 | 0.06109938 |

After the run of section 3, *S* (the added bytes) gives a tighter figure: the added tokens are at most about *S*, and English text runs at about four bytes a token, so about *S* ÷ 4. Section 10 states both.

**The run.** As experiment.md, section 2: 0.03713342 (364 later passages in the lists, *T* = 8), 0.03731542 (364, *T* = 13), 0.03884222 (1,000, *T* = 20); about 0.037 to 0.039. Both paid steps: about 0.097 to 0.100 US dollar.

## 8. Tests and markers

**Decision**:

| Checks | Needs | Marker | Runs in |
|---|---|---|---|
| AC-001 to AC-003 | PostgreSQL, stand-ins | `store` | `checks`, `acceptance`, a workspace with a PostgreSQL |
| AC-004 | The checkout | none | Everywhere |
| AC-005 | Everything of the selection | none (the selection itself; no test of its own, as spec 004's AC-007) | `acceptance`, scope `example`; a workspace |
| AC-006 | The dataset, the key, the store | `real_data`, `store`, `provider` | `acceptance`, scope `full` |
| AC-007 | The key, the dataset, the snapshots | none: the command of the workflow step | `acceptance`, label `run:exp-title` |
| AC-008 to AC-010 | The records of `wixqa-002`, of the run, and `experiment.md` | `experiment` | Everywhere, once they are on the branch |
| The corpus check of section 3 | The dataset | `real_data` | `acceptance`, scope `full` |
| The pinned output of `title-line-pack-v1` (FR-003) | Nothing | none | Everywhere |

The marker `experiment` is spec 004's. By the time this feature starts, spec 004 has removed its exclusion from the selections (spec 004, T037). This feature adds `and not experiment` again in its first task and removes it in its last, as spec 004 did. While the exclusion stands, spec 004's three tests marked `experiment` are left out of `checks` too; they are run by hand once at the start (tasks.md, T003) and are back in every selection at the end.

**Rationale**: The pattern of spec 004, with its marker, and no marker per feature (spec 004, research.md, section 6).

**Alternatives considered**: a second marker for "the records of this branch are pending": a marker that every experiment would add to and remove from its own tests. Skipping a test when the records are absent: a skipped test is not a red test.

## 9. Example data

**Decision**: As the spec's table; data-model.md, "Example data", gives the texts and the vectors. The long article `tt-001` is built of whole lines of fixed text so that `line-pack-v1` cuts it into exactly two passages; its second passage starts with the line `Step 4. Confirm the transfer`. The stand-in vectors are six numbers, as in the existing table.

**Rationale**: Every example of the harness has one passage, so it cannot show a title before a later passage; a new data directory leaves the harness, and every check that uses it, unchanged.

## 10. The facts of the whole corpus (written after the run of section 3)

**Source.** The workflow run `46377672270` of `acceptance`, label `acceptance:full`, started 2026-11-30 07:57:11 UTC, on the commit `612e8c2`, which held the tests of this feature and none of its code (tasks.md, T016, and its note on the order of events). Every number below is copied from the lines that the corpus check, `tests/acceptance/test_s5_corpus_titles.py`, printed in the log of that run; the corpus file was `data/wixqa/d662dc42479c14e202eccd832f8c4b66a035c4cc/wix_kb_corpus/wix_kb_corpus.jsonl`, the pinned revision. The corpus check passed its assertion. In the same run the test of AC-006 failed at the argument parser, as planned: `reason: unrecognized arguments: --splitting title-line-pack-v1`, `index build: not carried out`, exit code 2, no line `tokens embedded:`; no passage of the pinned corpus was embedded. Article identifiers are the `id` values of the corpus. What is derived from these numbers is marked as arithmetic or as an estimate.

### 10.1 The numbers of the table of section 3

| Number | Value |
|---|---|
| Articles | 6,221 |
| Articles without passages | 0 |
| Passages under `line-pack-v1` | 11,656 |
| Later passages (`passage_no` ≥ 1) | 5,435 |
| Longest title, characters | 141 (article `4c51ffc230aff4c691dd9b2a0df42766a70a4e35071b688219e5f4780bec3b13`) |
| Longest title, UTF-8 bytes (*L*) | 141 (the same article) |
| Longest passage under `title-line-pack-v1`, characters | 2,107 (article `5fa20ca588f0ddcda3da6281dc3d1d0685187369b8bfbe609cf31c0164baa47a`, passage 1) |
| Longest passage under `title-line-pack-v1`, UTF-8 bytes | 2,186 (article `11f86e050ae1ab1abfeb8827d2da7d1a9c058545aac934dd8916af3d9dff5833`, passage 2) |
| Added bytes (*S*) | 264,210 |
| Titles equal to the url | 5,205 |
| Titles close to the url (equal ones included) | 6,093 |
| The other articles | 128 |

The counts of articles, passages and later passages are those of `wixqa-001`'s build record and of the spec, so the rule will give the 11,656 passages that SC-004 expects. The longest passage by characters and the longest by bytes are passages of two different articles. *S* ÷ 5,435 = 48.6 bytes added to a later passage on average (arithmetic).

### 10.2 FR-008: the longest passage against the provider's limit for one input

- The provider's limit: "The input must not exceed the max input tokens for the model (8192 tokens for all embedding models)" (`https://developers.openai.com/api/reference/resources/embeddings/methods/create`, checked on 2026-11-29 and again on 2026-11-30 UTC; the wording is unchanged).
- The longest passage under `title-line-pack-v1` has 2,186 UTF-8 bytes. A token of a byte-level tokenizer covers at least one byte, so it has at most 2,186 tokens: at most 27 % of the limit (section 3, "Why bytes are enough for FR-008"). The corpus check asserted at most 8,192 bytes, and the assertion passed.
- Spec 1's step from characters to tokens (at most four tokens a character) does not cover this corpus: the longest passage has 2,107 characters, more than its 2,048. The bound in bytes does cover it, so FR-008 holds without a tokenizer.
- The longest title has 141 characters, far below `max_chars` 2,000, so no title of the corpus is a piece of a longer first line (the edge case of the spec does not occur), and no later passage has more than 2,000 + 141 + 1 = 2,142 characters, which agrees with the 2,107 counted.

Nothing here stops the paid build.

### 10.3 The bound of a question and the largest request (section 6, FR-014)

With *L* = 141, the formulas of section 6 give (arithmetic, upper bounds):

| | `wixqa-001` (recorded) | `wixqa-002` (at most) |
|---|---|---|
| Input limit of a generation request, tokens counted as bytes | 12,581 | 12,581 + 5 × 142 = 13,291 |
| Bound of a question, US dollars | 0.00527526 | 0.00527526 + 0.0000015 × 142 = 0.00548826 |

They are upper bounds because the longest passage of `wixqa-002` is at most *L* + 1 bytes longer than that of `wixqa-001`; the command prints the exact bound before the first question (AC-007). 13,291 tokens are far below the 922,000 input tokens that the provider lists for `gpt-6-luna` ("Facts checked", 2026-11-29), so the largest request fits.

### 10.4 The estimate of the build from *S* (section 7, FR-010)

This is an estimate, not a measurement. The added tokens are at most about *S* (each token covers at least one byte; "about", because the tokenizer may join the line feed with the text next to it), and English text runs at about four bytes a token:

| | Added tokens | Tokens of the build | Cost at 0.02 per million, US dollars |
|---|---|---|---|
| About *S* ÷ 4 | 66,053 | 3,012,322 | 0.06024644 |
| At most about *S* | 264,210 | 3,210,479 | 0.06420958 |

So the build of `wixqa-002` is estimated at about 0.060 US dollar, and at most about 0.064. The added tokens per later passage, about 12 (*S* ÷ 4 ÷ 5,435), lie between the columns *T* = 8 and *T* = 13 of section 7, so the estimate of the run in section 7, about 0.037 to 0.039 US dollar, stands; both paid steps together remain about 0.097 to 0.100 US dollar, at most about 0.104 with the upper figure of the build. The build record of `wixqa-002` gives the measured tokens and cost (tasks.md, T036).

### 10.5 FR-009: the first lines that are neither equal nor close to their url

Of the 6,221 first lines, 5,205 are exactly the last part of their article's url written out in words, a further 888 share at least half of their words with it, and 128 do neither. All 128 were read; they are listed in 10.6 as printed.

**What the 128 look like.** Every one of them reads as the title of a help article: a short heading of 14 to 83 characters, 97 of them of the form "Product: Doing something", none ending in a full stop and none reading as a sentence of the article's body. They differ from the url because the url keeps an older or a shorter wording:

- The article was renamed and the url kept the earlier wording, often with a narrower or a different focus: `wix-studio-reverting-after-switching` for "Wix Studio: Leaving Wix Studio"; `wix-stores-deleting-a-coupon` for "Wix Stores: Activation and Deactivating Coupons"; `email-marketing-saving-colors-in-your-campaign` for "Email Marketing: Saving and Reusing Your Email Campaigns". This is most of the list.
- A product or plan was renamed: "Premium" in the url and "Site Plan", "Business Premium" or no plan name in the title (5 articles); `wix-owner-app` in the url and "Wix App" or "Wix Member Apps" in the title (4); `cms-formerly-content-manager` in the url (6); `spaces-by-wix` for "Spaces App"; `wix-partners` for "Wix Marketplace"; VAT for SST in Malaysia.
- A feature was withdrawn after the url was made: "Payze No Longer Available to Connect as a Payment Provider" (`connecting-payze-as-a-payment-provider`) and "Back to Top App is No Longer Available" (`adding-and-setting-up-the-back-to-top-app`).
- The url is short or ends in a number, so few words can match: `payment-issues`, `current-promotions`, `domain-hosting-7`, `bing-ads-voucher-9465554` and four other urls ending in a number (5 in all).

**Is any first line not a title?** None of the 128. The 888 that are close and the 5,205 that are equal were not read one by one; they match their url by the definitions of section 3.

**A defect of the data, recorded and not edited.** The first line of article `136481209a1fed4a24681907c59f92fd83b49fa5c93ea3da2ae34e7bcbbf0e7c` holds an invisible character, U+FEFF (zero width no-break space), right after "Wix Bookings: ". It is the only character outside ASCII among the 128 first lines. The rule takes the first line as written, so the title before each later passage of that article will carry the character, as its opening passage already does in `wixqa-001`. It is shown as `<U+FEFF>` in 10.6; the corpus is not changed. Whether other articles hold such characters outside their first line was not counted.

Under FR-009 these 128 articles are reported to the owner before the paid build (tasks.md, T017). The rule is not changed for them.

### 10.6 The 128 articles, as printed by the corpus check

In the order of the log. The first line is copied as printed, except that the invisible character of 10.5 is written `<U+FEFF>`.

| # | Article | First line | Last part of the url |
|---|---|---|---|
| 1 | `a338afcdc4dee2ad9d409d569e44b78ec960ff9251856cb739eca0d8cca170a1` | Connecting or Transferring a Domain Purchased Elsewhere to Your Wix Account | `connecting-a-domain-purchased-elsewhere` |
| 2 | `136481209a1fed4a24681907c59f92fd83b49fa5c93ea3da2ae34e7bcbbf0e7c` | Wix Bookings: <U+FEFF>Changing the Assigned Staff Member of Scheduled Sessions | `assigning-a-staff-member-to-a-class-in-wix-bookings` |
| 3 | `a35e79326188ef704ef92280effdb35ce6e9a80c405630b00c05b2d14d23f848` | Wix Studio: Leaving Wix Studio | `wix-studio-reverting-after-switching` |
| 4 | `7a9dc6f2de90db61310316b302b3d0676141aa81c01a81b418d930f4c0f74876` | Online Programs: Editing Your Program Settings | `online-programs-managing-your-programs` |
| 5 | `e4719fe230e58bb8353ebcada1bdef0e7fdb3e8c6f2c73acaa4b85ab98194a1b` | Wix Restaurants: Displaying Your Menus on Multiple Site Pages | `wix-restaurants-separating-a-menu-on-the-wix-menus-app-new` |
| 6 | `ded9e53d7a137fa81b37e3b70af506796025b6a51d0d0ff1a9dc4c9ca49eb425` | Wix Events: Removing Wix.com from Your Notification Email | `removing-the-reference-to-wixcom-from-your-event-notification-email` |
| 7 | `e8a5b8faf9de5e8321944b639ccd429d901fe1b2572e40718e8d1633711cf069` | CMS: Adding a Dataset Filter to Display Content from Multiple Collections | `cms-displaying-content-from-multiple-collections-using-datasets` |
| 8 | `95143081fad486a4b4dc5e51a5e6541ba9e034f0aa2332bdd12952b69f99c3d7` | Upgrading Your Wix Site | `upgrading-your-site-to-premium-3066683` |
| 9 | `51253a4790ee1b1205034afa5361ad3a9cdc8322748ac0eea85a25bfa3e3cc53` | Site Members: Changing the Design of the Default Signup and Login Forms | `site-members-changing-the-design-of-the-password-window` |
| 10 | `ffa93cfbc54f683ddd7f3e7292e5ac0dee49e762e553733938695290ddf255d0` | Wix Retail POS: Selling Store Products at Your POS | `wix-retail-pos-making-a-sale` |
| 11 | `0e3916823fd86c876c7a8085d207c4435742d74955a8a0957684a444a103e55a` | Business Phone Number: Troubleshooting Call and SMS Issues in the Wix App | `business-phone-number-troubleshooting-outgoing-calls-with-the-wix-owner-app` |
| 12 | `401dc5b32c531feef5befec4b13da9e37ad44868e4004b09c5b3141b37eed16e` | Wix Contacts: Changing a Contact's Subscription Status | `changing-the-subscription-status-of-a-contact` |
| 13 | `2e8d5b3007afd60cf58b8633fb17d400346def21e906e4aa10aaaca87f07f94e` | Site Members Request: Creating Custom Content for Individual Site Members | `site-members-request-creating-custom-private-member-pages` |
| 14 | `f271b4a521021f6c0082a3794e892b19354a35c0ebb54c65dde1df9413657eac` | Increasing Email Deliverability of Emails Sent from Your Business Email | `increasing-your-mail-deliverability` |
| 15 | `39cc721dc07a46fdb5e57ac46cac0af1f925a7863fa47464407a063724537f2a` | Claiming App Vouchers for Business Premium Plans | `redeeming-your-ecommerce-premium-apps` |
| 16 | `2c27f4a8e0a7b5fc1976bd1fa99d02c9f0118a3cf8a82c6f0a009f5032d7ba16` | Wix Price Quotes: Creating a Price Quote | `wix-price-quotes-creating-and-sending-price-quotes-to-clients` |
| 17 | `ea5c86bfeaa99d350a469211de7fb2044cd1c3977059e35312ffd1c6fb16715f` | Studio Editor: Working with DOM Order | `studio-editor-reorganizing-elements-by-dom-order` |
| 18 | `daa5a6d4028850fd336a8f7bbaafc89aab4dd29d6c8c3009354cfed7ea65ba21` | Managing Project Requests You Submitted to the Wix Marketplace | `managing-project-requests-sent-to-wix-partners` |
| 19 | `15483e35ab09648a029c5e699b12cce4504f82e7174f11eab9fe6a5859fa9bb1` | Wix Contacts: Creating and Using Contact Labels | `creating-contact-labels` |
| 20 | `4d59b89dc5315f7b38ccfe2e5bd1404a6c7ad873af0c924c9695e1d2859f7405` | Adding and Managing Room Types in Wix Hotels | `adding-rooms-to-your-hotel-1157755` |
| 21 | `361cc53f759415491d6fe706f7ccc058ac43491bfef051456e5abbb3e7285286` | Wix Bookings: Canceling and Refunding Sessions | `wix-bookings-canceling-a-session` |
| 22 | `c2c73543e96dda9e12756349fed1d70b4ac2b423902483fb112fa4aa13072aa1` | Wix Video: Managing Video Channels in the Wix App | `wix-video-adding-and-setting-up-videos-in-the-wix-owner-app` |
| 23 | `833e1ea88e1991d1d791600efd5bb76d84d1c6d0c162ca9330b682291287c1f4` | Wix Bookings: Managing Multiple Video Conferencing Links | `wix-bookings-advanced-video-conferencing-for-online-services` |
| 24 | `ee454a57b80eb0861452a30221236d6dddd57d79dc442addf1be1c4bea599918` | Wix Stores: Activation and Deactivating Coupons | `wix-stores-deleting-a-coupon` |
| 25 | `9f8663f1550b46d5337c8e98b42af9b802dccba6dd8f3d9ae37ce0cead3d25a7` | Wix Contacts: An Overview | `about-your-contact-list` |
| 26 | `7b66a73b4bc4487ec27dd2b97bbcfb4aac6f1971d0f7d781f879d7d9c25ac3c6` | Editor X: Adding a Custom Interaction | `editor-x-adding-click-and-hover-interactions-beta` |
| 27 | `79c8a92c5e7d93102abbfd050cfaba3d2c1923adebed7651aa7a8a74a14e86d4` | Understanding Your Uptime & Security Dashboard | `wix-analytics-uptime-and-security-overview` |
| 28 | `369abd4b73957a208c3b0e5ae6020e7e1f214e8aa31a3c9aec11da67e37962b4` | Wix Editor: Setting the Background of Your Elements | `wix-editor-adding-color-and-gradient-backgrounds-to-your-elements` |
| 29 | `a9e8b94376471d140c9143a90bcc7affa406c9ea2f6e00d55b24ff87fa8b9fd8` | Fit by Wix: Setting Fit by Wix as Your Default Member App | `fit-by-wix-choosing-fit-by-wix-over-spaces-as-your-go-to-app` |
| 30 | `cd920eaf35d57c515e80d48858a9572b9f702e185eb1aab86dda35a4e0e42090` | Request: Accepting Payments Using SEPA in Locations Not Yet Available | `request-accepting-payments-using-sepa-as-a-payment-method` |
| 31 | `5106b8c57b124a6b3d258919bce60cc4d6440ad81f1068040dd4ad0da55315d8` | Wix Multilingual: Setting up a Language Menu | `wix-multilingual-customizing-the-wix-multilingual-language-menu-on-your-site` |
| 32 | `660dd95833cdaa99d0fb611064a34772a5e47c4b4743c8ec201880c6195f19b6` | Connecting Tranzila as a Payment Provider for Card, Google Pay and bit Payments | `connecting-tranzila-as-a-payment-provider` |
| 33 | `16d5921db11ab10ecbf3a0b1c3a7f81f02deb5b122ffb29ec2b0f24fdeb1a43a` | ADI: Setting Up Notifications for Form Submissions | `adi-receiving-notifications-when-a-visitor-submits-your-form` |
| 34 | `c8570c5f927270fcb1c9715ffcd2d3aee3eb0d61763e747be46a5e4611dc9271` | Wix App: Receiving Push Notifications on Your Mobile Device | `wix-owner-app-managing-inbox-notifications` |
| 35 | `2b832f8ff9989b6dede601a3c6452990cb582aed046dabac16fbc38d73e65ffd` | Email Marketing: Using Personalized Content in Your Campaigns | `email-marketing-personalizing-your-campaigns-with-dynamic-values` |
| 36 | `d865f382d178585d3cc362f735231366d17085679bb0b1e448e08d653bf748bf` | Restoring Your Site to Search Engine Results After it was Removed | `site-was-removed-from-index` |
| 37 | `3c320b202ff1f99736e929fd26fcd07567debe89ee52d76ef2cca0491240133e` | Resolving Payment Issues for Wix Services | `payment-issues` |
| 38 | `3b1f8740cf430811f1b642145d1245e0a4500fe90c2b59a8059b02bc627007d4` | Wix Promotions | `current-promotions` |
| 39 | `db214ee47d4b021ce1703e27ca61f767dc566efb74bc3f18fba786f4da8328ff` | Accessibility: About Focus Indicators (Visual Indicators) | `accessibility-turning-the-blue-boxes-visual-indicators-on-and-off` |
| 40 | `80fcb5fecede003f96127d01abb7581d7064e1794c279cb679d2df6fa20085e6` | CMS: Adding and Setting Up Rich Text Fields | `cms-formatting-a-text-element-connected-to-a-rich-text-collection-field` |
| 41 | `cfa1bab45ea6679008a288aff567cf20b9d09709bad3d9dde51a2a9f126dcbb6` | Social Media Marketing: Managing and Scheduling a Social Post | `social-posts-scheduling-a-social-post` |
| 42 | `2b4f554395182c51310ec55933467dad38e6e418aae1742761d9900eedb53685` | Wix Pro Gallery: Managing Your Gallery | `wix-pro-gallery-downloading-images-from-a-gallery` |
| 43 | `f807dd7acb95684cfc4693a7c4ceb89c648b7c7d2fdd53f51d52341996dbe3db` | Site Members: Adding and Customizing the Members List Element | `about-the-members-page-that-displays-all-members` |
| 44 | `de3c90ed497e48bc7a5e7ff549c82dcf9f6ab9b7544b312761988c78f1f3858e` | Wix Contacts: Adding and Managing Custom Contact Fields | `adding-custom-fields-to-contacts` |
| 45 | `9b71e0c1c1101d626c050e2209b382430c36eb91644c25dc9016802164ea769f` | Wix Bookings: Managing Services and Categories | `about-service-categories-in-wix-bookings` |
| 46 | `49cabe70190c49ea0e518611a20c41bb3abfa1b0f7f8d200b1e6b2aa287b0916` | Email Marketing: Previewing and Testing Your Email Campaign Before Sending it | `previewing-your-email-campaign-2761925` |
| 47 | `69b0dbc52174da8fd1f92d232497d9b98002bd7dcfca70b4d746cfadae2693a5` | Defining your Site's Hierarchy for SEO | `defining-your-site-hierarchy-for-main-pages-url-and-breadcrumbs-structure` |
| 48 | `ff115625fe5c8741829e903e104613af4ce26649ed6b614b779e78f1f2b7fc21` | Wix Analytics: Managing Alerts and Emails | `using-wix-analytics-alerts` |
| 49 | `9223c9a18a2b93750d316e560ae65d88f9e6c1689135cdc49f73db6e0b4deda6` | Domain Hosting with Wix | `domain-hosting-7` |
| 50 | `d44da9f63404b7f277086f617efa87e65efc5cb8fd237e6d9470ffdcd38c9e46` | Wix Bookings: Upgrading Your Site | `wix-bookings-upgrading-wix-bookings-to-a-business-premium-plan` |
| 51 | `d20e9a17dbac717f5db2e5b4b529a742e122b463220806df3cbfd21caa305685` | Troubleshooting a Suspended Status on a .co.uk Domain | `suspended-status-on-couk-domain` |
| 52 | `15a652f0c112498c6f734f001841fe1f6a1c970e266abb6801df063b2b63a4a0` | Payze No Longer Available to Connect as a Payment Provider | `connecting-payze-as-a-payment-provider` |
| 53 | `e66c2e991c5a1b457271b904de7ec4695cece4a17623b88e656fdbb8dcdcd70c` | Wix Groups: An Overview | `wix-groups-about-groups` |
| 54 | `727b9035d7c13836474319e92eac2885d276a301be460e1c22c971c54b679a85` | Adding a Business Email to the Purchase of a Wix Site Plan | `receiving-an-email-address-with-the-purchase-of-a-wix-premium-plan` |
| 55 | `457610d72326fdbc6d19352ed529130fec5d659ece9e6d4d9c44f5ab49adf6c9` | Wix Editor: Adding and Deleting a Menu Folder | `wix-editor-creating-and-managing-a-dropdown-submenu` |
| 56 | `9d2edad663981fbed20c883a48ddf87e420a133787bb002c997919cb9fdec924` | Wix Chat: Automatically Sending Chat Messages or Responding to Chat Messages | `wix-chat-creating-automations` |
| 57 | `5341abe805a1b6567dbcd2816eb5c7b3969fb777120a45d11c859f361b30b6b0` | CMS: Connection Options and Supported Collection Fields for Each Element | `cms-formerly-content-manager-elements-and-the-collection-fields-they-can-connect-to` |
| 58 | `77748acd703075c248abc14c25e051b7156fcaa771d98904aedda8ee7dca3832` | ADI: Using Wix ADI Tools to Edit Your Site | `adi-getting-to-know-the-wix-adi-builder` |
| 59 | `b6eee3f66d1d015334246a41912944ddc89ad587389aff710fcc4a48b34ae3e7` | CMS Request: Mobile Layout Options for the Table Element | `cms-request-more-table-layouts-for-classic-mobile-editor` |
| 60 | `78a82a7c2262fd9b2db92ebbaf88cea702f8c7e1e8f2763816a462cb4fd4828c` | Wix Pro Gallery: Adjusting Your Gallery to be Right-to-Left | `wix-pro-gallery-changing-your-gallery-direction` |
| 61 | `d1a0641b06d05292c0f601de086a1ef9fe5e53cb1d1b523752c3f18bd1206e97` | Google Ads Campaign Created Directly with Google Disapproved | `campaign-disapproved-by-google` |
| 62 | `63f69cd28b215dba0fd2766f18f00735f71b8c005bec6bcfa88bbef4adf72a5c` | CMS: Adding and Setting Up Rich Content Fields | `cms-formerly-content-manager-working-with-rich-content-and-adding-it-to-a-dynamic-page` |
| 63 | `be49f9073a17e7d4ee6999818459d74c99586261280dfd8f07c16ebdfd0f3c25` | Wix Member Apps: Creating and Managing Announcements | `wix-owner-app-creating-announcements` |
| 64 | `0fe3f4b9a5fe37645ad9d54a1f9813bed501b535a5894f1aeab0d457434df597` | Back to Top App is No Longer Available | `adding-and-setting-up-the-back-to-top-app` |
| 65 | `a83e1c1a9ca49e3ec633e6771ec44450fc034872b5083697ce9ba75e2915c383` | Wix Restaurants: About Printing Online Orders (New) | `wix-restaurants-printing-an-order-in-the-new-restaurants-orders-app-overview` |
| 66 | `103123d6a4f9de857cbe5c9cbc4c294c13844408114f76f889698e4a33526ac5` | Wix Video: Adding and Setting Up Wix Video | `wix-video-displaying-videos-on-your-site` |
| 67 | `2b74df85e3398b0b4c89b71fea3a7d2a4340c1be3b95211d20044620e6fe8d3d` | Purchasing Multiple Site Plans Under One Wix Account | `number-of-sites-associated-with-a-premium-plan` |
| 68 | `b55765bb32e649f31e66ffe1fe0da0684e399b2674a63a97114195af5e8efff9` | Wix Automations: An Overview | `wix-automations-getting-started` |
| 69 | `cc95c917e1410007bd40a81a622ec464b5540b6fbbd3aa3a84c44696f7bb1e54` | Editor X: Getting Feedback on Your Site | `editor-x-about-get-feedback` |
| 70 | `4c7c8a75782cae380d49a553c977989b8e9c82e199578327199200d73b8c4fc8` | Wix Groups: Enabling and Disabling Your Weekly Digest Email | `wix-groups-deactivating-the-weekly-digest-email` |
| 71 | `f480c2d3b72b8c01089ec57f66ee442a4fedf745b8a741b6526363001bf380eb` | Spaces App: Editing Your Profile and Privacy Settings | `spaces-by-wix-editing-your-profile` |
| 72 | `5bb5c8de5e2e1a0fc2dd72bc46ec67271485c79221ef6302678058ea4f9d7d7c` | Sending a Video to Wix Customer Care | `adding-a-video-to-a-ticket` |
| 73 | `e11cda81f6519cb38f3d970b4f65caf19ca29911d9f2e32d237c93af808dc817` | Wix Stores: Sending Orders by Email to Fulfillers | `wix-stores-connecting-to-a-custom-fulfillment-service` |
| 74 | `f10fab32e272ca6f8a3d61718f9e08dd0db3576ee0ac052ebf01f4948b80c324` | Wix Bookings: Creating a Class | `setting-availability-for-classes-in-wix-bookings` |
| 75 | `423460c132eda7069b6f49cc2e6334c4ab0c55403b92bc6e30f9c83e46436229` | About Sales and Service Tax (SST) in Malaysia | `about-vat-in-malaysia` |
| 76 | `13ae20110f373b7614a4594a0b47cd190eaecba13c74138551ee24f682b43f08` | CMS: Restoring Collections with Backups | `cms-formerly-content-manager-backing-up-your-collections` |
| 77 | `152b230ab109368994e608d57cc40ffce7343037be3134f2a3840e1c61dd13ca` | Using Zapier to Automate Connections with Third-Party Apps | `wix-automations-connecting-your-automations-with-a-third-party-app-using-zapier` |
| 78 | `7ed65fd0fe3a1c89a5a915255ee156d73c251d8932a760a680553bd241e7d78d` | Choosing a Studio Plan | `wix-studio-upgrading-sites` |
| 79 | `97534def842c827007f03f8d88409da2cc9612d0f87af413f40540bbc15251fc` | Wix Analytics: Understanding the Traffic Overview | `wix-analytics-traffic-sales-and-behavior-overviews` |
| 80 | `f66199596ce0cd253e1b93be4d3e08c3842eb5dc9fcb5a4848fc8c5ca3a61e8a` | Editor X: Setting Overflow Content for Containers and Sections | `editor-x-working-with-overflow-content` |
| 81 | `aa936bc122a1b936d68825dcbb7c9019546fd9759907d90328e2f96bc63c96e1` | Reporting Email Marketing Spam | `reporting-electronic-spam` |
| 82 | `58b5a673b876353eae946c30935a92d7a65d16fc5dc2ba64f7ff421c353cbcb4` | Email Marketing: Improving Your Bounce Rate | `why-some-email-campaigns-get-bounced` |
| 83 | `dd0c587be5e29ff6cf0b9192e1ebad5dd7503c2192f1e2809576518f73aa7176` | Wix Automations: Understanding Conditions Operators | `wix-automations-best-practices-for-creating-conditions` |
| 84 | `dcc48a0a6c0cba41d056d32b145eca4ce09b0f9e5aad09c819dfbe711d052993` | Desktop POS Solutions: An Overview | `wix-dashboard-card-reader-an-overview` |
| 85 | `a4a4941ee7eeeaa5c55231d6d7988669fe16e3b2ce33fe87850345b137cc5a5d` | Wix Blog: Managing Tags | `wix-blog-adding-and-setting-up-tags` |
| 86 | `ac6a9486c8dc9b4fe67e0e844588dfc80eb9fc6b564678f7d182cba7739dee92` | Removing a Domain in Order to Close Your Wix Account | `deactivating-a-wix-account-with-a-domain` |
| 87 | `112abdd04d04defac952a2077b23baf7789ee4c0a81ef4c7d1b29e94144a8e25` | Wix Music: An Overview | `about-wix-music` |
| 88 | `e1dc3451e96611c84cc3411ce9e12478cdb46a05d41b31c20d73be4586aa9634` | Email Marketing: Saving and Reusing Your Email Campaigns | `email-marketing-saving-colors-in-your-campaign` |
| 89 | `ef92a41e102d431e408d8990bed1e57a7711c19b8efefcadd330032f674bba1d` | Wix Editor: HTML Embed Ideas and Inspiration | `wix-editor-adding-games-or-quizzes-to-your-site` |
| 90 | `c81d2c6d287492054c16f0b45602e1250e6b00be5d4ddcd254420591b607e0d3` | CMS: Displaying Collection Content in Text Elements | `cms-formerly-content-manager-connecting-text-elements-to-collection-fields` |
| 91 | `7153e3c71d2e2c52995e0fd43ef42ac2f783951d077816df4ff57c093ba6d6b9` | Wix Editor: Gallery Comparison and Glossary | `wix-editor-gallery-characteristics` |
| 92 | `7ffd2835329d2a35d8f659fe78a251e0f384a2d576ff6f4367b6e10e0789db49` | Roles & Permissions: Removing Credit Card Permissions from the Billing Manager Role | `roles-permissions-managing-credit-card-permissions-for-your-billing-manager` |
| 93 | `1b3c3f3517a93376662854e5719058acfd0791689e539bff5d30baf8992d0bb2` | Online Programs: Managing a Quiz | `online-programs-viewing-participant-answers-to-a-questionnaire-or-quiz` |
| 94 | `3b48a51b6d5d2425e7e6f5e5710d70ea1da56203d05df8477ebe4a4ebec4210e` | Pricing Plans: Managing Your Clients' Subscriptions | `pricing-plans-viewing-and-managing-plans-that-clients-purchased` |
| 95 | `5466861db08a1c78d634181e61ce972af9f54e34bb4db0f108d5177070b4ce50` | CMS: Choosing a Format for Displaying Date and Time Collection Fields | `cms-formatting-live-site-date-and-time-content-from-your-collection` |
| 96 | `f95c31d4087a3ae4f168698f23e98e4505224792502d4a017f36ca7a7d7c0e6d` | The New Automation Builder: Overview | `wix-automations-about-the-new-automations-builder` |
| 97 | `544a748b39745f4b0f871243ca2527f433867922e43c2d9a79aa2f3a1c1df327` | CMS: Using a Dynamic Item Page as Your Event Details & Registration Page | `cms-creating-a-custom-event-details-page` |
| 98 | `a10f7b3e223b93e94be3971bfc72f46e2ba98fc99c26bc51ca505a53032f2690` | Spaces App: Troubleshooting | `spaces-by-wix-troubleshooting` |
| 99 | `bfb39c351354c7f9b7575e6bf144ce5847d83d9d695a1ddb782062ff487a996c` | Wix Logo Request: Filling the Entire Logo Background with an Uploaded Image | `wix-logo-request-setting-an-uploaded-image-as-a-logos-background` |
| 100 | `5b8522f6ba684b2740335f6e1161acb1892c74ed30cf47481b7006942f11c3ca` | VAT When Paying for Wix Services in Europe | `about-vat-in-europe` |
| 101 | `38ed02f4acd537417c9a1ecf386576997224ed6a1c3bab71d9b965b0e50c036a` | Bing Ads Voucher (U.S. Only) | `bing-ads-voucher-9465554` |
| 102 | `9157ca2ba5b5c7d4437f792d6e1d17d4a36e0a12cedf22d097cc646cc90bc43a` | Wix Multilingual Request: Adding Locales | `wix-multilingual-request-add-regions-for-languages` |
| 103 | `8b8d1fbdb7e69803f8d0f190e679e82c37320b8491e4d5d7ac076e2cfc702a10` | Wix Video: Managing Your Channels | `wix-video-reordering-the-videos-in-a-channel` |
| 104 | `ab6212937cd4fcd03194086ca2521808af727d79d576f7134eeffcb26df894d1` | Music Apps: Adding and Setting Up an iTunes button | `adding-music-from-itunes` |
| 105 | `d4a3d1d5d15f7828bee4ac07c6630fe295795f111e9ec2070a61c267f15e53f2` | CMS: Adding a Preset Collection | `cms-formerly-content-manager-adding-collection-presets` |
| 106 | `c96d18fb2b8baa88a8fb550fc74ff284e93de858464c22a96bc07bb5f1ac5411` | Sending a Screenshot to Wix Customer Care | `adding-a-screenshot-to-a-ticket` |
| 107 | `f27b9da58074f973e3595b140915e4e0c8e9eb81ea1590cab6c3457b8cd9aebc` | Wix Bookings: Managing Clients with Appointments Through your Booking Calendar | `managing-participants-for-appointments-in-wix-bookings` |
| 108 | `5d9c5202352de42ced86b685c729d1adb070294e42909fedaf3892754c7a894a` | AI Tools: Using AI to Launch a New Business | `wix-business-launcher-creating-a-new-business-initiative` |
| 109 | `91eeefd48d7dcfda197a6162b7259e942579b5e6a53f50def1b09fecaad9ee1d` | Wix Automations: Troubleshooting Wix Automations | `the-new-automation-builder-troubleshooting-wix-automations` |
| 110 | `005e51caaa415bc6f4a888fa861d4f545af984a1f032275137af0d82cfbef887` | Online Programs: Adding Quizzes and Surveys Throughout Your Program | `online-programs-adding-and-managing-a-quiz` |
| 111 | `2a9b0e3ab79dd72fd455338719c35eaa28f9f49cb866541d8ec351ff9c43e9ea` | CMS: Planning Your Collection Structures | `cms-planning-your-database-model` |
| 112 | `20c8fb593d58a45464a5dd0ac9663178b4d47cb9a47c3bd5de9b8d9062af8a10` | Advanced Analytics Tools: Building a Custom Report | `creating-a-new-wix-analytics-report` |
| 113 | `4816775d0d7b01210bc6837f5c1e3428cf6ab319d267cd564a4f61df055b4500` | Viewing Your Plans and Other Subscriptions | `viewing-your-premium-plans` |
| 114 | `4e92418b3d36d676ea52e29bb721cdd4d2cc1e8108005434f50d9f621b43cea7` | Wix Pro Gallery: Choosing a Wix Pro Gallery Layout (Custom vs. Presets) | `wix-pro-gallery-changing-the-layout-settings` |
| 115 | `28384fe0fab1a6e3d39c8ac206dc45ef31bdf3d8cb0467ed965f8b22ea81092b` | Wix Music: Customizing Your Music Player | `wix-music-changing-the-design-colors-and-fonts-of-your-wix-music-player` |
| 116 | `4c062f3b2a56bd92c47114d44e57b8620fc4008afb27fe292323b8d922c1557a` | Wix Media: Creating Videos with Vimeo | `wix-video-integrating-with-vimeo` |
| 117 | `98fb26dab10e7e28e082655c6b591b52897e58637637c48e3634910523797f3d` | Wix Blog: Accessing the Blog Post Composer | `wix-blog-writing-posts-in-wix-blog` |
| 118 | `f4f54a9623d4a4ceaf627560def50e60c603ad51111a93bbb37e6ff0b505518b` | CMS: Using Input Elements to Allow Visitors to Filter Content | `cms-formerly-content-manager-setting-up-filters-for-site-visitors-using-input-elements` |
| 119 | `886b6a6820d3e2e8edc12d7d2bf6433f2ef0194d6f0ff0e1a6f3b203d56be93c` | Wix Inbox: Connecting Your Facebook Page | `wix-inbox-connecting-your-social-channels-to-inbox` |
| 120 | `b25c6efb27a0b9feae21fe8ebef3a7e76676fbe3dc0f619f1f85999f7415eb59` | About Domains With No Grace Period | `renewals-for-combr-de-fr-me-and-mx-wix-domains` |
| 121 | `44ac80104f2840a040407f38c3c6ed70d6b93277419d8a5b16d34d60ed86423b` | Wix Analytics: Downloading & Subscribing to Wix Analytics Reports | `scheduling-wix-analytics-report-emails` |
| 122 | `d848b25d706984f7046ed5289677f08364c8ea4ff87dd90dd728adf0ac5023b5` | Site Members Request: Previewing Your Site Using Different Roles and Permissions | `request-impersonating-users-in-preview` |
| 123 | `4b1b64da0222740c5aa39e66bfbabc7f2b2698cabac9611b0c51b04c5ebf983b` | Request: Using Auto Ads in the Wix Monetize with AdSense App | `request-using-auto-ads` |
| 124 | `bbac5ca36f9df31d59c41bf21482ea065d1b09f8b1c614020c542bfb6e42e15f` | Wix Restaurants: Designing Your Orders App | `wix-restaurants-designing-your-online-ordering-page` |
| 125 | `16ed9e22f98e3c32ebfa133ee4ef1ad8b5283eea9d0faa96f1ad6ba11e39578f` | Request: Using PayU Money | `request-using-payu-moneyas-a-payment-provider` |
| 126 | `5b78689255d084bd26ac4f7589600e8560fc1ed11e13b33a3982404be879a777` | Choosing a Template | `searching-for-the-perfect-template` |
| 127 | `ae571a991f78019b39a8f59b32530cc618575e124283ee951d3aa132e2cc1086` | Wix Events: Creating Tickets | `creating-tickets-for-your-event` |
| 128 | `5968b19fa7b995ef64c9412c8f4579b7480995a1f78571f104a206a6a6b072da` | Wix Payments: The Difference Between Account Types | `the-difference-between-individual-and-business-accounts-in-wix-payments` |

## Facts checked on 2026-11-29 (UTC; 2026-11-30 the owner's local date)

| Fact | Source |
|---|---|
| Embeddings: "The input must not exceed the max input tokens for the model (8192 tokens for all embedding models)"; at most 2,048 inputs and 300,000 tokens summed in one request | `https://developers.openai.com/api/reference/resources/embeddings/methods/create` (checked again on 2026-11-30 UTC, unchanged) |
| `text-embedding-3-small`: 0.02 US dollar per million tokens; no deprecation notice | `https://developers.openai.com/api/docs/models/text-embedding-3-small.md` |
| `gpt-6-luna`: maximum input tokens 922,000; 0.10 input and 0.50 output per million; no deprecation notice | `https://developers.openai.com/api/docs/models/gpt-6-luna.md` |
| `index build` has no option for the rule; the record takes `splitting.RULE` and `splitting.MAX_CHARS`; an existing index with another `splitting` object is refused as "exists with other settings" | `src/wixqa_rag/index.py` (lines 162, 192, 292); `src/wixqa_rag/cli.py` (lines 315 to 336) |
| The bound of a question reads the longest passage of the index from the store | `src/wixqa_rag/making.py`, line 368; `src/wixqa_rag/bounds.py` |
| The scope `full` and the job of a run restore every index with a `snapshot.json` in the checkout; the release tag of a snapshot must be `index-<index>`; a new index is audited, dumped and recorded by the scope `full`, one per run, only for a branch other than `main` | `.github/workflows/acceptance.yml` (lines 14 to 19, 195 to 200, 375 to 460, 704, 951); `.github/scripts/snapshot.sh` (`restore-recorded`, line 118) |
| The job of the scope `full` has a limit of 60 minutes; the build of `wixqa-001` took under 3 minutes to its snapshot | `.github/workflows/acceptance.yml`, line 104; `evals/indexes/wixqa-001/build.json` (`started_at` 07:11:51) and `snapshot.json` (`created_at` 07:14:36) |
| The general job of a run (`run:<name>`, `runs.json`), the option `--baseline` and the marker `experiment` | `specs/004-exp-more-passages/contracts/workflow.md` and `contracts/cli.md` on the branch `origin/004-exp-more-passages`, commit `cd0a6f8`; not merged yet |
| The dataset host cannot be reached from the agents' workspaces | `curl` to `huggingface.co` refused by the proxy with HTTP 403 |
| Titles: 509 opening passages seen in the baseline's lists, their first lines 16 to 120 characters, 49 on average; 412 equal to the url, 496 close | `evals/runs/20261129T223523Z-baseline/results.jsonl`, counted with the definitions of section 3 |

## Not confirmed here, and the run that confirms it

| Point | Confirmed by |
|---|---|
| The longest title and passage of the corpus; that every passage fits 8,192 tokens | Confirmed by the corpus check, workflow run `46377672270` (section 10) |
| That the first line is the title in the other 5,712 articles | Compared with the url by the corpus check, workflow run `46377672270`; the 128 that match neither way were read; the 6,093 that match were not read one by one (section 10.5) |
| The tokens and the cost of the build of `wixqa-002` | Its build record (AC-006) |
| The exact bound of a question with `wixqa-002` | The line `bound of a question:` of AC-007 |
| The cost and the latency of the run | The record of the experiment run |
| How much the vectors of the opening passages differ when embedded again | Not measured by any run of this feature |
| That spec 004 merges with the option, the workflow and the marker as planned | The merge of spec 004; tasks.md, T001 |
