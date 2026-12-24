# Business Questionnaire

Questions to ask the business where legacy intent is unclear. Each question links to one or more extracted rules.

| ID | Topic | Question | Context | Related Rule(s) | Answer Type | Status | Answered By | Answered At |
|----|-------|----------|---------|-----------------|-------------|--------|-------------|-------------|
| Q-001 | Calculation | What is the correct rounding method for discount calculations? | WS-DISCOUNT-RATE = 0.10 hardcoded | RULE-xxxx | dropdown | open | | |
| Q-002 | Eligibility | Should orders exactly at 10000 receive the discount? | IF amount > 10000 (strict) | RULE-xxxx | yes/no | open | | |
| Q-003 | Data | Which source system populates WS-ORDER-AMOUNT? | ACCEPT statement | RULE-xxxx | text | open | | |
| Q-004 | Integration | What downstream system receives the final amount? | DISPLAY statement | RULE-xxxx | text | open | | |
| Q-005 | Error Handling | What should happen if input is non-numeric? | No validation visible | RULE-xxxx | text | open | | |

## Instructions for Business Review

1. Review each question with the relevant subject matter expert
2. Provide answers in the "Answer" column or a separate response document
3. Mark status as "answered" once resolved
4. Unanswered questions block module release per the coverage gate

## Sample Question Template (for new questions)

- **Topic:** [calculation/decision/process/data_access/constant/legacy_intent]
- **Question:** [What needs clarification]
- **Context:** [Relevant legacy code snippet]
- **Related Rule(s):** [Rule IDs affected]
- **Answer Type:** [text/yes/no/dropdown/number/date]
