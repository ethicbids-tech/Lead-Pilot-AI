from __future__ import annotations

import re
from app.core.ai.base import LLMProvider, LLMResponse


class MockProvider(LLMProvider):
    """
    High-fidelity contextual educational counseling generator.
    Produces authentic English and Tamil messages with institutional context,
    course highlights, polite greetings, and clear call-to-actions.
    """

    def __init__(self, model: str = "leadpilot-ai-v1"):
        self.model = model

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 600,
        temperature: float = 0.7,
    ) -> LLMResponse:
        # Detect language from prompt
        is_tamil = "tamil" in prompt.lower() or "language: ta" in prompt.lower()
        
        # Extract student name if present
        name_match = re.search(r"student\s+name[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        student_name = name_match.group(1).strip() if name_match else "Student"

        # Extract institute name
        inst_match = re.search(r"institute\s+name[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        institute_name = inst_match.group(1).strip() if inst_match else "our Academy"

        # Extract course
        course_match = re.search(r"course[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        course_name = course_match.group(1).strip() if course_match else "our upcoming batch"

        # Extract counselor name
        counsellor_match = re.search(r"counsellor\s+name[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        counsellor_name = counsellor_match.group(1).strip() if counsellor_match else "Admission Team"

        # Extract prompt template intent
        intent_match = re.search(r"objective[:=]\s*([^\n,]+)", prompt, re.IGNORECASE)
        intent = intent_match.group(1).strip().lower() if intent_match else "followup"

        if is_tamil:
            if "counselling" in intent:
                content = (
                    f"வணக்கம் {student_name}!\n\n"
                    f"{institute_name}-லிருந்து {counsellor_name} பேசுகிறேன். நீங்கள் *{course_name}* பற்றி விசாரித்திருந்தீர்கள்.\n\n"
                    f"எங்களின் மூத்த கல்வி ஆலோசகருடன் இலவச ஒருவருக்கு ஒருவர் ஆலோசனை அமர்வை (Personalized Counselling Session) "
                    f"நேரிலோ அல்லது ஆன்லைனிலோ பெற விரும்புகிறீர்களா?\n\n"
                    f"உங்களுக்கு வசதியான நேரத்தை அறிய எங்களை *இப்போதே அழைக்கவும்* அல்லது இந்த செய்திக்கு பதிலளிக்கவும்.\n\n"
                    f"நன்றி,\n"
                    f"{counsellor_name} | {institute_name}\n"
                    f"_(தேவையில்லை எனில் STOP என பதிலளிக்கவும்)_"
                )
            elif "fee" in intent or "scholarship" in intent:
                content = (
                    f"வணக்கம் {student_name}!\n\n"
                    f"{institute_name}-ல் *{course_name}* சேர்க்கைக்கான சிறப்பு கட்டண சலுகை மற்றும் கல்வி உதவித்தொகை "
                    f"(Scholarship) பற்றிய விவரங்கள் தயாராக உள்ளன.\n\n"
                    f"வரையறுக்கப்பட்ட இடங்களே உள்ளதால், உங்கள் தகுதியை உறுதிப்படுத்த இன்றே எங்களை தொடர்பு கொள்ளவும்.\n\n"
                    f"நன்றி மற்றும் வாழ்த்துக்கள்,\n"
                    f"{counsellor_name} | {institute_name}\n"
                    f"_(தேவையில்லை எனில் STOP என பதிலளிக்கவும்)_"
                )
            else:
                content = (
                    f"வணக்கம் {student_name}!\n\n"
                    f"{institute_name}-லிருந்து {counsellor_name} தொடர்பு கொள்கிறேன். "
                    f"நீங்கள் *{course_name}* குறித்து வினவியிருந்தீர்கள். உங்களுக்கு பாடத்திட்டம் (Syllabus) "
                    f"மற்றும் புதிய பேட்ச் பற்றிய விவரங்களை பகிர விரும்புகிறோம்.\n\n"
                    f"உங்களுக்கு பேசுவதற்கு எது சிறந்த நேரம் என்பதை சுருக்கமாக தெரிவிக்க முடியுமா?\n\n"
                    f"வாழ்த்துகளுடன்,\n"
                    f"{counsellor_name} | {institute_name}\n"
                    f"_(தேவையில்லை எனில் STOP என பதிலளிக்கவும்)_"
                )
        else:
            # English
            if "counselling" in intent:
                content = (
                    f"Hi {student_name},\n\n"
                    f"This is {counsellor_name} from *{institute_name}*. Following up on your enquiry for *{course_name}*.\n\n"
                    f"We have scheduled exclusive 1-on-1 counseling sessions with our academic mentors this week to help you understand the curriculum, batch schedules, and career roadmaps.\n\n"
                    f"Would you prefer an in-person campus visit or a 10-minute phone counseling session?\n\n"
                    f"Best regards,\n"
                    f"{counsellor_name} | Admissions Desk, {institute_name}\n"
                    f"Reply STOP to unsubscribe."
                )
            elif "fee" in intent or "scholarship" in intent:
                content = (
                    f"Hello {student_name},\n\n"
                    f"Greetings from *{institute_name}*!\n\n"
                    f"We are currently offering early-bird scholarship evaluations for candidates applying for *{course_name}*.\n\n"
                    f"Admissions are closing soon for the upcoming batch. May I share the complete fee structure and installment options with you?\n\n"
                    f"Warm regards,\n"
                    f"{counsellor_name} | {institute_name}\n"
                    f"Reply STOP to opt out."
                )
            else:
                content = (
                    f"Dear {student_name},\n\n"
                    f"Thank you for reaching out to *{institute_name}* regarding our *{course_name}* program.\n\n"
                    f"We tried connecting with you earlier to share the batch timings and syllabus highlights. When would be a convenient time for a quick 2-minute conversation today?\n\n"
                    f"Looking forward to assisting your educational goals,\n"
                    f"{counsellor_name} | Admissions Team\n"
                    f"Reply STOP to opt out."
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
