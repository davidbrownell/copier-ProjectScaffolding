# copier-ProjectScaffolding

| Status | Version |
|---|---|
| Accepted | 0.9.0 |

Setting up a new programming [Project](#term-project) to a professional standard requires knowledge of its [SCM](#term-scm), its [Forge](#term-forge), its [Language](#term-language), and the tools that support them. The [System](#term-system) creates that initial setup for a chosen [Combination](#term-combination) of the three and explains the steps that remain. Content common to many Combinations is defined once, and support for new SCMs, Forges, and Languages can be added as they emerge.

## Terminology
Each term is defined before any definition that uses it.

| Term | Definition |
|---|---|
| <a id="term-scm"></a>SCM | Software that records the history of changes to a set of files, such as git or Mercurial. |
| <a id="term-forge"></a>Forge | A service that hosts [SCM](#term-scm) repositories and supports collaboration on them, such as GitHub or GitLab. |
| <a id="term-language"></a>Language | A programming language, such as Python. |
| <a id="term-project"></a>Project | A body of files developed together, tracked by one SCM, hosted on at most one [Forge](#term-forge), and written in at most one [Language](#term-language). |
| <a id="term-community-document"></a>Community Document | A document that tells people how to use, contribute to, or get help with a [Project](#term-project): the README, development instructions, code of conduct, contribution policy, security policy, issue templates, or change proposal template. |
| <a id="term-option"></a>Option | A supported choice of SCM, Forge, or Language. "None" is an Option for Forge and Language, but not for SCM. |
| <a id="term-combination"></a>Combination | One SCM [Option](#term-option), one Forge Option, and one Language Option. |
| <a id="term-valid-combination"></a>Valid Combination | A [Combination](#term-combination) whose Options can all be used together in one Project. |
| <a id="term-scaffolding"></a>Scaffolding | The files that give a Project its initial structure, documents, and configuration. |
| <a id="term-system"></a>System | The product described by this document, which creates [Scaffolding](#term-scaffolding). |
| <a id="term-shared-content"></a>Shared Content | Scaffolding content that is defined once and used by more than one Combination. |
| <a id="term-extension-point"></a>Extension Point | A named place in [Shared Content](#term-shared-content) where content can be added without editing the Shared Content. |
| <a id="term-customization"></a>Customization | Content that the [System](#term-system) applies only for particular Options or Combinations, either as separate files or through [Extension Points](#term-extension-point). |
| <a id="term-plugin"></a>Plugin | A package of [Customizations](#term-customization), kept and distributed separately from the System, that adds one or more Options to it. |
| <a id="term-generation"></a>Generation | The act of the System creating Scaffolding for one [Valid Combination](#term-valid-combination). |
| <a id="term-generated-project"></a>Generated Project | A Project whose Scaffolding was created by [Generation](#term-generation). |
| <a id="term-update"></a>Update | The act of applying changes made to the System's Scaffolding since Generation, or since the last Update, to a [Generated Project](#term-generated-project). |
| <a id="term-development-tool"></a>Development Tool | Software used to format, lint, check the types of, test, measure the code coverage of, manage the dependencies of, generate the version of, or sign the published files of a Project. |
| <a id="term-validation"></a>Validation | The automated checking of a proposed or accepted change to a Project, performed on its Forge. |
| <a id="term-release"></a>Release | The automated publication of a version of a Project, performed on its Forge. |
| <a id="term-manual-step"></a>Manual Step | An action a person must perform after Generation to finish setting up a Generated Project. |
| <a id="term-setup-guide"></a>Setup Guide | The instructions, supplied with a Generated Project, that explain its [Manual Steps](#term-manual-step). |

## Personas
| Persona | Characteristics | Motivations |
|---|---|---|
| <a id="persona-developer"></a>Developer | Starts a new [Project](#term-project) or maintains a [Generated Project](#term-generated-project). Can program, but may not know the chosen [SCM](#term-scm), [Forge](#term-forge), [Language](#term-language), or [Development Tools](#term-development-tool). | Start from professional, current practices without researching them first. Spend time on the Project's purpose instead of its setup. Keep the Project current as the [Scaffolding](#term-scaffolding) improves. |
| <a id="persona-customization-author"></a>Customization Author | Contributes [Customizations](#term-customization) to the [System](#term-system) or distributes them as [Plugins](#term-plugin). Knows the SCM, Forge, or Language being added, but may not know the rest of the System. | Support new SCMs, Forges, and Languages as they emerge. Reuse [Shared Content](#term-shared-content) instead of duplicating it. Avoid breaking existing [Combinations](#term-combination). |
| <a id="persona-maintainer"></a>Maintainer | Accepts or rejects changes to the System and chooses its Development Tools. Is responsible for every [Valid Combination](#term-valid-combination) of the [Options](#term-option) included in the System, including ones rarely used personally. | Keep every Valid Combination working as the number of Options grows. Keep Development Tool choices current and justified. Limit the effort each new Option adds. |

## Prioritized Goals
P0 is must have, P1 is should have, and P2 is nice to have.

| Id | Priority | Goal | Success Criterion |
|---|---|---|---|
| <a id="g-001"></a>G-001 | P0 | As a [Developer](#persona-developer), I want to generate [Scaffolding](#term-scaffolding), in an initialized [SCM](#term-scm) repository, for my chosen SCM, [Forge](#term-forge), and [Language](#term-language) so that I can start a [Project](#term-project) without assembling its setup myself. | For every [Valid Combination](#term-valid-combination), [Generation](#term-generation) completes without errors and the [Generated Project](#term-generated-project) is in a repository of the chosen SCM. |
| <a id="g-002"></a>G-002 | P0 | As a Developer, I want to be prevented from choosing [Options](#term-option) that do not work together so that I do not start with an unusable Project. | Generation creates no files for any [Combination](#term-combination) that is not a Valid Combination. |
| <a id="g-003"></a>G-003 | P0 | As a Developer, I want a Generated Project with working sample code and configured [Development Tools](#term-development-tool) so that I can begin from a known good state. | For every Valid Combination that includes Python, the formatting, linting, type, and test checks pass on an unedited Generated Project. |
| <a id="g-004"></a>G-004 | P0 | As a Developer, I want [Community Documents](#term-community-document) and my chosen license so that others know how to use, contribute to, and report security issues in my Project. | Every Generated Project contains every Community Document and the chosen license, if any. None describes an Option that was not chosen. |
| <a id="g-005"></a>G-005 | P0 | As a Developer, I want a [Setup Guide](#term-setup-guide) that assumes no knowledge of my chosen Options so that I can finish the setup without outside research. | A Developer new to the chosen Options goes from starting Generation to a passing local test within 15 minutes, using only the Setup Guide. |
| <a id="g-006"></a>G-006 | P0 | As a Developer, I want [Validation](#term-validation), and [Release](#term-release) where there is a Language, configured for my Forge so that changes are checked and versions are published consistently. | After only the [Manual Steps](#term-manual-step) are completed, Validation succeeds for every Valid Combination with a Forge other than "none", including those with no Language. Release also succeeds for those with a Language. |
| <a id="g-007"></a>G-007 | P0 | As a Developer, I want to apply an [Update](#term-update) to my Generated Project so that it benefits from later Scaffolding improvements. | An Update to a git Generated Project applies the Scaffolding changes and keeps the Developer's edits that do not conflict. |
| <a id="g-008"></a>G-008 | P0 | As a Developer, I want secrets kept out of Generation so that credentials are not exposed in my Project. | Generation never requests a secret, and no Generated Project contains one. |
| <a id="g-009"></a>G-009 | P0 | As a [Customization Author](#persona-customization-author), I want to add an Option, either in the [System](#term-system) or through a [Plugin](#term-plugin), without editing existing content so that I can reuse [Shared Content](#term-shared-content) and not break other Combinations. | An SCM, a Forge, and a Language can each be added both ways without editing any Shared Content or existing [Customization](#term-customization), where the needed [Extension Points](#term-extension-point) exist. |
| <a id="g-010"></a>G-010 | P0 | As a [Maintainer](#persona-maintainer), I want every Valid Combination tested before a change to the System is accepted so that no Combination breaks unnoticed. | No change is accepted unless tests on Linux, macOS, and Windows confirm that every Valid Combination of the Options included in the System, including those with no Language, generates the expected files and content. |
| <a id="g-011"></a>G-011 | P1 | As a Customization Author, I want instructions for adding an Option so that I can contribute without learning the whole System. | The instructions cover adding an SCM, a Forge, and a Language, both in the System and through a Plugin, and list every Extension Point. |
| <a id="g-012"></a>G-012 | P1 | As a Maintainer, I want the reason for each Development Tool choice recorded so that I can tell when a choice is out of date. | Every Development Tool in the Scaffolding has a recorded rationale. |
| <a id="g-013"></a>G-013 | P1 | As a Developer, I want an accessible Setup Guide so that I can use it with assistive technology. | The Setup Guide meets [WCAG 2.2](https://www.w3.org/TR/WCAG22/) AA. |
| <a id="g-014"></a>G-014 | P2 | As a Developer, I want to run Generation on an existing repository so that Projects not created by the System can benefit from it. | Generation on an existing repository adds the Scaffolding without overwriting any existing file unless the Developer approves it. |

## Constraints
| Id | Constraint |
|---|---|
| <a id="c-001"></a>C-001 | The [System](#term-system) must use [Copier](https://copier.readthedocs.io/en/stable/) to perform [Generation](#term-generation) and [Update](#term-update). |
| <a id="c-002"></a>C-002 | [Generated Projects](#term-generated-project) that use Python must use [uv](https://docs.astral.sh/uv/) to manage dependencies, and to build and publish packages during [Validation](#term-validation) and [Release](#term-release). |
| <a id="c-003"></a>C-003 | The System must run on Linux, macOS, and Windows. |
| <a id="c-004"></a>C-004 | The System must be distributed under the MIT license. |
| <a id="c-005"></a>C-005 | Generated Projects that use Python must use [ty](https://docs.astral.sh/ty/) for static type checking. |
| <a id="c-006"></a>C-006 | Generated Projects that use Python and git must use [AutoGitSemVer](https://github.com/davidbrownell/AutoGitSemVer) to generate the package version from commits. |

## Non-Goals
| Id | Non-Goal |
|---|---|
| <a id="ng-001"></a>NG-001 | The [System](#term-system) will not make the first commit. The [Setup Guide](#term-setup-guide) covers this as a [Manual Step](#term-manual-step). |
| <a id="ng-002"></a>NG-002 | The System will not change anything on a [Forge](#term-forge), such as creating a repository, protecting branches, or storing secrets. The Setup Guide covers these as Manual Steps. |
| <a id="ng-003"></a>NG-003 | The first release will not support [Update](#term-update) for [Generated Projects](#term-generated-project) that use an [SCM](#term-scm) other than git, because [C-001](#c-001) requires Copier, which [updates only projects tracked by git](https://github.com/copier-org/copier/blob/master/copier/_main.py). |
| <a id="ng-004"></a>NG-004 | The System will not support more than one [Language](#term-language) in a [Project](#term-project). |
| <a id="ng-005"></a>NG-005 | The System will not provide its own conflict resolution during an Update. Copier and the SCM handle conflicts. |
| <a id="ng-006"></a>NG-006 | The System will not support [Plugins](#term-plugin) that do anything other than add [Options](#term-option), such as replacing the standard security policy. |
| <a id="ng-007"></a>NG-007 | The first release will not include Options other than git and Mercurial; GitHub, GitLab, and "none" for Forge; and Python and "none" for Language. Plugins may add others. |
| <a id="ng-008"></a>NG-008 | The System will not ask [Developers](#persona-developer) to choose between [Development Tools](#term-development-tool). |
| <a id="ng-009"></a>NG-009 | The System will not guarantee that [Generation](#term-generation) or Update works without a network connection. |
| <a id="ng-010"></a>NG-010 | The System's own tests will not cover Plugins that [Customization Authors](#persona-customization-author) distribute. Customization Authors are responsible for testing them. |
| <a id="ng-011"></a>NG-011 | The first release will not support self-managed GitHub, such as GitHub Enterprise Server. The GitHub Option supports only github.com. |

## Requirements
### Choosing Options
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-001"></a>R-001 | The [System](#term-system) shall ask the [Developer](#persona-developer) to choose one [SCM](#term-scm) [Option](#term-option), one [Forge](#term-forge) Option, and one [Language](#term-language) Option. | [G-001](#g-001) | [Generation](#term-generation) does not start until all three are chosen. Each accepts exactly one choice. |
| <a id="r-002"></a>R-002 | The System shall include these Options: git and Mercurial; GitHub, GitLab, and "none" for Forge; Python and "none" for Language. | [G-001](#g-001) | With no [Plugins](#term-plugin) installed, exactly these Options are offered, and SCM does not offer "none". |
| <a id="r-003"></a>R-003 | The System shall reject any [Combination](#term-combination) that is not a [Valid Combination](#term-valid-combination) before creating any file. | [G-002](#g-002) | Mercurial with GitHub or GitLab is rejected for both Language Options, the message names the conflicting Options, and the destination is unchanged. The other eight Combinations are accepted. |
| <a id="r-004"></a>R-004 | The System shall ask the Developer to choose a license for the [Generated Project](#term-generated-project), or no license. | [G-004](#g-004) | The choices are MIT, Apache-2.0, BSD-3-Clause, BSD-2-Clause, GPL-2.0-or-later, GPL-3.0-or-later, BSL-1.0 (Boost), and none. |
| <a id="r-005"></a>R-005 | The System shall reject an invalid value for any [Project](#term-project) detail it requests, such as the Project name, before creating any file. | [G-001](#g-001) | For each detail requested, an empty or malformed value is rejected, the message states the accepted format, and the destination is unchanged. |

### Generation
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-006"></a>R-006 | The [System](#term-system) shall perform [Generation](#term-generation) for every [Valid Combination](#term-valid-combination). | [G-001](#g-001) | For each of the eight [Combinations](#term-combination) accepted under [R-003](#r-003), Generation reports success and leaves no placeholder text, other than text the [Setup Guide](#term-setup-guide) tells the [Developer](#persona-developer) to replace. |
| <a id="r-007"></a>R-007 | The System shall initialize a repository of the chosen [SCM](#term-scm) when the destination is not already in a repository. | [G-001](#g-001) | After Generation, the SCM recognizes the destination as a repository with no commits. An existing repository of the chosen SCM is not initialized again. |
| <a id="r-008"></a>R-008 | The System shall stop Generation before creating any file when the destination is in a repository of an SCM other than the one chosen. | [G-002](#g-002) | The message names both SCMs, and the destination is unchanged. |
| <a id="r-009"></a>R-009 | The System shall exclude content that is specific to an [Option](#term-option) that was not chosen. | [G-001](#g-001), [G-004](#g-004) | No [Generated Project](#term-generated-project) contains files, instructions, or links specific to an unchosen Option. |
| <a id="r-010"></a>R-010 | The System shall obtain the Developer's approval before overwriting an existing file during Generation. | [G-014](#g-014) | With an existing README at the destination, declining approval leaves it unchanged, and the remaining [Scaffolding](#term-scaffolding) is still created. |
| <a id="r-032"></a>R-032 | The System shall use `\n` line endings in every file it creates or changes, whichever operating system it runs on, except in files that would not work with them. | [G-001](#g-001), [G-007](#g-007) | For every Valid Combination, Generation and [Update](#term-update) on Linux, macOS, and Windows produce no `\r\n` line endings, other than in files on a recorded list of exceptions that gives the reason for each. |

### Project Content
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-011"></a>R-011 | The [System](#term-system) shall include every [Community Document](#term-community-document) in every [Generated Project](#term-generated-project), whichever [Forge](#term-forge) [Option](#term-option) is chosen. | [G-004](#g-004) | All exist for each [Valid Combination](#term-valid-combination) and contain the relevant [Project](#term-project) details. GitHub and GitLab each recognize the issue and change proposal templates when a person opens one. |
| <a id="r-012"></a>R-012 | The System shall include the full text of the chosen license in the Generated Project. | [G-004](#g-004) | The text matches the published license. If none was chosen, there is no license file, and no document claims a license. |
| <a id="r-013"></a>R-013 | The System shall include a sample source file and a test of it in every Generated Project that has a [Language](#term-language). | [G-003](#g-003) | The test passes on an unedited Generated Project, and fails if the sample's behavior is changed. |
| <a id="r-014"></a>R-014 | The System shall configure [Development Tools](#term-development-tool) for formatting, linting, testing, code coverage, dependency management, and artifact signing in every Generated Project that has a Language, for static type checking where the Language supports it, and for version generation where the Language and SCM support it. | [G-003](#g-003), [G-006](#g-006) | On an unedited Generated Project, the formatting, linting, type, and test checks pass, and the tests report a coverage percentage. Any minimum percentage is set by the Language's [Customization](#term-customization). |
| <a id="r-033"></a>R-033 | The System shall provide development instructions, in a file named `DEVELOPMENT`, in every Generated Project. The file's extension, location, and format shall follow the standards of the chosen Forge. | [G-003](#g-003), [G-004](#g-004) | The file exists for every Valid Combination, including those with no Language. GitHub and GitLab each display it as a formatted document. With no Forge, it is `DEVELOPMENT.md` at the root. It explains how to obtain the Project and, where they apply, how to run each formatting, linting, type, test, and build check and how to publish a version. |

### Setup Guide
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-015"></a>R-015 | The [System](#term-system) shall include a [Setup Guide](#term-setup-guide), as an HTML file, in every [Generated Project](#term-generated-project) that lists, in order, every [Manual Step](#term-manual-step) for its [Valid Combination](#term-valid-combination). | [G-005](#g-005) | The file opens in a web browser without a network connection or any other file. Completing only the listed steps results in a first commit and, where there is a [Forge](#term-forge), working [Validation](#term-validation). |
| <a id="r-016"></a>R-016 | The Setup Guide shall state the purpose, the exact action, and the expected result of each Manual Step. | [G-005](#g-005) | All three are present for every step, and every term specific to an [SCM](#term-scm), Forge, or [Language](#term-language) is explained or linked to its official documentation. |
| <a id="r-017"></a>R-017 | The Setup Guide shall state where to store each secret that Validation or [Release](#term-release) needs. | [G-005](#g-005), [G-008](#g-008) | Every secret used by Validation or Release has a Manual Step naming its storage location on the Forge. |

### Validation and Release
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-018"></a>R-018 | The [System](#term-system) shall configure [Validation](#term-validation) to run on every proposed change in each [Generated Project](#term-generated-project) whose [Forge](#term-forge) is not "none". | [G-006](#g-006) | Opening a proposed change on GitHub and on GitLab starts Validation, and its result appears on the change. |
| <a id="r-019"></a>R-019 | Validation shall fail when a [Community Document](#term-community-document) contains a broken internal link or unfilled placeholder text. | [G-006](#g-006) | Adding either one causes failure, including in [Projects](#term-project) with no [Language](#term-language). An unedited Project passes after the [Manual Steps](#term-manual-step) are completed. |
| <a id="r-020"></a>R-020 | Validation shall fail when a formatting, linting, type checking, test, or package build step fails in a Project that has a Language. | [G-006](#g-006) | Introducing each fault separately causes failure. Type checking applies only where the Language supports it. |
| <a id="r-021"></a>R-021 | The System shall configure [Release](#term-release) to publish a signed package after each push to the main branch that changes the package and for which Validation succeeds, in each Generated Project that has a Language and a Forge other than "none". | [G-006](#g-006) | A push to the main branch that changes a file affecting the package publishes a new version with no further action, and its signature can be verified using the Project's documentation. A push that changes only other files, such as tests or the contribution policy, publishes nothing. If Validation fails, nothing is published. A proposed change never publishes anything. |

### Update
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-022"></a>R-022 | The [System](#term-system) shall apply [Scaffolding](#term-scaffolding) changes to a git [Generated Project](#term-generated-project) during an [Update](#term-update). | [G-007](#g-007) | After an Update, the [Project](#term-project) contains the changes, and the [Developer](#persona-developer) is not asked again for earlier answers that are still valid. |
| <a id="r-023"></a>R-023 | The System shall preserve Developer edits that do not conflict with Scaffolding changes during an Update. | [G-007](#g-007) | An edit to a part of a file that the Scaffolding did not change is still present after the Update. |
| <a id="r-024"></a>R-024 | The System shall refuse an Update of a Generated Project that does not use git. | [G-007](#g-007) | For a Mercurial Project, the message states that Update requires git, and the Project is unchanged. |

### Customizations and Plugins
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="r-025"></a>R-025 | The [System](#term-system) shall allow an [Option](#term-option) to be added to it without changes to [Shared Content](#term-shared-content) or existing [Customizations](#term-customization). | [G-009](#g-009) | A test [SCM](#term-scm), [Forge](#term-forge), and [Language](#term-language) are each added, with no edits to either. |
| <a id="r-026"></a>R-026 | The System shall offer the Options of every installed [Plugin](#term-plugin) alongside its own. | [G-009](#g-009) | A test Plugin for each of an SCM, a Forge, and a Language adds its Option, and [Generation](#term-generation) succeeds with it. Removing the Plugin removes the Option. |
| <a id="r-027"></a>R-027 | The System shall allow a Customization to add content at any [Extension Point](#term-extension-point). | [G-009](#g-009) | A Customization adds a step to the development instructions without editing that document. Content from several Customizations at one Extension Point all appears, in the same order every time. |
| <a id="r-028"></a>R-028 | The System shall allow a Customization to declare which other Options its Option can be used with. | [G-002](#g-002), [G-009](#g-009) | A [Combination](#term-combination) that a Plugin has not declared compatible is rejected as described in [R-003](#r-003). |
| <a id="r-029"></a>R-029 | The System shall refuse an [Update](#term-update) when a Plugin used to create the [Generated Project](#term-generated-project) is not installed. | [G-007](#g-007), [G-009](#g-009) | The message names the missing Plugin, and the [Project](#term-project) is unchanged. |
| <a id="r-030"></a>R-030 | The System shall provide instructions for adding an SCM, a Forge, and a Language, both in the System and through a Plugin. | [G-011](#g-011) | All six cases are covered, and every Extension Point is listed with its location and purpose. |
| <a id="r-031"></a>R-031 | The System shall provide a recorded rationale for each [Development Tool](#term-development-tool) in its [Scaffolding](#term-scaffolding). | [G-012](#g-012) | Every Development Tool has an entry giving the reason for the choice, the alternatives considered, and the date of the decision. |

### Quality
| Id | Requirement | Goals | Acceptance Criteria |
|---|---|---|---|
| <a id="nfr-001"></a>NFR-001 | The [System](#term-system) shall not request a secret during [Generation](#term-generation) or [Update](#term-update). | [G-008](#g-008) | No prompt asks for a password, token, or private key. |
| <a id="nfr-002"></a>NFR-002 | The System shall not write a secret to a [Generated Project](#term-generated-project). | [G-008](#g-008) | A secret scan of every [Valid Combination](#term-valid-combination) finds none. |
| <a id="nfr-003"></a>NFR-003 | The System shall enable a [Developer](#persona-developer) new to the chosen [Options](#term-option) to go from starting Generation to a passing local test within 15 minutes. | [G-005](#g-005) | At least four of five such Developers succeed with a Python [Project](#term-project), using only the [Setup Guide](#term-setup-guide). The time includes installing [Development Tools](#term-development-tool). |
| <a id="nfr-004"></a>NFR-004 | The Setup Guide shall meet WCAG 2.2 AA. | [G-013](#g-013) | An automated check and a manual review against WCAG 2.2 AA find no failures. |
| <a id="nfr-005"></a>NFR-005 | The System shall be tested for every Valid Combination of its included Options on Linux, macOS, and Windows before a change to it is accepted. | [G-010](#g-010) | Tests compare generated files and content with expected results. A change with any failing or missing result cannot be accepted. |

## References
- [Copier documentation](https://copier.readthedocs.io/en/stable/)
- [Copier: updating a project](https://copier.readthedocs.io/en/stable/updating/)
- [Copier source: update checks](https://github.com/copier-org/copier/blob/master/copier/_main.py) (rejects projects not tracked by git)
- [uv documentation](https://docs.astral.sh/uv/)
- [ty documentation](https://docs.astral.sh/ty/)
- [AutoGitSemVer documentation](https://github.com/davidbrownell/AutoGitSemVer)
- [GitHub: community profiles for public repositories](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories) (basis for the [Community Documents](#term-community-document))
- [Open Source Initiative: top open source licenses in 2025](https://opensource.org/blog/top-open-source-licenses-in-2025) (basis for the license choices, with the Boost license added)
- [Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/WCAG22/)
