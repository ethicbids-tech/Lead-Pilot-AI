from __future__ import annotations

import re
from app.core.ai.base import LLMProvider, LLMResponse


class MockProvider(LLMProvider):
    """
    High-fidelity contextual educational counseling generator.
    Produces authentic English, Tamil, and Bilingual messages for the 9 Phase 2
    recovery scenarios with institutional context, course highlights, polite greetings,
    and clear opt-out footers without false promises or fabricated guarantees.
    """

    def __init__(self, model: str = "leadpilot-ai-v1"):
        self.model = model

    def _render_english_scenario(
        self, scenario: str, student_greeting: str, institute_name: str, course_name: str, counsellor_name: str
    ) -> str:
        if scenario == "initial_enquiry":
            return (
                f"{student_greeting},\n\n"
                f"Thank you for your interest in {institute_name}! This is {counsellor_name} from the admissions office. "
                f"We received your enquiry regarding our {course_name} program and would be delighted to share the curriculum overview and batch schedules.\n\n"
                f"When would be a convenient time for a brief 3-minute introductory call?\n\n"
                f"Warm regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "course_info":
            return (
                f"{student_greeting},\n\n"
                f"Following up on your interest in {course_name} at {institute_name}. We have compiled the detailed syllabus, faculty profiles, and practical training modules for you.\n\n"
                f"Would you prefer to receive the curriculum brochure via WhatsApp or email?\n\n"
                f"Best regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "fee_structure":
            return (
                f"{student_greeting},\n\n"
                f"Greetings from {institute_name}. We wanted to share the official fee breakdown, installment plans, and flexible financing options available for {course_name}.\n\n"
                f"Would you like our admissions advisor to walk you through the fee schedule?\n\n"
                f"Warm regards,\n{counsellor_name} | Admissions Desk, {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "counselling_invitation":
            return (
                f"{student_greeting},\n\n"
                f"We invite you for a 1-on-1 academic counseling session with our senior faculty for {course_name} at {institute_name}. "
                f"This session will help clarify your career roadmap and eligibility criteria.\n\n"
                f"We have slots available this week for both in-person campus visits and online sessions. Which format works best for you?\n\n"
                f"Best regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "missed_counselling":
            return (
                f"{student_greeting},\n\n"
                f"We missed you at your scheduled counseling session for {course_name} with {institute_name}. We understand unexpected commitments happen.\n\n"
                f"We would be glad to reschedule at your convenience. Please reply with a date and time that works for you.\n\n"
                f"Sincerely,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "application_completion":
            return (
                f"{student_greeting},\n\n"
                f"We noticed that your application for {course_name} at {institute_name} has been started but is not yet finalized. "
                f"Our admissions desk is here to assist you with document verification and step-by-step submission.\n\n"
                f"Would you like us to assist you in completing the final steps today?\n\n"
                f"Warm regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "inactive_reengagement":
            return (
                f"{student_greeting},\n\n"
                f"It has been a little while since we last spoke about your educational journey in {course_name} at {institute_name}. "
                f"Our new academic intake is currently planning cohort schedules.\n\n"
                f"Are you still exploring admission options for this upcoming term?\n\n"
                f"Best regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "deadline_reminder":
            return (
                f"{student_greeting},\n\n"
                f"This is a gentle reminder that application deadlines for {course_name} at {institute_name} are approaching. "
                f"Submitting your application on time ensures your seat and cohort preference are reserved.\n\n"
                f"Please let us know if you have any questions or require help finalizing your documentation.\n\n"
                f"Warm regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )
        elif scenario == "scholarship_info":
            return (
                f"{student_greeting},\n\n"
                f"Greetings from {institute_name}. We are currently evaluating candidates for institutional merit scholarships and fee concessions for {course_name}.\n\n"
                f"If you would like your academic profile evaluated for eligible criteria, please let us know and we will guide you through the requirements.\n\n"
                f"Sincerely,\n{counsellor_name} | Admissions Office, {institute_name}\n"
                f"Reply STOP to opt out."
            )
        else:
            return (
                f"{student_greeting},\n\n"
                f"Thank you for contacting {institute_name} regarding {course_name}. "
                f"We are here to assist with your educational goals. When would be a good time to speak?\n\n"
                f"Best regards,\n{counsellor_name} | {institute_name}\n"
                f"Reply STOP to opt out."
            )

    def _render_tamil_scenario(
        self, scenario: str, student_name: str | None, institute_name: str, course_name: str, counsellor_name: str
    ) -> str:
        name_str = f" {student_name}" if student_name and student_name.lower() != "student" else ""

        if scenario == "initial_enquiry":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-லிருந்து {counsellor_name} தொடர்பு கொள்கிறேன். நீங்கள் *{course_name}* படிப்பு குறித்து வினவியிருந்தீர்கள். "
                f"பாடத்திட்டம் மற்றும் சேர்க்கை நடைமுறைகளை உங்களுக்கு பகிர விரும்புகிறோம்.\n\n"
                f"உங்களுக்கு பேசுவதற்கு எது சிறந்த நேரம் என்பதை சுருக்கமாக தெரிவிக்க முடியுமா?\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "course_info":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* பாடத்திட்டம், ஆசிரியர் குழு மற்றும் நேரடி பயிற்சி விவரங்கள் தயாராக உள்ளன.\n\n"
                f"இதை WhatsApp அல்லது Email மூலம் பெற விரும்புகிறீர்களா?\n\n"
                f"நல்வாழ்த்துகளுடன்,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "fee_structure":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* சேர்க்கைக்கான அதிகாரப்பூர்வ கட்டண விவரங்கள் மற்றும் தவணை முறை (Installment) சலுகைகள் தயாராக உள்ளன.\n\n"
                f"கட்டண அட்டவணையை எங்கள் கல்வி ஆலோசகர் உங்களுக்கு விளக்கலாமா?\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "counselling_invitation":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* சேர்க்கைக்கான பிரத்யேக நேரடி / ஆன்லைன் ஆலோசனை அமர்வுக்கு (Counselling Session) உங்களை அழைக்கிறோம். "
                f"உங்கள் தொழில் வழிகாட்டல் மற்றும் தகுதிகளை எங்கள் மூத்த ஆலோசகர் விளக்குவார்.\n\n"
                f"உங்களுக்கு வசதியான நாளை தெரிவிக்கவும்.\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "missed_counselling":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* சேர்க்கைக்கான உங்கள் ஆலோசனை அமர்வில் நீங்கள் கலந்து கொள்ள இயலவில்லை என்பதை கவனித்தோம்.\n\n"
                f"உங்களுக்கு வசதியான மற்றொரு தேதியில் இதை மீண்டும் திட்டமிட விரும்புகிறோம். தயவுசெய்து உங்களுக்கு ஏற்ற நேரத்தை தெரிவிக்கவும்.\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "application_completion":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* படிப்பிற்கான உங்கள் விண்ணப்பம் தொடங்கப்பட்டுள்ளது, ஆனால் இன்னும் நிறைவடையவில்லை. "
                f"சான்றிதழ் சரிபார்ப்பு மற்றும் இறுதி விண்ணப்ப சமர்ப்பிப்பில் உதவ எங்கள் குழு தயாராக உள்ளது.\n\n"
                f"இன்றே விண்ணப்பத்தை பூர்த்தி செய்ய உதவலாமா?\n\n"
                f"நல்வாழ்த்துகளுடன்,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "inactive_reengagement":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* படிப்பு குறித்து முன்பு கேட்டறிந்தீர்கள். எங்களின் புதிய கல்வி ஆண்டு சேர்க்கைகள் தற்போது நடைபெற்று வருகின்றன.\n\n"
                f"இப்போதும் நீங்கள் சேர்க்கை பெற ஆர்வமாக உள்ளீர்களா? தகவல் தெரிவிக்கவும்.\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "deadline_reminder":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* படிப்பிற்கான சேர்க்கை காலக்கெடு நெருங்கி வருகிறது. உங்கள் சேர்க்கையை உறுதிப்படுத்த முன்கூட்டியே விண்ணப்பிப்பது நல்லது.\n\n"
                f"ஏதேனும் சந்தேகங்கள் இருந்தால் எங்களை உடனடியாக தொடர்பு கொள்ளலாம்.\n\n"
                f"நல்வாழ்த்துகளுடன்,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        elif scenario == "scholarship_info":
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-ல் *{course_name}* படிப்புக்கான கல்வி உதவித்தொகை (Scholarship) தகுதி மதிப்பீடு நடைபெற்று வருகிறது.\n\n"
                f"உங்கள் கல்வித் தகுதியை மதிப்பாய்வு செய்ய விரும்பினால், எங்களை தொடர்பு கொள்ளவும்.\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )
        else:
            return (
                f"வணக்கம்{name_str}!\n\n"
                f"{institute_name}-லிருந்து {counsellor_name} பேசுகிறேன். நீங்கள் *{course_name}* பற்றி விசாரித்திருந்தீர்கள். "
                f"உங்களுக்கு எப்போது பேச வசதியாக இருக்கும் என்பதை தெரிவிக்கவும்.\n\n"
                f"நன்றி,\n{counsellor_name} | {institute_name}\n"
                f"_(தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்)_"
            )

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 600,
        temperature: float = 0.7,
    ) -> LLMResponse:
        # Detect language from prompt
        p_lower = prompt.lower()
        is_bilingual = "bilingual" in p_lower or "english + tamil" in p_lower or "language: bilingual" in p_lower
        is_tamil = "tamil" in p_lower or "language: ta" in p_lower

        # Extract student name if present
        name_match = re.search(r"student\s+name[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        student_raw = name_match.group(1).strip() if name_match else None
        has_real_name = student_raw and student_raw.lower() not in ["none", "student", "unknown", ""]
        student_name = student_raw if has_real_name else None
        student_greeting = f"Dear {student_name}" if student_name else "Hello"

        # Extract institute name
        inst_match = re.search(r"institute\s+name[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        institute_name = inst_match.group(1).strip() if inst_match else "our Academy"

        # Extract course
        course_match = re.search(r"course[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        course_name = course_match.group(1).strip() if course_match else "our program"

        # Extract counselor name
        counsellor_match = re.search(r"counsellor\s+name[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        counsellor_name = counsellor_match.group(1).strip() if counsellor_match else "Admissions Team"

        # Extract objective / scenario
        intent_match = re.search(r"(?:objective|scenario)[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        raw_intent = intent_match.group(1).strip().lower() if intent_match else "initial_enquiry"

        scenario = "initial_enquiry"
        if "course" in raw_intent:
            scenario = "course_info"
        elif "fee" in raw_intent:
            scenario = "fee_structure"
        elif "missed" in raw_intent:
            scenario = "missed_counselling"
        elif "counselling" in raw_intent:
            scenario = "counselling_invitation"
        elif "app" in raw_intent:
            scenario = "application_completion"
        elif "inactive" in raw_intent or "reengage" in raw_intent:
            scenario = "inactive_reengagement"
        elif "deadline" in raw_intent:
            scenario = "deadline_reminder"
        elif "scholarship" in raw_intent:
            scenario = "scholarship_info"

        if is_bilingual:
            en_part = self._render_english_scenario(
                scenario, student_greeting, institute_name, course_name, counsellor_name
            )
            ta_part = self._render_tamil_scenario(
                scenario, student_name, institute_name, course_name, counsellor_name
            )
            content = f"{en_part}\n\n---\n\n{ta_part}"
        elif is_tamil:
            content = self._render_tamil_scenario(
                scenario, student_name, institute_name, course_name, counsellor_name
            )
        else:
            content = self._render_english_scenario(
                scenario, student_greeting, institute_name, course_name, counsellor_name
            )

        est_tokens = len(prompt.split()) + len(content.split())
        return LLMResponse(
            content=content,
            provider="mock",
            model=self.model,
            tokens_used=est_tokens,
            prompt_tokens=len(prompt.split()),
            completion_tokens=len(content.split()),
        )
