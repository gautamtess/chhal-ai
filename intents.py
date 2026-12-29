"""Whole-turn shortcuts for unmistakable conversational acts."""
import re

GREETING = r"(?:hi+|hello+|hey+|howdy|greetings|good (?:morning|evening|afternoon|day))(?: there| my friend| friend)?"
ACTS = (
    GREETING,
    r"(?:(?:have you |you )?got|do you have|can you spare) (?:a |one )(?:minute|moment|sec|second)(?: to (?:chat|talk))?",
    r"(?:are you (?:busy|free|around|available)(?: right now| to (?:chat|talk))?|can i (?:ask you something|talk to you))",
    r"(?:how (?:was|s|is) your (?:morning|afternoon|evening|day|night|week|weekend)(?: going| so far)?|how did your (?:day|week|weekend) go)",
    r"i (?:just |finally )?(?:made|finished|drew|created) (?:a|my|my first|another) (?:drawing|sketch|comic|painting|manga|invention)",
    r"(?:grandpa|granddad|grandfather|dude|buddy|bro|yo|sup|you there|you at|where (?:are )?you (?:at|right now)|what are you up to|what you doing)",
    r"(?:are )?(?:you|u) (?:ok|okay|alright|all right|doing ok|doing okay)",
    r"(?:please )?(?:ask me (?:something|anything|a question)(?: fun| interesting)?|tell me a joke|surprise me|cheer me up|let s talk|change the subject)",
    r"(?:and|what do you mean(?: grandpa)?|what|huh|sorry what|wait what|come again|go on|i (?:don t|dont|do not) (?:understand|get it)(?: what you(?: re| are)? saying)?|that s not what i asked)",
    r"(?:and )?(?:how (?:are|r) (?:you|u)(?: doing| feeling)?(?: today)?|how have you been|how(?: s| is|s) (?:it going|your day(?: going)?|life|everything)|what(?: s|s| is) up|how do you do|you good|how about you|and you)",
    r"(?:i (?:am|m) |i feel |doing |pretty |very )?(?:fine|well|good|great|okay|ok|happy|sad|tired|bored|lonely|not bad|not great|doing well|doing good)",
    r"(?:thank you|thanks|many thanks|thx)(?: so much| a lot| for (?:that|listening|your help|asking))?",
    r"(?:you (?:are|re) |that (?:was|is) |that s |so |very |really )*(?:helpful|funny|kind|sweet|nice|cool|interesting|amazing|wonderful|awesome|great|lovely|hilarious)",
    r"(?:nice|good|great|lovely|pleased) to (?:meet|see|hear from|talk to) you(?: too| again)?",
    r"(?:bye bye|bye|goodbye|good night|goodnight|see you(?: later| soon)?|take care|have a (?:nice|good|great) day|talk to you later)",
    r"(?:ha(?:ha)+|lol|wow|oh|sure|yes|no|sorry|no problem|you re welcome|my pleasure|i see|sounds good|cheers|likewise|me too|you too|let s chat|can we (?:chat|talk))",
)
SOCIAL = [re.compile('(?:'+act+r')(?= |$)') for act in ACTS]
PREFIX = re.compile(r'^(?:'+GREETING+r'|thanks|thank you)\b[\s,.!?;:–—-]*',re.I)

def social(text, name):
    if len(text)>220:
        return False
    normalized = re.sub(r"[\s,.!?;:'’–—-]+"," ",text.casefold()).strip()
    if normalized in {'👋','🙂','😊','😄','😂','👍','🙏'}:
        return True
    normalized = normalized.strip('👋🙂😊😄😂👍🙏 ')
    if not normalized:
        return False
    # A name is a form of address only in an otherwise social utterance.
    parts = name.casefold().split()
    if parts:
        for label in (name.casefold(),parts[0],parts[-1]):
            normalized = re.sub(r'\b'+re.escape(label)+r'\b','',normalized).strip()
    rest=' '.join(normalized.split())
    for _ in range(6):
        # Prefer "nice to meet you" over "nice", and "doing well" over "doing".
        end=max((m.end() for act in SOCIAL if (m:=act.match(rest))),default=0)
        if not end:
            return False
        rest=rest[end:].strip()
        if not rest:
            return True
    return False


def casual_statement(text):
    """Extra offline cues for feelings, topic changes and dialogue repair."""
    return bool(re.fullmatch(
        r"(?i)(?:(?:i |i['’]m |im |i am |i feel |i had |i've had |been |it was |today was )"
        r"[^?!]{0,65}\b(?:bored|sad|rough|bad|tired|lonely|nervous|anxious|great|happy|upset|excited|stressed|frustrated)\b[^?!.]*"
        r"|(?:i never asked|that.s not what|i didn.t ask|i meant|you misunderstood|i don.t understand|you lost me)[^?!.]*"
        r"|(?:(?:can|could|would) you )?(?:ask me|tell me a joke|keep me company|distract me|cheer me up|change the topic)[^?!.]*)[.!? ]*",
        text.strip()))
