"""Claude AI module for resume tailoring and cover letter generation."""

import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = "claude-opus-4-6"
RESUME_PATH = Path(__file__).parent / "resume.txt"


def _client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )
    return anthropic.Anthropic(api_key=api_key)


def _load_base_resume() -> str:
    if not RESUME_PATH.exists():
        raise FileNotFoundError(
            f"Resume file not found at {RESUME_PATH}. "
            "Please add your resume to resume.txt."
        )
    return RESUME_PATH.read_text(encoding="utf-8").strip()


def tailor_resume(job_desc: str, company: str, role: str) -> str:
    """
    Return a tailored version of the base resume for the given job.
    Streams internally for timeout safety; returns the full text.
    """
    base_resume = _load_base_resume()
    client = _client()

    system = (
        "You are an expert finance career coach and resume writer. "
        "You help candidates in finance (investment banking, asset management, "
        "equity research, FP&A, corporate finance, etc.) tailor their resumes "
        "to specific job postings. "
        "Preserve the candidate's real experience — only reframe, reorder, and "
        "emphasise relevant points. Never fabricate facts."
    )

    prompt = f"""Tailor the following resume for this finance job opportunity.

## Target Company
{company}

## Target Role
{role}

## Job Description
{job_desc}

## Candidate's Current Resume
{base_resume}

---
Instructions:
1. Keep the same overall structure (contact info, experience, education, skills).
2. Reorder bullet points so the most relevant ones appear first.
3. Adjust wording to mirror keywords from the job description (ATS optimisation).
4. Highlight finance-specific skills, tools, and achievements that match the role.
5. Keep all facts accurate — do not invent numbers or experiences.
6. Return ONLY the final resume text, ready to copy-paste. No commentary."""

    with client.messages.stream(
        model=MODEL,
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=system,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        return stream.get_final_message().content[-1].text


def generate_cover_letter(
    job_desc: str, company: str, role: str, tailored_resume: str | None = None
) -> str:
    """
    Generate a personalised cover letter for the given finance job.
    Streams internally; returns the full text.
    """
    base_resume = _load_base_resume()
    resume_context = tailored_resume if tailored_resume else base_resume
    client = _client()

    system = (
        "You are an expert finance career coach. "
        "You write compelling, concise cover letters for finance professionals "
        "targeting roles in investment banking, asset management, equity research, "
        "FP&A, corporate finance, and related fields. "
        "Your letters are professional, specific, and free of generic filler."
    )

    prompt = f"""Write a cover letter for this finance job application.

## Target Company
{company}

## Target Role
{role}

## Job Description
{job_desc}

## Candidate's Resume
{resume_context}

---
Instructions:
1. Opening paragraph: express genuine interest in the specific company and role.
2. Body (1–2 paragraphs): connect 2–3 concrete achievements from the resume to
   the key requirements in the job description. Use numbers where available.
3. Closing paragraph: call to action, thank the reader.
4. Tone: professional, confident, concise (≤ 400 words).
5. Return ONLY the cover letter text (including "Dear Hiring Manager," greeting
   and sign-off). No commentary or placeholders like [Your Name]."""

    with client.messages.stream(
        model=MODEL,
        max_tokens=2048,
        thinking={"type": "adaptive"},
        system=system,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        return stream.get_final_message().content[-1].text


def analyze_job_fit(job_desc: str, company: str, role: str) -> str:
    """
    Quickly analyse how well the candidate's profile fits the job
    and surface any gaps. Returns a short markdown report.
    """
    base_resume = _load_base_resume()
    client = _client()

    prompt = f"""You are a finance recruiting expert. Analyse how well this
candidate's resume matches the job description below.

## Company: {company}  |  Role: {role}

## Job Description
{job_desc}

## Candidate Resume
{base_resume}

Provide a concise markdown report with:
- **Match Score** (0–100)
- **Top 3 Strengths** (bullet points)
- **Top 3 Gaps / Areas to Address** (bullet points)
- **Quick Recommendation** (1–2 sentences)"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text
