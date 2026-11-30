---
layout: page
title: More About Me
permalink: /about/
description: Details about my work, and some of my favourite classes at school.
---

## Work

### Google DeepMind

I work on an automated prompt optimization platform used by teams across Google. Under the hood, it
runs a sample-efficient evolutionary algorithm (which in practice still beats either manual prompt
tuning or ad-hoc iteration with a coding agent). Hundreds of users have launched tens of thousands
of optimization runs on our platform, directly leading to major launches across Search, YouTube,
Ads, and Google Photos.

My work spans three broad areas:

- _Improving our optimizer_: I work on optimizer changes and validate them on benchmarks designed to
  reflect how teams actually run their models, ensuring that improvements carry over to real use.
  The changes that have made the biggest difference include multimetric optimization, better use of
  rollout errors to guide prompt updates, and pipelining variable-length agent rollouts.
- _Building a self-serve platform_: I built fault-tolerant infrastructure that persists runs across
  restarts, a frontend for tracking progress and extracting winning prompts, and analytics libraries
  that help engineers (and their coding agents) find ways to improve their runs.
- _Getting teams to launch_: I work directly with key teams from onboarding through launch. I guide
  which components of the agent to optimize and what metrics to target. Often, a team's biggest
  problem is that they can't evaluate prompts quickly enough to try enough of them; in these cases,
  I identify and fix the bottleneck in their optimization loop. Most importantly, the obstacles we
  run into in these collaborations inform what my team builds next.

Before this, I worked on enabling programmers to deploy machine learning in large-scale production
systems ([technical details](https://arxiv.org/abs/2304.13033)).

### Cruise

Before Google, I was at [Cruise](https://www.getcruise.com/) for 2+ years, working on simulation
infrastructure. Some of the problems I worked on include:

- Designing an expressive and user-friendly system for specifying car data schema migrations,
  reducing the risk of user error by eliminating verbosity.
- Disentangling complex dependencies and establishing clear interfaces between sub-modules, allowing
  for code re-use and more effective caching of simulation output.

Outside of my core responsibilities, I also spent time on:

- _Making information accessible_: My dashboards summarizing simulation results are among the twenty
  most utilized at the firm, and cost estimates I added to data on simulation runtime have helped
  catalyze work to improve simulation efficiency.
- _Improving code quality_: Among other things, I applied our lint rules to hundreds of files that
  were previously manually excluded, and have deleted >1,000,000 lines of dead code across the
  codebase.
- _Improving developer tooling_: My custom settings for VSCode are now the default for our main
  repository used by hundreds of engineers.

### Before That ...

Before Cruise, I interned at [Palantir](https://www.palantir.com/),
[Benchling](https://www.benchling.com/) and [Jane Street](https://www.janestreet.com/).

## Education

At MIT, I received my B.S. in Electrical Engineering and Computer Science in 2017, and my M.Eng.
with a concentration in Artificial Intelligence in 2018.

My two favorite computer science courses at MIT were
[Inference and Information (6.437)](http://web.mit.edu/6.437/www/info17.pdf) by Greg Wornell and
[Advanced Algorithms (6.854)](http://people.csail.mit.edu/moitra/854.html) by Ankur Moitra. 6.437
provided a framework for me to properly understand the formalization underpinning ideas such as
maximum likelihood estimation and the expectation-maximization algorithm, while 6.854 developed my
mathematical maturity by demanding a high degree of rigor.

In addition to those classes, here are some other classes that I really enjoyed:

- [The World of Charlemagne](https://web.archive.org/web/20150910101605/http://history.mit.edu/subjects/world-charlemagne)
  by Eric Goldberg
- [Strobe Project Laboratory](https://web.archive.org/web/20200922175832/https://edgerton.mit.edu/courses/strobe-project-laboratory)
  by Jim Bales
- [Public Finance & Public Policy](http://stellar.mit.edu/S/course/14/fa15/14.41/) by Jonathan
  Gruber
- [Kitchen Chemistry](https://news.mit.edu/2009/kitchen-chemistry-0220) by Patricia Christie
- [Art & Science of Negotiation](https://news.mit.edu/2017/class-negotiation-skills-1103) by Bruno
  Verdini
- [Continuing Conversations](https://web.archive.org/web/20250708152609/https://concourse.mit.edu/class/cc-012-continuing-conversations/)
  by Linda Rabieh and Anne McCants
