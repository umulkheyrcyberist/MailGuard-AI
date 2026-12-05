import re
from urllib.parse import urlparse

URGENT = [
    "urgent", "immediately", "within 24 hours", "act now", "final warning",
    "account will be suspended", "permanently suspended", "last chance",
    "limited time", "failure to act"
]
CREDENTIALS = [
    "password", "verification code", "security code", "one-time code", "otp",
    "pin number", "login details", "confirm your identity", "sign in to verify"
]
PAYMENT = [
    "gift card", "wire transfer", "send payment", "pay immediately",
    "bank transfer", "crypto wallet", "payment is overdue"
]
THREATS = ["legal action", "account closure", "account will be closed", "blocked account", "your account is at risk"]
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "rb.gy", "ow.ly"}

def domain(email):
    email = (email or "").strip().lower()
    return email.rsplit("@", 1)[1].strip(" >") if "@" in email else ""

def analyze(data):
    sender = (data.get("sender") or "").strip()
    reply = (data.get("reply_to") or "").strip()
    display = (data.get("display_name") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()
    text = (subject + "\n" + message).lower()
    findings, score = [], 0

    def add(points, icon, title, detail, kind=""):
        nonlocal score
        score += points
        findings.append({"icon": icon, "title": title, "detail": detail, "type": kind})

    if any(term in text for term in URGENT):
        add(18, "!", "Pressure and urgency", "The message pressures you to act quickly or threatens a deadline. Scammers use urgency to stop people from checking carefully.")
    if any(term in text for term in CREDENTIALS):
        add(28, "🔑", "Sensitive information requested", "The message mentions passwords, PINs, or verification codes. Never share these in response to an email.")
    if any(term in text for term in PAYMENT):
        add(25, "$", "Payment pressure", "The message contains language associated with urgent or unusual payment requests. Verify any payment request through a separate trusted channel.")
    if any(term in text for term in THREATS):
        add(15, "⚠", "Threatening language", "It threatens account closure, blocking, or legal consequences to pressure you into responding.")

    urls = re.findall(r"""https?://[^\s<>\])"']+""", message, flags=re.I)
    for raw in urls[:8]:
        clean = raw.rstrip(".,;:")
        host = (urlparse(clean).hostname or "").lower()
        if host in SHORTENERS:
            add(15, "↗", "Shortened link detected", f"The link uses {host}, which hides the final destination. Do not open it unless you can verify where it leads.")
        if re.search(r"xn--", host):
            add(20, "🌐", "Unusual web address", "The link contains an internationalized/punycode domain, which can sometimes be used to imitate a familiar website.")
        if re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", host):
            add(20, "🌐", "Link uses an IP address", "The web link points directly to a numeric IP address instead of a normal domain name.")
        if host.endswith(".test") or host.endswith(".example"):
            add(5, "ⓘ", "Test or example link", "This address appears to be a reserved test/example domain, not a normal public website.")

    sd, rd = domain(sender), domain(reply)
    if sender and reply and sd and rd and sd != rd:
        add(22, "↔", "Sender and reply address differ", f"The sender uses {sd}, but replies go to {rd}. This mismatch deserves verification.")
    if display and sd:
        words = re.findall(r"[a-z0-9]+", display.lower())
        common_brands = {"bank", "paypal", "microsoft", "apple", "amazon", "google", "security", "support"}
        if any(w in common_brands for w in words) and not any(w in sd for w in words if w not in {"security", "support", "team"}):
            add(12, "▣", "Sender name may be impersonating a brand", f"The displayed name says “{display}”, but the sender domain is {sd}. A display name can be chosen by anyone.")

    score = min(100, score)
    if score >= 60:
        level, headline = "High", "This email looks highly suspicious"
        explanation = "Several warning signs were found. Treat this email as potentially fraudulent unless you verify it independently."
        action = "Do not click links, open attachments, reply, or share passwords and codes. Contact the organization using its official app, website typed manually, or a phone number you already trust."
    elif score >= 30:
        level, headline = "Medium", "Be careful with this email"
        explanation = "Some warning signs were found. The message may be legitimate, but you should confirm the request before taking action."
        action = "Do not use links or phone numbers inside the email. Check the request through the organization's official website, app, or a known contact."
    else:
        level, headline = "Low", "No major warning signs detected"
        explanation = "This quick check did not find many common warning signs. A low score does not mean the email is safe or genuine."
        action = "Still check the sender address carefully. Never share passwords or one-time codes, and visit websites by typing their official address yourself."

    summary = f"{len(findings)} warning indicator(s) found. This is an automated screening result, not proof that the email is malicious or safe."
    return {"score": score, "level": level, "headline": headline, "summary": summary,
            "explanation": explanation, "action": action, "findings": findings}
