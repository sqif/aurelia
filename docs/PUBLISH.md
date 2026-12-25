# Publishing AURELIA

> **Out of date since 2026-12-26.** The Streamlit version was turned down. These steps must be rewritten for the new design before publishing.

**Code published** on 2026-12-25 to https://github.com/sqif/aurelia. **The live app is not set up yet** (steps 5 to 8 below).

**New words:** a **repository** (repo) is a project folder that Git keeps versions of. To **push** is to copy it to
GitHub. To **deploy** is to put the app on a server so people can open it.

## Decide first

| Question | Recommendation |
|---|---|
| Repository name | `aurelia` |
| Name on future commits | Your name, or your GitHub user name |
| Email on commits | GitHub's private **no-reply** address, never your real one |
| Public or private | Public, so universities and employers can read it |

The 20 or so commits made so far keep the placeholder name "AURELIA developer". Changing them means rewriting
history; leave them unless you care.

## What strangers would see (in a public repo)

- All the code and tests, and the whole Git history.
- Everything in `docs/`: the brief, your decisions, the learning notes with interview answers, the demo script and
  this file. The brief says the project is for a future MIS major's portfolio; PROGRESS mentions Anthropic's age
  rule for the AI account.
- The two fake businesses **and their hidden answers** (`fake_data_maker/`).
- That Claude co-wrote the code (each commit says so).
- On the live site: the fake café only.

Searched in all files and all history on 2026-12-25: **no keys, passwords, real email addresses, real names or
computer paths**. Your `local_settings.toml` and `decisions.csv` are not in Git.

## Steps you do yourself

1. **GitHub account** (github.com). You make it, accept the terms and choose the password.
2. In GitHub: **Settings → Emails**, tick **Keep my email addresses private**. Copy the no-reply address shown
   (it ends in `@users.noreply.github.com`).
3. **New repository**: the name above, Public, and add **nothing** (no README, licence or .gitignore).
4. Tell Claude your user name and the no-reply address. Claude then sets the commit name, puts your name in
   `LICENSE`, and pushes. GitHub opens a sign-in window the first time; you sign in.
5. **Streamlit Community Cloud** (share.streamlit.io): sign in with GitHub. Its terms say you must be **18 or
   older**. You read and accept them, and allow it to see your repositories.
6. **Create app → Yup, I have an app**: repository `your-name/aurelia`, branch `main`, main file `app.py`.
7. **Advanced settings**: Python version **3.13**. Leave **Secrets empty** (no key). Save, then **Deploy**.
8. Send Claude the address. Claude checks the live site, then adds the link to the README.

## After it is live, check

- **Your data** says uploads are switched off.
- **Findings** shows the FAKE DATA label, and number 1 is "Customers spend less per visit".
- **Ask AURELIA** says the AI is switched off and labels the examples as written by us.
- Approve something, open the site in a private window: the decision is not there.

## Limits of the free hosting

- The app sleeps after 12 hours without visitors. Anyone can wake it; open it a few minutes before a demo.
- It has limited memory (Streamlit lists 690 MB to 2.7 GB, and says this may change).
- The servers are in the United States.

Sources: [deploy](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy),
[limits and sleep](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app),
[terms](https://streamlit.io/terms-of-use). Read on 2026-12-25.
