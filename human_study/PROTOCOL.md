# Human baseline: protocol

Status: **not run**. No human score is reported anywhere in this repository. This file fixes the
design before the first participant, so that it cannot be adjusted to the results.

## Question
How often do people with training in causal inference answer Tracks 1 to 4 correctly, and how long do they take?

## Participants
- Target: 18 people, six per form. At least 12 who use causal inference in their work or do research on it.
- They must not have read the repository. The author does not take part.
- Each one gets a code. The page does not ask for a name, an e-mail or any other personal detail.

## Material
```bash
python human_study/study.py build --out human_study_private --forms 3 --per-track 5 --lang en
```
Three forms with 20 different questions each (five per track) from a new private exam. `key.json` stays
with one person who does not talk to the participants. Expected time: 60 to 90 minutes per form.
Paper and a calculator are allowed. AI, search and help from others are not.

## Before starting, each person is told
What the study is for, how long it takes, that they may stop at any moment, that only the code, the
level of training, the answers, the confidence, the times and the optional comments are kept, and that
anonymous results will be published. If they are linked to a university or a company, check first whether its
ethics committee must review the study.

## Analysis, fixed in advance
```bash
python human_study/study.py score --key human_study_private/key.json answers_*.json --json human_study/report.json
```
1. Main figure: mean over people of their share of right answers, with a t interval over people.
2. Secondary: share by track, by level of training and by stated confidence.
3. Comparison with models: the same 60 questions are given to each model. The difference is reported per track.
4. A form counts if at least 15 of its 20 questions were answered. Every excluded form is reported with its reason.
5. No other analysis is presented as confirmatory.

With 18 people and 20 questions each, the interval for the main figure is about ±8 points if people differ
by 15 points (standard deviation). That is enough to tell 90% from chance or from the ceilings of the paper, and
not enough to rank people against models that score within ten points of them.
