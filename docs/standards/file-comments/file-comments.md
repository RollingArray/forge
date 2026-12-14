# FORGE File Comment and Header Standard

## 1. Purpose

This standard defines how file-level headers are written in FORGE source
files and documentation. A header should help an engineer quickly
understand what a file is, why it exists, and which responsibilities it
owns.

Apply this standard to FORGE-owned files that contain meaningful source
code, scripts, tests, or maintained documentation.

## 2. Author Attribution

Use the following author attribution for FORGE-owned files:

**Ranjoy Sen**

Do not use `FORGE Project` as the author.

For third-party or externally sourced code, preserve applicable original
author, copyright, and license notices. Do not replace legally required
attribution.

## 3. Standard Header Structure

Use this structure for file headers:

``` text
<Module / File Name>

Author:
-------
Ranjoy Sen

Purpose:
--------
<Short description of why this file exists.>

Responsibilities:
-----------------
- <Responsibility 1>
- <Responsibility 2>
- <Responsibility 3>
```

The file name or module name should be clear and human-readable. The
actual filename may be used when it is meaningful and sufficiently
descriptive.

### Purpose

-   Explain why the file exists.
-   Keep it concise, normally two to four lines.
-   Describe the role of the file, not its implementation details.

### Responsibilities

-   List the major responsibilities owned by the file.
-   Normally use three to six bullet points.
-   Describe actual responsibilities, not generic statements.
-   Make important architectural boundaries clear where relevant.

## 4. Language-Specific Comment Syntax

Use the appropriate comment syntax for each file type. Keep the header
at the beginning of the file, before imports or executable statements,
except for shell scripts, where it follows the shebang.

### 4.1 Python

Use a module docstring as the first statement in the file:

``` python
"""
<Module / File Name>

Author:
-------
Ranjoy Sen

Purpose:
--------
<Short description of why this module exists.>

Responsibilities:
-----------------
- <Responsibility 1>
- <Responsibility 2>
- <Responsibility 3>
"""
```

### 4.2 Shell Scripts

Keep the shebang as the first line. Place the header immediately after
it:

``` bash
#!/usr/bin/env bash
#
# <Script Name>
#
# Author:
# -------
# Ranjoy Sen
#
# Purpose:
# --------
# <Short description of why this script exists.>
#
# Responsibilities:
# -----------------
# - <Responsibility 1>
# - <Responsibility 2>
# - <Responsibility 3>
```

For scripts that require arguments or have meaningful execution modes,
document usage. Mention important side effects, such as creating or
removing deployment artifacts, starting or stopping services, or
preserving runtime data.

### 4.3 TypeScript and JavaScript

Use a block comment:

``` typescript
/**
 * <Module / File Name>
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * <Short description of why this module exists.>
 *
 * Responsibilities:
 * -----------------
 * - <Responsibility 1>
 * - <Responsibility 2>
 * - <Responsibility 3>
 */
```

### 4.4 HTML

Use an HTML comment:

``` html
<!--
<Module / File Name>

Author:
-------
Ranjoy Sen

Purpose:
--------
<Short description of why this template exists.>

Responsibilities:
-----------------
- <Responsibility 1>
- <Responsibility 2>
- <Responsibility 3>
-->
```

### 4.5 CSS

Use a CSS block comment:

``` css
/*
<Module / File Name>

Author:
-------
Ranjoy Sen

Purpose:
--------
<Short description of why this stylesheet exists.>

Responsibilities:
-----------------
- <Responsibility 1>
- <Responsibility 2>
- <Responsibility 3>
*/
```

### 4.6 Markdown

Use an HTML comment so the header does not appear in the rendered
document:

``` markdown
<!--
<Module / File Name>

Author:
-------
Ranjoy Sen

Purpose:
--------
<Short description of why this document exists.>

Responsibilities:
-----------------
- <Responsibility 1>
- <Responsibility 2>
- <Responsibility 3>
-->
```

## 5. Files That Must Not Receive Comment Headers

Do not insert comments into formats that do not support comments safely
or whose format requires strict machine-readable content.

Examples include:

-   JSON configuration and data files.
-   CSV data files.
-   Other strict data or interchange formats where comments are not part
    of the format.

Do not make a file invalid merely to add a header. If context is needed,
document it in an appropriate accompanying Markdown document.

## 6. Existing Files and Header Updates

-   If a file already has a file-level header, update that header rather
    than adding a second one.
-   Preserve meaningful existing copyright, license, and third-party
    attribution notices.
-   Keep the header before imports and executable statements, subject to
    the shell shebang rule.
-   Do not move or rewrite implementation code as part of a header-only
    change.
-   Do not add a header to generated files or vendored dependencies
    unless the relevant project standard explicitly requires it.

## 7. What Not to Include

Avoid adding information that Git, project documentation, or the code
already provides.

Do not include:

-   Created
-   Modified
-   Version
-   Last Updated
-   Reviewed By

Do not include temporary notes, personal comments, or implementation
details that belong in code documentation.

## 8. Quality Checklist

Before completing a header update, verify that:

1.  The header uses the correct comment syntax for the file type.
2.  The author is `Ranjoy Sen` for FORGE-owned files.
3.  The purpose accurately describes why the file exists.
4.  Responsibilities reflect what the file actually owns.
5.  Existing headers have been updated rather than duplicated.
6.  The header contains real line breaks, not literal escaped `\n`
    sequences.
7.  No executable code or data content was changed as part of the
    header-only update.
8.  Strict data files, including JSON, remain unchanged.

## 9. Rule

Every maintained FORGE-owned source file and script covered by this
standard must have a concise, meaningful header. Maintained
documentation should use a header when it adds useful context and does
not clutter the document.

> The header explains what the file is responsible for. The code
> explains how it does it.
