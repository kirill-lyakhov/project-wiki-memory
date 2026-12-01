# Project Wiki Memory Page Templates

Use these templates when maintaining `project-memory/wiki/`. Filenames must be lowercase kebab-case. Human-readable titles may be Russian and belong in `title` and `aliases`.

## Source Note

```md
---
type: source
title: ""
aliases: []
status: active
source_path: ""
source_type: article
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - project-memory/source
---

# Title

## Summary

## Key Claims

## Related Pages

## Source Notes
```

## Entity Page

```md
---
type: entity
title: ""
aliases: []
status: active
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []
tags:
  - project-memory/entity
---

# Title

## Summary

## Facts

## Relationships

## Open Questions

## Sources
```

## Concept Page

```md
---
type: concept
title: ""
aliases: []
status: active
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []
tags:
  - project-memory/concept
---

# Title

## Definition

## Why It Matters

## Current Understanding

## Related Pages

## Sources
```

## Analysis Page

```md
---
type: analysis
title: ""
aliases: []
status: active
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []
tags:
  - project-memory/analysis
---

# Title

## Question

## Answer

## Evidence

## Implications

## Follow-Ups
```

## Accepted Decision

```md
---
type: decision
title: ""
aliases: []
status: accepted
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []
superseded_by: ""
tags:
  - project-memory/decision
---

# Decision

## Choice

## Why

## Alternatives considered

## Evidence

## Consequences
```

Use one note per accepted decision. If it is replaced, set `status: superseded` and add a quoted wikilink to the replacement in `superseded_by`. Use a stable filename; link to a PR, issue, commit, test result or approved design rather than copying the artifact.
