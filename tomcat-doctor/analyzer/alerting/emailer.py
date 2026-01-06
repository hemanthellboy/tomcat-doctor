"""Email alerting (short, actionable).

Constraints:
- Keep email short and actionable
- Include: tomcat name, host, root cause summary, top 3 evidence, timestamp
- No raw thread dumps

Uses SMTP via stdlib.
"""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Optional

from rules.engine import Diagnosis


def maybe_send_alert(
    diagnosis: Diagnosis,
    *,
    smtp_host: Optional[str],
    smtp_port: int,
    smtp_user: Optional[str],
    smtp_password: Optional[str],
    email_from: Optional[str],
    email_to: list[str],
) -> None:
    if not diagnosis.unhealthy:
        return

    if not smtp_host or not email_from or not email_to:
        # Email not configured.
        return

    subject = f"[tomcat-doctor] {diagnosis.tomcat} unhealthy: {diagnosis.rootCause}"

    body_lines = [
        f"TOMCAT: {diagnosis.tomcat}",
        f"HOST: {diagnosis.host}",
        f"TIME: {diagnosis.timestamp}",
        "",
        "ROOT CAUSE:",
        f"{diagnosis.rootCause}",
        "",
        "EVIDENCE (top 3):",
    ]

    for e in (diagnosis.evidence or [])[:3]:
        body_lines.append(f"- {e}")

    msg = EmailMessage()
    msg["From"] = email_from
    msg["To"] = ", ".join(email_to)
    msg["Subject"] = subject
    msg.set_content("\n".join(body_lines))

    # Prefer STARTTLS
    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as s:
        s.ehlo()
        try:
            s.starttls()
            s.ehlo()
        except Exception:
            # If server doesn't support STARTTLS, continue (best-effort)
            pass

        if smtp_user and smtp_password:
            s.login(smtp_user, smtp_password)

        s.send_message(msg)
