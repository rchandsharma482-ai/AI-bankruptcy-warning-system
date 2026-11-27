import os
import streamlit as st
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(
    dotenv_path=Path(__file__).resolve().parent / ".env",
    override=True
)

def answer_question(question, document_text):

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return "Groq API key .env file mein nahi mili."

    try:
        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a financial document analysis assistant. "
                        "Answer using the provided document only. "
                        "If information is missing, clearly say so. "
                        "Never invent financial figures. "
                        "Explain answers clearly in the user's language."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        "DOCUMENT CONTENT:\n"
                        + document_text[:12000]
                        + "\n\nQUESTION:\n"
                        + question
                    )
                }
            ],
            temperature=0.2,
            max_tokens=2500
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"AI Error: {str(e)}"

def extract_financial_records(document_text):
    """Extract explicit annual financial figures from report text using Groq."""
    import json
    import re

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None, "Groq API key .env file mein nahi mili."

    required_fields = [
        "Year", "Revenue", "EBIT", "Net_Income", "Total_Assets",
        "Current_Assets", "Current_Liabilities", "Total_Liabilities",
        "Total_Equity", "Retained_Earnings", "Operating_Cash_Flow",
        "Interest_Expense",
    ]

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract annual financial figures from the supplied document. "
                        "Return ONLY valid JSON with a key named 'records' containing "
                        "a list of yearly objects. Use exactly these fields: "
                        + ", ".join(required_fields)
                        + ". Use numeric values only. Use null when a figure is not "
                        "explicitly available. Never estimate, calculate, or invent "
                        "missing figures. Preserve negative values and report years."
                    ),
                },
                {"role": "user", "content": document_text[:18000]},
            ],
            temperature=0,
            max_tokens=2500,
        )
        content = response.choices[0].message.content.strip()
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content)
        data = json.loads(content)
        records = data.get("records", [])
        if not isinstance(records, list) or not records:
            return None, "Document se annual financial records nahi mile."
        # Normalize labels such as FY25, FY2025 and 2024-25.
        for record in records:
            raw_year = str(record.get("Year", "")).strip().upper().replace(" ", "")
            year_match = re.search(r"(?:FY)?(20\d{2}|\d{2})(?:[-/](?:FY)?(20\d{2}|\d{2}))?", raw_year)
            if year_match:
                token = year_match.group(2) or year_match.group(1)
                year_value = int(token)
                if year_value < 100:
                    year_value += 2000 if year_value <= 69 else 1900
                record["Year"] = year_value
        if len(records) < 3:
            return None, f"AI returned only {len(records)} year(s). At least 3 annual records are required."
        return records, None
    except Exception as exc:
        return None, f"Financial extraction error: {exc}"
