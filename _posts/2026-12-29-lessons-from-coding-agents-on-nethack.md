---
layout: post
title: "You Feel Like Someone Is Helping You: Lessons from Working with Coding Agents on NetHack"
date: 2026-12-29 12:00:00 -0800
categories: general
description:
  Five lessons from working with coding agents on NetHack across both phases of the Teleport Coding
  Challenge.
# A shorter version of the cover below, with larger text for link previews.
image: /assets/images/posts/nethack-wishes-card.png
# /blog/ shows everything above this marker: the image and the introduction.
excerpt_separator: <!--more-->
---

<img
  class="post-cover"
  src="/assets/images/posts/nethack-wishes.png"
  alt="NetHack asks five times, 'For what do you wish?' The wishes are a NetHack port with no bugs, an uncursed coding agent, a probe of the private holdout, a blessed +2 to my private score and a clean merge. Each time it replies, 'Nothing fitting that description exists in the game.' Then it says, 'That's enough tries!' and gives the player a ring of conflict."
  width="1200"
  height="760"
/>

During the second half of 2026, I participated in the
[Teleport Coding Challenge](https://mazesofmenace.ai/), a contest to port NetHack (all 442,901 lines
of C and Lua!) to JavaScript using coding agents. At the end, participants were invited to submit
reflections on what they had learned. This is an excerpt from mine; read the full article, including
how my dashboard evolved, at [teleport-contest.vtjeng.com](https://teleport-contest.vtjeng.com/).

<!--more-->

> My agents were stuck. It was October 19, a few weeks before the deadline for Phase I of the
> [Teleport Coding Challenge](https://github.com/davidbau/teleport-contest), and we were no longer
> making any measurable progress.
>
> The goal of the contest was to write a JavaScript port of NetHack that implemented every feature
> of the reference C/Lua version. The judge tested each entry against public sessions and a private
> holdout. We’d matched every screen in the public sessions, but we were stuck at
> [8,418](https://github.com/davidbau/mazesofmenace/blob/main/leaderboard/phase1-final/data.json#L32303-L32311)
> of 11,265 screens in the private holdout.
>
> Since I (obviously) couldn’t inspect the sessions in the private holdout, I asked an exploration
> agent to look for parts of the game we hadn’t implemented yet. I was looking for “divergent
> sessions,” where the same keystrokes produced different screens in our port and the reference
> version. Each time we fixed a bug, we kept the session that exposed it in our regression suite.
>
> Initially, this was reasonably successful. While we were making slower progress than some of our
> fellow contestants (notably, see
> [`jon-bell`](https://tc-leaderboard.vtjeng.com/?as_of=2026-10-19T04:00Z&utc_end=2026-10-19T04:00Z&teams=vtjeng,jon-bell,rohitgandikota,richie3366,lockwo,Hoimar,daoa0601)),
> we were still matching more screens at a regular clip by fixing the bugs those sessions turned up.
>
> Starting October 15, the rate at which the exploration agent found new divergent sessions fell
> sharply. By the evening of October 19, it had gone nearly 64 hours without finding one.
>
> Getting out of that rut — and a few others like it over the course of the challenge — taught me a
> lot about how to work effectively with coding agents. Here are five things that stood out.
>
> 1. [Fixed agent architectures can be a straitjacket](https://teleport-contest.vtjeng.com/#complexity)
> 2. [Make understanding what is going on easy](https://teleport-contest.vtjeng.com/#control)
> 3. [Resist the temptation to throw more agents at the problem](https://teleport-contest.vtjeng.com/#priority)
> 4. [Don’t add unnecessary process](https://teleport-contest.vtjeng.com/#holdout)
> 5. [Experiment with models](https://teleport-contest.vtjeng.com/#models)

[Read the five lessons in full →](https://teleport-contest.vtjeng.com/#complexity)
