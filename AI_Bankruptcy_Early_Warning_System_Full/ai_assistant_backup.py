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
            max_tokens=3000
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"AI Error: {str(e)}"
    
    
def extract_financial_records(document_text):
    """Extract structured annual financial records from document text."""
    import json
    import re

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None, "Groq API key .env file mein nahi mili."

    required_fields = [
        "Year", "Revenue", "EBIT", "Net_Income",
        "Total_Assets", "Current_Assets",
        "Current_Liabilities", "Total_Liabilities",
        "Total_Equity", "Retained_Earnings",
        "Operating_Cash_Flow", "Interest_Expense"
    ]

    try:
        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract annual financial figures from the supplied "
                        "document. Return ONLY valid JSON with a key named "
                        "'records' containing a list of yearly objects. "
                        "Use exactly these fields: "
                        + ", ".join(required_fields)
                        + ". Use numeric values only. Use null when a figure "
                        "is not explicitly available. Never estimate or invent "
                        "missing figures. Preserve negative values."
                    )
                },
                {
                    "role": "user",
                    "content": document_text[:18000]
                }
            ],
            temperature=0,
            max_tokens=2500
        )

        content = response.choices[0].message.content.strip()
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content)

        data = json.loads(content)
        records = data.get("records", [])

        if not isinstance(records, list) or not records:
            return None, "Document se annual financial records nahi mile."

        return records, None

    except Exception as e:
        return None, f"Financial extraction error: {e}"
