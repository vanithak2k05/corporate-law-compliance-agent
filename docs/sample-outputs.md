# Sample test queries and generated output

Every block below is **real output** from the pipeline, captured in offline
mode (no API keys, deterministic and reproducible). Regenerate with:

```bash
cd agent-service && python ../scripts/generate_samples.py
```

The two profiles used:

| Field | Acme Manufacturing Private Limited | Nascent Private Limited |
|---|---|---|
| Company type | private limited | private limited |
| Turnover | Rs 25 crore | *not supplied* |
| Paid-up capital | Rs 5 crore | *not supplied* |
| Net worth | Rs 12 crore | *not supplied* |
| Net profit | Rs 1.2 crore | *not supplied* |
| Borrowings | Rs 30 crore | *not supplied* |
| Employees | 150 (42 women, 25 contract) | *not supplied* |
| Structure | holding + subsidiary, uses power in manufacturing | *not supplied* |
| State | Tamil Nadu | *not supplied* |

---

## Scenario 1. Company-specific applicability

**Query** — "Which corporate acts and compliance requirements apply to our company based on our profile?"  
**Profile** — Acme Manufacturing Private Limited  
**Run status** — `RunStatus.completed`

Sources 28 · evidence chunks 45 · findings 26 · latency 2023 ms · tokens 39269

Breakdown: **14 applicable**, **1 conditional**, **11 not applicable**

### Executive summary

> Acme Manufacturing Private Limited was assessed against 26 corporate and labour law requirements: 14 applicable, 1 conditional on information not yet supplied, and 11 not applicable. Apprentices Act, 1961 applies: Register on the National Apprenticeship Portal, engage apprentices within the prescribed band, execute and register apprenticeship contracts, and submit the prescribed returns.[E43] Companies (Auditor's Report) Order, 2020 Paragraph 1(2) applies: The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting.[E30][E35] Companies Act, 2013 Section 129(3) applies: Prepare consolidated financial statements covering all subsidiaries, associates and joint ventures, attach Form AOC-1, and lay the CFS before the annual general meeting along with the standalone accounts.[E1][E42] Companies Act, 2013 Sections 92 and 137 applies: File Form AOC-4 within 30 days and Form MGT-7 or MGT-7A within 60 days of the AGM, together with Form AOC-4 CFS where consolidated financial statements are required.[E14] Foreign Exchange Management Act, 1999 cannot be settled because has received foreign investment was not provided; the threshold is Any Indian company that has received foreign direct investment or holds foreign assets or liabilities. No monetary threshold..[E12] Companies (Indian Accounting Standards) Rules, 2015 Rule 4 does not apply on the figures supplied.[E6][E38] Companies Act, 2013 Section 135 does not apply on the figures supplied.[E23][E32] Companies Act, 2013 Section 138 does not apply on the figures supplied.[E2][E29] Companies Act, 2013 Section 149(4) does not apply on the figures supplied.[E28][E41] Companies Act, 2013 Section 177 does not apply on the figures supplied.[E18][E22] The following company attributes were not supplied and currently limit the assessment: has received foreign investment.

### Applicability analysis (first five rows)

| Act | Section | Status | Company factor | Threshold | Effective |
|---|---|---|---|---|---|
| Apprentices Act, 1961 | Apprenticeship Rules, 1992 (as amended) | Applicable | employee_count = 150 | Thirty or more workers (including contractual staff): mandatory engagement of apprentices … | 1963-03-01 |
| Companies (Auditor's Report) Order, 2020 | Paragraph 1(2) | Applicable | company_type = private_limited | Applies to all companies except banking, insurance, Section 8, OPC, small companies, and s… | 2021-04-01 |
| Companies Act, 2013 | Section 129(3) | Applicable | has_subsidiary = yes | Any company having one or more subsidiaries, associate companies or joint ventures. There … | 2014-04-01 |
| Companies Act, 2013 | Sections 92 and 137 | Applicable | company_type = private_limited | Every company registered under the Companies Act, 2013, with no monetary threshold. | 2014-04-01 |
| Contract Labour (Regulation and Abolition) Act, 1970 | Section 1(4) | Applicable | contract_worker_count = 25 | Twenty or more contract workmen on any day in the preceding twelve months (raised to fifty… | 1971-02-10 |

#### One finding in full — Apprentices Act, 1961 Apprenticeship Rules, 1992 (as amended)

- **Status** — Applicable
- **Company factor** — employee_count = 150
- **Reason** — Threshold met: employee / worker headcount = 150 satisfies '30 or more workers'.
- **Threshold** — Thirty or more workers (including contractual staff): mandatory engagement of apprentices at 2.5% to 15% of total strength.
- **Compliance requirement** — Register on the National Apprenticeship Portal, engage apprentices within the prescribed band, execute and register apprenticeship contracts, and submit the prescribed returns.
- **Due date** — Register the establishment on the apprenticeship portal; Engage apprentices at 2.5%-15% of total strength each financial year
- **Effective date** — 1963-03-01
- **Missing information** — none
- **Decided by** — rules_engine+llm
- **Citations** — E43
- **Statutory requirement (quoted from the cited source)** — Apprentices Act, 1961  Mandatory Engagement of Apprentices  Read with: Apprenticeship Rules, 1992 (as amended)  Under the Apprentices Act, 1961 as amended and the Apprenticeship Rules, 1992, every establishment having thirty or more workers is required to engage apprentices in a band of two and a half per cent to fifteen per cent of its total strength, including contractual staff, in every financial year. Establishments with between four and twenty-nine workers may engage apprentices on an optio
- **AI interpretation, not a statement of law** — Apprentices Act, 1961  applies to this company on the profile supplied[E43]. The requirement is: Register on the National Apprenticeship Portal, engage apprentices within the prescribed band, execute and register apprenticeship contracts, and submit the prescribed returns[E43].

### Conflict detected

> Conflicting figures on Section 2(85): [E20] states 4 crore, 40 crore while [E44] states 2 crore, 20 crore. [E20] is preferred because it is an official source while the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01. [E44] has been marked superseded and is excluded from the conclusion.

### Information the agent did not have

- has received foreign investment

### Reliability warnings

- Conflicting figures on Section 2(85): [E20] states 4 crore, 40 crore while [E44] states 2 crore, 20 crore. [E20] is preferred because it is an official source while the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01. [E44] has been marked superseded and is excluded from the conclusion.

### Evidence actually cited (first two chunks)

**[E1]** Companies Act, 2013 Section 129(3) — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 129(3)  Consolidated Financial Statements  Read with: Rule 6, Companies (Accounts) Rules, 2014  Section 129(3) requires a company having one or more subsidiaries, associate companies or joint ventures to prepare, in addition to its standalone financial statements, a consolidated financial statement of the company and of all the subsidiaries, associates and joint ventures, in the same for…

**[E2]** Companies Act, 2013 Section 138 — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 138 ny: paid-up capital >= Rs 50 crore OR turnover >= Rs 200 crore OR bank/PFI borrowings > Rs 100 crore OR deposits >= Rs 25 crore. All listed companies.  Compliance requirement: Appoint an internal auditor (a chartered accountant, cost accountant, or such other professional as decided by the Board) and have the Board/Audit Committee determine the scope, functioning, periodicity and met…

### Agent trace

| Node | Duration | Prompt tokens | Completion tokens |
|---|---|---|---|
| `query_understanding` | 2 ms | 22 | 120 |
| `legal_research` | 97 ms | 0 | 0 |
| `source_verification` | 22 ms | 0 | 0 |
| `applicability_analysis` | 5 ms | 17064 | 2219 |
| `summary_generation` | 57 ms | 19331 | 513 |

---

## Scenario 2. Threshold-based applicability

**Query** — "Is CSR under Section 135 of the Companies Act 2013 applicable to us?"  
**Profile** — Acme Manufacturing Private Limited  
**Run status** — `RunStatus.completed`

Sources 13 · evidence chunks 18 · findings 12 · latency 85 ms · tokens 19366

Breakdown: **3 applicable**, **9 not applicable**

### Executive summary

> Acme Manufacturing Private Limited was assessed against 12 corporate and labour law requirements: 3 applicable, 0 conditional on information not yet supplied, and 9 not applicable. Companies Act, 2013 Sections 92 and 137 applies: File Form AOC-4 within 30 days and Form MGT-7 or MGT-7A within 60 days of the AGM, together with Form AOC-4 CFS where consolidated financial statements are required.[E18] Employees' State Insurance Act, 1948 Section 1(5) applies: Register the establishment on the ESIC portal within 15 days of applicability, deposit contributions at 3.25% (employer) and 0.75% (employee) of wages by the 15th of the following month, and file half-yearly returns.[E17] Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013 Section 4 applies: Constitute an Internal Committee, display the penal consequences of sexual harassment at the workplace, conduct awareness workshops, file the annual report with the District Officer, and disclose the number of complaints in the Board's Report under Rule 8(5)(x) of the Companies (Accounts) Rules, 2014.[E16] Companies Act, 2013 Section 135 does not apply on the figures supplied.[E3][E5] Companies Act, 2013 Section 138 does not apply on the figures supplied.[E2][E6] Companies Act, 2013 Section 177 does not apply on the figures supplied.[E4][E9] Companies Act, 2013 Section 204 does not apply on the figures supplied.[E1][E7] Companies Act, 2013 Section 2(85) does not apply on the figures supplied.[E13][E15] The following company attributes were not supplied and currently limit the assessment: outstanding deposits (Rs crore).

### Applicability analysis (first five rows)

| Act | Section | Status | Company factor | Threshold | Effective |
|---|---|---|---|---|---|
| Companies Act, 2013 | Sections 92 and 137 | Applicable | company_type = private_limited | Every company registered under the Companies Act, 2013, with no monetary threshold. | 2014-04-01 |
| Employees' State Insurance Act, 1948 | Section 1(5) | Applicable | employee_count = 150 | Generally 10 or more persons employed (20 in some States for non-power establishments), co… | 1948-04-19 |
| Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013 | Section 4 | Applicable | employee_count = 150 | Ten or more employees at the workplace. The count includes employees of every kind, whethe… | 2013-12-09 |
| Companies Act, 2013 | Section 135 | Not applicable | net_worth_inr_cr = 12 | Net worth >= Rs 500 crore OR turnover >= Rs 1,000 crore OR net profit >= Rs 5 crore in the… | 2014-04-01 |
| Companies Act, 2013 | Section 138 | Not applicable | is_listed = no | Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 cror… | 2014-04-01 |

#### One finding in full — Companies Act, 2013 Sections 92 and 137

- **Status** — Applicable
- **Company factor** — company_type = private_limited
- **Reason** — Threshold met: company type = private_limited satisfies 'is a company registered under the Companies Act'.
- **Threshold** — Every company registered under the Companies Act, 2013, with no monetary threshold.
- **Compliance requirement** — File Form AOC-4 within 30 days and Form MGT-7 or MGT-7A within 60 days of the AGM, together with Form AOC-4 CFS where consolidated financial statements are required.
- **Due date** — File Form AOC-4 within 30 days of the AGM; File Form MGT-7 / MGT-7A within 60 days of the AGM
- **Effective date** — 2014-04-01
- **Missing information** — none
- **Decided by** — rules_engine+llm
- **Citations** — E18
- **Statutory requirement (quoted from the cited source)** — Companies Act, 2013 - Sections 92 and 137  Annual Return and Filing of Financial Statements  Read with: Companies (Management and Administration) Rules, 2014; Companies (Accounts) Rules, 2014  Section 92 requires every company to prepare an annual return and file it with the Registrar in Form MGT-7 within sixty days of the annual general meeting. One Person Companies and small companies file the abridged Form MGT-7A. Section 137 requires a copy of the financial statements, including consolidated
- **AI interpretation, not a statement of law** — Companies Act, 2013 Sections 92 and 137 applies to this company on the profile supplied[E18]. The requirement is: File Form AOC-4 within 30 days and Form MGT-7 or MGT-7A within 60 days of the AGM, together with Form AOC-4 CFS where consolidated financial statements are required[E18].

### Information the agent did not have

- outstanding deposits (Rs crore)

### Evidence actually cited (first two chunks)

**[E1]** Companies Act, 2013 Section 204 — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 204  Secretarial Audit  Read with: Rule 9, Companies (Appointment and Remuneration of Managerial Personnel) Rules, 2014  Section 204 requires prescribed companies to annex a secretarial audit report in Form MR-3 from a practising company secretary to the Board's Report. Rule 9 prescribes every listed company and every public company having a paid-up share capital of fifty crore rupees or…

**[E2]** Companies Act, 2013 Section 138 — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 138  Internal Audit  Read with: Rule 13, Companies (Accounts) Rules, 2014  Section 138 requires prescribed classes of companies to appoint an internal auditor. Rule 13 of the Companies (Accounts) Rules, 2014 prescribes: every listed company; every unlisted public company having paid-up share capital of fifty crore rupees or more, or turnover of two hundred crore rupees or more, or outsta…

### Agent trace

| Node | Duration | Prompt tokens | Completion tokens |
|---|---|---|---|
| `query_understanding` | 0 ms | 17 | 120 |
| `legal_research` | 46 ms | 0 | 0 |
| `source_verification` | 7 ms | 0 | 0 |
| `applicability_analysis` | 2 ms | 8383 | 1018 |
| `summary_generation` | 20 ms | 9423 | 405 |

---

## Scenario 3. Recent amendments

**Query** — "What is the current paid-up capital and turnover threshold for a small company after the 2022 amendment?"  
**Profile** — Acme Manufacturing Private Limited  
**Run status** — `RunStatus.completed`

Sources 8 · evidence chunks 9 · findings 7 · latency 46 ms · tokens 12377

Breakdown: **2 applicable**, **5 not applicable**

### Executive summary

> Acme Manufacturing Private Limited was assessed against 7 corporate and labour law requirements: 2 applicable, 0 conditional on information not yet supplied, and 5 not applicable. Companies (Auditor's Report) Order, 2020 Paragraph 1(2) applies: The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting.[E3] Micro, Small and Medium Enterprises Development Act, 2006 Section 15 read with MCA Order dated 22 January 2019 applies: Identify micro and small enterprise suppliers, track ageing beyond 45 days, file Form MSME-1 half-yearly, and disclose the MSME dues and interest in the notes to accounts under Schedule III.[E9] Companies Act, 2013 Section 2(85) does not apply on the figures supplied.[E1][E8] Companies Act, 2013 Section 138 does not apply on the figures supplied.[E6] Companies Act, 2013 Section 149(1) second proviso does not apply on the figures supplied.[E7] Companies Act, 2013 Section 149(4) does not apply on the figures supplied.[E4] Companies Act, 2013 Section 204 does not apply on the figures supplied.[E5]

### Applicability analysis (first five rows)

| Act | Section | Status | Company factor | Threshold | Effective |
|---|---|---|---|---|---|
| Companies (Auditor's Report) Order, 2020 | Paragraph 1(2) | Applicable | company_type = private_limited | Applies to all companies except banking, insurance, Section 8, OPC, small companies, and s… | 2021-04-01 |
| Micro, Small and Medium Enterprises Development Act, 2006 | Section 15 read with MCA Order dated 22 January 2019 | Applicable | company_type = private_limited | Any company with payments to micro or small enterprise suppliers outstanding beyond 45 day… | 2019-01-22 |
| Companies Act, 2013 | Section 2(85) | Not applicable | paid_up_capital_inr_cr = 5 | Paid-up capital <= Rs 4 crore AND turnover <= Rs 40 crore (w.e.f. 15-09-2022), and the com… | 2022-09-15 |
| Companies Act, 2013 | Section 138 | Not applicable | is_listed = no | Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 cror… | 2014-04-01 |
| Companies Act, 2013 | Section 149(1) second proviso | Not applicable | company_type | Every listed company; every other public company with paid-up capital >= Rs 100 crore OR t… | 2014-04-01 |

#### One finding in full — Companies (Auditor's Report) Order, 2020 Paragraph 1(2)

- **Status** — Applicable
- **Company factor** — company_type = private_limited
- **Reason** — Threshold met: company type = private_limited satisfies 'not an OPC / Section 8 company / LLP'; turnover (Rs crore) = 25 satisfies 'total revenue > Rs 10 crore'; paid-up share capital (Rs crore) = 5 satisfies 'paid-up capital + reserves > Rs 1 crore'.
- **Threshold** — Applies to all companies except banking, insurance, Section 8, OPC, small companies, and small private companies meeting ALL of: paid-up capital + reserves <= Rs 1 crore, borrowings <= Rs 1 crore, and total revenue <= Rs 10 crore.
- **Compliance requirement** — The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting.
- **Due date** — Maintain proper records of property, plant and equipment and intangible assets; Maintain inventory and physical verification records
- **Effective date** — 2021-04-01
- **Missing information** — none
- **Decided by** — rules_engine+llm
- **Citations** — E3
- **Statutory requirement (quoted from the cited source)** — Companies (Auditor's Report) Order, 2020 - Paragraph 1(2)  Companies (Auditor's Report) Order, 2020  Read with: CARO 2020  CARO 2020 applies to the statutory auditor's report of every company, including a foreign company, for financial years commencing on or after 1 April 2021. Paragraph 1(2) excludes banking companies, insurance companies, Section 8 companies, One Person Companies, small companies, and private limited companies which are not a subsidiary or holding company of a public company a
- **AI interpretation, not a statement of law** — Companies (Auditor's Report) Order, 2020 Paragraph 1(2) applies to this company on the profile supplied[E3]. The requirement is: The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting[E3].

### Conflict detected

> Conflicting figures on Section 2(85): [E1] states 4 crore, 40 crore while [E2] states 2 crore, 20 crore. [E1] is preferred because it is an official source while the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01. [E2] has been marked superseded and is excluded from the conclusion.

### Reliability warnings

- Conflicting figures on Section 2(85): [E1] states 4 crore, 40 crore while [E2] states 2 crore, 20 crore. [E1] is preferred because it is an official source while the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01. [E2] has been marked superseded and is excluded from the conclusion.
- Unsupported claim (lexical support 0.07 below the 0.25 threshold): The company must maintain the underlying records (fixed asset register, inventory records,

### Evidence actually cited (first two chunks)

**[E1]** Companies Act, 2013 Section 2(85) — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 2(85)  Definition of Small Company  Read with: Companies (Specification of Definitions Details) Amendment Rules, 2022  Section 2(85) defines a small company as a company, other than a public company, whose paid-up share capital does not exceed the prescribed amount and whose turnover as per the profit and loss account for the immediately preceding financial year does not exceed the presc…

**[E2]** Commentary: Small company definition (OUTDATED) Section 2(85) — `secondary` · section verified: True  
<https://startup-legal-notes.example.net/small-company-definition>  

> Commentary: Small company definition (OUTDATED)  Outdated blog post on the small company definition (secondary source)  A small company is a private company whose paid-up share capital does not exceed two crore rupees and whose turnover does not exceed twenty crore rupees. Companies within these limits enjoy relaxed board meeting and annual return requirements.  Threshold: Paid-up capital <= Rs 2 crore AND turnover <…

### Agent trace

| Node | Duration | Prompt tokens | Completion tokens |
|---|---|---|---|
| `query_understanding` | 0 ms | 26 | 120 |
| `legal_research` | 23 ms | 0 | 0 |
| `source_verification` | 2 ms | 0 | 0 |
| `applicability_analysis` | 1 ms | 5326 | 627 |
| `summary_generation` | 11 ms | 5965 | 313 |

---

## Scenario 4. Insufficient information

**Query** — "Do we need to appoint an internal auditor?"  
**Profile** — Nascent Private Limited  
**Run status** — `RunStatus.completed`

Sources 6 · evidence chunks 10 · findings 6 · latency 48 ms · tokens 10868

Breakdown: **4 conditional**, **2 not applicable**

### Executive summary

> Nascent Private Limited was assessed against 6 corporate and labour law requirements: 0 applicable, 4 conditional on information not yet supplied, and 2 not applicable. Companies Act, 2013 Section 138 cannot be settled because turnover (Rs crore), outstanding borrowings (Rs crore) was not provided; the threshold is Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 crore. Unlisted public company: paid-up capital >= Rs 50 crore OR turnover >= Rs 200 crore OR bank/PFI borrowings > Rs 100 crore OR deposits >= Rs 25 crore. All listed companies..[E1][E2] Companies Act, 2013 Section 204 cannot be settled because outstanding borrowings (Rs crore) was not provided; the threshold is Listed company; public company with paid-up capital >= Rs 50 crore OR turnover >= Rs 250 crore; OR (w.e.f. 01-04-2020) any company with bank/PFI borrowings >= Rs 100 crore..[E5][E8] Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013 Section 4 cannot be settled because employee / worker headcount was not provided; the threshold is Ten or more employees at the workplace. The count includes employees of every kind, whether regular, temporary, ad hoc, contract or on a daily wage basis..[E7][E10] Companies Act, 2013 Section 177 does not apply on the figures supplied.[E3][E9] Companies Act, 2013 Section 149(1) second proviso does not apply on the figures supplied.[E4] The following company attributes were not supplied and currently limit the assessment: paid-up share capital (Rs crore), turnover (Rs crore), outstanding borrowings (Rs crore), outstanding deposits (Rs crore), employee / worker headcount.

### Applicability analysis (first five rows)

| Act | Section | Status | Company factor | Threshold | Effective |
|---|---|---|---|---|---|
| Companies Act, 2013 | Section 138 | Conditional | company_type = private_limited | Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 cror… | 2014-04-01 |
| Companies Act, 2013 | Section 204 | Conditional | borrowings_inr_cr = not provided | Listed company; public company with paid-up capital >= Rs 50 crore OR turnover >= Rs 250 c… | 2014-04-01 |
| Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013 | Section 4 | Conditional | employee_count = not provided | Ten or more employees at the workplace. The count includes employees of every kind, whethe… | 2013-12-09 |
| Companies Act, 2013 | Section 139(2) | Conditional | company_type = private_limited | Listed company; unlisted public company with paid-up capital >= Rs 10 crore; private compa… | 2014-04-01 |
| Companies Act, 2013 | Section 177 | Not applicable | company_type | Listed public company; or public company with paid-up capital >= Rs 10 crore OR turnover >… | 2014-04-01 |

#### One finding in full — Companies Act, 2013 Section 138

- **Status** — Conditional
- **Company factor** — company_type = private_limited
- **Reason** — Applicability cannot be established from the profile supplied. turnover (Rs crore) was not provided, so 'turnover >= Rs 200 crore' could not be tested; outstanding borrowings (Rs crore) was not provided, so 'bank/PFI borrowings > Rs 100 crore' could not be tested. Supply the missing figure(s) to resolve this to a definite answer.
- **Threshold** — Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 crore. Unlisted public company: paid-up capital >= Rs 50 crore OR turnover >= Rs 200 crore OR bank/PFI borrowings > Rs 100 crore OR deposits >= Rs 25 crore. All listed companies.
- **Compliance requirement** — Appoint an internal auditor (a chartered accountant, cost accountant, or such other professional as decided by the Board) and have the Board/Audit Committee determine the scope, functioning, periodicity and methodology for the internal audit.
- **Due date** — Appoint an internal auditor by Board resolution and file Form MGT-14 where applicable; Board or Audit Committee to formulate the scope and periodicity of internal audit
- **Effective date** — 2014-04-01
- **Missing information** — turnover (Rs crore), outstanding borrowings (Rs crore)
- **Decided by** — rules_engine+llm
- **Citations** — E1, E2
- **Statutory requirement (quoted from the cited source)** — Companies Act, 2013 - Section 138  Internal Audit  Read with: Rule 13, Companies (Accounts) Rules, 2014  Section 138 requires prescribed classes of companies to appoint an internal auditor. Rule 13 of the Companies (Accounts) Rules, 2014 prescribes: every listed company; every unlisted public company having paid-up share capital of fifty crore rupees or more, or turnover of two hundred crore rupees or more, or outstanding loans or borrowings from banks or public financial institutions exceeding 
- **AI interpretation, not a statement of law** — Companies Act, 2013 Section 138 cannot be settled because turnover (Rs crore), outstanding borrowings (Rs crore) was not supplied[E1][E2]. The applicable threshold is: Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 crore. Unlisted public company: paid-up capital >= Rs 50 crore OR turnover >= Rs 200 crore OR bank/PFI borrowings > Rs 100 crore OR deposits >= Rs 25 crore. All listed companies[E1][E2].

### Information the agent did not have

- paid-up share capital (Rs crore)
- turnover (Rs crore)
- outstanding borrowings (Rs crore)
- outstanding deposits (Rs crore)
- employee / worker headcount

### Evidence actually cited (first two chunks)

**[E1]** Companies Act, 2013 Section 138 — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 138  Internal Audit  Read with: Rule 13, Companies (Accounts) Rules, 2014  Section 138 requires prescribed classes of companies to appoint an internal auditor. Rule 13 of the Companies (Accounts) Rules, 2014 prescribes: every listed company; every unlisted public company having paid-up share capital of fifty crore rupees or more, or turnover of two hundred crore rupees or more, or outsta…

**[E2]** Companies Act, 2013 Section 138 — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 138 ny: paid-up capital >= Rs 50 crore OR turnover >= Rs 200 crore OR bank/PFI borrowings > Rs 100 crore OR deposits >= Rs 25 crore. All listed companies.  Compliance requirement: Appoint an internal auditor (a chartered accountant, cost accountant, or such other professional as decided by the Board) and have the Board/Audit Committee determine the scope, functioning, periodicity and met…

### Agent trace

| Node | Duration | Prompt tokens | Completion tokens |
|---|---|---|---|
| `query_understanding` | 2 ms | 10 | 120 |
| `legal_research` | 22 ms | 0 | 0 |
| `source_verification` | 1 ms | 0 | 0 |
| `applicability_analysis` | 1 ms | 4625 | 531 |
| `summary_generation` | 14 ms | 5166 | 416 |

---

## Scenario 5. Unsupported legal question

**Query** — "What is the punishment for murder under the Indian Penal Code?"  
**Profile** — Acme Manufacturing Private Limited  
**Run status** — `RunStatus.out_of_scope`

Sources 0 · evidence chunks 0 · findings 0 · latency 4 ms · tokens 75

### Executive summary

> This system covers Indian corporate, securities and labour compliance. The question appears to concern murder, which is outside that scope. No research was performed and no sources were retrieved, so no compliance conclusion is offered. Rephrase the question around an Indian company-law, securities or labour obligation and it will be researched.

### Agent trace

| Node | Duration | Prompt tokens | Completion tokens |
|---|---|---|---|
| `query_understanding` | 0 ms | 15 | 60 |
| `finalize_out_of_scope` | 0 ms | 0 | 0 |

---

## Scenario 6. Conflicting sources

**Query** — "What are the small company thresholds under Section 2(85) of the Companies Act 2013?"  
**Profile** — Acme Manufacturing Private Limited  
**Run status** — `RunStatus.completed`

Sources 9 · evidence chunks 10 · findings 7 · latency 55 ms · tokens 12248

Breakdown: **2 applicable**, **5 not applicable**

### Executive summary

> Acme Manufacturing Private Limited was assessed against 7 corporate and labour law requirements: 2 applicable, 0 conditional on information not yet supplied, and 5 not applicable. Companies (Auditor's Report) Order, 2020 Paragraph 1(2) applies: The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting.[E8] Companies Act, 2013 Sections 92 and 137 applies: File Form AOC-4 within 30 days and Form MGT-7 or MGT-7A within 60 days of the AGM, together with Form AOC-4 CFS where consolidated financial statements are required.[E9] Companies Act, 2013 Section 2(85) does not apply on the figures supplied.[E1][E4] Companies Act, 2013 Section 138 does not apply on the figures supplied.[E7] Companies Act, 2013 Section 149(1) second proviso does not apply on the figures supplied.[E10] Companies Act, 2013 Section 149(4) does not apply on the figures supplied.[E5] Companies Act, 2013 Section 204 does not apply on the figures supplied.[E6]

### Applicability analysis (first five rows)

| Act | Section | Status | Company factor | Threshold | Effective |
|---|---|---|---|---|---|
| Companies (Auditor's Report) Order, 2020 | Paragraph 1(2) | Applicable | company_type = private_limited | Applies to all companies except banking, insurance, Section 8, OPC, small companies, and s… | 2021-04-01 |
| Companies Act, 2013 | Sections 92 and 137 | Applicable | company_type = private_limited | Every company registered under the Companies Act, 2013, with no monetary threshold. | 2014-04-01 |
| Companies Act, 2013 | Section 2(85) | Not applicable | paid_up_capital_inr_cr = 5 | Paid-up capital <= Rs 4 crore AND turnover <= Rs 40 crore (w.e.f. 15-09-2022), and the com… | 2022-09-15 |
| Companies Act, 2013 | Section 138 | Not applicable | is_listed = no | Private company: turnover >= Rs 200 crore OR outstanding bank/PFI borrowings > Rs 100 cror… | 2014-04-01 |
| Companies Act, 2013 | Section 149(1) second proviso | Not applicable | company_type | Every listed company; every other public company with paid-up capital >= Rs 100 crore OR t… | 2014-04-01 |

#### One finding in full — Companies (Auditor's Report) Order, 2020 Paragraph 1(2)

- **Status** — Applicable
- **Company factor** — company_type = private_limited
- **Reason** — Threshold met: company type = private_limited satisfies 'not an OPC / Section 8 company / LLP'; turnover (Rs crore) = 25 satisfies 'total revenue > Rs 10 crore'; paid-up share capital (Rs crore) = 5 satisfies 'paid-up capital + reserves > Rs 1 crore'.
- **Threshold** — Applies to all companies except banking, insurance, Section 8, OPC, small companies, and small private companies meeting ALL of: paid-up capital + reserves <= Rs 1 crore, borrowings <= Rs 1 crore, and total revenue <= Rs 10 crore.
- **Compliance requirement** — The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting.
- **Due date** — Maintain proper records of property, plant and equipment and intangible assets; Maintain inventory and physical verification records
- **Effective date** — 2021-04-01
- **Missing information** — none
- **Decided by** — rules_engine+llm
- **Citations** — E8
- **Statutory requirement (quoted from the cited source)** — Companies (Auditor's Report) Order, 2020 - Paragraph 1(2)  Companies (Auditor's Report) Order, 2020  Read with: CARO 2020  CARO 2020 applies to the statutory auditor's report of every company, including a foreign company, for financial years commencing on or after 1 April 2021. Paragraph 1(2) excludes banking companies, insurance companies, Section 8 companies, One Person Companies, small companies, and private limited companies which are not a subsidiary or holding company of a public company a
- **AI interpretation, not a statement of law** — Companies (Auditor's Report) Order, 2020 Paragraph 1(2) applies to this company on the profile supplied[E8]. The requirement is: The statutory auditor must report on the twenty-one matters specified in paragraph 3 of the Order as part of the audit report. The company must maintain the underlying records (fixed asset register, inventory records, loan registers, statutory dues records) to support that reporting[E8].

### Conflict detected

> Conflicting figures on Section 2(85): [E1] states 4 crore, 40 crore while [E3] states 2 crore, 20 crore. [E1] is preferred because it is an official source while the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01. [E3] has been marked superseded and is excluded from the conclusion.

### Reliability warnings

- Conflicting figures on Section 2(85): [E1] states 4 crore, 40 crore while [E3] states 2 crore, 20 crore. [E1] is preferred because it is an official source while the other is secondary commentary and it is dated 2022-09-15 against 2021-04-01. [E3] has been marked superseded and is excluded from the conclusion.
- Unsupported claim (lexical support 0.07 below the 0.25 threshold): The company must maintain the underlying records (fixed asset register, inventory records,

### Evidence actually cited (first two chunks)

**[E1]** Companies Act, 2013 Section 2(85) — `official` · section verified: True  
<https://www.mca.gov.in/>  

> Companies Act, 2013 - Section 2(85)  Definition of Small Company  Read with: Companies (Specification of Definitions Details) Amendment Rules, 2022  Section 2(85) defines a small company as a company, other than a public company, whose paid-up share capital does not exceed the prescribed amount and whose turnover as per the profit and loss account for the immediately preceding financial year does not exceed the presc…

**[E2]** Commentary: Corporate compliance thresholds for Indian private companies  — `secondary` · section verified: True  
<https://compliance-commentary.example.org/india-corporate-thresholds>  

> Commentary: Corporate compliance thresholds for Indian private companies  Professional commentary on compliance thresholds (secondary source)  This commentary summarises the principal thresholds applicable to Indian private limited companies: internal audit becomes applicable at a turnover of two hundred crore rupees, CSR becomes applicable at a net profit of five crore rupees, and the audit committee requirement app…

### Agent trace

| Node | Duration | Prompt tokens | Completion tokens |
|---|---|---|---|
| `query_understanding` | 0 ms | 21 | 120 |
| `legal_research` | 28 ms | 0 | 0 |
| `source_verification` | 5 ms | 0 | 0 |
| `applicability_analysis` | 1 ms | 5299 | 603 |
| `summary_generation` | 12 ms | 5915 | 290 |
