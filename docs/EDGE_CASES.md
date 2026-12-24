# Edge Cases

The following edge cases must be evaluated for every module. Mark each as Covered or Not Applicable with justification.

## A. Code-Level Edge Cases

| ID | Edge Case | Covered? | N/A? | Justification |
|----|-----------|----------|------|---------------|
| EC-001 | Empty input files | | | |
| EC-002 | Files with only comments | | | |
| EC-003 | Missing ELSE in IF block | | | |
| EC-004 | Missing WHEN-OTHER in CASE/EVALUATE | | | |
| EC-005 | Nested IF depth > 5 | | | |
| EC-006 | Fall-through logic (no explicit break) | | | |
| EC-007 | Unreachable code after STOP RUN / RETURN | | | |
| EC-008 | Dead code (never called paragraphs) | | | |
| EC-009 | Multiple entry points in one program | | | |
| EC-010 | Recursive program calls | | | |

## B. Database Edge Cases

| ID | Edge Case | Covered? | N/A? | Justification |
|----|-----------|----------|------|---------------|
| EC-011 | Stored procedure with no parameters | | | |
| EC-012 | Dynamic SQL (EXECUTE IMMEDIATE) | | | |
| EC-013 | Autonomous transactions | | | |
| EC-014 | Cursors with no rows returned | | | |
| EC-015 | Exception handlers swallowing errors | | | |
| EC-016 | Triggers firing on other triggers | | | |
| EC-017 | Package-level global state | | | |
| EC-018 | Overloaded procedure names | | | |

## C. Data Edge Cases

| ID | Edge Case | Covered? | N/A? | Justification |
|----|-----------|----------|------|---------------|
| EC-019 | Null values in required fields | | | |
| EC-020 | Data truncation on field size mismatch | | | |
| EC-021 | Character encoding mismatches (EBCDIC vs ASCII) | | | |
| EC-022 | Signed vs unsigned numeric fields | | | |
| EC-023 | Date formats (YYMMDD vs YYYYMMDD) | | | |
| EC-024 | Duplicate records with same key | | | |
| EC-025 | Orphaned foreign key references | | | |

## D. Operational Edge Cases

| ID | Edge Case | Covered? | N/A? | Justification |
|----|-----------|----------|------|---------------|
| EC-026 | Batch job with no schedule | | | |
| EC-027 | Job dependencies (must run after X) | | | |
| EC-028 | File-based interface with variable record length | | | |
| EC-029 | Queue message with no consumer | | | |
| EC-030 | Screen with no corresponding API | | | |

## E. AI Agent Edge Cases

| ID | Edge Case | Covered? | N/A? | Justification |
|----|-----------|----------|------|---------------|
| EC-031 | Rule extracted but no modern equivalent exists | | | |
| EC-032 | Legacy intent ambiguous after business review | | | |
| EC-033 | AI tool cannot generate required language construct | | | |
| EC-034 | Parity test cannot run legacy code (no runtime) | | | |
| EC-035 | Sensitive data found in legacy source | | | |

## Sign-off

Module: ____________________  
All edge cases evaluated: ☐ Yes ☐ No  
Business Analyst: ____________________ Date: __________  
Architect: ____________________ Date: __________
