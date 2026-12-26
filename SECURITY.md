# Security Policy

Thank you for helping keep Wary and the people who use it safe.

## Privacy statement

**Wary runs locally and never sends your messages anywhere.**

- The Python package and CLI classify text entirely on your own machine. Inference has no third-party dependencies and makes no network requests.
- The web demo runs the model inside your browser. The text you paste is processed on your device and is not uploaded, logged or stored by Wary.
- Wary has no accounts, no analytics and no telemetry.

If you ever find Wary sending message text off your device, **that is a security bug.** Please report it privately as described below.

## Reporting a vulnerability

**Please don't open a public issue for security vulnerabilities.**

Report privately using GitHub's private vulnerability reporting:

1. Go to the repository's **Security** tab: `https://github.com/lakshya-rohila/wary/security`
2. Click **Report a vulnerability**.
3. Describe the problem, the affected version or commit, how to reproduce it, and what impact you think it has.

If private reporting isn't available, email the maintainers at **CONTACT_EMAIL** with "SECURITY" in the subject line.

What to expect:

- We'll acknowledge your report as soon as we can, usually within a few days.
- We'll keep you updated while we investigate and fix it.
- Once a fix is released, we'll publish an advisory and credit you, unless you'd rather stay anonymous.

Please give us a reasonable amount of time to fix the issue before sharing it publicly.

## What counts as a security issue

**In scope** (report privately):

- **Code execution:** for example, a crafted input, model file or weights file that makes Wary run arbitrary code when loaded or used.
- **Privacy leaks:** anything that causes the web demo, CLI or library to send, log or store message text somewhere it shouldn't — including third-party scripts, fonts or trackers loaded by the web demo.
- **Supply-chain problems:** compromised dependencies, tampered release files or weights, malicious changes in CI workflows, or build steps that could be hijacked.
- **Web demo vulnerabilities:** such as cross-site scripting (XSS) through message input.
- **Denial of service** through a small input that makes Wary hang or use huge amounts of memory.

**Not security issues** (please use normal issues instead):

- **The model missed a scam, or was tricked into calling one "safe".** Model evasion is expected for any classifier, and these examples are really valuable for training. Please report them with the **"Missed scam"** issue template, after removing personal details.
- **The model flagged a real message as scam or spam.** Use the **"False positive"** issue template.
- General bugs, crashes on unusual input with no security impact, or feature requests. Use the **"Bug report"** template.

## Supported versions

Security fixes are made on the latest release and the `main` branch. Please make sure you can reproduce the issue on the latest version before reporting.

## A reminder for everyone

Wary is a helper, not a guarantee. It can't stop every scam. See [docs/STAY_SAFE.md](docs/STAY_SAFE.md) for practical advice on staying safe.
