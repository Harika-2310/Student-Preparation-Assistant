# Student Success Assistant

One app with two tools for students: a **self-repairing study planner** and a **seminar coach**.
Everything is saved in a small database on your own computer.

## Run
    pip install -r requirements.txt
    streamlit run app.py

Optional: create a file named `.env` next to `app.py` containing `GEMINI_API_KEY=your_key`
(never upload it to GitHub). Without a key the app still works using simple built-in rules;
with a key, Gemini writes better questions, scores answers, reads syllabi and transcribes speech.

## Screens
| Screen | What it does |
|---|---|
| Home | Next exam, sessions due today, overall progress |
| Set up plan | Add topics by typing, or upload/paste a syllabus and let the app find topics and suggest hours |
| Today | Tick finished sessions; if you missed days, press one button to re-plan |
| Exam countdown | Per subject: days left, hours done, hours remaining, revision hours |
| Seminar coach | Upload slides (.pptx or PDF), answer by typing or voice, get a score and delivery report |
| Progress | Study history, seminar history, saved plans, CSV downloads |

## Agents
Study planner: Syllabus agent -> Planner (study + revision slots) -> Workload Checker -> Re-planner (repair loop)
Seminar coach: Professor -> Voice -> Evaluator -> Timing Coach -> Delivery Coach

## Database
SQLite file `student_success.db` (created automatically, nothing to install).
Tables: `plans` (your plan as JSON, with active/archived flag) and `seminar_sessions` (practice scores).
Delete the file to start fresh. It is private and listed in `.gitignore`.

## Folders
    app.py            entry point and menu
    ui/               one file per screen
    study_planner/    syllabus, planner, checker, re-planner agents, summary numbers
    seminar_coach/    slide reader, professor, voice, evaluator, timing, delivery agents
    core/             database, Gemini helper, step runner (logging and retry)
    sample/           sample deck and sample topics
    test_*.py         automated checks (python test_planner_features.py, etc.)

## Known limits
- Scheduling is greedy rules, not an optimal solver.
- Without a Gemini key: syllabus parsing and question writing are basic; the keyword scorer cannot judge correctness.
- Speech: free fallback often removes "um/uh"; filler counts are most accurate with a Gemini key.
- Scanned (image-only) PDFs cannot be read.
## access
https://student-preparation-assistant-dzd5f3bktyry83d57jgxwx.streamlit.app/
