---
layout: course
title: "11-860: Quantum Computing, Cryptography, & Machine Learning Lab"
type: "Spring Semester"
venue: "Carnegie Mellon University"
date: 2027-01-01
course_term: "Spring 2027"
course_meeting: "Tuesdays and Thursdays, 8:00–9:20 a.m. ET"
course_room: "Pittsburgh"
course_units: 12
course_paths:
  - label: "Registration"
    url: "#prospective-students"
  - label: "Course materials"
    url: "#enrolled-students"
# Set these only once the Spring 2027 destinations are confirmed.
syllabus_url:
canvas_url:
piazza_url:
---

## Course Overview

Build quantum circuits, explore how quantum ideas apply to cryptography, and test what quantum models can do in machine learning. The course pairs lecture with hands-on labs. You’ll work from individual qubits and gates up to algorithms and applications, using simulators to check how circuits behave.

## Logistics

The class is listed as **11-860, Section A**, through the Language Technologies Institute. The classroom will be posted once confirmed.

### Registration
{: #prospective-students}

Search for **11-860** in [CMU’s Schedule of Classes](https://enr-apps.as.cmu.edu/assets/SOC/LTI_SPRING.htm) for the current listing.

## Course Links
{: #enrolled-students}

{% if page.syllabus_url or page.canvas_url or page.piazza_url %}
<nav class="course-page__links" aria-label="Spring 2027 course resources">
  {% if page.syllabus_url %}<a href="{{ page.syllabus_url | relative_url | escape }}">Syllabus</a>{% endif %}
  {% if page.canvas_url %}<a href="{{ page.canvas_url | escape }}">Canvas</a>{% endif %}
  {% if page.piazza_url %}<a href="{{ page.piazza_url | escape }}">Piazza</a>{% endif %}
</nav>
{% endif %}

{% unless page.syllabus_url and page.canvas_url and page.piazza_url %}
The Spring 2027 syllabus, Canvas, and Piazza links will appear here as they’re confirmed.
{% endunless %}

Use Canvas for assignment deadlines, submissions, and grades once the course is available.

## Prerequisites

Bring some familiarity with **Python, Jupyter notebooks, and linear algebra**. No prior coursework in quantum mechanics is needed.

## Course Format

Previous offerings generally paired one lecture with one lab each week and included homework, short quizzes, and a group project. The Spring 2027 grading breakdown will be in the syllabus.

## Books

- **Main text used in past offerings:** [*Programming Quantum Computers: Essential Algorithms and Code Samples*](https://www.oreilly.com/library/view/programming-quantum-computers/9781492039679/) by Eric R. Johnston, Nic Harrigan, and Mercedes Gimeno-Segovia.
- **Further reading:** [*Quantum Computing for Computer Scientists*](https://www.cambridge.org/core/books/quantum-computing-for-computer-scientists/8AEA723BEE5CC9F5C03FDD4BA850C711) by Noson S. Yanofsky and Mirco A. Mannucci, and [*Quantum Computing: A Gentle Introduction*](https://mitpress.mit.edu/9780262526678/quantum-computing/) by Eleanor G. Rieffel and Wolfgang H. Polak.

## Labs

Try [Classical vs. Quantum Information](/courses/2026-Spring-11860/labs/lab-01/) for an example from Spring 2026.

## Schedule

These topics come from the 2025 and 2026 offerings. The week-by-week Spring 2027 schedule is forthcoming.

- **Quantum information and circuits:** Measurement, single- and multi-qubit gates, entanglement, the CHSH game, and quantum teleportation.
- **Quantum cryptography:** The no-cloning theorem and the BB84 key distribution protocol.
- **Quantum algorithms:** The Deutsch, Simon, Grover, and Shor algorithms.
- **Quantum machine learning:** Encoding classical data in circuits, linear classifiers, quantum kernels, and quantum neural networks.

For previous schedules and materials, see the [Spring 2026](/courses/2026-Spring-11860/homepage/) and [Spring 2025](/courses/2025-Spring-11860/homepage/) archives.
