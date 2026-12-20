# ZedBench • Zambia pilot

Can a model tell when a bus fare is missing, or calculate what a learner has left for data? Run 28 small tasks from a phone. Python 3.9+ with SQLite. No pip, hosted backend or account with this project required.

## Start in Termux
Recommended setup:

    pkg install python git
    cd ~
    git clone https://github.com/joshuakabwalya-beep/ZedBench.git
    cd ZedBench
    python -m unittest -q
    python bench.py groq

Alternatively, run termux-setup-storage and grant storage access. With the ZIP in Download:

    pkg install python unzip
    cd ~
    unzip ~/storage/downloads/ZedBench.zip
    cd ZedBench
    python -m unittest -q
    python bench.py groq
    python bench.py gemini

Use only a free-plan project with billing disabled. Check [Groq limits](https://console.groq.com/settings/limits) and [Google AI Studio](https://aistudio.google.com/). The tool cannot inspect billing. Obtain keys from https://console.groq.com/keys or https://aistudio.google.com/apikey and paste only at the hidden terminal prompt. Either provider works independently. Optional GROQ_API_KEY or GEMINI_API_KEY environment variables. No key files.

Each command tries one new prompt. To finish, repeat these commands until complete. Stop with Ctrl+C. A network interruption may use quota even if no response arrives. Wait for quota reset after HTTP 429.

    python bench.py groq --limit 28
    python bench.py gemini --limit 28
    python bench.py review
    python bench.py report
    python -m http.server 8080 --bind 127.0.0.1 --directory docs

Open http://127.0.0.1:8080 and refresh after changes. Stop server with Ctrl+C. Keep local.sqlite private. For a fresh trial use a separate clean copy. Concurrent runners are unsupported.

## Method
Original draft scenarios, hypothetical prices. Each pipe-delimited line is category, task and reference. The 25 closed tasks use stripped case-insensitive exact matching, including format requirements. The three ? rubrics require a human. Have a Bemba speaker grade the Bemba item. Review hides model labels and shuffles pending answers. Skip unfamiliar tasks. A single binary judgement is stored per response. This pilot has no independent validation or inter-rater study. Do not generalise it to Zambia or Africa. Public questions can enter training sets.

Same user prompts, temperature zero, 1024 output budget, low reasoning effort on Groq. No guarantee of deterministic output. UTC timestamps, elapsed milliseconds including network time and provider-reported total tokens are shown. Incomplete generations stop the run. Only fully graded suites are ranked by correct answers divided by 28. Expand individual answers to audit errors. Dataset edits change suite ID. Bump the version prefix in bench.py if prompt or scoring rules change. Local records are editable and are not cryptographic proof.

## Publish
Inspect docs/index.html first. It includes model responses. Use only public scenarios. Never upload private chats or keys. From a Git clone, run:

    pkg install git gh
    bash publish.sh

This updates the public joshuakabwalya-beep/ZedBench repository using GitHub CLI. Run again after checking new results. ZIP users should clone the repository in a separate folder and copy only the reviewed docs/index.html into that clone. For a dashboard enable Pages from main /docs in repository settings. To contribute, propose a new original question with a verifiable reference or a clear rubric and disclose any language review needed.
