---
layout: home
title-tag: "Vincent Tjeng"
permalink: /
# This description is what is used for SEO purposes.
description: An overview of my current work, hobbies, and research.
---

<div class="intro">
<img src="/assets/images/vincent-tjeng.jpg" alt="Vincent Tjeng" width="160" height="160" />
<div markdown="1">

I am currently a software engineer at Google DeepMind. I work on enabling programmers to effectively
deploy machine learning in large-scale production systems, with a focus on reducing engineering
effort and scope for errors. (See [technical details](https://arxiv.org/abs/2304.13033)).

Outside of work, my hobbies include photography, Cuban salsa, and hiking.

</div>
</div>

# Research

## Evaluating Robustness of Neural Networks with Mixed Integer Programming

<!-- prettier-ignore -->
**Vincent Tjeng**, [Kai Xiao](https://kaixiao.github.io/), [Russ Tedrake](https://groups.csail.mit.edu/locomotion/russt.html). _ICLR 2019_.
{: .byline}

<!-- prettier-ignore -->
[[Paper]](https://arxiv.org/abs/1711.07356)
[[Code]](https://github.com/vtjeng/MIPVerify.jl)
[[Docs]](/MIPVerify.jl/)
| [[MIT News]](https://news.mit.edu/2019/how-tell-whether-machine-learning-systems-are-robust-enough-real-worl-0510)
{: .byline-links}

A verifier that certifies neural networks against adversarial examples by solving a mixed-integer
program. Tight formulations of the non-linearities, and a presolve step that turns every ReLU it can
prove always active or always inactive into a linear function, make it two to three orders of
magnitude faster than the previous state of the art.

## Training for Faster Adversarial Robustness Verification via Inducing ReLU Stability

<!-- prettier-ignore -->
[Kai Xiao](https://kaixiao.github.io/), **Vincent Tjeng**, Nur Muhammad (Mahi) Shafiullah, [Aleksander Madry](https://people.csail.mit.edu/madry/). _ICLR 2019_.
{: .byline}

<!-- prettier-ignore -->
[[Paper]](https://arxiv.org/abs/1809.03008)
[[Code]](https://github.com/MadryLab/relu_stable)
{: .byline-links}

Training for weight sparsity and ReLU stability makes networks much faster to verify without
significantly reducing accuracy.

# Project Highlights

{% include project-highlights.html %}
